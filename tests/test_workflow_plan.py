"""Exercise plan references through the installed command and real pilot files."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from recallbench.workflow import run_stage
from recallbench.workflow_plan import inspect_plan

PILOT = (
    Path(__file__).resolve().parents[1]
    / "benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot"
)


class PlanInspectionTests(unittest.TestCase):
    def copy_experiment(self, target):
        root = target / "experiment"
        shutil.copytree(
            PILOT,
            root,
            ignore=shutil.ignore_patterns(".plugin_cache", "__pycache__", "runs"),
        )
        return root.resolve()

    def test_selected_entry_and_saved_execution_resolve_outside_git_without_writes(
        self,
    ):
        with tempfile.TemporaryDirectory() as directory:
            root = self.copy_experiment(Path(directory))
            plan = root / "plans/gpt-coverage.json"
            execution = root / "executions/structure-review.json"
            comparison = root / "comparisons/structure-review/comparison.json"
            output = Path(directory) / "preview/selected.json"
            before = {
                p.relative_to(root): p.read_bytes()
                for p in root.rglob("*")
                if p.is_file()
            }
            process = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "recallbench.workflow",
                    "inspect",
                    "--plan",
                    str(plan),
                    "--execution",
                    str(execution),
                    "--comparison",
                    str(comparison),
                    "--evaluation",
                    "gpt-6-sol-medium-flex",
                    "--output",
                    str(output),
                ],
                cwd=directory,
                text=True,
                capture_output=True,
                check=True,
            )
            result = json.loads(process.stdout)
            self.assertEqual(json.loads(output.read_text()), result)
            self.assertEqual(result["selected_evaluations"], ["gpt-6-sol-medium-flex"])
            self.assertEqual(result["experiment"]["instances"], 4)
            astra = result["evaluations"]["gpt-6-astra-medium-flex"]
            self.assertEqual(astra["evidence"], "recorded")
            run = astra["runs"][0]
            self.assertEqual((run["observations"], run["recorded_instances"]), (3, 3))
            self.assertEqual(
                run["no_recorded_result"], ["s5-k1-n5--shuffled-compact-js"]
            )
            directions = run["group_coverage"]["direction"]
            self.assertEqual(
                [group["instances"] for group in directions.values()], [2, 2]
            )
            self.assertEqual(
                [group["correct"] for group in directions.values()], [1, 1]
            )
            self.assertEqual(
                result["evaluations"]["gpt-6-sol-medium-flex"]["evidence"],
                "not-recorded",
            )
            self.assertTrue(
                all(Path(path).is_relative_to(root) for path in result["files"])
            )
            self.assertEqual(
                before,
                {
                    p.relative_to(root): p.read_bytes()
                    for p in root.rglob("*")
                    if p.is_file()
                },
            )

    def test_generation_stage_reproduces_the_saved_prompt_records(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.copy_experiment(Path(directory))
            workspace = Path(directory) / "generated"
            self.assertEqual(
                run_stage(root / "generation.json", workspace, "render"),
                {"verified_renderings": 4},
            )
            self.assertEqual(
                json.loads((workspace / "samples.lock.json").read_text()),
                json.loads((root / "samples.lock.json").read_text()),
            )

    def test_group_freeze_and_backfill_do_not_reclassify_frozen_memberships(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.copy_experiment(Path(directory))
            config = root / "generation.json"
            workspace = Path(directory) / "generated"
            for stage in ("render", "analyze", "select"):
                run_stage(config, workspace, stage)
            frozen = (root / "groups.json").read_bytes()
            self.assertEqual((workspace / "groups.json").read_bytes(), frozen)

            # A different analysis value would move the baseline to another band.
            metrics_path = workspace / "metrics.json"
            metrics = json.loads(metrics_path.read_text())
            metrics[0]["work_sensitive"] = 24
            metrics_path.write_text(json.dumps(metrics))
            with self.assertRaisesRegex(ValueError, "Frozen groups differ"):
                run_stage(config, workspace, "select")
            self.assertEqual((workspace / "groups.json").read_bytes(), frozen)
            result = inspect_plan(root / "plans/gpt-coverage.json")
            bands = result["experiment"]["groups"]["dimensions"][0]["groups"]
            self.assertEqual(bands[0]["interval"], [8, 24])
            self.assertIn(metrics[0]["id"], bands[0]["sample_ids"])

    def test_group_coverage_keeps_repeats_and_retries_with_one_instance_count(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.copy_experiment(Path(directory))
            score_path = (
                root / "evaluations/gpt-6-astra-medium-flex/results/scores.json"
            )
            scores = json.loads(score_path.read_text())
            baseline = next(
                row
                for row in scores
                if row["sample_id"] == "s4-k1-n4--shuffled-compact-js"
            )
            scores.extend(
                [
                    {
                        **baseline,
                        "id": "second-repeat",
                        "repeat": 2,
                        "correct": None,
                        "status": "timeout",
                    },
                    {
                        **baseline,
                        "id": "second-repeat-retry",
                        "repeat": 2,
                        "attempt": 2,
                    },
                ]
            )

            def write_fixture_scores():
                score_path.write_text(json.dumps(scores))

            write_fixture_scores()
            result = inspect_plan(
                root / "plans/gpt-coverage.json",
                execution_path=root / "executions/structure-review.json",
            )
            (run,) = result["evaluations"]["gpt-6-astra-medium-flex"]["runs"]
            self.assertEqual(
                (
                    run["instances"],
                    run["recorded_instances"],
                    run["observations"],
                    run["unscored"],
                ),
                (4, 3, 5, 1),
            )
            self.assertEqual(
                [
                    group["observations"]
                    for group in run["group_coverage"]["direction"].values()
                ],
                [4, 3],
            )
            scores.append({**baseline, "id": "duplicate-attempt"})
            write_fixture_scores()
            with self.assertRaisesRegex(ValueError, "Duplicate attempt identities"):
                inspect_plan(
                    root / "plans/gpt-coverage.json",
                    execution_path=root / "executions/structure-review.json",
                )

    def test_unknown_selection_and_drifted_run_conditions_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.copy_experiment(Path(directory))
            plan = root / "plans/gpt-coverage.json"
            execution = root / "executions/structure-review.json"
            with self.assertRaisesRegex(ValueError, "Select distinct evaluation IDs"):
                inspect_plan(plan, evaluation_ids=["unknown"])
            path = root / "evaluations/gpt-6-astra-medium-flex/evaluation.json"
            definition = json.loads(path.read_text())
            definition["runtime"]["overrides"]["reasoning_effort"] = "xhigh"
            path.write_text(json.dumps(definition))
            with self.assertRaisesRegex(ValueError, "override conflicts"):
                inspect_plan(plan, execution_path=execution)

    def test_execution_drift_and_overwriting_an_input_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.copy_experiment(Path(directory))
            plan = root / "plans/gpt-coverage.json"
            execution = root / "executions/structure-review.json"
            before = plan.read_bytes()
            process = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "recallbench.workflow",
                    "inspect",
                    "--plan",
                    str(plan),
                    "--output",
                    str(plan),
                ],
                cwd=directory,
                text=True,
                capture_output=True,
            )
            self.assertNotEqual(process.returncode, 0)
            self.assertIn("must not overwrite", process.stderr)
            self.assertEqual(plan.read_bytes(), before)
            definition = json.loads(plan.read_text())
            definition["id"] = "changed-plan"
            plan.write_text(json.dumps(definition))
            with self.assertRaisesRegex(ValueError, "exact plan revision"):
                inspect_plan(plan, execution_path=execution)
