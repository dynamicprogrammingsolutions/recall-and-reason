"""Portable mixed and strict recall studies, with hosted calls replaced at the runtime."""

from collections import Counter
from contextlib import nullcontext
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from recallbench.runner import fingerprint, json_write
from recallbench.workflow import read_json
from recallbench.workflow_execute import execute_plan
from recallbench.workflow_named_reports import build_named_report
from test_workflow_measurements import reply

STUDIES = Path(__file__).resolve().parents[1] / "benchmarks/recall/experiments"
MIXED = "mixed-efforts"
STRICT = "paper-depth-strict"


class RecallEffortTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()

    def copy(self, study):
        root = self.base / study
        shutil.copytree(
            STUDIES / study,
            root,
            ignore=shutil.ignore_patterns("runs", "reports", "__pycache__"),
        )
        return root, root / "plans/efforts.json"

    def cli(self, op, plan, *args):
        result = subprocess.run(
            [sys.executable, "-m", "recallbench.workflow", op, "--plan", plan, *args],
            cwd=self.base,
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(result.stdout)

    def test_complete_reproduction_with_no_private_sources(self):
        for name, correct, requests, attempts in [
            (MIXED, 1237, 216, 218),
            (STRICT, 1271, 2160, 2161),
        ]:
            root, plan = self.copy(name)
            frozen = root / "generation/prepare/batches.json"
            before = frozen.read_bytes()
            self.cli("prepare", plan)
            self.assertEqual(frozen.read_bytes(), before)
            with patch(
                "recallbench.effort_study.connect",
                side_effect=AssertionError("unexpected submission"),
            ):
                execute_plan(plan, remaining=True)
            self.assertFalse((root / "runs").exists())
            output = self.cli(
                "report",
                plan,
                "--report",
                "summary",
                "--output",
                self.base / name / "preview",
            )
            report = Path(output["output_dir"])
            data = read_json(report / "data.json")
            self.assertEqual(
                data,
                read_json(
                    STUDIES / name / "comparisons/efforts/reports/summary/data.json"
                ),
            )
            self.assertEqual(
                data["totals"],
                {
                    "correct": correct,
                    "scored": 2160,
                    "expected": 2160,
                    "completed": requests,
                    "expected_requests": requests,
                    "attempts": attempts,
                },
            )
            self.assertEqual(len(data["evaluations"]), 36)
            provenance = read_json(root / "archive.json")
            for row in data["evaluations"]:
                key = row["evaluation"]
                directory = root / "evaluations" / key
                self.assertEqual(
                    fingerprint(directory / "results/score/scores.json"),
                    provenance["evaluations"][key]["scores_sha256"],
                )
                self.assertEqual(
                    fingerprint(directory / "evaluation.json"),
                    provenance["evaluations"][key]["config_sha256"],
                )
                self.assertEqual(sum(r["scored"] for r in row["per_repeat"]), 60)
                self.assertEqual(sum(row["questions_by_number_correct"].values()), 20)
                self.assertEqual(
                    sum(q["correct"] for q in row["questions"]), row["correct"]
                )
                self.assertEqual(
                    row["usage"]["estimated_cost_usd_n"],
                    0 if row["requested_effort"] == "low" else row["completed"],
                )
                if name == MIXED:
                    self.assertEqual(row["subsets"]["popqa"]["scored"], 24)
                    self.assertEqual(row["subsets"]["papers"]["scored"], 36)
                    self.assertEqual(
                        sum(v["correct"] for v in row["subsets"].values()),
                        row["correct"],
                    )
                if row["requested_effort"] == "low":
                    self.assertIsNone(row["usage"]["estimated_cost_usd"])
            self.assertFalse(list(root.rglob("*.jsonl")))

    def test_strict_source_identity_and_confirmation_reuse(self):
        root, plan = self.copy(STRICT)
        records = []
        selection = read_json(root / "selection.json")
        self.assertEqual(
            fingerprint(root / "questions.json"), selection["manifest_sha256"]
        )
        for path in root.glob("evaluations/*-low/results/score/scores.json"):
            data = read_json(path)
            model = data["condition"]["model"]
            calls = data["requests"]
            records.extend(calls)
            if model in (selection["filter_model"], selection["challenge_model"]):
                self.assertEqual(
                    {r["source_run"] for r in calls},
                    {"confirm-a", "confirm-b", "confirm-c"},
                )
                for qid, answers in selection["confirmed"].items():
                    self.assertEqual(
                        sum(
                            i["correct"]
                            for r in calls
                            for i in r["items"]
                            if i["question_id"] == qid
                        ),
                        answers[model],
                    )
        self.assertEqual(len(records), 540)
        self.assertEqual(len({r["source_key"] for r in records}), 510)
        self.assertEqual(
            len({(r["source_run"], r["source_key"]) for r in records}), 540
        )
        self.assertTrue(all(len(r["items"]) == 1 for r in records))
        detail = self.cli(
            "report",
            plan,
            "--stage",
            "evaluations/gpt-6.2-astra-medium/score",
            "--report",
            "accuracy",
        )
        row = read_json(Path(detail["output_dir"]) / "data.json")
        self.assertEqual(
            (row["completed"], row["attempts"], row["usage"]["estimated_cost_usd_n"]),
            (60, 61, 60),
        )
        self.assertEqual(sum(q["depth"] is not None for q in row["questions"]), 2)

    def test_fresh_mixed_execution_then_extension_and_interrupted_export(self):
        root, plan = self.copy(MIXED)
        key = "gpt-6-luna-medium"
        fresh = self.base / "fresh/{evaluation}"
        options = {"evaluation_ids": [key], "results_dir": fresh, "remaining": True}
        invoke = Mock(return_value=reply("Q38: 28M"))
        with patch(
            "recallbench.effort_study.connect",
            return_value=nullcontext(SimpleNamespace(run=invoke)),
        ):
            with patch(
                "recallbench.effort_study.scored_attempt",
                side_effect=RuntimeError("interrupted"),
            ):
                with self.assertRaisesRegex(RuntimeError, "interrupted"):
                    execute_plan(plan, **options)
            self.assertEqual(invoke.call_count, 6)
            execute_plan(plan, **options)
            execute_plan(plan, **options)
            self.assertEqual(invoke.call_count, 6)
            prompts = read_json(root / "generation/prepare/batches.json")["batches"]
            self.assertEqual(
                Counter(call.args[0] for call in invoke.call_args_list),
                Counter({b["prompt"]: 3 for b in prompts}),
            )
            config = root / "evaluations" / key / "evaluation.json"
            settings = read_json(config)
            settings["execution"]["repeats"] = 4
            json_write(config, settings)
            execute_plan(plan, **options)
            self.assertEqual(invoke.call_count, 8)
        path = self.base / "fresh" / key / "score/scores.json"
        data = read_json(path)
        self.assertNotIn("28M", path.read_text())
        self.assertEqual(len(data["requests"]), 8)
        self.assertEqual(sum(len(x["items"]) for x in data["requests"]), 80)
        result = build_named_report(
            plan, "accuracy", selector=f"evaluations/{key}/score", results_dir=fresh
        )
        summary = read_json(Path(result["output_dir"]) / "data.json")
        self.assertEqual(summary["alias_changes"], 4)
        self.assertEqual(summary["usage"]["input_tokens"], 8 * 22)
        self.assertEqual(summary["usage"]["estimated_cost_usd_n"], 8)

    def test_reject_prompt_reordering_and_incompatible_reviews(self):
        root, plan = self.copy(MIXED)
        key = "gpt-5.6-terra-low"
        path = root / "evaluations" / key / "results/score/scores.json"
        data = read_json(path)
        self.assertEqual(len(data["requests"]), 8)
        self.assertEqual(sum(not x["items"] for x in data["requests"]), 2)
        data["requests"][-1]["items"].reverse()
        json_write(path, data)
        with self.assertRaisesRegex(ValueError, "question order"):
            build_named_report(plan, "summary")
        data["requests"][-1]["items"].reverse()
        json_write(path, data)
        alias = root / "aliases/verified-answer-aliases.json"
        json_write(alias, {})
        with self.assertRaisesRegex(ValueError, "condition changed"):
            execute_plan(plan, remaining=True, evaluation_ids=[key])
        questions = root / "questions.json"
        json_write(questions, list(reversed(read_json(questions))))
        with self.assertRaisesRegex(ValueError, "order changed"):
            build_named_report(plan, "summary")
