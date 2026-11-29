"""Consolidate multi-wave shape results and report work/accuracy relationships."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean


def _read(path: Path) -> list[dict]:
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def _write(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _rank(values: list[float]) -> list[float]:
    ordered = sorted((value, index) for index, value in enumerate(values))
    ranks = [0.0] * len(values)
    start = 0
    while start < len(ordered):
        end = start
        while end + 1 < len(ordered) and ordered[end + 1][0] == ordered[start][0]:
            end += 1
        rank = (start + end) / 2
        for index in range(start, end + 1):
            ranks[ordered[index][1]] = rank
        start = end + 1
    return ranks


def _spearman(left: list[float], right: list[float]) -> float:
    x, y = _rank(left), _rank(right)
    x_mean, y_mean = mean(x), mean(y)
    denominator = math.sqrt(
        sum((value - x_mean) ** 2 for value in x)
        * sum((value - y_mean) ** 2 for value in y)
    )
    if not denominator:
        return 0.0
    return (
        sum(
            (x_value - x_mean) * (y_value - y_mean)
            for x_value, y_value in zip(x, y, strict=True)
        )
        / denominator
    )


def _average(rows: list[dict], key: str) -> float:
    return mean(float(row[key]) for row in rows)


METRICS = {
    "listed_operations": "shuffled_listed_operations",
    "traced_operations": "shuffled_traced_operations",
    "sensitive_operations": "shuffled_sensitive_operations",
    "formula_evaluations": "shuffled_work_formula_evaluations",
    "dependency_expansions": "shuffled_work_dependency_expansions",
    "binary_operations": "shuffled_work_binary_operations",
    "operand_reads": "shuffled_work_operand_reads",
    "result_bindings": "shuffled_work_result_bindings",
    "cache_retrievals": "shuffled_work_cache_retrievals",
    "continuation_resumes": "shuffled_work_continuation_resumes",
    "output_writes": "shuffled_work_output_writes",
    "shuffled_total_work": "shuffled_work_estimated_total_work",
    "ordered_total_work": "ordered_work_estimated_total_work",
    "dependency_depth": "shuffled_dependency_depth",
    "mean_open_formulas": "shuffled_mean_open_formulas",
    "peak_open_formulas": "shuffled_peak_open_formulas",
    "cumulative_open_formulas": "shuffled_cumulative_open_formulas",
    "cumulative_retrieved_results": "shuffled_cumulative_retrieved_results",
    "mean_source_span": "shuffled_mean_source_span",
    "mean_solution_span": "shuffled_mean_solution_span",
    "cumulative_retrieval_distance": "shuffled_cumulative_retrieval_distance",
}

CANDIDATES = {
    "cache_retrievals": lambda row: float(row["shuffled_work_cache_retrievals"]),
    "cumulative_open_formulas": lambda row: float(
        row["shuffled_cumulative_open_formulas"]
    ),
    "cumulative_retrieved_results": lambda row: float(
        row["shuffled_cumulative_retrieved_results"]
    ),
    "sensitive_operations": lambda row: float(row["shuffled_sensitive_operations"]),
    "normative_action_work": lambda row: float(
        row["shuffled_work_estimated_total_work"]
    ),
    "normative_plus_cumulative_open": lambda row: float(
        row["shuffled_work_estimated_total_work"]
    )
    + float(row["shuffled_cumulative_open_formulas"]),
    "normative_times_mean_open": lambda row: float(
        row["shuffled_work_estimated_total_work"]
    )
    * float(row["shuffled_mean_open_formulas"]),
    "sensitive_times_mean_open": lambda row: float(row["shuffled_sensitive_operations"])
    * float(row["shuffled_mean_open_formulas"]),
}


def consolidate(suite: Path, waves: list[Path], out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    points = {row["id"]: row for row in _read(suite / "points.csv")}
    memberships = _read(suite / "memberships.csv")
    attempts = []
    for wave in waves:
        attempts.extend(_read(wave / "attempt-scores.csv"))
    if len({(row["id"], row["run_repeat"]) for row in attempts}) != len(attempts):
        raise ValueError("Duplicate point/repeat results across waves")
    if any(row["correct"] == "" for row in attempts):
        raise ValueError("Unscored attempts remain")
    if any(
        row["auth_mode"] != "api" or row["service_tier"] != "flex" for row in attempts
    ):
        raise ValueError("Unexpected route in scored attempts")
    by_point: dict[str, list[dict]] = defaultdict(list)
    for row in attempts:
        by_point[row["id"]].append(row)
    point_results = []
    for point_id, group in by_point.items():
        source = points[point_id]
        correct = sum(row["correct"] == "True" for row in group)
        successful = [row for row in group if row["correct"] == "True"]
        point_results.append(
            {
                **source,
                "correct_attempts": correct,
                "scored_attempts": len(group),
                "majority_solved": correct >= 2,
                "accuracy": correct / len(group),
                "mean_reasoning_tokens": mean(
                    float(row["reasoning_tokens"]) for row in group
                ),
                "mean_success_reasoning_tokens": (
                    mean(float(row["reasoning_tokens"]) for row in successful)
                    if successful
                    else None
                ),
                "estimated_cost_usd": sum(
                    float(row["estimated_cost_usd"]) for row in group
                ),
            }
        )
    point_by_spec: dict[str, list[dict]] = defaultdict(list)
    for row in point_results:
        point_by_spec[row["spec_id"]].append(row)
    settings = []
    for member in memberships:
        group = point_by_spec[member["spec_id"]]
        if not group:
            continue
        attempt_group = [row for point in group for row in by_point[point["id"]]]
        successful = [row for row in attempt_group if row["correct"] == "True"]
        first = group[0]
        setting = {
            **member,
            "width": first["width"],
            "height": first["height"],
            "repeat": first["repeat"],
            "calculations": first["calculations"],
            "generated_rows": first["generated_rows"],
            "outputs": first["outputs"],
            "reference_density": _average(group, "reference_density"),
            "answer_path_cell_fraction": _average(group, "answer_path_cell_fraction"),
            "structurally_dead_computed_fraction": _average(
                group, "structurally_dead_computed_fraction"
            ),
            "points_solved": sum(row["majority_solved"] for row in group),
            "points_total": len(group),
            "raw_correct_attempts": sum(
                row["correct"] == "True" for row in attempt_group
            ),
            "raw_scored_attempts": len(attempt_group),
            "mean_reasoning_tokens": mean(
                float(row["reasoning_tokens"]) for row in attempt_group
            ),
            "mean_success_reasoning_tokens": (
                mean(float(row["reasoning_tokens"]) for row in successful)
                if successful
                else None
            ),
            "estimated_cost_usd": sum(
                float(row["estimated_cost_usd"]) for row in attempt_group
            ),
        }
        for label, key in METRICS.items():
            setting[label] = _average(group, key)
        setting["normative_plus_cumulative_open"] = (
            setting["shuffled_total_work"] + setting["cumulative_open_formulas"]
        )
        settings.append(setting)
    correlations = []
    for label, key in METRICS.items():
        correlations.append(
            {
                "metric": label,
                "source_field": key,
                "deferred": label == "cumulative_retrieval_distance",
                "accuracy_spearman": _spearman(
                    [float(row[key]) for row in point_results],
                    [float(row["accuracy"]) for row in point_results],
                ),
                "reasoning_tokens_spearman": _spearman(
                    [float(row[key]) for row in point_results],
                    [float(row["mean_reasoning_tokens"]) for row in point_results],
                ),
            }
        )
    _write(out / "combined-attempt-results.csv", attempts)
    _write(out / "combined-point-results.csv", point_results)
    _write(out / "combined-setting-results.csv", settings)
    _write(out / "metric-correlations.csv", correlations)
    direction_correlations = _direction_correlations(
        point_results, memberships, by_point
    )
    _write(out / "direction-correlations.csv", direction_correlations)
    summary = {
        "model": "gpt-6-luna",
        "effort": "medium",
        "auth_mode": "api",
        "service_tier": "flex",
        "attempts": len(attempts),
        "points": len(point_results),
        "settings": len({row["spec_id"] for row in settings}),
        "correct_attempts": sum(row["correct"] == "True" for row in attempts),
        "estimated_cost_usd": sum(float(row["estimated_cost_usd"]) for row in attempts),
    }
    (out / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf8"
    )
    _charts(point_results, memberships, out)
    (out / "report.md").write_text(
        _report(summary, settings, correlations, direction_correlations),
        encoding="utf8",
    )
    return summary


def _direction_correlations(
    points: list[dict],
    memberships: list[dict],
    attempts: dict[str, list[dict]],
) -> list[dict]:
    point_by_spec: dict[str, list[dict]] = defaultdict(list)
    for point in points:
        point_by_spec[point["spec_id"]].append(point)
    rows = []
    for direction in dict.fromkeys(row["direction"] for row in memberships):
        specs = {row["spec_id"] for row in memberships if row["direction"] == direction}
        selected = [point for spec in specs for point in point_by_spec[spec]]
        successful = [
            (point, attempt)
            for point in selected
            for attempt in attempts[point["id"]]
            if attempt["correct"] == "True"
        ]
        for metric, value in CANDIDATES.items():
            rows.append(
                {
                    "direction": direction,
                    "metric": metric,
                    "point_count": len(selected),
                    "successful_attempt_count": len(successful),
                    "accuracy_spearman": _spearman(
                        [value(point) for point in selected],
                        [float(point["accuracy"]) for point in selected],
                    ),
                    "successful_reasoning_tokens_spearman": _spearman(
                        [value(point) for point, _ in successful],
                        [
                            float(attempt["reasoning_tokens"])
                            for _, attempt in successful
                        ],
                    ),
                }
            )
    return rows


def _charts(points: list[dict], memberships: list[dict], out: Path) -> None:
    import matplotlib.pyplot as plt  # pyright: ignore[reportMissingImports]

    directions = list(dict.fromkeys(row["direction"] for row in memberships))
    labels = {row["direction"]: row["direction_label"] for row in memberships}
    spec_directions: dict[str, list[str]] = defaultdict(list)
    for row in memberships:
        spec_directions[row["spec_id"]].append(row["direction"])
    for name, x_key, x_label in (
        (
            "work-vs-reasoning",
            "shuffled_work_estimated_total_work",
            "Shuffled estimated total work",
        ),
        (
            "sensitive-vs-reasoning",
            "shuffled_sensitive_operations",
            "Output-sensitive operations",
        ),
    ):
        figure, axes = plt.subplots(3, 2, figsize=(12, 14), constrained_layout=True)
        for axis, direction in zip(axes.flat, directions, strict=True):
            rows = [
                row for row in points if direction in spec_directions[row["spec_id"]]
            ]
            for solved, color, marker, label in (
                (True, "#007c66", "o", "Majority solved"),
                (False, "#b52f46", "s", "Majority failed"),
            ):
                subset = [row for row in rows if row["majority_solved"] is solved]
                axis.scatter(
                    [float(row[x_key]) for row in subset],
                    [float(row["mean_reasoning_tokens"]) for row in subset],
                    c=color,
                    marker=marker,
                    label=label,
                    alpha=0.85,
                )
            axis.set_xscale("log")
            axis.set_yscale("log")
            axis.set_title(labels[direction])
            axis.set_xlabel(x_label)
            axis.set_ylabel("Mean reasoning tokens")
            axis.grid(True, which="both", alpha=0.22)
            axis.legend(fontsize=8)
        figure.suptitle("GPT-6 Luna medium · shuffled shape directions", fontsize=16)
        figure.savefig(out / f"{name}.png", dpi=180)
        figure.savefig(out / f"{name}.svg")
        plt.close(figure)


def _report(
    summary: dict,
    settings: list[dict],
    correlations: list[dict],
    direction_correlations: list[dict],
) -> str:
    lines = [
        "# Shuffled six-direction GPT-6 Luna results",
        "",
        "All points used three isolated runs. A point is solved when at least two "
        "runs are exact. Cumulative retrieval distance is shown as a deferred "
        "diagnostic and is not used in the correlation conclusions.",
        "",
        "## Summary",
        "",
        f"- Attempts: {summary['attempts']}",
        f"- Correct attempts: {summary['correct_attempts']}",
        f"- Unique points: {summary['points']}",
        f"- Unique settings: {summary['settings']}",
        f"- Estimated cost: ${summary['estimated_cost_usd']:.6f}",
        "- Route: API Flex",
        "",
    ]
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in settings:
        grouped[row["direction"]].append(row)
    for direction, rows in grouped.items():
        rows.sort(key=lambda row: int(row["order"]))
        lines.extend(
            (
                f"## {rows[0]['direction_label']}",
                "",
                "| Setting | W×H | R/C | Rows/O | Density | L/T/S | "
                "Vector F/D/A/E/B/R/C/O | Work ord/shuf |",
                "|---:|---:|---:|---:|---:|---:|---:|---:|",
            )
        )
        for row in rows:
            vector = "/".join(
                str(round(row[key]))
                for key in (
                    "formula_evaluations",
                    "dependency_expansions",
                    "binary_operations",
                    "operand_reads",
                    "result_bindings",
                    "cache_retrievals",
                    "continuation_resumes",
                    "output_writes",
                )
            )
            lines.append(
                f"| {row['parameter']} | {row['width']}×{row['height']} | "
                f"{row['repeat']}/{row['calculations']} | "
                f"{row['generated_rows']}/{row['outputs']} | "
                f"{row['reference_density']:.0%} | "
                f"{row['listed_operations']:.0f}/{row['traced_operations']:.1f}/"
                f"{row['sensitive_operations']:.1f} | {vector} | "
                f"{row['ordered_total_work']:.1f}/{row['shuffled_total_work']:.1f} |"
            )
        lines.extend(
            (
                "",
                "| Setting | Depth | Open mean/peak/sum | Retrieved sum | "
                "Source/Solution span | Retrieval distance† | Points | Raw | "
                "Reasoning correct/all | Cost |",
                "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
            )
        )
        for row in rows:
            successful_reasoning = (
                "—"
                if row["mean_success_reasoning_tokens"] is None
                else f"{row['mean_success_reasoning_tokens']:,.0f}"
            )
            lines.append(
                f"| {row['parameter']} | {row['dependency_depth']:.1f} | "
                f"{row['mean_open_formulas']:.2f}/{row['peak_open_formulas']:.1f}/"
                f"{row['cumulative_open_formulas']:.1f} | "
                f"{row['cumulative_retrieved_results']:.1f} | "
                f"{row['mean_source_span']:.1f}/{row['mean_solution_span']:.1f} | "
                f"{row['cumulative_retrieval_distance']:.1f} | "
                f"{row['points_solved']}/{row['points_total']} | "
                f"{row['raw_correct_attempts']}/{row['raw_scored_attempts']} | "
                f"{successful_reasoning}/{row['mean_reasoning_tokens']:,.0f} | "
                f"${row['estimated_cost_usd']:.4f} |"
            )
        lines.append("")
    ranked = sorted(
        (row for row in correlations if not row["deferred"]),
        key=lambda row: abs(row["accuracy_spearman"]),
        reverse=True,
    )
    lines.extend(
        (
            "## Exploratory pooled correlations",
            "",
            "These point-level Spearman correlations are descriptive. The generated "
            "metrics are strongly collinear and do not establish causality.",
            "",
            "| Metric | Accuracy ρ | Reasoning-token ρ |",
            "|---|---:|---:|",
        )
    )
    for row in ranked:
        lines.append(
            f"| {row['metric']} | {row['accuracy_spearman']:.3f} | "
            f"{row['reasoning_tokens_spearman']:.3f} |"
        )
    lines.extend(
        (
            "",
            "## Per-direction correlations",
            "",
            "Reasoning-token correlations below use correct attempts only.",
            "",
            "| Direction | Metric | Accuracy ρ | Successful-token ρ | Correct n |",
            "|---|---|---:|---:|---:|",
        )
    )
    labels = {row["direction"]: row["direction_label"] for row in settings}
    by_direction: dict[str, list[dict]] = defaultdict(list)
    for row in direction_correlations:
        by_direction[row["direction"]].append(row)
    for direction, rows in by_direction.items():
        best_accuracy = max(rows, key=lambda row: abs(row["accuracy_spearman"]))
        best_tokens = max(
            rows,
            key=lambda row: abs(row["successful_reasoning_tokens_spearman"]),
        )
        chosen = [best_accuracy]
        if best_tokens["metric"] != best_accuracy["metric"]:
            chosen.append(best_tokens)
        for row in chosen:
            lines.append(
                f"| {labels[direction]} | {row['metric']} | "
                f"{row['accuracy_spearman']:.3f} | "
                f"{row['successful_reasoning_tokens_spearman']:.3f} | "
                f"{row['successful_attempt_count']} |"
            )
    lines.extend(
        (
            "",
            "† Retrieval distance is recorded for the later controlled-distance "
            "experiment and is not interpreted here.",
            "",
        )
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path, required=True)
    parser.add_argument("--wave", type=Path, action="append", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(consolidate(args.suite, args.wave, args.out), indent=2))


if __name__ == "__main__":
    main()
