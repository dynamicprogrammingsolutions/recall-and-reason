"""Compare a historically staggered survey on its frozen listed and effective bands."""

import json
from collections import Counter
from dataclasses import replace
from itertools import pairwise
from math import sqrt

from recallbench.workflow import digest, read_json
from recallbench.workflow_report import ComparisonReportContext, ModelReportContext
from recallbench.workflow_results import score_digest

from .model_report import (
    grouped_attempts,
    report_points,
    verified_metrics,
    write_charts,
    write_tables,
)
from .workflow_report import csv_write
from .workflow_report import (
    WORK,
    companion,
    cost_label,
    execution_summary,
    route_summary,
    summary,
    table,
    token_label,
)


def population(model: ModelReportContext) -> ModelReportContext:
    omitted = model.evaluation["point_results"]
    measured = {r["sample_id"] for r in model.all_attempts}
    selected = {
        k: v for k, v in model.samples.items() if k not in omitted or k in measured
    }
    return replace(model, samples=selected)


def scope(model: ModelReportContext) -> dict:
    return {
        "evaluation": model.evaluation["id"],
        "condition_revisions": sorted(
            {r["condition_revision"] for r in model.all_attempts}
        ),
        "model": model.evaluation["conditions"]["model"],
        "requested_effort": model.evaluation["conditions"]["effort"],
        "observed_efforts": sorted(
            {
                r["observed_effort"]
                for r in model.all_attempts
                if r.get("observed_effort")
            }
        ),
        "routes": execution_summary(model) if model.all_attempts else None,
        "presentation": "shuffled-compact-js",
        "scheduled": len(model.samples),
        "repeats": model.evaluation["execution"]["repeats"],
    }


def links(ctx, lines, names):
    lines.extend(["", "## Evidence", ""])
    for key, label in names.items():
        if key in ctx.sources:
            lines.append("- " + ctx.link(label, key))
    for filename, label in [
        ("report-inputs.json", "Profile, selection and source checksums"),
        ("tables.csv", "Detailed tables"),
        ("points.json", "Point outcomes and associated observations"),
        ("prompt-coverage.csv", "Prompt coverage and original score IDs"),
        ("workload-bands.csv", "Counts, token coverage and costs by band"),
        ("transitions.csv", "Observed transition bounds"),
        ("chart-metadata.json", "Chart definitions and populations"),
        ("correlations.csv", "Exploratory Spearman correlations and sample counts"),
    ]:
        if filename == "report-inputs.json" or (ctx.workspace / filename).is_file():
            lines.append(f"- [{label}]({filename})")
    (ctx.workspace / "report.md").write_text("\n".join(lines) + "\n", encoding="utf8")


INPUTS = {
    "plan": "Evaluation plan",
    "samples": "Frozen prompts and keys",
    "groups": "Frozen bands",
    "metrics": "Full metrics",
    "analysis_provenance": "Analysis revision",
    "archive": "Original execution and archive reconciliation",
    "original_cutoff": "Original cutoff sources",
    "generation": "Instance and grouping recipe",
    "profile": "Report profile",
    "crystal": "Crystal Lattice configuration",
}


def chart_sources(ctx, efficiency_chart=None):
    definitions = (
        ctx.input("chart-metadata")
        if (ctx.workspace / "chart-metadata.json").exists()
        else []
    )
    if efficiency_chart:
        definitions.insert(0, efficiency_chart)
    ctx.output(
        "chart-metadata",
        [{**item, "source": "charts/" + item["source"]} for item in definitions],
    )


def model(ctx: ModelReportContext, *, tables, fields, charts, note=""):
    metrics = verified_metrics(ctx)
    selected = population(ctx)
    active = grouped_attempts(ctx.active_scores)
    attempts = grouped_attempts(ctx.all_attempts)
    stats = summary(ctx.active_scores)
    cost = summary(ctx.all_attempts)
    points = report_points(selected, metrics, active, show_assumptions=False)
    conditions = scope(selected)
    result = (
        f"{stats['correct']}/{stats['scored']} correct"
        if stats["scored"]
        else "No scored answers"
    )
    missing = sum(not active[i] for i in selected.samples)
    lines = [
        f"# {ctx.evaluation['title']}",
        "",
        f"**{result}** · {stats['invalid_format']} invalid-format attempts · {stats['unscored']} unscored · {missing} prompts without an attempt."
        + (
            f" Estimated cost with coverage was {cost_label(cost, precision=6)}."
            if cost["attempts"]
            else ""
        ),
        "",
        f"The schedule selects {len(selected.samples)} of {len(ctx.samples)} shuffled JavaScript prompts "
        f"and leaves {len(ctx.samples) - len(selected.samples)} out. It requests {conditions['repeats']} "
        f"{'answer' if conditions['repeats'] == 1 else 'answers'} per prompt.",
        "",
        f"Requested effort was {conditions['requested_effort']}. "
        + (conditions["routes"] or "No recorded attempts."),
        "",
        note,
    ]
    write_tables(selected, lines, tables, fields, points, active, attempts)
    write_charts(
        selected,
        lines,
        charts,
        {None: {k: p for k, p in points.items() if active[k]}},
        revisions={"population": conditions},
    )
    if charts:
        chart_sources(ctx)
    links(
        ctx,
        lines,
        {
            **INPUTS,
            "evaluation": "Evaluation settings",
            "scores": "Attempts and recorded usage",
            "conditions": "Runtime and scorer revisions",
            "point_results": "Unscheduled prompts",
        },
    )


def metric_groups(samples, metrics, definitions):
    """Form display-only bands without editing the frozen execution cohorts."""
    dimensions = {}
    for name, spec in definitions.items():
        metric, edges = spec["metric"], spec["edges"]
        if len(edges) < 2 or any(a >= b for a, b in pairwise(edges)):
            raise ValueError(f"Expected increasing band edges for {name}")
        if any(not edges[0] <= metrics[k][metric] < edges[-1] for k in samples):
            raise ValueError(f"{name} does not cover the selected prompts")
        dimensions[name] = {
            "metric": metric,
            "groups": [
                {
                    "label": f"{lo:,}–{hi - 1:,}",
                    "interval": [lo, hi],
                    "sample_ids": [k for k in samples if lo <= metrics[k][metric] < hi],
                }
                for lo, hi in pairwise(edges)
            ],
        }
    return dimensions


def token_efficiency(rows, metrics):
    eligible = [
        r for r in rows if r["correct"] is True and r["reasoning_tokens"] is not None
    ]
    actions = sum(metrics[r["sample_id"]][WORK] for r in eligible)
    tokens = sum(r["reasoning_tokens"] for r in eligible)
    return {
        "correct_reasoning_tokens": tokens,
        "eligible_normative_actions": actions,
        "tokens_per_normative_action": tokens / actions if actions else None,
    }


def efficiency_label(stats):
    value = stats["tokens_per_normative_action"]
    label = "—" if value is None else f"{value:,.2f}"
    if stats["correct_reasoning_n"] < stats["correct"]:
        label += f" ({stats['correct_reasoning_n']}/{stats['correct']} with usage)"
    return label


def band_rows(ctx, dimension, models, active, attempts, metrics=None):
    for group in ctx.groups[dimension]["groups"]:
        lo, upper = group["interval"]
        for key, m in models.items():
            ids = [k for k in group["sample_ids"] if k in m.samples]
            rows = [r for k in ids for r in active[key][k]]
            stats = summary(rows)
            costs = summary([r for k in ids for r in attempts[key][k]])
            yield {
                "evaluation": key,
                "model": m.evaluation["conditions"]["model"],
                "metric": ctx.groups[dimension]["metric"],
                "low": lo,
                "high": upper - 1,
                "label": group["label"],
                "scheduled": len(ids),
                **stats,
                **(token_efficiency(rows, metrics) if metrics is not None else {}),
                "cost_n": costs["cost_n"],
                "cost_attempts": costs["attempts"],
                "estimated_cost_usd": costs["estimated_cost_usd"],
            }


def band_cell(stats, cell=None):
    if cell == "token_efficiency":
        return (
            f"{stats['correct']}/{stats['scored']} · {efficiency_label(stats)}"
            if stats["scored"]
            else "—"
        )
    label = (
        f"{stats['correct']}/{stats['scored']} · {token_label(stats['mean_reasoning'])}"
        if stats["scored"]
        else "—"
    )
    if stats["unscored"]:
        label += f" (+{stats['unscored']} unscored)"
    return label


def transitions(points, names, axes):
    for key, group in points.items():
        for axis in axes:
            first = min(
                (p[axis] for p in group.values() if p["outcome"] == "Fail"),
                default=None,
            )
            last = max(
                (p[axis] for p in group.values() if p["outcome"] == "Pass"),
                default=None,
            )
            midpoint = overlap = None
            if first is not None and last is not None:
                midpoint = (first + last) / 2
                overlap = max(0, last - first)
            yield {
                "model": names[key],
                "metric": axis,
                "first_fail": first,
                "last_pass": last,
                "midpoint": midpoint,
                "overlap": overlap,
            }


def _matches_definition(model: ModelReportContext, expected: str) -> bool:
    """Accept only the pinned bytes or the exact condition-path conversion."""
    source = model.sources["evaluation"].read_bytes()
    if digest(source) == expected:
        return True
    definition = json.loads(source)
    if definition.get("condition_paths") != {
        "model": "model",
        "effort": "reasoning_effort",
    }:
        return False
    # These archived definitions used the same JSON layout with literal conditions.
    # Verify both serializations so unrelated edits still break the archive pin.
    original = {
        ("conditions" if key == "condition_paths" else key): (
            model.evaluation["conditions"] if key == "condition_paths" else value
        )
        for key, value in definition.items()
    }

    def encoded(document: dict) -> bytes:
        return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode()

    return source == encoded(definition) and digest(encoded(original)) == expected


def observation_digest(model):
    """Verify archival bytes before applying current outcome interpretation."""
    original = {r["id"]: r for r in read_json(model.sources["scores"])}
    return score_digest(
        sorted((original[r["id"]] for r in model.all_attempts), key=lambda r: r["id"])
    )


def verify_history(ctx: ComparisonReportContext) -> dict:
    """The pinned view accepts new invocations in the same store, never a partial archive."""
    archive = read_json(ctx.sources["archive"])
    if (
        archive["plan_sha256"] != digest(ctx.sources["plan"].read_bytes())
        or archive["samples_sha256"] != digest(ctx.sources["samples"].read_bytes())
        or archive["groups_sha256"] != digest(ctx.sources["groups"].read_bytes())
        or ctx.definition.get("runs") != archive["runs"]
        or ctx.samples.keys() != {r["id"] for r in read_json(ctx.sources["samples"])}
        or set(archive["exports"]) != ctx.models.keys()
    ):
        raise ValueError(
            "Historical selection changed. Use the current comparison for other cohorts."
        )
    for key, model in ctx.models.items():
        saved = archive["exports"][key]
        if (
            {r["condition_revision"] for r in model.all_attempts}
            != {saved["condition_revision"]}
            or not _matches_definition(model, saved["evaluation_sha256"])
            or model.evaluation["execution"]["repeats"] != 1
            or observation_digest(model) != saved["observations_sha256"]
            or set(model.samples) - model.evaluation["point_results"].keys()
            != {r["sample_id"] for r in model.all_attempts}
        ):
            raise ValueError(f"Incomplete or changed historical evidence for {key}")
    return archive["coverage"]


def verify_extended(ctx: ComparisonReportContext, group: str) -> None:
    archive = read_json(ctx.sources["archive"])
    members = next(
        g["sample_ids"] for g in ctx.groups["cohort"]["groups"] if g["id"] == group
    )
    if (
        archive["plan_sha256"] != digest(ctx.sources["plan"].read_bytes())
        or archive["samples_sha256"] != digest(ctx.sources["samples"].read_bytes())
        or archive["groups_sha256"] != digest(ctx.sources["groups"].read_bytes())
        or archive["cutoff"]["sha256"]
        != digest(ctx.sources["original_cutoff"].read_bytes())
        or ctx.definition.get("runs") != archive["runs"]
        or list(ctx.samples) != members
    ):
        raise ValueError("Changed historical comparison selection")
    for key, model in ctx.models.items():
        expected = archive["views"][group][key]
        if (
            {r["condition_revision"] for r in model.all_attempts}
            != {expected["condition_revision"]}
            or not _matches_definition(model, expected["evaluation_sha256"])
            or observation_digest(model) != expected["observations_sha256"]
        ):
            raise ValueError(f"Changed archive evidence for {key}")


def export_coverage(ctx, models, names, points, active, attempts, metrics=None):
    cells = []
    totals = []
    for key, m in models.items():
        for sample in ctx.samples:
            cells.append(
                {
                    "evaluation": key,
                    "sample_id": sample,
                    "outcome": (
                        points[key][sample]["outcome"]
                        if active[key][sample]
                        else "Unknown"
                    )
                    if sample in points[key]
                    else "Unscheduled",
                    "active_score_ids": [r["id"] for r in active[key][sample]],
                    "attempt_ids": [r["id"] for r in attempts[key][sample]],
                }
            )
        costs = summary(m.all_attempts)
        stats = summary(m.active_scores)
        missing = sum(not active[key][sample] for sample in m.samples)
        totals.append(
            {
                "evaluation": key,
                "model": names[key],
                "scheduled": len(m.samples),
                "unscheduled": len(ctx.samples) - len(m.samples),
                "no_attempt": missing,
                "requested_effort": m.evaluation["conditions"]["effort"],
                "recorded_routes": scope(m)["routes"],
                **stats,
                **(
                    token_efficiency(m.active_scores, metrics)
                    if metrics is not None
                    else {}
                ),
                "cost_attempts": costs["attempts"],
                "cost_n": costs["cost_n"],
                "estimated_cost_usd": costs["estimated_cost_usd"],
            }
        )
    ctx.output("points", cells)
    csv_write(ctx.workspace / "tables.csv", totals)
    if ctx.definition.get("archive_group"):
        csv_write(
            ctx.workspace / "prompt-coverage.csv",
            [
                {
                    "evaluation": c["evaluation"],
                    "sample_id": c["sample_id"],
                    "prompt_sha256": ctx.samples[c["sample_id"]]["prompt_sha256"],
                    "outcome": c["outcome"],
                    "source_score_id": row.get("source_score_id"),
                    "source_sample_id": row.get("sample_id"),
                    "invocation": row.get("invocation"),
                    "status": row.get("status"),
                }
                for c in cells
                for row in (active[c["evaluation"]][c["sample_id"]] or [{}])
            ],
        )
    return totals


def write_bands(
    ctx,
    lines,
    models,
    names,
    active,
    attempts,
    totals,
    tables,
    metrics,
    cost_coverage=True,
):
    bands = []
    for spec in tables:
        series = list(band_rows(ctx, spec["rows"], models, active, attempts, metrics))
        bands.extend(series)
        lines.extend(["", f"## {spec['title']}", "", spec.get("note", "")])
        groups = ctx.groups[spec["rows"]]["groups"]
        size = spec.get("columns", len(models))
        if type(size) is not int or size < 1:
            raise ValueError("Expected a positive model column count")
        for start in range(0, len(models), size):
            keys = list(models)[start : start + size]
            table(
                lines,
                [spec.get("label", "Calculations"), *[names[k] for k in keys]],
                [
                    [
                        g["label"],
                        *[
                            band_cell(x, spec.get("cell"))
                            for x in series
                            if x["low"] == g["interval"][0] and x["evaluation"] in keys
                        ],
                    ]
                    for g in groups
                ]
                + [
                    [
                        "Overall",
                        *[
                            band_cell(x, spec.get("cell"))
                            for x in totals[start : start + size]
                        ],
                    ],
                    [
                        "Estimated cost",
                        *[
                            cost_label(
                                summary(models[k].all_attempts), coverage=cost_coverage
                            )
                            if models[k].all_attempts
                            else "—"
                            for k in keys
                        ],
                    ],
                ],
            )
    if bands:
        csv_write(ctx.workspace / "workload-bands.csv", bands)


def write_transitions(ctx, lines, points, names, transition_axes):
    bounds = list(transitions(points, names, transition_axes))
    csv_write(ctx.workspace / "transitions.csv", bounds)
    lines.extend(
        [
            "",
            "## Where passes and failures overlap",
            "",
            "First failure is the smallest workload with a missed answer. Last pass is the largest with a correct answer. The midpoint averages these values. Overlap is the last pass minus the first failure, floored at zero. A dash marks an unavailable endpoint. These extremes describe the sample.",
        ]
    )
    table(
        lines,
        [
            "Model",
            "Calculations",
            "First failure",
            "Last pass",
            "Midpoint",
            "Overlap",
        ],
        [
            [
                r["model"],
                transition_axes[r["metric"]],
                r["first_fail"],
                r["last_pass"],
                r["midpoint"],
                r["overlap"],
            ]
            for r in bounds
        ],
    )


def write_efficiency(ctx, lines, models, names, active, attempts, efficiency, metadata):
    dimension = efficiency["rows"]
    series = list(band_rows(ctx, dimension, models, active, attempts))
    out = ctx.workspace / "charts"
    out.mkdir(exist_ok=True)
    companion(
        out,
        list(names.values()),
        [
            [(sqrt(r["low"] * r["high"]), r) for r in series if r["evaluation"] == k]
            for k in models
        ],
        x_label=efficiency["x_label"],
        x_scale="log",
    )
    efficiency_chart = {
        "chart": "accuracy-and-efficiency",
        "source": "accuracy-and-efficiency.csv",
        "product": "No product statistic for the two band series",
        "x": ctx.groups[dimension]["metric"],
        "x_scale": "log",
        "aggregation": "geometric midpoint of inclusive band endpoints",
        "y": [
            "correct / scored",
            "mean reasoning tokens on correct attempts with usage",
        ],
        "y_scale": "linear",
        "outcomes": "measured only",
        "status": "current",
        **metadata,
    }
    lines.extend(
        [
            "",
            "## Accuracy and reasoning by band",
            "",
            "![Exact accuracy and correct-answer reasoning](charts/accuracy-and-efficiency.png)",
            "",
            "Gaps indicate unavailable estimates. The x coordinate is the geometric midpoint of each band. [Band data](charts/accuracy-and-efficiency.csv)",
        ]
    )
    return efficiency_chart


def compare(
    ctx: ComparisonReportContext,
    *,
    tables,
    charts,
    fields,
    note="",
    efficiency=None,
    transition_axes=None,
    metric_bands=None,
    cost_coverage=True,
):
    metrics = verified_metrics(ctx)
    if metric_bands:
        if metric_bands.keys() & ctx.groups.keys():
            raise ValueError(
                "Report bands must have distinct names from frozen dimensions"
            )
        ctx = replace(
            ctx,
            groups={**ctx.groups, **metric_groups(ctx.samples, metrics, metric_bands)},
        )
    history = verify_history(ctx) if ctx.definition.get("historical") else None
    if "archive_group" in ctx.definition:
        verify_extended(ctx, ctx.definition["archive_group"])
    models = {key: population(m) for key, m in ctx.models.items()}
    names = {key: m.evaluation["conditions"]["model"] for key, m in models.items()}
    counts = Counter(names.values())
    for key, model_name in names.items():
        if counts[model_name] > 1:
            names[key] = (
                f"{model_name} · {models[key].evaluation['conditions']['effort']}"
            )
    if len(set(names.values())) != len(names):
        names = {k: m.evaluation["id"] for k, m in models.items()}
    active = {k: grouped_attempts(m.active_scores) for k, m in models.items()}
    attempts = {k: grouped_attempts(m.all_attempts) for k, m in models.items()}
    points = {
        k: report_points(m, metrics, active[k], show_assumptions=False)
        for k, m in models.items()
    }
    efficiency_metrics = (
        metrics
        if "token_efficiency" in fields
        or any(t.get("cell") == "token_efficiency" for t in tables)
        else None
    )
    totals = export_coverage(
        ctx, models, names, points, active, attempts, efficiency_metrics
    )
    scores = [r for m in models.values() for r in m.active_scores]
    total = summary(scores)
    all_attempts = [row for m in models.values() for row in m.all_attempts]
    unscored_label = (
        "unscored attempts" if efficiency_metrics is not None else "unscored"
    )
    lines = [
        f"# {ctx.definition['title']}",
        "",
        (
            f"**{total['correct']}/{total['scored']} correct**"
            if total["scored"]
            else "**No scored answers**"
        )
        + f" across {len(models)} evaluations · {total['invalid_format']} invalid-format attempts · {total['unscored']} {unscored_label} · {len(ctx.samples)} frozen shuffled JavaScript prompts.",
        "",
        f"{sum(x['no_attempt'] for x in totals)} selected model–prompt combinations have no attempt. Only scored answers enter accuracy.",
        "",
        ctx.definition.get(
            "description",
            "The schedule varies by model. Compare results within bands and check sample counts before comparing totals.",
        ),
        "",
        "## Coverage and measured results",
    ]
    rows = []
    for stats, m in zip(totals, models.values(), strict=True):
        details = scope(m)
        repeat_target = details["repeats"]
        completed = {
            (r["sample_id"], r["repeat"])
            for r in m.active_scores
            if r["correct"] is not None and 1 <= r["repeat"] <= repeat_target
        }
        reasoning = f"{token_label(stats['mean_correct_reasoning'])} / {token_label(stats['mean_reasoning'])} (n={stats['correct_reasoning_n']}/{stats['reasoning_n']})"
        values = {
            **stats,
            "result": f"{stats['correct']}/{stats['scored']}"
            if stats["scored"]
            else "—",
            "title": m.evaluation["title"],
            "recorded": stats["scheduled"] - stats["no_attempt"],
            "reasoning": reasoning if stats["reasoning_n"] else "—",
            "coverage": f"{len(completed)}/{stats['scheduled'] * repeat_target}",
            "token_efficiency": efficiency_label(stats)
            if efficiency_metrics is not None
            else None,
            "cost": cost_label(
                summary(m.all_attempts), precision=4, coverage=cost_coverage
            )
            if m.all_attempts
            else "—",
            "effort": details["requested_effort"],
            "observed": ", ".join(details["observed_efforts"]) or "—",
        }
        rows.append([values[k] for k in fields])
    table(lines, list(fields.values()), rows)
    lines.extend(
        [
            "Efficiency divides total reasoning tokens by total reference actions on exactly the measured, correct attempts with reasoning usage. Lower values mean fewer tokens per reference action on that model’s solved subset. Cost includes attempts with reported estimates."
            if "token_efficiency" in fields
            else "Reasoning shows mean tokens on correct answers and on all scored attempts, with the counts reporting usage. Cost coverage includes all selected attempts.",
            "",
            route_summary(all_attempts) if all_attempts else "No recorded attempts.",
            "",
            f"Estimated total cost from available estimates was {cost_label(summary(all_attempts), precision=6, coverage=cost_coverage)}."
            if all_attempts
            else "",
            "",
            note,
        ]
    )
    lines.extend(["", "### Execution evidence", ""])
    table(
        lines,
        ["Evaluation", "Recorded routes and effort"],
        [
            [m.evaluation["title"], t["recorded_routes"] or "No recorded attempts."]
            for m, t in zip(models.values(), totals, strict=True)
        ],
    )
    if history:
        lines.extend(
            [
                "",
                f"The source check matched {history['journal_verified']} journal requests, "
                f"{history['verified_renderings']} prompt and answer pairs and {history['original_band_rows']} original model-band rows. "
                f"It excluded {history['excluded_ordered']} ordered prompts and left {history['unmatched']} shuffled observations unmatched.",
                "",
                ctx.definition["findings"],
            ]
        )
    if "archive_group" in ctx.definition:
        lines.extend(["", ctx.definition["findings"]])
    write_bands(
        ctx,
        lines,
        models,
        names,
        active,
        attempts,
        totals,
        tables,
        efficiency_metrics,
        cost_coverage,
    )
    if transition_axes:
        write_transitions(ctx, lines, points, names, transition_axes)
    plotted = {
        k: {i: p for i, p in group.items() if active[k][i]}
        for k, group in points.items()
    }
    if ctx.definition.get("complete_panels_only"):
        plotted = {
            k: group for k, group in plotted.items() if len(group) == len(ctx.samples)
        }
    metadata = {"populations": {names[k]: scope(models[k]) for k in plotted}}
    efficiency_chart = (
        write_efficiency(
            ctx, lines, models, names, active, attempts, efficiency, metadata
        )
        if efficiency
        else None
    )
    write_charts(
        ctx,
        lines,
        charts,
        {names[k]: group for k, group in plotted.items()},
        revisions=metadata,
    )
    if efficiency_chart or charts:
        chart_sources(ctx, efficiency_chart)
    evidence = {**INPUTS, "comparison": "Comparison selection"}
    configs = set()
    for key, selected_model in models.items():
        if selected_model.sources["crystal"] not in configs:
            configs.add(selected_model.sources["crystal"])
            evidence[f"{key}/crystal"] = "Crystal Lattice configuration"
        for file, label in [
            ("standalone", "report"),
            ("scores", "attempts and usage"),
            ("evaluation", "settings"),
            ("conditions", "conditions"),
        ]:
            evidence[f"{key}/{file}"] = f"{names[key]} · {label}"
    links(ctx, lines, evidence)
