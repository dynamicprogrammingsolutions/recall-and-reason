import json
import tempfile
import unittest
from pathlib import Path

from recallbench.runner import Reply
from reasonbench.generators import generate
from reasonbench.tail import run_waves, stop_after, tail_prediction, waves
from reasonbench.tail_report import counts, threshold


class TailTests(unittest.TestCase):
    def test_same_band_inference_does_not_overwrite_missing_data(self):
        task = generate("rulebook", 190, 2, 123)
        rows: list[dict] = [
            dict(width=2, depth=x, update_count=2 * x, correct=False)
            for x in (50, 70, 80)
        ]
        self.assertIs(tail_prediction(task, rows, [2, 3, 5], 3)[0], False)
        rows.append(dict(width=2, depth=90, update_count=180, correct=None))
        self.assertIsNone(tail_prediction(task, rows, [2, 3, 5], 3)[0])
        self.assertFalse(stop_after(rows, 4))
        self.assertTrue(stop_after(rows[:3], 3))

    def test_wave_stops_model_and_counts_predictions_separately(self):
        spec = dict(
            family="rulebook",
            seed=2,
            depth_edges=[6, 9, 12],
            width_edges=[2, 3],
            max_evaluations_by_wave=[16, 22],
            per_cell=2,
            models=["stops", "continues"],
            full_wave_models=["stops", "continues"],
            effort="medium",
            concurrency=1,
            timeout=1,
            requests_per_minute=600000,
            min_tail_support=2,
        )
        matrix = waves(spec)
        self.assertEqual(matrix, waves(spec))
        self.assertEqual(len({t.prompt for group in matrix for t in group}), 4)
        seen = []

        def call(job):
            seen.append((job.model, job.task.id))
            return Reply(
                "succeeded",
                str(job.task.gold) if job.model == "continues" else "UNKNOWN",
            )

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            run_waves(spec, [], out, call)
            result = json.loads((out / "results.json").read_text())
            self.assertEqual(
                json.loads((out / "all_fail_waves.json").read_text()), {"stops": 1}
            )
            self.assertEqual(len(seen), 6)
            stopped = [r for r in result if r["model"] == "stops"]
            self.assertEqual(
                counts(stopped),
                dict(
                    observed_correct=0,
                    observed_scored=2,
                    likely_pass=0,
                    likely_fail=2,
                    unscored=0,
                    combined_correct=0,
                    combined_total=4,
                ),
            )
            self.assertEqual(threshold(stopped, "depth", False)["upper_support"], 2)
            self.assertEqual(threshold(stopped, "depth", True)["upper_support"], 4)
