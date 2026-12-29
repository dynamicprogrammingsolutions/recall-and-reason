"""Exercise the complete plan path offline, substituting only the hosted runtime."""

import shutil
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from test_workflow_generation import OrderedWorkflowCase

from recallbench.runner import json_write
from recallbench.workflow import digest, read_json
from recallbench.workflow_execute import execute_plan

TABLE = "table-medium"
JS = "javascript-medium"


def valid_wrong_answer(prompt):
    """A wrong arithmetic answer with the requested number of values."""
    line = next(
        (line for line in prompt.splitlines() if line.startswith("console.log(")), None
    )
    if line is None:
        line = next(line for line in prompt.splitlines() if line.startswith("Row |"))
        count = line.count("|")
    else:
        count = line.count('","') + 1
    return ",".join(["-1"] * count)


def reply(text, tier="flex"):
    return SimpleNamespace(
        status="succeeded",
        output_text=text,
        error=None,
        final_messages=[
            {
                "role": "assistant",
                "metadata": {
                    "usage": {
                        "total_tokens": 33,
                        "input_tokens": 22,
                        "output_tokens": 11,
                    },
                    "usage_turn_reasoning_tokens_cumulative": 7,
                    "usage_effective_auth_mode": "api",
                    "usage_service_tier": tier,
                    "usage_turn_cost_cumulative": 0.0004,
                },
            }
        ],
    )


class OrderedMeasurementTests(OrderedWorkflowCase):
    def setUp(self):
        super().setUp()
        self.cli("prepare")
        self.invoke = Mock(side_effect=[reply("0,1,4,0"), reply("1,1,1,1")])
        connector = patch(
            "recallbench.workflow_runtime.connect",
            return_value=nullcontext(SimpleNamespace(run=self.invoke)),
        )
        self.connect = connector.start()
        self.addCleanup(connector.stop)

    def results(self, key):
        return self.root / "evaluations" / key / "results"

    def test_scored_execution_and_remaining_after_workspace_removal(self):
        execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        execute_plan(self.plan, remaining=True)
        self.assertEqual(self.invoke.call_count, 2)
        for i, key in enumerate((TABLE, JS)):
            result = self.results(key)
            prompt = (result / "render/prompt.txt").read_text()
            metadata = read_json(result / "render/presentation.json")
            call = self.invoke.call_args_list[i]
            self.assertEqual(call.args, (prompt,))
            self.assertEqual(call.kwargs["agent_id"], "api-flex-reason")
            self.assertEqual(call.kwargs["timeout"], 900)
            self.assertEqual(call.kwargs["persistence"], "ephemeral")
            self.assertEqual(
                call.kwargs["overrides"],
                {
                    "model": "gpt-6-luna",
                    "reasoning_effort": "medium",
                    "disable_all_tools": True,
                    "enable_web_search": False,
                },
            )
            observations = read_json(result / "execute/observations.json")
            scores = read_json(result / "score/scores.json")
            self.assertEqual(len(observations), 1)
            self.assertEqual(len(scores), 1)
            row = scores[0]
            self.assertEqual(row["correct"], key == TABLE)
            self.assertEqual(row["id"], observations[0]["id"])
            self.assertEqual(row["input_sha256"], metadata["puzzle_sha256"])
            self.assertEqual(row["presentation"], metadata["presentation"])
            self.assertEqual(row["prompt_sha256"], digest(prompt.encode()))
            self.assertEqual(
                (row["reasoning_tokens"], row["estimated_cost_usd"]), (7, "0.0004")
            )
            self.assertEqual((row["auth_mode"], row["service_tier"]), ("api", "flex"))
            self.assertIn(
                row["condition_revision"], read_json(result / "score/conditions.json")
            )
            for record in [*observations, *scores]:
                self.assertFalse(
                    {"prompt", "response", "error", "answer", "messages"} & set(record)
                )
        shutil.rmtree(self.root / "runs")
        self.connect.reset_mock()
        execute_plan(self.plan, remaining=True)
        self.connect.assert_not_called()
        self.assertFalse((self.root / "runs").exists())

    def test_stopping_after_submission_resumes_scoring_and_extends_repeats(self):
        execute_plan(self.plan, evaluation_ids=[TABLE], through="execute")
        self.assertFalse((self.results(TABLE) / "score/scores.json").exists())
        execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        self.assertEqual(self.invoke.call_count, 1)
        config = self.results(TABLE).parent / "evaluation.json"
        data = read_json(config)
        data["execution"]["repeats"] = 2
        json_write(config, data)
        execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        self.assertEqual(self.invoke.call_count, 2)
        self.assertEqual(
            [x["repeat"] for x in read_json(self.results(TABLE) / "score/scores.json")],
            [1, 2],
        )

    def test_pending_batch_cannot_be_scored_under_a_changed_condition(self):
        execute_plan(self.plan, evaluation_ids=[TABLE], through="execute")
        config = self.results(TABLE).parent / "evaluation.json"
        original = read_json(config)
        changed = read_json(config)
        changed["execution"]["expected_service_tier"] = "standard"
        json_write(config, changed)
        with self.assertRaisesRegex(ValueError, "Pending trial has different inputs"):
            execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        self.assertFalse((self.results(TABLE) / "score/scores.json").exists())
        json_write(config, original)
        execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        self.assertEqual(self.invoke.call_count, 1)
        self.assertEqual(len(read_json(self.results(TABLE) / "score/scores.json")), 1)

    def test_fresh_grid_invocations_append_independent_attempts(self):
        for _ in range(2):
            execute_plan(self.plan, evaluation_ids=[TABLE])
        scores = read_json(self.results(TABLE) / "score/scores.json")
        observations = read_json(self.results(TABLE) / "execute/observations.json")
        self.assertEqual(len({r["invocation"] for r in scores}), 2)
        self.assertEqual([r["id"] for r in scores], [r["id"] for r in observations])
        self.assertEqual([r["correct"] for r in scores], [True, False])
        execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        self.assertEqual(self.invoke.call_count, 2)

    def test_interrupted_export_replays_journal_without_repeating_request(self):
        from recallbench.workflow_results import append_measurements

        def fail_after_write(*args):
            append_measurements(*args)
            raise InterruptedError("interrupted after score append")

        with patch(
            "recallbench.workflow_measurements.append_measurements",
            side_effect=fail_after_write,
        ):
            with self.assertRaises(InterruptedError):
                execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        self.assertEqual(self.invoke.call_count, 1)
        self.assertEqual(len(read_json(self.results(TABLE) / "score/scores.json")), 1)
        self.assertEqual(
            len(read_json(self.results(TABLE) / "execute/observations.json")), 1
        )

    def test_paired_grid_reuses_another_route_and_keeps_real_attempts(self):
        self.invoke.side_effect = [reply("0,1,4,0"), reply("1,1,1,1", tier="default")]
        execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        config = (
            Path(__file__).resolve().parents[1]
            / "benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/crystal.json"
        )
        params = {"crystal": str(config), "agent": "api-standard-reason"}
        execute_plan(
            self.plan, evaluation_ids=[TABLE], remaining=True, parameters=params
        )
        self.assertEqual(self.invoke.call_count, 1)
        execute_plan(self.plan, evaluation_ids=[TABLE], parameters=params)
        self.assertEqual(
            self.invoke.call_args.kwargs["agent_id"], "api-standard-reason"
        )
        self.assertNotIn(
            "enable_flex_processing", self.invoke.call_args.kwargs["overrides"]
        )
        execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        self.assertEqual(self.invoke.call_count, 2)
        rows = read_json(self.results(TABLE) / "score/scores.json")
        self.assertEqual(len({r["condition_revision"] for r in rows}), 2)
        self.assertEqual(len({r["measurement_revision"] for r in rows}), 1)
        self.cli(
            "report", "--report", "accuracy", "--stage", f"evaluations/{TABLE}/score"
        )
        (entry,) = read_json(self.results(TABLE) / "score/reports/accuracy/data.json")[
            "evaluations"
        ]
        self.assertEqual(entry["agents"], ["api-flex-reason", "api-standard-reason"])
        self.assertEqual((entry["attempts"], entry["covered"]), (2, 1))

    def test_paired_grid_accepts_an_sdk_resolved_agent(self):
        from importlib.util import find_spec

        if not find_spec("agent_terminal_app"):
            self.skipTest("requires Crystal Lattice SDK")
        path = self.results(TABLE).parent / "crystal.json"
        crystal = read_json(path)
        crystal["agents"]["api-flex-reason"]["$merge"] = {"deep": ["request_options"]}
        json_write(path, crystal)
        for _ in range(2):
            execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        self.invoke.assert_called_once()
        rows = read_json(self.results(TABLE) / "score/scores.json")
        self.assertEqual(
            (rows[0]["model"], rows[0]["effort"]), ("gpt-6-luna", "medium")
        )

    def test_default_agent_fields_supply_paired_measurement_and_report(self):
        config = self.results(TABLE).parent / "evaluation.json"
        data = read_json(config)
        data["runtime"].pop("overrides")
        data["condition_paths"] = {"model": "deployment", "effort": "inference.level"}
        json_write(config, data)
        path = config.with_name("crystal.json")
        crystal = read_json(path)
        agent = crystal["agents"][data["runtime"]["agent"]]
        agent.update(deployment="other", inference={"level": "deep"})
        json_write(path, crystal)
        for _ in range(2):
            execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        self.invoke.assert_called_once()
        self.assertEqual(
            self.invoke.call_args.kwargs["overrides"],
            {"disable_all_tools": True, "enable_web_search": False},
        )
        self.cli(
            "report", "--report", "accuracy", "--stage", f"evaluations/{TABLE}/score"
        )
        (row,) = read_json(self.results(TABLE) / "score/reports/accuracy/data.json")[
            "evaluations"
        ]
        self.assertEqual(
            (row["model"], row["requested_effort"], row["covered"]),
            ("other", "deep", 1),
        )

    def test_changed_agent_condition_invalidates_only_its_measurement(self):
        execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        config = self.results(TABLE).parent / "evaluation.json"
        data = read_json(config)
        data["runtime"]["overrides"]["reasoning_effort"] = "low"
        json_write(config, data)
        execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        scores = read_json(self.results(TABLE) / "score/scores.json")
        self.assertEqual([r["effort"] for r in scores], ["medium", "low"])
        self.assertEqual(len({r["condition_revision"] for r in scores}), 2)

    def test_route_failure_keeps_attempt_and_only_retries_the_open_measurement(self):
        path = self.results(TABLE).parent / "evaluation.json"
        config = read_json(path)
        config["execution"]["expected_service_tier"] = "flex"
        json_write(path, config)
        self.invoke.side_effect = [reply("0,1,4,0", tier="default"), reply("0,1,4,0")]
        with self.assertRaisesRegex(RuntimeError, "Unscored"):
            execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        execute_plan(self.plan, evaluation_ids=[TABLE], remaining=True)
        scores = read_json(self.results(TABLE) / "score/scores.json")
        self.assertEqual([r["correct"] for r in scores], [None, True])
        self.assertEqual(scores[0]["status"], "unexpected_route")
        self.assertEqual(len({r["id"] for r in scores}), 2)

    def test_through_is_validated_across_all_selected_entries_before_execution(self):
        other = self.results(JS).parent / "evaluation.json"
        config = read_json(other)
        config["stages"] = config["stages"][:1]
        json_write(other, config)
        with self.assertRaisesRegex(ValueError, "Unknown stage"):
            execute_plan(self.plan, through="execute")
        self.assertFalse(self.results(TABLE).exists())
        self.connect.assert_not_called()

    def test_interrupted_pair_restarts_the_pair_and_keeps_each_observation(self):
        example = Path(__file__).resolve().parents[1] / "examples/ordered-pair"
        root = self.outside / "pair"
        shutil.copytree(
            example, root, ignore=shutil.ignore_patterns("evaluations", "__pycache__")
        )
        plan = root / "plan.json"
        ledger = root / "evaluations/local-pair/results/trial/trials.json"

        def stop_after_first(path, rows):
            json_write(path, rows)
            raise InterruptedError("stopped after first durable call")

        with patch("recallbench.workflow.json_write", side_effect=stop_after_first):
            with self.assertRaises(InterruptedError):
                execute_plan(plan, remaining=True)
        self.assertEqual(len(read_json(ledger)[0]["calls"]), 1)
        self.plan = plan
        self.cli("execute", "--remaining")
        trials = read_json(ledger)
        self.assertEqual([len(t["calls"]) for t in trials], [1, 2])
        calls = [c for t in trials for c in t["calls"]]
        recipe = read_json(root / "generation.json")
        prefix = recipe["prefix"]
        requests = [f"{prefix}\n{suffix}".encode() for suffix in recipe["suffixes"]]
        self.assertEqual(
            [c["request_sha256"] for c in calls],
            [digest(r) for r in [requests[0], *requests]],
        )
        self.assertEqual(
            [c["reused_prefix_bytes"] for c in calls], [0, 0, len(prefix.encode())]
        )
        self.assertEqual(
            sum(c["input_bytes"] for c in calls),
            2 * len(requests[0]) + len(requests[1]),
        )
        self.cli("execute", "--remaining")
        self.assertEqual(read_json(ledger), trials)
        self.connect.assert_not_called()
