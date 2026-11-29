"""Freeze ordered and shuffled variants for a deduplicated shape matrix."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
from dataclasses import asdict
from pathlib import Path

from .loop import LoopSpec, generate, pad_initial_context
from .loop_analyze import analyze
from .loop_render import expand, javascript_prompt, shuffle
from .loop_trace import analyze_trace


def _json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf8")


def _csv(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _logical_rows(program, spec: LoopSpec) -> dict[str, int]:
    return {
        definition.id: index // spec.columns - spec.window_rows + 1
        for index, definition in enumerate(program.definitions)
        if definition.constant is None
    }


def _flatten_work(trace, presentation: str) -> dict:
    return {
        f"{presentation}_work_{key}": value
        for key, value in trace.summary[f"{presentation}_work"].items()
    }


def freeze(
    plan: dict, out: Path, *, node: str = "node"
) -> tuple[list[dict], list[dict]]:
    out.mkdir(parents=True, exist_ok=False)
    for variant in ("ordered", "shuffled"):
        (out / variant).mkdir()
    _json(out / "plan.json", plan)
    unique: dict[str, tuple[LoopSpec, dict | None]] = {}
    memberships = []
    for direction in plan["directions"]:
        for order, item in enumerate(direction["settings"]):
            spec = LoopSpec(**item["spec"])
            generation = item.get("generation")
            density = (spec.calculations + 1) / spec.window_rows
            if density < plan["minimum_density"]:
                raise ValueError(
                    f"{direction['id']} {item['parameter']}: density below minimum"
                )
            key = json.dumps(
                {"spec": asdict(spec), "generation": generation},
                sort_keys=True,
                separators=(",", ":"),
            )
            digest = hashlib.sha256(key.encode()).hexdigest()[:12]
            unique.setdefault(digest, (spec, generation))
            memberships.append(
                {
                    "spec_id": digest,
                    "direction": direction["id"],
                    "direction_label": direction["label"],
                    "parameter_name": direction["parameter_name"],
                    "parameter": item["parameter"],
                    "order": order,
                }
            )
    points = []
    for spec_id, (spec, generation) in unique.items():
        for seed in plan["seeds"]:
            if generation is None:
                puzzle = generate(spec, seed)
            elif generation.get("kind") == "padded_context":
                base_height = int(generation["base_height"])
                base_spec = LoopSpec(
                    size=None,
                    width=spec.columns,
                    height=base_height,
                    calculations=spec.calculations,
                    repeat=spec.repeat,
                    modulus=spec.modulus,
                    rule_rows=spec.phases,
                    tail=spec.tail,
                )
                puzzle = pad_initial_context(
                    generate(base_spec, seed), spec.window_rows
                )
            else:
                raise ValueError(f"Unknown generation mode: {generation}")
            offline = analyze(puzzle)
            if offline.metrics["cycle_period_rows"] is not None or not any(
                offline.answer
            ):
                raise ValueError(f"Invalid point {spec_id} seed {seed}")
            program = expand(puzzle)
            logical = _logical_rows(program, spec)
            rendered = {
                "ordered": javascript_prompt(program, program.definitions, defer=False),
                "shuffled": javascript_prompt(
                    program, shuffle(program, seed), defer=True
                ),
            }
            traces = {
                variant: analyze_trace(
                    program, prompt.source_lines, logical_rows=logical
                )
                for variant, prompt in rendered.items()
            }
            if any(trace.outputs != offline.answer for trace in traces.values()):
                raise ValueError("Trace and evaluator disagree")
            point_id = f"{spec_id}-seed-{seed}"
            row = {
                "id": point_id,
                "spec_id": spec_id,
                "seed": seed,
                **asdict(spec),
                "width": spec.columns,
                "height": spec.window_rows,
                "generated_rows": spec.updates,
                "outputs": spec.columns,
                "reference_density": offline.metrics["mean_density"],
                "answer_path_cell_fraction": offline.metrics[
                    "answer_path_cell_fraction"
                ],
                "structurally_dead_computed_fraction": offline.metrics[
                    "structurally_dead_computed_fraction"
                ],
                "answer": ",".join(map(str, offline.answer)),
            }
            for variant, prompt in rendered.items():
                result = subprocess.run(
                    [node, "-"],
                    input=prompt.text.split("\n\n", 1)[1],
                    text=True,
                    capture_output=True,
                    check=True,
                    timeout=30,
                )
                if result.stdout.strip() != row["answer"]:
                    raise ValueError(f"Node disagrees for {point_id}/{variant}")
                path = out / variant / f"{point_id}.txt"
                path.write_text(prompt.text, encoding="utf8")
                trace = traces[variant]
                row[f"{variant}_prompt"] = str(path.relative_to(out))
                row[f"{variant}_prompt_sha256"] = hashlib.sha256(
                    prompt.text.encode()
                ).hexdigest()
                row[f"{variant}_listed_operations"] = trace.summary["listed"]
                row[f"{variant}_traced_operations"] = trace.summary["traced"]
                row[f"{variant}_sensitive_operations"] = trace.summary["sensitive"]
                for fraction in (
                    "traced_fraction_of_listed",
                    "sensitive_fraction_of_listed",
                    "sensitive_fraction_of_traced",
                ):
                    row[f"{variant}_{fraction}"] = trace.summary[fraction]
                row[f"{variant}_dependency_depth"] = trace.summary["dependency_depth"]
                for metric in (
                    "open_formulas",
                    "retrieved_results",
                    "source_span",
                    "solution_span",
                ):
                    stats = trace.summary["all_trace_stats"][metric]
                    row[f"{variant}_mean_{metric}"] = stats["mean"]
                    row[f"{variant}_peak_{metric}"] = stats["peak"]
                    row[f"{variant}_cumulative_{metric}"] = stats["sum"]
                row[f"{variant}_cumulative_retrieval_distance"] = trace.summary[
                    "cumulative_retrieval_distance"
                ]
                row[f"{variant}_sensitive_cumulative_retrieval_distance"] = (
                    trace.summary["sensitive_cumulative_retrieval_distance"]
                )
                row.update(_flatten_work(trace, variant))
            points.append(row)
    _csv(out / "points.csv", points)
    _csv(out / "memberships.csv", memberships)
    _json(
        out / "summary.json",
        {
            "directions": len(plan["directions"]),
            "direction_settings": len(memberships),
            "unique_settings": len(unique),
            "seeds": len(plan["seeds"]),
            "unique_points": len(points),
            "prompt_variants": len(points) * 2,
            "shuffled_model_calls_at_three_repeats": len(points) * 3,
        },
    )
    return points, memberships


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--node", default="node")
    args = parser.parse_args()
    points, memberships = freeze(
        json.loads(args.plan.read_text(encoding="utf8")), args.out, node=args.node
    )
    print(
        f"Verified {len(points)} abstract points, {len(points) * 2} prompts, "
        f"{len(memberships)} direction settings"
    )


if __name__ == "__main__":
    main()
