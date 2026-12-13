"""Prompt renderers for frozen loop grids; no solving or puzzle selection."""

from __future__ import annotations

from dataclasses import dataclass
from random import Random
from string import ascii_lowercase

from .loop import Puzzle, column_name


def render(puzzle: Puzzle) -> str:
    s = puzzle.spec
    names = tuple(column_name(index) for index in range(s.columns))
    header = f"phase | {' | '.join(names)}"
    return "\n".join(
        [
            f'Columns: {", ".join(names)}. The starting rows below are ordered oldest to newest.',
            (
                f"Execute {s.updates} new rows by cycling through the {s.phases} rule phases in order."
                if s.tail
                else f"Repeat the {s.phases} rule phases in order {s.repeat} time(s) ({s.updates} new rows)."
            ),
            "Each phase produces one complete row using only the previous rows. A(-1) is the newest completed A; A(-2) is the one before that, and so on.",
            f"For each output cell, take its listed operands in order. Apply its listed operators left to right, reducing modulo {s.modulus} after each operation. * means multiply.",
            "Once all output cells are ready, append the new row and drop the oldest row. Keep the current window between repeats.",
            "",
            "Starting window:",
            *(" ".join(map(str, row)) for row in puzzle.initial),
            "",
            "Operand references:",
            header,
            *(
                f"{i} | " + " | ".join(", ".join(map(str, c.operands)) for c in phase)
                for i, phase in enumerate(puzzle.rules, 1)
            ),
            "",
            "Operators:",
            header,
            *(
                f"{i} | " + " | ".join(", ".join(c.operations) for c in phase)
                for i, phase in enumerate(puzzle.rules, 1)
            ),
            "",
            f"Return only the last generated row as {s.columns} comma-separated integers in column order.",
            "",
        ]
    )


def render_javascript(puzzle: Puzzle, *, compact: bool = False) -> str:
    """Render the unrolled chronological calculation with named cells."""
    program = expand(puzzle)
    return _definition_code(
        program, program.definitions, defer=False, compact=compact
    ).text


@dataclass(frozen=True)
class Definition:
    id: str
    constant: int | None = None
    arguments: tuple[str, ...] = ()
    functions: str = ""


@dataclass(frozen=True)
class Program:
    modulus: int
    definitions: tuple[Definition, ...]
    outputs: tuple[str, ...]


@dataclass(frozen=True)
class RenderedJavaScript:
    text: str
    source_lines: dict[str, int]


def _functions(operators: tuple[str, ...]) -> str:
    return "".join("F" if op == "+" else "G" for op in operators)


RENDERER_VERSION = "positional-matrix-v4"
_LABEL_VERSION = "named-cells-v2"


def cell_identifiers(count: int, rng: Random) -> tuple[str, ...]:
    """Sample unique names from the shortest letter/digit shape that fits."""
    if count < 1:
        raise ValueError("Need at least one cell identifier")
    shape = None
    for length in range(2, count + 2):
        shape = next(
            (
                (n, length - n)
                for n in sorted(
                    range(1, length), key=lambda n: (abs(2 * n - length), n)
                )
                if 26**n * 10 ** (length - n) >= count
            ),
            None,
        )
        if shape is not None:
            break
    assert shape is not None
    letters, digits = shape
    base = 10**digits
    names = []
    for index in rng.sample(range(26**letters * base), count):
        prefix, number = divmod(index, base)
        chars = []
        for _ in range(letters):
            prefix, c = divmod(prefix, 26)
            chars.append(ascii_lowercase[c])
        names.append("".join(reversed(chars)) + f"{number:0{digits}d}")
    return tuple(names)


def expand(puzzle: Puzzle) -> Program:
    """Use opaque stable IDs; references never contain a disclosed time index."""
    s = puzzle.spec
    label_shape = (
        str(s.size)
        if s.width is None and s.height is None
        else f"{s.columns}/{s.window_rows}"
    )
    labels = Random(f"{_LABEL_VERSION}/{puzzle.seed}/{label_shape}/{s.calculations}")
    count = s.columns * (s.window_rows + s.updates)
    names_flat = cell_identifiers(count, labels)
    names = [names_flat[i : i + s.columns] for i in range(0, count, s.columns)]
    outputs = names[-1]
    definitions = [
        Definition(names[t][col], constant=value)
        for t, row in enumerate(puzzle.initial)
        for col, value in enumerate(row)
    ]
    for step in range(s.updates):
        t = s.window_rows + step
        for col, rule in enumerate(puzzle.rules[step % s.phases]):
            args = tuple(names[t - ref.lag][ref.column] for ref in rule.operands)
            definitions.append(
                Definition(
                    names[t][col], arguments=args, functions=_functions(rule.operations)
                )
            )
    return Program(s.modulus, tuple(definitions), outputs)


def shuffle(program: Program, seed: int) -> tuple[Definition, ...]:
    """Shuffle givens and intermediates together; pin the entire final row."""
    cut = len(program.definitions) - len(program.outputs)
    prefix = list(program.definitions[:cut])
    Random(f"loop-shuffle-v1/{seed}/{cut}").shuffle(prefix)
    return (*prefix, *program.definitions[cut:])


def table_prompt(program: Program, definitions: tuple[Definition, ...]) -> str:
    width = len(program.outputs)
    locations = {
        cell.id: f"r{i // width + 1}v{i % width + 1}"
        for i, cell in enumerate(definitions)
    }
    outputs = {
        cell: f"OUT_{column_name(index)}" for index, cell in enumerate(program.outputs)
    }
    lines = [
        f"F(x,y) = (x+y) mod {program.modulus}; G(x,y) = (x*y) mod {program.modulus}.",
        "r1v1 means row 1, value column 1 in the displayed matrix. References may point to cells that appear later. Integers are given values.",
        "",
        "Row | " + " | ".join(f"v{n}" for n in range(1, width + 1)),
    ]
    for start in range(0, len(definitions), width):
        row = []
        for cell in definitions[start : start + width]:
            if cell.constant is not None:
                expr = str(cell.constant)
            else:
                expr = _calls(
                    cell.functions, tuple(locations[a] for a in cell.arguments)
                )
            row.append(f"{outputs[cell.id]} = {expr}" if cell.id in outputs else expr)
        lines.append(f"{start // width + 1} | " + " | ".join(row))
    lines.extend(
        (
            "",
            f"Return only {', '.join(outputs.values())} as comma-separated integers in that order.",
            "",
        )
    )
    return "\n".join(lines)


def _js_helpers(modulus: int) -> str:
    return f"const F=(a,b)=>(a+b)%{modulus},G=(a,b)=>a*b%{modulus};"


def _calls(functions: str, arguments: tuple[str, ...]) -> str:
    expr = arguments[0]
    for f, arg in zip(functions, arguments[1:], strict=True):
        expr = f"{f}({expr},{arg})"
    return expr


def _print_row(names: tuple[str, ...]) -> str:
    return "console.log(" + '+","+'.join(names) + ");"


def _definition_code(
    program: Program,
    definitions: tuple[Definition, ...],
    *,
    defer: bool,
    compact: bool = True,
    prompt_header: tuple[str, ...] = (),
) -> RenderedJavaScript:
    """Evaluate ordered definitions immediately; defer shuffled formulas."""
    constants = {c.id for c in definitions if c.constant is not None}
    lines = [*prompt_header, _js_helpers(program.modulus)]
    if defer:
        lines.append("const M=f=>{let x;return ()=>x??(x=f());};")
    if defer and not compact:
        lines.extend(("", "// Formula cells are evaluated on demand and cached."))

    def value(name: str) -> str:
        return f"{name}()" if defer and name not in constants else name

    assign = "=" if compact else " = "
    source_lines = {}
    for cell in definitions:
        if cell.constant is not None:
            expr = str(cell.constant)
        else:
            expr = _calls(cell.functions, tuple(value(a) for a in cell.arguments))
            if defer:
                expr = f"M(()=>{expr})"
        source_lines[cell.id] = len(lines) + 1
        lines.append(f"const {cell.id}{assign}{expr};")
    lines.extend((_print_row(tuple(value(n) for n in program.outputs)), ""))
    return RenderedJavaScript("\n".join(lines), source_lines)


def javascript_prompt(
    program: Program, definitions: tuple[Definition, ...], *, defer: bool
) -> RenderedJavaScript:
    return _definition_code(
        program,
        definitions,
        defer=defer,
        prompt_header=(
            "What does this JavaScript print? Return only the comma-separated integers.",
            "",
        ),
    )


def render_variants(puzzle: Puzzle) -> dict[str, str]:
    program = expand(puzzle)
    mixed = shuffle(program, puzzle.seed)
    return {
        "ordered-table": table_prompt(program, program.definitions),
        "ordered-compact-js": javascript_prompt(
            program, program.definitions, defer=False
        ).text,
        "shuffled-table": table_prompt(program, mixed),
        "shuffled-compact-js": javascript_prompt(program, mixed, defer=True).text,
    }
