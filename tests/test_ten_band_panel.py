"""Exercise the expanded panel through its frozen inputs, scheduler and reporters."""

import csv
import shutil
import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from test_workflow_measurements import reply, valid_wrong_answer

from recallbench.runner import json_write, run_jobs
from recallbench.workflow import read_json
from recallbench.workflow_comparison import build_comparison
from recallbench.workflow_execute import execute_plan
from recallbench.workflow_generation import GenerationWorkflow
from recallbench.workflow_merge import merge_plan
from recallbench.workflow_plan import inspect_plan
from recallbench.workflow_report import build_reports

STUDY = (
    Path(__file__).resolve().parents[1]
    / "benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff"
)
SOL = "gpt-6-sol-medium"
HIGH = "gpt-6-sol-high"


class TenBandPanelTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.study = Path(temp.name)
        self.plan = self.study / "plans/combined-50.json"
        self.comparison = self.study / "comparisons/combined-50/comparison.json"
        self.frozen = self.study / "generation/balanced-50"
        for name in (
            "balanced-50.json",
            "crystal.json",
            "plans/combined-50.json",
            "balanced-50/generation.json",
            "stages/bands.py",
            "evaluations/gpt.json",
            "reports/balanced-50-model.json",
            "reports/balanced-50-summary.json",
            "comparisons/combined-50/comparison.json",
        ):
            path = self.study / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(STUDY / name, path)
        shutil.copytree(STUDY / "generation/balanced-50", self.frozen)
        self.config = read_json(self.plan)
        self.config["evaluations"] = {
            k: self.config["evaluations"][k] for k in (SOL, HIGH)
        }
        json_write(self.plan, self.config)
        for profile in (self.study / "reports").glob("*.json"):
            config = read_json(profile)
            config["stages"]["report"]["options"]["charts"] = []
            json_write(profile, config)
        self.samples = read_json(self.frozen / "samples.lock.json")
        self.store = self.study / "evaluations" / SOL / "results"

    def request_prompt(self, sample):
        template = read_json(self.study / "evaluations/gpt.json")["stages"][0][
            "options"
        ]["user_message"]
        return template.format(
            prompt=sample["prompt"],
            program=sample["prompt"].partition("\n\n")[2],
            expected_count=len(sample["answer"]),
        )

    def test_preparation_preserves_the_original_balanced_population(self):
        archived = STUDY / "generation/extended"
        source = {r["id"]: r for r in read_json(archived / "samples.lock.json")}
        membership = read_json(archived / "groups.json")["dimensions"]
        cohort = next(
            g["sample_ids"]
            for d in membership
            if d["id"] == "cohort"
            for g in d["groups"]
            if g["id"] == "balanced"
        )
        self.assertEqual(self.samples[:40], [source[k] for k in cohort])
        groups = read_json(self.frozen / "groups.json")["dimensions"][0]["groups"]
        ids = [r["id"] for r in self.samples]
        self.assertEqual([g["id"] for g in groups], [f"band{i}" for i in range(1, 11)])
        self.assertTrue(
            all(len(g["sample_ids"]) == 5 and "interval" not in g for g in groups)
        )
        self.assertCountEqual([k for g in groups for k in g["sample_ids"]], ids)
        self.assertEqual(len(set(ids)), 50)
        before = {p.name: p.read_bytes() for p in self.frozen.glob("*.json")}
        GenerationWorkflow.load(self.plan).prepare()
        self.assertEqual(
            before, {p.name: p.read_bytes() for p in self.frozen.glob("*.json")}
        )

    def test_empty_store_resume_and_regroup_without_changing_measurements(self):
        seen = []

        def answer(prompt, **kwargs):
            seen.append(prompt)
            return reply(valid_wrong_answer(prompt))

        def interrupt(jobs, *args, **kwargs):
            run_jobs(jobs[:2], *args, **kwargs)
            raise InterruptedError

        def run():
            execute_plan(self.plan, evaluation_ids=[SOL], remaining=True)

        with (
            patch(
                "recallbench.workflow_runtime.connect",
                return_value=nullcontext(SimpleNamespace(run=answer)),
            ),
            patch("recallbench.runner.RequestStartLimiter.wait"),
        ):
            with (
                patch("recallbench.workflow_runtime.run_jobs", side_effect=interrupt),
                self.assertRaises(InterruptedError),
            ):
                run()
            self.assertEqual(len(seen), 2)
            run()
            run()
            self.assertCountEqual(
                seen, [self.request_prompt(r) for r in self.samples[:40]]
            )
            original = read_json(self.store / "scores.json")
            old_snapshot = inspect_plan(self.plan)["evaluations"][SOL][
                "point_results_path"
            ]
            path = self.frozen / "groups.json"
            data = read_json(path)
            first, ninth = (
                data["dimensions"][0]["groups"][0],
                data["dimensions"][0]["groups"][8],
            )
            first["sample_ids"][0], ninth["sample_ids"][0] = (
                ninth["sample_ids"][0],
                first["sample_ids"][0],
            )
            json_write(path, data)
            info = inspect_plan(self.plan)["evaluations"][SOL]
            self.assertNotEqual(info["point_results_path"], old_snapshot)
            self.assertEqual(
                (
                    info["scored_measurements"],
                    info["assumed_measurements"],
                    len(info["missing_measurements"]),
                ),
                (40, 9, 1),
            )
            run()
            self.assertEqual(
                seen[-1],
                next(
                    self.request_prompt(r)
                    for r in self.samples
                    if r["id"] == first["sample_ids"][0]
                ),
            )
            self.assertEqual(len(seen), 41)
            self.assertEqual(read_json(self.store / "scores.json")[:40], original)
            run()
            self.assertEqual(len(seen), 41)

    def test_held_band_and_measured_precedence_in_both_reports(self):
        self.store.mkdir(parents=True)
        source = STUDY / "evaluations" / SOL / "results"
        shutil.copyfile(source / "conditions.json", self.store / "conditions.json")
        baseline = {r["prompt_sha256"] for r in self.samples[:40]}
        scores = [
            r
            for r in read_json(source / "scores.json")
            if r["prompt_sha256"] in baseline and r["invocation"] == "explicit-medium"
        ]
        json_write(self.store / "scores.json", scores)
        # Put a measured point under an assumed-failure assignment as in the Luna baseline.
        self.config["evaluations"][SOL]["run"]["options"]["skip"]["assume_fail"].append(
            "band1"
        )
        json_write(self.plan, self.config)
        execute_plan(self.plan, parameters={"prepare_only": True})
        output = self.study / "output"
        standalone = build_reports(self.plan, output=output)
        self.assertIn("24/50", Path(standalone[SOL]).read_text())
        comparison = Path(build_comparison(self.plan, self.comparison, output=output))
        with (comparison.parent / "tables.csv").open() as stream:
            totals = {
                r["evaluation"]: r
                for r in csv.DictReader(stream)
                if r["table"] == "Model totals"
            }
        self.assertEqual(
            [
                totals[SOL][k]
                for k in (
                    "measured_pass",
                    "scored",
                    "inferred_fail",
                    "selected_points",
                    "cost_attempts",
                )
            ],
            ["24", "38", "10", "50", str(len(scores))],
        )
        self.assertEqual(
            [totals[HIGH][k] for k in ("held", "inferred_fail", "cost_attempts")],
            ["5", "0", "0"],
        )
        self.assertEqual(read_json(self.store / "scores.json"), scores)
        self.assertIn("50", Path(standalone[HIGH]).read_text())
        before = inspect_plan(self.plan)["evaluations"][HIGH]
        self.assertEqual(
            (before["held_measurements"], len(before["missing_measurements"])), (5, 45)
        )
        joined = self.study / "merged"
        merge_plan(
            self.plan,
            from_results=[self.store],
            results_dir=joined,
            evaluation_ids=[SOL],
        )
        merged = inspect_plan(self.plan, results_dir=joined, evaluation_ids=[SOL])[
            "evaluations"
        ][SOL]
        self.assertEqual(
            (merged["scored_measurements"], merged["assumed_measurements"]), (38, 10)
        )
        self.assertTrue(Path(merged["point_results_path"]).is_file())
        self.config["evaluations"][HIGH].pop("run")
        json_write(self.plan, self.config)
        after = inspect_plan(self.plan)["evaluations"][HIGH]
        self.assertEqual(
            (after["held_measurements"], len(after["missing_measurements"])), (0, 50)
        )
