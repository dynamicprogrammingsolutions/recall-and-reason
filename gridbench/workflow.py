"""Arithmetic stage implementations using the structured loop-grid source."""

from __future__ import annotations

import csv
from dataclasses import asdict
from pathlib import Path

from recallbench.workflow import Context, digest, read_json
from recallbench.workflow_import import read_scored_run

from .loop import RECTANGULAR_VERSION, VERSION, LoopSpec, generate
from .loop_analyze import analyze as analyze_loop
from .loop_render import RENDERER_VERSION, expand, javascript_prompt, shuffle
from .loop_shape_variant_suite import freeze
from .loop_trace import analyze_trace
from .loop_trace_archive import _metrics
from .rectangle import formula_shape


VARIANTS = ("ordered", "shuffled")


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def csv_write(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def sample_record(sample_id, setting, seed, spec, variant, prompt, answer):
    return {
        "id": sample_id,
        "setting": setting,
        "seed": seed,
        "spec": asdict(spec),
        "presentation": f"{variant}-compact-js",
        "prompt": prompt,
        "prompt_sha256": digest(prompt.encode("utf8")),
        "answer": list(answer),
        "generator": VERSION
        if spec.width is None and spec.height is None
        else RECTANGULAR_VERSION,
        "renderer": RENDERER_VERSION,
    }


def generate_suite(ctx: Context, *, plan: str):
    recipe = read_json(ctx.path(plan))
    suite_specs(recipe)
    # This stage records the input. The render stage handles expansion and Node verification.
    ctx.output("generation", recipe)
    return {"directions": len(recipe["directions"])}


def render_suite(ctx: Context, *, node: str = "node"):
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(dir=ctx.workspace) as directory:
        suite = Path(directory) / "suite"
        recipe = ctx.input("generation")
        specs = suite_specs(recipe)
        rows, memberships = freeze(recipe, suite, node=node)
        records = []
        for row in rows:
            # The legacy CSV stores resolved dimensions. Retain the actual generator arguments.
            spec = specs[row["spec_id"]]
            for variant in VARIANTS:
                prompt = (suite / row[f"{variant}_prompt"]).read_text(encoding="utf8")
                records.append(
                    sample_record(
                        f"{row['id']}--{variant}-compact-js",
                        row["spec_id"],
                        row["seed"],
                        spec,
                        variant,
                        prompt,
                        map(int, row["answer"].split(",")),
                    )
                )
    ctx.output("samples.lock", records)
    ctx.output("memberships", memberships)
    return {"samples": len(rows), "renderings": len(records)}


def suite_specs(plan):
    import hashlib
    import json

    definitions = {}
    for direction in plan["directions"]:
        for item in direction["settings"]:
            if item.get("generation") is not None:
                raise ValueError("This stage accepts native sliding-window settings")
            spec = LoopSpec(**item["spec"])
            identity = json.dumps(
                {"spec": asdict(spec), "generation": None},
                sort_keys=True,
                separators=(",", ":"),
            )
            definitions[hashlib.sha256(identity.encode()).hexdigest()[:12]] = spec
    return definitions


def analyze(ctx: Context):
    samples, _ = read_scored_run(ctx.workspace, scores_required=False)
    results = []
    puzzles = {}
    for row in samples.values():
        spec = LoopSpec(**row["spec"])
        expected_version = (
            VERSION
            if spec.width is None and spec.height is None
            else RECTANGULAR_VERSION
        )
        if (row["generator"], row["renderer"]) != (expected_version, RENDERER_VERSION):
            raise ValueError(f"Unsupported frozen source version: {row['id']}")
        key = (spec, row["seed"])
        if key not in puzzles:
            puzzle = generate(spec, row["seed"])
            program = expand(puzzle)
            offline = analyze_loop(puzzle)
            shape = formula_shape(program)
            puzzles[key] = program, offline, shape
        program, offline, shape = puzzles[key]
        defer = row["presentation"] == "shuffled-compact-js"
        layout = shuffle(program, row["seed"]) if defer else program.definitions
        rendered = javascript_prompt(program, layout, defer=defer)
        if rendered.text != row["prompt"]:
            raise ValueError(f"Regenerated prompt mismatch: {row['id']}")
        trace = analyze_trace(program, rendered.source_lines)
        if list(trace.outputs) != row["answer"] or trace.outputs != offline.answer:
            raise ValueError(f"Answer key mismatch: {row['id']}")
        results.append(
            {
                "id": row["id"],
                "prompt_sha256": row["prompt_sha256"],
                **offline.metrics,
                **_metrics(trace.summary),
                "formula_depth": shape.depth,
                "peak_dependency_breadth": shape.breadth,
                "dependency_level_widths": shape.level_widths,
            }
        )
    ctx.output("metrics", results)
    return {"verified_renderings": len(results)}


def render_instances(ctx: Context, *, instances: list[dict], node: str = "node"):
    """Reproduce explicitly selected native grid instances with frozen identities."""
    import subprocess

    records = []
    for item in instances:
        spec = LoopSpec(**item["spec"])
        puzzle = generate(spec, item["seed"])
        program = expand(puzzle)
        variant = item["variant"]
        if variant not in VARIANTS:
            raise ValueError(f"Unknown grid presentation: {variant}")
        layout = (
            shuffle(program, item["seed"])
            if variant == "shuffled"
            else program.definitions
        )
        rendered = javascript_prompt(program, layout, defer=variant == "shuffled")
        answer = analyze_loop(puzzle).answer
        result = subprocess.run(
            [node, "-"],
            input=rendered.text.split("\n\n", 1)[1],
            text=True,
            capture_output=True,
            check=True,
            timeout=30,
        )
        if result.stdout.strip() != ",".join(map(str, answer)):
            raise ValueError(f"JavaScript answer mismatch: {item['id']}")
        record = sample_record(
            item["id"],
            item["setting"],
            item["seed"],
            spec,
            variant,
            rendered.text,
            answer,
        )
        if "metadata" in item:
            if not isinstance(item["metadata"], dict):
                raise ValueError("Instance metadata must be an object")
            record["metadata"] = item["metadata"]
        records.append(record)
    from recallbench.workflow_runtime import frozen_index

    frozen_index(records)
    if not records:
        raise ValueError("Select at least one grid instance")
    ctx.output("samples.lock", records)
    return {"verified_renderings": len(records)}
