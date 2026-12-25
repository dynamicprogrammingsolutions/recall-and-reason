import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from recallbench.runner import json_write
from recallbench.workflow import digest, read_json

EXAMPLE = (
    Path(__file__).resolve().parents[1]
    / "benchmarks/arithmetic/experiments/paired-grid"
)


class OrderedWorkflowCase(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.outside = Path(temporary.name).resolve()
        self.root = self.outside / "paired-grid"
        shutil.copytree(
            EXAMPLE,
            self.root,
            ignore=shutil.ignore_patterns(
                "generation", "results", "runs", "reports", "__pycache__"
            ),
        )
        self.plan = self.root / "plans/grid.json"
        self.recipe = self.root / "generation.json"
        self.outputs = self.root / "generation"

    def cli(self, operation, *args, error=None) -> dict:
        stdout = self.cli_output(operation, *args, error=error)
        return json.loads(stdout) if error is None else {}

    def cli_output(self, operation, *args, error=None) -> str:
        run = subprocess.run(
            [
                sys.executable,
                "-m",
                "recallbench.workflow",
                operation,
                "--plan",
                self.plan,
                *args,
            ],
            cwd=self.outside,
            capture_output=True,
            text=True,
        )
        if error is not None:
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(error, run.stderr)
        else:
            self.assertEqual(run.returncode, 0, run.stderr)
        return run.stdout


class GenerationWorkflowTests(OrderedWorkflowCase):
    def test_prepared_grid_and_independent_report_from_public_commands(self):
        layout = self.cli("inspect")["generation"]
        self.assertEqual([x["id"] for x in layout["stages"]], ["generate", "analyze"])
        report_dir = Path(layout["stages"][1]["reports"]["workload"])
        self.assertEqual(report_dir, self.outputs / "analyze/reports/workload")
        self.assertFalse(self.outputs.exists())
        self.assertEqual(self.cli("prepare"), layout)
        self.assertFalse(report_dir.exists())
        puzzle = self.outputs / "generate/puzzle.json"
        metrics = self.outputs / "analyze/metrics.json"
        self.assertEqual(
            puzzle.read_bytes(),
            (EXAMPLE / "generation/generate/puzzle.json").read_bytes(),
        )
        self.assertEqual(
            read_json(metrics),
            {
                "id": "square-4-seed-42076",
                "puzzle_sha256": digest(puzzle.read_bytes()),
                "listed": 16,
                "traced": 11,
                "effective": 10,
            },
        )
        args = ("--stage", "generation/analyze", "--report", "workload")
        self.cli("report", *args)
        table = report_dir / "tables/workload.md"
        self.assertEqual(
            table.read_bytes(), (EXAMPLE / table.relative_to(self.root)).read_bytes()
        )
        # A report reads saved analysis. A fresh prepare would require the original generation input.
        recipe = read_json(self.recipe)
        del recipe["instance"]
        json_write(self.recipe, recipe)
        preview = Path(self.cli("report", *args, "--output", "preview")["output_dir"])
        self.assertEqual(
            preview, self.outside / "preview/generation/analyze/reports/workload"
        )
        self.assertEqual(
            (preview / "tables/workload.md").read_bytes(), table.read_bytes()
        )
        self.assertFalse((self.root / "runs").exists())

    def test_skipped_report_source_is_independent_of_preparation(self):
        recipe = read_json(self.recipe)
        recipe["stages"][1]["reports"][0]["use"] = "missing.py:report"
        json_write(self.recipe, recipe)
        self.cli("prepare")
        self.assertTrue((self.outputs / "analyze/metrics.json").is_file())
        self.assertFalse((self.outputs / "analyze/reports").exists())
        self.cli(
            "report",
            "--stage",
            "generation/analyze",
            "--report",
            "workload",
            error="missing.py",
        )

    def test_empty_generation_and_handler_owned_input_shape(self):
        json_write(self.recipe, {"cases": {"pair": ["prefix", "suffix"]}, "stages": []})
        self.assertEqual(self.cli("prepare")["stages"], [])
        self.assertFalse(self.outputs.exists())
        handler = self.root / "stages" / "local.py"
        handler.write_text(
            "def collect(ctx, *, filename):\n"
            '    ctx.output(filename, ctx.generation_config["cases"])\n',
            encoding="utf-8",
        )
        recipe = read_json(self.recipe)
        recipe["stages"] = [
            {
                "id": "curate",
                "use": "stages/local.py:collect",
                "options": {"filename": "pairs"},
            }
        ]
        json_write(self.recipe, recipe)
        self.cli("prepare")
        self.assertEqual(read_json(self.outputs / "curate/pairs.json"), recipe["cases"])

    def test_validation_precedes_dispatch_and_an_exception_stops_the_sequence(self):
        recipe = read_json(self.recipe)
        recipe["stages"][1]["id"] = "generate"
        json_write(self.recipe, recipe)
        self.cli("prepare", error="Duplicate ID")
        self.assertFalse(self.outputs.exists())
        recipe["stages"][1]["id"] = "../other"
        json_write(self.recipe, recipe)
        self.cli("prepare", error="Invalid stage or report ID")
        recipe["stages"][1]["id"] = "analyze"
        del recipe["instance"]
        json_write(self.recipe, recipe)
        self.cli("prepare", error="instance")
        self.assertFalse((self.outputs / "analyze").exists())
        self.cli(
            "report",
            "--stage",
            "generation/analyze",
            "--report",
            "unknown",
            error="Unknown report",
        )
        self.assertFalse((self.outputs / "analyze").exists())
