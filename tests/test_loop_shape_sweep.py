"""Natural shape sweeps preserve density and verify rendered answers."""

import shutil
import tempfile
import unittest
from pathlib import Path

from gridbench.loop_shape_sweep import freeze, settings


class LoopShapeSweepTests(unittest.TestCase):
    def test_settings_reject_density_below_floor(self):
        plan = {
            "seeds": [1],
            "minimum_density": 0.5,
            "sweeps": [
                {
                    "id": "bad",
                    "label": "bad",
                    "parameter_name": "height",
                    "settings": [
                        {
                            "parameter": 6,
                            "spec": {
                                "size": None,
                                "width": 4,
                                "height": 6,
                                "calculations": 1,
                                "repeat": 2,
                            },
                        }
                    ],
                }
            ],
        }
        with self.assertRaisesRegex(ValueError, "below the configured minimum"):
            settings(plan)

    @unittest.skipUnless(shutil.which("node"), "independent answer check needs Node")
    def test_small_sweep_exports_metrics_and_shared_axis_chart(self):
        plan = {
            "seeds": [42076],
            "minimum_density": 0.5,
            "sweeps": [
                {
                    "id": "repeat",
                    "label": "Repeat",
                    "parameter_name": "repeat",
                    "vary": "repeat",
                    "values": [2, 3],
                    "base": {"size": 2, "calculations": 1},
                },
                {
                    "id": "width",
                    "label": "Width",
                    "parameter_name": "width",
                    "vary": "width",
                    "values": [2, 4],
                    "base": {
                        "size": None,
                        "height": 2,
                        "calculations": 1,
                        "repeat": 2,
                    },
                },
            ],
        }
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "sweep"
            rows, means = freeze(plan, out)
            self.assertEqual((len(rows), len(means)), (4, 4))
            self.assertEqual({row["reference_density"] for row in rows}, {1.0})
            self.assertTrue(
                all(
                    row["traced_operations"] <= row["listed_operations"] for row in rows
                )
            )
            chart = (out / "work-vs-open-formulas.svg").read_text()
            self.assertIn("Output-sensitive operations (log scale)", chart)
            self.assertEqual(len(list((out / "prompts").glob("*.txt"))), 4)


if __name__ == "__main__":
    unittest.main()
