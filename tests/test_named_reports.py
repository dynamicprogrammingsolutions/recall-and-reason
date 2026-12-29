"""Exercise named reports with saved evidence and arbitrary local stage artifacts."""

from pathlib import Path
import re
import shutil
from urllib.parse import unquote

from recallbench.runner import json_write
from recallbench.workflow import digest, read_json
from test_workflow_generation import EXAMPLE, OrderedWorkflowCase

TABLE = "table-medium"
JS = "javascript-medium"
COMPARISON = "comparisons/table-and-javascript"


class NamedReportTests(OrderedWorkflowCase):
    def setUp(self):
        super().setUp()
        self.comparison = self.root / COMPARISON / "comparison.json"
        self.summary = self.comparison.parent / "reports/summary"
        self.table = self.root / "evaluations" / TABLE
        self.js = self.root / "evaluations" / JS

    def copy_evidence(self):
        for path in (self.outputs, self.table / "results", self.js / "results"):
            shutil.copytree(
                EXAMPLE / path.relative_to(self.root),
                path,
                ignore=shutil.ignore_patterns("reports"),
            )

    def assert_links(self, directory):
        text = (directory / "report.md").read_text()
        paths = re.findall(r"\]\(([^)]+)\)", text)
        self.assertIn("data.json", paths)
        for target in paths:
            self.assertFalse(Path(target).is_absolute())
            self.assertTrue((directory / unquote(target)).is_file(), target)
        return text

    def test_summary_before_accuracy_and_rebuild_from_saved_evidence_only(self):
        info = self.cli("inspect")
        self.assertEqual(info["comparison"]["reports"], {"summary": str(self.summary)})
        self.assertIn(str(self.comparison), info["files"])
        self.assertFalse(self.summary.exists())
        self.copy_evidence()
        paths = [path for path in self.root.rglob("*") if path.is_file()]
        before = {p: digest(p.read_bytes()) for p in paths}
        result = self.cli("report", "--report", "summary")
        self.assertEqual(result["output_dir"], str(self.summary))
        self.assertFalse((self.table / "results/score/reports").exists())
        self.assertFalse((self.js / "results/score/reports").exists())
        rows = read_json(self.summary / "data.json")["evaluations"]
        self.assertEqual(
            [r["presentation"] for r in rows], ["shuffled-table", "shuffled-compact-js"]
        )
        self.assertEqual([r["peak_source_span_lines"] for r in rows], [7, 26])
        total = read_json(self.summary / "data.json")["total"]
        self.assertEqual(
            (total["correct"], total["attempts"], total["cost_n"]), (2, 2, 2)
        )
        self.assertEqual(total["estimated_cost_usd"], "0.00022535")
        self.assertEqual([r["mean_correct_reasoning"] for r in rows], [451, 274])
        for directory, row in zip((self.table, self.js), rows, strict=True):
            key = directory.name
            with self.subTest(key=key):
                report_dir = directory / "results/score/reports/accuracy"
                stages = info["evaluations"][key]["stages"]
                self.assertEqual(stages[-1]["reports"]["accuracy"], str(report_dir))
                result = self.cli(
                    "report",
                    "--stage",
                    f"evaluations/{key}/score",
                    "--report",
                    "accuracy",
                )
                self.assertEqual(result["output_dir"], str(report_dir))
                self.assertEqual(
                    read_json(report_dir / "data.json")["evaluations"], [row]
                )
                (score,) = read_json(directory / "results/score/scores.json")
                self.assertEqual(row["attempt_ids"], [score["id"]])
                self.assertEqual(row["prompt_sha256"], score["prompt_sha256"])
                self.assertEqual(row["condition_revision"], score["condition_revision"])
                self.assertEqual(row["estimated_cost_usd"], score["estimated_cost_usd"])
                self.assertEqual(row["attempts"], 1)
                self.assertEqual(row["routes"], ["api / flex"])
                self.assertEqual(row["observed_efforts"], [])
                self.assertIn("1/1 (100%)", self.assert_links(report_dir))
        for directory in (
            self.summary,
            self.table / "results/score/reports/accuracy",
            self.js / "results/score/reports/accuracy",
        ):
            for name in ("report.md", "data.json"):
                reference = EXAMPLE / directory.relative_to(self.root) / name
                if name == "data.json":
                    expected = read_json(reference)
                    for row in expected["evaluations"]:
                        row["invalid_format"] = 0
                    if "total" in expected:
                        expected["total"]["invalid_format"] = 0
                    self.assertEqual(read_json(directory / name), expected)
                else:
                    self.assertEqual(
                        (directory / name).read_bytes(), reference.read_bytes()
                    )
        self.assert_links(self.summary)
        self.assertEqual(before, {p: digest(p.read_bytes()) for p in paths})
        self.assertFalse((self.root / "runs").exists())

    def test_alternate_comparison_preview_reorders_and_filters_only_the_display(self):
        self.copy_evidence()
        config = read_json(self.comparison)
        config["id"] = "preview-test"
        config["title"] = "Accuracy by format"
        options = config["reports"][0]["options"]
        options.update(
            evaluations=[JS, TABLE], fields=["accuracy"], note="Independent preview"
        )
        alternate = self.comparison.with_name("alternate.json")
        json_write(alternate, config)
        info = self.cli("inspect", "--comparison", alternate)["comparison"]
        self.assertEqual(info["id"], "preview-test")
        self.assertEqual(info["config"], str(alternate))
        result = self.cli(
            "report",
            "--comparison",
            alternate,
            "--report",
            "summary",
            "--output",
            "another preview",
        )
        directory = (
            self.outside / "another preview/comparisons/preview-test/reports/summary"
        )
        self.assertEqual(result["output_dir"], str(directory))
        text = self.assert_links(directory)
        self.assertIn("# Accuracy by format", text)
        self.assertIn("Independent preview", text)
        self.assertIn("| Evaluation | Correct / scored |", text)
        self.assertNotIn("Repeats covered", text)
        self.assertEqual(
            [
                r["evaluation"]
                for r in read_json(directory / "data.json")["evaluations"]
            ],
            [JS, TABLE],
        )
        self.assertFalse(self.summary.exists())
        self.assertFalse((self.root / "comparisons/preview-test").exists())

    def test_missing_coverage_unscored_wrong_and_overlapping_attempts(self):
        self.copy_evidence()
        alternate = self.outside / "external results" / TABLE
        shutil.copytree(self.table / "results", alternate)
        config = read_json(self.table / "evaluation.json")
        config["execution"]["repeats"] = 2
        json_write(self.table / "evaluation.json", config)
        scores = alternate / "score/scores.json"
        (original,) = read_json(scores)
        json_write(
            scores,
            [
                original,
                {
                    **original,
                    "id": "independent",
                    "invocation": "independent",
                    "correct": False,
                    "reasoning_tokens": 999,
                    "estimated_cost_usd": None,
                },
                {
                    **original,
                    "id": "unscored",
                    "repeat": 2,
                    "correct": None,
                    "status": "timeout",
                    "estimated_cost_usd": "0.000010",
                },
                {
                    **original,
                    "id": "stale",
                    "repeat": 2,
                    "condition_revision": "different",
                },
                {
                    **original,
                    "id": "wrong-format",
                    "repeat": 2,
                    "presentation": "shuffled-compact-js",
                },
                {
                    **original,
                    "id": "other-input",
                    "repeat": 2,
                    "input_sha256": "different",
                },
                {
                    **original,
                    "id": "other-answer",
                    "repeat": 2,
                    "answer_sha256": "different",
                },
            ],
        )
        args = ["--results-dir", "external results/{evaluation}", "--output", "preview"]
        self.cli("report", "--report", "summary", *args)
        directory = self.outside / "preview" / COMPARISON / "reports/summary"
        text = self.assert_links(directory)
        self.assertIn("| 1/2 (50%) | 1/2 | 1 |", text)
        self.assertIn("| — | 0/1 | 0 |", text)
        row, missing = read_json(directory / "data.json")["evaluations"]
        self.assertEqual(row["missing_repeats"], [2])
        self.assertEqual(
            (row["attempts"], row["cost_n"], row["mean_correct_reasoning"]), (3, 2, 451)
        )
        self.assertEqual(row["estimated_cost_usd"], "0.000145")
        self.assertIsNone(missing["accuracy"])
        self.assertIsNone(missing["estimated_cost_usd"])
        self.assertFalse((alternate.parent / JS).exists())
        self.cli(
            "report",
            "--stage",
            f"evaluations/{TABLE}/score",
            "--report",
            "accuracy",
            *args,
        )
        single = (
            self.outside
            / "preview/evaluations"
            / TABLE
            / "results/score/reports/accuracy"
        )
        self.assert_links(single)
        self.assertEqual(read_json(single / "data.json")["evaluations"], [row])
        self.assertFalse((alternate / "score/reports").exists())
        config = read_json(self.comparison)
        del config["reports"][0]["options"]["overlap"]
        json_write(self.comparison, config)
        self.cli(
            "report", "--report", "summary", *args, error="require explicit pooling"
        )

    def test_named_handlers_own_options_and_nested_artifacts_and_skip_the_producers(
        self,
    ):
        # No prepared puzzle, model config, prompt or score format is needed.
        source = self.table / "results/custom"
        source.mkdir(parents=True)
        (source / "value.txt").write_text("saved value")
        (self.table / "writer.py").write_text("""from pathlib import Path
Path(__file__).with_suffix('.loaded').touch()
def write(ctx, *, filename):
    saved = ctx.stage_dir('custom', evaluation=ctx.evaluation_config['id'])/'value.txt'
    destination = ctx.output_dir/'tree'/filename
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(saved.read_text())
""")
        config = read_json(self.table / "evaluation.json")
        config["stages"] = [
            {
                "id": "custom",
                "use": "never-imported.py:run",
                "reports": [
                    {"id": "other", "use": "unavailable.py:report"},
                    {
                        "id": "leaf",
                        "use": "writer.py:write",
                        "options": {"filename": "note.txt"},
                    },
                ],
            }
        ]
        json_write(self.table / "evaluation.json", config)
        self.cli("inspect")
        self.assertFalse((self.table / "writer.loaded").exists())
        self.cli("report", "--stage", f"evaluations/{TABLE}/custom", "--report", "leaf")
        self.assertEqual(
            (source / "reports/leaf/tree/note.txt").read_text(), "saved value"
        )
        self.assertFalse((source / "reports/other").exists())
        (self.comparison.parent / "compare.py").write_text("""def read(ctx, *, key):
    value = ctx.stage_dir('custom', evaluation=key)/'value.txt'
    ctx.output('pair', [ctx.comparison_config['id'], value.read_text()])
""")
        comparison = read_json(self.comparison)
        comparison["reports"] = [
            {"id": "links", "use": "compare.py:read", "options": {"key": TABLE}}
        ]
        json_write(self.comparison, comparison)
        self.cli("report", "--report", "links")
        self.assertEqual(
            read_json(self.summary.parent / "links/pair.json"),
            ["table-and-javascript", "saved value"],
        )
        self.assertFalse(self.outputs.exists())
        self.assertFalse((self.root / "runs").exists())

    def test_bad_selectors_owner_and_input_mismatches_fail_before_writing_reports(self):
        self.cli(
            "report",
            "--stage",
            f"evaluations/{TABLE}/unknown",
            "--report",
            "accuracy",
            error="Unknown evaluation stage",
        )
        self.cli("report", "--report", "absent", error="Unknown report")
        self.cli(
            "report",
            "--comparison",
            self.comparison,
            "--stage",
            "generation/analyze",
            "--report",
            "workload",
            error="not allowed with argument",
        )
        self.cli(
            "report",
            "--stage",
            "evaluations/../score",
            "--report",
            "accuracy",
            error="Invalid evaluation ID",
        )
        config = read_json(self.comparison)
        json_write(self.comparison, {**config, "experiment": "../../generation.json"})
        self.cli("report", "--report", "summary", error="another experiment")
        self.assertFalse(self.summary.exists())
        json_write(self.comparison, config)
        self.copy_evidence()
        self.cli("report", "--report", "summary")
        before = (self.summary / "report.md").read_bytes()
        (self.table / "results/render/prompt.txt").write_text("unrelated prompt")
        self.cli(
            "report", "--report", "summary", error="Invalid frozen sample identity"
        )
        self.assertEqual((self.summary / "report.md").read_bytes(), before)
