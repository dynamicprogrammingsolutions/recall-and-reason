"""Reference evaluation, graph metrics, and numerical sensitivity checks."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from operator import add, mul, sub

from .generate import Cell, Grid, Ref

OPERATORS = {"+": add, "-": sub, "*": mul}
Observer = Callable[[str, int, int, int], None]


@dataclass(frozen=True)
class Analysis:
    answer: tuple[int, ...]
    metrics: dict[str, int | float]
    distributions: dict[str, dict[int, int] | dict[str, int]]


def evaluate(
    grid: Grid,
    *,
    override: tuple[Ref, int] | None = None,
    observe: Observer | None = None,
) -> tuple[tuple[int, ...], ...]:
    """Evaluate with integer arithmetic. Overrides probe one supplied/computed cell."""
    rows = []
    location, forced = override if override is not None else (None, 0)
    for t, initial in enumerate(grid.initial):
        rows.append(
            tuple(forced if location == Ref(t, j) else v for j, v in enumerate(initial))
        )

    def apply(op: str, a: int, b: int) -> int:
        result = OPERATORS[op](a, b)
        if observe is not None:
            observe(op, a, b, result)
        return result

    for t, cells in enumerate(grid.rules, grid.spec.history):
        row = []
        for j, cell in enumerate(cells):
            if location == Ref(t, j):
                row.append(forced)
                continue
            vals = tuple(rows[r.row][r.col] for r in cell.refs)
            if grid.spec.fold == "left":
                value = vals[0]
                for op, x in zip(cell.operators, vals[1:], strict=True):
                    value = apply(op, value, x)
            else:
                value = vals[-1]
                for i in reversed(range(len(cell.operators))):
                    value = apply(cell.operators[i], vals[i], value)
            row.append(value % grid.spec.modulus)
        rows.append(tuple(row))
    return tuple(rows)


def _answer_ancestors(cells: dict[Ref, Cell], targets: list[Ref]) -> set[Ref]:
    seen: set[Ref] = set()
    stack = list(targets)
    while stack:
        ref = stack.pop()
        if ref not in seen:
            seen.add(ref)
            if ref in cells:
                stack.extend(cells[ref].refs)
    return seen & cells.keys()


def _live_counts(
    grid: Grid, last_uses: dict[Ref, int], *, computed_only: bool = False
) -> list[int]:
    """Count values live at each row boundary, after producing the whole row."""
    start = grid.spec.history - 1
    delta = [0] * (grid.spec.rows + 1)
    for ref, death in last_uses.items():
        if computed_only and ref.row <= start:
            continue
        birth = max(start, ref.row)
        delta[birth - start] += 1
        delta[death - start] -= 1
    running, lives = 0, []
    for diff in delta:
        running += diff
        lives.append(running)
    return lives


def _probe(grid: Grid, values: tuple[tuple[int, ...], ...], refs: list[Ref]) -> int:
    return sum(
        evaluate(grid, override=(r, (values[r.row][r.col] + 1) % grid.spec.modulus))[-1]
        != values[-1]
        for r in refs
    )


def analyze(grid: Grid) -> Analysis:
    operator_counts: Counter[str] = Counter()
    intermediate_digits: Counter[int] = Counter()
    max_operand = max_intermediate = 0

    def observe(op: str, a: int, b: int, result: int) -> None:
        nonlocal max_operand, max_intermediate
        operator_counts[op] += 1
        intermediate_digits[len(str(abs(result)))] += 1
        max_operand = max(max_operand, abs(a), abs(b))
        max_intermediate = max(max_intermediate, abs(result))

    values = evaluate(grid, observe=observe)
    cells = {
        Ref(t, j): c
        for t, row in enumerate(grid.rules, grid.spec.history)
        for j, c in enumerate(row)
    }
    targets = [Ref(grid.last_row, j) for j in range(grid.spec.width)]
    relevant = _answer_ancestors(cells, targets)
    depths: dict[Ref, int] = {}
    old_rows: dict[int, set[int]] = {}
    last_use: dict[Ref, int] = {}
    lags: Counter[int] = Counter()
    read_digits: Counter[int] = Counter()
    max_read = 0
    for dest, c in cells.items():
        depths[dest] = 1 + max(depths.get(r, 0) for r in c.refs)
        if dest not in relevant:
            continue
        for r in c.refs:
            lags[dest.row - r.row] += 1
            old_rows.setdefault(dest.row, set()).add(r.row)
            last_use[r] = max(last_use.get(r, 0), dest.row)
            x = values[r.row][r.col]
            max_read = max(max_read, x)
            read_digits[len(str(x))] += 1
    live = _live_counts(grid, last_use)
    computed_live = _live_counts(grid, last_use, computed_only=True)
    # Bounded, deterministic counterfactuals from the oldest actually read seed
    # row and the first computed row. Local probes, not a proof of irreducibility.
    oldest = min(r.row for r in last_use)
    seed_refs = sorted(
        r for r in last_use if r.row == oldest and r.row < grid.spec.history
    )[:4]
    early_refs = sorted(
        r for r in relevant if r.row == grid.spec.history and r.row < grid.last_row
    )[:4]
    return Analysis(
        values[-1],
        {
            "listed_cells": len(cells),
            "answer_path_cells": len(relevant),
            "listed_arithmetic_ops": sum(operator_counts.values()),
            "answer_path_arithmetic_ops": sum(
                len(cells[r].operators) for r in relevant
            ),
            "modulo_reductions": len(cells),
            "longest_cell_chain": max(depths[t] for t in targets),
            "operand_reads": sum(lags.values()),
            "max_lookback": max(lags),
            "mean_lookback": sum(k * v for k, v in lags.items()) / sum(lags.values()),
            "max_distinct_source_rows_per_row": max(map(len, old_rows.values())),
            "peak_live_values": max(live),
            "peak_live_computed_values": max(computed_live),
            "max_read_value": max_read,
            "max_abs_arithmetic_operand": max_operand,
            "max_abs_pre_mod_intermediate": max_intermediate,
            "max_stored_value": max(map(max, values)),
            "tested_seed_cells": len(seed_refs),
            "sensitive_seed_cells": _probe(grid, values, seed_refs),
            "tested_early_cells": len(early_refs),
            "sensitive_early_cells": _probe(grid, values, early_refs),
        },
        {
            "operators": dict(operator_counts),
            "lookback": dict(lags),
            "live_values": dict(Counter(live)),
            "read_digits": dict(read_digits),
            "pre_mod_intermediate_digits": dict(intermediate_digits),
        },
    )
