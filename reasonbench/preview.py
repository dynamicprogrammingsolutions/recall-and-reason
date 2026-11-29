"""Generate stratified, offline benchmark presets and separate gray-dot previews."""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import asdict, dataclass
from html import escape
from itertools import pairwise
from math import ceil, floor, log2
from pathlib import Path
from random import Random

from recallbench.runner import json_write

from .charts import line, svg, test_name, text
from .cli import matrix_tasks


@dataclass(frozen=True)
class Sample:
    depth: int
    width: int
    seed: int

    @property
    def evaluations(self) -> int:
        return self.depth * self.width


def design_samples(design: dict) -> list[Sample]:
    """Choose unique integer pairs with equal sample counts per log-space cell."""
    rng = Random(design["seed"])
    n = design["per_cell"]
    depth_edges = design["depth_edges"]
    width_edges = design["width_edges"]
    if (
        n < 1
        or len(depth_edges) < 2
        or len(width_edges) < 2
        or any(
            a < 1 or a >= b
            for edges in (depth_edges, width_edges)
            for a, b in pairwise(edges)
        )
    ):
        raise ValueError(
            "Expected positive and strictly increasing band edges and a positive quota"
        )
    points: list[Sample] = []
    max_work = design["max_evaluations"]
    for a, b in pairwise(depth_edges):
        for c, d in pairwise(width_edges):
            eligible = [
                (i, j) for i in range(a, b) for j in range(c, d) if i * j <= max_work
            ]
            if len(eligible) < n:
                raise ValueError(
                    f"Cell {a}–{b-1} × {c}–{d-1} has fewer than {n} legal shapes"
                )
            # Weighted sampling without replacement approximates a continuous
            # uniform draw in log depth and log width, including within a band.
            for _ in range(n):
                i, j = rng.choices(
                    eligible, weights=[1 / (x * y) for x, y in eligible]
                )[0]
                eligible.remove((i, j))
                points.append(Sample(i, j, rng.getrandbits(64)))
    rng.shuffle(points)
    return points


def draw_preview(sets: list[tuple[dict, list[Sample]]], axis: str) -> str:
    left, right, top, bottom = 78, 540, 101, 377
    label_y = "Width" if axis == "width" else "Evaluations (depth × width)"
    header = f"Depth × { 'width' if axis == 'width' else 'evaluations' }"
    min_depth = min(d["depth_edges"][0] for d, _ in sets)
    max_depth = max(d["depth_edges"][-1] - 1 for d, _ in sets)
    min_y, max_y = (
        (
            min(d["width_edges"][0] for d, _ in sets),
            max(d["width_edges"][-1] - 1 for d, _ in sets),
        )
        if axis == "width"
        else (
            min(d["depth_edges"][0] * d["width_edges"][0] for d, _ in sets),
            max(d["max_evaluations"] for d, _ in sets),
        )
    )
    lx, hx = floor(log2(min_depth)), ceil(log2(max_depth))
    ly, hy = floor(log2(min_y)), ceil(log2(max_y))

    def px(d: int) -> float:
        return left + 6 + (right - left - 12) * (log2(d) - lx) / max(hx - lx, 1)

    def py(v: int) -> float:
        return bottom - 6 - (bottom - top - 12) * (log2(v) - ly) / max(hy - ly, 1)

    body = [
        text(19, 35, header, 25, bold=True),
        text(
            19,
            61,
            "Offline design preview · task-specific ranges · identical scales across panels",
            13,
            color="#50617c",
        ),
    ]
    for idx, (design, samples) in enumerate(sets):
        title = test_name(f'{design["family"]}/text')
        body.extend(
            [
                f'<g transform="translate({15+idx*580} 79)">',
                '<rect width="563" height="435" rx="12" fill="white" stroke="#dbe3ef"/>',
                text(16, 28, title, 17, bold=True),
                text(
                    16,
                    52,
                    f"{len(samples)} gray dots · one proposed instance per dot · no results yet",
                    11,
                ),
                text(
                    16,
                    72,
                    f'Depth {design["depth_edges"][0]}–{design["depth_edges"][-1]-1} · width {design["width_edges"][0]}–{design["width_edges"][-1]-1} · cap {design["max_evaluations"]:,} evaluations',
                    11,
                    color="#50617c",
                ),
            ]
        )
        for power in range(lx, hx + 1):
            x = px(2**power)
            body.extend(
                [
                    line(x, top, x, bottom, "#e7edf6"),
                    text(x, bottom + 19, str(2**power), 11, anchor="middle"),
                ]
            )
        for power in range(ly, hy + 1):
            y = py(2**power)
            body.extend(
                [
                    line(left, y, right, y, "#e7edf6"),
                    text(left - 8, y + 4, f"{2**power:,}", 11, anchor="end"),
                ]
            )
        if axis == "width":
            for edge in design["depth_edges"][1:-1]:
                body.append(line(px(edge), top, px(edge), bottom, "#c6d2e3"))
            for edge in design["width_edges"][1:-1]:
                body.append(line(left, py(edge), right, py(edge), "#c6d2e3"))
        body.extend(
            [
                line(left, bottom, right, bottom, "#9aabc3"),
                line(left, top, left, bottom, "#9aabc3"),
                text(
                    (left + right) / 2,
                    bottom + 39,
                    "Depth (log scale)",
                    12,
                    anchor="middle",
                    bold=True,
                ),
                f'<g transform="translate(21 {(top+bottom)/2:g}) rotate(-90)">{text(0,0,label_y+" · log scale",12,anchor="middle",bold=True)}</g>',
            ]
        )
        for i, p in enumerate(samples, 1):
            y = p.width if axis == "width" else p.evaluations
            title = escape(
                f"Preset {i}: depth {p.depth}, width {p.width}, evaluations {p.evaluations}"
            )
            body.append(
                f'<circle cx="{px(p.depth):.2f}" cy="{py(y):.2f}" r="4.9" fill="#667181" fill-opacity=".86" stroke="white" stroke-width=".75"><title>{title}</title></circle>'
            )
        body.append("</g>")
    return svg(580 * len(sets) + 13, 530, header, body)


def preview(config: dict, plans: Path, out: Path) -> None:
    sets = [(d, design_samples(d)) for d in config["designs"]]
    plans.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    all_rows = []
    for design, samples in sets:
        family = design["family"]
        matrix = {"families": [family], "samples": [asdict(p) for p in samples]}
        tasks = matrix_tasks(matrix)
        if len({t.prompt for t in tasks}) != len(samples):
            raise ValueError(f"Duplicate rendered prompt for {family}")
        plan = dict(config["run"], matrix=matrix)
        json_write(plans / f"{family}-plan.json", plan)
        all_rows.extend(
            dict(family=family, preset=i, **asdict(s), evaluations=s.evaluations)
            for i, s in enumerate(samples, 1)
        )
    with (out / "presets.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(all_rows[0]))
        writer.writeheader()
        writer.writerows(all_rows)
    for axis in ("width", "evaluations"):
        (out / f"depth-{axis}.svg").write_text(
            draw_preview(sets, axis), encoding="utf-8"
        )


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("design", "plans", "out"):
        p.add_argument(f"--{flag}", type=Path, required=True)
    args = p.parse_args()
    preview(json.loads(args.design.read_text()), args.plans, args.out)


if __name__ == "__main__":
    main()
