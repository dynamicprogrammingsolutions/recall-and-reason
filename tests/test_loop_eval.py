import csv
import json
import tempfile
import unittest
from pathlib import Path

from gridbench.loop_eval import load_pairs
from gridbench.plot import plot


class LoopEvaluationTests(unittest.TestCase):
    def test_plot_distinguishes_unpaired_extension_from_matched_formats(self):
        row = {
            "id": "case-ordered",
            "pair": "case",
            "condition": "ordered",
            "ops": 108,
            "live": 13,
            "correct": False,
            "status": "answered",
        }
        shuffled = row | {"id": "case-shuffled", "condition": "shuffled"}
        lower = shuffled | {
            "id": "lower-shuffled",
            "pair": "lower",
            "ops": 18,
            "live": 4,
            "correct": True,
        }
        axes = {"log_work": True, "log_live": True, "panel_key": "condition"}
        self.assertIn(
            "Same frozen puzzles in each format", plot([row, shuffled], "Test", **axes)
        )
        self.assertIn(
            "Panels cover different ranges",
            plot([row, shuffled, lower], "Test", **axes),
        )

    def test_loads_exact_text_and_keeps_pair_with_both_formats(self):
        variants = ("ordered-compact-js", "shuffled-compact-js")
        prompts = ("Prompt with trailing newline.\n", "Shuffled prompt.\n\n")
        metrics = {
            "computed_rows": 20,
            "binary_operations": 120,
            "peak_live_computed_values": 19,
            "max_lookback": 3,
            "peak_pre_modulo_value": 24,
        }
        with tempfile.TemporaryDirectory() as tmp:
            suite = Path(tmp)
            case = suite / "example"
            case.mkdir()
            with (suite / "presets.csv").open("w", newline="") as file:
                row = {"id": case.name, **metrics}
                writer = csv.DictWriter(file, fieldnames=list(row))
                writer.writeheader()
                writer.writerow(row)
            for variant, prompt in zip(variants, prompts, strict=True):
                (case / f"{variant}.txt").write_text(prompt)
            (case / "analysis.json").write_text(
                json.dumps(
                    {
                        "answer": [1, 2, 3],
                        "seed": 42076,
                        "metrics": metrics,
                        "prompt_characters": dict(zip(variants, map(len, prompts))),
                    }
                )
            )
            items = load_pairs(suite, variants)
            self.assertEqual([r["prompt"] for r in items], list(prompts))
            self.assertEqual([r["condition"] for r in items], list(variants))
            self.assertEqual({r["pair"] for r in items}, {case.name})
            self.assertEqual(len({r["id"] for r in items}), 2)
            self.assertTrue(all(r["answer"] == [1, 2, 3] for r in items))
            (case / f"{variants[0]}.txt").write_text("changed")
            with self.assertRaisesRegex(ValueError, "Unexpected prompt length"):
                load_pairs(suite, variants)
