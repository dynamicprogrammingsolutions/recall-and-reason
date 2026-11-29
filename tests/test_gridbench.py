import ast
import json
import operator
import re
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from gridbench.analyze import analyze, evaluate
from gridbench.cli import freeze
from gridbench.generate import Cell, Grid, Ref, Spec, generate, render

OPERATIONS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}


def solve_rendered(prompt: str) -> tuple[int, ...]:
    """Check the published formulas independently of the structured solver."""
    values = {}
    modulus = int(re.findall(r"remainder modulo (\d+)", prompt)[0])

    def calc(node: ast.AST) -> int:
        if isinstance(node, ast.BinOp):
            return OPERATIONS[type(node.op)](calc(node.left), calc(node.right))
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            return values[f"{node.value.id}.{node.attr}"]
        raise AssertionError(ast.dump(node))

    answers = {}
    for line in prompt.splitlines():
        if m := re.fullmatch(r"(R\d+) = \((.*)\)", line):
            for i, n in enumerate(m[2].split(","), 1):
                values[f"{m[1]}.C{i}"] = int(n)
        if m := re.fullmatch(r"(R\d+)\.(C\d+) = (.*)", line):
            v = calc(ast.parse(m[3], mode="eval").body) % modulus
            values[f"{m[1]}.{m[2]}"] = v
            answers.setdefault(m[1], []).append(v)
    target = re.findall(r"Return only (R\d+)", prompt)[0]
    return tuple(answers[target])


class GridBenchTests(unittest.TestCase):
    def test_determinism_and_fixed_controls_when_wiring_changes(self):
        near = Spec(8, 3, 2, (1, 2), seed_rows=5)
        far = replace(near, lags=(1, 3, 5))
        a, b = generate(near, 100), generate(far, 100)
        self.assertEqual(a, generate(near, 100))
        self.assertNotEqual(render(a), render(generate(near, 101)))
        self.assertNotEqual(render(a), render(b))
        self.assertEqual(a.initial, b.initial)
        for left, right in zip(a.rules, b.rules, strict=True):
            for x, y in zip(left, right, strict=True):
                self.assertEqual((x.refs[0], x.operators), (y.refs[0], y.operators))
        self.assertEqual(analyze(a).metrics["peak_live_computed_values"], 6)
        self.assertEqual(analyze(b).metrics["peak_live_computed_values"], 10)
        longer = generate(replace(far, rows=24), 100)
        self.assertEqual(longer.initial, b.initial)
        self.assertEqual(longer.rules[:8], b.rules)

    def test_rendered_prompts_match_reference_solver(self):
        for fold in ("left", "right"):
            for seed in range(10):
                grid = generate(
                    Spec(
                        6,
                        3,
                        3,
                        (1, 3),
                        modulus=17,
                        operators=("+", "*", "-"),
                        fold=fold,
                    ),
                    seed,
                )
                self.assertEqual(solve_rendered(render(grid)), evaluate(grid)[-1])
                self.assertEqual(analyze(grid).metrics["answer_path_cells"], 18)
                self.assertEqual(
                    analyze(grid).metrics["answer_path_arithmetic_ops"], 54
                )
                for row_id, row in enumerate(grid.rules, grid.spec.history):
                    self.assertEqual(
                        {c.refs[0] for c in row}, {Ref(row_id - 1, j) for j in range(3)}
                    )
                    for c in row:
                        self.assertEqual(len(set(c.refs)), 4)
                        self.assertTrue(all(row_id - r.row in (1, 3) for r in c.refs))

    def test_measure_intermediates_and_liveness(self):
        spec = Spec(2, 1, 1, (1, 2), operators=("*",), modulus=7)
        g = Grid(
            spec,
            9,
            ((5,), (6,)),
            (
                (Cell((Ref(0, 0), Ref(1, 0)), ("*",)),),
                (Cell((Ref(2, 0), Ref(0, 0)), ("*",)),),
            ),
        )
        m = analyze(g)
        self.assertEqual(m.answer, (3,))
        self.assertEqual(m.metrics["max_abs_pre_mod_intermediate"], 30)
        self.assertEqual(m.metrics["max_stored_value"], 6)
        self.assertEqual(
            m.metrics["max_lookback"], 3
        )  # analyzer measures actual refs, not the spec
        self.assertEqual(m.metrics["peak_live_values"], 2)
        self.assertEqual(m.metrics["peak_live_computed_values"], 1)
        self.assertEqual(m.metrics["sensitive_seed_cells"], 1)
        self.assertEqual(m.distributions["pre_mod_intermediate_digits"], {2: 2})

    def test_cli_freezes_only_accepted_prompts(self):
        root = Path(__file__).resolve().parents[1]
        plan = root / "examples/grid-work/pilot.json"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "gridbench.cli",
                    "freeze",
                    "--plan",
                    str(plan),
                    "--out",
                    str(out),
                ],
                cwd=root,
                capture_output=True,
                check=True,
            )
            manifest = json.loads((out / "manifest.json").read_text())
            self.assertEqual(len(manifest), 5)
            for entry in manifest:
                text = (out / entry["prompt"]).read_text()
                meta = json.loads((out / entry["analysis"]).read_text())
                self.assertEqual(list(solve_rendered(text)), meta["answer"])
                self.assertGreaterEqual(meta["metrics"]["sensitive_seed_cells"], 1)
                self.assertNotIn("sensitive_seed_cells", text)
            self.assertEqual(
                {
                    e["seed"]
                    for e in manifest
                    if e["profile"] in ("near", "far", "more-rows")
                },
                {100},
            )

    def test_impossible_target_leaves_no_incomplete_set(self):
        plan = {
            "profiles": {
                "one": {
                    "spec": {"rows": 3, "width": 2, "operations": 2, "lags": [1, 2]},
                    "max_candidates": 2,
                    "targets": {"max_lookback": [3, 3]},
                }
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            with self.assertRaisesRegex(ValueError, "no prompts written"):
                freeze(plan, out)
            self.assertFalse(out.exists())
