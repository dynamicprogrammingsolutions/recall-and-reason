"""Plot measured liveness against arithmetic work from a frozen sweep."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from html import escape
from math import log2
from pathlib import Path


def txt(
    x: float,
    y: float,
    value: str,
    *,
    size: int = 12,
    anchor: str = "start",
    weight: int = 400,
) -> str:
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{escape(value)}</text>'


def marker(x: float, y: float, result: bool | None, tip: str = "") -> str:
    title = f"<title>{escape(tip)}</title>"
    if result is True:
        return f'<circle cx="{x:g}" cy="{y:g}" r="5" fill="#127f66" stroke="white" stroke-width="1">{title}</circle>'
    if result is False:
        return f'<rect x="{x-4.6:g}" y="{y-4.6:g}" width="9.2" height="9.2" rx="1" fill="#b63744" stroke="white" stroke-width="1">{title}</rect>'
    return f'<circle cx="{x:g}" cy="{y:g}" r="4.5" fill="white" stroke="#7b8493" stroke-width="1.5">{title}</circle>'


def plot(
    rows: list[dict],
    title: str,
    *,
    log_work: bool = False,
    log_live: bool = False,
    panel_key: str = "effort",
) -> str:
    groups = sorted({r[panel_key] for r in rows})
    panels = len(groups)
    x_values = sorted({r["ops"] for r in rows})
    lo, hi = x_values[0], x_values[-1]
    ymax = max(6, ((max(r["live"] for r in rows) + 3) // 4) * 4)
    ymin = min(r["live"] for r in rows) if log_live else 0
    left, right, top, bottom = 67, 527, 89, 348
    fmt = log2 if log_work else float
    live_fmt = log2 if log_live else float

    def px(n: int) -> float:
        return (
            (left + right) / 2
            if lo == hi
            else left + (right - left) * (fmt(n) - fmt(lo)) / (fmt(hi) - fmt(lo))
        )

    def py(n: int) -> float:
        return (
            (top + bottom) / 2
            if ymin == ymax
            else bottom
            - (bottom - top)
            * (live_fmt(n) - live_fmt(ymin))
            / (live_fmt(ymax) - live_fmt(ymin))
        )

    plural = "log scale" if log_work else "fixed levels"
    if panel_key == "condition" and panels > 1:
        pairs = [
            {r.get("pair") or r["id"] for r in rows if r[panel_key] == group}
            for group in groups
        ]
        caption = (
            "Same frozen puzzles in each format · one response per prompt · no tools"
            if all(p == pairs[0] for p in pairs[1:])
            else "Panels cover different ranges · compare formats only on shared presets"
        )
    elif panels > 1:
        caption = (
            "Same frozen prompts at both efforts · one response per prompt · no tools"
        )
    else:
        caption = "One response per prompt · no tools"
    body = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {570*panels+16} 506" role="img" aria-label="{escape(title,quote=True)}">',
        f'<rect width="{570*panels+16}" height="506" fill="#f1f5fa"/>',
        '<g font-family="system-ui, sans-serif" fill="#23304a">',
        txt(17, 32, title, size=24, weight=650),
        txt(17, 56, caption, size=13),
    ]
    for x, st, label in [
        (22, True, "Correct"),
        (121, False, "Incorrect"),
        (231, None, "Unscored"),
    ]:
        body += [marker(x, 75, st), txt(x + 12, 79, label)]
    for i, name in enumerate(groups):
        group = [r for r in rows if r[panel_key] == name]
        buckets = defaultdict(list)
        for r in group:
            buckets[(r["ops"], r["live"])].append(r)
        ok = sum(r["correct"] is True for r in group)
        graded = sum(r["correct"] is not None for r in group)
        body += [
            f'<g transform="translate({12+570*i},90)">',
            '<rect x="0" y="0" width="556" height="398" rx="10" fill="white" stroke="#dce5ef"/>',
            txt(15, 27, name, size=19, weight=650),
            txt(15, 52, f"{ok}/{graded} correct · {len(group)-graded} unscored"),
        ]
        if panel_key == "condition":
            ticks = sorted(
                {
                    lo,
                    hi,
                    *(
                        v
                        for v in (18, 28, 44, 67, 108, 142, 200, 283, 401, 566, 801)
                        if lo < v < hi
                    ),
                }
            )
        else:
            ticks = (
                x_values
                if len(x_values) <= 8
                else [
                    v
                    for v in (18, 24, 36, 48, 72, 96, 144, 192, 288, 384, 480)
                    if lo <= v <= hi
                ]
            )
        for v in ticks:
            x = px(v)
            body += [
                f'<path d="M{x:g},{top}V{bottom}" stroke="#e6edf5"/>',
                txt(x, bottom + 17, str(v), size=10, anchor="middle"),
            ]
        live_ticks = (
            sorted(
                {
                    ymin,
                    ymax,
                    *(v for v in (6, 9, 13, 17, 24, 34, 48) if ymin < v < ymax),
                }
            )
            if log_live
            else range(0, ymax + 1, 4)
        )
        for v in live_ticks:
            y = py(v)
            body += [
                f'<path d="M{left},{y:g}H{right}" stroke="#e6edf5"/>',
                txt(left - 8, y + 4, str(v), size=10, anchor="end"),
            ]
        for (ops, live), items in buckets.items():
            for k, row in enumerate(sorted(items, key=lambda r: r["id"])):
                # Offset coincident observations only; hover preserves true coordinates.
                dx = (k - (len(items) - 1) / 2) * 9
                tip = f'{ops} binary operations; peak {live} computed values; {row["status"]}; id {row["id"]}'
                body.append(marker(px(ops) + dx, py(live), row["correct"], tip))
        body += [
            txt(297, 382, f"Binary operations ({plural})", anchor="middle"),
            '<g transform="translate(19,216) rotate(-90)">'
            + txt(
                0,
                0,
                "Peak live computed values" + (" (log scale)" if log_live else ""),
                anchor="middle",
            )
            + "</g>",
            "</g>",
        ]
    return "\n".join((*body, "</g>", "</svg>")) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scores", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--log-work", action="store_true")
    p.add_argument("--log-live", action="store_true")
    p.add_argument("--panel-by", choices=("effort", "condition"), default="effort")
    a = p.parse_args()
    a.out.write_text(
        plot(
            json.loads(a.scores.read_text()),
            a.title,
            log_work=a.log_work,
            log_live=a.log_live,
            panel_key=a.panel_by,
        ),
        encoding="utf8",
    )


if __name__ == "__main__":
    main()
