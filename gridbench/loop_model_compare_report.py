"""Compare several models on one frozen multi-direction loop suite."""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean


def _read(path: Path) -> list[dict]:
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def _write(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        writer.writerows(rows)


def report(source: Path, runs: dict[str, Path], out: Path) -> tuple[list[dict], dict]:
    out.mkdir(parents=True, exist_ok=True)
    points = _read(source / "points.csv")
    point_ids = {point["id"] for point in points}
    memberships = _read(source / "memberships.csv")
    by_spec: dict[str, list[dict]] = defaultdict(list)
    for point in points:
        by_spec[point["spec_id"]].append(point)
    rows = []
    totals = {}
    for label, path in runs.items():
        attempts = [
            row for row in _read(path / "attempt-scores.csv") if row["id"] in point_ids
        ]
        by_point: dict[str, list[dict]] = defaultdict(list)
        for attempt in attempts:
            by_point[attempt["id"]].append(attempt)
        if len(attempts) != len(points) * 3:
            raise ValueError(f"{label}: incomplete attempt matrix")
        totals[label] = {
            "attempts": len(attempts),
            "correct": sum(row["correct"] == "True" for row in attempts),
            "reasoning_tokens": sum(
                int(float(row["reasoning_tokens"])) for row in attempts
            ),
            "estimated_cost_usd": sum(
                float(row["estimated_cost_usd"]) for row in attempts
            ),
            "routes": sorted(
                {(row["auth_mode"], row["service_tier"]) for row in attempts}
            ),
        }
        for member in memberships:
            group = by_spec[member["spec_id"]]
            attempt_group = [
                attempt for point in group for attempt in by_point[point["id"]]
            ]
            successful = [
                attempt for attempt in attempt_group if attempt["correct"] == "True"
            ]
            points_solved = sum(
                sum(attempt["correct"] == "True" for attempt in by_point[point["id"]])
                >= 2
                for point in group
            )
            first = group[0]
            rows.append(
                {
                    "model": label,
                    **member,
                    "width": first["width"],
                    "height": first["height"],
                    "repeat": first["repeat"],
                    "calculations": first["calculations"],
                    "generated_rows": first["generated_rows"],
                    "outputs": first["outputs"],
                    "normative_action_work": mean(
                        float(point["shuffled_work_estimated_total_work"])
                        for point in group
                    ),
                    "cumulative_open_formulas": mean(
                        float(point["shuffled_cumulative_open_formulas"])
                        for point in group
                    ),
                    "mean_source_span": mean(
                        float(point["shuffled_mean_source_span"]) for point in group
                    ),
                    "points_solved": points_solved,
                    "points_total": len(group),
                    "raw_correct": len(successful),
                    "raw_total": len(attempt_group),
                    "mean_success_reasoning_tokens": (
                        mean(
                            float(attempt["reasoning_tokens"]) for attempt in successful
                        )
                        if successful
                        else None
                    ),
                    "mean_all_reasoning_tokens": mean(
                        float(attempt["reasoning_tokens"]) for attempt in attempt_group
                    ),
                    "estimated_cost_usd": sum(
                        float(attempt["estimated_cost_usd"])
                        for attempt in attempt_group
                    ),
                }
            )
    _write(out / "setting-results.csv", rows)
    (out / "summary.json").write_text(
        json.dumps(totals, indent=2) + "\n", encoding="utf8"
    )
    (out / "report.md").write_text(_markdown(rows, totals), encoding="utf8")
    _chart(rows, out)
    return rows, totals


def _markdown(rows: list[dict], totals: dict) -> str:
    lines = [
        "# Explicit-medium state-efficiency comparison",
        "",
        "Correct-solution reasoning is averaged only over exact answers. `—` means "
        "the model had no correct attempt at that setting.",
        "",
        "## Totals",
        "",
        "| Model | Correct | Attempts | Reasoning tokens | Cost | Route |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for model, total in totals.items():
        route = ", ".join(f"{a}/{s}" for a, s in total["routes"])
        lines.append(
            f"| {model} | {total['correct']} | {total['attempts']} | "
            f"{total['reasoning_tokens']:,} | "
            f"${total['estimated_cost_usd']:.4f} | {route} |"
        )
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[row["direction"]].append(row)
    for direction, group in grouped.items():
        label = group[0]["direction_label"]
        lines.extend(
            (
                "",
                f"## {label}",
                "",
                "| Setting | Model | Result points · raw | Reasoning correct/all | "
                "Normative work | Cum. open | Source span | Cost |",
                "|---:|---|---:|---:|---:|---:|---:|---:|",
            )
        )
        for setting in sorted({int(row["order"]) for row in group}):
            for row in (item for item in group if int(item["order"]) == setting):
                successful = row["mean_success_reasoning_tokens"]
                successful_text = "—" if successful is None else f"{successful:,.0f}"
                lines.append(
                    f"| {row['parameter']} | {row['model']} | "
                    f"{row['points_solved']}/{row['points_total']} · "
                    f"{row['raw_correct']}/{row['raw_total']} | "
                    f"{successful_text}/{row['mean_all_reasoning_tokens']:,.0f} | "
                    f"{row['normative_action_work']:.1f} | "
                    f"{row['cumulative_open_formulas']:.1f} | "
                    f"{row['mean_source_span']:.1f} | "
                    f"${row['estimated_cost_usd']:.4f} |"
                )
    lines.append("")
    return "\n".join(lines)


def _chart(rows: list[dict], out: Path) -> None:
    import matplotlib.pyplot as plt  # pyright: ignore[reportMissingImports]

    directions = list(dict.fromkeys(row["direction"] for row in rows))
    models = list(dict.fromkeys(row["model"] for row in rows))
    figure, axes = plt.subplots(
        len(directions), 2, figsize=(13, 5 * len(directions)), constrained_layout=True
    )
    if len(directions) == 1:
        axes = [axes]
    for axis_pair, direction in zip(axes, directions, strict=True):
        group = [row for row in rows if row["direction"] == direction]
        settings = sorted({(int(row["order"]), row["parameter"]) for row in group})
        for model in models:
            selected = sorted(
                (row for row in group if row["model"] == model),
                key=lambda row: int(row["order"]),
            )
            x = list(range(len(selected)))
            axis_pair[0].plot(
                x,
                [row["raw_correct"] / row["raw_total"] for row in selected],
                marker="o",
                label=model,
            )
            axis_pair[1].plot(
                x,
                [
                    (
                        row["mean_success_reasoning_tokens"]
                        if row["mean_success_reasoning_tokens"] is not None
                        else float("nan")
                    )
                    for row in selected
                ],
                marker="o",
                label=model,
            )
        labels = [parameter for _, parameter in settings]
        for axis in axis_pair:
            axis.set_xticks(range(len(labels)), labels)
            axis.grid(True, alpha=0.25)
            axis.legend()
        axis_pair[0].set_title(f"{group[0]['direction_label']} · exact accuracy")
        axis_pair[0].set_ylabel("Correct attempts / attempts")
        axis_pair[1].set_title(
            f"{group[0]['direction_label']} · correct-only reasoning"
        )
        axis_pair[1].set_ylabel("Reasoning tokens")
    figure.savefig(out / "model-comparison.png", dpi=180)
    figure.savefig(out / "model-comparison.svg")
    plt.close(figure)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--run", action="append", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    runs = {
        label: Path(path) for label, path in (item.split("=", 1) for item in args.run)
    }
    _, totals = report(args.source, runs, args.out)
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    main()
