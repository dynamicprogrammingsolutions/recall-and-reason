"""Prepare, measure and compare presentations of one shared program."""

import os
from dataclasses import asdict
from pathlib import Path
from urllib.parse import quote

from gridbench.identity import measurement_revision, provenance, resolve_evaluation
from gridbench.loop import LoopSpec
from gridbench.loop import generate as generate_loop
from gridbench.loop_analyze import evaluate
from gridbench.loop_render import (
    RENDERER_VERSION,
    Definition,
    Program,
    expand,
    javascript_prompt,
    shuffle,
    table_prompt,
)
from gridbench.loop_trace import analyze_trace
from recallbench.runner import json_write
from recallbench.workflow import digest, read_json
from recallbench.workflow_measurements import PromptMeasurement
from recallbench.workflow_results import measurement_slots


def generate(ctx):
    instance = ctx.generation_config["instance"]
    puzzle = generate_loop(LoopSpec(**instance["spec"]), instance["seed"])
    json_write(
        ctx.output_dir / "puzzle.json",
        {
            "id": instance["id"],
            "seed": puzzle.seed,
            "spec": asdict(puzzle.spec),
            "program": asdict(expand(puzzle)),
            "answer": evaluate(puzzle)[-1],
        },
    )


def read_program(puzzle: dict) -> Program:
    data = puzzle["program"]
    return Program(
        data["modulus"],
        tuple(
            Definition(
                row["id"], row["constant"], tuple(row["arguments"]), row["functions"]
            )
            for row in data["definitions"]
        ),
        tuple(data["outputs"]),
    )


def analyze(ctx, *, source_stage):
    source = ctx.stage_dir(source_stage) / "puzzle.json"
    puzzle = read_json(source)
    program = read_program(puzzle)
    # Use logical definition order for the reference trace. No presentation spans are reported.
    positions = {row.id: line for line, row in enumerate(program.definitions, 1)}
    trace = analyze_trace(program, positions)
    if list(trace.outputs) != puzzle["answer"]:
        raise ValueError(
            f"Reference trace disagrees with the saved answer to {puzzle['id']}"
        )
    json_write(
        ctx.output_dir / "metrics.json",
        {
            "id": puzzle["id"],
            "puzzle_sha256": digest(source.read_bytes()),
            "listed": trace.summary["listed"],
            "traced": len(trace.steps),
            "effective": trace.summary["sensitive"],
        },
    )


def workload(ctx, *, source_stage):
    metrics = read_json(ctx.stage_dir(source_stage) / "metrics.json")
    path = ctx.output_dir / "tables" / "workload.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "# Prepared grid workload\n\n"
        "| Puzzle | Listed calculations | Traced calculations | Effective calculations |\n"
        "| --- | ---: | ---: | ---: |\n"
        f"| {metrics['id']} | {metrics['listed']} | {metrics['traced']} | {metrics['effective']} |\n",
        encoding="utf-8",
    )


VARIANTS = {"positional-table": "shuffled-table", "javascript": "shuffled-compact-js"}


def rendered_prompt(source: Path, presentation: str, key: str) -> tuple[dict, bytes]:
    puzzle = read_json(source)
    program = read_program(puzzle)
    layout = shuffle(program, puzzle["seed"])
    if presentation == "positional-table":
        prompt = table_prompt(program, layout)
    elif presentation == "javascript":
        prompt = javascript_prompt(program, layout, defer=True).text
    else:
        raise ValueError(f"Unknown grid presentation: {presentation}")
    payload = prompt.encode("utf-8")
    return {
        "evaluation": key,
        "puzzle_id": puzzle["id"],
        "puzzle_sha256": digest(source.read_bytes()),
        "presentation": VARIANTS[presentation],
        "renderer": RENDERER_VERSION,
        "prompt_sha256": digest(payload),
    }, payload


def render(ctx, *, presentation: str, source_stage: str = "generate") -> None:
    source = ctx.stage_dir(source_stage) / "puzzle.json"
    key = ctx.evaluation_config["id"]
    metadata = ctx.output_dir / "presentation.json"
    if metadata.exists() and read_json(metadata)["evaluation"] != key:
        raise ValueError(
            "This grid renderer uses one prompt per directory. Include {evaluation} in the results path."
        )
    identity, payload = rendered_prompt(source, presentation, key)
    (ctx.output_dir / "prompt.txt").write_bytes(payload)
    json_write(metadata, identity)


def measurement(ctx, rendered: Path | None = None) -> PromptMeasurement:
    unknown = set(ctx.parameters) - {"agent", "crystal"}
    if unknown:
        raise ValueError(f"Unknown grid parameters: {sorted(unknown)}")
    key = ctx.evaluation_config["id"]
    render_dir = (
        rendered
        if rendered is not None
        else Path(ctx.stage_dir("render", evaluation=key))
    )
    metadata = read_json(render_dir / "presentation.json")
    source = ctx.stage_dir("generate") / "puzzle.json"
    puzzle = read_json(source)
    if metadata["evaluation"] != key or metadata["puzzle_sha256"] != digest(
        source.read_bytes()
    ):
        raise ValueError(
            "Rendered grid does not match the selected evaluation and input"
        )
    from dataclasses import replace

    config, crystal = resolve_evaluation(
        ctx.config, ctx.evaluation_config, ctx.parameters
    )
    return PromptMeasurement.from_sample(
        replace(ctx, evaluation=replace(ctx.evaluation, config=config)),
        {
            "id": metadata["puzzle_id"],
            "presentation": metadata["presentation"],
            "input_sha256": metadata["puzzle_sha256"],
            "prompt": (render_dir / "prompt.txt").read_bytes().decode("utf-8"),
            "prompt_sha256": metadata["prompt_sha256"],
            "answer": puzzle["answer"],
        },
        crystal_config=crystal,
        identity=measurement_revision,
        provenance=provenance,
    )


def submit(ctx) -> None:
    measurement(ctx).collect()


def score(ctx) -> None:
    measurement(ctx).export_scores()


FIELDS = {
    "accuracy": "Correct / scored",
    "coverage": "Repeats covered",
    "unscored": "Unscored attempts",
    "span": "Peak span (lines)",
    "reasoning": "Mean reasoning tokens, correct (n)",
    "cost": "Estimated USD (coverage)",
}


def peak_span(puzzle: dict, presentation: str, prompt: str) -> int | None:
    """Map the saved row or definition lines to the shared, seeded layout."""
    program = read_program(puzzle)
    lines = prompt.splitlines()
    if presentation == "shuffled-table":
        layout = shuffle(program, puzzle["seed"])
        rows = [
            i for i, line in enumerate(lines, 1) if line.partition(" | ")[0].isdigit()
        ]
        positions = [line for line in rows for _ in program.outputs]
        addresses = {
            cell.id: line for cell, line in zip(layout, positions, strict=True)
        }
    else:
        addresses = {
            line.removeprefix("const ").partition("=")[0]: i
            for i, line in enumerate(lines, 1)
            if line.startswith("const ")
        }
    trace = analyze_trace(program, addresses)
    return trace.summary["all_trace_stats"]["source_span"]["peak"]


def attempt_statistics(attempts: list[dict]) -> dict:
    from gridbench.workflow_report import summary

    superseded = {row["supersedes"] for row in attempts if row.get("supersedes")}
    active = [row for row in attempts if row["id"] not in superseded]
    costs = summary(attempts)
    return {
        **summary(active),
        "estimated_cost_usd": costs["estimated_cost_usd"],
        "cost_n": costs["cost_n"],
        "attempts": costs["attempts"],
    }


def report_row(ctx, puzzle: dict, overlap: str | None) -> tuple[dict, list[dict]]:
    config = ctx.evaluation_config
    key = config["id"]
    target = config["execution"]["repeats"]
    slots = measurement_slots([puzzle["id"]], target)
    render_stage = next(stage for stage in config["stages"] if stage["id"] == "render")
    presentation = VARIANTS[render_stage["options"]["presentation"]]
    attempts = []
    catalog = {}
    span = None
    prompt_sha256 = renderer = None
    rendered = ctx.stage_dir("render", evaluation=key)
    if (rendered / "presentation.json").exists():
        source = measurement(ctx)
        config = source.ctx.evaluation_config
        if (
            source.sample["presentation"] != presentation
            or source.sample["id"] != puzzle["id"]
        ):
            raise ValueError(
                f"Saved presentation differs from the configuration for {key}"
            )
        renderer = read_json(rendered / "presentation.json")["renderer"]
        prompt_sha256 = source.sample["prompt_sha256"]

        span = peak_span(puzzle, presentation, source.sample["prompt"])
        attempts = [
            row
            for row in source.compatible_scores(include_superseded=True)
            if 1 <= row["repeat"] <= target
        ]
        if attempts:
            catalog = read_json(source.score_dir / "conditions.json")
    elif (ctx.stage_dir("score", evaluation=key) / "scores.json").exists() or (
        rendered / "prompt.txt"
    ).exists():
        raise ValueError(f"Missing presentation metadata for {key}")
    else:
        config, _ = resolve_evaluation(ctx.config, config, ctx.parameters)
    revisions = sorted({row["condition_revision"] for row in attempts})
    agents = sorted({catalog[r]["agent"] for r in revisions})
    endpoints = sorted(
        {(catalog[r].get("endpoint_sha256") or "unspecified")[:12] for r in revisions}
    )
    stats = attempt_statistics(attempts)
    covered = {row["repeat"] for row in attempts if row["correct"] is not None}
    if stats["scored"] > len(covered) and overlap != "pool-attempts":
        raise ValueError(f"Overlapping measurements for {key} require explicit pooling")
    return {
        "evaluation": key,
        "title": config["title"],
        "presentation": presentation,
        "renderer": renderer,
        "prompt_sha256": prompt_sha256,
        "condition_revision": revisions[0] if len(revisions) == 1 else None,
        "condition_revisions": revisions,
        "agents": agents,
        "configured_endpoints": endpoints,
        "model": config["conditions"]["model"],
        "requested_effort": config["conditions"]["effort"],
        "observed_efforts": sorted(
            {row["observed_effort"] for row in attempts if row.get("observed_effort")}
        ),
        "routes": sorted(
            {
                f"{row.get('auth_mode') or 'unknown'} / {row.get('service_tier') or 'unknown'}"
                for row in attempts
            }
        ),
        "attempt_ids": [row["id"] for row in attempts],
        "target": target,
        "covered": len(covered),
        "missing_repeats": [r for _, r in slots if r not in covered],
        "peak_source_span_lines": span,
        **stats,
    }, attempts


def write_report(
    ctx,
    evaluations,
    *,
    fields: list[str],
    title: str,
    overlap: str | None = None,
    note: str | None = None,
) -> None:
    from gridbench.workflow_report import cost_label, table

    if (
        not isinstance(fields, list)
        or not fields
        or set(fields) - FIELDS.keys()
        or len(set(fields)) != len(fields)
    ):
        raise ValueError("Select distinct paired-grid report fields")
    if overlap not in (None, "pool-attempts"):
        raise ValueError("Unknown overlap policy")
    source = ctx.stage_dir("generate") / "puzzle.json"
    metrics_path = ctx.stage_dir("analyze") / "metrics.json"
    puzzle, metrics = read_json(source), read_json(metrics_path)
    if metrics["puzzle_sha256"] != digest(source.read_bytes()):
        raise ValueError("Saved workload does not describe the prepared grid")
    rows, attempts = [], []
    for evaluation in evaluations:
        row, selected = report_row(evaluation, puzzle, overlap)
        rows.append(row)
        attempts.extend(selected)
    if len({row["id"] for row in attempts}) != len(attempts):
        raise ValueError("An attempt cannot belong to multiple evaluations")
    total = None
    if len(rows) > 1:
        total = {
            "title": "All presentations",
            "target": sum(row["target"] for row in rows),
            "covered": sum(row["covered"] for row in rows),
            "peak_source_span_lines": None,
            **attempt_statistics(attempts),
        }

    def link(label: str, path: Path) -> str:
        return f"[{label}]({quote(os.path.relpath(path, ctx.output_dir))})"

    lines = [
        f"# {title}",
        "",
        f"{link(puzzle['id'], source)} · {link('Workload', metrics_path)} "
        f"({metrics['listed']} listed, {metrics['traced']} traced, {metrics['effective']} effective calculations)",
    ]
    cells = []
    for row in rows + ([total] if total else []):
        n = row["correct_reasoning_n"]
        mean = row["mean_correct_reasoning"]
        reasoning = f"{mean:,.1f}".removesuffix(".0") if mean is not None else "—"
        values = {
            "accuracy": f"{row['correct']}/{row['scored']} ({row['accuracy']:.0%})"
            if row["scored"]
            else "—",
            "coverage": f"{row['covered']}/{row['target']}",
            "unscored": row["unscored"],
            "span": row["peak_source_span_lines"],
            "reasoning": f"{reasoning} ({n})",
            "cost": cost_label(row, precision=8),
        }
        if row["estimated_cost_usd"] is not None:
            row["estimated_cost_usd"] = str(row["estimated_cost_usd"])
        cells.append([row["title"].replace("|", r"\|"), *(values[k] for k in fields)])
    table(lines, ["Evaluation", *(FIELDS[k] for k in fields)], cells)
    if note:
        lines.extend([note, ""])
    if "accuracy" in fields:
        lines.append(
            "Accuracy counts correct answers among scored attempts. A dash means no measurement is available."
        )
    if "coverage" in fields:
        lines.append(
            "Coverage counts distinct scored repeats against the configured target."
        )
    if "span" in fields:
        lines.append(
            "Peak span is the largest distance in displayed lines between open formulas at a traced step. It applies to individual presentations."
        )
    if "cost" in fields:
        lines.append(
            "Cost includes all matching attempts. Parentheses show how many have estimates."
        )
    lines.extend(["", "## Evidence", ""])
    for evaluation, row in zip(evaluations, rows, strict=True):
        renderer = row["renderer"] or "unavailable"
        routes = ", ".join(row["routes"]) or "unavailable"
        effort = ", ".join(row["observed_efforts"]) or "unavailable"
        agents = ", ".join(row["agents"]) or "unavailable"
        endpoints = ", ".join(row["configured_endpoints"]) or "unavailable"
        paths = {
            "Evaluation": evaluation.config,
            "Runtime": evaluation.path(
                evaluation.evaluation_config["runtime"]["crystal"]
            ),
            "Prompt": evaluation.results_dir / "render/prompt.txt",
            "Presentation": evaluation.results_dir / "render/presentation.json",
            "Scores": evaluation.results_dir / "score/scores.json",
            "Conditions": evaluation.results_dir / "score/conditions.json",
        }
        links = " · ".join(
            link(label, path) for label, path in paths.items() if path.is_file()
        )
        lines.extend(
            [
                f"### {row['title']}",
                "",
                f"`{row['presentation']}` · renderer `{renderer}` · {row['model']} · requested effort {row['requested_effort']} · observed effort {effort} · recorded route {routes} · agent {agents} · configured endpoint fingerprint {endpoints}",
                "",
                links,
                "",
            ]
        )
    lines.extend(
        [
            f"{link('Report configuration', ctx.config)} · [Selected attempts and statistics](data.json)",
            "",
        ]
    )
    ctx.output(
        "data",
        {
            "puzzle_sha256": metrics["puzzle_sha256"],
            "overlap": overlap,
            "evaluations": rows,
            **({"total": total} if total is not None else {}),
        },
    )
    (ctx.output_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")


def accuracy(ctx, *, title: str = "Measured accuracy", **options) -> None:
    write_report(ctx, [ctx], title=title, **options)


def compare(ctx, *, evaluations: list[str], **options) -> None:
    if (
        not isinstance(evaluations, list)
        or not evaluations
        or len(set(evaluations)) != len(evaluations)
        or set(evaluations) - ctx.evaluations.keys()
    ):
        raise ValueError("Select distinct paired-grid evaluations from the plan")
    write_report(
        ctx,
        [ctx.evaluations[key] for key in evaluations],
        title=ctx.comparison_config["title"],
        **options,
    )


def merge(ctx, *, sources: list[Path]) -> set[Path]:
    """Only a complete prompt, matching observations and graded exports can be reused."""
    from recallbench.workflow_merge import combine_scores
    from recallbench.workflow_runtime import USAGE_FIELDS

    key = ctx.evaluation_config["id"]
    owner = ctx.evaluation.stages["render"]
    presentation = owner.options["presentation"]
    expected_meta, expected = rendered_prompt(
        ctx.stage_dir("generate") / "puzzle.json", presentation, key
    )
    selected = set()
    observations = {}
    source = None
    for root in sources:
        render_dir = root / "render"
        meta_path = render_dir / "presentation.json"
        scored = root / "score/scores.json"
        executed = root / "execute/observations.json"
        prompt = render_dir / "prompt.txt"
        if not (
            scored.exists()
            or executed.exists()
            or (root == ctx.results_dir and (meta_path.exists() or prompt.exists()))
        ):
            continue
        if not meta_path.is_file():
            raise ValueError(f"Missing grid presentation in {root}")
        meta = read_json(meta_path)
        if meta["evaluation"] != key and root != ctx.results_dir:
            continue
        if meta != expected_meta or prompt.read_bytes() != expected:
            raise ValueError(f"Incompatible grid rendering for {key} in {root}")
        if root == ctx.results_dir and not (scored.exists() or executed.exists()):
            continue
        if not scored.is_file() or not executed.is_file():
            raise ValueError(f"Incomplete grid evidence for {key} in {root}")
        if source is None:
            source = measurement(ctx, render_dir)
        by_id = {r["id"]: r for r in read_json(scored)}
        if not by_id or any(r["evaluation"] != key for r in by_id.values()):
            raise ValueError(f"Unexpected grid scores in {root}")
        selected.add(root)
        for observation in read_json(executed):
            row = by_id.pop(observation["id"], None)
            if row is None:
                raise ValueError(f"Unmatched grid observation in {root}")
            fields = (
                "id",
                "evaluation",
                "invocation",
                "sample_id",
                "presentation",
                "input_sha256",
                "prompt_sha256",
                "condition_revision",
                "repeat",
                "attempt",
                "seconds",
                "started_at_unix",
                *USAGE_FIELDS,
            )
            expected_row = {k: row[k] for k in fields}
            expected_row["status"] = (
                "succeeded" if row["correct"] is not None else row["status"]
            )
            if observation != expected_row:
                raise ValueError(f"Grid observation disagrees with score {row['id']}")
            observations[row["id"]] = observation
        if by_id:
            raise ValueError(f"Missing grid observations in {root}")
    if source is None or not selected - {ctx.results_dir}:
        return set()
    rows = combine_scores(
        ctx.output_dir / "score",
        [
            path / "score"
            for path in sources
            if path == ctx.results_dir or path in selected
        ],
        key=key,
        condition=source.condition,
        measurement=source.measurement_revision,
        samples={source.sample["id"]: source.sample},
        ordered=True,
    )
    if rows:
        render_dir = ctx.output_dir / "render"
        render_dir.mkdir()
        (render_dir / "prompt.txt").write_bytes(expected)
        json_write(render_dir / "presentation.json", expected_meta)
        (ctx.output_dir / "execute").mkdir()
        json_write(
            ctx.output_dir / "execute/observations.json",
            [observations[r["id"]] for r in rows],
        )
    return selected
