"""Matrix staging keeps one job per point while retaining direction membership."""

import tempfile
import unittest
from pathlib import Path

from gridbench.loop_shape_matrix_stage import stage
from gridbench.loop_shape_variant_suite import freeze


class LoopShapeMatrixStageTests(unittest.TestCase):
    def test_shared_baseline_is_staged_once(self):
        common = {"size": 2, "calculations": 1, "repeat": 2}
        plan = {
            "seeds": [42078],
            "minimum_density": 0.5,
            "directions": [
                {
                    "id": name,
                    "label": name.upper(),
                    "parameter_name": name,
                    "settings": [
                        {"parameter": 1, "spec": common},
                        {
                            "parameter": 2,
                            "spec": {
                                "size": None,
                                "width": 4 if name == "a" else 2,
                                "height": 2,
                                "calculations": 1,
                                "repeat": 2 if name == "a" else 3,
                            },
                        },
                    ],
                }
                for name in ("a", "b")
            ],
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            freeze(plan, root / "suite")
            points, memberships = stage(
                root / "suite",
                root / "stage",
                minimum_order=0,
                maximum_order=1,
            )
            self.assertEqual(len(memberships), 4)
            self.assertEqual(len(points), 3)
            self.assertEqual(sum(row["baseline"] for row in points), 1)
            self.assertTrue(
                all((root / "stage" / row["prompt"]).is_file() for row in points)
            )


if __name__ == "__main__":
    unittest.main()
