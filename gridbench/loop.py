"""Seeded sliding-window arithmetic rules, with no provider dependencies."""

from __future__ import annotations

from dataclasses import dataclass
from random import Random
from string import ascii_uppercase

VERSION = "loop-grid-v1"
RECTANGULAR_VERSION = "loop-grid-rectangular-v1"
MAX_WIDTH = 256


def column_name(index: int) -> str:
    """Spreadsheet-style stable labels: A..Z, AA..AZ, BA..."""
    if type(index) is not int or index < 0:
        raise ValueError("Column index must be a nonnegative integer")
    chars = []
    value = index + 1
    while value:
        value, remainder = divmod(value - 1, 26)
        chars.append(ascii_uppercase[remainder])
    return "".join(reversed(chars))


@dataclass(frozen=True)
class LoopSpec:
    size: int | None
    calculations: int
    repeat: int
    modulus: int = 7
    rule_rows: int | None = None
    tail: int = 0
    width: int | None = None
    height: int | None = None

    @property
    def columns(self) -> int:
        value = self.size if self.width is None else self.width
        assert value is not None
        return value

    @property
    def window_rows(self) -> int:
        value = self.size if self.height is None else self.height
        assert value is not None
        return value

    @property
    def phases(self) -> int:
        return self.window_rows if self.rule_rows is None else self.rule_rows

    @property
    def updates(self) -> int:
        return self.repeat * self.phases + self.tail

    def __post_init__(self) -> None:
        if self.size is None and (self.width is None or self.height is None):
            raise ValueError("Provide size or both width and height")
        settings = (
            self.calculations,
            self.repeat,
            self.modulus,
            self.phases,
            self.tail,
            self.columns,
            self.window_rows,
        )
        if not all(type(v) is int for v in settings):
            raise ValueError("Loop settings must be integers")
        if self.size is not None and type(self.size) is not int:
            raise ValueError("Loop size must be an integer or null")
        if self.width is not None and type(self.width) is not int:
            raise ValueError("Loop width must be an integer or null")
        if self.height is not None and type(self.height) is not int:
            raise ValueError("Loop height must be an integer or null")
        if not (
            2 <= self.columns <= MAX_WIDTH
            and 1 <= self.window_rows
            and 1 <= self.calculations < self.window_rows
        ):
            raise ValueError(
                f"Require width 2–{MAX_WIDTH}, positive height, and fewer calculations than height for distinct reads"
            )
        if not (
            0 <= self.repeat
            and 1 <= self.phases
            and 0 <= self.tail < self.phases
            and 1 <= self.columns * self.updates <= 10_000
        ):
            raise ValueError(
                "Need at least one generated row, a tail shorter than the cycle, and at most 10,000 generated cells"
            )
        if not 2 <= self.modulus <= 2**26:
            raise ValueError(
                "Modulus must be between 2 and 2^26 for exact integer JS arithmetic"
            )


@dataclass(frozen=True)
class Operand:
    column: int
    lag: int

    def __str__(self) -> str:
        return f"{column_name(self.column)}(-{self.lag})"


@dataclass(frozen=True)
class Rule:
    operands: tuple[Operand, ...]
    operations: tuple[str, ...]


@dataclass(frozen=True)
class Puzzle:
    spec: LoopSpec
    seed: int
    initial: tuple[tuple[int, ...], ...]
    rules: tuple[tuple[Rule, ...], ...]


def generate(spec: LoopSpec, seed: int) -> Puzzle:
    """Repeat affects execution length, never the initial or rule matrices."""
    if type(seed) is not int:
        raise ValueError("Seed must be an integer")
    square = spec.width is None and spec.height is None
    version = VERSION if square else RECTANGULAR_VERSION
    shape = str(spec.size) if square else f"{spec.columns}/{spec.window_rows}"
    values = Random(f"{version}/{seed}/{shape}/{spec.modulus}/values")
    wiring = Random(f"{version}/{seed}/{shape}/{spec.calculations}/wiring")
    operators = Random(f"{version}/{seed}/{shape}/{spec.calculations}/operators")
    initial = tuple(
        tuple(values.randrange(spec.modulus) for _ in range(spec.columns))
        for _ in range(spec.window_rows)
    )
    pool = [
        Operand(col, lag)
        for lag in range(1, spec.window_rows + 1)
        for col in range(spec.columns)
    ]
    n = spec.calculations + 1
    rules = []
    for _ in range(spec.phases):
        chosen = wiring.sample(pool, spec.columns * n)
        rules.append(
            tuple(
                Rule(
                    tuple(chosen[j * n : (j + 1) * n]),
                    tuple(
                        operators.choice(("+", "*")) for _ in range(spec.calculations)
                    ),
                )
                for j in range(spec.columns)
            )
        )
    return Puzzle(spec, seed, initial, tuple(rules))


def pad_initial_context(puzzle: Puzzle, height: int) -> Puzzle:
    """Prepend irrelevant older rows while preserving the active calculation graph."""
    spec = puzzle.spec
    if type(height) is not int or height < spec.window_rows:
        raise ValueError("Padded height must be at least the source height")
    if height == spec.window_rows:
        return puzzle
    target = LoopSpec(
        size=None,
        width=spec.columns,
        height=height,
        calculations=spec.calculations,
        repeat=spec.repeat,
        modulus=spec.modulus,
        rule_rows=spec.phases,
        tail=spec.tail,
    )
    values = Random(
        f"context-padding-v1/{puzzle.seed}/{spec.columns}/"
        f"{spec.window_rows}/{height}/{spec.modulus}"
    )
    extra = tuple(
        tuple(values.randrange(spec.modulus) for _ in range(spec.columns))
        for _ in range(height - spec.window_rows)
    )
    return Puzzle(target, puzzle.seed, (*extra, *puzzle.initial), puzzle.rules)


def render(puzzle: Puzzle) -> str:
    """Compatibility entry point for the original phase-table presentation."""
    from .loop_render import render as render_phase_table

    return render_phase_table(puzzle)


def render_javascript(puzzle: Puzzle, *, compact: bool = False) -> str:
    """Compatibility entry point for the original loop-code presentations."""
    from .loop_render import render_javascript as render_code

    return render_code(puzzle, compact=compact)
