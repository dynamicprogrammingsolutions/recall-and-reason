"""Run the batched recall example through normal workflow commands outside Git."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from recallbench.runner import fingerprint, json_write
from recallbench.workflow import read_json

REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = Path("benchmarks/recall/experiments/batched-recall")
LUNA = "gpt-6-luna-medium"
TERRA = "gpt-5.6-terra-medium"
QUESTIONS = ["Q30", "Q31", "Q33", "Q34", "Q37", "Q38", "Q39", "Q41", "Q42", "Q44"]


class BatchedRecallTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.checkout = Path(temp.name).resolve()
        self.root = self.checkout / EXPERIMENT
        shutil.copytree(
            REPO / EXPERIMENT,
            self.root,
            ignore=shutil.ignore_patterns(
                "reports", "__pycache__", "generation", "runs"
            ),
        )
        for name in [
            "frozen-20.json",
            "verified-answer-aliases.json",
            "popqa-mixed/plan.json",
            "popqa-mixed/crystal-medium.json",
        ]:
            path = Path("examples") / name
            (self.checkout / path).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(REPO / path, self.checkout / path)
        self.plan = self.root / "plans/replay.json"
        self.batch = self.root / "generation/select"
        self.archive = self.checkout / "results/popqa-mixed/medium"
        self.cli("prepare")

    def cli(self, command, *options, error=None):
        run = subprocess.run(
            [
                sys.executable,
                "-m",
                "recallbench.workflow",
                command,
                "--plan",
                self.plan,
                *options,
            ],
            cwd=self.checkout,
            capture_output=True,
            text=True,
        )
        if error is not None:
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(error, run.stderr)
            return
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def test_exact_batch_and_all_reports_rebuild_without_raw_replies(self):
        for name in ("batch.json", "prompt.txt"):
            self.assertEqual(
                (self.batch / name).read_bytes(),
                (REPO / EXPERIMENT / "generation/select" / name).read_bytes(),
            )
        batch = read_json(self.batch / "batch.json")
        self.assertEqual([q["id"] for q in batch["questions"]], QUESTIONS)
        self.assertEqual(batch["prompt_sha256"], fingerprint(self.batch / "prompt.txt"))
        self.assertNotIn("28M", (self.batch / "prompt.txt").read_text())
        self.assertEqual(batch["aliases"]["Q38"][0], "28M")
        self.cli("execute", "--remaining")
        output = Path(self.cli("report", "--report", "summary")["output_dir"])
        summary = read_json(output / "data.json")
        total = summary["total"]
        self.assertEqual(
            (total["correct"], total["scored"], total["requests"]), (28, 60, 6)
        )
        self.assertEqual(
            [
                total[k]
                for k in (
                    "input_tokens",
                    "output_tokens",
                    "reasoning_tokens",
                    "estimated_cost_usd",
                )
            ],
            [2394, 9381, 8887, "0.0768022"],
        )
        self.assertEqual([r["correct"] for r in summary["evaluations"]], [13, 15])
        self.assertEqual(
            [r["correct"] for r in summary["evaluations"][1]["per_repeat"]], [4, 6, 5]
        )
        self.assertEqual(summary["evaluations"][1]["questions"][5]["alias_changes"], 1)
        for ev, row in zip((LUNA, TERRA), summary["evaluations"], strict=True):
            info = self.cli(
                "report", "--stage", f"evaluations/{ev}/score", "--report", "accuracy"
            )
            report = Path(info["output_dir"])
            self.assertEqual(read_json(report / "data.json")["evaluations"], [row])
            self.assertEqual(
                sum(q["correct"] for q in row["questions"]), row["correct"]
            )
            for path in (report, output):
                for name in ("report.md", "data.json"):
                    self.assertEqual(
                        (path / name).read_bytes(),
                        (REPO / path.relative_to(self.checkout) / name).read_bytes(),
                    )
        self.assertFalse(self.archive.exists())
        self.assertFalse((self.root / "runs").exists())
        self.cli("execute", error="local archived requests.jsonl")

    def fake_archive(self):
        # Independent reply fixture with a reviewed numeric alias, an omitted answer,
        # a duplicate ID and an explicit unknown. Real archived replies stay private.
        self.archive.mkdir(parents=True)
        batch = read_json(self.batch / "batch.json")
        json_write(
            self.archive / "provenance.json",
            {
                "agent": "codex-recall",
                "config_sha256": fingerprint(
                    self.checkout / "examples/popqa-mixed/crystal-medium.json"
                ),
                "plan_sha256": batch["plan_sha256"],
                "questions_sha256": batch["questions_sha256"],
            },
        )
        json_write(
            self.archive / "scoring.json",
            {"additional_answers_sha256": batch["additional_answers_sha256"]},
        )
        questions = batch["questions"]
        replies = []
        scores = []
        for rep in (1, 2, 3):
            job = {"model": "gpt-6-luna", "repeat": rep, "batch": 2}
            replies.append(
                {
                    **job,
                    "key": f"gpt-6-luna/{rep}/2",
                    "attempt": 1,
                    "prompt": (self.batch / "prompt.txt").read_text(),
                    "response": "Q38: 28M\nQ30: UNKNOWN\nQ31: 5.84\nQ31: 5.84\nQ42: PRIVATE_SENTINEL",
                    "status": "succeeded",
                    "usage": {
                        "input_tokens": 7,
                        "output_tokens": 9,
                        "reasoning_tokens": 0,
                        "estimated_cost_usd": None if rep == 2 else "0.125",
                        "private_field": "PRIVATE_SENTINEL",
                    },
                }
            )
            for q in questions:
                answer = {
                    "Q38": "28M",
                    "Q30": "UNKNOWN",
                    "Q42": "PRIVATE_SENTINEL",
                }.get(q["id"])
                scores.append(
                    {
                        **job,
                        "question_id": q["id"],
                        "question": q["prompt"],
                        "gold": q["answers"][0],
                        "answer": answer,
                        "correct": q["id"] == "Q38",
                        "group": q["group"],
                        "source": q["source"],
                        "status": "answered" if answer else "missing_answer",
                    }
                )
        json_write(self.archive / "scores.json", scores)
        self.write_journal(replies)
        return replies

    def write_journal(self, records):
        (self.archive / "requests.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in records)
        )

    def test_alias_grading_accounting_and_public_export_boundary(self):
        self.fake_archive()
        args = ["--results-dir", "preview/{evaluation}"]
        self.cli("execute", "--evaluation", LUNA, *args)
        directory = self.checkout / "preview" / LUNA / "score"
        records = read_json(directory / "scores.json")["requests"]
        self.assertEqual(len(records), 3)
        for record in records:
            self.assertEqual([r["question_id"] for r in record["items"]], QUESTIONS)
            self.assertEqual(
                [r["question_id"] for r in record["items"] if r["correct"]], ["Q38"]
            )
            self.assertTrue(record["items"][5]["alias_changed_grade"])
            self.assertEqual(record["items"][1]["status"], "missing_answer")
            for r in record["items"]:
                self.assertFalse({"answer", "usage", "response", "prompt"} & r.keys())
        report = self.cli("report", "--report", "summary", *args, "--output", "preview")
        data = read_json(Path(report["output_dir"]) / "data.json")
        total = data["total"]
        self.assertEqual(
            (total["correct"], total["scored"], total["requests"], total["expected"]),
            (3, 30, 3, 6),
        )
        self.assertEqual(
            (total["input_tokens"], total["output_tokens"], total["reasoning_tokens"]),
            (21, 27, 0),
        )
        self.assertEqual(
            (total["estimated_cost_usd"], total["estimated_cost_usd_n"]), ("0.250", 2)
        )
        self.assertIsNone(data["evaluations"][1]["estimated_cost_usd"])
        for path in (self.checkout / "preview").rglob("*"):
            if path.is_file():
                self.assertNotIn("PRIVATE_SENTINEL", path.read_text())

    def test_replay_checks_exact_request_provenance_and_item_verdicts(self):
        calls = self.fake_archive()
        args = ["--evaluation", LUNA, "--results-dir", "preview"]
        for patch, error in [
            ({"prompt": calls[0]["prompt"] + "\n"}, "Archived request differs"),
            ({"status": "failed"}, "single successful archived attempt"),
            ({"response": "Q38: UNKNOWN"}, "Replayed item grades differ"),
        ]:
            with self.subTest(error=error):
                self.write_journal([{**calls[0], **patch}, *calls[1:]])
                self.cli("execute", *args, error=error)
        self.write_journal([*calls, calls[0]])
        self.cli("execute", *args, error="single successful archived attempt")
        self.write_journal(calls)
        json_write(
            self.archive / "scoring.json", {"additional_answers_sha256": "wrong"}
        )
        self.cli("execute", *args, error="reviewed aliases differ")
        self.assertFalse((self.checkout / "preview/score/scores.json").exists())

    def test_alternative_group_view_cannot_duplicate_request_totals(self):
        config = self.root / "comparisons/luna-terra/comparison.json"
        alternate = read_json(config)
        alternate["reports"][0]["options"]["show_groups"] = False
        json_write(config, alternate)
        result = self.cli("report", "--report", "summary", "--output", "preview")
        preview = Path(result["output_dir"])
        self.assertNotIn("## Source groups", (preview / "report.md").read_text())
        saved = REPO / EXPERIMENT / "comparisons/luna-terra/reports/summary/data.json"
        self.assertEqual(read_json(preview / "data.json"), read_json(saved))
        self.assertFalse((config.parent / "reports").exists())

        # A second label for the same archived calls must not double their usage.
        original = self.root / "evaluations" / LUNA
        duplicate = self.root / "evaluations/copy"
        shutil.copytree(original, duplicate)
        definition = read_json(duplicate / "evaluation.json")
        definition["id"] = "copy"
        json_write(duplicate / "evaluation.json", definition)
        scores = duplicate / "results/score/scores.json"
        exported = read_json(scores)
        exported["source"]["evaluation"] = "copy"
        json_write(scores, exported)
        plan = read_json(self.plan)
        plan["evaluations"]["copy"] = "../evaluations/copy/evaluation.json"
        json_write(self.plan, plan)
        alternate["reports"][0]["options"]["evaluations"].append("copy")
        json_write(config, alternate)
        self.cli("report", "--report", "summary", error="same archived request")

    def test_saved_request_order_and_identity_are_checked_before_reporting(self):
        scores = self.root / "evaluations" / TERRA / "results/score/scores.json"
        original = read_json(scores)
        changed = read_json(scores)
        changed["requests"][0]["items"].reverse()
        json_write(scores, changed)
        self.cli("report", "--report", "summary", error="Question order differs")
        json_write(scores, {**original, "requests": [original["requests"][0]] * 3})
        self.cli("report", "--report", "summary", error="exactly one completed request")
        json_write(scores, original)
        batch = read_json(self.batch / "batch.json")
        batch["aliases"]["Q38"] = []
        json_write(self.batch / "batch.json", batch)
        self.cli(
            "report", "--report", "summary", error="does not match the selected batch"
        )
