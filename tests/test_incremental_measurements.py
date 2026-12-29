"""Exercise plan edits, precise replacement, and report selection on the four-prompt pilot."""

import unittest
from contextlib import nullcontext
from pathlib import Path
from shutil import copytree, ignore_patterns
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from test_workflow_measurements import valid_wrong_answer

from recallbench.runner import json_write
from recallbench.workflow import read_json
from recallbench.workflow_execute import execute_plan
from recallbench.workflow_generation import GenerationWorkflow
from recallbench.workflow_plan import inspect_plan

PILOT = (
    Path(__file__).resolve().parents[1]
    / "benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot"
)
LUNA = "gpt-6-luna-medium"
TERRA = "gpt-6.1-terra-medium"
SOL = "gpt-6.1-sol-medium"


class IncrementalMeasurementsTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / "experiment"
        copytree(
            PILOT,
            self.root,
            ignore=ignore_patterns("runs", ".plugin_cache", "__pycache__"),
        )
        self.plan = self.root / "plans/luna-terra.json"
        self.invoke = Mock(
            return_value=SimpleNamespace(
                status="succeeded",
                output_text="0",
                error=None,
                final_messages=[
                    {
                        "role": "assistant",
                        "metadata": {
                            "usage": {"total_tokens": 4},
                            "usage_effective_auth_mode": "api",
                            "usage_service_tier": "flex",
                        },
                    }
                ],
            )
        )
        self.invoke.side_effect = lambda prompt, **kw: SimpleNamespace(
            **{
                **vars(self.invoke.return_value),
                "output_text": valid_wrong_answer(prompt),
            }
        )
        for mock in (
            patch(
                "recallbench.workflow_runtime.connect",
                return_value=nullcontext(SimpleNamespace(run=self.invoke)),
            ),
            patch("recallbench.runner.RequestStartLimiter.wait"),
        ):
            mock.start()
            self.addCleanup(mock.stop)

    def evaluate(self, count, **kwargs):
        before = self.invoke.call_count
        result = execute_plan(self.plan, **kwargs)
        self.assertEqual(self.invoke.call_count - before, count)
        return result

    def change_target(self, key, repeats):
        path = self.root / "evaluations" / key / "evaluation.json"
        v = read_json(path)
        v["execution"]["repeats"] = repeats
        json_write(path, v)

    def test_raise_repeat_target_extend_model_plan_append_prompt_and_filter_report(
        self,
    ):
        self.evaluate(0, remaining=True)
        for key in [LUNA, TERRA]:
            self.change_target(key, 3)
        self.evaluate(16, remaining=True)
        self.evaluate(0, remaining=True)
        original = self.root / "evaluations" / TERRA
        target = self.root / "evaluations" / SOL
        target.mkdir()
        (target / "crystal.json").write_bytes((original / "crystal.json").read_bytes())
        ev = read_json(original / "evaluation.json")
        ev.update(id=SOL, title="Sol")
        ev["execution"]["repeats"] = 1
        ev["runtime"]["overrides"]["model"] = "gpt-6.1-sol"
        json_write(target / "evaluation.json", ev)
        plan = read_json(self.plan)
        plan["evaluations"][SOL] = f"../evaluations/{SOL}/evaluation.json"
        json_write(self.plan, plan)
        self.evaluate(4, remaining=True)
        self.change_target(SOL, 3)
        self.evaluate(8, remaining=True)
        # Add a new seeded prompt through the actual render/analyze/group stages.
        recipe = self.root / "generation.json"
        config = read_json(recipe)
        points = config["stages"][0]["options"]["instances"]
        points.append({**points[0], "id": "extra-seed", "seed": points[0]["seed"] + 1})
        json_write(recipe, config)
        (self.root / "generation/freeze/groups.json").unlink()
        GenerationWorkflow.load(self.plan).prepare()
        self.evaluate(9, remaining=True)
        status = inspect_plan(self.plan)
        self.assertEqual(
            {e["target_measurements"] for e in status["evaluations"].values()}, {15}
        )
        self.assertTrue(
            all(not e["missing_measurements"] for e in status["evaluations"].values())
        )
        samples = read_json(self.root / "generation/freeze/samples.lock.json")
        path = self.root / "comparisons/subset.json"
        json_write(
            path,
            {
                "kind": "comparison",
                "id": "subset",
                "version": 1,
                "experiment": "../experiment.json",
                "sample_ids": [samples[0]["id"]],
            },
        )
        before = {
            p: p.read_bytes()
            for p in self.root.glob("evaluations/*/results/scores.json")
        }
        subset = inspect_plan(self.plan, comparison_path=path)["comparison"]
        self.assertEqual(subset["sample_ids"], [samples[0]["id"]])
        self.assertEqual(
            sum(r["correct"] + r["incorrect"] for r in subset["runs"][SOL]), 3
        )
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        self.evaluate(0, remaining=True)

    def test_answer_key_and_scorer_version_invalidate_only_affected_measurements(self):
        path = self.root / "generation/freeze/samples.lock.json"
        samples = read_json(path)
        samples[0]["answer"][0] = 999
        json_write(path, samples)
        # A grading-key edit creates a new cohort revision. This test has no bands.
        experiment = self.root / "experiment.json"
        cfg = read_json(experiment)
        del cfg["inputs"]["groups"]
        json_write(experiment, cfg)
        self.evaluate(2, remaining=True)
        cfg["scoring"]["revision"] = "reviewed-v2"
        json_write(experiment, cfg)
        self.evaluate(8, remaining=True)
        self.evaluate(0, remaining=True)

    def test_failed_replacement_preserves_answer_and_interrupted_replicate_resumes(
        self,
    ):
        path = self.root / "evaluations" / LUNA / "results/scores.json"
        rows = read_json(path)
        target = next(r for r in rows if r["correct"] is True)
        self.invoke.return_value.status = "failed"
        self.evaluate(1, evaluation_ids=[LUNA], parameters={"replace": target["id"]})
        self.assertNotIn("supersedes", read_json(path)[-1])
        self.evaluate(0, remaining=True)
        self.invoke.return_value.status = "succeeded"
        with (
            patch(
                "recallbench.workflow_execute.score",
                side_effect=RuntimeError("export interrupted"),
            ),
            self.assertRaisesRegex(RuntimeError, "interrupted"),
        ):
            execute_plan(self.plan, evaluation_ids=[LUNA], parameters={"new_run": True})
        self.evaluate(0, evaluation_ids=[LUNA])
        self.assertEqual(len(read_json(path)), len(rows) + 5)

    def test_replace_one_slot_and_invalidate_only_incompatible_conditions(self):
        path = self.root / "evaluations" / LUNA / "results/scores.json"
        original = read_json(path)
        target = next(r for r in original if r["correct"] is False)
        self.evaluate(1, evaluation_ids=[LUNA], parameters={"replace": target["id"]})
        new = read_json(path)
        self.assertEqual(new[:-1], original)
        self.assertEqual(new[-1]["supersedes"], target["id"])
        self.assertEqual(new[-1]["repeat"], target["repeat"])
        self.evaluate(0, remaining=True)
        status = inspect_plan(self.plan)["evaluations"][LUNA]
        self.assertEqual(status["coverage"]["observations"], len(original))
        self.assertEqual(status["coverage"]["unscored"], 1)
        with self.assertRaisesRegex(ValueError, "No active compatible"):
            self.evaluate(
                0, evaluation_ids=[LUNA], parameters={"replace": target["id"]}
            )
        config = self.root / "evaluations" / LUNA / "crystal.json"
        d = read_json(config)
        d["agents"]["api-flex-reason"]["system_message"] = "One changed instruction."
        json_write(config, d)
        self.evaluate(0, remaining=True)
        self.assertEqual(len(read_json(path)), len(new))
        self.assertEqual(len(read_json(path.with_name("conditions.json"))), 2)
