"""Verify the portable cutoff study at the public plan, execution and report boundaries."""

import csv
import io
import json
import shutil
import subprocess
import sys
import unittest
from collections import Counter
from contextlib import nullcontext
from decimal import Decimal
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from test_workflow_measurements import reply, valid_wrong_answer

from gridbench.workflow import read_csv
from recallbench.runner import json_write
from recallbench.workflow import digest, read_json
from recallbench.workflow_execute import execute_plan
from recallbench.workflow_generation import GenerationWorkflow
from recallbench.workflow_plan import inspect_plan
from recallbench.workflow_results import score_digest
from recallbench.workflow_runtime import SCORE_FIELDS

STUDY = (
    Path(__file__).resolve().parents[1]
    / "benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff"
)
TERRA = "gpt-5.6-terra-medium"
EXPECTED = {
    "gpt-6-luna": (62, 19, 62, "0.042609"),
    "gpt-5.6-luna": (44, 22, 44, "0.102613"),
    "gpt-5.6-terra": (67, 26, 65, "2.542778"),
    "gpt-6.1-terra": (57, 27, 57, "0.283376"),
}


def copy_cutoff_snapshot(destination: Path) -> None:
    """Use the published run IDs even after a contributor appends new attempts."""
    shutil.copytree(
        STUDY,
        destination,
        ignore=shutil.ignore_patterns(
            "runs",
            "report",
            "*.env",
            "scores.json",
            "conditions.json",
            ".plugin_cache",
            "__pycache__",
        ),
    )
    archive = read_json(STUDY / "executions/extended.json")
    for key, runs in archive["runs"].items():
        relative = Path("evaluations") / key / "results"
        source = STUDY / relative
        scores = [
            row
            for row in read_json(source / "scores.json")
            if row["invocation"] in runs
        ]
        # Preserve the original records and check the archive checksum before
        # running any simulation against the isolated copy.
        expected = archive["views"]["all"][key]["observations_sha256"]
        if score_digest(sorted(scores, key=lambda row: row["id"])) != expected:
            raise AssertionError(f"Changed archive observations for {key}")
        json_write(destination / relative / "scores.json", scores)
        shutil.copyfile(
            source / "conditions.json", destination / relative / "conditions.json"
        )


class HistoricalCutoffTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "study"
        copy_cutoff_snapshot(self.root)
        self.plan = self.root / "plans/cutoff.json"
        self.execution = self.root / "executions/historical.json"
        self.comparison = self.root / "comparisons/cutoff/comparison.json"

    def cli(self, op, *args, error=None) -> dict:
        run = subprocess.run(
            [
                sys.executable,
                "-m",
                "recallbench.workflow",
                op,
                "--plan",
                self.plan,
                *args,
            ],
            cwd=self.base,
            capture_output=True,
            text=True,
        )
        if error:
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(error, run.stderr)
            return {}
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def results(self, key):
        return self.root / "evaluations" / key / "results"

    def test_execution_snapshot_matches_all_scheduled_prompts_and_usage(self):
        self.assertFalse((self.root / "runs").exists())
        info = self.cli(
            "inspect", "--execution", self.execution, "--comparison", self.comparison
        )
        archive = read_json(self.execution)
        self.assertEqual(archive["runs"], read_json(self.comparison)["runs"])
        self.assertEqual(
            archive["coverage"],
            {
                "verified_renderings": 77,
                "journal_verified": 230,
                "observations": 230,
                "original_band_rows": 52,
                "correct": 94,
                "incorrect": 134,
                "unscored": 2,
                "unmatched": 0,
                "excluded_ordered": 32,
            },
        )
        samples = {
            x["id"]: x
            for x in read_json(self.root / "generation/freeze/samples.lock.json")
        }
        self.assertEqual(len(samples), 77)
        self.assertEqual(
            {s["presentation"] for s in samples.values()}, {"shuffled-compact-js"}
        )
        self.assertEqual(len(archive["sources"]), 20)
        sources = {
            (r["evaluation"], r["invocation"]): r["selected"]
            for r in archive["sources"]
        }
        counts = Counter()
        for key, entry in info["evaluations"].items():
            target, correct, scored, cost = EXPECTED[entry["conditions"]["model"]]
            self.assertEqual(
                (entry["target_measurements"], entry["skipped_measurements"]),
                (target, 77 - target),
            )
            invalid = sum(
                r["status"] == "invalid_format"
                for r in read_json(self.results(key) / "scores.json")
            )
            self.assertEqual(
                len(entry["missing_measurements"]), target - scored + invalid
            )
            path = self.results(key) / "scores.json"
            self.assertEqual(
                digest(path.read_bytes()), archive["exports"][key]["scores_sha256"]
            )
            scores = read_json(path)
            self.assertEqual(len(scores), target)
            self.assertEqual(
                {x["sample_id"] for x in scores},
                samples.keys() - entry["point_results"].keys(),
            )
            self.assertTrue(
                all(
                    x["basis"] == "unclassified" and x["outcome"] is None
                    for x in entry["point_results"].values()
                )
            )
            self.assertEqual(sum(r["correct"] is True for r in scores), correct)
            self.assertEqual(
                sum(r["estimated_cost_usd"] is not None for r in scores), scored
            )
            total = sum(Decimal(r["estimated_cost_usd"] or 0) for r in scores)
            self.assertEqual(f"{total:.6f}", cost)
            for row in scores:
                self.assertFalse(
                    set(row)
                    - set(SCORE_FIELDS)
                    - {
                        "source_score_id",
                        "evaluation",
                        "condition_revision",
                        "measurement_revision",
                        "presentation",
                        "answer_sha256",
                    }
                )
                sample = samples[row["sample_id"]]
                self.assertEqual(
                    row["prompt_sha256"], digest(sample["prompt"].encode())
                )
                self.assertEqual(row["answer_sha256"], score_digest(sample["answer"]))
                self.assertEqual(
                    row["source_score_id"], f"{row['model']}/medium/{sample['id']}"
                )
                self.assertIsNone(row["observed_effort"])
                self.assertGreater(row["started_at_unix"], 0)
                self.assertEqual(
                    (row["auth_mode"], row["service_tier"]),
                    ("chatgpt", "default")
                    if row["correct"] is not None
                    else (None, None),
                )
                counts[key, row["invocation"]] += 1
        self.assertEqual(counts, sources)

    def test_regenerate_with_node_and_backfill_all_frozen_memberships(self):
        dest = self.root / "generation/freeze"
        shutil.rmtree(dest)
        GenerationWorkflow.load(self.plan).prepare()
        for name in (
            "samples.lock.json",
            "metrics.json",
            "groups.json",
            "stage-analyze.json",
        ):
            self.assertEqual(
                (dest / name).read_bytes(),
                (STUDY / "generation/freeze" / name).read_bytes(),
            )

    def table_profile(self):
        profile = read_json(self.root / "reports/summary.json")
        options = profile["stages"]["report"]["options"]
        options["charts"] = []
        options.pop("efficiency")
        path = self.base / "tables.json"
        json_write(path, profile)
        return path

    def test_retry_invalid_and_cancelled_requests_and_preserve_pinned_history(self):
        before = read_json(self.results(TERRA) / "scores.json")
        gaps = {x["sample_id"] for x in before if x["correct"] is None}
        self.assertEqual(len(gaps), 2)
        info = inspect_plan(self.plan)
        samples = {
            s["id"]: s
            for s in read_json(self.root / "generation/freeze/samples.lock.json")
        }
        expected = {
            samples[x["sample_id"]]["prompt"]
            for e in info["evaluations"].values()
            for x in e["missing_measurements"]
        }
        invoke = Mock(
            side_effect=lambda prompt, **kw: reply(valid_wrong_answer(prompt))
        )
        with (
            patch(
                "recallbench.workflow_runtime.connect",
                return_value=nullcontext(SimpleNamespace(run=invoke)),
            ),
            patch("recallbench.runner.RequestStartLimiter.wait"),
        ):
            result = execute_plan(self.plan, remaining=True)
            self.assertTrue(
                all(
                    not e["missing_measurements"]
                    for e in self.cli("inspect")["evaluations"].values()
                )
            )
            self.assertEqual(
                [
                    k
                    for k, e in result["evaluations"].items()
                    if e["stages"][0]["result"]["submitted"]
                ],
                list(info["evaluations"]),
            )
            execute_plan(self.plan, remaining=True)
        self.assertEqual(invoke.call_count, 27)
        self.assertEqual({c.args[0] for c in invoke.call_args_list}, expected)
        for call in invoke.call_args_list:
            self.assertEqual(call.kwargs["overrides"]["reasoning_effort"], "medium")
            self.assertEqual(call.kwargs["agent_id"], "codex-reason")
            self.assertIn(call.kwargs["overrides"]["model"], EXPECTED)
        self.assertEqual(
            read_json(self.results(TERRA) / "scores.json")[: len(before)], before
        )
        profile = self.table_profile()
        for selection, count in [
            (self.comparison, 65),
            (self.root / "comparisons/current/comparison.json", 67),
        ]:
            out = self.cli("report", "--comparison", selection, "--profile", profile)
            path = Path(out["summary"])
            terra = next(
                r
                for r in read_csv(path.parent / "tables.csv")
                if r["evaluation"] == TERRA
            )
            self.assertEqual(int(terra["scored"]), count)
            self.assertEqual(
                "The original sweep stopped" in path.read_text(), count == 65
            )

    def test_fresh_results_follow_the_original_schedule_without_archived_invocations(
        self,
    ):
        fresh = self.base / "fresh/{evaluation}"
        invoke = Mock(
            side_effect=lambda prompt, **kw: reply(valid_wrong_answer(prompt))
        )
        with (
            patch(
                "recallbench.workflow_runtime.connect",
                return_value=nullcontext(SimpleNamespace(run=invoke)),
            ),
            patch("recallbench.runner.RequestStartLimiter.wait"),
        ):
            for selected in ([TERRA], ()):
                execute_plan(
                    self.plan,
                    results_dir=fresh,
                    evaluation_ids=selected,
                    remaining=True,
                )
            execute_plan(self.plan, results_dir=fresh, remaining=True)
            self.assertTrue(
                all(
                    not e["missing_measurements"]
                    for e in self.cli("inspect", "--results-dir", fresh)[
                        "evaluations"
                    ].values()
                )
            )
        expected = Counter(
            (row["model"], row["prompt_sha256"])
            for key in read_json(self.execution)["runs"]
            for row in read_json(self.results(key) / "scores.json")
        )
        self.assertEqual(
            Counter(
                (c.kwargs["overrides"]["model"], digest(c.args[0].encode()))
                for c in invoke.call_args_list
            ),
            expected,
        )
        report = self.cli(
            "report",
            "--results-dir",
            fresh,
            "--comparison",
            self.root / "comparisons/current/comparison.json",
            "--profile",
            self.table_profile(),
        )
        directory = Path(report["summary"]).parent
        self.assertEqual(
            sum(int(r["scored"]) for r in read_csv(directory / "tables.csv")), 230
        )
        self.assertNotIn(
            "In the 108–141 band GPT-5.6 Luna", Path(report["summary"]).read_text()
        )
        self.cli(
            "report",
            "--results-dir",
            fresh,
            "--comparison",
            self.comparison,
            "--profile",
            self.table_profile(),
            error="no compatible score rows",
        )

    def test_public_report_reconstructs_original_52_band_rows_by_checksum(self):
        output = self.cli(
            "report", "--comparison", self.comparison, "--profile", self.table_profile()
        )
        series = read_csv(Path(output["summary"]).parent / "workload-bands.csv")
        # Reconstruct the historical CSV format using only the public plan export.
        original = io.StringIO()
        writer = csv.writer(original, lineterminator="\r\n")
        writer.writerow(
            [
                "model",
                "operations_from",
                "operations_through",
                "attempted",
                "correct",
                "incorrect",
                "unscored",
            ]
        )
        for model in EXPECTED:
            for row in series:
                if row["model"] == model and row["metric"] == "work_listed":
                    writer.writerow(
                        [
                            model,
                            row["low"],
                            row["high"],
                            row["attempts"],
                            row["correct"],
                            int(row["scored"])
                            - int(row["correct"])
                            + int(row["invalid_format"]),
                            int(row["unscored"]) - int(row["invalid_format"]),
                        ]
                    )
        self.assertEqual(
            digest(original.getvalue().encode()),
            read_json(self.execution)["original_bands_sha256"],
        )

    def test_pinned_definition_accepts_only_the_condition_path_conversion(self):
        args = ["--comparison", self.comparison, "--profile", self.table_profile()]
        self.cli("report", *args)
        path = self.results(TERRA).parent / "evaluation.json"
        definition = read_json(path)
        definition["execution"]["concurrency"] += 1
        json_write(path, definition)
        self.cli("report", *args, error="changed historical evidence")

    def test_pinned_report_rejects_changed_archive_without_replacing_previous_output(
        self,
    ):
        args = ["--comparison", self.comparison, "--profile", self.table_profile()]
        report = Path(self.cli("report", *args)["summary"])
        previous = report.read_bytes()
        path = self.results(TERRA) / "scores.json"
        rows = read_json(path)
        rows[0]["correct"] = not rows[0]["correct"]
        json_write(path, rows)
        self.cli("report", *args, error="changed historical evidence")
        self.assertEqual(report.read_bytes(), previous)
        self.assertFalse(any(self.root.rglob("requests.jsonl")))

    @unittest.skipUnless(find_spec("matplotlib"), "requires the plots extra")
    def test_rebuild_standalones_and_summary_outside_git(self):
        out = self.cli("report", "--with-summary", "--output", "preview")
        self.assertEqual(len(out["evaluations"]), 4)
        report = Path(out["summary"]).parent
        self.assertFalse((self.root / "runs").exists())
        for key, md in out["evaluations"].items():
            target = Path(md).parent
            # The reference tables predate the format correction. Recalculate
            # only outcome-derived columns from the immutable archived attempts.
            from statistics import mean

            expected = read_csv(
                STUDY / "evaluations" / key / "results/report/tables.csv"
            )
            archived = read_json(self.results(key) / "scores.json")
            for row in expected:
                members = set(row["sample_ids"].split())
                attempts = [r for r in archived if r["sample_id"] in members]
                valid = [
                    r
                    for r in attempts
                    if r["correct"] is not None and r["status"] != "invalid_format"
                ]
                tokens = [
                    float(r["reasoning_tokens"])
                    for r in valid
                    if r["reasoning_tokens"] is not None
                ]
                correct = sum(r["correct"] is True for r in valid)
                row.update(
                    correct=str(correct),
                    scored=str(len(valid)),
                    unscored=str(len(attempts) - len(valid)),
                    invalid_format=str(
                        sum(r["status"] == "invalid_format" for r in attempts)
                    ),
                    accuracy=str(correct / len(valid)) if valid else "",
                    reasoning_n=str(len(tokens)),
                    mean_reasoning=str(mean(tokens)) if tokens else "",
                    unresolved_points=str(
                        sum(
                            not any(r["sample_id"] == k for r in valid) for k in members
                        )
                    ),
                )
            self.assertEqual(read_csv(target / "tables.csv"), expected)
            self.assertNotIn("+ 1 rows", Path(md).read_text())
            self.assertEqual(len(list((target / "charts").glob("*.png"))), 6)
        self.assertEqual(
            Counter(x["outcome"] for x in read_json(report / "points.json")),
            {"Pass": 94, "Fail": 109, "Unscheduled": 78, "Unresolved": 27},
        )
        bands = read_csv(report / "workload-bands.csv")
        self.assertEqual(
            Counter(x["metric"] for x in bands),
            {"work_listed": 52, "work_sensitive": 56},
        )
        self.assertEqual(
            [
                (x["correct"], x["scored"])
                for x in bands
                if x["model"] == "gpt-5.6-luna" and x["low"] == "108"
            ],
            [("4", "6"), ("0", "6")],
        )
        chart_dir = report / "charts"
        self.assertEqual(len(read_csv(chart_dir / "historical-liveness.csv")), 230)
        self.assertEqual(len(read_csv(chart_dir / "reasoning-vs-effective.csv")), 94)
        self.assertEqual(len(read_csv(chart_dir / "accuracy-and-efficiency.csv")), 56)
        repeated = self.cli("report", "--with-summary", "--output", "preview-again")
        repeated_dir = Path(repeated["summary"]).parent
        for source in [
            *chart_dir.glob("*.csv"),
            report / "transitions.csv",
            report / "workload-bands.csv",
            report / "tables.csv",
        ]:
            self.assertEqual(
                read_csv(source),
                read_csv(repeated_dir / source.relative_to(report)),
            )
        self.assertEqual(len(read_json(report / "chart-metadata.json")), 15)
        for item in read_json(report / "chart-metadata.json"):
            self.assertTrue((report / item["source"]).is_file())
            self.assertEqual(set(item["populations"]), set(EXPECTED))
        self.assertTrue(
            (report / "report.md").read_text().startswith("# Shuffled JavaScript")
        )
