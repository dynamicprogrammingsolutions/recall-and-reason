"""Offline stratified loop-grid suite with four equivalent presentations."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from itertools import pairwise
from math import log
from pathlib import Path
from random import Random

from .loop import VERSION, LoopSpec, Puzzle, generate
from .loop_analyze import LoopAnalysis, analyze
from .loop_preview import _marker
from .loop_render import RENDERER_VERSION, expand, render_variants, shuffle
from .plot import txt


@dataclass(frozen=True)
class Candidate:
    puzzle: Puzzle
    analysis: LoopAnalysis
    work: int
    live: int

    @property
    def family(self) -> tuple[int, int]:
        s = self.puzzle.spec
        return s.columns, s.calculations


def _bands(plan: dict, axis: str) -> list[tuple[int, int]]:
    edges = plan[axis]
    if (
        len(edges) < 2
        or any(type(n) is not int or n <= 0 for n in edges)
        or any(a >= b for a, b in pairwise(edges))
    ):
        raise ValueError(f"{axis}: expected increasing positive integer edges")
    return list(pairwise(edges))


def stratify(plan: dict) -> tuple[list[Candidate], list[dict]]:
    xs, ys = _bands(plan, "operations_edges"), _bands(plan, "live_edges")
    quota = plan["per_band"]
    seed = plan["seed"]
    min_sensitive = plan.get("min_sensitive_initial_cells", 0)
    if type(quota) is not int or quota < 1:
        raise ValueError("per_band must be a positive integer")
    if type(min_sensitive) is not int or min_sensitive < 0:
        raise ValueError("min_sensitive_initial_cells must be a nonnegative integer")
    pool: dict[tuple[int, int], list[Candidate]] = defaultdict(list)
    for size in sorted(set(plan["sizes"])):
        for k in sorted(set(plan["calculations_per_cell"])):
            unit = size * k
            if unit < 1:
                raise ValueError("size and calculations must be positive")
            if k >= size:
                # References are distinct across all outputs in a phase.
                continue
            first = (xs[0][0] + unit - 1) // unit
            last = (xs[-1][-1] - 1) // unit
            for steps in range(max(first, size), last + 1):
                repeat, tail = divmod(steps, size)
                p = generate(
                    LoopSpec(size, k, repeat, plan.get("modulus", 7), tail=tail), seed
                )
                report = analyze(p)
                live = report.metrics["peak_live_computed_values"]
                assert type(live) is int
                work = steps * unit
                band = next(
                    (
                        (i, j)
                        for i, (a, b) in enumerate(xs)
                        if a <= work < b
                        for j, (c, d) in enumerate(ys)
                        if c <= live < d
                    ),
                    None,
                )
                sensitivity = report.metrics["initial_cells_sensitive_to_plus_one"]
                assert type(sensitivity) is int
                if (
                    band is None
                    or report.metrics["cycle_period_rows"] is not None
                    or sensitivity < min_sensitive
                ):
                    continue
                pool[band].append(Candidate(p, report, work, live))
    if not pool:
        raise ValueError("No surviving candidates in the requested bands")
    rng = Random(f"loop-band-selection-v1/{seed}")
    global_usage: Counter[tuple[int, int]] = Counter()
    picked: dict[tuple[int, int], list[Candidate]] = {}
    order = sorted(pool, key=lambda c: (len({p.family for p in pool[c]}), c))
    for i, j in order:
        options = pool[i, j]
        by_family = defaultdict(list)
        for candidate in options:
            by_family[candidate.family].append(candidate)
        chosen = []
        if plan.get("anchor_high_corner") and (i, j) == (len(xs) - 1, len(ys) - 1):
            anchor = max(options, key=lambda p: (p.live, p.work))
            chosen.append(anchor)
            by_family.pop(anchor.family)
            global_usage[anchor.family] += 1
        while by_family and len(chosen) < quota:
            lowest = min(global_usage[f] for f in by_family)
            family = rng.choice(
                sorted(f for f in by_family if global_usage[f] == lowest)
            )
            choices = by_family.pop(family)
            # Within one family, favor spread into the interior of each log band
            # without letting a large supply of repeated prefixes dominate.
            x0, x1 = xs[i]
            y0, y1 = ys[j]

            def score(p: Candidate) -> float:
                x = log(p.work / x0) / log(x1 / x0)
                y = log(p.live / y0) / log(y1 / y0)
                return (x - (0.35 if not chosen else 0.65)) ** 2 + (
                    y - (0.45 if not chosen else 0.55)
                ) ** 2

            chosen.append(min(choices, key=score))
            global_usage[family] += 1
        picked[i, j] = chosen
    coverage = [
        {
            "ops_min": a,
            "ops_max": b - 1,
            "live_min": c,
            "live_max": d - 1,
            "candidates": len(pool[i, j]),
            "distinct_families": len({p.family for p in pool[i, j]}),
            "selected": len(picked.get((i, j), ())),
        }
        for i, (a, b) in enumerate(xs)
        for j, (c, d) in enumerate(ys)
    ]
    return [p for band in sorted(picked) for p in picked[band]], coverage


def _write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _plot(rows: list[dict], plan: dict) -> str:
    xs, ys = plan["operations_edges"], plan["live_edges"]
    left, right, top, bottom = 86, 951, 108, 389

    def px(x: int) -> float:
        return left + (right - left) * log(x / xs[0]) / log(xs[-1] / xs[0])

    def py(y: int) -> float:
        return bottom - (bottom - top) * log(y / ys[0]) / log(ys[-1] / ys[0])

    palette = dict(
        zip(
            sorted({r["size"] for r in rows}),
            ("#366b91", "#9b6b31", "#796bad", "#4f827d", "#a34c72", "#46516e") * 5,
        )
    )
    format_count = len(plan["variants"]) if "variants" in plan else 4
    formats = (
        "one presentation" if format_count == 1 else f"{format_count} presentations"
    )
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 982 455" role="img" aria-label="Frozen loop-grid distribution">',
        '<rect width="982" height="455" fill="#f2f5fa"/>',
        '<g font-family="system-ui,sans-serif" fill="#24324a">',
        txt(
            20,
            34,
            "Frozen distribution · operations × peak live values",
            size=23,
            weight=650,
        ),
        txt(
            20,
            59,
            f"{len(rows)} puzzles · {formats} per puzzle · no model calls",
            size=13,
        ),
    ]
    for i, (size, color) in enumerate(palette.items()):
        x = 26 + i * 78
        out.extend((_marker(x, 81, 1, color), txt(x + 10, 85, f"Size {size}", size=11)))
    for x, k in ((550, 1), (674, 2)):
        out.extend(
            (_marker(x, 81, k, "#566176"), txt(x + 11, 85, f"{k} calc/cell", size=11))
        )
    out.append(
        f'<rect x="{left}" y="{top}" width="{right-left}" height="{bottom-top}" fill="white" stroke="#dce5ef"/>'
    )
    for xx in xs:
        x = px(xx)
        out.extend(
            (
                f'<path d="M{x:g},{top}V{bottom}" stroke="#dde6f0"/>',
                txt(
                    x,
                    bottom + 19,
                    str(xx if xx != xs[-1] else xx - 1),
                    size=11,
                    anchor="middle",
                ),
            )
        )
    for yy in ys:
        y = py(yy)
        out.extend(
            (
                f'<path d="M{left},{y:g}H{right}" stroke="#dde6f0"/>',
                txt(left - 8, y + 4, str(yy), size=11, anchor="end"),
            )
        )
    counts = Counter(
        (r["binary_operations"], r["peak_live_computed_values"]) for r in rows
    )
    seen: Counter = Counter()
    for r in rows:
        key = r["binary_operations"], r["peak_live_computed_values"]
        dx = (seen[key] - (counts[key] - 1) / 2) * 9
        seen[key] += 1
        out.append(
            _marker(
                px(key[0]) + dx,
                py(key[1]),
                r["calculations"],
                palette[r["size"]],
                f"{r['id']} · {key[0]} operations · {key[1]} peak live",
            )
        )
    out.extend(
        (
            txt(
                (left + right) / 2,
                433,
                "Binary operations (log scale)",
                anchor="middle",
                weight=600,
            ),
            '<g transform="translate(23 247) rotate(-90)">',
            txt(
                0,
                0,
                "Peak live computed values (log scale)",
                anchor="middle",
                weight=600,
            ),
            "</g></g></svg>",
        )
    )
    return "\n".join(out) + "\n"


def _write_bundle(
    root: Path, puzzle: Puzzle, analysis: LoopAnalysis, variants: tuple[str, ...] | None
) -> dict:
    prompts = render_variants(puzzle)
    if variants is not None:
        prompts = {name: prompts[name] for name in variants}
    root.mkdir()
    for name, text in prompts.items():
        (root / f"{name}.txt").write_text(text, encoding="utf8")
    program = expand(puzzle)
    layout = {}
    for name, defs in (
        ("ordered", program.definitions),
        ("shuffled", shuffle(program, puzzle.seed)),
    ):
        pos = {c.id: i for i, c in enumerate(defs)}
        gaps = [pos[cell.id] - pos[arg] for cell in defs for arg in cell.arguments]
        layout[name] = {
            "forward_references": sum(g < 0 for g in gaps),
            "largest_definition_gap": max(map(abs, gaps), default=0),
        }
    private = {
        "generator": VERSION,
        "renderer": RENDERER_VERSION,
        "seed": puzzle.seed,
        "spec": asdict(puzzle.spec),
        **asdict(analysis),
        "definition_layout": layout,
        "prompt_characters": {k: len(v) for k, v in prompts.items()},
    }
    (root / "analysis.json").write_text(
        json.dumps(private, indent=2) + "\n", encoding="utf8"
    )
    return {
        "id": root.name,
        "seed": puzzle.seed,
        **asdict(puzzle.spec),
        **analysis.metrics,
    }


def freeze(plan: dict, out: Path) -> list[dict]:
    if out.exists():
        raise ValueError("Choose a new output directory")
    chosen, coverage = stratify(plan)
    variants = tuple(plan["variants"]) if "variants" in plan else None
    if variants is not None and (not variants or len(set(variants)) != len(variants)):
        raise ValueError("variants must contain distinct prompt formats")
    out.mkdir(parents=True)
    rows = []
    for cand in chosen:
        p = cand.puzzle
        s = p.spec
        rows.append(
            _write_bundle(
                out / f"s{s.size}-k{s.calculations}-n{s.updates}",
                p,
                cand.analysis,
                variants,
            )
        )
    _write_csv(out / "presets.csv", rows)
    _write_csv(out / "coverage.csv", coverage)
    (out / "distribution.svg").write_text(_plot(rows, plan), encoding="utf8")
    if "sample" in plan:
        demo = generate(LoopSpec(**plan["sample"]), plan["seed"])
        _write_bundle(out / "sample", demo, analyze(demo), variants)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    a = parser.parse_args()
    try:
        plan = json.loads(a.plan.read_text())
        rows = freeze(plan, a.out)
    except (OSError, TypeError, KeyError, ValueError) as e:
        parser.error(str(e))
    count = len(plan["variants"]) if "variants" in plan else 4
    print(f"{len(rows)} puzzles, {count} prompt(s) each, written to {a.out}")


if __name__ == "__main__":
    main()
