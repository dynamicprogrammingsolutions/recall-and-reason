import csv
import json
import unittest
from collections import Counter
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from reasonbench.cli import matrix_tasks
from reasonbench.preview import design_samples, preview


class PreviewTests(unittest.TestCase):
    def test_full_preview_uses_independent_stratified_draws(self):
        design = json.loads(
            (
                Path(__file__).resolve().parents[1]
                / "examples/reasoning/log-sweep/design.json"
            ).read_text()
        )
        sets = [design_samples(d) for d in design["designs"]]
        self.assertTrue({p.seed for p in sets[0]}.isdisjoint(p.seed for p in sets[1]))
        for spec, samples in zip(design["designs"], sets):
            self.assertEqual(samples, design_samples(spec))
            self.assertEqual(len({(p.depth, p.width) for p in samples}), 40)
            self.assertTrue(
                all(p.evaluations <= spec["max_evaluations"] for p in samples)
            )
            for lo, hi in pairwise(spec["depth_edges"]):
                for low, high in pairwise(spec["width_edges"]):
                    self.assertEqual(
                        sum(
                            lo <= p.depth < hi and low <= p.width < high
                            for p in samples
                        ),
                        2,
                    )
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            preview(design, root / "plans", root / "preview")
            for kind in ("width", "evaluations"):
                tree = ElementTree.parse(root / f"preview/depth-{kind}.svg")
                self.assertEqual(len(tree.findall(".//{*}circle")), 80)
            for family in ("dependency", "rulebook"):
                plan = json.loads((root / f"plans/{family}-plan.json").read_text())
                self.assertEqual(len(matrix_tasks(plan["matrix"])), 40)
            with (root / "preview/presets.csv").open(newline="") as file:
                groups = Counter(r["family"] for r in csv.DictReader(file))
            self.assertEqual(groups, {"dependency": 40, "rulebook": 40})
