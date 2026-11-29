import ast
import csv
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from functools import cache
from pathlib import Path
from random import Random

from gridbench.loop import LoopSpec, generate
from gridbench.loop_analyze import analyze
from gridbench.loop_render import cell_identifiers, expand, render_variants, shuffle
from gridbench.loop_suite import freeze


def matrix_entries(prompt: str, width: int) -> list[list[str]]:
    lines = [line for line in prompt.splitlines() if " | " in line]
    if lines[0].split(" | ") != ["Row", *(f"v{i}" for i in range(1, width + 1))]:
        raise ValueError("Wrong matrix header")
    rows = []
    for row, line in enumerate(lines[1:], 1):
        index, *values = line.split(" | ")
        if index != str(row) or len(values) != width:
            raise ValueError("Wrong matrix row")
        rows.append(values)
    return rows


def table_answer(prompt: str, modulus: int, width: int) -> tuple[int, ...]:
    """Independent evaluator of the rendered positional matrix, not the generator."""
    rows = matrix_entries(prompt, width)
    data = {
        f"r{i}v{j}": ast.parse(cell.split(" = ")[-1], mode="eval").body
        for i, row in enumerate(rows, 1)
        for j, cell in enumerate(row, 1)
    }

    def evaluate(node: ast.AST) -> int:
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return node.value
        if isinstance(node, ast.Name):
            return resolve(node.id)
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in ("F", "G")
            and len(node.args) == 2
            and not node.keywords
        ):
            a, b = (evaluate(arg) for arg in node.args)
            return (a + b if node.func.id == "F" else a * b) % modulus
        raise ValueError(f"Invalid expression: {ast.dump(node)}")

    @cache
    def resolve(name: str) -> int:
        return evaluate(data[name])

    expected = [f"OUT_{chr(65 + i)}" for i in range(width)]
    if [cell.partition(" = ")[0] for cell in rows[-1]] != expected:
        raise ValueError("Output row is not pinned in column order")
    if f"Return only {', '.join(expected)} as" not in prompt:
        raise ValueError("Wrong requested outputs")
    return tuple(resolve(f"r{len(rows)}v{j}") for j in range(1, width + 1))


class PairedRenderTests(unittest.TestCase):
    def test_lower_shuffled_suite_has_only_the_requested_format_and_range(self):
        config = (
            Path(__file__).resolve().parents[1]
            / "examples/grid-work/loop-shuffled-low.json"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "lower"
            rows = freeze(json.loads(config.read_text()), root)
            self.assertEqual(len(rows), 21)
            self.assertTrue(any(r["size"] == 2 for r in rows))
            for r in rows:
                self.assertLess(r["binary_operations"], 108)
                self.assertLess(r["peak_live_computed_values"], 13)
                self.assertIsNone(r["cycle_period_rows"])
                self.assertGreaterEqual(r["initial_cells_sensitive_to_plus_one"], 1)
                case = root / r["id"]
                self.assertEqual(
                    {p.name for p in case.glob("*.txt")}, {"shuffled-compact-js.txt"}
                )

    def test_cell_names_grow_only_when_capacity_runs_out(self):
        for count, pattern in (
            (260, r"^[a-z]\d$"),
            (261, r"^[a-z]\d{2}$"),
            (2601, r"^[a-z]{2}\d$"),
            (6761, r"^[a-z]{2}\d{2}$"),
        ):
            names = cell_identifiers(count, Random(5))
            self.assertEqual(count, len(set(names)))
            self.assertEqual(names, cell_identifiers(count, Random(5)))
            for name in names:
                self.assertRegex(name, pattern)

    def test_shuffle_mixes_seeds_and_keeps_final_row_and_exact_definitions(self):
        puzzle = generate(LoopSpec(2, 1, 2), 42076)
        program = expand(puzzle)
        mixed = shuffle(program, puzzle.seed)
        self.assertEqual(set(mixed), set(program.definitions))
        self.assertEqual(tuple(x.id for x in mixed[-2:]), program.outputs)
        self.assertTrue(any(c.constant is not None for c in mixed[4:-2]))
        self.assertNotEqual(mixed, program.definitions)
        self.assertEqual(mixed, shuffle(program, puzzle.seed))

    def test_matrix_shuffle_rewrites_every_reference(self):
        p = generate(LoopSpec(3, 2, 2, tail=1), 42076)
        prompts = render_variants(p)
        program = expand(p)

        def by_id(kind, layout):
            cells = [cell for row in matrix_entries(prompts[kind], 3) for cell in row]
            addresses = {
                f"r{i // 3 + 1}v{i % 3 + 1}": cell.id for i, cell in enumerate(layout)
            }
            return {
                node.id: re.sub(r"r\d+v\d+", lambda m: addresses[m[0]], cell)
                for node, cell in zip(layout, cells, strict=True)
            }

        self.assertEqual(
            by_id("ordered-table", program.definitions),
            by_id("shuffled-table", shuffle(program, p.seed)),
        )

    def test_suite_covers_feasible_log_bands_with_matched_answers(self):
        config = (
            Path(__file__).resolve().parents[1]
            / "examples/grid-work/loop-render-suite.json"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "out"
            rows = freeze(json.loads(config.read_text()), root)
            self.assertEqual(len(rows), 32)
            with (root / "coverage.csv").open() as stream:
                coverage = list(csv.DictReader(stream))
            self.assertEqual(len(coverage), 20)
            self.assertEqual(sum(int(c["selected"]) > 0 for c in coverage), 17)
            self.assertTrue(any(row["tail"] > 0 for row in rows))
            for row in rows:
                directory = root / row["id"]
                meta = json.loads((directory / "analysis.json").read_text())
                self.assertIsNone(row["cycle_period_rows"])
                self.assertGreaterEqual(row["peak_live_computed_values"], 12)
                for variant in ("ordered", "shuffled"):
                    prompt = (directory / f"{variant}-table.txt").read_text()
                    self.assertEqual(
                        len(matrix_entries(prompt, row["size"])),
                        row["size"] + row["computed_rows"],
                    )
                    self.assertEqual(
                        table_answer(prompt, row["modulus"], row["size"]),
                        tuple(meta["answer"]),
                    )
                self.assertEqual(
                    meta["definition_layout"]["ordered"]["forward_references"], 0
                )
                self.assertGreater(
                    meta["definition_layout"]["shuffled"]["forward_references"], 0
                )

    def test_ordered_js_assigns_values_without_deferred_calls(self):
        p = generate(LoopSpec(4, 2, 4, tail=2), 42076)
        prompts = render_variants(p)
        ordered = prompts["ordered-compact-js"].splitlines()
        shuffled = prompts["shuffled-compact-js"].splitlines()
        self.assertTrue(any(line.startswith("const M=") for line in shuffled))
        self.assertFalse(
            any("M(" in line or line.startswith("const M=") for line in ordered)
        )
        seen = set()
        for line in ordered:
            assignment = re.fullmatch(r"const ([a-z]+\d+)=(.+);", line)
            if not assignment:
                continue
            name, expr = assignment.groups()
            self.assertNotRegex(expr, r"[a-z]+\d+\(\)")
            refs = set(re.findall(r"[a-z]+\d+", expr))
            self.assertLessEqual(refs, seen)
            seen.add(name)
        self.assertEqual(seen, {c.id for c in expand(p).definitions})

    @unittest.skipUnless(
        shutil.which("node"), "Node.js required to check runnable code"
    )
    def test_js_has_same_result_on_partial_repeat(self):
        p = generate(LoopSpec(4, 2, 4, tail=2), 42076)
        expected = analyze(p).answer
        prompts = render_variants(p)
        for kind, prompt in prompts.items():
            if kind.endswith("-js"):
                self.assertNotIn("[", prompt)
                self.assertRegex(prompt, r"[FG]\([a-z]+\d+")
                self.assertNotRegex(prompt, r"\b(?:for|while|switch)\s*\(")
                result = subprocess.run(
                    ["node", "-"],
                    input=prompt.split("\n\n", 1)[1],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                self.assertEqual(
                    tuple(map(int, result.stdout.strip().split(","))), expected
                )
