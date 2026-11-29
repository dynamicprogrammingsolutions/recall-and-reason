"""Generate connected arithmetic grids without benchmark/provider dependencies."""

from __future__ import annotations

from dataclasses import dataclass
from random import Random

VERSION = "grid-v1"


@dataclass(frozen=True)
class Spec:
    rows: int
    width: int
    operations: int
    lags: tuple[int, ...]
    operators: tuple[str, ...] = ("+", "*")
    modulus: int = 7
    seed_min: int = 0
    seed_max: int | None = None
    seed_rows: int | None = None
    fold: str = "right"

    @property
    def history(self) -> int:
        return max(self.lags) if self.seed_rows is None else self.seed_rows

    @property
    def seed_upper(self) -> int:
        return self.modulus - 1 if self.seed_max is None else self.seed_max

    def __post_init__(self) -> None:
        numbers = (
            self.rows,
            self.width,
            self.operations,
            self.modulus,
            self.seed_min,
            self.seed_upper,
            *self.lags,
        )
        if any(type(n) is not int for n in numbers) or (
            self.seed_rows is not None and type(self.seed_rows) is not int
        ):
            raise ValueError("Grid dimensions and numeric bounds must be integers")
        if not (
            1 <= self.width <= 64
            and self.rows >= 1
            and self.width * self.rows <= 10_000
        ):
            raise ValueError("Require 1–64 slots and 1–10,000 computed cells")
        if not (
            self.lags
            and self.lags[0] == 1
            and tuple(sorted(set(self.lags))) == self.lags
            and 1 <= self.history <= 256
            and self.lags[-1] <= 256
        ):
            raise ValueError(
                "Lags must be sorted and unique, include 1, and fit in 256 rows"
            )
        if not (
            1 <= self.operations <= 12
            and self.operations + 1
            <= self.width * sum(lag <= self.history for lag in self.lags)
        ):
            raise ValueError(
                "Require 1–12 operations and enough distinct inputs per cell"
            )
        if not self.operators or set(self.operators) - {"+", "-", "*"}:
            raise ValueError("Operators must come from '+', '-', and '*'")
        if self.fold not in ("left", "right"):
            raise ValueError("Fold must be 'left' or 'right'")
        if not (
            2 <= self.modulus <= 10**9
            and 0 <= self.seed_min <= self.seed_upper < self.modulus
        ):
            raise ValueError(
                "Supplied values must be in [0, modulus), with modulus between 2 and 10**9"
            )


@dataclass(frozen=True, order=True)
class Ref:
    row: int
    col: int

    def __str__(self) -> str:
        return f"R{self.row}.C{self.col + 1}"


@dataclass(frozen=True)
class Cell:
    refs: tuple[Ref, ...]
    operators: tuple[str, ...]

    def expression(self, fold: str) -> str:
        if fold == "left":
            expression = str(self.refs[0])
            for op, ref in zip(self.operators, self.refs[1:], strict=True):
                expression = f"({expression} {op} {ref})"
        else:
            expression = str(self.refs[-1])
            for i in reversed(range(len(self.operators))):
                expression = f"({self.refs[i]} {self.operators[i]} {expression})"
        return expression


@dataclass(frozen=True)
class Grid:
    spec: Spec
    seed: int
    initial: tuple[tuple[int, ...], ...]
    rules: tuple[tuple[Cell, ...], ...]

    @property
    def last_row(self) -> int:
        return self.spec.history + self.spec.rows - 1


def generate(spec: Spec, seed: int) -> Grid:
    """Use independent streams so changing wiring need not change values or operators."""
    if type(seed) is not int:
        raise ValueError("Seed must be an integer")
    values, backbone, wires, ops = (
        Random(f"{VERSION}/{seed}/{label}")
        for label in ("values", "backbone", "wires", "ops")
    )
    initial = tuple(
        tuple(values.randint(spec.seed_min, spec.seed_upper) for _ in range(spec.width))
        for _ in range(spec.history)
    )
    relative_refs = tuple((lag, col) for lag in spec.lags for col in range(spec.width))
    rows = []
    # Sample relative references by index to avoid constructing a large pool per cell.
    for t in range(spec.history, spec.history + spec.rows):
        capacity = spec.width * sum(lag <= t for lag in spec.lags)
        prev = list(range(spec.width))
        backbone.shuffle(prev)
        row = []
        for predecessor in prev:
            # Every cell gets a unique predecessor from the previous row. This
            # ensures the whole computed grid has paths into the final row.
            others = wires.sample(range(capacity - 1), spec.operations)
            offsets = [relative_refs[i + (i >= predecessor)] for i in others]
            refs = (
                Ref(t - 1, predecessor),
                *(Ref(t - lag, col) for lag, col in offsets),
            )
            row.append(
                Cell(
                    refs,
                    tuple(ops.choice(spec.operators) for _ in range(spec.operations)),
                )
            )
        rows.append(tuple(row))
    return Grid(spec, seed, initial, tuple(rows))


def render(grid: Grid) -> str:
    s = grid.spec
    lines = [
        f"Each row has {s.width} columns, C1 through C{s.width}. R0.C1 means column C1 of row R0.",
        "Only the rows listed under Given are supplied. Compute the later rows from the formulas.",
        f"Evaluate each parenthesized expression, then store its nonnegative remainder modulo {s.modulus}.",
        "All references read stored values from earlier rows.",
        "",
        "Given:",
        *(f"R{i} = ({', '.join(map(str,row))})" for i, row in enumerate(grid.initial)),
        "",
        "Formulas (apply the remainder rule after each formula):",
    ]
    for t, cells in enumerate(grid.rules, s.history):
        lines.extend(
            f"{Ref(t,j)} = {cell.expression(s.fold)}" for j, cell in enumerate(cells)
        )
    lines.extend(
        (
            "",
            f"Return only R{grid.last_row} as comma-separated integers in column order.",
        )
    )
    return "\n".join(lines) + "\n"
