"""Compare a frozen arithmetic cohort across independently selected evaluations."""

from .model_report import (
    grouped_attempts,
    groups_for,
    report_points,
    verified_metrics,
    write_charts,
)
from .workflow_report import csv_write
from .workflow_report import cost_label, execution_summary, summary, table, token_label


def fraction(numerator, denominator):
    return f"{numerator}/{denominator}" if denominator else "—"


def model_statistics(model, ids, points, active, attempts, *, cost_coverage=True):
    stats = summary([r for key in ids for r in active[key]])
    costs = summary([r for key in ids for r in attempts[key]])
    states = [points[k]["outcome"] for k in ids]
    passed, failed = states.count("Pass"), states.count("Fail")
    assumed_pass, assumed_fail = (
        states.count("Assumed pass"),
        states.count("Assumed fail"),
    )
    total = len(ids)
    cells = {
        "model": model.evaluation["title"],
        "measured_points": fraction(passed, passed + failed),
        "combined_points": fraction(passed + assumed_pass, total),
        "inferred_pass": assumed_pass,
        "inferred_fail": assumed_fail,
        "raw": fraction(stats["correct"], stats["scored"]),
        "unknown": states.count("Unknown"),
        "held": sum(bool(points[k].get("held")) for k in ids),
        "unresolved": states.count("Unresolved"),
        "unscored": stats["unscored"],
        "invalid_format": stats["invalid_format"],
        "valid_coverage": fraction(
            stats["scored"], total * model.evaluation["execution"]["repeats"]
        ),
        "reasoning": f"{token_label(stats['mean_correct_reasoning'])} / {token_label(stats['mean_reasoning'])} (n={stats['correct_reasoning_n']}/{stats['reasoning_n']})",
        "cost": cost_label(costs, precision=6, coverage=cost_coverage),
    }
    full = {
        **stats,
        "sample_ids": " ".join(ids),
        "selected_points": total,
        "measured_pass": passed,
        "measured_fail": failed,
        "inferred_pass": assumed_pass,
        "inferred_fail": assumed_fail,
        "unknown": cells["unknown"],
        **({"held": cells["held"]} if cells["held"] else {}),
        "unresolved": cells["unresolved"],
        "measured_point_accuracy": passed / (passed + failed)
        if passed + failed
        else None,
        "combined_point_success": (passed + assumed_pass) / total,
        "estimated_cost_usd": costs["estimated_cost_usd"],
        "cost_n": costs["cost_n"],
        "cost_attempts": costs["attempts"],
    }
    return cells, full


def render(ctx, *, fields, tables, charts, note=None, cost_coverage=True):
    """Tables compare evaluations within a group. Charts share axes across model panels."""
    metrics = verified_metrics(ctx)
    ids = list(ctx.samples)
    points = {}
    active = {}
    attempts = {}
    evidence = []
    for key, model in ctx.models.items():
        active[key] = grouped_attempts(model.active_scores)
        attempts[key] = grouped_attempts(model.all_attempts)
        classified = model.evaluation.get("point_results", {})
        model_points = report_points(
            model,
            metrics,
            active[key],
            show_assumptions=ctx.definition.get("inference") != "off",
        )
        points[key] = model_points
        for sample_id, p in model_points.items():
            if not active[key][sample_id] and p["outcome"] == "Unresolved":
                p["outcome"] = "Unknown"
            evidence.append(
                {
                    "evaluation": key,
                    "sample_id": sample_id,
                    "outcome": p["outcome"],
                    **(
                        {"point_result": classified[sample_id]}
                        if sample_id in classified
                        else {}
                    ),
                    "correct": p["correct"],
                    "scored": p["scored"],
                    "unscored": p["unscored"],
                    "correct_reasoning_n": p["correct_reasoning_n"],
                    "mean_correct_reasoning": p["mean_correct_reasoning"],
                    "active_score_ids": [r["id"] for r in active[key][sample_id]],
                    "attempt_ids": [r["id"] for r in attempts[key][sample_id]],
                }
            )
    ctx.output("points", evidence)
    population = (
        "measured outcomes and evaluator assumptions"
        if any(r["outcome"] in ("Assumed pass", "Assumed fail") for r in evidence)
        else "measured evidence only"
    )
    lines = [
        f"# {ctx.definition.get('title', ctx.definition['id'])}",
        "",
        f"{len(ids)} frozen prompts · {len(ctx.models)} model conditions · {population}.",
    ]
    lines.extend(
        [
            "",
            *[
                f"- {m.evaluation['title']} · {execution_summary(m)}"
                for m in ctx.models.values()
            ],
        ]
    )
    if note:
        lines.extend(["", note])
    exported = []
    for spec in tables:
        lines.extend(["", f"## {spec['title']}"])
        if spec.get("note"):
            lines.extend(["", spec["note"]])
        selected = spec.get("fields", list(fields))
        if (
            not selected
            or len(set(selected)) != len(selected)
            or set(selected) - fields.keys()
        ):
            raise ValueError(f"Invalid comparison fields: {selected}")
        for group, members in groups_for(ctx, spec.get("sections"), ids):
            if spec.get("sections"):
                lines.extend(["", f"### {group}"])
            rows = []
            for key, model in ctx.models.items():
                cells, stats = model_statistics(
                    model,
                    members,
                    points[key],
                    active[key],
                    attempts[key],
                    cost_coverage=cost_coverage,
                )
                if set(selected) - cells.keys():
                    raise ValueError(
                        f"Unknown arithmetic comparison field: {set(selected) - cells.keys()}"
                    )
                rows.append([cells[name] for name in selected])
                exported.append(
                    {"table": spec["title"], "group": group, "evaluation": key, **stats}
                )
            table(lines, [fields[k] for k in selected], rows)
    if tables:
        csv_write(ctx.workspace / "tables.csv", exported)
    correlations = write_charts(
        ctx,
        lines,
        charts,
        points,
        revisions={
            "condition_revisions": {
                k: sorted({r["condition_revision"] for r in m.all_attempts})
                for k, m in ctx.models.items()
            }
        },
    )
    lines.extend(["", "## Evidence", ""])
    for key, model in ctx.models.items():
        links = [ctx.link("Evaluation", f"{key}/evaluation")]
        if "standalone" in model.sources:
            links.append(ctx.link("Full standalone report", f"{key}/standalone"))
        if "scores" in model.sources:
            links.append(ctx.link("Scored attempts and usage", f"{key}/scores"))
        if "point_results" in model.sources:
            links.append(ctx.link("Evaluator point results", f"{key}/point_results"))
        if "conditions" in model.sources:
            links.append(ctx.link("Conditions", f"{key}/conditions"))
        lines.append(f"- {model.evaluation['title']} · " + " · ".join(links))
    links = [
        ctx.link(label, key)
        for key, label in [
            ("comparison", "Comparison selection"),
            ("profile", "Summary profile"),
            ("samples", "Frozen prompts"),
            ("metrics", "Full metrics"),
            ("groups", "Frozen memberships"),
        ]
        if key in ctx.sources
    ]
    links.extend(
        [
            "[Point outcomes and source observations](points.json)",
            "[Resolved inputs](report-inputs.json)",
        ]
    )
    if tables:
        links.append("[Table data](tables.csv)")
    if charts:
        links.append("[Chart definitions](chart-metadata.json)")
    if correlations:
        links.append("[Sampled correlations](correlations.csv)")
    lines.extend(["", " · ".join(links)])
    (ctx.workspace / "report.md").write_text("\n".join(lines) + "\n", encoding="utf8")
