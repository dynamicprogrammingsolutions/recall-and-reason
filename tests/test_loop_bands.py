"""Workload reports count scores and token coverage separately."""

import unittest

from gridbench.loop_bands import summarize_workload_bands


class LoopBandsTests(unittest.TestCase):
    def test_band_mean_includes_wrong_and_zero_but_not_unscored_or_missing(self):
        rows = [
            dict(model="a", sensitive=4, correct=True, reasoning_tokens=8),
            dict(model="a", sensitive=5, correct=False, reasoning_tokens=0),
            dict(model="a", sensitive=5, correct=False, reasoning_tokens=None),
            dict(model="a", sensitive=5, correct=None, reasoning_tokens=100),
            dict(model="a", sensitive=6, correct=True, reasoning_tokens=6),
        ]
        a, empty, b, _ = summarize_workload_bands(rows, ("a", "b"), ((4, 6), (6, 9)))
        self.assertEqual((a["low_sensitive"], a["high_sensitive"]), (4, 5))
        self.assertEqual((a["correct"], a["miss"], a["unscored"]), (1, 2, 1))
        self.assertEqual(
            (a["mean_reasoning_tokens"], a["reported_reasoning_tokens_n"]), (4, 2)
        )
        self.assertIsNone(empty["mean_reasoning_tokens"])
        self.assertEqual(empty["reported_reasoning_tokens_n"], 0)
        self.assertEqual(b["mean_reasoning_tokens"], 6)
