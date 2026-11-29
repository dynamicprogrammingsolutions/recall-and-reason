import unittest

from gridbench.analyze import analyze
from gridbench.frontier import hold_computed_frontier
from gridbench.generate import Ref, Spec, generate, render

from test_gridbench import solve_rendered


class FrontierTests(unittest.TestCase):
    def test_keeps_arithmetic_backbone_and_full_frontier_live(self):
        spec = Spec(18, 3, 2, tuple(range(1, 18)), seed_rows=12)
        ordinary = generate(spec, 55)
        wide = hold_computed_frontier(ordinary, 12)
        self.assertEqual(wide, hold_computed_frontier(ordinary, 12))
        self.assertEqual(ordinary.initial, wide.initial)
        self.assertEqual(ordinary.rules[:12], wide.rules[:12])
        for t, (original, rewired) in enumerate(
            zip(ordinary.rules, wide.rules, strict=True), spec.history
        ):
            for old, new in zip(original, rewired, strict=True):
                self.assertEqual(
                    (old.refs[0], old.operators), (new.refs[0], new.operators)
                )
                self.assertEqual(len(set(new.refs)), len(new.refs))
                self.assertTrue(
                    all(0 <= r.row < t and t - r.row in spec.lags for r in new.refs)
                )
        past = {
            Ref(i, c)
            for i in range(spec.history, spec.history + 12)
            for c in range(spec.width)
        }
        suffix_reads = {r for row in wide.rules[12:] for cell in row for r in cell.refs}
        self.assertLessEqual(past, suffix_reads)
        metrics = analyze(wide)
        self.assertEqual(metrics.metrics["listed_arithmetic_ops"], 108)
        self.assertGreaterEqual(metrics.metrics["peak_live_computed_values"], 36)
        self.assertEqual(metrics.answer, solve_rendered(render(wide)))

    def test_rejects_unachievable_frontier(self):
        grid = generate(Spec(18, 3, 2, (1, 2)), 9)
        with self.assertRaises(ValueError):
            hold_computed_frontier(grid, 17)
        with self.assertRaises(ValueError):
            hold_computed_frontier(grid, 12)
