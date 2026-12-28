import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from gridbench.workflow_report import points, sampled_transition, summary
from recallbench.workflow import Context, digest, run_stage
from recallbench.runner import read_attempts
from recallbench.workflow_import import read_scored_run


class WorkflowTests(unittest.TestCase):
    def test_local_custom_selection_run_resume_score_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workspace = root / "run"
            workspace.mkdir()
            context = Context(root / "workflow.json", workspace)
            options = dict(
                crystal="crystal.json",
                agent="test",
                model="demo",
                effort="medium",
                overrides={"temperature": 0.3},
                repeats=1,
                concurrency=1,
                requests_per_minute=60,
                timeout=5,
                auth_mode="api",
                service_tier="flex",
            )
            plan = {
                "version": 1,
                "stages": {
                    "select": {
                        "use": "selector_stage.py:select",
                        "options": {"sample": "demo"},
                    },
                    "run": {"options": options},
                    "score": {"options": {"grader": "gridbench.sweep:grade"}},
                    "publish": {"options": {"destination": "public"}},
                },
            }
            Context(context.config, root).output("workflow", plan)
            (root / "selector_stage.py").write_text(
                'def select(ctx, *, sample):\n    ctx.output("selection", [sample])\n'
            )
            (root / "crystal.json").write_text("{}")
            prompt = "Give the numeric answer to 6−5."
            context.output(
                "samples.lock",
                [
                    {
                        "id": "demo",
                        "prompt": prompt,
                        "prompt_sha256": digest(prompt.encode()),
                        "answer": [1],
                    }
                ],
            )
            mock_result = SimpleNamespace(
                status="succeeded",
                output_text="1",
                error=None,
                final_messages=[
                    {
                        "role": "assistant",
                        "metadata": {
                            "usage": {"input_tokens": 20},
                            "usage_turn_reasoning_tokens_cumulative": 0,
                            "usage_effective_auth_mode": "api",
                            "usage_service_tier": "flex",
                        },
                    }
                ],
            )
            runtime = SimpleNamespace(run=Mock(return_value=mock_result))
            run_stage(context.config, workspace, "select")
            with patch(
                "recallbench.workflow_runtime.connect",
                return_value=nullcontext(runtime),
            ):
                self.assertEqual(
                    run_stage(context.config, workspace, "run")["submitted"], 1
                )
                self.assertEqual(
                    run_stage(context.config, workspace, "run")["submitted"], 0
                )
                (root / "crystal.json").write_text('{"changed": true}')
                with self.assertRaisesRegex(ValueError, "Invocation inputs changed"):
                    run_stage(context.config, workspace, "run")
            runtime.run.assert_called_once()
            self.assertEqual(runtime.run.call_args.args, (prompt,))
            self.assertEqual(runtime.run.call_args.kwargs["persistence"], "ephemeral")
            self.assertEqual(runtime.run.call_args.kwargs["overrides"]["model"], "demo")
            self.assertEqual(
                runtime.run.call_args.kwargs["overrides"]["temperature"], 0.3
            )
            self.assertEqual(
                runtime.run.call_args.kwargs["overrides"]["reasoning_effort"], "medium"
            )
            self.assertTrue(
                runtime.run.call_args.kwargs["overrides"]["disable_all_tools"]
            )
            self.assertEqual(len(read_attempts(workspace / "requests.jsonl")), 1)
            run_stage(context.config, workspace, "score")
            (row,) = context.input("scores")
            self.assertTrue(row["correct"])
            self.assertEqual(
                (row["auth_mode"], row["service_tier"], row["reasoning_tokens"]),
                ("api", "flex", 0),
            )
            self.assertNotIn("response", row)
            (workspace / "report").mkdir()
            (workspace / "report" / "report.md").write_text(
                "[Scores](../scores.json)\n"
            )
            run_stage(context.config, workspace, "publish")
            self.assertFalse((root / "public" / "requests.jsonl").exists())
            self.assertTrue((root / "public" / "scores.json").is_file())

    def test_import_adds_models_and_keeps_the_workspace_self_contained(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "workflow.json"
            Context(config, root).output(
                "workflow", {"version": 1, "stages": {"import": {}}}
            )
            target = root / "combined"
            prompt = "Return one."
            sha = digest(prompt.encode())
            source_a, source_b = root / "first", root / "second"
            for source, name, sample_id, correct in (
                (source_a, "terra", "sample-a", True),
                (source_b, "sol", "sample-b", False),
            ):
                source.mkdir()
                run = Context(config, source)
                run.output(
                    "samples.lock",
                    [
                        {
                            "id": sample_id,
                            "presentation": "shuffled",
                            "prompt": prompt,
                            "prompt_sha256": sha,
                            "answer": [1],
                        }
                    ],
                )
                run.output(
                    "scores",
                    [
                        {
                            "id": "first-attempt",
                            "sample_id": sample_id,
                            "prompt_sha256": sha,
                            "model": name,
                            "effort": "medium",
                            "correct": correct,
                        }
                    ],
                )

            self.assertEqual(
                run_stage(config, target, "import", from_runs=[str(source_a)])[
                    "observations"
                ],
                1,
            )
            result = run_stage(config, target, "import", from_runs=[str(source_b)])
            self.assertEqual(
                result, {"sources": 2, "frozen_prompts": 1, "observations": 2}
            )
            self.assertEqual(
                run_stage(config, target, "import", from_runs=[str(source_b)]), result
            )

            after_import = (target / "imported-runs.json").read_bytes()
            changed = Context(config, source_b)
            rows = changed.input("scores")
            rows[0]["correct"] = True
            changed.output("scores", rows)
            with self.assertRaisesRegex(ValueError, "Imported scores changed"):
                run_stage(config, target, "import", from_runs=[str(source_b)])
            self.assertEqual((target / "imported-runs.json").read_bytes(), after_import)

            source_a.rename(root / "moved-first")
            source_b.rename(root / "moved-second")
            samples, scores = read_scored_run(target)
            self.assertEqual(list(samples), ["sample-a"])
            self.assertEqual(
                [(row["source_run"], row["model"], row["correct"]) for row in scores],
                [("first", "terra", True), ("second", "sol", False)],
            )
            self.assertEqual({row["sample_id"] for row in scores}, {"sample-a"})
            self.assertEqual(
                {row["source_sample_id"] for row in scores}, {"sample-a", "sample-b"}
            )

    def test_attempt_coverage_leaves_incomplete_points_unresolved(self):
        rows = [
            {
                "sample_id": "a",
                "correct": True,
                "reasoning_tokens": 0,
                "estimated_cost_usd": "0.1",
                "work": 10,
            },
            {
                "sample_id": "a",
                "correct": None,
                "reasoning_tokens": None,
                "estimated_cost_usd": None,
                "work": 10,
            },
            {
                "sample_id": "a",
                "correct": False,
                "reasoning_tokens": 10,
                "estimated_cost_usd": "0.1",
                "work": 10,
            },
        ]
        (point,) = points(rows, 2)
        self.assertEqual(point["outcome"], "Unscored")
        self.assertEqual(point["accuracy"], 0.5)
        self.assertEqual(point["mean_correct_reasoning"], 0)
        self.assertEqual(summary(rows)["cost_n"], 2)
        self.assertIsNone(sampled_transition(rows, "work", 2)["midpoint"])
