"""The six-direction suite deduplicates controls and freezes both layouts."""

import shutil
import tempfile
import unittest
from pathlib import Path

from gridbench.loop_shape_variant_suite import freeze


@unittest.skipUnless(shutil.which("node"), "independent verification needs Node")
class LoopShapeVariantSuiteTests(unittest.TestCase):
    def test_common_setting_is_deduplicated_across_directions(self):
        common = {"size": 2, "calculations": 1, "repeat": 2}
        plan = {
            "seeds": [42076],
            "minimum_density": 0.5,
            "directions": [
                {
                    "id": "a",
                    "label": "A",
                    "parameter_name": "a",
                    "settings": [{"parameter": 1, "spec": common}],
                },
                {
                    "id": "b",
                    "label": "B",
                    "parameter_name": "b",
                    "settings": [
                        {"parameter": 1, "spec": common},
                        {
                            "parameter": 2,
                            "spec": {
                                "size": None,
                                "width": 4,
                                "height": 2,
                                "calculations": 1,
                                "repeat": 2,
                            },
                        },
                    ],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "suite"
            points, memberships = freeze(plan, out)
            self.assertEqual((len(points), len(memberships)), (2, 3))
            for point in points:
                self.assertTrue((out / point["ordered_prompt"]).is_file())
                self.assertTrue((out / point["shuffled_prompt"]).is_file())
                self.assertGreater(point["ordered_work_estimated_total_work"], 0)
                self.assertGreater(point["shuffled_work_estimated_total_work"], 0)
                self.assertGreaterEqual(
                    point["shuffled_cumulative_retrieval_distance"], 0
                )


if __name__ == "__main__":
    unittest.main()
