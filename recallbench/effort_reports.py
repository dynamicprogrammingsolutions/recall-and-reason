"""Per-evaluation and cross-effort reports from reviewed grades and request usage."""

import csv
import os
from decimal import Decimal
from urllib.parse import quote

from .effort_study import summarize
from .workflow import read_json


def link(ctx, label, path):
    return f"[{label}]({quote(os.path.relpath(path, ctx.output_dir), safe='/.-_')})"


def table(lines, labels, rows):
    lines.extend(
        [
            "",
            "| " + " | ".join(labels) + " |",
            "| " + " | ".join(["---"] * len(labels)) + " |",
        ]
    )
    lines.extend("| " + " | ".join(map(str, row)) + " |" for row in rows)
    lines.append("")


def ratio(row):
    return f"{row['correct']}/{row['scored']}" if row["scored"] else "—"


def usage(row, field):
    value = row["usage"][field]
    if value is None:
        return "—"
    amount = f"${Decimal(value):.6f}" if field == "estimated_cost_usd" else f"{value:,}"
    return f"{amount} ({row['usage'][field + '_n']}/{row['attempts']})"


def accuracy(ctx, *, show_groups=True):
    row = summarize(ctx)
    ctx.output("data", row)
    cfg = ctx.evaluation_config
    lines = [
        f"# {cfg['title']}",
        "",
        f"**{ratio(row)} correct** · {row['completed']}/{row['expected_requests']} completed requests · {row['attempts']} attempts.",
        "",
        "Effort is the requested provider setting. Recorded routes by attempt are "
        + (", ".join(f"{k} ({v})" for k, v in row["routes"].items()) or "unavailable")
        + ".",
        "",
        "## Request accounting",
    ]
    table(
        lines,
        ["Input tokens", "Output tokens", "Reasoning tokens", "Estimated cost"],
        [
            [
                usage(row, k)
                for k in (
                    "input_tokens",
                    "output_tokens",
                    "reasoning_tokens",
                    "estimated_cost_usd",
                )
            ]
        ],
    )
    lines.extend(
        [
            "Each value includes its coverage across attempts. Missing usage is unavailable. A shared request contributes usage once.",
            "",
            "## Repeats",
        ]
    )
    table(
        lines,
        ["Repeat", "Correct / scored", "Alias credits"],
        [[i, ratio(v), v["alias_changes"]] for i, v in enumerate(row["per_repeat"], 1)],
    )
    lines.append("## Consistency across repeats")
    table(
        lines,
        ["Correct repeats", "Questions with all repeats scored"],
        list(row["questions_by_number_correct"].items()),
    )
    if show_groups:
        lines.append("## Question groups")
        table(
            lines,
            ["Group", "Correct / scored"],
            [[k, ratio(v)] for k, v in row["groups"].items()],
        )
    lines.append("## Individual questions")
    table(
        lines,
        ["ID", "Group", "Depth", "Correct / scored", "Alias credits"],
        [
            [
                q["id"],
                q["group"],
                q["depth"] if q["depth"] is not None else "—",
                ratio(q),
                q["alias_changes"],
            ]
            for q in row["questions"]
        ],
    )
    lines.append(
        " · ".join(
            link(ctx, label, p)
            for label, p in [
                ("Settings", ctx.config),
                ("Runtime", ctx.path(cfg["runtime"]["crystal"])),
                ("Reviewed aliases", ctx.path(cfg["scoring"]["aliases"])),
                ("Request grades", ctx.results_dir / "score/scores.json"),
                ("Prompts", ctx.stage_dir("prepare") / "batches.json"),
            ]
            if p.is_file()
        )
    )
    (ctx.output_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf8")


def compare(ctx, *, efforts, note, subsets=None):
    rows = [summarize(m) for m in ctx.evaluations.values()]
    models = list(dict.fromkeys(r["model"] for r in rows))
    index = {(r["model"], r["requested_effort"]): r for r in rows}
    if (
        len(index) != len(rows)
        or len(set(efforts)) != len(efforts)
        or set(efforts) != {row["requested_effort"] for row in rows}
    ):
        raise ValueError("Expected distinct recall model and effort settings")
    totals = {
        key: sum(r[key] for r in rows)
        for key in (
            "correct",
            "scored",
            "expected",
            "completed",
            "expected_requests",
            "attempts",
        )
    }
    lines = [
        f"# {ctx.comparison_config['title']}",
        "",
        f"**{ratio(totals)} correct** · {totals['completed']}/{totals['expected_requests']} requests completed · {totals['attempts']} attempts.",
        "",
        note,
        "",
        "Cells show correct answers over scored answers. A dash indicates missing evidence. Efforts are requested settings. The response metadata did not confirm the effective effort.",
    ]
    for subset, title in [(None, "All questions"), *((subsets or {}).items())]:
        lines.extend(["", f"## {title}"])

        def view(row):
            return row["subsets"][subset] if subset else row

        def mean_hits(model):
            cells = [view(index[model, e]) for e in efforts if (model, e) in index]
            return (
                f"{sum(c['correct'] for c in cells) / len(efforts):.2f}"
                if len(cells) == len(efforts)
                and all(
                    index[model, e]["scored"] == index[model, e]["expected"]
                    for e in efforts
                )
                else "—"
            )

        table(
            lines,
            ["Model", *efforts, "Mean correct"],
            [
                [
                    model,
                    *[
                        ratio(view(index[model, e])) if (model, e) in index else "—"
                        for e in efforts
                    ],
                    mean_hits(model),
                ]
                for model in models
            ],
        )
    lines.extend(
        [
            "## Estimated cost by effort",
            "",
            "Coverage counts attempts with an estimate over attempts observed. Subsets reuse the original responses and incur no extra charges.",
        ]
    )
    table(
        lines,
        ["Model", *efforts],
        [
            [
                model,
                *[
                    usage(index[model, e], "estimated_cost_usd")
                    if (model, e) in index
                    else "—"
                    for e in efforts
                ],
            ]
            for model in models
        ],
    )
    lines.extend(
        [
            "## Evaluation details",
            "",
            "The following table links the scored requests and available individual reports. The data export includes every question, group, repeat and usage denominator.",
        ]
    )
    refs = []
    for key, ev in ctx.evaluations.items():
        row = index[
            ev.evaluation_config["conditions"]["model"],
            ev.evaluation_config["conditions"]["effort"],
        ]
        scores = ev.results_dir / "score/scores.json"
        report = scores.parent / "reports/accuracy/report.md"
        detail = report.with_name("data.json")
        refs.append(
            [
                link(ctx, key, ev.config),
                ratio(row),
                f"{row['completed']}/{row['expected_requests']}",
                row["attempts"],
                link(ctx, "Scores", scores) if scores.is_file() else "—",
                link(ctx, "Report", report)
                if report.is_file() and detail.is_file() and read_json(detail) == row
                else "—",
            ]
        )
    table(
        lines,
        [
            "Evaluation",
            "Correct / scored",
            "Completed",
            "Attempts",
            "Grades",
            "Details",
        ],
        refs,
    )
    lines.append(
        "[Full statistics](data.json) · [Effort table](efforts.csv) · "
        + link(ctx, "Prepared requests", ctx.stage_dir("prepare") / "batches.json")
    )
    for path, label in [
        ("questions.json", "Questions and keys"),
        ("archive.json", "Historical sources"),
        ("selection.json", "Selection evidence"),
    ]:
        target = ctx.experiment_dir / path
        if target.is_file():
            lines.append(" · " + link(ctx, label, target))
    ctx.output("data", {"totals": totals, "evaluations": rows})
    with (ctx.output_dir / "efforts.csv").open(
        "w", newline="", encoding="utf8"
    ) as stream:
        export = csv.writer(stream, lineterminator="\n")
        export.writerow(
            [
                "model",
                "effort",
                *totals.keys(),
                "alias_changes",
                "estimated_cost_usd",
                "cost_coverage",
                *list(subsets or {}),
            ]
        )
        for r in rows:
            export.writerow(
                [
                    r["model"],
                    r["requested_effort"],
                    *[r[k] for k in totals],
                    r["alias_changes"],
                    r["usage"]["estimated_cost_usd"],
                    r["usage"]["estimated_cost_usd_n"],
                    *[ratio(r["subsets"][name]) for name in subsets or {}],
                ]
            )
    (ctx.output_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf8")
