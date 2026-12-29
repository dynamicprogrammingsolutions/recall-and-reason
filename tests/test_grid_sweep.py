import json
import tempfile
import unittest
from pathlib import Path

from gridbench.sweep import GridJob, freeze_design, grade, score


class SweepTests(unittest.TestCase):
    def test_frozen_strata_use_measured_values_and_skip_prior_ids(self):
        plan = {
            "seed": 72,
            "grid": {"width": 3, "operations": 2, "modulus": 7, "seed_rows": 3},
            "lag_caps": [2, 3],
            "strata": [{"rows": [4, 5], "live": [3, 8], "count": 4}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            a = freeze_design(plan, Path(tmp) / "one.json")
            b = freeze_design(
                plan, Path(tmp) / "two.json", exclude={e["id"] for e in a}
            )
            self.assertEqual(len(a), len(b))
            self.assertTrue({e["id"] for e in a}.isdisjoint(e["id"] for e in b))
            for e in a + b:
                m = e["metrics"]
                self.assertIn(m["listed_arithmetic_ops"], (24, 30))
                self.assertIn(m["peak_live_computed_values"], range(3, 9))
                self.assertGreater(m["sensitive_seed_cells"], 0)
            self.assertEqual(
                json.loads((Path(tmp) / "one.json").read_text())[0]["prompt"],
                a[0]["prompt"],
            )

    def test_wrong_formats_abstentions_and_timeouts_are_distinct(self):
        expected = [1, 2, 3]
        self.assertEqual(grade("(1, 2, 3)", expected), (True, "answered"))
        self.assertEqual(grade("0, 0, 0", expected), (False, "answered"))
        self.assertEqual(grade("UNKNOWN", expected), (None, "invalid_format"))
        self.assertEqual(grade("1,2", expected), (None, "invalid_format"))
        self.assertEqual(grade("R4 = 1,2,3", expected), (None, "invalid_format"))
        job = GridJob("sample", "compute", "test", "medium", 1)
        points = {
            "sample": {
                "answer": expected,
                "spec": {"rows": 2},
                "metrics": {
                    "listed_arithmetic_ops": 12,
                    "peak_live_computed_values": 3,
                    "max_lookback": 1,
                    "max_abs_pre_mod_intermediate": 8,
                },
                "stratum": 0,
                "rows_band": [2, 2],
                "live_band": [3, 3],
                "seed": 1,
            }
        }
        attempts = [{"key": job.key, "prompt": "compute", "status": "cancelled"}]
        rs = score([job], points, attempts)
        self.assertIsNone(rs[0]["correct"])
        self.assertEqual(rs[0]["status"], "cancelled")
