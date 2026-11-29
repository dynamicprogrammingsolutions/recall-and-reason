"""Freeze matched grids that spread operand uses across a chosen row boundary."""

from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path
from random import Random

from recallbench.runner import json_write

from .analyze import analyze
from .cli import describe, load_spec, matches
from .generate import Grid, Ref, generate, render
from .sweep import LIVE


def hold_computed_frontier(grid: Grid, cut: int) -> Grid:
    """Keep all computed slots through `cut` live at that row boundary.

    Reserve one later read for each earlier slot not already covered by the
    last row's backbone. Change only auxiliary operands, not arithmetic.
    """
    s = grid.spec
    if not 1 <= cut < s.rows or cut - 1 > (s.rows - cut) * s.operations:
        raise ValueError("Not enough later operand positions to hold this frontier")
    rng = Random(f"{grid.seed}/frontier-v1/{cut}")
    rows = [list(row) for row in grid.rules]
    old = [Ref(s.history + i, c) for i in range(cut - 1) for c in range(s.width)]
    positions = [
        (i, c, k)
        for i in range(cut, s.rows)
        for c in range(s.width)
        for k in range(1, s.operations + 1)
    ]
    rng.shuffle(old)
    rng.shuffle(positions)
    for ref in old:
        found = next(
            (
                ix
                for ix, (i, c, k) in enumerate(positions)
                if s.history + i - ref.row in s.lags
                and all(r != ref for j, r in enumerate(rows[i][c].refs) if j != k)
            ),
            None,
        )
        if found is None:
            raise ValueError(
                "Allowed lags or distinct operands prevent the requested frontier"
            )
        i, c, k = positions.pop(found)
        cell = rows[i][c]
        rows[i][c] = replace(cell, refs=cell.refs[:k] + (ref,) + cell.refs[k + 1 :])
    return replace(grid, rules=tuple(tuple(row) for row in rows))


def freeze_pairs(plan: dict, out: Path) -> list[dict]:
    result = []
    seen = set()
    for number, workload in enumerate(plan["workloads"]):
        rows = workload["rows"]
        rng = Random(f'{plan["seed"]}/{rows}')
        accepted = 0
        for tried in range(1, plan["candidate_cap"] + 1):
            seed = rng.getrandbits(64)
            candidates = []
            for condition in plan["conditions"]:
                max_lag = workload["lag_caps"][condition]
                spec = load_spec(
                    plan["grid"] | {"rows": rows, "lags": list(range(1, max_lag + 1))}
                )
                grid = generate(spec, seed)
                if condition in workload["cuts"]:
                    grid = hold_computed_frontier(grid, workload["cuts"][condition])
                report = analyze(grid)
                targets = plan["targets"] | {LIVE: workload["live_bands"][condition]}
                if not matches(report, targets):
                    break
                prompt = render(grid)
                meta = describe(grid, report, prompt)
                candidates.append(
                    meta
                    | {
                        "prompt": prompt,
                        "stratum": number,
                        "rows_band": [rows, rows],
                        "live_band": targets[LIVE],
                        "condition": condition,
                        "pair": f"{rows}-{accepted+1:02d}",
                        "candidate_index": tried,
                    }
                )
            if len(candidates) != len(plan["conditions"]):
                continue
            ids = {r["id"] for r in candidates}
            if len(ids) != len(candidates) or ids & seen:
                continue
            seen.update(ids)
            result.extend(candidates)
            accepted += 1
            if accepted == workload["pairs"]:
                break
        if accepted != workload["pairs"]:
            raise ValueError(
                f'{rows} rows: found {accepted}/{workload["pairs"]} matched sets'
            )
    json_write(out, result)
    return result


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if a.out.exists():
        p.error("Freeze to a new path")
    freeze_pairs(json.loads(a.plan.read_text()), a.out)


if __name__ == "__main__":
    main()
