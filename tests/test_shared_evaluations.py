"""Exercise reusable evaluation definitions through the public plan commands."""

from pathlib import Path

from test_workflow_generation import OrderedWorkflowCase

from recallbench.runner import json_write
from recallbench.workflow import read_json


class SharedEvaluationTests(OrderedWorkflowCase):
    def setUp(self):
        super().setUp()
        json_write(self.recipe, {"stages": []})
        self.directory = self.root / "evaluations"
        self.shared = self.directory / "local.json"
        self.definition = {
            "version": 1,
            "kind": "evaluation",
            "title": "Shared",
            "settings": {
                "threads": 2,
                "sizes": [8, 16],
                "nested": {"path": "a.txt", "keep": True},
            },
            "stages": [{"id": "measure", "use": "local.py:run"}],
        }
        json_write(self.shared, self.definition)
        json_write(
            self.directory / "other.json",
            {**self.definition, "id": "other", "title": "Other"},
        )
        self.plan_data = {
            "version": 1,
            "kind": "evaluation-plan",
            "id": "sample",
            "experiment": "../experiment.json",
            "evaluations": {
                "small": {"evaluation": "../evaluations/local.json"},
                "large": {
                    "evaluation": "../evaluations/local.json",
                    "title": "Large",
                    "settings": {"sizes": [32], "nested": {"path": "b.txt"}},
                    "run": {"use": "plan-only.py:select"},
                    "stages": [
                        {
                            "id": "larger",
                            "use": "local.py:run",
                            "reports": [{"id": "details", "use": "local.py:run"}],
                        }
                    ],
                    "merge": {"use": "local.py:merge"},
                },
                "other": "../evaluations/other.json",
            },
        }
        json_write(self.plan, self.plan_data)
        for name in ("a", "b"):
            (self.directory / f"{name}.txt").write_text(name)
        (self.directory / "local.py").write_text("""def run(ctx):
    config = ctx.evaluation_config
    settings = config["settings"]
    assert "run" not in config and "evaluation" not in config
    ctx.output("seen", [config["id"], config["title"], settings["threads"], settings["sizes"],
                        ctx.path(settings["nested"]["path"]).read_text(), settings["nested"]["keep"]])

def merge(ctx, *, sources):
    import json
    observed = json.loads((sources[1] / "larger/seen.json").read_text())
    assert observed[0] == ctx.evaluation_config["id"]
    ctx.output("merged", observed)
""")

    def test_composed_settings_paths_stage_report_and_merge(self):
        inspected = self.cli("inspect")
        self.assertIn(str(self.plan), inspected["files"])
        self.assertIn(str(self.shared), inspected["files"])
        self.assertEqual(inspected["selected_evaluations"], ["small", "large", "other"])
        source = self.shared.read_bytes()
        self.cli("execute")

        def result(key):
            return self.directory / key / "results"

        self.assertEqual(
            read_json(result("small") / "measure/seen.json"),
            ["small", "Shared", 2, [8, 16], "a", True],
        )
        self.assertEqual(
            read_json(result("other") / "measure/seen.json"),
            ["other", "Other", 2, [8, 16], "a", True],
        )
        large = ["large", "Large", 2, [32], "b", True]
        self.assertEqual(read_json(result("large") / "larger/seen.json"), large)
        self.assertFalse((result("large") / "measure").exists())
        report = self.cli(
            "report", "--stage", "evaluations/large/larger", "--report", "details"
        )
        self.assertEqual(read_json(Path(report["output_dir"]) / "seen.json"), large)
        self.cli(
            "merge",
            "--evaluation",
            "large",
            "--from-results",
            result("large"),
            "--results-dir",
            "joined",
        )
        self.assertEqual(read_json(self.outside / "joined/merged.json"), large)
        self.assertEqual(self.shared.read_bytes(), source)

    def test_structural_inspection_keeps_selection_paths_and_output_safe(self):
        saved = self.outside / "preview/plan.txt"
        args = ("--evaluation", "large", "--results-dir", "new/{evaluation}")
        text = self.cli_output("inspect", *args, "--format", "text", "--output", saved)
        self.assertEqual(saved.read_bytes(), text.encode())
        self.assertIn("Evaluation large", text)
        self.assertIn(str(self.outside / "new/large/larger/reports/details"), text)
        self.assertNotIn("small", text)
        self.assertFalse((self.outside / "new").exists())
        for path in (self.shared, self.directory / "local.py", self.plan):
            original = path.read_bytes()
            self.cli(
                "inspect",
                "--format",
                "text",
                "--output",
                path,
                error="must not overwrite",
            )
            self.assertEqual(path.read_bytes(), original)

    def test_handler_can_return_verbatim_text_without_a_table_or_json_changes(self):
        module = self.root / "inspection.py"
        module.write_text("""def check(plan, *, evaluation_ids, parameters, execution_path, comparison_path, format='json', label='Default'):
    if format == 'text':
        print('diagnostic')
        key = evaluation_ids[0]
        return f'{label} → {plan.evaluations[key].config["title"]} ({parameters["threads"]})'
    return plan.description()

def old(plan, *, evaluation_ids, parameters, execution_path, comparison_path):
    return plan.description()
""")
        path = self.root / "experiment.json"
        config = read_json(path)
        config["inspection"] = {
            "use": "inspection.py:check",
            "options": {"label": "Work"},
        }
        json_write(path, config)
        args = ("--evaluation", "large", "--param", "threads=2")
        output = self.outside / "inspection.txt"
        text = self.cli_output("inspect", *args, "--format", "text", "--output", output)
        self.assertEqual(text, "Work → Large (2)")
        self.assertEqual(output.read_bytes(), text.encode())
        self.cli(
            "inspect",
            *args,
            "--format",
            "text",
            "--output",
            module,
            error="must not overwrite",
        )
        config["inspection"] = {"use": "inspection.py:old"}
        json_write(path, config)
        self.assertEqual(self.cli("inspect"), self.cli("inspect", "--format", "json"))

    def test_only_shared_object_form_can_omit_id(self):
        entries = self.plan_data["evaluations"]
        for entry, message in [
            ("../evaluations/local.json", "Invalid evaluation ID"),
            ({"evaluation": "../evaluations/other.json"}, "IDs differ"),
            (
                {"evaluation": "../evaluations/local.json", "id": "other"},
                "Conflicting evaluation id",
            ),
            ({"title": "Bad"}, "Expected a file reference"),
        ]:
            with self.subTest(entry=entry):
                entries["large"] = entry
                json_write(self.plan, self.plan_data)
                self.cli("execute", error=message)
                self.assertFalse((self.directory / "small/results").exists())
