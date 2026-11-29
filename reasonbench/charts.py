"""Render separate depth–width and depth–update SVGs from a saved run."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from dataclasses import dataclass
from html import escape
from math import log2
from pathlib import Path
import re
from statistics import median

EFFORT_ORDER = ("none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra")
AXES = {"width": "Width", "update_count": "Update count"}
COLORS = {True: "#087e62", False: "#b93b3b", None: "#697587"}
LABELS = {
    "registers": "Register tracking",
    "dependency": "Dependency graphs",
    "rulebook": "Rulebooks",
}
PANEL_W, PANEL_H = 430, 257


@dataclass(frozen=True)
class Point:
    model: str
    effort: str
    test: str
    item: str
    repeat: int
    depth: int
    width: int
    updates: int
    correct: bool | None
    tokens: int | None

    @classmethod
    def load(cls, row: dict[str, str]) -> Point:
        return cls(
            row["model"],
            row["effort"],
            f'{row["family"]}/{row["format"]}',
            row["id"],
            int(row["repeat"]),
            int(row["depth"]),
            int(row["width"]),
            int(row["update_count"]),
            {"True": True, "False": False, "": None}[row["correct"]],
            int(row["reasoning_tokens"]) if row["reasoning_tokens"] else None,
        )

    def y(self, axis: str) -> int:
        return self.width if axis == "width" else self.updates


def text(
    x: float,
    y: float,
    label: str,
    size: int = 12,
    *,
    anchor: str = "start",
    color: str = "#24324a",
    bold: bool = False,
) -> str:
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" text-anchor="{anchor}" fill="{color}" font-weight="{600 if bold else 400}">{escape(label)}</text>'


def line(x1: float, y1: float, x2: float, y2: float, color: str) -> str:
    return (
        f'<path d="M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}" stroke="{color}" fill="none"/>'
    )


def dot(x: float, y: float, correct: bool | None, tip: str = "") -> str:
    color = COLORS[correct]
    title = f"<title>{escape(tip)}</title>" if tip else ""
    if correct is True:
        return (
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4.8" fill="{color}">{title}</circle>'
        )
    if correct is False:
        return f'<rect x="{x-4.3:.2f}" y="{y-4.3:.2f}" width="8.6" height="8.6" rx="1" fill="{color}">{title}</rect>'
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4.7" fill="white" stroke="{color}" stroke-width="2">{title}</circle>'


def coord(value: int, ticks: list[int], start: float, end: float) -> float:
    a, b = log2(ticks[0]), log2(ticks[-1])
    return (
        (start + end) / 2
        if a == b
        else start + (end - start) * (log2(value) - a) / (b - a)
    )


def test_name(test: str) -> str:
    family, fmt = test.split("/", 1)
    return LABELS.get(family, family) + (f" ({fmt})" if fmt != "text" else "")


def panel(
    points: list[Point],
    axis: str,
    xticks: list[int],
    yticks: list[int],
    title: str,
    x: int,
    y: int,
) -> str:
    out = [
        f'<g transform="translate({x} {y})">',
        f'<rect width="{PANEL_W}" height="{PANEL_H}" rx="12" fill="white" stroke="#dbe3ef"/>',
        text(17, 25, title, 15, bold=True),
    ]
    if not points:
        return "".join([*out, text(17, 60, "No observations"), "</g>"])
    n_pass = sum(p.correct is True for p in points)
    n_scored = sum(p.correct is not None for p in points)
    tokens = [
        p.tokens for p in points if p.tokens is not None and p.correct is not None
    ]
    stat = f"{n_pass}/{n_scored} correct" + (
        f"  ·  {median(tokens):g} median reasoning tokens" if tokens else ""
    )
    if n_scored < len(points):
        stat += f"  ·  {len(points)-n_scored} unscored"
    out.append(text(17, 46, stat, 11, color="#50617c"))
    left, right, top, bottom = 67, 412, 63, 208
    for tick in xticks:
        px = coord(tick, xticks, left + 13, right - 13)
        out += [
            line(px, top, px, bottom, "#e6edf5"),
            text(px, 225, str(tick), 11, anchor="middle"),
        ]
    for tick in yticks:
        py = coord(tick, yticks, bottom - 12, top + 12)
        out += [
            line(left, py, right, py, "#e6edf5"),
            text(left - 10, py + 4, str(tick), 11, anchor="end"),
        ]
    out += [
        line(left, top, left, bottom, "#9cabc0"),
        line(left, bottom, right, bottom, "#9cabc0"),
        text((left + right) / 2, 245, "Depth", 11, anchor="middle", bold=True),
        f'<g transform="translate(22 {(top+bottom)/2:g}) rotate(-90)">{text(0,0,AXES[axis],11,anchor="middle",bold=True)}</g>',
    ]
    cells: dict[tuple[int, int], list[Point]] = defaultdict(list)
    for p in points:
        cells[(p.depth, p.y(axis))].append(p)
    for (d, v), group in sorted(cells.items()):
        px = coord(d, xticks, left + 13, right - 13)
        py = coord(v, yticks, bottom - 12, top + 12)
        out.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="2" fill="#a8b8ce"/>')
        group.sort(key=lambda p: (p.item, p.repeat))
        cols = min(4, len(group))
        for i, p in enumerate(group):
            dx = (i % cols - (cols - 1) / 2) * 11
            dy = (i // cols - ((len(group) - 1) // cols) / 2) * 11
            state = {True: "correct", False: "incorrect", None: "unscored"}[p.correct]
            tip = f"{state}; depth={p.depth}; width={p.width}; updates={p.updates}; instance={p.item}; repeat={p.repeat}; reasoning tokens={p.tokens}"
            out.append(dot(px + dx, py + dy, p.correct, tip))
    out.append("</g>")
    return "".join(out)


def svg(width: int, height: int, heading: str, body: list[str]) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">'
        f'<title>{escape(heading)}</title><rect width="100%" height="100%" fill="#f3f6fb"/>'
        '<g font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif">'
        + "".join(body)
        + "</g></svg>\n"
    )


def slug(value: str) -> str:
    return re.sub(r"[^\w.-]+", "-", value).strip("-")


def plot(scores: Path, out: Path) -> None:
    with scores.open(encoding="utf-8", newline="") as source:
        points = [
            Point.load(r) for r in csv.DictReader(source) if r.get("update_count")
        ]
    if not points:
        raise ValueError(
            "Chart requires at least one score row with a measured update_count"
        )
    out.mkdir(parents=True, exist_ok=True)
    singles = out / "individual"
    singles.mkdir(exist_ok=True)
    tests = sorted({p.test for p in points}, key=lambda t: (t != "registers/text", t))
    models = sorted({p.model for p in points})
    efforts = sorted(
        {p.effort for p in points},
        key=lambda e: (
            EFFORT_ORDER.index(e) if e in EFFORT_ORDER else len(EFFORT_ORDER),
            e,
        ),
    )
    groups: dict[tuple[str, str, str], list[Point]] = defaultdict(list)
    for p in points:
        groups[(p.test, p.model, p.effort)].append(p)
    gap = 18
    width = gap * (len(efforts) + 1) + PANEL_W * len(efforts)
    rows = len(tests) * len(models)
    height = 108 + rows * (PANEL_H + 47) + gap
    xticks = sorted({p.depth for p in points})
    entries: list[str] = []
    for axis, label in AXES.items():
        name = "depth-width" if axis == "width" else "depth-updates"
        yticks = sorted({p.y(axis) for p in points})
        title = f"Depth × {label.lower()}"
        annotation = (
            "At fixed update count, compare points across the same horizontal level."
            if axis == "update_count"
            else "Width is the number of registers or gates per layer."
        )
        body = [
            text(18, 38, title, 28, bold=True),
            text(18, 64, annotation, 13, color="#50617c"),
            dot(24, 86, True),
            text(36, 90, "Correct"),
            dot(109, 86, False),
            text(121, 90, "Incorrect"),
            dot(212, 86, None),
            text(224, 90, "Unscored"),
            text(
                313,
                90,
                "Each dot is one attempt; clusters are offset slightly. Axes use a log₂ scale.",
                11,
                color="#50617c",
            ),
        ]
        individual_links = []
        for r, (test, model) in enumerate((t, m) for t in tests for m in models):
            row_y = 108 + r * (PANEL_H + 47)
            body.append(
                text(18, row_y + 21, f"{test_name(test)}  ·  {model}", 17, bold=True)
            )
            for c, effort in enumerate(efforts):
                vals = groups.get((test, model, effort), [])
                body.append(
                    panel(
                        vals,
                        axis,
                        xticks,
                        yticks,
                        effort,
                        gap + c * (PANEL_W + gap),
                        row_y + 31,
                    )
                )
                if vals:
                    one = (
                        singles
                        / f"{slug(test)}--{slug(model)}--{slug(effort)}--{name}.svg"
                    )
                    label_full = f"{test_name(test)} · {model} · {effort}"
                    one.write_text(
                        svg(
                            PANEL_W + 36,
                            PANEL_H + 79,
                            label_full,
                            [
                                text(18, 26, label_full, 15, bold=True),
                                text(18, 48, title + " · log₂ axes", 12),
                                panel(vals, axis, xticks, yticks, "Results", 18, 61),
                            ],
                        ),
                        encoding="utf-8",
                    )
                    individual_links.append(
                        f'<li><a href="individual/{one.name}">{escape(label_full)}</a></li>'
                    )
        (out / f"{name}.svg").write_text(
            svg(width, height, title, body), encoding="utf-8"
        )
        entries.append(
            f'<section><h2>{escape(title)}</h2><a href="{name}.svg">Open full chart</a><ul>{"".join(individual_links)}</ul></section>'
        )
    (out / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>Reasoning shape comparison</title><h1>Reasoning shape comparison</h1>'
        + "".join(entries),
        encoding="utf-8",
    )


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    plot(args.scores, args.out)


if __name__ == "__main__":
    main()
