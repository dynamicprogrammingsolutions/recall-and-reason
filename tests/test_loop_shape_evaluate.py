"""Repeated shape results use point-level majority scoring."""

import unittest

from gridbench.loop_shape_evaluate import ShapeJob, score, summarize


class LoopShapeEvaluateTests(unittest.TestCase):
    def test_two_of_three_marks_point_solved_and_all_failed_marks_setting_failed(self):
        point = {
            "id": "one",
            "prompt_text": "compute",
            "answer": "1,2",
            "sweep": "repeat",
            "label": "Repeat",
            "parameter_name": "repeat",
            "parameter": "4",
            "seed": 1,
            "width": 2,
            "height": 2,
            "repeat": 4,
            "calculations": 1,
            "sensitive_operations": 12,
            "mean_open_formulas": 3.0,
            "dependency_depth": 8,
            "reference_density": 1.0,
        }
        jobs = [
            ShapeJob("one", "compute", "model", "medium", repeat)
            for repeat in range(1, 4)
        ]
        attempts = [
            {
                "key": job.key,
                "prompt": "compute",
                "status": "succeeded",
                "response": response,
                "usage": {"reasoning_tokens": tokens},
            }
            for job, response, tokens in zip(
                jobs, ("1,2", "1,2", "0,0"), (10, 20, 30), strict=True
            )
        ]
        rows = score(jobs, {"one": point}, attempts)
        points, settings = summarize(rows)
        self.assertEqual(
            (
                points[0]["correct_attempts"],
                points[0]["scored_attempts"],
                points[0]["majority_solved"],
                points[0]["mean_reasoning_tokens"],
            ),
            (2, 3, True, 20),
        )
        self.assertFalse(settings[0]["stable_fail"])


if __name__ == "__main__":
    unittest.main()
