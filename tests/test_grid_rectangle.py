"""Verify rectangular wiring and the complete offline pilot."""

import csv
import json
import shutil
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

from gridbench.rectangle import RectangleSpec, formula_shape, generate_rectangle
from gridbench.rectangle_pilot import freeze


class RectangleTests(unittest.TestCase):
    def test_wiring_covers_all_levels_and_tapers_to_fixed_output(self):
        spec = RectangleSpec(8, 4, 3, 1, wiring="spine")
        a = generate_rectangle(spec, 31)
        self.assertEqual(a, generate_rectangle(spec, 31))
        self.assertNotEqual(a, generate_rectangle(spec, 32))
        self.assertEqual(len(a.program.outputs), 2)
        shape = formula_shape(a.program)
        self.assertEqual(shape.level_widths, (8, 8, 4, 2))
        self.assertEqual((shape.depth, shape.breadth), (4, 8))
        self.assertEqual(shape.formulas, len(a.logical_rows))
        self.assertEqual(sum(d.constant is not None for d in a.program.definitions), 24)
        first = {}
        for d in a.program.definitions:
            if d.constant is not None:
                continue
            row = a.logical_rows[d.id]
            self.assertEqual(len(set(d.arguments)), 2)
            for operand in d.arguments:
                if operand in a.logical_rows:
                    self.assertIn(
                        row - a.logical_rows[operand], range(1, spec.lookback + 1)
                    )
            if row not in first:
                first[row] = d.id
                if row > 1:
                    self.assertEqual(d.arguments[0], first[row - 1])

    def test_independent_lookback_changes_givens_without_adding_formulas(self):
        shallow = generate_rectangle(RectangleSpec(4, 8, 2, 1), 5)
        tall = generate_rectangle(RectangleSpec(4, 8, 6, 1), 5)
        self.assertEqual(
            len(tall.program.definitions) - len(shallow.program.definitions), 16
        )
        self.assertEqual(formula_shape(tall.program), formula_shape(shallow.program))

    def test_impossible_dimensions_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "merge rows"):
            RectangleSpec(8, 2, 3, 1)
        with self.assertRaisesRegex(ValueError, "too few distinct operands"):
            RectangleSpec(2, 3, 1, 3)

    @unittest.skipUnless(
        shutil.which("node"), "independent JavaScript verifier requires Node"
    )
    def test_frozen_pilot_verifies_all_profiles_and_two_outputs(self):
        package = Path(__file__).resolve().parents[1]
        plan = json.loads(
            (package / "examples/grid-work/rectangle-pilot.json").read_text()
        )
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "pilot"
            measured = freeze(plan, out)
            self.assertEqual(len(measured), 12)
            self.assertEqual({row["outputs"] for row in measured}, {2})
            by_anchor = defaultdict(dict)
            for row in measured:
                self.assertEqual(row["listed"], row["traced"])
                self.assertEqual(len(row["answer"].split(",")), 2)
                self.assertTrue((out / row["prompt"]).is_file())
                by_anchor[row["anchor_seed"]][row["profile"]] = row
            for profiles in by_anchor.values():
                self.assertEqual(len({v["seed"] for v in profiles.values()}), 1)
                b, w, d, t = (
                    profiles[p] for p in ("baseline", "more-work", "deeper", "wider")
                )
                self.assertGreater(w["sensitive"], b["sensitive"])
                self.assertGreater(d["formula_depth"], b["formula_depth"])
                self.assertGreater(d["depth_per_operation"], t["depth_per_operation"])
                self.assertGreater(t["peak_breadth"], b["peak_breadth"])
                self.assertEqual(t["formula_depth"], b["formula_depth"])
                self.assertGreater(t["breadth_per_formula"], d["breadth_per_formula"])
            self.assertTrue((out / "work-vs-formula-depth.svg").is_file())
            with (out / "rejections.csv").open() as file:
                rejects = list(csv.DictReader(file))
            self.assertTrue(any("all-zero" in r["reason"] for r in rejects))
