"""An explicit instance selection controls scheduling and offline reporting."""

import csv
import shutil
import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from gridbench.comparison_report import model_statistics
from test_workflow_measurements import valid_wrong_answer

from recallbench.runner import json_write
from recallbench.workflow import read_json
from recallbench.workflow_comparison import build_comparison
from recallbench.workflow_execute import execute_plan
from recallbench.workflow_plan import inspect_plan
from recallbench.workflow_report import build_reports

PILOT = (
    Path(__file__).resolve().parents[1]
    / "benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot"
)
LUNA = "gpt-6-luna-medium"
SOL = "gpt-6-sol-medium"


class ManualSkipTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "pilot"
        shutil.copytree(
            PILOT,
            self.root,
            ignore=shutil.ignore_patterns(
                "runs", "report", "__pycache__", ".plugin_cache"
            ),
        )
        self.plan = self.root / "plans/manual-skips.json"
        self.comparison = self.root / "comparisons/manual-skips/comparison.json"
        self.p = read_json(self.plan)
        self.options = self.p["evaluations"][SOL]["run"]["options"]
        self.decisions = inspect_plan(self.plan)["evaluations"][SOL]["point_results"]
        self.samples = {
            r["id"]: r
            for r in read_json(self.root / "generation/freeze/samples.lock.json")
        }
        self.profile = self.root / "reports/manual-skips.json"
        report = read_json(self.profile)
        report["stages"]["report"]["options"]["charts"] = []
        json_write(self.profile, report)

    def test_submit_only_unskipped_points_and_reenable_one(self):
        evaluation = self.root / "evaluations" / SOL / "evaluation.json"
        settings = read_json(evaluation)
        settings["execution"]["repeats"] = 2
        json_write(evaluation, settings)
        status = inspect_plan(self.plan)["evaluations"][SOL]
        self.assertEqual(
            (
                status["target_measurements"],
                status["skipped_measurements"],
                len(status["missing_measurements"]),
            ),
            (4, 4, 4),
        )
        eligible = {
            s["prompt"] for k, s in self.samples.items() if k not in self.decisions
        }
        seen = []

        def answer(prompt, **kwargs):
            seen.append(prompt)
            return SimpleNamespace(
                status="succeeded",
                output_text=valid_wrong_answer(prompt),
                error=None,
                final_messages=[
                    {
                        "role": "assistant",
                        "metadata": {
                            "usage": {"total_tokens": 30},
                            "usage_effective_auth_mode": "api",
                            "usage_service_tier": "flex",
                        },
                    }
                ],
            )

        with (
            patch(
                "recallbench.workflow_runtime.connect",
                return_value=nullcontext(SimpleNamespace(run=answer)),
            ),
            patch("recallbench.runner.RequestStartLimiter.wait"),
        ):
            execute_plan(self.plan, evaluation_ids=[SOL], remaining=True)
            self.assertEqual(len(seen), 4)
            self.assertEqual(set(seen), eligible)
            execute_plan(self.plan, evaluation_ids=[SOL], remaining=True)
            self.assertEqual(len(seen), 4)
            execute_plan(self.plan, evaluation_ids=[SOL], parameters={"new_run": True})
            self.assertEqual(len(seen), 8)
            self.assertEqual(set(seen), eligible)
            scores = self.root / "evaluations" / SOL / "results/scores.json"
            self.assertEqual(
                {r["sample_id"] for r in read_json(scores)},
                self.samples.keys() - self.decisions.keys(),
            )
            self.options["skip"].pop("assume_pass")
            json_write(self.plan, self.p)
            execute_plan(self.plan, evaluation_ids=[SOL], remaining=True)
            self.assertEqual(len(seen), 10)
            self.assertEqual(seen[-1], seen[-2])
            self.assertNotIn(seen[-1], eligible)

    def test_manual_report_and_measured_precedence(self):
        # One contrary manual decision on an already measured prompt must not mask that score.
        first = next(iter(self.decisions))
        self.p["evaluations"][LUNA] = {
            "evaluation": self.p["evaluations"][LUNA],
            "run": {
                "use": self.p["evaluations"][SOL]["run"]["use"],
                "options": {"skip": {"assume_fail": {"instance_ids": [first]}}},
            },
        }
        json_write(self.plan, self.p)
        execute_plan(self.plan, parameters={"prepare_only": True})
        with patch(
            "recallbench.workflow_points.invoke_run",
            side_effect=AssertionError("Reporting executed the evaluator"),
        ):
            report = build_comparison(self.plan, self.comparison)
        points = read_json(report.parent / "points.json")
        sol = {p["sample_id"]: p for p in points if p["evaluation"] == SOL}
        self.assertEqual(
            [sol[k]["outcome"] for k in self.decisions],
            ["Assumed pass", "Assumed fail"],
        )
        self.assertTrue(
            all(
                not r["attempt_ids"]
                and r["scored"] == 0
                and r["mean_correct_reasoning"] is None
                for r in sol.values()
            )
        )
        self.assertEqual(
            next(
                r["outcome"]
                for r in points
                if r["evaluation"] == LUNA and r["sample_id"] == first
            ),
            "Pass",
        )
        with (report.parent / "tables.csv").open() as f:
            total = next(r for r in csv.DictReader(f) if r["evaluation"] == SOL)
            self.assertEqual(
                [
                    total[k]
                    for k in (
                        "selected_points",
                        "measured_pass",
                        "inferred_pass",
                        "inferred_fail",
                        "unknown",
                        "combined_point_success",
                        "estimated_cost_usd",
                        "cost_attempts",
                    )
                ],
                ["4", "0", "1", "1", "2", "0.25", "", "0"],
            )
        self.assertFalse(
            (self.root / "evaluations" / SOL / "results/scores.json").exists()
        )
        definition = read_json(self.comparison)
        definition["inference"] = "off"
        json_write(self.comparison, definition)
        off = build_comparison(self.plan, self.comparison)
        self.assertTrue(
            all(
                r["outcome"] == "Unknown"
                for r in read_json(off.parent / "points.json")
                if r["evaluation"] == SOL
            )
        )
        self.assertEqual(
            inspect_plan(self.plan)["evaluations"][SOL]["target_measurements"], 2
        )
        profile = self.root / "reports/per-model.json"
        p = read_json(profile)
        p["stages"]["report"]["options"]["charts"] = []
        json_write(profile, p)
        standalone = Path(
            build_reports(
                self.plan, evaluations=[SOL], output=self.root.parent / "standalone"
            )[SOL]
        )
        self.assertIn("1/4 combined", standalone.read_text())
        self.assertIn("0/0 measured", standalone.read_text())

    def test_invalid_decisions_and_skips_without_an_assumption(self):
        first = next(iter(self.decisions))
        self.options["skip"]["unclassified"] = self.options["skip"].pop("assume_pass")
        json_write(self.plan, self.p)
        execute_plan(self.plan, parameters={"prepare_only": True})
        with patch(
            "recallbench.workflow_points.invoke_run",
            side_effect=AssertionError("Reporting executed the evaluator"),
        ):
            report = build_comparison(self.plan, self.comparison)
        r = next(
            r
            for r in read_json(report.parent / "points.json")
            if r["evaluation"] == SOL and r["sample_id"] == first
        )
        self.assertEqual(r["point_result"]["basis"], "unclassified")
        self.assertIsNone(r["point_result"]["outcome"])
        self.assertEqual(r["outcome"], "Unknown")
        self.assertEqual(
            inspect_plan(self.plan)["evaluations"][SOL]["target_measurements"], 2
        )
        for invalid in (
            {"bad-field": {}},
            {"assume_pass": {"instance_ids": ["bad-prompt"]}},
            {"assume_fail": {"bad-key": [first]}},
        ):
            with self.subTest(invalid=invalid):
                self.options["skip"] = invalid
                json_write(self.plan, self.p)
                with self.assertRaises(ValueError):
                    inspect_plan(self.plan)

    def test_alternate_run_handler_owns_options_and_report_only_reads_its_export(self):
        # The alternate handler knows no grid difficulty or skip vocabulary.
        handler = self.root / "stages/alternate.py"
        handler.write_text(
            "from recallbench.workflow_runtime import execute\n"
            "def run(ctx, *, defer_ids, **runtime):\n"
            "    rows=[dict(sample_id=i,basis='unclassified',outcome=None) for i in defer_ids]\n"
            "    return execute(ctx,point_results=rows,**runtime)\n"
        )
        self.p["evaluations"][SOL]["run"] = {
            "use": "../stages/alternate.py:run",
            "options": {"defer_ids": list(self.samples)},
        }
        json_write(self.plan, self.p)
        with patch(
            "recallbench.workflow_points.invoke_run",
            side_effect=AssertionError("Reporting invoked run"),
        ):
            with self.assertRaisesRegex(ValueError, "prepare_only"):
                build_comparison(self.plan, self.comparison)
        with patch(
            "recallbench.workflow_runtime.connect",
            side_effect=AssertionError("A skipped prompt reached provider"),
        ):
            result = execute_plan(
                self.plan, evaluation_ids=[SOL], parameters={"new_run": True}
            )
        self.assertEqual(
            result["evaluations"][SOL]["stages"][0]["result"]["submitted"], 0
        )
        entry = inspect_plan(self.plan)["evaluations"][SOL]
        self.assertEqual(entry["target_measurements"], 0)
        saved = Path(entry["point_results_path"])
        self.assertEqual(len(read_json(saved)["points"]), 4)
        shutil.rmtree(self.root / "runs", ignore_errors=True)
        with patch(
            "recallbench.workflow_points.invoke_run",
            side_effect=AssertionError("Reporting invoked run"),
        ):
            report = build_comparison(self.plan, self.comparison)
        points = read_json(report.parent / "points.json")
        self.assertEqual(
            sum(
                r.get("point_result", {}).get("basis") == "unclassified" for r in points
            ),
            4,
        )
        self.assertFalse((saved.parent.parent / "scores.json").exists())

    def test_seventy_point_combined_denominator(self):
        outcomes = (
            ["Pass"] * 10
            + ["Fail"] * 40
            + ["Assumed pass"] * 10
            + ["Assumed fail"] * 10
        )
        points = {str(i): {"outcome": s} for i, s in enumerate(outcomes)}
        rows = {
            str(i): [
                {
                    "correct": s == "Pass",
                    "reasoning_tokens": None,
                    "estimated_cost_usd": None,
                }
            ]
            if s in ("Pass", "Fail")
            else []
            for i, s in enumerate(outcomes)
        }
        cells, full = model_statistics(
            SimpleNamespace(
                evaluation={"title": "Example", "execution": {"repeats": 1}}
            ),
            list(points),
            points,
            rows,
            rows,
        )
        self.assertEqual(
            (cells["measured_points"], cells["combined_points"], cells["raw"]),
            ("10/50", "20/70", "10/50"),
        )
        self.assertEqual(full["cost_attempts"], 50)
