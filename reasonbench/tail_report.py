"""Export paired observed and inferred comparisons, and render separate axes."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from html import escape
from itertools import pairwise
from math import ceil, floor, inf, log2
from pathlib import Path

from .charts import coord, dot, line, svg, text
from .tail import historical


def outcome(row: dict) -> str:
    if row["correct"] is not None:
        return "correct" if row["correct"] else "wrong"
    if row["predicted"] is not None:
        return "likely_pass" if row["predicted"] else "likely_fail"
    return "unscored"


def effective(row: dict) -> bool | None:
    return row["correct"] if row["correct"] is not None else row["predicted"]


def counts(rows: list[dict]) -> dict:
    c = Counter(map(outcome, rows))
    return dict(
        observed_correct=c["correct"],
        observed_scored=c["correct"] + c["wrong"],
        likely_pass=c["likely_pass"],
        likely_fail=c["likely_fail"],
        unscored=c["unscored"],
        combined_correct=c["correct"] + c["likely_pass"],
        combined_total=len(rows) - c["unscored"],
    )


def threshold(rows: list[dict], axis: str, include_inferred: bool) -> dict:
    outcomes = [
        (r[axis], effective(r) if include_inferred else r["correct"])
        for r in rows
        if include_inferred or r["phase"] != "inferred"
    ]
    good = [v for v, ok in outcomes if ok is True]
    bad = [v for v, ok in outcomes if ok is False]
    unknown = [v for v, ok in outcomes if ok is None]
    lo = max((v for v in good if v < min(bad + unknown, default=inf)), default=None)
    hi = min((v for v in bad if v > max(good + unknown, default=-inf)), default=None)
    return dict(
        lower=lo,
        midpoint=(lo + hi) / 2 if lo is not None and hi is not None else None,
        upper=hi,
        lower_support=sum(v <= lo for v in good) if lo is not None else 0,
        upper_support=sum(v >= hi for v in bad) if hi is not None else 0,
        unknown=len(unknown),
    )


def marker(x: float, y: float, state: str, tip: str = "") -> str:
    if state in ("likely_pass", "likely_fail"):
        # Outlined, paler diamonds distinguish modeled outcomes even in grayscale.
        fill, stroke = (
            ("#c9eed9", "#4e9576") if state == "likely_pass" else ("#f6c7c8", "#c26970")
        )
        label = f"<title>{escape(tip)}</title>" if tip else ""
        return f'<path d="M{x:g},{y-4.6:g} L{x+4.6:g},{y:g} {x:g},{y+4.6:g} {x-4.6:g},{y:g} Z" fill="{fill}" stroke="{stroke}" stroke-width="1.2">{label}</path>'
    return dot(x, y, {"correct": True, "wrong": False, "unscored": None}[state], tip)


def chart(rows: list[dict], family: str, key: str, models: list[str]) -> str:
    col = "Width" if key == "width" else "Evaluations"
    title = f"{family} · Depth × {col.lower()}"
    panel_w, panel_h = 418, 245
    sx = [
        2**i
        for i in range(
            floor(log2(min(r["depth"] for r in rows))),
            ceil(log2(max(r["depth"] for r in rows))) + 1,
        )
    ]
    sy = [
        2**i
        for i in range(
            floor(log2(min(r[key] for r in rows))),
            ceil(log2(max(r[key] for r in rows))) + 1,
        )
    ]
    body = [
        text(18, 33, title, 25, bold=True),
        text(
            18,
            56,
            "Medium effort · matching seeds · inferred results included only in the combined totals",
            12,
        ),
    ]
    for x, st, label in [
        (24, "correct", "Measured pass"),
        (145, "wrong", "Measured fail"),
        (264, "likely_pass", "Likely pass"),
        (370, "likely_fail", "Likely fail"),
        (470, "unscored", "Unscored / timeout"),
    ]:
        body.extend([marker(x, 77, st), text(x + 11, 81, label, 11)])
    for i, m in enumerate(models):
        data = [r for r in rows if r["model"] == m]
        c = counts(data)
        x, y = 16 + (i % 3) * (panel_w + 8), 95 + (i // 3) * (panel_h + 8)
        body.extend(
            [
                f'<g transform="translate({x} {y})">',
                f'<rect width="{panel_w}" height="{panel_h}" rx="9" fill="white" stroke="#dbe3ef"/>',
                text(13, 23, m, 15, bold=True),
                text(
                    13,
                    42,
                    f'Observed {c["observed_correct"]}/{c["observed_scored"]} · combined {c["combined_correct"]}/{c["combined_total"]} · {c["unscored"]} unscored',
                    11,
                ),
            ]
        )
        left, right, top, bottom = 62, panel_w - 17, 56, 203

        def px(d: int) -> float:
            return coord(d, sx, left + 5, right - 5)

        def py(w: int) -> float:
            return coord(w, sy, bottom - 5, top + 5)

        for d in sx:
            body.extend(
                [
                    line(px(d), top, px(d), bottom, "#e7edf6"),
                    text(px(d), 218, f"{d}", 10, anchor="middle"),
                ]
            )
        for w in sy:
            body.extend(
                [
                    line(left, py(w), right, py(w), "#e7edf6"),
                    text(left - 6, py(w) + 3, f"{w:,}", 9, anchor="end"),
                ]
            )
        # Paint measured points over inferred neighbors.
        for row in sorted(data, key=lambda r: r["phase"] != "inferred"):
            st = outcome(row)
            tip = f'Depth {row["depth"]}; width {row["width"]}; {row["update_count"]} evaluations; {st}; {row["phase"]}; {row["inference_basis"]}'
            body.append(marker(px(row["depth"]), py(row[key]), st, tip))
        body.extend(
            [
                text(228, 235, "Depth (log scale)", 10, anchor="middle"),
                f'<g transform="translate(15 129) rotate(-90)">{text(0,0,col+" (log scale)",10,anchor="middle")}</g>',
                "</g>",
            ]
        )
    return svg(1294, 110 + ((len(models) + 2) // 3) * (panel_h + 8), title, body)


def write(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("spec", "retries", "extension", "out"):
        p.add_argument(f"--{name}", type=Path, required=True)
    p.add_argument("--history", type=Path, required=True, action="append")
    a = p.parse_args()
    spec = json.loads(a.spec.read_text())
    models = spec["models"]
    ext = spec["family"]
    data = {ext: json.loads(a.extension.read_text())}
    for family in ("dependency", "rulebook"):
        if family not in data:
            data[family] = historical(family, a.history, a.retries)
    a.out.mkdir(parents=True, exist_ok=True)
    all_rows = []
    summaries = []
    thresholds = []
    for f, rows in data.items():
        for r in rows:
            all_rows.append(
                r | {"outcome": outcome(r), "comparison_correct": effective(r)}
            )
        prefix = "Dependency Graph" if f == "dependency" else "Rulebook"
        for suffix, key in [("width", "width"), ("evaluations", "update_count")]:
            (a.out / f"{f}-depth-{suffix}.svg").write_text(
                chart(rows, prefix, key, models)
            )
        for m in models:
            mr = [r for r in rows if r["model"] == m]
            for scope, rs in [
                ("all", mr),
                ("original_with_retries", [r for r in mr if not r["wave"]]),
                ("extension", [r for r in mr if r["wave"]]),
            ]:
                if rs:
                    summaries.append(dict(family=f, model=m, scope=scope, **counts(rs)))
            if f == ext:
                for x, y in pairwise(spec["width_edges"]):
                    group = [r for r in mr if x <= r["width"] < y]
                    for axis in ("depth", "update_count"):
                        for mode in ("observed_only", "including_inferred"):
                            thresholds.append(
                                dict(
                                    model=m,
                                    width_low=x,
                                    width_high=y - 1,
                                    axis=axis,
                                    mode=mode,
                                    **threshold(
                                        group, axis, mode == "including_inferred"
                                    ),
                                )
                            )
    write(a.out / "scores.csv", all_rows)
    write(a.out / "comparison.csv", summaries)
    if thresholds:
        write(a.out / "thresholds.csv", thresholds)


if __name__ == "__main__":
    main()
