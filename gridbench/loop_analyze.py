"""Reference solution and measured properties of repeated window rules."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .loop import Puzzle, Rule


@dataclass(frozen=True)
class LoopAnalysis:
    answer: tuple[int, ...]
    metrics: dict[str, int | float | None]
    density_per_phase: tuple[float, ...]


def evaluate(
    puzzle: Puzzle,
    *,
    initial: tuple[tuple[int, ...], ...] | None = None,
    raw: Callable[[int], None] | None = None,
) -> tuple[tuple[int, ...], ...]:
    """Return supplied and generated rows in time order, without cycle skipping."""
    rows = list(puzzle.initial if initial is None else initial)
    modulus = puzzle.spec.modulus
    for i in range(puzzle.spec.updates):
        phase = puzzle.rules[i % puzzle.spec.phases]

        def cell(rule: Rule) -> int:
            values = [rows[-operand.lag][operand.column] for operand in rule.operands]
            result = values[0]
            for op, v in zip(rule.operations, values[1:], strict=True):
                intermediate = result * v if op == "*" else result + v
                if raw is not None:
                    raw(intermediate)
                result = intermediate % modulus
            return result

        rows.append(tuple(cell(rule) for rule in phase))
    return tuple(rows)


def _liveness(puzzle: Puzzle) -> tuple[int, int, int]:
    width = puzzle.spec.columns
    height = puzzle.spec.window_rows
    total = height + puzzle.spec.updates
    frontier = [(total - 1, j) for j in range(width)]
    ancestors: set[tuple[int, int]] = set()
    last_use: dict[tuple[int, int], int] = {}
    while frontier:
        node = frontier.pop()
        if node in ancestors:
            continue
        ancestors.add(node)
        row, col = node
        if row < height:
            continue
        for o in puzzle.rules[(row - height) % puzzle.spec.phases][col].operands:
            source = (row - o.lag, o.column)
            last_use[source] = max(last_use.get(source, 0), row)
            frontier.append(source)
    start = height - 1
    all_delta = [0] * (total - start)
    computed_delta = [0] * (total - start)
    for (row, _), last in last_use.items():
        birth = max(start, row) - start
        end = last - start
        all_delta[birth] += 1
        all_delta[end] -= 1
        if row >= height:
            computed_delta[birth] += 1
            computed_delta[end] -= 1
    nall = ncomputed = peak = peak_computed = 0
    for a, b in zip(all_delta, computed_delta, strict=True):
        nall += a
        ncomputed += b
        peak = max(peak, nall)
        peak_computed = max(peak_computed, ncomputed)
    return sum(r >= height for r, _ in ancestors), peak, peak_computed


def _cycle(
    puzzle: Puzzle, trace: tuple[tuple[int, ...], ...]
) -> tuple[int, int] | None:
    s = puzzle.spec
    seen: dict[tuple, int] = {}
    for t in range(s.updates + 1):
        state = (t % s.phases, trace[t : t + s.window_rows])
        if state in seen:
            return seen[state], t - seen[state]
        seen[state] = t
    return None


def analyze(puzzle: Puzzle) -> LoopAnalysis:
    s = puzzle.spec
    max_raw = 0

    def see(value: int) -> None:
        nonlocal max_raw
        max_raw = max(max_raw, value)

    trace = evaluate(puzzle, raw=see)
    answer = trace[-1]
    nlive, peak, peak_computed = _liveness(puzzle)
    period = _cycle(puzzle, trace)
    capacity = s.columns * s.window_rows
    density = tuple(
        len({r for cell in phase for r in cell.operands}) / capacity
        for phase in puzzle.rules
    )
    sensitive = 0
    for i, row in enumerate(puzzle.initial):
        for j, value in enumerate(row):
            perturbed = row[:j] + ((value + 1) % s.modulus,) + row[j + 1 :]
            swapped = puzzle.initial[:i] + (perturbed,) + puzzle.initial[i + 1 :]
            sensitive += int(evaluate(puzzle, initial=swapped)[-1] != answer)
    return LoopAnalysis(
        answer,
        {
            "computed_rows": s.updates,
            "binary_operations": s.columns * s.updates * s.calculations,
            "modulo_reductions": s.columns * s.updates * s.calculations,
            "window_capacity": capacity,
            "reference_slots_per_phase": s.columns * (s.calculations + 1),
            "max_lookback": max(
                r.lag for p in puzzle.rules for c in p for r in c.operands
            ),
            "mean_density": sum(density) / len(density),
            "min_density": min(density),
            "max_density": max(density),
            "answer_path_cells": nlive,
            "answer_path_binary_operations": nlive * s.calculations,
            "answer_path_cell_fraction": nlive / (s.columns * s.updates),
            "structurally_dead_computed_cells": s.columns * s.updates - nlive,
            "structurally_dead_computed_fraction": 1 - nlive / (s.columns * s.updates),
            "peak_live_values": peak,
            "peak_live_computed_values": peak_computed,
            "peak_pre_modulo_value": max_raw,
            "initial_cells_sensitive_to_plus_one": sensitive,
            "cycle_start_row": period[0] if period else None,
            "cycle_period_rows": period[1] if period else None,
            "rows_skippable_by_detected_cycle": (
                ((s.updates - period[0]) // period[1]) * period[1] if period else 0
            ),
        },
        density,
    )
