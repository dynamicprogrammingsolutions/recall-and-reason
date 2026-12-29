"""Exercise the published CLI with frozen prompts, measured scores and real chart output."""

import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote

from recallbench.runner import json_write
from recallbench.workflow import read_json
from recallbench.workflow_report import build_reports

PILOT = (
    Path(__file__).resolve().parents[1]
    / "benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot"
)
LUNA = "gpt-6-luna-medium"
TERRA = "gpt-6.1-terra-medium"


def csv_rows(path):
    with path.open(encoding="utf8") as stream:
        return list(csv.DictReader(stream))


class ReportCSVTests(unittest.TestCase):
    def test_csv_fingerprints_survive_git_text_normalization(self):
        from gridbench.workflow_report import csv_write

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "table.csv"
            csv_write(path, [{"label": "α\nβ", "value": 2}])
            recorded = path.read_bytes()
            self.assertNotIn(b"\r", recorded)
            subprocess.run(
                ["git", "init", "-q"], cwd=tmp, check=True, capture_output=True
            )
            subprocess.run(
                ["git", "-c", "core.autocrlf=input", "add", "table.csv"],
                cwd=tmp,
                check=True,
                capture_output=True,
            )
            saved = subprocess.check_output(["git", "show", ":table.csv"], cwd=tmp)
            self.assertEqual(saved, recorded)
            with path.open(encoding="utf8", newline="") as stream:
                self.assertEqual(
                    list(csv.DictReader(stream)), [{"label": "α\nβ", "value": "2"}]
                )


class ModelReportsTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / "experiment"
        shutil.copytree(
            PILOT,
            self.root,
            ignore=shutil.ignore_patterns(
                "runs", ".plugin_cache", "report", "__pycache__"
            ),
        )
        self.plan = self.root / "plans/luna-terra.json"
        self.results = self.root / "evaluations" / LUNA / "results"
        self.no_runtime = patch(
            "recallbench.workflow_runtime.connect",
            side_effect=AssertionError("Offline report called the model"),
        )
        self.no_runtime.start()
        self.addCleanup(self.no_runtime.stop)

    @unittest.skipUnless(
        find_spec("matplotlib"), "rendering chart profiles needs the plots extra"
    )
    def test_published_reports_group_counts_charts_and_copied_profile(self):
        before = {
            p: p.read_bytes() for p in self.root.glob("evaluations/*/results/*.json")
        }
        process = subprocess.run(
            [
                sys.executable,
                "-m",
                "recallbench.workflow",
                "report",
                "--plan",
                str(self.plan),
            ],
            capture_output=True,
            text=True,
            check=True,
            cwd=self.root.parent,
        )
        reports = json.loads(process.stdout)
        self.assertEqual(set(reports), {LUNA, TERRA})
        path = Path(reports[LUNA])
        text = path.read_text()
        self.assertIn("3/4 correct measured answers", text)
        for dest in re.findall(r"\]\(([^)]+)\)", text):
            self.assertTrue((path.parent / unquote(dest)).is_file(), dest)
        totals = csv_rows(path.parent / "tables.csv")
        overall = next(r for r in totals if r["label"] == "Overall")
        self.assertEqual(
            [
                overall[k]
                for k in (
                    "points",
                    "correct",
                    "scored",
                    "unscored",
                    "cost_attempts",
                    "cost_n",
                )
            ],
            ["4", "3", "4", "1", "5", "4"],
        )
        self.assertAlmostEqual(float(overall["estimated_cost_usd"]), 0.0038343125)
        self.assertEqual(
            [
                int(r["points"])
                for r in totals
                if r["table"] == "Effective bands by direction"
                and r["label"] == "Overall"
            ],
            [2, 2],
        )
        self.assertEqual(
            len(csv_rows(path.parent / "charts/reasoning-vs-effective.csv")), 3
        )
        depth = csv_rows(path.parent / "charts/dependency-depth.csv")
        self.assertEqual(len(depth), 4)
        self.assertEqual(len({r["sample_id"] for r in depth}), 3)
        self.assertTrue(
            (path.parent / "charts/open-formulas.png")
            .read_bytes()
            .startswith(b"\x89PNG")
        )
        terra = csv_rows(Path(reports[TERRA]).parent / "tables.csv")
        self.assertTrue(
            all(r["estimated_cost_usd"] == "" and r["cost_n"] == "0" for r in terra)
        )
        profile_path = self.root.parent / "custom.json"
        profile = read_json(self.root / "reports/measured-accuracy.json")
        opts = profile["stages"]["report"]["options"]
        opts["fields"]["accuracy"] = "Observed correct/scored"
        opts["tables"][0]["title"] = "My bands"
        json_write(profile_path, profile)
        alternate = build_reports(
            self.plan,
            evaluations=[LUNA],
            profile=profile_path,
            output=self.root.parent / "alternative",
        )
        alt = Path(alternate[LUNA])
        self.assertIn("| Overall | 3/4 (75%) |", alt.read_text())
        self.assertIn("Observed correct/scored", alt.read_text())
        self.assertNotIn("L/T/S", alt.read_text())
        self.assertFalse((alt.parent / "charts").exists())
        self.assertEqual(text, path.read_text())
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        self.assertFalse((self.root / "runs").exists())

    @unittest.skipUnless(
        find_spec("matplotlib"), "rendering chart profiles needs the plots extra"
    )
    def test_empty_model_keeps_the_cohort_without_inventing_chart_points(self):
        sol = "gpt-6-sol-medium"
        output = self.root.parent / "preview"
        paths = build_reports(
            self.root / "plans/gpt-coverage.json", evaluations=[sol], output=output
        )
        report = Path(paths[sol])
        charts = {
            item["chart"]: item
            for item in read_json(report.parent / "chart-metadata.json")
        }
        for name in ("accuracy", "reasoning-vs-effective"):
            with self.subTest(chart=name):
                self.assertEqual(charts[name]["missing_points"], 4)
                self.assertEqual(charts[name]["x_scale"], "log")
                self.assertEqual(
                    csv_rows(report.parent / "charts" / charts[name]["source"]), []
                )
                self.assertTrue((report.parent / f"charts/{name}.png").is_file())
        structure = csv_rows(report.parent / "charts/open-formulas.csv")
        self.assertEqual(len(structure), 4)
        self.assertEqual({row["outcome"] for row in structure}, {"Unresolved"})
        self.assertTrue(all(not row["accuracy"] for row in structure))
        self.assertFalse(
            (self.root / "evaluations" / sol / "results/scores.json").exists()
        )

    def test_replacements_retries_missing_points_and_input_protection(self):
        # Use a table-only profile for this data-boundary check.
        profile_path = self.root / "reports/per-model.json"
        profile = read_json(profile_path)
        profile["stages"]["report"]["options"]["charts"] = []
        json_write(profile_path, profile)
        scores_path = self.results / "scores.json"
        rows = read_json(scores_path)
        old = next(r for r in rows if r["correct"] is False)
        missing = next(r["sample_id"] for r in rows if r["correct"] is True)
        rows = [r for r in rows if r["sample_id"] != missing]
        replacement = {
            **old,
            "id": "fresh-observation",
            "invocation": "replacement",
            "correct": True,
            "supersedes": old["id"],
            "reasoning_tokens": 0,
            "estimated_cost_usd": "0",
        }
        json_write(scores_path, [*rows, replacement])
        path = Path(build_reports(self.plan, evaluations=[LUNA])[LUNA])
        overall = next(
            r for r in csv_rows(path.parent / "tables.csv") if r["label"] == "Overall"
        )
        self.assertEqual(
            [
                overall[k]
                for k in (
                    "points",
                    "correct",
                    "scored",
                    "unresolved_points",
                    "cost_attempts",
                )
            ],
            ["4", "3", "3", "1", str(len(rows) + 1)],
        )
        old_report = build_reports(
            self.plan,
            evaluations=[LUNA],
            invocations=["luna-terra-pilot"],
            output=self.root.parent / "original",
        )
        self.assertIn(
            "2/3 correct measured answers", Path(old_report[LUNA]).read_text()
        )
        with self.assertRaisesRegex(ValueError, "contains a source"):
            build_reports(
                self.plan, evaluations=[LUNA], output=self.root / "evaluations"
            )
        previous = path.read_bytes()
        metrics = self.root / "generation/freeze/metrics.json"
        metrics.write_text(metrics.read_text() + "\n")
        with self.assertRaisesRegex(ValueError, "Analysis differs"):
            build_reports(self.plan, evaluations=[LUNA])
        self.assertEqual(previous, path.read_bytes())

    def test_no_observations_leave_measured_accuracy_unavailable(self):
        profile = self.root / "reports/measured-accuracy.json"
        empty = self.root.parent / "empty"
        files = build_reports(
            self.plan,
            profile=profile,
            results_dir=empty,
            output=self.root.parent / "preview",
        )
        text = Path(files[LUNA]).read_text()
        self.assertIn("| Overall | — |", text)
        rows = csv_rows(Path(files[LUNA]).parent / "tables.csv")
        self.assertEqual(
            (rows[-1]["scored"], rows[-1]["unresolved_points"]), ("0", "4")
        )
        self.assertFalse(empty.exists())

    def test_custom_report_callable_relative_to_copied_profile(self):
        profile = self.root.parent / "profile.json"
        module = self.root.parent / "reporter.py"
        module.write_text(
            "def write(ctx, *, title):\n    (ctx.workspace/'report.md').write_text(title + ' ' + str(len(ctx.active_scores)))\n"
        )
        json_write(
            profile,
            {
                "version": 1,
                "stages": {
                    "report": {
                        "use": "reporter.py:write",
                        "options": {"title": "Custom report"},
                    }
                },
            },
        )
        path = Path(
            build_reports(
                self.plan,
                evaluations=[LUNA],
                profile=profile,
                output=self.root.parent / "custom",
            )[LUNA]
        )
        self.assertEqual(path.read_text(), "Custom report 5")
        self.assertEqual(
            read_json(path.parent / "report-inputs.json")["report_stage"][
                "implementation"
            ],
            "reporter.py:write",
        )
