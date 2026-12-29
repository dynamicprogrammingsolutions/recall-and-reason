"""Render measured arithmetic results from portable workflow exports."""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import pairwise
from statistics import mean

from recallbench.runner import json_write
from recallbench.workflow import Context, read_json
from recallbench.workflow_import import read_imports, read_scored_run
from recallbench.workflow_runtime import frozen_index

from .loop_shape_matrix_report import _spearman
from .workflow import analyze


def csv_write(path, rows):
    """Keep report bytes stable when Git normalizes text files on publication."""
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


EFFECTIVE = "work_sensitive"
LISTED = "work_listed"
TRACED = "work_traced"
MEAN_OPEN = "all_open_formulas_mean"
WORK = "shuffled_work_estimated_total_work"
CACHE = "shuffled_work_cache_retrievals"
DEPTH = "dependency_depth"

# A diagnostic uses the same record and figure contract as a primary view.
VIEWS = (
    (
        "open-formulas",
        EFFECTIVE,
        MEAN_OPEN,
        None,
        "Effective calculations",
        "Mean open formulas",
    ),
    (
        "retrieval-intensity",
        EFFECTIVE,
        CACHE,
        TRACED,
        "Effective calculations",
        "Cache retrievals / traced calculations",
    ),
    (
        "action-intensity",
        EFFECTIVE,
        WORK,
        TRACED,
        "Effective calculations",
        "Normative work / traced calculations",
    ),
    (
        "dependency-depth",
        EFFECTIVE,
        DEPTH,
        None,
        "Effective calculations",
        "Arithmetic dependency depth",
    ),
)
DIAGNOSTICS = (
    (
        "traced-state",
        TRACED,
        MEAN_OPEN,
        None,
        "Traced calculations",
        "Mean open formulas",
    ),
    (
        "normative-state",
        WORK,
        "all_open_formulas_sum",
        WORK,
        "Normative work",
        "Open formulas / normative work",
    ),
    (
        "cache-reuse",
        "traced_computed_result_reads",
        CACHE,
        "traced_computed_result_reads",
        "Traced computed-result reads",
        "Cache reuse fraction",
    ),
    (
        "effective-state",
        EFFECTIVE,
        "sensitive_open_formulas_sum",
        EFFECTIVE,
        "Effective calculations",
        "Open formulas / effective calculations",
    ),
    (
        "effective-retrieval",
        EFFECTIVE,
        "sensitive_retrieved_results_sum",
        EFFECTIVE,
        "Effective calculations",
        "Retrieved results / effective calculations",
    ),
    (
        "historical-liveness",
        LISTED,
        "peak_live_computed_values",
        None,
        "Listed calculations",
        "Peak live computed values",
    ),
    (
        "reference-density",
        LISTED,
        "mean_density",
        None,
        "Listed calculations",
        "Reference density",
    ),
    (
        "formula-depth",
        EFFECTIVE,
        "formula_depth",
        None,
        "Effective calculations",
        "Formula depth",
    ),
    (
        "dependency-breadth",
        EFFECTIVE,
        "peak_dependency_breadth",
        None,
        "Effective calculations",
        "Peak dependency breadth",
    ),
)


REPORT_COLUMNS = [
    "Width × height, calculations, repeat",
    "L/T/S",
    "Normative work",
    "Cum. open",
    "Cache reads",
    "Depth",
    "Result points/raw",
    "Reasoning correct/all",
    "Cost",
]
BAND_METRICS = (
    LISTED,
    TRACED,
    EFFECTIVE,
    WORK,
    "all_open_formulas_sum",
    CACHE,
    DEPTH,
    "mean_density",
)
REASONING_VIEW = (
    "reasoning-vs-effective",
    EFFECTIVE,
    "mean_correct_reasoning",
    None,
    "Effective calculations",
    "Mean correct-only reasoning tokens",
)


def load(workspace):
    samples, raw_scores = read_scored_run(workspace)
    metrics = {row["id"]: row for row in read_json(workspace / "metrics.json")}
    if metrics.keys() != samples.keys() or any(
        metrics[key]["prompt_sha256"] != sample["prompt_sha256"]
        for key, sample in samples.items()
    ):
        raise ValueError("Report requires verified metrics for each frozen rendering")
    scores = []
    for row in raw_scores:
        sample = samples[row["sample_id"]]
        if sample["presentation"] == "shuffled-compact-js":
            scores.append(
                {
                    **metrics[sample["id"]],
                    **row,
                    "setting": sample["setting"],
                    "seed": sample["seed"],
                    "spec": sample["spec"],
                    "cohort": sample.get("cohort"),
                }
            )
    return scores


def number(value):
    return float(value) if value not in (None, "") else None


def token_values(rows):
    return [
        number(row["reasoning_tokens"])
        for row in rows
        if number(row["reasoning_tokens"]) is not None
    ]


def summary(rows):
    correct = [
        row
        for row in rows
        if row["correct"] is True and row.get("status") != "invalid_format"
    ]
    scored = [
        row
        for row in rows
        if row["correct"] is not None and row.get("status") != "invalid_format"
    ]
    costs = [
        Decimal(str(row["estimated_cost_usd"]))
        for row in rows
        if number(row["estimated_cost_usd"]) is not None
    ]
    all_tokens, correct_tokens = token_values(scored), token_values(correct)
    return {
        "correct": len(correct),
        "scored": len(scored),
        "unscored": len(rows) - len(scored),
        "invalid_format": sum(row.get("status") == "invalid_format" for row in rows),
        "accuracy": len(correct) / len(scored) if scored else None,
        "mean_reasoning": mean(all_tokens) if all_tokens else None,
        "reasoning_n": len(all_tokens),
        "mean_correct_reasoning": mean(correct_tokens) if correct_tokens else None,
        "correct_reasoning_n": len(correct_tokens),
        "estimated_cost_usd": sum(costs) if costs else None,
        "cost_n": len(costs),
        "attempts": len(rows),
    }


def points(rows, majority):
    groups = defaultdict(list)
    for row in rows:
        groups[row["sample_id"]].append(row)
    for group in groups.values():
        stats = summary(group)
        needed = majority if majority is not None else stats["attempts"] // 2 + 1
        passed = stats["correct"] >= needed
        failed = stats["scored"] - stats["correct"] >= needed
        yield {
            **group[0],
            **stats,
            "outcome": "Pass" if passed else "Fail" if failed else "Unscored",
        }


def axis_values(row, x_key, y_key, denominator):
    x, y = number(row[x_key]), number(row[y_key])
    if denominator:
        divisor = number(row[denominator])
        y = y / divisor if divisor and y is not None else None
    return x, y


def plotter():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def scatter(
    out,
    panels,
    view,
    metadata,
    *,
    x_scale="auto",
    y_scale="linear",
    title=None,
    unresolved="Unscored",
    x_bands=None,
):
    plt = plotter()
    name, x_key, y_key, denominator, x_label, y_label = view
    columns = min(4, len(panels))
    rows = (len(panels) + columns - 1) // columns
    fig, axes = plt.subplots(
        rows,
        columns,
        squeeze=False,
        sharex=True,
        sharey=True,
        figsize=(3.65 * columns, 3.05 * rows),
        layout="constrained",
    )
    colors = {
        "Pass": "#18754b",
        "Fail": "#b32936",
        unresolved: "#777c84",
    }
    outcomes = {r["outcome"] for _, records in panels for r in records}
    for label, color in [
        ("Unknown", "#777c84"),
        ("Assumed pass", "#9bd686"),
        ("Assumed fail", "#eb942f"),
    ]:
        if label in outcomes:
            colors[label] = color
    data, correlations = [], []
    if x_scale not in {"auto", "log", "linear"} or y_scale not in {"log", "linear"}:
        raise ValueError("Unsupported chart scale")
    log_x = x_scale == "log" or (
        x_scale == "auto"
        and all(
            row[x_key] is not None and row[x_key] > 0
            for _, points_ in panels
            for row in points_
        )
    )
    for ax, (panel, records) in zip(axes.flat, panels):
        valid = []
        for row in records:
            x, y = axis_values(row, x_key, y_key, denominator)
            if x is None or y is None:
                continue
            if (log_x and x <= 0) or (y_scale == "log" and y <= 0):
                raise ValueError(f"A log axis requires positive values: {name}")
            valid.append(
                {
                    "panel": panel,
                    "sample_id": row["sample_id"],
                    "x": x,
                    "y": y,
                    "xy": x * y,
                    "outcome": row["outcome"],
                    "correct": row["correct"],
                    "scored": row["scored"],
                    "accuracy": row["accuracy"],
                    "correct_reasoning": row["mean_correct_reasoning"],
                    "correct_reasoning_n": row["correct_reasoning_n"],
                }
            )
        data.extend(valid)
        for label, color in colors.items():
            subset = [row for row in valid if row["outcome"] == label]
            ax.scatter(
                [row["x"] for row in subset],
                [row["y"] for row in subset],
                color=color,
                marker="o",
                s=25,
                alpha=0.8,
                label=label,
            )
        for outcome in (
            ()
            if y_key == "mean_correct_reasoning"
            else ("accuracy", "correct_reasoning")
        ):
            subset = [row for row in valid if row[outcome] is not None]
            for axis in ("x", "y", "xy"):
                a, b = [row[axis] for row in subset], [row[outcome] for row in subset]
                value = _spearman(a, b) if len(set(a)) > 1 and len(set(b)) > 1 else None
                correlations.append(
                    {
                        "chart": name,
                        "panel": panel,
                        "outcome": outcome,
                        "axis": axis,
                        "n": len(subset),
                        "spearman": value,
                    }
                )
        ax.set_title(panel, fontsize=10)
        if not valid:
            # Keep the panel visible without asking a log locator to scale empty data.
            ax.set_axis_off()
            ax.text(
                0.5,
                0.5,
                "No eligible measurements",
                ha="center",
                va="center",
                transform=ax.transAxes,
            )
            continue
        if log_x:
            ax.set_xscale("log")
        ax.set_yscale(y_scale)
        ax.tick_params(labelbottom=True)
        ax.set_xlabel(x_label)
        ax.grid(alpha=0.2, axis="y" if x_bands else "both")
        if x_bands:
            from matplotlib.ticker import NullLocator

            bounds = [g["interval"] for g in x_bands]
            centers = [
                (lo * hi) ** 0.5 if log_x else (lo + hi) / 2 for lo, hi in bounds
            ]
            ax.set_xticks(
                centers,
                [g["label"] for g in x_bands],
                rotation=60,
                ha="right",
                fontsize=7,
            )
            ax.xaxis.set_minor_locator(NullLocator())
            ax.set_xlim(bounds[0][0], bounds[-1][1])
            for lo, _ in bounds[1:]:
                ax.axvline(lo, linewidth=0.6, color="0.85", zorder=0)
    for ax in list(axes.flat)[len(panels) :]:
        ax.set_visible(False)
    for ax in axes[:, 0]:
        ax.set_ylabel(y_label)
    if data:
        fig.legend(
            *axes.flat[0].get_legend_handles_labels(),
            loc="outside lower center",
            ncols=3,
            frameon=False,
        )
    if title:
        fig.suptitle(title, fontsize=11)
    fig.savefig(out / f"{name}.png", dpi=145)
    plt.close(fig)
    csv_write(out / f"{name}.csv", data)
    metadata.append(
        {
            "chart": name,
            "x": x_key,
            **(
                {
                    "x_bands": [
                        {"interval": g["interval"], "label": g["label"]}
                        for g in x_bands
                    ]
                }
                if x_bands
                else {}
            ),
            "x_scale": "log" if log_x else "linear",
            "y": y_key,
            "y_scale": y_scale,
            "y_denominator": denominator,
            "product": "raw x × raw y",
            "outcomes": "measured and manual assumptions"
            if outcomes.intersection({"Assumed pass", "Assumed fail"})
            else "measured only",
            "unit": "one frozen prompt per panel",
            "source": f"{name}.csv",
            "panels": [label for label, _ in panels],
            "marker": "circle",
            "missing_points": sum(len(group) for _, group in panels) - len(data),
        }
    )
    return correlations


def table(lines, headers, rows):
    lines.extend(
        (
            "",
            "| " + " | ".join(headers) + " |",
            "| " + " | ".join(["---"] * len(headers)) + " |",
        )
    )
    lines.extend(
        "| "
        + " | ".join(map(str, ("—" if value is None else value for value in row)))
        + " |"
        for row in rows
    )
    lines.append("")


def execution_summary(model):
    """Use each attempt's own provenance, even when execution defaults changed."""
    from recallbench.workflow import read_json

    rows = model.all_attempts
    if not rows:
        return "No recorded attempts."
    catalog = (
        read_json(model.sources["conditions"]) if "conditions" in model.sources else {}
    )
    revisions = {r["condition_revision"] for r in rows}
    agents = sorted({catalog.get(key, {}).get("agent", "unknown") for key in revisions})
    endpoints = sorted(
        {
            (catalog.get(key, {}).get("endpoint_sha256") or "unspecified")[:12]
            for key in revisions
        }
    )
    unknown = sum(not r.get("observed_effort") for r in rows)
    observed = sorted({r["observed_effort"] for r in rows if r.get("observed_effort")})
    routes = defaultdict(int)
    for r in rows:
        routes[(r.get("auth_mode"), r.get("service_tier"))] += 1
    parts = [
        ", ".join(
            f"{a or 'unknown authentication'} / {t or 'unknown tier'} ({n})"
            for (a, t), n in routes.items()
        )
        + ".",
        "Agent" + ("s " if len(agents) > 1 else " ") + ", ".join(agents) + ".",
    ]
    if endpoints != ["unspecified"]:
        parts.append("Configured endpoint fingerprints " + ", ".join(endpoints) + ".")
    if observed:
        parts.append("Observed effort " + ", ".join(observed) + ".")
    if unknown:
        parts.append(
            f"Effective effort unavailable for {unknown}/{len(rows)} attempts."
        )
    return " ".join(parts)


def route_summary(rows):
    routes = defaultdict(int)
    for row in rows:
        routes[(row["auth_mode"], row["service_tier"])] += 1
    labels = [
        f"{auth or 'unknown authentication'} / {tier or 'unknown tier'} ({count})"
        for (auth, tier), count in routes.items()
    ]
    return "Recorded routes by observation are " + ", ".join(labels) + "."


def token_label(value):
    return f"{value:,.0f}" if value is not None else "—"


def cost_label(stats, precision=4, *, coverage=True):
    amount = (
        f"${stats['estimated_cost_usd']:.{precision}f}"
        if stats["estimated_cost_usd"] is not None
        else "—"
    )
    return f"{amount} ({stats['cost_n']}/{stats['attempts']})" if coverage else amount


def count_label(stats):
    return f"{stats['correct']}/{stats['scored']}" if stats["scored"] else "—"


def sampled_transition(group, metric, majority):
    observations = list(points(group, majority))
    passed = [row for row in observations if row["outcome"] == "Pass"]
    failed = [row for row in observations if row["outcome"] == "Fail"]
    first_fail = min((row[metric] for row in failed), default=None)
    last_pass = max((row[metric] for row in passed), default=None)
    if first_fail is None or last_pass is None:
        return {
            "first_fail": first_fail,
            "last_pass": last_pass,
            "midpoint": None,
            "overlap": None,
        }
    return {
        "first_fail": first_fail,
        "last_pass": last_pass,
        "midpoint": (first_fail + last_pass) / 2,
        "overlap": max(0, last_pass - first_fail),
    }


def point_summary(rows, majority):
    point_rows = list(points(rows, majority))
    return {
        **{
            key: mean(row[key] for row in point_rows) if point_rows else None
            for key in BAND_METRICS
        },
        "solved_points": sum(row["outcome"] == "Pass" for row in point_rows),
        "total_points": len(point_rows),
        "unresolved_points": sum(row["outcome"] == "Unscored" for row in point_rows),
        **summary(rows),
    }


def display_parameters(spec):
    width = spec["width"] or spec["size"]
    height = spec["height"] or spec["size"]
    tail = (
        f" + {spec['tail']} {'row' if spec['tail'] == 1 else 'rows'}"
        if spec["tail"]
        else ""
    )
    return f"{width}×{height}, {spec['calculations']}, {spec['repeat']}{tail}"


def detail_cells(label, stats):
    metrics = [stats[key] for key in (LISTED, TRACED, EFFECTIVE)]
    arithmetic = (
        "/".join(f"{value:.1f}" for value in metrics) if metrics[0] is not None else "—"
    )
    point_counts = (
        f"{stats['solved_points']}/{stats['total_points']}"
        if stats["total_points"]
        else "—"
    )
    unresolved = (
        f" ({stats['unresolved_points']} unresolved)"
        if stats["unresolved_points"]
        else ""
    )
    reasoning = f"{token_label(stats['mean_correct_reasoning'])} / {token_label(stats['mean_reasoning'])}"
    return (
        label,
        arithmetic,
        token_label(stats[WORK]),
        token_label(stats["all_open_formulas_sum"]),
        token_label(stats[CACHE]),
        f"{stats[DEPTH]:.1f}" if stats[DEPTH] is not None else "—",
        f"{point_counts} · {count_label(stats)}{unresolved}"
        if stats["total_points"]
        else "—",
        reasoning,
        cost_label(stats),
    )


def band_tables(lines, path, panels, sections, majority):
    lines.extend(
        [
            "",
            "The band and its observed generator settings appear in the first column. Each semicolon separates a distinct setting. Work and state metrics are means over distinct prompts. The result column shows solved points followed by correct/scored attempts. Reasoning gives the correct-only mean and the mean across scored attempts. A total cost and its coverage appear in each model’s overall row.",
        ]
    )
    exports = []
    for section, key, edges in sections:
        lines.extend(["", f"### {section}"])
        ranges = list(pairwise(edges))
        if not ranges or any(lo >= hi for lo, hi in ranges):
            raise ValueError(f"Expected increasing band edges for {section}")
        attempts = [row for _, group in panels for row in group]
        if any(not edges[0] <= row[key] < edges[-1] for row in attempts):
            raise ValueError(f"Band edges do not cover {section}")
        covered_ranges = [
            (lo, hi)
            for lo, hi in ranges
            if any(lo <= row[key] < hi for row in attempts)
        ]
        for model, group in panels:
            lines.extend(["", f"#### {model}"])
            displays = []
            for lower, upper in covered_ranges:
                selected = [row for row in group if lower <= row[key] < upper]
                settings = sorted({display_parameters(row["spec"]) for row in selected})
                band = f"**{lower}–{upper - 1}**"
                label = f"{band}<br>" + "; ".join(settings) if settings else band
                stats = point_summary(selected, majority)
                displays.append(detail_cells(label, stats))
                exports.append(
                    {
                        "model": model,
                        "metric": key,
                        "low": lower,
                        "high": upper - 1,
                        "settings": "; ".join(settings),
                        **stats,
                    }
                )
            stats = point_summary(group, majority)
            displays.append(detail_cells("**Overall**", stats))
            exports.append({"model": model, "metric": key, "low": "Overall", **stats})
            table(lines, REPORT_COLUMNS, displays)
    csv_write(path, exports)


def setting_rows(grouped, majority):
    for label, rows in grouped:
        by_setting = defaultdict(list)
        for row in rows:
            by_setting[row["setting"]].append(row)
        for group in by_setting.values():
            first = group[0]
            spec = first["spec"]
            yield {
                "panel": label,
                "model": first["model"],
                "effort": first["effort"],
                "setting": first["setting"],
                **spec,
                "width": spec["width"] or spec["size"],
                "height": spec["height"] or spec["size"],
                "generated_rows": first["computed_rows"],
                **point_summary(group, majority),
            }


def report_charts(out, panels, lines):
    metadata, correlations = [], []
    for view in VIEWS + DIAGNOSTICS:
        correlations.extend(scatter(out, panels, view, metadata))
    lines.extend(["## Work and structure", ""])
    lines.extend(
        f"- [{view[4]} × {view[5]}]({view[0]}.png) ([chart data]({view[0]}.csv))"
        for view in VIEWS
    )
    lines.extend(["", "## Diagnostics", ""])
    lines.extend(
        f"- [{view[4]} × {view[5]}]({view[0]}.png) ([chart data]({view[0]}.csv))"
        for view in DIAGNOSTICS
    )
    lines.extend(
        [
            "",
            "[Per-panel correlations](correlations.csv) · [Chart definitions](charts.json)",
            "",
        ]
    )
    csv_write(out / "correlations.csv", correlations)
    scatter(out, panels, REASONING_VIEW, metadata)
    lines.extend(
        [
            "## Reasoning versus effective calculations",
            "",
            "Each dot is one frozen prompt. The y value averages reported reasoning tokens from exact answers for that prompt. Prompts with zero correct attempts have no y value and appear in the outcome plots.",
            "",
            "[Reasoning scatter](reasoning-vs-effective.png) · [Chart data](reasoning-vs-effective.csv)",
            "",
        ]
    )
    return metadata


def companion(out, labels, groups, *, x_label, x_scale="linear"):
    plt = plotter()
    fig, (acc, tokens) = plt.subplots(
        2, 1, sharex=True, figsize=(9, 6), layout="constrained"
    )
    source = []
    for label, group in zip(labels, groups, strict=True):
        rows = [{"panel": label, "x": x, **stats} for x, stats in group]
        source.extend(rows)
        xs = [row["x"] for row in rows]
        acc.plot(
            xs, [row["accuracy"] for row in rows], marker="o", markersize=4, label=label
        )
        tokens.plot(
            xs,
            [row["mean_correct_reasoning"] for row in rows],
            marker="o",
            markersize=4,
            label=label,
        )
    acc.set_ylim(-0.035, 1.035)
    acc.set_ylabel("Exact correct / scored")
    tokens.set_ylabel("Mean correct reasoning tokens")
    tokens.set_xlabel(x_label)
    tokens.set_xscale(x_scale)
    for ax in (acc, tokens):
        ax.grid(alpha=0.2)
    acc.legend(ncols=2, fontsize=8)
    fig.savefig(out / "accuracy-and-efficiency.png", dpi=145)
    plt.close(fig)
    csv_write(out / "accuracy-and-efficiency.csv", source)


def cutoff(ctx: Context, *, historical_edges: list[int], effective_min: int):
    if (
        historical_edges != sorted(set(historical_edges))
        or effective_min >= historical_edges[0]
    ):
        raise ValueError("Expected increasing band edges and a lower effective band")
    rows = load(ctx.workspace)
    out = ctx.workspace / "report"
    out.mkdir(exist_ok=True)
    models = list(dict.fromkeys(row["model"] for row in rows))
    grouped = [
        (model, [row for row in rows if row["model"] == model]) for model in models
    ]
    lines = [
        "# Shuffled JavaScript cutoff",
        "",
        "Draft for review",
        "",
        f"The report uses {len(rows)} observations on {len({row['sample_id'] for row in rows})} frozen prompts. See the replay coverage for the source check counts.",
        "",
        "Requested effort: "
        + ", ".join(sorted({row["effort"] for row in rows}))
        + ". "
        + route_summary(rows),
        "",
        "## Model totals",
    ]
    table(
        lines,
        [
            "Model",
            "Correct/scored",
            "Unscored",
            "Reasoning correct/all scored",
            "Estimated cost (coverage)",
        ],
        [
            (
                model,
                count_label(s),
                s["unscored"],
                f"{token_label(s['mean_correct_reasoning'])} / {token_label(s['mean_reasoning'])}",
                cost_label(s),
            )
            for model, group in grouped
            for s in [summary(group)]
        ],
    )
    all_bands, eff_series = [], []
    for field, label, edges in (
        (LISTED, "Historical listed", historical_edges),
        (EFFECTIVE, "Effective", [effective_min, *historical_edges]),
    ):
        lines.extend(
            [
                f"## {label} calculation bands",
                "",
                "Cells give correct/scored and mean reasoning tokens across scored attempts with usage. The CSV includes unscored requests, correct-only usage, and coverage.",
            ]
        )
        bands = list(pairwise(edges))
        by_model = [
            [
                summary([row for row in group if lo <= row[field] < hi])
                for lo, hi in bands
            ]
            for _, group in grouped
        ]
        if any(
            sum(stats["attempts"] for stats in model_stats) != len(group)
            for (_, group), model_stats in zip(grouped, by_model)
        ):
            raise ValueError(f"Band edges do not cover the {label} cohort")
        table(
            lines,
            ["Calculations", *models],
            [
                (
                    f"{lo}–{hi - 1}",
                    *[
                        f"{count_label(s)} · {token_label(s['mean_reasoning'])}"
                        if s["scored"]
                        else "—"
                        for model_stats in by_model
                        for s in [model_stats[index]]
                    ],
                )
                for index, (lo, hi) in enumerate(bands)
            ]
            + [
                (
                    "Overall",
                    *[
                        f"{count_label(s)} · {token_label(s['mean_reasoning'])}"
                        for _, group in grouped
                        for s in [summary(group)]
                    ],
                ),
                (
                    "Estimated cost",
                    *[cost_label(summary(group)) for _, group in grouped],
                ),
            ],
        )
        for (model, group), stats in zip(grouped, by_model):
            all_bands.extend(
                {"metric": field, "model": model, "low": lo, "high": hi - 1, **row}
                for (lo, hi), row in zip(bands, stats)
            )
            all_bands.append(
                {
                    "metric": field,
                    "model": model,
                    "low": "Overall",
                    "high": "",
                    **summary(group),
                }
            )
        if field == EFFECTIVE:
            eff_series = [
                [((lo * (hi - 1)) ** 0.5, s) for (lo, hi), s in zip(bands, series)]
                for series in by_model
            ]
    csv_write(out / "workload-bands.csv", all_bands)
    csv_write(out / "settings.csv", list(setting_rows(grouped, 1)))
    lines.extend(
        [
            "[Full band table](workload-bands.csv) · [Setting/model table](settings.csv) · [Scores](../scores.json) · [Metrics](../metrics.json) · [Replay coverage](../coverage.json)",
            "",
            "The effective calculation view regroups the same scores. In the 108–141 band, GPT-5.6 Luna has 4/6 correct in the historical listed view and 0/6 in the effective view. The corresponding GPT-6.1 Terra counts are 6/6 and 4/7. The overlapping outcomes at several bands favor reporting the observed counts alongside any cutoff.",
            "",
        ]
    )
    lines.extend(["## Per-model band tables"])
    band_tables(
        lines,
        out / "model-bands.csv",
        grouped,
        (
            ("Historical listed calculations", LISTED, historical_edges),
            ("Effective calculations", EFFECTIVE, [effective_min, *historical_edges]),
        ),
        1,
    )
    lines.extend(
        [
            "## Sampled transition",
            "",
            "The earliest fail and latest pass bound the observed transition on the selected axis. The midpoint describes those boundaries. Unscored observations are omitted from this calculation.",
        ]
    )
    transitions = [
        dict(model=model, metric=metric, **sampled_transition(group, metric, 1))
        for model, group in grouped
        for metric in (LISTED, EFFECTIVE)
    ]
    table(
        lines,
        [
            "Work metric",
            "Model",
            "Earliest fail",
            "Latest pass",
            "Midpoint",
            "Overlap width",
        ],
        [
            (
                "Listed" if r["metric"] == LISTED else "Effective",
                r["model"],
                r["first_fail"],
                r["last_pass"],
                r["midpoint"],
                r["overlap"],
            )
            for r in transitions
        ],
    )
    csv_write(out / "transitions.csv", transitions)
    metadata = report_charts(
        out, [(name, list(points(group, 1))) for name, group in grouped], lines
    )
    companion(
        out,
        models,
        eff_series,
        x_label="Effective calculations (band midpoint)",
        x_scale="log",
    )
    metadata.append(
        {
            "chart": "accuracy-and-efficiency",
            "x": EFFECTIVE,
            "x_scale": "log",
            "aggregation": "geometric band midpoint",
            "y": ["exact accuracy", "correct-only mean reasoning tokens"],
            "source": "accuracy-and-efficiency.csv",
            "outcomes": "measured only",
        }
    )
    lines.extend(
        [
            "## Accuracy and reasoning usage",
            "",
            "[Accuracy and correct-only reasoning by band](accuracy-and-efficiency.png) ([chart data](accuracy-and-efficiency.csv))",
            "",
        ]
    )
    json_write(out / "charts.json", metadata)
    (out / "report.md").write_text("\n".join(lines), encoding="utf8")
    return {"models": len(models), "observations": len(rows), "charts": len(metadata)}


def focused(ctx: Context, *, control: str, band_edges: list[int] | None = None):
    imported = load(ctx.workspace)
    rows = [row for row in imported if row["cohort"] is None]
    control_rows = [
        row
        for row in load(ctx.path(control))
        if row["model"] in {r["model"] for r in rows}
    ]
    if not control_rows:
        raise ValueError("The control has no matching model")
    memberships = ctx.input("memberships")
    by_direction = defaultdict(list)
    for member in memberships:
        by_direction[member["direction_label"]].append(member)
    out = ctx.workspace / "report"
    out.mkdir(exist_ok=True)
    groups = [
        (
            label,
            [
                row
                for row in rows
                if row["setting"] in {item["spec_id"] for item in members}
            ],
        )
        for label, members in by_direction.items()
    ]
    panels = [("Mixed control (ChatGPT)", list(points(control_rows, 1)))]
    panels.extend((label, list(points(group, 2))) for label, group in groups)
    lines = [
        "# Shuffled arithmetic scaling directions",
        "",
        "Draft for review",
        "",
        "GPT-6 Luna requested medium effort in both cohorts. The focused directions report API Flex. The historical Task 180 control reports ChatGPT on the default tier. Compare the observed patterns descriptively across the two routes.",
        "",
        "Each focused prompt has three attempts. Two correct answers mark a measured pass, and two scored misses mark a measured fail. The control has one attempt per prompt. The shared baseline is included in each applicable direction and counted once in the focused total.",
        "",
        "## Cohort totals",
    ]
    table(
        lines,
        [
            "Cohort",
            "Correct/scored",
            "Unscored",
            "Reasoning correct/all scored",
            "Estimated cost (coverage)",
        ],
        [
            (
                label,
                count_label(s),
                s["unscored"],
                f"{token_label(s['mean_correct_reasoning'])} / {token_label(s['mean_reasoning'])}",
                cost_label(s),
            )
            for label, group in [
                ("Task 180 control", control_rows),
                ("Six directions", rows),
            ]
            for s in [summary(group)]
        ],
    )
    settings = list(setting_rows(groups, 2))
    csv_write(out / "settings.csv", settings)
    for label, members in by_direction.items():
        lines.append(f"### {label}")
        per_setting = {row["setting"]: row for row in settings if row["panel"] == label}
        selected = [
            per_setting[member["spec_id"]]
            for member in members
            if member["spec_id"] in per_setting
        ]
        table(
            lines,
            REPORT_COLUMNS,
            [(detail_cells(display_parameters(r), r)) for r in selected],
        )
    lines.extend(
        [
            "[Full setting data](settings.csv) · [Scores](../scores.json) · [Metrics](../metrics.json) · [Replay coverage](../coverage.json)",
            "",
        ]
    )
    control_counts = [row[EFFECTIVE] for row in control_rows]
    focused_counts = [row[EFFECTIVE] for row in rows]
    lo, hi = (
        max(min(control_counts), min(focused_counts)),
        min(max(control_counts), max(focused_counts)),
    )
    overlap = [
        (label, [row for row in group if lo <= row[EFFECTIVE] <= hi])
        for label, group in panels
    ]
    lines.extend(
        [
            f"The overlapping effective workload range is {lo}–{hi} calculations. The plots retain all measured points on shared scales. The overlap table gives measured coverage for the descriptive comparison.",
            "",
        ]
    )
    table(
        lines,
        ["Panel", "Prompts in overlap", "Pass/fail", "Effective calculations"],
        [
            (
                label,
                len(group),
                f"{sum(row['outcome'] == 'Pass' for row in group)}/{sum(row['outcome'] == 'Fail' for row in group)}",
                f"{min(row[EFFECTIVE] for row in group)}–{max(row[EFFECTIVE] for row in group)}"
                if group
                else "—",
            )
            for label, group in overlap
        ],
    )
    transitions = [
        dict(panel=label, **sampled_transition(group, EFFECTIVE, majority))
        for label, group, majority in [
            (panels[0][0], control_rows, 1),
            *[(label, group, 2) for label, group in groups],
        ]
    ]
    table(
        lines,
        ["Panel", "Earliest fail", "Latest pass", "Midpoint", "Overlap width"],
        [
            (r["panel"], r["first_fail"], r["last_pass"], r["midpoint"], r["overlap"])
            for r in transitions
        ],
    )
    lines.extend(
        [
            "The transition endpoints use the full sampled range of each panel, in effective calculations. The overlap width measures the range between the earliest fail and latest pass when both outcomes overlap.",
            "",
        ]
    )
    csv_write(out / "transitions.csv", transitions)
    metadata = report_charts(out, panels, lines)
    companion(
        out,
        [label for label, _ in groups],
        [
            sorted(
                ((r[EFFECTIVE], r) for r in settings if r["panel"] == label),
                key=lambda item: item[0],
            )
            for label, _ in groups
        ],
        x_label="Mean effective calculations per setting",
        x_scale="log",
    )
    metadata.append(
        {
            "chart": "accuracy-and-efficiency",
            "x": EFFECTIVE,
            "x_scale": "log",
            "aggregation": "setting mean",
            "y": ["exact accuracy", "correct-only mean reasoning tokens"],
            "source": "accuracy-and-efficiency.csv",
            "outcomes": "measured only",
        }
    )
    lines.extend(
        [
            "## Accuracy and reasoning usage",
            "",
            "[Accuracy and correct-only reasoning by setting](accuracy-and-efficiency.png) ([chart data](accuracy-and-efficiency.csv))",
            "",
        ]
    )
    if band_edges:
        lines.extend(["## Six-direction work bands by model"])
        group = [(rows[0]["model"], rows)]
        band_tables(
            lines,
            out / "model-bands.csv",
            group,
            (("Effective calculations", EFFECTIVE, band_edges),),
            2,
        )
    for cohort in ctx.input("provenance").get("followups", []):
        selected = [row for row in imported if row["cohort"] == cohort["id"]]
        followup_report(out, lines, cohort, selected, band_edges)
    json_write(out / "charts.json", metadata)
    (out / "report.md").write_text("\n".join(lines), encoding="utf8")
    return {
        "directions": len(groups),
        "observations": len(rows),
        "followup_observations": len(imported) - len(rows),
        "control_observations": len(control_rows),
        "charts": len(metadata),
    }


def by_model(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["model"]].append(row)
    return list(groups.items())


def model_totals(lines, grouped):
    table(
        lines,
        [
            "Model",
            "Correct/scored",
            "Unscored",
            "Reasoning correct/all scored",
            "Cost (coverage)",
        ],
        [
            (
                model,
                count_label(stats),
                stats["unscored"],
                f"{token_label(stats['mean_correct_reasoning'])} / {token_label(stats['mean_reasoning'])}",
                cost_label(stats),
            )
            for model, group in grouped
            for stats in [summary(group)]
        ],
    )


def followup_report(out, lines, cohort, rows, band_edges):
    target = out / cohort["id"]
    target.mkdir(exist_ok=True)
    grouped = by_model(rows)
    lines.extend(
        [
            f"## {cohort['label']}",
            "",
            f"This follow-up used {cohort['prompts']} matched prompts with three attempts per prompt at explicit medium effort. "
            + route_summary(rows),
        ]
    )
    model_totals(lines, grouped)
    if band_edges:
        band_tables(
            lines,
            target / "model-bands.csv",
            grouped,
            (("Effective calculations", EFFECTIVE, band_edges),),
            2,
        )
    settings = list(setting_rows(grouped, 2))
    for model, _ in grouped:
        lines.extend([f"#### {model} by setting"])
        selected = sorted(
            (r for r in settings if r["panel"] == model),
            key=lambda r: (r["height"], r["repeat"], r["calculations"]),
        )
        table(
            lines,
            REPORT_COLUMNS,
            [detail_cells(display_parameters(r), r) for r in selected],
        )
    csv_write(target / "settings.csv", settings)
    panels = [(model, list(points(group, 2))) for model, group in grouped]
    metadata, correlations = [], []
    for view in VIEWS + DIAGNOSTICS + (REASONING_VIEW,):
        correlations.extend(scatter(target, panels, view, metadata))
    csv_write(target / "correlations.csv", correlations)
    csv_write(target / "matched-attempts.csv", rows)
    json_write(target / "charts.json", metadata)
    path = cohort["id"]
    lines.extend(["#### Follow-up charts and data", ""])
    lines.extend(
        f"- [{view[4]} × {view[5]}]({path}/{view[0]}.png) ([chart data]({path}/{view[0]}.csv))"
        for view in VIEWS + (REASONING_VIEW,)
    )
    lines.extend(
        [
            "",
            f"[Chart inventory]({path}/charts.json) · [Correlations]({path}/correlations.csv) · "
            f"[Per-model bands]({path}/model-bands.csv) · [Setting data]({path}/settings.csv) · [Attempt data]({path}/matched-attempts.csv)",
            "",
        ]
    )


def balanced(
    ctx: Context, *, band_edges: list[int], prompts_per_band: int, comparison_sources=()
):
    rows = load(ctx.workspace)
    provenance = ctx.input("provenance")
    if any(
        row[EFFECTIVE] != provenance["expected_effective_counts"][row["sample_id"]]
        for row in rows
    ):
        raise ValueError("Replayed work differs from the original panel")
    grouped = by_model(rows)
    for model, group in grouped:
        if any(
            sum(lo <= row[EFFECTIVE] < hi for row in group) != prompts_per_band
            for lo, hi in pairwise(band_edges)
        ):
            raise ValueError(f"Invalid balanced workload coverage for {model}")
    out = ctx.workspace / "report"
    out.mkdir(exist_ok=True)
    coverage = ctx.input("coverage")
    lines = [
        "# Balanced shuffled JavaScript comparison",
        "",
        "Draft for review",
        "",
        f"{len(grouped)} models answered the same {coverage['verified_renderings']} frozen prompts at explicit medium effort. "
        f"The panel reused {coverage['archived_presets']} prompts from the original cutoff sweep and added {coverage['supplemental_presets']} to fill its bands. "
        f"Each effective-calculation band contains {prompts_per_band} prompts per model.",
        "",
        route_summary(rows),
        "",
        "## Model totals",
    ]
    model_totals(lines, grouped)
    lines.extend(["## Per-model band tables"])
    band_tables(
        lines,
        out / "model-bands.csv",
        grouped,
        (("Effective calculations", EFFECTIVE, band_edges),),
        1,
    )
    csv_write(out / "settings.csv", list(setting_rows(grouped, 1)))
    lines.extend(
        [
            "[Full band table](model-bands.csv) · [Setting/model data](settings.csv) · "
            "[Scores](../scores.json) · [Metrics](../metrics.json) · [Replay coverage](../coverage.json)",
            "",
        ]
    )
    metadata = report_charts(
        out, [(model, list(points(group, 1))) for model, group in grouped], lines
    )
    companion(
        out,
        [model for model, _ in grouped],
        [
            [
                (
                    (lo * (hi - 1)) ** 0.5,
                    summary([row for row in group if lo <= row[EFFECTIVE] < hi]),
                )
                for lo, hi in pairwise(band_edges)
            ]
            for _, group in grouped
        ],
        x_label="Effective calculations (band midpoint)",
        x_scale="log",
    )
    metadata.append(
        {
            "chart": "accuracy-and-efficiency",
            "x": EFFECTIVE,
            "x_scale": "log",
            "aggregation": "geometric band midpoint",
            "y": ["exact accuracy", "correct-only mean reasoning tokens"],
            "source": "accuracy-and-efficiency.csv",
            "outcomes": "measured only",
        }
    )
    lines.extend(
        [
            "## Accuracy and reasoning by band",
            "",
            "[Accuracy and correct-only reasoning by band](accuracy-and-efficiency.png) ([chart data](accuracy-and-efficiency.csv))",
            "",
        ]
    )
    if comparison_sources:
        append_matched_comparison(ctx, out, lines, rows, band_edges, comparison_sources)
    json_write(out / "charts.json", metadata)
    (out / "report.md").write_text("\n".join(lines), encoding="utf8")
    return {"models": len(grouped), "observations": len(rows), "charts": len(metadata)}


def append_matched_comparison(ctx, out, lines, primary_rows, band_edges, sources):
    panel = frozen_index(ctx.input("samples.lock"))
    panel_by_prompt = {
        (row["presentation"], row["prompt_sha256"], tuple(row["answer"])): key
        for key, row in panel.items()
    }
    if len(panel_by_prompt) != len(panel):
        raise ValueError("Ambiguous frozen panel prompt")
    matched, reference = [], None
    for source in sources:
        workspace = ctx.path(source["workspace"])
        pool = frozen_index(read_json(workspace / "samples.lock.json"))
        reference_ids = [
            panel_by_prompt.get(
                (
                    sample["presentation"],
                    sample["prompt_sha256"],
                    tuple(sample["answer"]),
                )
            )
            for sample in pool.values()
        ]
        mapped_ids = dict(zip(pool, reference_ids, strict=True))
        if source.get("defines_shared_subset"):
            if reference is not None:
                raise ValueError("Select one source to define the shared subset")
            reference = {key for key in reference_ids if key is not None}
        for row in load(workspace):
            key = mapped_ids[row["sample_id"]]
            if key is not None:
                matched.append(
                    {
                        **row,
                        "sample_id": key,
                        "source_sample_id": row["sample_id"],
                        "source": source["label"],
                        "condition": source["conditions"][row["effort"]],
                    }
                )
    if not reference:
        raise ValueError("The comparison requires a nonempty shared prompt subset")
    matched.extend(
        {
            **row,
            "source_sample_id": row["sample_id"],
            "source": "Balanced panel",
            "condition": "explicit medium · API Standard"
            if row["service_tier"] == "default"
            else "explicit medium · API Flex",
        }
        for row in primary_rows
    )
    target = out / "matched"
    target.mkdir(exist_ok=True)
    grouped = defaultdict(list)
    for row in matched:
        if row["sample_id"] in reference:
            grouped[(row["source"], row["model"], row["condition"])].append(row)
    panels, coverage, coverage_by_prompt = [], [], []
    for (source, model, condition), group in grouped.items():
        by_sample = {row["sample_id"]: row for row in group}
        if len(by_sample) != len(group):
            raise ValueError(
                f"Duplicate prompt scores in {source} / {model} / {condition}"
            )
        label = f"{model} · {condition}"
        panels.append((label, group))
        stats = summary(group)
        coverage.append(
            {
                "source": source,
                "model": model,
                "condition": condition,
                "matched": len(group),
                "available": len(reference),
                "missing": len(reference) - len(group),
                **stats,
            }
        )
        for sample_id in sorted(reference):
            row = by_sample.get(sample_id)
            status = (
                "missing"
                if row is None
                else "unscored"
                if row["correct"] is None
                else "correct"
                if row["correct"]
                else "incorrect"
            )
            coverage_by_prompt.append(
                {
                    "sample_id": sample_id,
                    "prompt_sha256": panel[sample_id]["prompt_sha256"],
                    "source": source,
                    "model": model,
                    "condition": condition,
                    "status": status,
                    "score_id": row["id"] if row else None,
                    "source_sample_id": row["source_sample_id"] if row else None,
                }
            )
    lines.extend(
        [
            "## Shared-prompt comparison across runs",
            "",
            f"This section uses the {len(reference)} exact shuffled prompts shared with the archived Sol runs. "
            "Requested effort and execution route are listed for each result. The historical ChatGPT Sol configuration lacks verified medium request controls. "
            "Partial coverage is shown explicitly. The seven-model section above uses 40 prompts.",
        ]
    )
    table(
        lines,
        [
            "Model",
            "Run condition",
            "Matched prompts",
            "Correct/scored",
            "Unscored",
            "Estimated cost (coverage)",
        ],
        [
            (
                row["model"],
                row["condition"],
                f"{row['matched']}/{row['available']}",
                count_label(row),
                row["unscored"],
                cost_label(row),
            )
            for row in coverage
        ],
    )
    csv_write(target / "coverage.csv", coverage)
    csv_write(target / "prompt-coverage.csv", coverage_by_prompt)
    lines.extend(
        [
            "[Coverage and provenance by prompt](matched/prompt-coverage.csv) · [Model coverage](matched/coverage.csv) · [Per-model band data](matched/model-bands.csv)",
            "",
        ]
    )
    band_tables(
        lines,
        target / "model-bands.csv",
        panels,
        (("Shared-prompt effective calculation bands", EFFECTIVE, band_edges),),
        1,
    )
    completed = [
        (label.replace(" · ", "\n", 1), list(points(group, 1)))
        for label, group in panels
        if len(group) == len(reference)
    ]
    metadata = []
    for view in VIEWS + (REASONING_VIEW,):
        scatter(target, completed, view, metadata)
    json_write(target / "charts.json", metadata)
    lines.extend(
        [
            "#### Shared-prompt charts",
            "",
            f"These charts show conditions with observations for all {len(reference)} prompts.",
            "",
        ]
    )
    lines.extend(
        f"- [{view[4]} × {view[5]}](matched/{view[0]}.png) ([chart data](matched/{view[0]}.csv))"
        for view in VIEWS + (REASONING_VIEW,)
    )


def combined(ctx: Context, *, band_edges, reference_source, shared_sources, conditions):
    imports = read_imports(ctx.workspace)
    if not imports:
        raise ValueError("Import scored runs before generating the combined report")
    samples, _ = read_scored_run(ctx.workspace)
    metrics_path = ctx.workspace / "metrics.json"
    metrics = (
        {row["id"]: row["prompt_sha256"] for row in read_json(metrics_path)}
        if metrics_path.exists()
        else {}
    )
    if metrics != {key: row["prompt_sha256"] for key, row in samples.items()}:
        analyze(ctx)
    rows = load(ctx.workspace)
    if not rows:
        raise ValueError("The combined report requires saved shuffled observations")
    by_series = defaultdict(list)
    for row in rows:
        source = row["source_run"]
        invocation = row["invocation"]
        condition = conditions.get(f"{source}/{invocation}", conditions.get(source, {}))
        label = condition.get("label")
        if not label:
            label = f"{row['auth_mode'] or 'route unknown'} · requested effort"
        if condition.get("show_service_tier", not condition):
            tier = {"default": "Standard", "flex": "Flex"}.get(
                row["service_tier"], row["service_tier"]
            )
            if tier:
                label += f" · {tier}"
        series = f"{row['model']} · {row['effort']} ({label})"
        by_series[(source, label, series)].append(row)
    how_many = Counter(key[2] for key in by_series)
    grouped = [
        (f"{series} · {source}" if how_many[series] > 1 else series, group)
        for (source, _, series), group in by_series.items()
    ]
    out = ctx.workspace / "report"
    out.mkdir(exist_ok=True)
    lines = [
        "# Combined shuffled JavaScript evaluation",
        "",
        "Draft for review",
        "",
        f"This run directory contains {len(rows)} scored or unscored observations from {len(imports)} imported runs on {len({r['sample_id'] for r in rows})} distinct frozen prompts.",
        "",
        "The full results include every saved shuffled observation in the imported runs. The matched comparison uses the exact prompt intersection of the configured source cohorts. Historical ChatGPT rows report the requested effort.",
        "",
        "## Full run totals",
    ]
    model_totals(lines, grouped)
    lines.extend(["## Per-model workload bands"])
    band_tables(
        lines,
        out / "model-bands.csv",
        grouped,
        (("Effective calculations", EFFECTIVE, band_edges),),
        None,
    )
    csv_write(out / "settings.csv", list(setting_rows(grouped, None)))
    csv_write(
        out / "source-observations.csv",
        [
            {
                key: row[key]
                for key in (
                    "source_run",
                    "invocation",
                    "source_score_id",
                    "source_sample_id",
                    "sample_id",
                    "prompt_sha256",
                    "model",
                    "effort",
                    "observed_effort",
                    "auth_mode",
                    "service_tier",
                    "correct",
                    "status",
                    "reasoning_tokens",
                    "estimated_cost_usd",
                )
            }
            for row in rows
        ],
    )
    lines.extend(
        [
            "[Full model bands](model-bands.csv) · [Setting data](settings.csv) · [Source observations](source-observations.csv)",
            "",
        ]
    )
    metadata = report_charts(
        out, [(title, list(points(group, None))) for title, group in grouped], lines
    )
    json_write(out / "charts.json", metadata)
    if reference_source in imports and all(
        source in imports for source in shared_sources
    ):
        prompt_sets = {
            source: {r["sample_id"] for r in rows if r["source_run"] == source}
            for source in (reference_source, *shared_sources)
        }
        shared = set.intersection(*prompt_sets.values())
        add_combined_overlap(out, lines, grouped, shared, band_edges)
    (out / "report.md").write_text("\n".join(lines), encoding="utf8")
    return {
        "sources": len(imports),
        "observations": len(rows),
        "model_conditions": len(grouped),
    }


def add_combined_overlap(out, lines, grouped, shared, band_edges):
    if not shared:
        return
    target = out / "matched"
    target.mkdir(exist_ok=True)
    overlap = [
        (label, [row for row in group if row["sample_id"] in shared])
        for label, group in grouped
    ]
    coverage = []
    for label, group in overlap:
        covered = len({r["sample_id"] for r in group})
        coverage.append(
            {
                "condition": label,
                "matched": covered,
                "available": len(shared),
                "missing": len(shared) - covered,
                **summary(group),
            }
        )
    csv_write(target / "coverage.csv", coverage)
    lines.extend(
        [
            "## Shared-prompt comparison across runs",
            "",
            f"The original cutoff, Sol archive, and balanced panel share {len(shared)} exact shuffled prompts. Model coverage reflects which prompts were scored or attempted in each series.",
        ]
    )
    table(
        lines,
        [
            "Model and condition",
            "Recorded prompts",
            "Correct/scored",
            "Unscored",
            "Cost (coverage)",
        ],
        [
            (
                row["condition"],
                f"{row['matched']}/{row['available']}",
                count_label(row),
                row["unscored"],
                cost_label(row),
            )
            for row in coverage
        ],
    )
    band_tables(
        lines,
        target / "model-bands.csv",
        overlap,
        (("Shared-prompt effective calculation bands", EFFECTIVE, band_edges),),
        None,
    )
    completed = [
        (label.replace(" · ", "\n", 1), list(points(group, None)))
        for label, group in overlap
        if len({r["sample_id"] for r in group}) == len(shared)
    ]
    lines.extend(
        [
            "[Shared coverage](matched/coverage.csv) · [Shared model bands](matched/model-bands.csv)",
            "",
        ]
    )
    if completed:
        lines.extend(
            [
                "The shared-prompt charts show series with all the prompts represented.",
                "",
            ]
        )
        metadata = []
        for view in VIEWS + (REASONING_VIEW,):
            scatter(target, completed, view, metadata)
            lines.append(f"- [{view[4]} × {view[5]}](matched/{view[0]}.png)")
        json_write(target / "charts.json", metadata)
