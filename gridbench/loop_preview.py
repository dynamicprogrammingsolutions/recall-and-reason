"""Freeze and plot all repeat presets in an operation band, without model calls."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from dataclasses import asdict
from html import escape
from pathlib import Path
from typing import Any

from .loop import VERSION, LoopSpec, generate, render, render_javascript
from .loop_analyze import analyze
from .plot import txt


def presets(plan: dict[str, Any]) -> list[LoopSpec]:
    lo, hi = plan["operation_range"]
    if type(lo) is not int or type(hi) is not int or not 1 <= lo <= hi:
        raise ValueError("Expected inclusive positive operation bounds")
    settings = []
    for size in sorted(set(plan["sizes"])):
        phases = plan.get("rule_rows")
        if phases is None:
            phases = size
        for k in sorted(set(plan["calculations_per_cell"])):
            unit = size * phases * k
            if unit < 1:
                raise ValueError("Size, rule rows and calculations must be positive")
            for repeats in range((lo + unit - 1) // unit, hi // unit + 1):
                settings.append(
                    LoopSpec(
                        size, k, repeats, plan.get("modulus", 7), plan.get("rule_rows")
                    )
                )
    if not settings:
        raise ValueError("No presets fit this operation range")
    return settings


def _marker(
    x: float,
    y: float,
    calculations: int,
    color: str,
    tooltip: str = "",
    *,
    cycle: bool = False,
) -> str:
    title = f"<title>{escape(tooltip)}</title>" if tooltip else ""
    style = (
        f'fill="white" stroke="{color}" stroke-width="1.8"'
        if cycle
        else f'fill="{color}" stroke="white"'
    )
    if calculations == 1:
        return f'<circle cx="{x:g}" cy="{y:g}" r="5.5" {style}>{title}</circle>'
    if calculations == 2:
        return f'<rect x="{x-4.8:g}" y="{y-4.8:g}" width="9.6" height="9.6" {style}>{title}</rect>'
    return f'<path d="M{x:g},{y-6:g}l6,6l-6,6l-6,-6Z" {style}>{title}</path>'


def chart(rows: list[dict], *, density: bool = False) -> str:
    title = (
        "Operations × rule density"
        if density
        else "Operations × peak live computed values"
    )
    ykey = "mean_density" if density else "peak_live_computed_values"
    width, height = 990, 466
    left, right, top, bottom = 86, 958, 113, 394
    xlo = min(x["binary_operations"] for x in rows)
    xhi = max(x["binary_operations"] for x in rows)
    step = 20 if xhi - xlo >= 50 else max(1, (xhi - xlo) // 4)
    if xlo == xhi:
        xhi += 1
    ymax = 1.0 if density else max(4, ((max(x[ykey] for x in rows) + 3) // 4) * 4)
    yticks = [i / 5 for i in range(6)] if density else list(range(0, int(ymax) + 1, 4))
    colors = ("#366b91", "#9b6b31", "#796bad", "#4f827d", "#a34c72", "#46516e")
    sizes = sorted({x["size"] for x in rows})
    palette = {s: colors[i % len(colors)] for i, s in enumerate(sizes)}

    def px(n: int) -> float:
        return left + 9 + (right - left - 18) * (n - xlo) / (xhi - xlo)

    def py(n: float) -> float:
        return bottom - 8 - (bottom - top - 16) * n / ymax

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">',
        f'<rect width="{width}" height="{height}" fill="#f2f5fa"/>',
        '<g font-family="system-ui, sans-serif" fill="#24324a">',
        txt(24, 36, title, size=24, weight=650),
        txt(
            24,
            59,
            f"{len(rows)} offline presets · one seed · all integer repeats in the work band · no model results",
            size=13,
        ),
    ]
    for i, (size, col) in enumerate(palette.items()):
        x = 30 + i * 85
        lines.extend((_marker(x, 82, 1, col), txt(x + 11, 86, f"Size {size}", size=12)))
    for i, k in enumerate(sorted({x["calculations"] for x in rows})):
        x = width - 38 - 130 * (len({r["calculations"] for r in rows}) - i)
        lines.extend(
            (_marker(x, 82, k, "#566176"), txt(x + 11, 86, f"{k} calc/cell", size=12))
        )
    lines.extend(
        (
            _marker(520, 82, 1, "#566176", cycle=True),
            txt(532, 86, "Cycle detected", size=12),
        )
    )
    lines.append(
        f'<rect x="{left}" y="{top}" width="{right-left}" height="{bottom-top}" fill="white" stroke="#d7dfe9"/>'
    )
    for x in range(((xlo + step - 1) // step) * step, xhi + 1, step):
        u = px(x)
        lines.extend(
            (
                f'<path d="M{u:g},{top}V{bottom}" stroke="#e3e9f1"/>',
                txt(u, bottom + 20, str(x), anchor="middle", size=11),
            )
        )
    for y in yticks:
        v = py(y)
        lines.extend(
            (
                f'<path d="M{left},{v:g}H{right}" stroke="#e3e9f1"/>',
                txt(
                    left - 9,
                    v + 4,
                    f"{y:.0%}" if density else str(y),
                    anchor="end",
                    size=11,
                ),
            )
        )
    # Shift coincident coordinates only; actual values always appear in the tooltip and CSV.
    coords = Counter((r["binary_operations"], r[ykey]) for r in rows)
    seen: Counter = Counter()
    for row in rows:
        xy = (row["binary_operations"], row[ykey])
        shift = (seen[xy] - (coords[xy] - 1) / 2) * 10
        seen[xy] += 1
        tooltip = f"{row['id']}: {xy[0]} ops; {row['peak_live_computed_values']} peak live; {row['mean_density']:.1%} density; repeat {row['repeat']}"
        cycle = row["cycle_period_rows"] is not None
        if cycle:
            tooltip += f"; cycle after row {row['cycle_start_row']}, period {row['cycle_period_rows']} rows"
        lines.append(
            _marker(
                px(xy[0]) + shift,
                py(xy[1]),
                row["calculations"],
                palette[row["size"]],
                tooltip,
                cycle=cycle,
            )
        )
    lines.extend(
        (
            txt(
                (left + right) / 2,
                442,
                "Binary operations (excluding modulo)",
                anchor="middle",
                size=13,
                weight=550,
            ),
            '<g transform="translate(26 253) rotate(-90)">',
            txt(
                0,
                0,
                (
                    "Distinct reads / window capacity"
                    if density
                    else "Peak live computed values"
                ),
                anchor="middle",
                size=13,
                weight=550,
            ),
            "</g>",
            "</g>",
            "</svg>",
        )
    )
    return "\n".join(lines) + "\n"


def freeze(plan: dict[str, Any], out: Path) -> list[dict]:
    settings = presets(plan)
    if out.exists():
        raise ValueError("Choose a new output directory")
    out.mkdir(parents=True)
    records = []
    for spec in settings:
        puzzle = generate(spec, plan["seed"])
        result = analyze(puzzle)
        identifier = f"s{spec.size}-k{spec.calculations}-r{spec.repeat}"
        bundle = out / identifier
        bundle.mkdir()
        (bundle / "prompt.txt").write_text(render(puzzle), encoding="utf8")
        for filename, compact in (("clean.js", False), ("compact.js", True)):
            (bundle / filename).write_text(
                render_javascript(puzzle, compact=compact), encoding="utf8"
            )
        (bundle / "analysis.json").write_text(
            json.dumps(
                {
                    "generator": VERSION,
                    "seed": puzzle.seed,
                    "spec": asdict(spec),
                    **asdict(result),
                },
                indent=2,
            )
            + "\n",
            encoding="utf8",
        )
        records.append(
            {
                "id": identifier,
                "seed": puzzle.seed,
                "size": spec.size,
                "calculations": spec.calculations,
                "repeat": spec.repeat,
                "modulus": spec.modulus,
                "rule_rows": spec.phases,
                **result.metrics,
            }
        )
    with (out / "presets.csv").open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    for name, is_density in [("work-live.svg", False), ("work-density.svg", True)]:
        (out / name).write_text(chart(records, density=is_density), encoding="utf8")
    return records


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    try:
        rows = freeze(json.loads(a.plan.read_text()), a.out)
    except (KeyError, TypeError, ValueError, OSError) as exc:
        p.error(str(exc))
    print(f"{len(rows)} loop-grid presets written to {a.out}")


if __name__ == "__main__":
    main()
