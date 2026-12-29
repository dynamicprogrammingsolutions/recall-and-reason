"""Exercise the same arithmetic repeat across different Crystal Lattice routes."""

import json
import shutil
import subprocess
import sys
import unittest
from contextlib import nullcontext
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from test_historical_cutoff import copy_cutoff_snapshot
from test_workflow_measurements import reply, valid_wrong_answer

from recallbench.runner import Reply, json_write, run_jobs
from recallbench.workflow import read_json
from recallbench.workflow_comparison import build_comparison
from recallbench.workflow_execute import execute_plan
from recallbench.workflow_merge import merge_plan
from recallbench.workflow_plan import inspect_plan
from recallbench.workflow_report import build_reports

ROOT = (
    Path(__file__).resolve().parents[1]
    / "benchmarks/arithmetic/shuffled-javascript/experiments"
)
KEY = "gpt-6-luna-medium"


class GridAgentTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.pilot = self.base / "pilot"
        shutil.copytree(
            ROOT / "structure-pilot",
            self.pilot,
            ignore=shutil.ignore_patterns("runs", "report", "__pycache__"),
        )
        self.plan = self.pilot / "plans/luna-terra.json"
        self.store = self.pilot / "evaluations" / KEY / "results"
        self.config = self.base / "external.json"
        data = read_json(ROOT / "historical-cutoff/crystal.json")
        data["providers"]["codex"].update(
            chatgpt_base_url="https://local.invalid/example", api_key="private-marker"
        )
        json_write(self.config, data)
        self.params = {"crystal": str(self.config), "agent": "codex-reason"}
        self.requests = []

        def answer(prompt, *, agent_id, overrides, **kwargs):
            self.requests.append((agent_id, overrides, prompt))
            response = reply(valid_wrong_answer(prompt), tier="default")
            if agent_id == "codex-reason":
                response.final_messages[0]["metadata"]["usage_effective_auth_mode"] = (
                    "chatgpt"
                )
            return response

        connector = patch(
            "recallbench.workflow_runtime.connect",
            return_value=nullcontext(SimpleNamespace(run=answer)),
        )
        self.connect = connector.start()
        self.addCleanup(connector.stop)
        limiter = patch("recallbench.runner.RequestStartLimiter.wait")
        limiter.start()
        self.addCleanup(limiter.stop)

    def run_grid(self, params, **kwargs):
        return execute_plan(
            self.plan, evaluation_ids=[KEY], parameters=params, **kwargs
        )["evaluations"][KEY]["stages"][0]["result"]

    def test_agent_only_condition_uses_custom_fields_and_reuses_original_scores(self):
        definition = self.store.parent / "evaluation.json"
        data = read_json(definition)
        data["condition_paths"] = {"model": "deployment", "effort": "options.level"}
        data["runtime"].pop("overrides")
        json_write(definition, data)
        crystal = definition.with_name("crystal.json")
        cfg = read_json(crystal)
        provider = cfg["providers"]["openai-flex"]
        provider.pop("reasoning_effort")
        provider.update(provider="other", options={"level": "medium"})
        agent = cfg["agents"]["api-flex-reason"]
        agent["deployment"] = agent.pop("model")
        json_write(crystal, cfg)
        self.assertEqual(self.run_grid({}, remaining=True)["submitted"], 0)
        other = self.base / "new"
        self.run_grid({}, results_dir=other, remaining=True)
        self.assertEqual(len(self.requests), 4)
        restrictions = {"disable_all_tools": True, "enable_web_search": False}
        self.assertTrue(all(call[1] == restrictions for call in self.requests))
        (record,) = read_json(other / "conditions.json").values()
        self.assertEqual(record["overrides"], restrictions)
        self.assertEqual(
            record["conditions"], {"model": "gpt-6-luna", "effort": "medium"}
        )
        joined = self.base / "joined"
        merge_plan(
            self.plan,
            evaluation_ids=[KEY],
            from_results=[self.store, other],
            results_dir=joined,
        )
        self.assertEqual(len(read_json(joined / "scores.json")), 9)
        self.assertEqual(
            self.run_grid({}, results_dir=joined, remaining=True)["submitted"], 0
        )
        agent["options"] = {"level": "high"}
        json_write(crystal, cfg)
        self.assertEqual(
            self.run_grid({}, results_dir=joined, remaining=True)["submitted"], 4
        )
        self.assertEqual(read_json(joined / "scores.json")[-1]["effort"], "high")

    def test_invalid_or_private_condition_paths_fail_before_submission(self):
        path = self.store.parent / "evaluation.json"
        data = read_json(path)
        data["runtime"]["overrides"].update(
            options={"missing": None}, api_key="private-marker"
        )
        for invalid in [
            None,
            "",
            "absent",
            "options",
            "options.missing",
            "api_key",
            "model..name",
        ]:
            with self.subTest(path=invalid):
                data["condition_paths"]["effort"] = invalid
                json_write(path, data)
                with self.assertRaisesRegex(
                    ValueError, "condition_paths.effort"
                ) as exc:
                    self.run_grid({}, remaining=True)
                self.assertNotIn("private-marker", str(exc.exception))
        self.assertFalse(self.requests)
        self.connect.assert_not_called()

    @unittest.skipUnless(
        find_spec("agent_terminal_app"), "requires Crystal Lattice SDK"
    )
    def test_sdk_includes_mixins_merge_and_model_variant_use_request_settings(self):
        path = self.store.parent / "evaluation.json"
        data = read_json(path)
        data["condition_paths"] = {"model": "deployment", "effort": "options.level"}
        json_write(
            self.base / "provider.json",
            {
                "provider": "custom",
                "options": {"level": "low"},
                "api_key": "private-marker",
            },
        )
        json_write(
            self.config,
            {
                "mixins": {"shared": {"deployment": "small"}},
                "providers": {"local": {"$include": "provider.json"}},
                "agents": {
                    "codex-reason": {
                        "provider": "local",
                        "mixin_refs": ["shared"],
                        "$merge": "deep",
                        "options": {"detail": "short"},
                        "$variants": [
                            {
                                "$when": {"deployment": "large"},
                                "options": {"level": "high"},
                            }
                        ],
                    }
                },
            },
        )
        for overrides, model, effort in [
            ({}, "small", "low"),
            ({"deployment": "large"}, "large", "high"),
            (
                {"deployment": "large", "options": {"level": "medium"}},
                "large",
                "medium",
            ),
        ]:
            data["runtime"]["overrides"] = overrides
            json_write(path, data)
            info = inspect_plan(self.plan, evaluation_ids=[KEY], parameters=self.params)
            self.assertNotIn("private-marker", json.dumps(info))
            self.assertEqual(
                info["evaluations"][KEY]["conditions"],
                {"model": model, "effort": effort},
            )
            self.run_grid(
                self.params, results_dir=self.base / "dynamic", remaining=True
            )
            self.assertEqual(
                self.requests[-1][1],
                {**overrides, "disable_all_tools": True, "enable_web_search": False},
            )
        self.assertEqual(len(self.requests), 12)
        self.assertNotIn(
            "private-marker", (self.base / "dynamic/conditions.json").read_text()
        )

    @unittest.skipUnless(
        find_spec("agent_terminal_app"), "requires Crystal Lattice SDK"
    )
    def test_agent_condition_can_come_from_crystal_dotenv(self):
        path = self.store.parent / "evaluation.json"
        data = read_json(path)
        data["runtime"].pop("overrides")
        json_write(path, data)
        config = read_json(self.config)
        config["agents"]["codex-reason"]["model"] = "${env:GRID_FIXTURE_MODEL}"
        json_write(self.config, config)
        (self.base / ".env").write_text("GRID_FIXTURE_MODEL=from-config-dir\n")
        info = inspect_plan(self.plan, evaluation_ids=[KEY], parameters=self.params)
        self.assertEqual(
            info["evaluations"][KEY]["conditions"],
            {"model": "from-config-dir", "effort": "low"},
        )
        self.connect.assert_not_called()

    def test_unscored_retry_on_another_route_and_new_run_modes(self):
        target = self.base / "separate"
        self.connect.return_value = nullcontext(
            SimpleNamespace(
                run=lambda *args, **kw: SimpleNamespace(
                    status="failed",
                    output_text="",
                    error="interrupted",
                    final_messages=[],
                )
            )
        )
        outcome = self.run_grid({}, results_dir=target, remaining=True)
        self.assertEqual(outcome["state"], "unscored-attempts")
        self.connect.return_value = nullcontext(
            SimpleNamespace(run=lambda prompt, **kw: reply(valid_wrong_answer(prompt)))
        )
        result = self.run_grid(
            {**self.params, "retry_unscored": True}, results_dir=target
        )
        self.assertEqual(result["submitted"], 4)
        self.assertEqual(
            self.run_grid({"retry_unscored": True}, results_dir=target)["submitted"], 0
        )
        self.assertEqual(
            self.run_grid({"new_run": True}, results_dir=target)["submitted"], 4
        )
        self.assertEqual(len(read_json(target / "scores.json")), 12)
        with self.assertRaisesRegex(ValueError, "Choose one"):
            self.run_grid({"new_run": True}, remaining=True)

    def test_select_agent_file_and_both_in_cli_without_credentials(self):
        h = self.base / "historical-cutoff"
        copy_cutoff_snapshot(h)
        for args in [
            [],
            ['agent="api-standard-reason"'],
            ['agent="codex-reason"'],
            ['crystal="external.json"'],
            ['agent="api-flex-reason"', 'crystal="external.json"'],
        ]:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "recallbench.workflow",
                    "inspect",
                    "--plan",
                    h / "plans/medium.json",
                    *(v for a in args for v in ("--param", a)),
                ],
                cwd=self.base,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertNotIn("private-marker", result.stdout)
            entries = json.loads(result.stdout)["evaluations"]
            self.assertEqual(len(entries), 14)
            self.assertEqual(
                sum(len(x["missing_measurements"]) for x in entries.values()), 80
            )
            for k, e in entries.items():
                self.assertEqual(k, e["conditions"]["model"] + "-medium")
                self.assertEqual(
                    e["runtime"]["overrides"]["model"], e["conditions"]["model"]
                )
                if args and args[0].startswith("agent="):
                    self.assertEqual(
                        e["runtime"]["agent"], json.loads(args[0].split("=", 1)[1])
                    )
        with self.assertRaisesRegex(ValueError, "not declared"):
            self.run_grid({"agent": "typo"}, remaining=True)
        with self.assertRaisesRegex(ValueError, "Unknown grid parameters"):
            self.run_grid({"agnet": "typo"}, remaining=True)
        self.connect.assert_not_called()

    def test_default_and_alternate_cli_agent_share_coverage(self):
        path = self.store.parent / "crystal.json"
        data = read_json(self.config)
        data["plugins"] = []
        for provider in data["providers"].values():
            provider["provider"] = "offline-no-provider"
        json_write(self.config, data)
        shutil.copyfile(self.config, path)
        before = (self.store / "scores.json").read_bytes()
        for params in (
            [],
            ["--param", 'agent="codex-reason"'],
            ["--param", 'crystal="external.json"'],
            ["--param", 'agent="api-standard-reason"'],
        ):
            # Run outside the checkout with no available provider credentials.
            args = [
                sys.executable,
                "-m",
                "recallbench.workflow",
                "execute",
                "--plan",
                self.plan,
                "--evaluation",
                KEY,
                "--remaining",
                *params,
            ]
            result = subprocess.run(
                args, cwd=self.base, text=True, capture_output=True, check=True
            )
            self.assertEqual(
                json.loads(result.stdout)["evaluations"][KEY]["stages"][0]["result"][
                    "submitted"
                ],
                0,
            )
        self.assertEqual((self.store / "scores.json").read_bytes(), before)

    def test_route_change_reuses_then_replaces_and_rebuilds_offline(self):
        scores = self.store / "scores.json"
        original = read_json(scores)
        self.run_grid(self.params, remaining=True)
        self.connect.assert_not_called()
        target = next(r for r in original if r["correct"] is False)
        self.run_grid({**self.params, "replace": target["id"]})
        self.assertEqual(len(self.requests), 1)
        agent, overrides, _ = self.requests[0]
        self.assertEqual(agent, "codex-reason")
        self.assertEqual(
            overrides,
            dict(
                model="gpt-6-luna",
                reasoning_effort="medium",
                disable_all_tools=True,
                enable_web_search=False,
            ),
        )
        self.assertEqual(self.connect.call_args.args[0], self.config)
        rows = read_json(scores)
        self.assertEqual(rows[:-1], original)
        self.assertEqual(rows[-1]["supersedes"], target["id"])
        self.assertEqual(
            rows[-1]["measurement_revision"],
            inspect_plan(self.plan)["evaluations"][KEY]["measurement_revision"],
        )
        self.assertNotEqual(
            rows[-1]["condition_revision"], target["condition_revision"]
        )
        self.assertNotIn("private-marker", (self.store / "conditions.json").read_text())
        self.assertNotIn("local.invalid", (self.store / "conditions.json").read_text())
        self.config.unlink()
        shutil.rmtree(self.pilot / "runs")
        self.run_grid({}, remaining=True)
        self.assertEqual(len(self.requests), 1)
        standalone = Path(build_reports(self.plan, evaluations=[KEY])[KEY])
        definition = self.pilot / "comparisons/luna-terra/comparison.json"
        config = read_json(definition)
        config.pop("runs")
        json_write(definition, config)
        summary = build_comparison(self.plan, definition)
        for report in (standalone, summary):
            text = report.read_text()
            for evidence in (
                "api / flex",
                "chatgpt / default",
                "codex-reason",
                "api-flex-reason",
                "endpoint fingerprints",
                "Effective effort unavailable",
            ):
                self.assertIn(evidence, text)
            self.assertNotIn("private-marker", text)
        self.assertEqual(
            len(
                read_json(standalone.parent / "report-inputs.json")[
                    "condition_revisions"
                ]
            ),
            2,
        )

    def test_same_repeat_in_two_stores_merges_once_per_observation(self):
        other = self.base / "second"
        joined = self.base / "merged"
        self.run_grid(self.params, results_dir=other, remaining=True)
        self.assertEqual(len(self.requests), 4)

        def merge_stores():
            return merge_plan(
                self.plan,
                evaluation_ids=[KEY],
                from_results=[self.store, other],
                results_dir=joined,
            )

        merge_stores()
        self.assertEqual(merge_stores()["files_written"], 0)
        self.assertEqual(len(read_json(joined / "scores.json")), 9)
        self.assertEqual(len(read_json(joined / "conditions.json")), 2)
        self.run_grid({}, results_dir=joined, remaining=True)
        self.assertEqual(len(self.requests), 4)
        with self.assertRaisesRegex(ValueError, "Independent measurements overlap"):
            build_reports(self.plan, evaluations=[KEY], results_dir=joined)
        path = self.store.parent / "evaluation.json"
        doc = read_json(path)
        doc["execution"]["repeats"] = 2
        json_write(path, doc)
        self.run_grid({}, results_dir=joined, remaining=True)
        self.assertEqual(len(self.requests), 8)
        self.assertEqual(
            [r["repeat"] for r in read_json(joined / "scores.json")[-4:]], [2] * 4
        )

    def test_partial_journal_survives_adding_another_plan_entry(self):
        target = self.base / "partial"
        plan = read_json(self.plan)
        other = plan["evaluations"].pop("gpt-6.1-terra-medium")
        json_write(self.plan, plan)

        def interrupt(jobs, *args, **kwargs):
            run_jobs(jobs[:2], *args, **kwargs)
            raise InterruptedError

        with (
            patch("recallbench.workflow_runtime.run_jobs", side_effect=interrupt),
            self.assertRaises(InterruptedError),
        ):
            self.run_grid({}, remaining=True, results_dir=target)
        pending = next((self.pilot / "runs").rglob("pending.json"))
        invocation = pending.parent.name
        self.assertEqual(len(self.requests), 2)
        plan["evaluations"]["gpt-6.1-terra-medium"] = other
        json_write(self.plan, plan)

        result = self.run_grid({}, remaining=True, results_dir=target)
        self.assertEqual(result["submitted"], 2)
        self.assertEqual(len(self.requests), 4)
        self.assertEqual(len({prompt for _, _, prompt in self.requests}), 4)
        rows = read_json(target / "scores.json")
        self.assertEqual(len(rows), 4)
        self.assertEqual({row["invocation"] for row in rows}, {invocation})
        self.assertFalse(pending.exists())
        self.assertEqual(
            self.run_grid({}, remaining=True, results_dir=target)["submitted"], 0
        )

    def test_custom_run_recovery_checks_its_own_selection_and_preserves_source(self):
        self.plan = self.pilot / "plans/manual-skips.json"
        key = "gpt-6-sol-medium"
        target = self.base / "custom"

        def run():
            return execute_plan(
                self.plan, evaluation_ids=[key], remaining=True, results_dir=target
            )

        with (
            patch("recallbench.workflow_execute.score", side_effect=InterruptedError),
            self.assertRaises(InterruptedError),
        ):
            run()
        manifest = next((self.pilot / "runs").rglob("invocation.json"))
        original = read_json(manifest)
        count = len(self.requests)
        self.assertGreater(count, 0)
        plan = read_json(self.plan)
        plan["evaluations"].pop(KEY)
        skip = plan["evaluations"][key]["run"]["options"]["skip"]
        decision = skip.pop("assume_pass")
        json_write(self.plan, plan)
        run()
        rows = read_json(target / "scores.json")
        self.assertEqual(len(rows), len(self.requests))
        self.assertGreater(len(rows), count)
        earlier = [r for r in rows if r["invocation"] == manifest.parent.parent.name]
        self.assertEqual(len(earlier), count)
        self.assertEqual(read_json(manifest), original)
        skip["assume_pass"] = decision
        json_write(self.plan, plan)
        self.assertEqual(
            run()["evaluations"][key]["stages"][0]["result"]["submitted"], 0
        )

    def test_partial_legacy_login_batch_switches_to_api_and_retries_only_gaps(self):
        target = self.base / "switch"
        login = self.params
        api = {**login, "agent": "api-flex-reason"}

        def interrupt(jobs, backend, journal, **kw):
            run_jobs(jobs[:1], backend, journal, **kw)
            run_jobs(
                jobs[1:2], lambda job: Reply("failed", "", "unavailable"), journal, **kw
            )
            raise InterruptedError

        with (
            patch("recallbench.workflow_runtime.run_jobs", side_effect=interrupt),
            self.assertRaises(InterruptedError),
        ):
            self.run_grid(login, remaining=True, results_dir=target)
        pending = next((self.pilot / "runs").rglob("pending.json"))
        path = pending.parent.parent / "execution.json"
        ledger = read_json(path)
        json_write(
            path,
            {
                key: ledger[key]
                for key in ("id", "inputs", "plan_sha256", "source_sha256")
            },
        )
        previous_prompt = self.requests[0][2]
        result = self.run_grid(api, remaining=True, results_dir=target)
        self.assertEqual(result["submitted"], 3)
        self.assertNotIn(previous_prompt, [x[2] for x in self.requests[1:]])
        rows = read_json(target / "scores.json")
        old = [r for r in rows if r["invocation"] == ledger["id"]]
        self.assertEqual(len(old), 2)
        self.assertEqual(sum(r["correct"] is None for r in old), 1)
        self.assertEqual(sum(r["correct"] is not None for r in rows), 4)
        catalog = read_json(target / "conditions.json")
        self.assertEqual(
            {catalog[r["condition_revision"]]["agent"] for r in old}, {login["agent"]}
        )
        self.assertEqual(
            {catalog[r["condition_revision"]]["agent"] for r in rows if r not in old},
            {api["agent"]},
        )
        self.assertFalse(pending.exists())
        self.assertEqual(
            self.run_grid(api, remaining=True, results_dir=target)["submitted"], 0
        )

    def test_interrupt_binds_original_route_and_substantive_changes_invalidate(self):
        with (
            patch("recallbench.workflow_execute.score", side_effect=InterruptedError),
            self.assertRaises(InterruptedError),
        ):
            self.run_grid({**self.params, "new_run": True})
        self.assertEqual(len(self.requests), 4)
        self.assertEqual(self.run_grid({}, remaining=True)["submitted"], 0)
        self.run_grid(self.params, remaining=True)
        self.assertEqual(len(self.requests), 4)
        data = read_json(self.config)
        data["providers"]["codex"]["chatgpt_base_url"] = "https://other.invalid/example"
        json_write(self.config, data)
        self.run_grid(self.params, remaining=True)
        self.assertEqual(len(self.requests), 4)
        data["agents"]["codex-reason"]["request_options"] = {"temperature": 0.5}
        json_write(self.config, data)
        self.run_grid(self.params, remaining=True)
        self.assertEqual(len(self.requests), 8)
        self.run_grid(self.params, remaining=True)
        self.assertEqual(len(self.requests), 8)
        data["agents"]["codex-reason"]["system_message"] = "Changed instruction."
        json_write(self.config, data)
        self.run_grid(self.params, remaining=True)
        self.assertEqual(len(self.requests), 8)
