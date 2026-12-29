"""Profile-driven model report for arithmetic grid observations."""

from collections import defaultdict
from statistics import mean

from recallbench.workflow import digest, read_json
from recallbench.workflow_report import ModelReportContext

from .workflow_report import csv_write
from .workflow_report import (
    CACHE,
    DEPTH,
    DIAGNOSTICS,
    EFFECTIVE,
    LISTED,
    REASONING_VIEW,
    REPORT_COLUMNS,
    TRACED,
    VIEWS,
    WORK,
    cost_label,
    display_parameters,
    execution_summary,
    scatter,
    summary,
    table,
    token_label,
)

FIELDS = dict(
    zip(
        (
            "setting",
            "work",
            "normative",
            "open",
            "cache",
            "depth",
            "result",
            "reasoning",
            "cost",
        ),
        REPORT_COLUMNS,
        strict=True,
    )
)
FIELDS.update(
    accuracy="Measured accuracy",
    combined_points="Combined points",
    inferred_pass="Assumed passes",
    inferred_fail="Assumed failures",
    invalid_format="Invalid format",
    held="Held",
    undecided="Undecided",
)
ACCURACY_VIEW = (
    "accuracy",
    EFFECTIVE,
    "accuracy",
    None,
    "Effective calculations",
    "Correct / scored attempts",
)
NORMATIVE_REASONING = (
    "reasoning-vs-normative",
    WORK,
    "mean_correct_reasoning",
    None,
    "Normative actions",
    "Mean correct-only reasoning tokens",
)
CHARTS = {
    v[0]: v
    for v in (*VIEWS, *DIAGNOSTICS, ACCURACY_VIEW, REASONING_VIEW, NORMATIVE_REASONING)
}


def groups_for(ctx, dimension, ids):
    if dimension is None:
        return [("All prompts", ids)]
    if dimension == "setting":
        settings = defaultdict(list)
        for key in ids:
            settings[display_parameters(ctx.samples[key]["spec"])].append(key)
        return list(settings.items())
    if dimension not in ctx.groups:
        raise ValueError(f"Unknown frozen grouping dimension: {dimension}")
    selected = set(ids)
    groups = [
        (g["label"], [i for i in g["sample_ids"] if i in selected])
        for g in ctx.groups[dimension]["groups"]
    ]
    return [(label, members) for label, members in groups if members]


def grouped_attempts(rows):
    by_sample = defaultdict(list)
    for row in rows:
        by_sample[row["sample_id"]].append(row)
    return by_sample


def report_points(ctx, metrics, active, *, show_assumptions=True):
    points = {}
    target = ctx.evaluation["execution"]["repeats"]
    for key in ctx.samples:
        stats = summary(active[key])
        # A retry has one scored answer. Independent scored replications each vote;
        # missing target repeats cannot manufacture a majority.
        needed = max(target, stats["scored"]) // 2 + 1
        outcome = "Unresolved"
        if stats["correct"] >= needed:
            outcome = "Pass"
        elif stats["scored"] - stats["correct"] >= needed:
            outcome = "Fail"
        elif not stats["scored"] and show_assumptions:
            result = ctx.evaluation.get("point_results", {}).get(key, {})
            if result.get("outcome") == "pass":
                outcome = "Assumed pass"
            elif result.get("outcome") == "fail":
                outcome = "Assumed fail"
        points[key] = {**metrics[key], **stats, "sample_id": key, "outcome": outcome}
        decision = ctx.evaluation.get("point_results", {}).get(key, {})
        if decision.get("basis") == "unclassified" and not stats["scored"]:
            points[key]["held"] = True
    return points


def table_row(label, ids, points, active, attempts):
    scored_stats = summary([row for key in ids for row in active[key]])
    cost_stats = summary([row for key in ids for row in attempts[key]])

    def metric(name):
        return mean(points[key][name] for key in ids) if ids else None

    metrics = {
        name: metric(name)
        for name in (
            LISTED,
            TRACED,
            EFFECTIVE,
            WORK,
            "all_open_formulas_sum",
            CACHE,
            DEPTH,
        )
    }

    def show(name):
        return (
            f"{metrics[name]:.1f}".removesuffix(".0")
            if metrics[name] is not None
            else "—"
        )

    passed = sum(points[key]["outcome"] == "Pass" for key in ids)
    unresolved = sum(points[key]["outcome"] == "Unresolved" for key in ids)
    assumed_pass = sum(points[key]["outcome"] == "Assumed pass" for key in ids)
    assumed_fail = sum(points[key]["outcome"] == "Assumed fail" for key in ids)
    held = sum(bool(points[key].get("held")) for key in ids)
    result = f"{passed}/{len(ids)} · {scored_stats['correct']}/{scored_stats['scored']}"
    if not scored_stats["scored"]:
        result = "—"
    if assumed_pass or assumed_fail:
        result = f"{passed + assumed_pass}/{len(ids)} combined · {scored_stats['correct']}/{scored_stats['scored']} measured ({assumed_pass} assumed pass, {assumed_fail} assumed fail)"
    if unresolved:
        result += f" ({unresolved} unresolved)"
    if scored_stats["unscored"]:
        result += f" + {scored_stats['unscored']} unscored"
    reasoning = f"{token_label(scored_stats['mean_correct_reasoning'])} / {token_label(scored_stats['mean_reasoning'])} (n={scored_stats['correct_reasoning_n']}/{scored_stats['reasoning_n']})"
    accuracy = scored_stats["accuracy"]
    cells = {
        "setting": label,
        "held": held,
        "undecided": unresolved,
        "combined_points": f"{passed + assumed_pass}/{len(ids)}",
        "inferred_pass": assumed_pass,
        "inferred_fail": assumed_fail,
        "work": "/".join(show(n) for n in (LISTED, TRACED, EFFECTIVE)),
        "normative": show(WORK),
        "open": show("all_open_formulas_sum"),
        "cache": show(CACHE),
        "depth": show(DEPTH),
        "result": result,
        "reasoning": reasoning if scored_stats["reasoning_n"] else "—",
        "cost": cost_label(cost_stats, precision=6) if cost_stats["attempts"] else "—",
        "invalid_format": scored_stats["invalid_format"],
        "accuracy": f"{scored_stats['correct']}/{scored_stats['scored']} ({accuracy:.0%})"
        if accuracy is not None
        else "—",
    }
    full = {
        "label": label,
        "sample_ids": " ".join(ids),
        **metrics,
        **scored_stats,
        "points": len(ids),
        "passed_points": passed,
        **(
            {
                "inferred_pass": assumed_pass,
                "inferred_fail": assumed_fail,
                "combined_pass": passed + assumed_pass,
            }
            if assumed_pass or assumed_fail
            else {}
        ),
        "unresolved_points": unresolved,
        **({"held": held} if held else {}),
        "cost_attempts": cost_stats["attempts"],
        "cost_n": cost_stats["cost_n"],
        "estimated_cost_usd": cost_stats["estimated_cost_usd"],
    }
    return cells, full


def write_tables(ctx, lines, tables, fields, points, active, attempts):
    ids = list(ctx.samples)
    exported = []
    for spec in tables:
        selected = spec.get("fields", list(fields))
        if (
            not selected
            or len(set(selected)) != len(selected)
            or set(selected) - fields.keys()
        ):
            raise ValueError(f"Invalid table field selection: {selected}")
        lines.extend(["", f"## {spec['title']}"])
        if spec.get("note"):
            lines.extend(["", spec["note"]])
        for section, members in groups_for(ctx, spec.get("sections"), ids):
            if spec.get("sections"):
                lines.extend(["", f"### {section}"])
            display = []
            for label, subset in [
                *groups_for(ctx, spec["rows"], members),
                ("Overall", members),
            ]:
                if spec["rows"] != "setting" and label != "Overall":
                    label += "<br>" + spec.get("setting_separator", "; ").join(
                        dict.fromkeys(
                            display_parameters(ctx.samples[k]["spec"]) for k in subset
                        )
                    )
                cells, row = table_row(label, subset, points, active, attempts)
                exported.append({"table": spec["title"], "section": section, **row})
                display.append([cells[name] for name in selected])
            table(lines, [fields[k] for k in selected], display)
    if tables:
        csv_write(ctx.workspace / "tables.csv", exported)


def write_charts(ctx, lines, charts, point_sets, *, revisions):
    ids = list(ctx.samples)
    metadata = []
    correlations = []
    seen = set()
    for spec in charts:
        name = spec["view"]
        if name not in CHARTS or name in seen:
            raise ValueError(f"Unknown or repeated arithmetic chart: {name}")
        seen.add(name)
        view = CHARTS[name]
        panels = []
        for model_label, points in point_sets.items():
            for group, members in groups_for(ctx, spec.get("panels"), ids):
                label = group if model_label is None else model_label
                if model_label and spec.get("panels"):
                    label = f"{model_label} · {group}"
                panels.append((label, [points[k] for k in members if k in points]))
        if not panels:
            raise ValueError(f"No frozen groups for chart: {name}")
        chart_dir = ctx.workspace / "charts"
        chart_dir.mkdir(exist_ok=True)
        bands = ctx.groups[spec["x_bands"]] if "x_bands" in spec else None
        if bands and bands["metric"] != view[1]:
            raise ValueError(f"Band metric differs from the x-axis for {name}")
        correlations.extend(
            scatter(
                chart_dir,
                panels,
                view,
                metadata,
                title=spec["title"],
                unresolved="Unresolved",
                x_scale=spec.get("x_scale", "auto"),
                y_scale=spec.get("y_scale", "linear"),
                x_bands=bands["groups"] if bands else None,
            )
        )
        metadata[-1].update(
            title=spec["title"],
            panel_dimension=spec.get("panels"),
            interpretation=spec.get("note"),
            **({"status": spec["status"]} if "status" in spec else {}),
            **revisions,
        )
        lines.extend(
            [
                "",
                f"## {spec['title']}",
                "",
                f"![{spec['title']}](charts/{name}.png)",
                "",
                f"[Chart data](charts/{name}.csv)",
            ]
        )
        if spec.get("note"):
            lines.extend(["", spec["note"]])
    if charts:
        ctx.output("chart-metadata", metadata)
        if correlations:
            csv_write(ctx.workspace / "correlations.csv", correlations)
    return correlations


def verified_metrics(ctx):
    metrics_path = ctx.sources["metrics"]
    metric_rows = read_json(metrics_path)
    metrics = {r["id"]: r for r in metric_rows}
    provenance = read_json(ctx.sources["analysis_provenance"])
    if (
        digest(metrics_path.read_bytes()) != provenance["metrics_sha256"]
        or digest(ctx.sources["samples"].read_bytes()) != provenance["samples_sha256"]
        or len(metrics) != len(metric_rows)
        or metrics.keys() != {s["id"] for s in read_json(ctx.sources["samples"])}
        or any(
            metrics[k]["prompt_sha256"] != s["prompt_sha256"]
            for k, s in ctx.samples.items()
        )
    ):
        raise ValueError(
            "Analysis differs from the frozen prompt cohort or recorded metric revision"
        )
    return metrics


def render(
    ctx: ModelReportContext, *, tables, charts, fields, coverage_note=True, note=None
):
    """Use the frozen dimensions for grouping and benchmark-owned metrics for arithmetic."""
    if (
        not fields
        or set(fields) - FIELDS.keys()
        or not all(isinstance(v, str) and v for v in fields.values())
    ):
        raise ValueError(f"Invalid report fields: {fields}")
    metrics = verified_metrics(ctx)
    active = grouped_attempts(ctx.active_scores)
    attempts = grouped_attempts(ctx.all_attempts)
    points = report_points(ctx, metrics, active)
    ids = list(ctx.samples)
    target = ctx.evaluation["execution"]["repeats"]
    lines = [
        f"# {ctx.evaluation['title']}",
        "",
        f"{len(ids)} frozen prompts · {', '.join(sorted({s['presentation'] for s in ctx.samples.values()}))} · {target} target {'repeat' if target == 1 else 'repeats'} per prompt.",
    ]
    if note:
        lines.extend(["", note])
    if coverage_note:
        stats = summary(ctx.active_scores)
        costs = summary(ctx.all_attempts)
        lines += [
            "",
            f"**{stats['correct']}/{stats['scored']} correct measured answers.** Invalid-format attempts: {stats['invalid_format']}. Unscored attempts: {stats['unscored']}. Estimated total cost: {cost_label(costs, precision=6)}.",
            "",
            f"Requested effort was {ctx.evaluation['conditions']['effort']}. {execution_summary(ctx)}",
        ]
    write_tables(ctx, lines, tables, fields, points, active, attempts)
    correlations = write_charts(
        ctx,
        lines,
        charts,
        {None: points},
        revisions={
            "condition_revisions": sorted(
                {r["condition_revision"] for r in ctx.all_attempts}
            )
        },
    )
    links = [
        ctx.link(label, key)
        for key, label in [
            ("plan", "Evaluation plan"),
            ("samples", "Frozen prompts and keys"),
            ("groups", "Frozen memberships"),
            ("metrics", "Full metrics"),
            ("analysis_provenance", "Analysis revision"),
            ("scores", "Full scored attempts and usage"),
            ("point_results", "Evaluator point results"),
            ("conditions", "Condition revisions"),
            ("evaluation", "Evaluation settings"),
            ("crystal", "Crystal Lattice config"),
            ("profile", "Report profile"),
        ]
        if key in ctx.sources
    ]
    links.append("[Resolved report configuration and input hashes](report-inputs.json)")
    if tables:
        links.append("[Full table data](tables.csv)")
    if charts:
        links.append("[Chart definitions](chart-metadata.json)")
    if correlations:
        links.append("[Sampled correlations](correlations.csv)")
    lines.extend(["", "## Evidence", "", " · ".join(links)])
    (ctx.workspace / "report.md").write_text("\n".join(lines) + "\n", encoding="utf8")
