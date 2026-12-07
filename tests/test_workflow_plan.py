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
        shutil.copytree(PILOT, root)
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
            self.assertEqual(result["experiment"]["instances"], 3)
            astra = result["evaluations"]["gpt-6-astra-medium-flex"]
            self.assertEqual(astra["evidence"], "recorded")
            self.assertEqual(astra["runs"][0]["observations"], 3)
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
                {"verified_renderings": 3},
            )
            self.assertEqual(
                json.loads((workspace / "samples.lock.json").read_text()),
                json.loads((root / "samples.lock.json").read_text()),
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
            with self.assertRaisesRegex(ValueError, "Run evaluation changed"):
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
