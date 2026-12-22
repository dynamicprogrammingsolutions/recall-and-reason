"""Exercise the balanced plans through production scheduling, scoring and CLI reporting."""

import json
import shutil
import subprocess
import sys
import unittest
from collections import Counter
from contextlib import nullcontext
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from test_historical_cutoff import STUDY
from test_workflow_measurements import reply

from gridbench.workflow import read_csv
from recallbench.runner import json_write
from recallbench.workflow import digest, read_json
from recallbench.workflow_comparison import build_comparison
from recallbench.workflow_execute import execute_plan
from recallbench.workflow_generation import GenerationWorkflow
from recallbench.workflow_plan import inspect_plan
from recallbench.workflow_report import build_reports


class CombinedCutoffTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "study"

        def exclude(directory, names):
            skipped = {"runs", "report", "__pycache__"}
            if Path(directory).name == "results":
                skipped.add("reports")
            return skipped.intersection(names)

        shutil.copytree(STUDY, self.root, ignore=exclude)
        self.plan = self.root / "plans/combined.json"
        self.medium = self.root / "plans/medium.json"
        self.full = self.root / "plans/full-coverage.json"
        self.samples = {
            x["id"]: x
            for x in read_json(self.root / "generation/extended/samples.lock.json")
        }
        self.groups = {
            g["id"]: g["sample_ids"]
            for d in read_json(self.root / "generation/extended/groups.json")[
                "dimensions"
            ]
            if d["id"] == "cohort"
            for g in d["groups"]
        }
        self.invocations = []

        def answer(prompt, *, agent_id, overrides, **kwargs):
            self.invocations.append(
                (
                    overrides["model"],
                    overrides["reasoning_effort"],
                    agent_id,
                    digest(prompt.encode()),
                )
            )
            if agent_id == "glm-zai":
                self.assertEqual(overrides["request_options__reasoning_effort"], "high")
            self.assertTrue(overrides["disable_all_tools"])
            self.assertFalse(overrides["enable_web_search"])
            result = reply(
                "0", tier="flex" if agent_id == "api-flex-reason" else "default"
            )
            if agent_id == "codex-reason":
                result.final_messages[0]["metadata"]["usage_effective_auth_mode"] = (
                    "chatgpt"
                )
            return result

        for mock in [
            patch(
                "recallbench.workflow_runtime.connect",
                return_value=nullcontext(SimpleNamespace(run=answer)),
            ),
            patch("recallbench.runner.RequestStartLimiter.wait"),
        ]:
            mock.start()
            self.addCleanup(mock.stop)

    def cli(self, plan, *args):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "recallbench.workflow",
                "report",
                "--plan",
                plan,
                *args,
            ],
            cwd=self.base,
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(result.stdout)

    def without_plots(self):
        for path in (self.root / "reports").glob("extended-*.json"):
            profile = read_json(path)
            profile["stages"]["report"]["options"]["charts"] = []
            json_write(path, profile)

    def test_union_matches_both_revisions_and_recreates_five_per_band(self):
        dest = self.root / "generation/extended"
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
                (STUDY / "generation/extended" / name).read_bytes(),
            )
        self.assertEqual(
            list(self.samples.values())[:77],
            read_json(self.root / "generation/freeze/samples.lock.json"),
        )
        self.assertEqual(len(self.samples), 80)
        self.assertEqual(
            set(self.groups["matched"]),
            set(self.groups["sol"])
            & set(self.groups["balanced"])
            & set(self.groups["cutoff"]),
        )
        self.assertEqual(len(self.groups["matched"]), 37)
        self.assertEqual(
            len(set(self.groups["balanced"]) - set(self.groups["cutoff"])), 3
        )
        dimensions = read_json(dest / "groups.json")["dimensions"]
        bands = next(d["groups"] for d in dimensions if d["id"] == "effective-work")
        self.assertEqual(
            [len(set(b["sample_ids"]) & set(self.groups["balanced"])) for b in bands],
            [5] * 8,
        )

    def test_scope_and_conditions_are_shared_by_inspection_execution_and_reports(self):
        self.without_plots()
        for name, group, conditions, scored, unscored in [
            ("combined", "balanced", 16, 533, 1),
            ("medium", "balanced", 14, 496, 1),
            ("full-coverage", "all", 15, 800, 2),
            ("balanced-medium", "balanced", 7, 280, 0),
            ("sol-extension", "sol", 4, 292, 0),
        ]:
            plan = self.root / f"plans/{name}.json"
            comparison = self.root / f"comparisons/{name}/comparison.json"
            info = inspect_plan(plan, comparison_path=comparison)
            members = self.groups[group]
            self.assertEqual(info["experiment"]["sample_ids"], members)
            self.assertEqual(info["comparison"]["sample_ids"], members)
            self.assertEqual(len(info["evaluations"]), conditions)
            self.assertEqual(
                len({e["conditions"]["model"] for e in info["evaluations"].values()}),
                {"combined": 15, "full-coverage": 14, "sol-extension": 3}.get(
                    name, conditions
                ),
            )
            self.assertEqual(
                sum(
                    len(e["missing_measurements"]) for e in info["evaluations"].values()
                ),
                len(members) * conditions - scored,
            )
            for entry in info["evaluations"].values():
                self.assertEqual(entry["target_measurements"], len(members))
                self.assertEqual(entry["skipped_measurements"], 0)
                if name == "medium":
                    self.assertEqual(
                        entry["runtime"]["overrides"]["reasoning_effort"], "medium"
                    )
                    self.assertNotIn("expected_auth_mode", entry["execution"])
                    self.assertNotIn("expected_service_tier", entry["execution"])
            result = self.cli(plan, "--with-summary")
            self.assertEqual(len(result["evaluations"]), conditions)
            for path in result["evaluations"].values():
                directory = Path(path).parent
                self.assertEqual(directory.name, name)
                self.assertEqual(
                    read_json(directory / "report-inputs.json")["sample_ids"], members
                )
                self.assertNotIn("0/0", Path(path).read_text())
            summary = Path(result["summary"]).parent
            totals = read_csv(summary / "tables.csv")
            self.assertEqual(sum(int(x["scored"]) for x in totals), scored)
            self.assertEqual(sum(int(x["unscored"]) for x in totals), unscored)
            self.assertEqual(
                len(read_json(summary / "points.json")), conditions * len(members)
            )
            self.assertEqual(
                {x["sample_id"] for x in read_json(summary / "points.json")},
                set(members),
            )
            self.assertEqual(
                (summary / "report.md").read_text().count(" · report]"), conditions
            )
        self.assertFalse(self.invocations)

    def test_fresh_commands_submit_every_condition_on_exactly_the_balanced_prompts(
        self,
    ):
        self.without_plots()
        for plan, count in [(self.plan, 640), (self.medium, 560)]:
            fresh = self.base / plan.stem / "{evaluation}"
            info = inspect_plan(plan, results_dir=fresh)
            expected = Counter(
                (
                    e["conditions"]["model"],
                    e["conditions"]["effort"],
                    e["runtime"]["agent"],
                    self.samples[k]["prompt_sha256"],
                )
                for e in info["evaluations"].values()
                for k in self.groups["balanced"]
            )
            first = list(info["evaluations"])[0]
            execute_plan(
                plan, remaining=True, results_dir=fresh, evaluation_ids=[first]
            )
            self.assertEqual(len(self.invocations), 40)
            execute_plan(plan, remaining=True, results_dir=fresh)
            self.assertTrue(
                all(
                    not e["missing_measurements"]
                    for e in inspect_plan(plan, results_dir=fresh)[
                        "evaluations"
                    ].values()
                )
            )
            execute_plan(plan, remaining=True, results_dir=fresh)
            self.assertEqual(len(self.invocations), count)
            self.assertEqual(Counter(self.invocations), expected)
            output = self.cli(
                plan,
                "--results-dir",
                fresh,
                "--with-summary",
                "--output",
                self.base / "fresh-reports" / plan.stem,
            )
            totals = read_csv(Path(output["summary"]).parent / "tables.csv")
            self.assertEqual(sum(int(r["scored"]) for r in totals), count)
            self.assertTrue(all(int(r["scored"]) == 40 for r in totals))
            self.invocations.clear()

    def test_add_and_finish_one_evaluation_then_refresh_the_whole_panel(self):
        self.without_plots()
        key = "glm-5.4-high"
        info = inspect_plan(self.plan)
        entry = info["evaluations"][key]
        self.assertEqual(entry["conditions"], {"model": "glm-5.4", "effort": "high"})
        self.assertEqual(entry["runtime"]["agent"], "glm-zai")
        self.assertEqual(
            Path(entry["runtime"]["crystal"]), self.root / "crystal-zai.json"
        )
        self.assertEqual(len(entry["missing_measurements"]), 40)
        self.assertNotIn(key, inspect_plan(self.medium)["evaluations"])
        self.assertNotIn(key, inspect_plan(self.full)["evaluations"])
        case = self.root / "evaluations" / key
        self.assertFalse((case / "results/scores.json").exists())
        execute_plan(self.plan, remaining=True, evaluation_ids=[key])
        self.assertEqual(
            Counter(self.invocations),
            Counter(
                ("glm-5.4", "high", "glm-zai", self.samples[i]["prompt_sha256"])
                for i in self.groups["balanced"]
            ),
        )
        self.assertEqual(len(read_json(case / "results/scores.json")), 40)
        self.invocations.clear()
        execute_plan(self.plan, remaining=True, evaluation_ids=[key])
        self.assertFalse(self.invocations)
        entries = inspect_plan(self.plan)["evaluations"]
        self.assertFalse(entries[key]["missing_measurements"])
        self.assertEqual(
            sum(len(e["missing_measurements"]) for e in entries.values()), 67
        )
        out = self.base / "preview"
        reports = self.cli(self.plan, "--with-summary", "--output", out)
        self.assertEqual(Path(reports["evaluations"][key]), out / key / "report.md")
        summary = out / "comparisons/combined/report.md"
        self.assertEqual(Path(reports["summary"]), summary)
        self.assertIn("GLM 5.4 · high", summary.read_text())
        totals = {r["evaluation"]: r for r in read_csv(summary.parent / "tables.csv")}
        self.assertEqual(len(totals), 16)
        self.assertEqual(totals[key]["scored"], "40")
        self.assertEqual(totals[key]["requested_effort"], "high")

    def test_only_gaps_run_and_new_attempts_preserve_pinned_archive(self):
        self.without_plots()
        for plan, n in [(self.medium, 64), (self.plan, 43)]:
            before = inspect_plan(plan)
            expected = Counter(
                (
                    e["conditions"]["model"],
                    e["conditions"]["effort"],
                    e["runtime"]["agent"],
                    self.samples[x["sample_id"]]["prompt_sha256"],
                )
                for e in before["evaluations"].values()
                for x in e["missing_measurements"]
            )
            execute_plan(plan, remaining=True)
            self.assertEqual(len(self.invocations), n)
            self.assertEqual(Counter(self.invocations), expected)
            execute_plan(plan, remaining=True)
            self.assertEqual(len(self.invocations), n)
            self.invocations.clear()
        for name, size, correct, scored, missing in [
            ("historical", 1200, 497, 800, 398),
            ("matched", 555, 327, 512, 42),
        ]:
            directory = build_comparison(
                self.full, self.root / f"comparisons/{name}/comparison.json"
            ).parent
            cells = read_csv(directory / "prompt-coverage.csv")
            self.assertEqual(len(cells), size)
            self.assertEqual(
                sum(bool(c["source_score_id"]) for c in cells), size - missing
            )
            self.assertEqual(sum(c["outcome"] == "Pass" for c in cells), correct)
            self.assertEqual(
                sum(c["outcome"] in ("Pass", "Fail") for c in cells), scored
            )
        exported = read_json(self.root / "executions/extended.json")
        key = "gpt-6.2-sol-xhigh"
        self.assertEqual(exported["views"]["matched"][key]["observations"], 37)
        path = self.root / "evaluations" / key / "results/scores.json"
        rows = read_json(path)
        rows[0]["correct"] = not rows[0]["correct"]
        json_write(path, rows)
        with self.assertRaisesRegex(ValueError, "Changed archive evidence"):
            build_comparison(
                self.full, self.root / "comparisons/historical/comparison.json"
            )

    def test_invalid_or_empty_group_and_comparison_outside_plan_fail_before_calls(self):
        original = read_json(self.plan)
        for selector in (
            None,
            {},
            {"dimension": "cohort", "group": "absent"},
            {"dimension": "cohort", "group": "balanced", "extra": 1},
        ):
            json_write(self.plan, {**original, "sample_group": selector})
            with self.assertRaisesRegex(ValueError, "sample.group"):
                execute_plan(self.plan, remaining=True)
        json_write(self.plan, original)
        comparison = self.root / "comparisons/combined/comparison.json"
        invalid = next(k for k in self.samples if k not in self.groups["balanced"])
        json_write(comparison, {**read_json(comparison), "sample_ids": [invalid]})
        with self.assertRaisesRegex(ValueError, "Invalid comparison sample"):
            build_comparison(self.plan, comparison)
        path = self.root / "generation/extended/groups.json"
        groups = read_json(path)
        for dimension in groups["dimensions"]:
            if dimension["id"] == "cohort":
                for g in dimension["groups"]:
                    if g["id"] == "balanced":
                        g["sample_ids"] = []
        json_write(path, groups)
        with self.assertRaisesRegex(ValueError, "empty frozen sample group"):
            execute_plan(self.plan, remaining=True)
        self.assertFalse(self.invocations)

    @unittest.skipUnless(find_spec("matplotlib"), "requires plots extra")
    def test_shared_prompt_charts_use_complete_series_and_all_rows_remain_visible(self):
        report = build_comparison(
            self.full, self.root / "comparisons/matched/comparison.json"
        ).parent
        self.assertEqual(len(read_csv(report / "prompt-coverage.csv")), 555)
        self.assertEqual(len(read_csv(report / "charts/open-formulas.csv")), 407)
        self.assertEqual(
            len(read_csv(report / "charts/reasoning-vs-effective.csv")), 284
        )
        self.assertEqual(len(read_csv(report / "tables.csv")), 15)
        self.assertEqual(len(read_csv(report / "workload-bands.csv")), 120)

    def test_selection_reuses_scores_without_changing_original_report(self):
        key = "gpt-6-luna-medium"
        self.without_plots()
        original = build_reports(
            self.root / "plans/cutoff.json",
            evaluations=[key],
            profile=self.root / "reports/measured-accuracy.json",
        )
        before = Path(original[key]).read_bytes()
        output = build_reports(self.plan, evaluations=[key])
        self.assertNotEqual(original[key], output[key])
        self.assertEqual(before, Path(original[key]).read_bytes())
        self.assertEqual(
            len(
                read_json(Path(output[key]).parent / "report-inputs.json")["sample_ids"]
            ),
            40,
        )
