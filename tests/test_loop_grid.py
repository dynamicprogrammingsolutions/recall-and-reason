import json
import re
import shutil
import subprocess
import tempfile
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path

from gridbench.loop import (
    LoopSpec,
    Operand,
    Puzzle,
    Rule,
    column_name,
    generate,
    pad_initial_context,
    render,
    render_javascript,
)
from gridbench.loop_analyze import analyze
from gridbench.loop_preview import freeze, presets


def solve_table(prompt: str) -> tuple[int, ...]:
    """Independent oracle that only sees the printed prompt."""
    pre, grid = prompt.split("Starting window:\n", 1)
    grid, rule_text = grid.split("\n\nOperand references:\n", 1)
    rule_text, operator_text = rule_text.split("\n\nOperators:\n", 1)
    operator_text = operator_text.split("\n\nReturn only", 1)[0]
    modulus = int(re.search(r"modulo ([0-9]+)", pre)[1])
    repeats = int(re.search(r"in order ([0-9]+)", pre)[1])
    window = [list(map(int, line.split())) for line in grid.splitlines()]
    rules = [line.split(" | ")[1:] for line in rule_text.splitlines()[1:]]
    operators = [line.split(" | ")[1:] for line in operator_text.splitlines()[1:]]
    for _ in range(repeats):
        for addresses, signs in zip(rules, operators, strict=True):
            next_row = []
            for refs, ops in zip(addresses, signs, strict=True):
                operands = [
                    window[-int(lag)][ord(col) - ord("A")]
                    for col, lag in re.findall(r"([A-Z])\(-([0-9]+)\)", refs)
                ]
                current = operands[0]
                for op, operand in zip(ops.split(", "), operands[1:], strict=True):
                    current = (
                        current + operand if op == "+" else current * operand
                    ) % modulus
                next_row.append(current)
            window = window[1:] + [next_row]
    return tuple(window[-1])


class LoopGridTests(unittest.TestCase):
    def test_column_labels_extend_beyond_z(self):
        self.assertEqual(
            [column_name(index) for index in (0, 25, 26, 27, 51, 52)],
            ["A", "Z", "AA", "AB", "AZ", "BA"],
        )
        self.assertEqual(str(Operand(27, 3)), "AB(-3)")

    def test_independent_width_height_keep_sliding_window_semantics(self):
        spec = LoopSpec(None, 1, 2, width=6, height=4)
        puzzle = generate(spec, 42076)
        report = analyze(puzzle)
        self.assertEqual(
            (spec.columns, spec.window_rows, spec.phases, spec.updates),
            (6, 4, 4, 8),
        )
        self.assertEqual((len(puzzle.initial), len(puzzle.initial[0])), (4, 6))
        self.assertTrue(all(len(phase) == 6 for phase in puzzle.rules))
        self.assertTrue(
            all(
                len({operand for rule in phase for operand in rule.operands}) == 12
                for phase in puzzle.rules
            )
        )
        self.assertEqual(report.metrics["window_capacity"], 24)
        self.assertEqual(report.metrics["reference_slots_per_phase"], 12)
        self.assertEqual(report.metrics["mean_density"], 0.5)
        self.assertEqual(report.metrics["binary_operations"], 48)
        self.assertEqual(len(report.answer), 6)

    def test_full_density_covers_every_window_cell_per_phase(self):
        puzzle = generate(LoopSpec(None, 1, 2, width=4, height=2), 42076)
        report = analyze(puzzle)
        self.assertEqual(report.density_per_phase, (1.0, 1.0))
        self.assertEqual(report.metrics["answer_path_cell_fraction"], 1.0)
        self.assertEqual(report.metrics["structurally_dead_computed_cells"], 0)

    def test_size_remains_square_shorthand_and_dimensions_may_override_it(self):
        square = LoopSpec(4, 1, 2)
        widened = LoopSpec(4, 1, 2, width=6)
        heightened = LoopSpec(4, 2, 2, height=6)
        self.assertEqual((square.columns, square.window_rows), (4, 4))
        self.assertEqual((widened.columns, widened.window_rows), (6, 4))
        self.assertEqual((heightened.columns, heightened.window_rows), (4, 6))
        with self.assertRaisesRegex(ValueError, "Provide size"):
            LoopSpec(None, 1, 2)
        with self.assertRaisesRegex(ValueError, "fewer calculations"):
            LoopSpec(None, 4, 2, width=6, height=4)

    def test_repeat_reuses_identical_wiring_and_values(self):
        p = generate(LoopSpec(3, 2, 6), 42076)
        longer = generate(replace(p.spec, repeat=11), p.seed)
        self.assertEqual(p.initial, longer.initial)
        self.assertEqual(p.rules, longer.rules)
        self.assertEqual(p.initial, generate(LoopSpec(3, 1, 12), p.seed).initial)
        for phase in p.rules:
            self.assertEqual(len({ref for c in phase for ref in c.operands}), 9)
        report = analyze(p)
        self.assertEqual(report.answer, (4, 2, 0))
        self.assertEqual(report.density_per_phase, (1.0,) * 3)
        self.assertEqual(report.metrics["binary_operations"], 108)
        self.assertEqual(report.metrics["peak_live_computed_values"], 9)
        self.assertEqual(report.answer, solve_table(render(p)))

    def test_padding_context_preserves_active_graph_and_answer(self):
        puzzle = generate(LoopSpec(None, 1, 8, width=4, height=4, rule_rows=4), 43006)
        padded = pad_initial_context(puzzle, 12)
        self.assertEqual(padded.initial[-4:], puzzle.initial)
        self.assertEqual(padded.rules, puzzle.rules)
        self.assertEqual(padded.spec.updates, puzzle.spec.updates)
        self.assertEqual(analyze(padded).answer, analyze(puzzle).answer)
        self.assertEqual(
            analyze(padded).metrics["binary_operations"],
            analyze(puzzle).metrics["binary_operations"],
        )

    def test_cycle_detection_is_phase_aware(self):
        spec = LoopSpec(2, 1, 7, rule_rows=2)
        zero = ((0, 0), (0, 0))
        one_row = tuple(Rule((Operand(0, i), Operand(1, i)), ("*",)) for i in (1, 2))
        p = Puzzle(spec, 0, zero, (one_row, one_row))
        metrics = analyze(p).metrics
        self.assertEqual(metrics["cycle_start_row"], 0)
        self.assertEqual(metrics["cycle_period_rows"], 2)
        self.assertEqual(metrics["rows_skippable_by_detected_cycle"], 14)
        self.assertEqual(metrics["max_lookback"], 2)

    def test_full_operation_band_and_public_preview(self):
        root = Path(__file__).resolve().parents[1]
        plan = json.loads((root / "examples/grid-work/loop-preview.json").read_text())
        specs = presets(plan)
        self.assertEqual(len(specs), 36)
        self.assertEqual(Counter(s.size for s in specs), {3: 17, 4: 9, 5: 6, 6: 4})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "preview"
            rows = freeze(plan, out)
            self.assertEqual(len({r["id"] for r in rows}), 36)
            self.assertEqual(sum(r["cycle_period_rows"] is not None for r in rows), 11)
            for row in rows:
                self.assertTrue(100 <= row["binary_operations"] < 200)
                bundle = out / row["id"]
                self.assertEqual(
                    list(solve_table((bundle / "prompt.txt").read_text())),
                    json.loads((bundle / "analysis.json").read_text())["answer"],
                )
            for plot in ("work-live.svg", "work-density.svg"):
                self.assertIn("Cycle detected", (out / plot).read_text())

    @unittest.skipUnless(
        shutil.which("node"), "Node.js is required for renderer verification"
    )
    def test_clean_and_compact_javascript(self):
        for spec in (LoopSpec(3, 2, 6), LoopSpec(6, 2, 2)):
            puzzle = generate(spec, 42076)
            for compact in (False, True):
                run = subprocess.run(
                    ["node", "-"],
                    input=render_javascript(puzzle, compact=compact),
                    capture_output=True,
                    text=True,
                    check=True,
                )
                self.assertEqual(
                    tuple(map(int, run.stdout.split(","))), analyze(puzzle).answer
                )
