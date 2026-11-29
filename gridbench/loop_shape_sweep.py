"""Generate and chart natural sliding-window shape sweeps without model calls."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
from collections import defaultdict
from html import escape
from math import log
from pathlib import Path
from statistics import mean

from .loop import LoopSpec, generate
from .loop_analyze import analyze
from .loop_render import expand, javascript_prompt
from .loop_trace import analyze_trace
from .plot import txt

COLORS = (
    "#3b6f98",
    "#a1602c",
    "#547f63",
    "#8c5b9d",
    "#b3465d",
    "#667085",
    "#07827a",
)


def _write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf8")


def _write_csv(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def settings(plan: dict) -> list[dict]:
    expanded = []
    for sweep in plan["sweeps"]:
        if "settings" in sweep:
            items = sweep["settings"]
        else:
            items = []
            for value in sweep["values"]:
                spec = {**sweep["base"], sweep["vary"]: value}
                items.append({"parameter": value, "spec": spec})
        for item in items:
            spec = LoopSpec(**item["spec"])
            density = (spec.calculations + 1) / spec.window_rows
            if density < plan["minimum_density"]:
                raise ValueError(
                    f"{sweep['id']} {item['parameter']}: density {density:.3f} is below the configured minimum"
                )
            expanded.append(
                {
                    "sweep": sweep["id"],
                    "label": sweep["label"],
                    "parameter_name": sweep["parameter_name"],
                    "parameter": item["parameter"],
                    "baseline": item.get("baseline", False),
                    "spec": spec,
                }
            )
    return expanded


def _logical_rows(program, spec: LoopSpec) -> dict[str, int]:
    return {
        definition.id: index // spec.columns - spec.window_rows + 1
        for index, definition in enumerate(program.definitions)
        if definition.constant is None
    }


def _measure(setting: dict, seed: int, prompt_dir: Path, node: str) -> dict:
    spec: LoopSpec = setting["spec"]
    puzzle = generate(spec, seed)
    analysis = analyze(puzzle)
    if analysis.metrics["cycle_period_rows"] is not None:
        raise ValueError(
            f"Cycle detected for {setting['sweep']} {setting['parameter']} seed {seed}"
        )
    if not any(analysis.answer):
        raise ValueError(
            f"All-zero output for {setting['sweep']} {setting['parameter']} seed {seed}"
        )
    program = expand(puzzle)
    rendered = javascript_prompt(program, program.definitions, defer=False)
    trace = analyze_trace(
        program,
        rendered.source_lines,
        logical_rows=_logical_rows(program, spec),
    )
    if trace.outputs != analysis.answer:
        raise ValueError("Trace and sliding-window evaluator disagree")
    result = subprocess.run(
        [node, "-"],
        input=rendered.text.split("\n\n", 1)[1],
        text=True,
        capture_output=True,
        check=True,
        timeout=30,
    )
    expected = ",".join(map(str, trace.outputs))
    if result.stdout.strip() != expected:
        raise ValueError("Node and analyzer disagree")
    name = f"{setting['sweep']}-{setting['parameter']}-seed-{seed}"
    (prompt_dir / f"{name}.txt").write_text(rendered.text, encoding="utf8")
    summary = trace.summary
    metrics = analysis.metrics
    return {
        "id": name,
        "sweep": setting["sweep"],
        "label": setting["label"],
        "parameter_name": setting["parameter_name"],
        "parameter": setting["parameter"],
        "baseline": setting["baseline"],
        "seed": seed,
        "size": spec.size,
        "width": spec.columns,
        "height": spec.window_rows,
        "repeat": spec.repeat,
        "tail": spec.tail,
        "calculations": spec.calculations,
        "generated_rows": spec.updates,
        "outputs": spec.columns,
        "reference_density": metrics["mean_density"],
        "reference_slots_per_phase": metrics["reference_slots_per_phase"],
        "window_capacity": metrics["window_capacity"],
        "answer_path_cell_fraction": metrics["answer_path_cell_fraction"],
        "structurally_dead_computed_fraction": metrics[
            "structurally_dead_computed_fraction"
        ],
        "listed_operations": summary["listed"],
        "traced_operations": summary["traced"],
        "sensitive_operations": summary["sensitive"],
        "traced_fraction_of_listed": summary["traced_fraction_of_listed"],
        "sensitive_fraction_of_listed": summary["sensitive_fraction_of_listed"],
        "sensitive_fraction_of_traced": summary["sensitive_fraction_of_traced"],
        "dependency_depth": summary["dependency_depth"],
        "mean_open_formulas": summary["all_trace_stats"]["open_formulas"]["mean"],
        "peak_open_formulas": summary["all_trace_stats"]["open_formulas"]["peak"],
        "mean_source_span": summary["all_trace_stats"]["source_span"]["mean"],
        "mean_solution_span": summary["all_trace_stats"]["solution_span"]["mean"],
        "answer": expected,
        "prompt": f"prompts/{name}.txt",
    }


def aggregate(rows: list[dict]) -> list[dict]:
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for row in rows:
        grouped[(row["sweep"], str(row["parameter"]))].append(row)
    out = []
    measures = (
        "reference_density",
        "answer_path_cell_fraction",
        "structurally_dead_computed_fraction",
        "listed_operations",
        "traced_operations",
        "sensitive_operations",
        "traced_fraction_of_listed",
        "sensitive_fraction_of_listed",
        "sensitive_fraction_of_traced",
        "dependency_depth",
        "mean_open_formulas",
        "peak_open_formulas",
        "mean_source_span",
        "mean_solution_span",
    )
    for group in grouped.values():
        first = group[0]
        row = {
            key: first[key]
            for key in (
                "sweep",
                "label",
                "parameter_name",
                "parameter",
                "baseline",
                "width",
                "height",
                "repeat",
                "tail",
                "calculations",
                "generated_rows",
                "outputs",
            )
        }
        row["samples"] = len(group)
        row.update(
            {f"mean_{key}": mean(float(v[key]) for v in group) for key in measures}
        )
        out.append(row)
    order = {row["sweep"]: i for i, row in enumerate(rows)}
    return sorted(out, key=lambda row: (order[row["sweep"]], float(row["parameter"])))


def _density_marker(x: float, y: float, density: float, color: str, title: str) -> str:
    label = f"<title>{escape(title)}</title>"
    if density >= 0.999:
        return (
            f'<path d="M{x:g},{y-5.5:g}l5.5,5.5l-5.5,5.5l-5.5,-5.5Z" '
            f'fill="{color}" stroke="white">{label}</path>'
        )
    if density >= 0.749:
        return (
            f'<rect x="{x-4.8:g}" y="{y-4.8:g}" width="9.6" height="9.6" '
            f'rx="1" fill="{color}" stroke="white">{label}</rect>'
        )
    return f'<circle cx="{x:g}" cy="{y:g}" r="5.2" fill="{color}" stroke="white">{label}</circle>'


def chart(rows: list[dict]) -> str:
    sweeps = list(dict.fromkeys(row["sweep"] for row in rows))
    labels = {row["sweep"]: row["label"] for row in rows}
    columns = 2
    panel_width, panel_height = 470, 350
    width = columns * panel_width + 24
    height = 108 + ((len(sweeps) + columns - 1) // columns) * panel_height + 24
    left, right, top, bottom = 66, 444, 70, 296
    x_values = [
        row["sensitive_operations"] for row in rows if row["sensitive_operations"] > 0
    ]
    x_min = max(1, min(x_values) * 0.8)
    x_max = max(x_values) * 1.25
    y_max = max(5, int(max(row["mean_open_formulas"] for row in rows) / 5 + 1) * 5)

    def px(value: float) -> float:
        return left + (right - left) * log(value / x_min) / log(x_max / x_min)

    def py(value: float) -> float:
        return bottom - (bottom - top) * value / y_max

    content = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Natural sliding-window shape sweeps">',
        f'<rect width="{width}" height="{height}" fill="#edf3f8"/>',
        '<g font-family="system-ui,Arial,sans-serif">',
        txt(22, 35, "Natural sliding-window parameter sweeps", size=25, weight=700),
        txt(
            22,
            59,
            "Output-sensitive operations × mean open formulas · shared axes · three seeds per setting",
            size=13,
        ),
        _density_marker(32, 85, 0.5, "#566176", "50% density"),
        txt(43, 89, "50% density", size=11),
        _density_marker(151, 85, 0.75, "#566176", "75% density"),
        txt(162, 89, "75% density", size=11),
        _density_marker(270, 85, 1.0, "#566176", "100% density"),
        txt(281, 89, "100% density", size=11),
    ]
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[row["sweep"]].append(row)
    for index, sweep in enumerate(sweeps):
        color = COLORS[index % len(COLORS)]
        ox = 12 + (index % columns) * panel_width
        oy = 102 + (index // columns) * panel_height
        content.extend(
            (
                f'<g transform="translate({ox},{oy})">',
                '<rect width="458" height="338" rx="10" fill="white" stroke="#dce5ed"/>',
                txt(16, 27, labels[sweep], size=18, weight=700),
                f'<rect x="{left}" y="{top}" width="{right-left}" height="{bottom-top}" fill="#f7fafc" stroke="#dce5ed"/>',
            )
        )
        for tick in (4, 8, 16, 32, 64, 128, 256, 512):
            if x_min <= tick <= x_max:
                x = px(tick)
                content.extend(
                    (
                        f'<path d="M{x:g},{top}V{bottom}" stroke="#e0e8ef"/>',
                        txt(x, bottom + 15, str(tick), size=10, anchor="middle"),
                    )
                )
        for tick in range(0, y_max + 1, 5):
            y = py(tick)
            content.extend(
                (
                    f'<path d="M{left},{y:g}H{right}" stroke="#e0e8ef"/>',
                    txt(left - 5, y + 3, str(tick), size=10, anchor="end"),
                )
            )
        settings_by_parameter: dict[str, list[dict]] = defaultdict(list)
        for row in grouped[sweep]:
            settings_by_parameter[str(row["parameter"])].append(row)
        means = []
        for parameter, points in settings_by_parameter.items():
            mx = mean(row["sensitive_operations"] for row in points)
            my = mean(row["mean_open_formulas"] for row in points)
            means.append((float(parameter), mx, my, parameter, points[0]["baseline"]))
            for row in points:
                title = (
                    f"{row['parameter_name']} {parameter} · seed {row['seed']} · "
                    f"{row['sensitive_operations']} sensitive · "
                    f"{row['mean_open_formulas']:.3f} mean open · "
                    f"{row['reference_density']:.0%} density"
                )
                content.append(
                    _density_marker(
                        px(row["sensitive_operations"]),
                        py(row["mean_open_formulas"]),
                        row["reference_density"],
                        color,
                        title,
                    )
                )
        means.sort()
        content.append(
            '<path d="'
            + " ".join(
                ("M" if i == 0 else "L") + f"{px(x):g},{py(y):g}"
                for i, (_, x, y, _, _) in enumerate(means)
            )
            + f'" fill="none" stroke="{color}" stroke-width="2"/>'
        )
        for _, x, y, parameter, baseline in means:
            content.extend(
                (
                    f'<circle cx="{px(x):g}" cy="{py(y):g}" r="7" fill="none" stroke="{"#111827" if baseline else color}" stroke-width="1.8"/>',
                    txt(px(x) + 8, py(y) - 7, parameter, size=10),
                )
            )
        content.extend(
            (
                txt(
                    (left + right) / 2,
                    325,
                    "Output-sensitive operations (log scale)",
                    size=11,
                    anchor="middle",
                    weight=600,
                ),
                '<g transform="translate(18 184) rotate(-90)">',
                txt(0, 0, "Mean open formulas", size=11, anchor="middle", weight=600),
                "</g></g>",
            )
        )
    return "\n".join((*content, "</g></svg>", ""))


def freeze(
    plan: dict, out: Path, *, node: str = "node"
) -> tuple[list[dict], list[dict]]:
    out.mkdir(parents=True, exist_ok=False)
    prompt_dir = out / "prompts"
    prompt_dir.mkdir()
    _write_json(out / "plan.json", plan)
    rows = [
        _measure(setting, seed, prompt_dir, node)
        for setting in settings(plan)
        for seed in plan["seeds"]
    ]
    means = aggregate(rows)
    _write_csv(out / "points.csv", rows)
    _write_csv(out / "setting-means.csv", means)
    (out / "work-vs-open-formulas.svg").write_text(chart(rows), encoding="utf8")
    return rows, means


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--node", default="node")
    args = parser.parse_args()
    rows, means = freeze(
        json.loads(args.plan.read_text(encoding="utf8")), args.out, node=args.node
    )
    print(f"Verified {len(rows)} prompts across {len(means)} settings in {args.out}")


if __name__ == "__main__":
    main()
