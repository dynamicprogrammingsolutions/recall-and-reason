"""Seeded output-connected rectangular arithmetic graphs for ordered prompts."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from random import Random
from typing import Literal

from .loop_render import Definition, Program, cell_identifiers

VERSION = "rectangle-grid-v1"


@dataclass(frozen=True)
class RectangleSpec:
    width: int
    rows: int
    lookback: int
    calculations: int
    outputs: int = 2
    modulus: int = 7
    wiring: Literal["spread", "spine"] = "spread"

    def __post_init__(self) -> None:
        dimensions = (
            self.width,
            self.rows,
            self.lookback,
            self.calculations,
            self.outputs,
            self.modulus,
        )
        if any(type(n) is not int or n < 1 for n in dimensions):
            raise ValueError(
                "Rectangle dimensions and modulus must be positive integers"
            )
        if not 2 <= self.modulus <= 2**26:
            raise ValueError(
                "Modulus must be between 2 and 2^26 for exact integer JS arithmetic"
            )
        if self.outputs > self.width:
            raise ValueError("Output count cannot exceed internal width")
        if (self.rows + self.lookback) * self.width > 10_000:
            raise ValueError("Rectangle exceeds the named-cell limit (10,000)")
        if self.wiring not in ("spread", "spine"):
            raise ValueError("Wiring must be spread or spine")
        arity = self.calculations + 1
        if self.row_widths[0] != self.width:
            raise ValueError(
                "Not enough merge rows to connect the given width to the outputs"
            )
        counts = [self.width] * self.lookback + list(self.row_widths)
        if any(
            sum(counts[i - self.lookback : i]) < arity
            for i in range(self.lookback, len(counts))
        ):
            raise ValueError(
                "Lookback window has too few distinct operands for a formula"
            )

    @property
    def row_widths(self) -> tuple[int, ...]:
        """Taper near the outputs only as much as operand arity requires."""
        widths = [self.outputs]
        for _ in range(1, self.rows):
            widths.append(min(self.width, widths[-1] * (self.calculations + 1)))
        return tuple(reversed(widths))


@dataclass(frozen=True)
class Rectangle:
    program: Program
    logical_rows: dict[str, int]


@dataclass(frozen=True)
class FormulaShape:
    level_widths: tuple[int, ...]

    @property
    def depth(self) -> int:
        return len(self.level_widths)

    @property
    def breadth(self) -> int:
        return max(self.level_widths, default=0)

    @property
    def formulas(self) -> int:
        return sum(self.level_widths)


def generate_rectangle(spec: RectangleSpec, seed: int) -> Rectangle:
    """Connect every computed cell to the requested outputs, with fresh wiring per row."""
    if type(seed) is not int:
        raise ValueError("Seed must be an integer")
    rng = Random(f"{VERSION}/{seed}/wiring")
    values = Random(f"{VERSION}/{seed}/givens")
    operators = Random(f"{VERSION}/{seed}/operators")
    names = Random(f"{VERSION}/{seed}/identifiers")
    widths = spec.row_widths
    count = spec.width * spec.lookback + sum(widths)
    ids = iter(cell_identifiers(count, names))
    history = [
        tuple(next(ids) for _ in range(spec.width)) for _ in range(spec.lookback)
    ]
    definitions = [
        Definition(key, values.randrange(spec.modulus))
        for row in history
        for key in row
    ]
    rows = {}
    arity = spec.calculations + 1
    for level, width in enumerate(widths, 1):
        sources = [key for row in history[-spec.lookback :] for key in row]
        previous = list(history[-1])
        pinned = previous.pop(0) if spec.wiring == "spine" else None
        rng.shuffle(previous)
        if pinned is not None:
            previous.insert(0, pinned)
        assigned: list[list[str]] = [[] for _ in range(width)]
        for i, key in enumerate(previous):
            assigned[i % width].append(key)
        current = tuple(next(ids) for _ in range(width))
        for column, (name, required) in enumerate(zip(current, assigned, strict=True)):
            extras = rng.sample(
                [key for key in sources if key not in required], arity - len(required)
            )
            operands = required + extras
            if column == 0 and pinned is not None:
                remainder = operands[1:]
                rng.shuffle(remainder)
                operands = [pinned, *remainder]
            else:
                rng.shuffle(operands)
            functions = "".join(
                operators.choice("FG") for _ in range(spec.calculations)
            )
            definitions.append(
                Definition(name, arguments=tuple(operands), functions=functions)
            )
            rows[name] = level
        history.append(current)
    return Rectangle(Program(spec.modulus, tuple(definitions), history[-1]), rows)


def formula_shape(program: Program) -> FormulaShape:
    """Count output ancestors by longest-path formula level; givens have level zero."""
    by_name = {d.id: d for d in program.definitions}
    ancestors = set()
    pending = list(program.outputs)
    while pending:
        name = pending.pop()
        if name not in ancestors:
            ancestors.add(name)
            pending.extend(by_name[name].arguments)
    levels: dict[str, int] = {}
    widths: Counter[int] = Counter()
    for d in program.definitions:
        if d.id not in ancestors:
            continue
        if d.constant is not None:
            levels[d.id] = 0
        else:
            level = 1 + max(levels[key] for key in d.arguments)
            levels[d.id] = level
            widths[level] += 1
    return FormulaShape(tuple(widths[i] for i in range(1, max(widths, default=0) + 1)))
