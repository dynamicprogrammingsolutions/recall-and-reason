import json
import shutil
import unittest
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from test_workflow_measurements import valid_wrong_answer

from recallbench.workflow_execute import execute_plan
from recallbench.workflow_plan import inspect_plan

PILOT = (
    Path(__file__).resolve().parents[1]
    / "benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot"
)
LUNA = "gpt-6-luna-medium"
TERRA = "gpt-6.1-terra-medium"


class PlanExecutionTests(unittest.TestCase):
    def test_selected_remaining_retry_and_empty_resume(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "experiment"
            shutil.copytree(
                PILOT,
                root,
                ignore=shutil.ignore_patterns(".plugin_cache", "__pycache__", "runs"),
            )
            for result in root.glob("evaluations/*/results"):
                shutil.rmtree(result)
            plan = root / "plans/luna-terra.json"
            workspace = Path(tmp) / "test-execution"
            samples = json.loads(
                (root / "generation/freeze/samples.lock.json").read_text()
            )
            answers = {r["prompt"]: ",".join(map(str, r["answer"])) for r in samples}
            submitted = []

            def answer(prompt, *, agent_id, persistence, timeout, overrides):
                self.assertEqual(
                    (agent_id, persistence), ("api-flex-reason", "ephemeral")
                )
                self.assertTrue(overrides["disable_all_tools"])
                self.assertNotIn("enable_flex_processing", overrides)
                self.assertEqual(overrides["reasoning_effort"], "medium")
                key = (overrides["model"], prompt)
                failed = (
                    key == ("gpt-6-luna", samples[0]["prompt"]) and key not in submitted
                )
                submitted.append(key)
                return SimpleNamespace(
                    status="failed" if failed else "succeeded",
                    error="capacity" if failed else None,
                    output_text="" if failed else answers[prompt],
                    final_messages=[
                        {
                            "role": "assistant",
                            "metadata": {
                                "usage": {"total_tokens": 30},
                                "usage_effective_auth_mode": "api",
                                "usage_service_tier": "flex",
                            },
                        }
                    ],
                )

            with (
                patch(
                    "recallbench.workflow_runtime.connect",
                    return_value=nullcontext(SimpleNamespace(run=answer)),
                ),
                patch("recallbench.runner.RequestStartLimiter.wait"),
            ):
                first = execute_plan(plan, workspace, evaluation_ids=[LUNA])
                self.assertEqual(
                    [
                        k
                        for k, e in inspect_plan(plan)["evaluations"].items()
                        if e["missing_measurements"]
                    ],
                    [LUNA, TERRA],
                )
                self.assertEqual(
                    first["evaluations"][LUNA]["stages"][0]["result"]["state"],
                    "unscored-attempts",
                )
                second = execute_plan(plan, workspace, remaining=True)
                self.assertTrue(
                    all(
                        not e["missing_measurements"]
                        for e in inspect_plan(plan)["evaluations"].values()
                    )
                )
                self.assertEqual(set(second["evaluations"]), {LUNA, TERRA})
                self.assertEqual(
                    second["evaluations"][LUNA]["stages"][0]["result"]["submitted"], 1
                )
                evidence = inspect_plan(
                    plan, execution_path=workspace / "execution.json"
                )
                luna = evidence["evaluations"][LUNA]["runs"][0]
                self.assertEqual(
                    (luna["recorded_instances"], luna["correct"], luna["unscored"]),
                    (4, 4, 1),
                )
                exported = json.loads(Path(luna["scores"]).read_text())
                attempts = [
                    row
                    for row in exported
                    if row["invocation"] == luna["id"]
                    and row["sample_id"] == samples[0]["id"]
                ]
                self.assertEqual([row["attempt"] for row in attempts], [1, 2])
                self.assertTrue(all("response" not in row for row in exported))
                self.assertEqual(
                    sum(
                        e["stages"][0]["result"]["submitted"]
                        for e in execute_plan(plan, workspace, remaining=True)[
                            "evaluations"
                        ].values()
                    ),
                    0,
                )
                self.assertEqual(len(submitted), 9)
                config = root / "evaluations" / TERRA / "crystal.json"
                config.write_text(config.read_text() + "\n")
                self.assertEqual(
                    sum(
                        e["stages"][0]["result"]["submitted"]
                        for e in execute_plan(plan, workspace, remaining=True)[
                            "evaluations"
                        ].values()
                    ),
                    0,
                )

    def test_configured_results_survive_scratch_and_append_independent_runs(self):
        reply = SimpleNamespace(
            status="succeeded",
            output_text="0",
            error=None,
            final_messages=[
                {
                    "role": "assistant",
                    "metadata": {
                        "usage": {"total_tokens": 5},
                        "usage_effective_auth_mode": "api",
                        "usage_service_tier": "flex",
                    },
                }
            ],
        )
        with (
            TemporaryDirectory() as tmp,
            patch(
                "recallbench.workflow_runtime.connect",
                return_value=nullcontext(
                    SimpleNamespace(
                        run=Mock(
                            side_effect=lambda prompt, **kw: SimpleNamespace(
                                **{
                                    **vars(reply),
                                    "output_text": valid_wrong_answer(prompt),
                                }
                            )
                        )
                    )
                ),
            ),
            patch("recallbench.runner.RequestStartLimiter.wait"),
        ):
            root = Path(tmp) / "experiment"
            shutil.copytree(
                PILOT,
                root,
                ignore=shutil.ignore_patterns(".plugin_cache", "__pycache__", "runs"),
            )
            plan = root / "plans/luna-terra.json"
            scratch = root / "runs/luna-terra"
            original = root / "evaluations" / LUNA / "results/scores.json"
            saved_rows = json.loads(original.read_text())
            execute_plan(plan, evaluation_ids=[LUNA], parameters={"new_run": True})
            rows = json.loads(original.read_text())
            self.assertEqual(rows[: len(saved_rows)], saved_rows)
            self.assertEqual(len(rows), len(saved_rows) + 4)
            resumed = execute_plan(plan, evaluation_ids=[LUNA])
            self.assertEqual(
                resumed["evaluations"][LUNA]["stages"][0]["result"]["submitted"], 0
            )
            self.assertEqual(rows, json.loads(original.read_text()))
            self.assertFalse((scratch / "private").exists())
            shutil.rmtree(scratch)
            seen = inspect_plan(plan)["evaluations"][LUNA]["runs"]
            self.assertEqual(sum(r["observations"] for r in seen), len(rows))
            self.assertFalse(scratch.exists())
            self.assertEqual(
                sum(
                    e["stages"][0]["result"]["submitted"]
                    for e in execute_plan(plan, remaining=True)["evaluations"].values()
                ),
                0,
            )
            execute_plan(plan, evaluation_ids=[LUNA], parameters={"new_run": True})
            appended = json.loads(original.read_text())
            self.assertEqual(appended[: len(rows)], rows)
            self.assertEqual(len({r["id"] for r in appended}), len(rows) + 4)

            other = Path(tmp) / "override-results"
            other_scratch = Path(tmp) / "override-run"
            execute_plan(plan, other_scratch, results_dir=other)
            shared = json.loads((other / "scores.json").read_text())
            self.assertEqual(len(shared), 8)
            self.assertEqual({row["evaluation"] for row in shared}, {LUNA, TERRA})
            self.assertEqual(appended, json.loads(original.read_text()))
            shutil.rmtree(other_scratch)
            readback = inspect_plan(plan, results_dir=other)
            self.assertEqual(
                [
                    group["runs"][0]["observations"]
                    for group in readback["evaluations"].values()
                ],
                [4, 4],
            )

    def test_competing_remaining_executions_share_coverage(self):
        from concurrent.futures import ThreadPoolExecutor

        reply = SimpleNamespace(
            status="succeeded",
            output_text="0",
            error=None,
            final_messages=[
                {
                    "role": "assistant",
                    "metadata": {
                        "usage": {"total_tokens": 5},
                        "usage_effective_auth_mode": "api",
                        "usage_service_tier": "flex",
                    },
                }
            ],
        )
        invoke = Mock(
            side_effect=lambda prompt, **kw: SimpleNamespace(
                **{**vars(reply), "output_text": valid_wrong_answer(prompt)}
            )
        )
        plan = PILOT / "plans/luna-terra.json"
        with (
            TemporaryDirectory() as tmp,
            patch(
                "recallbench.workflow_runtime.connect",
                return_value=nullcontext(SimpleNamespace(run=invoke)),
            ),
            patch("recallbench.runner.RequestStartLimiter.wait"),
        ):
            root = Path(tmp)
            dest = root / "results"

            def run(name):
                return execute_plan(
                    plan,
                    root / name,
                    results_dir=dest,
                    evaluation_ids=[LUNA],
                    remaining=True,
                )

            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(run, ["first", "second"]))
            self.assertEqual(invoke.call_count, 4)
            self.assertEqual(len(json.loads((dest / "scores.json").read_text())), 4)
            self.assertEqual(
                {p.name for p in dest.iterdir() if p.is_file()},
                {"scores.json", "conditions.json"},
            )

    def test_interrupted_export_resumes_the_recorded_requests(self):
        reply = SimpleNamespace(
            status="succeeded",
            output_text="0",
            error=None,
            final_messages=[
                {
                    "role": "assistant",
                    "metadata": {
                        "usage": {"total_tokens": 5},
                        "usage_effective_auth_mode": "api",
                        "usage_service_tier": "flex",
                    },
                }
            ],
        )
        invoke = Mock(
            side_effect=lambda prompt, **kw: SimpleNamespace(
                **{**vars(reply), "output_text": valid_wrong_answer(prompt)}
            )
        )
        plan = PILOT / "plans/luna-terra.json"
        with (
            TemporaryDirectory() as tmp,
            patch(
                "recallbench.workflow_runtime.connect",
                return_value=nullcontext(SimpleNamespace(run=invoke)),
            ),
            patch("recallbench.runner.RequestStartLimiter.wait"),
        ):
            workspace = Path(tmp) / "interrupted"
            with (
                patch(
                    "recallbench.workflow_execute.score",
                    side_effect=RuntimeError("interrupted export"),
                ),
                self.assertRaisesRegex(RuntimeError, "interrupted export"),
            ):
                execute_plan(
                    plan,
                    workspace,
                    results_dir=Path(tmp) / "results",
                    evaluation_ids=[LUNA],
                )
            self.assertEqual(invoke.call_count, 4)
            result = execute_plan(
                plan,
                workspace,
                results_dir=Path(tmp) / "results",
                evaluation_ids=[LUNA],
            )
            self.assertEqual(
                result["evaluations"][LUNA]["stages"][0]["result"],
                {"state": "complete", "submitted": 0, "scheduled": 4},
            )
            self.assertEqual(invoke.call_count, 4)
