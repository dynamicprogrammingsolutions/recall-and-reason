"""Exercise the comparison command against real saved pilot measurements."""

import csv
import json
from importlib.util import find_spec
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from recallbench.runner import json_write
from recallbench.workflow import read_json
from recallbench.workflow_comparison import build_comparison

PILOT = (
    Path(__file__).resolve().parents[1]
    / "benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot"
)
LUNA = "gpt-6-luna-medium-flex"
TERRA = "gpt-6.1-terra-medium-flex"
ASTRA = "gpt-6-astra-medium-flex"


def records(path):
    with path.open(encoding="utf8") as file:
        return list(csv.DictReader(file))


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "pilot"
        shutil.copytree(
            PILOT,
            self.root,
            ignore=shutil.ignore_patterns("runs", "report", "__pycache__"),
        )
        self.plan = self.root / "plans/luna-terra.json"
        self.definition = self.root / "comparisons/luna-terra/comparison.json"
        self.profile = self.root / "reports/summary.json"
        self.scores = self.root / "evaluations" / LUNA / "results/scores.json"
        runtime = patch(
            "recallbench.workflow_runtime.connect",
            side_effect=AssertionError("Comparison must work offline"),
        )
        runtime.start()
        self.addCleanup(runtime.stop)

    def no_charts(self):
        p = read_json(self.profile)
        p["stages"]["report"]["options"]["charts"] = []
        json_write(self.profile, p)

    def build(self, **kwargs):
        return build_comparison(self.plan, self.definition, **kwargs).parent

    @unittest.skipUnless(find_spec("matplotlib"), "chart profile needs the plots extra")
    def test_public_full_plan_then_add_archived_condition(self):
        before = {
            p: p.read_bytes() for p in self.root.glob("evaluations/*/results/*.json")
        }
        command = [
            sys.executable,
            "-m",
            "recallbench.workflow",
            "report",
            "--plan",
            str(self.plan),
        ]
        output = subprocess.run(
            [*command, "--with-summary"],
            cwd=self.root.parent,
            check=True,
            capture_output=True,
            text=True,
        )
        files = json.loads(output.stdout)
        self.assertEqual(set(files["evaluations"]), {LUNA, TERRA})
        summary = Path(files["summary"]).parent
        totals = [
            r for r in records(summary / "tables.csv") if r["table"] == "Model totals"
        ]
        self.assertEqual([r["scored"] for r in totals], ["4", "4"])
        self.assertEqual([r["unscored"] for r in totals], ["1", "0"])
        self.assertEqual([r["cost_n"] for r in totals], ["4", "0"])
        plan = read_json(self.plan)
        plan["evaluations"][ASTRA] = f"../evaluations/{ASTRA}/evaluation.json"
        json_write(self.plan, plan)
        comparison = read_json(self.definition)
        comparison["runs"][ASTRA] = ["imported"]
        json_write(self.definition, comparison)
        extended = self.build(output=self.root.parent / "extended")
        new_totals = [
            r for r in records(extended / "tables.csv") if r["table"] == "Model totals"
        ]
        self.assertEqual(new_totals[:2], totals)
        self.assertEqual(
            [
                new_totals[2][k]
                for k in (
                    "selected_points",
                    "measured_pass",
                    "measured_fail",
                    "unknown",
                    "unresolved",
                    "cost_n",
                )
            ],
            ["4", "2", "1", "1", "0", "3"],
        )
        plotted = records(extended / "charts/open-formulas.csv")
        self.assertEqual(len(plotted), 12)
        self.assertEqual(sum(r["outcome"] == "Unknown" for r in plotted), 1)
        self.assertEqual(
            len(records(extended / "charts/reasoning-vs-effective.csv")), 8
        )
        points = read_json(extended / "points.json")
        unknown = next(r for r in points if r["outcome"] == "Unknown")
        self.assertEqual(unknown["evaluation"], ASTRA)
        self.assertEqual(unknown["attempt_ids"], [])
        self.assertIsNone(unknown["mean_correct_reasoning"])
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        self.assertFalse((self.root / "runs").exists())

    def test_subset_unscored_retry_and_unknown_use_distinct_denominators(self):
        self.no_charts()
        rows = read_json(self.scores)
        unscored = next(r for r in rows if r["correct"] is None)
        missing = next(r for r in rows if r["sample_id"] != unscored["sample_id"])
        json_write(self.scores, [unscored])
        comp = read_json(self.definition)
        comp.update(
            sample_ids=[missing["sample_id"], unscored["sample_id"]],
            runs={LUNA: ["luna-terra-pilot"]},
        )
        json_write(self.definition, comp)
        directory = self.build()
        r = records(directory / "tables.csv")[0]
        self.assertEqual(
            [
                r[k]
                for k in (
                    "selected_points",
                    "unscored",
                    "unknown",
                    "unresolved",
                    "measured_point_accuracy",
                    "combined_point_success",
                )
            ],
            ["2", "1", "1", "1", "", "0.0"],
        )
        self.assertEqual(
            read_json(directory / "report-inputs.json")["sample_ids"],
            comp["sample_ids"],
        )
        previous = (directory / "report.md").read_bytes()
        comp["inference"] = "automatic"
        json_write(self.definition, comp)
        with self.assertRaisesRegex(ValueError, "inference policy"):
            self.build()
        self.assertEqual((directory / "report.md").read_bytes(), previous)

    def test_independent_run_selection_pool_and_custom_profile(self):
        self.no_charts()
        rows = read_json(self.scores)
        old = next(r for r in rows if r["correct"] is False)
        new = {
            **old,
            "id": "independent-answer",
            "invocation": "another",
            "correct": True,
        }
        json_write(self.scores, [*rows, new])
        comp = read_json(self.definition)
        comp.update(
            sample_ids=[old["sample_id"]], runs={LUNA: ["luna-terra-pilot", "another"]}
        )
        json_write(self.definition, comp)
        with self.assertRaisesRegex(ValueError, "overlap"):
            self.build()
        comp["overlap"] = "pool-attempts"
        json_write(self.definition, comp)
        point = read_json(self.build() / "points.json")[0]
        self.assertEqual(
            [point[k] for k in ("outcome", "correct", "scored")], ["Unresolved", 1, 2]
        )
        self.assertEqual(len(point["active_score_ids"]), 2)
        comp["runs"][LUNA] = ["another"]
        comp["profile"] = "local-profile.json"
        json_write(self.definition, comp)
        custom = self.definition.parent / "custom.py"
        custom.write_text(
            "def report(ctx, *, prefix):\n    name=next(iter(ctx.models))\n    (ctx.workspace/'report.md').write_text(prefix + ':' + name + ':' + str(len(ctx.models[name].active_scores)))\n"
        )
        json_write(
            self.definition.parent / "local-profile.json",
            {
                "version": 1,
                "stages": {
                    "report": {
                        "use": "custom.py:report",
                        "options": {"prefix": "selected"},
                    }
                },
            },
        )
        out = self.build()
        self.assertEqual((out / "report.md").read_text(), f"selected:{LUNA}:1")
        self.assertFalse((out / "tables.csv").exists())
        new["supersedes"] = old["id"]
        json_write(self.scores, [*rows, new])
        comp["runs"][LUNA] = ["luna-terra-pilot", "another"]
        comp.pop("profile")
        comp.pop("overlap")
        json_write(self.definition, comp)
        r = records(self.build() / "tables.csv")[0]
        self.assertEqual(
            [r[k] for k in ("correct", "scored", "cost_attempts")], ["1", "1", "2"]
        )

    def test_shared_results_do_not_leak_between_equal_conditions(self):
        self.no_charts()
        plan = read_json(self.plan)
        key = "repeat-luna"
        path = self.root / "evaluations" / key
        shutil.copytree(
            self.scores.parent.parent, path, ignore=shutil.ignore_patterns("results")
        )
        evaluation = read_json(path / "evaluation.json")
        evaluation["id"] = key
        json_write(path / "evaluation.json", evaluation)
        plan["evaluations"][key] = f"../evaluations/{key}/evaluation.json"
        json_write(self.plan, plan)
        comp = read_json(self.definition)
        comp.update(runs={LUNA: ["luna-terra-pilot"], key: None})
        json_write(self.definition, comp)
        rows = records(self.build(results_dir=self.scores.parent) / "tables.csv")
        self.assertEqual(
            [r["scored"] for r in rows if r["table"] == "Model totals"], ["4", "0"]
        )
