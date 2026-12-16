"""Prepare, measure and compare presentations of one shared program."""

import os
from dataclasses import asdict
from pathlib import Path
from urllib.parse import quote

from gridbench.loop import LoopSpec, generate as generate_loop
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


def render(ctx, *, presentation: str, source_stage: str = "generate") -> None:
    source = ctx.stage_dir(source_stage) / "puzzle.json"
    puzzle = read_json(source)
    program = read_program(puzzle)
    layout = shuffle(program, puzzle["seed"])
    if presentation == "positional-table":
        prompt = table_prompt(program, layout)
    elif presentation == "javascript":
        prompt = javascript_prompt(program, layout, defer=True).text
    else:
        raise ValueError(f"Unknown grid presentation: {presentation}")

    evaluation_id = ctx.evaluation_config["id"]
    metadata = ctx.output_dir / "presentation.json"
    if metadata.exists() and read_json(metadata)["evaluation"] != evaluation_id:
        raise ValueError(
            "This grid renderer uses one prompt per directory. Include {evaluation} in the results path."
        )
    payload = prompt.encode("utf-8")
    (ctx.output_dir / "prompt.txt").write_bytes(payload)
    json_write(
        metadata,
        {
            "evaluation": evaluation_id,
            "puzzle_id": puzzle["id"],
            "puzzle_sha256": digest(source.read_bytes()),
            "presentation": VARIANTS[presentation],
            "renderer": RENDERER_VERSION,
            "prompt_sha256": digest(payload),
        },
    )


def measurement(ctx) -> PromptMeasurement:
    key = ctx.evaluation_config["id"]
    rendered = ctx.stage_dir("render", evaluation=key)
    metadata = read_json(rendered / "presentation.json")
    source = ctx.stage_dir("generate") / "puzzle.json"
    puzzle = read_json(source)
    if metadata["evaluation"] != key or metadata["puzzle_sha256"] != digest(
        source.read_bytes()
    ):
        raise ValueError(
            "Rendered grid does not match the selected evaluation and input"
        )
    return PromptMeasurement.from_sample(
        ctx,
        {
            "id": metadata["puzzle_id"],
            "presentation": metadata["presentation"],
            "input_sha256": metadata["puzzle_sha256"],
            "prompt": (rendered / "prompt.txt").read_bytes().decode("utf-8"),
            "prompt_sha256": metadata["prompt_sha256"],
            "answer": puzzle["answer"],
        },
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
    span = None
    prompt_sha256 = renderer = revision = None
    rendered = ctx.stage_dir("render", evaluation=key)
    if (rendered / "presentation.json").exists():
        source = measurement(ctx)
        if (
            source.sample["presentation"] != presentation
            or source.sample["id"] != puzzle["id"]
        ):
            raise ValueError(
                f"Saved presentation differs from the configuration for {key}"
            )
        renderer = read_json(rendered / "presentation.json")["renderer"]
        prompt_sha256 = source.sample["prompt_sha256"]
        revision = source.revision
        span = peak_span(puzzle, presentation, source.sample["prompt"])
        attempts = [
            row
            for row in source.compatible_scores(include_superseded=True)
            if 1 <= row["repeat"] <= target
        ]
    elif (ctx.stage_dir("score", evaluation=key) / "scores.json").exists() or (
        rendered / "prompt.txt"
    ).exists():
        raise ValueError(f"Missing presentation metadata for {key}")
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
        "condition_revision": revision,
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
                f"`{row['presentation']}` · renderer `{renderer}` · {row['model']} · requested effort {row['requested_effort']} · observed effort {effort} · recorded route {routes}",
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
