"""Exercise the balanced plans through production scheduling, scoring and CLI reporting."""

import json
import shutil
import subprocess
import sys
import unittest
from collections import Counter
from contextlib import nullcontext
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from test_historical_cutoff import STUDY, copy_cutoff_snapshot
from test_workflow_measurements import reply, valid_wrong_answer

from gridbench.workflow import read_csv
from recallbench.runner import json_write
from recallbench.workflow import digest, read_json
from recallbench.workflow_comparison import build_comparison
from recallbench.workflow_execute import execute_plan
from recallbench.workflow_generation import GenerationWorkflow
from recallbench.workflow_plan import inspect_plan
from recallbench.workflow_report import build_reports


class CombinedCutoffTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "study"

        copy_cutoff_snapshot(self.root)
        self.plan = self.root / "plans/combined.json"
        self.medium = self.root / "plans/medium.json"
        self.full = self.root / "plans/full-coverage.json"
        self.samples = {
            x["id"]: x
            for x in read_json(self.root / "generation/extended/samples.lock.json")
        }
        self.groups = {
            g["id"]: g["sample_ids"]
            for d in read_json(self.root / "generation/extended/groups.json")[
                "dimensions"
            ]
            if d["id"] == "cohort"
            for g in d["groups"]
        }
        self.invocations = []

        def answer(prompt, *, agent_id, overrides, **kwargs):
            self.invocations.append(
                (
                    overrides["model"],
                    overrides["request_options"]["reasoning_effort"]
                    if agent_id == "glm-zai"
                    else overrides[
                        "anthropic_reasoning_effort"
                        if agent_id in {"claude-api", "claude-login"}
                        else "reasoning_effort"
                    ],
                    agent_id,
                    digest(prompt.encode()),
                )
            )
            if agent_id == "glm-zai":
                self.assertNotIn("reasoning_effort", overrides)
            self.assertTrue(overrides["disable_all_tools"])
            self.assertFalse(overrides["enable_web_search"])
            result = reply(
                valid_wrong_answer(prompt),
                tier="flex" if agent_id == "api-flex-reason" else "default",
            )
            if agent_id == "codex-reason":
                result.final_messages[0]["metadata"]["usage_effective_auth_mode"] = (
                    "chatgpt"
                )
            return result

        for mock in [
            patch(
                "recallbench.workflow_runtime.connect",
                return_value=nullcontext(SimpleNamespace(run=answer)),
            ),
            patch("recallbench.runner.RequestStartLimiter.wait"),
        ]:
            mock.start()
            self.addCleanup(mock.stop)

    def request_hash(self, entry, sample_id):
        sample = self.samples[sample_id]
        templates = entry.get("request_templates", {}).get("evaluate", {})
        text = templates.get("user_message", "{prompt}").format(
            prompt=sample["prompt"],
            program=sample["prompt"].partition("\n\n")[2],
            expected_count=len(sample["answer"]),
        )
        return digest(text.encode())

    def cli(self, plan, *args):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "recallbench.workflow",
                "report",
                "--plan",
                plan,
                *args,
            ],
            cwd=self.base,
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(result.stdout)

    def without_plots(self):
        for path in [
            *(self.root / "reports").glob("extended-*.json"),
            self.root / "reports/combined-summary.json",
        ]:
            profile = read_json(path)
            profile["stages"]["report"]["options"]["charts"] = []
            json_write(path, profile)

    def test_union_matches_both_revisions_and_recreates_five_per_band(self):
        dest = self.root / "generation/extended"
        shutil.rmtree(dest)
        GenerationWorkflow.load(self.plan).prepare()
        for name in (
            "samples.lock.json",
            "metrics.json",
            "groups.json",
            "stage-analyze.json",
        ):
            self.assertEqual(
                (dest / name).read_bytes(),
                (STUDY / "generation/extended" / name).read_bytes(),
            )
        self.assertEqual(
            list(self.samples.values())[:77],
            read_json(self.root / "generation/freeze/samples.lock.json"),
        )
        self.assertEqual(len(self.samples), 80)
        self.assertEqual(
            set(self.groups["matched"]),
            set(self.groups["sol"])
            & set(self.groups["balanced"])
            & set(self.groups["cutoff"]),
        )
        self.assertEqual(len(self.groups["matched"]), 37)
        self.assertEqual(
            len(set(self.groups["balanced"]) - set(self.groups["cutoff"])), 3
        )
        dimensions = read_json(dest / "groups.json")["dimensions"]
        bands = next(d["groups"] for d in dimensions if d["id"] == "effective-work")
        self.assertEqual(
            [len(set(b["sample_ids"]) & set(self.groups["balanced"])) for b in bands],
            [5] * 8,
        )

    def test_normative_efficiency_counts_work_only_for_eligible_correct_repeats(self):
        from gridbench.cutoff_report import token_efficiency, metric_groups
        from gridbench.workflow_report import WORK

        metrics = {"a": {WORK: 64}, "b": {WORK: 128}}
        rows = [
            {"sample_id": sample, "correct": grade, "reasoning_tokens": tokens}
            for sample, grade, tokens in [
                ("a", True, 0),
                ("a", True, 64),
                ("b", True, 32),
                ("b", True, None),
                ("a", False, 256),
                ("a", None, 512),
            ]
        ]
        self.assertEqual(
            token_efficiency(rows, metrics),
            {
                "correct_reasoning_tokens": 96,
                "eligible_normative_actions": 256,
                "tokens_per_normative_action": 96 / 256,
            },
        )
        self.assertIsNone(
            token_efficiency(rows[3:], metrics)["tokens_per_normative_action"]
        )
        dimension = {"actions": {"metric": WORK, "edges": [64, 128, 256]}}
        groups = metric_groups(metrics, metrics, dimension)["actions"]["groups"]
        self.assertEqual([g["sample_ids"] for g in groups], [["a"], ["b"]])

    def select_original_panel(self):
        """Keep the 17-entry coverage fixture independent of later plan additions."""
        plan = read_json(self.plan)
        ids = set(read_json(self.full)["evaluations"]) | {
            "glm-5.4-high",
            "gpt-6.3-astra-medium",
        }
        plan["evaluations"] = {
            key: entry for key, entry in plan["evaluations"].items() if key in ids
        }
        json_write(self.plan, plan)

    def test_compact_summary_preserves_score_denominators_and_hides_diagnostics(self):
        self.select_original_panel()
        self.without_plots()
        report = build_comparison(
            self.plan, self.root / "comparisons/combined/comparison.json"
        )
        text = report.read_text()
        header = next(
            line for line in text.splitlines() if line.startswith("| Evaluation |")
        )
        self.assertIn("Scored / planned | Correct / scored", header)
        self.assertNotIn("Invalid format", header)
        self.assertIn("Estimated cost", header)
        model_rows = [
            line
            for line in text.splitlines()
            if line.startswith("| GPT-") and "| $" in line
        ]
        self.assertTrue(model_rows)
        self.assertTrue(all(" (" not in line.split("| $", 1)[1] for line in model_rows))
        tables = read_csv(report.parent / "tables.csv")
        self.assertTrue(
            all(
                "invalid_format" in row and "cost_n" in row and "cost_attempts" in row
                for row in tables
            )
        )
        from gridbench.workflow_report import cost_label

        stats = {"estimated_cost_usd": 1, "cost_n": 2, "attempts": 3}
        self.assertEqual(cost_label(stats), "$1.0000 (2/3)")
        self.assertEqual(cost_label(stats, coverage=False), "$1.0000")

    def test_scope_and_conditions_are_shared_by_inspection_execution_and_reports(self):
        self.select_original_panel()
        self.without_plots()
        for name, group, conditions, scored, unscored in [
            ("combined", "balanced", 17, 517, 17),
            ("medium", "balanced", 14, 480, 17),
            ("full-coverage", "all", 15, 771, 31),
            ("balanced-medium", "balanced", 7, 276, 4),
            ("sol-extension", "sol", 4, 292, 0),
        ]:
            plan = self.root / f"plans/{name}.json"
            comparison = self.root / f"comparisons/{name}/comparison.json"
            info = inspect_plan(plan, comparison_path=comparison)
            members = self.groups[group]
            self.assertEqual(info["experiment"]["sample_ids"], members)
            self.assertEqual(info["comparison"]["sample_ids"], members)
            self.assertEqual(len(info["evaluations"]), conditions)
            self.assertEqual(
                len({e["conditions"]["model"] for e in info["evaluations"].values()}),
                {"combined": 16, "full-coverage": 14, "sol-extension": 3}.get(
                    name, conditions
                ),
            )
            self.assertEqual(
                sum(
                    len(e["missing_measurements"]) for e in info["evaluations"].values()
                ),
                len(members) * conditions - scored,
            )
            for entry in info["evaluations"].values():
                self.assertEqual(entry["target_measurements"], len(members))
                self.assertEqual(entry["skipped_measurements"], 0)
                if name == "medium":
                    self.assertEqual(
                        entry["runtime"]["overrides"]["reasoning_effort"], "medium"
                    )
                    self.assertNotIn("expected_auth_mode", entry["execution"])
                    self.assertNotIn("expected_service_tier", entry["execution"])
            result = self.cli(plan, "--with-summary")
            self.assertEqual(len(result["evaluations"]), conditions)
            for path in result["evaluations"].values():
                directory = Path(path).parent
                self.assertEqual(directory.name, name)
                self.assertEqual(
                    read_json(directory / "report-inputs.json")["sample_ids"], members
                )
                self.assertNotIn("0/0", Path(path).read_text())
            summary = Path(result["summary"]).parent
            totals = read_csv(summary / "tables.csv")
            self.assertEqual(sum(int(x["scored"]) for x in totals), scored)
            self.assertEqual(sum(int(x["unscored"]) for x in totals), unscored)
            self.assertEqual(
                len(read_json(summary / "points.json")), conditions * len(members)
            )
            self.assertEqual(
                {x["sample_id"] for x in read_json(summary / "points.json")},
                set(members),
            )
            self.assertEqual(
                (summary / "report.md").read_text().count(" · report]"), conditions
            )
        self.assertFalse(self.invocations)

    def test_fresh_commands_submit_every_condition_on_exactly_the_balanced_prompts(
        self,
    ):
        self.without_plots()
        for plan, count in [(self.plan, 1480), (self.medium, 560)]:
            fresh = self.base / plan.stem / "{evaluation}"
            info = inspect_plan(plan, results_dir=fresh)
            expected = Counter(
                (
                    e["conditions"]["model"],
                    e["conditions"]["effort"],
                    e["runtime"]["agent"],
                    self.request_hash(e, k),
                )
                for e in info["evaluations"].values()
                for k in self.groups["balanced"]
            )
            first = list(info["evaluations"])[0]
            execute_plan(
                plan, remaining=True, results_dir=fresh, evaluation_ids=[first]
            )
            self.assertEqual(len(self.invocations), 40)
            execute_plan(plan, remaining=True, results_dir=fresh)
            self.assertTrue(
                all(
                    not e["missing_measurements"]
                    for e in inspect_plan(plan, results_dir=fresh)[
                        "evaluations"
                    ].values()
                )
            )
            execute_plan(plan, remaining=True, results_dir=fresh)
            self.assertEqual(len(self.invocations), count)
            self.assertEqual(Counter(self.invocations), expected)
            output = self.cli(
                plan,
                "--results-dir",
                fresh,
                "--with-summary",
                "--output",
                self.base / "fresh-reports" / plan.stem,
            )
            totals = read_csv(Path(output["summary"]).parent / "tables.csv")
            self.assertEqual(sum(int(r["scored"]) for r in totals), count)
            self.assertTrue(all(int(r["scored"]) == 40 for r in totals))
            self.invocations.clear()

    def test_combined_defaults_route_only_the_gaps_and_preserve_earlier_evidence(self):
        info = inspect_plan(self.plan)
        baseline = {
            key: Path(e["results_dir"]) / "scores.json"
            for key, e in info["evaluations"].items()
        }
        saved = {
            key: read_json(path) for key, path in baseline.items() if path.exists()
        }
        self.assertEqual(
            len({entry["config"] for entry in info["evaluations"].values()}), 3
        )
        standard = {
            f"{model}-{effort}"
            for model in ("gpt-6.2-sol", "gpt-6.2-astra", "gpt-6.3-astra")
            for effort in ("medium", "high", "xhigh")
        }
        entries = info["evaluations"]
        self.assertEqual(
            {
                key
                for key, entry in entries.items()
                if entry["configured_service_tier"] == "standard"
            },
            standard,
        )
        for key, entry in entries.items():
            if key.startswith("claude-"):
                self.assertEqual(
                    (entry["runtime"]["agent"], entry["configured_auth_mode"]),
                    ("claude-api", "api"),
                )
                continue
            if key.startswith("glm-"):
                self.assertEqual(entry["runtime"]["agent"], "glm-zai")
                continue
            tier = "standard" if key in standard else "flex"
            self.assertEqual(entry["runtime"]["agent"], f"api-{tier}-reason")
            self.assertEqual(
                (entry["configured_auth_mode"], entry["configured_service_tier"]),
                ("api", tier),
            )
        execute_plan(self.plan, remaining=True)
        self.assertEqual(
            Counter((a, e) for _, e, a, _ in self.invocations),
            {
                ("api-flex-reason", "medium"): 77,
                ("api-standard-reason", "medium"): 43,
                ("api-flex-reason", "high"): 280,
                ("api-flex-reason", "xhigh"): 80,
                ("api-standard-reason", "high"): 120,
                ("api-standard-reason", "xhigh"): 83,
                ("claude-api", "medium"): 120,
                ("glm-zai", "high"): 40,
                ("glm-zai", "max"): 120,
            },
        )
        execute_plan(self.plan, remaining=True)
        self.assertEqual(len(self.invocations), 963)
        for key, old in saved.items():
            self.assertEqual(old, read_json(baseline[key])[: len(old)])
        self.assertIn(
            "1480 scored · 0 remaining", inspect_plan(self.plan, format="text")
        )

    def test_selected_claude_login_completes_the_same_api_slots(self):
        login_ids = ["claude-sonnet-5-6-medium", "claude-opus-5-6-medium"]
        fable = "claude-fable-5-2-medium"
        login = {"agent": "claude-login"}
        api_entries = inspect_plan(self.plan)["evaluations"]
        login_entries = inspect_plan(
            self.plan, evaluation_ids=login_ids, parameters=login
        )["evaluations"]
        for key in login_ids:
            self.assertEqual(login_entries[key]["configured_auth_mode"], "oauth")
            self.assertEqual(
                login_entries[key]["measurement_revision"],
                api_entries[key]["measurement_revision"],
            )
        execute_plan(
            self.plan, evaluation_ids=login_ids, parameters=login, remaining=True
        )
        execute_plan(self.plan, evaluation_ids=[*login_ids, fable], remaining=True)
        self.assertEqual(
            Counter((a, m) for m, _, a, _ in self.invocations),
            {
                ("claude-login", "claude-sonnet-5-6"): 40,
                ("claude-login", "claude-opus-5-6"): 40,
                ("claude-api", "claude-fable-5-2"): 40,
            },
        )

    def test_inline_extension_scopes_settings_and_enters_unpinned_report(self):
        self.select_original_panel()
        self.without_plots()
        plan = read_json(self.plan)
        new = "gpt-6.2-astra-xhigh"
        plan["evaluations"][new] = {
            "evaluation": "../evaluations/gpt.json",
            "title": "GPT-6.2 Astra · xhigh",
            "runtime": {
                "agent": "api-standard-reason",
                "crystal": "../crystal.json",
                "overrides": {"model": "gpt-6.2-astra", "reasoning_effort": "xhigh"},
            },
            "execution": {"concurrency": 2},
        }
        json_write(self.plan, plan)
        info = inspect_plan(self.plan)["evaluations"]
        medium = info["gpt-6.2-astra-medium"]
        self.assertEqual(medium["execution"]["concurrency"], 10)
        self.assertEqual(medium["missing_measurements"], [])
        self.assertEqual(info[new]["execution"]["concurrency"], 2)
        self.assertEqual(info[new]["configured_service_tier"], "standard")
        self.assertEqual(len(info[new]["missing_measurements"]), 40)
        execute_plan(self.plan, remaining=True, evaluation_ids=[new])
        self.assertEqual(len(self.invocations), 40)
        self.assertEqual(
            {call[:3] for call in self.invocations},
            {("gpt-6.2-astra", "xhigh", "api-standard-reason")},
        )
        summary = Path(self.cli(self.plan, "--with-summary")["summary"])
        self.assertIn("GPT-6.2 Astra · xhigh", summary.read_text())
        self.assertIn("GPT-6.2 Astra · medium", summary.read_text())
        self.assertEqual(len(read_csv(summary.parent / "tables.csv")), 18)

    def test_grid_inspection_columns_selection_and_route_override(self):
        config = self.root / "extended.json"
        data = read_json(config)
        data["inspection"]["options"] = {
            "columns": ["id", "service_tier", "agent", "repeats", "scored", "remaining"]
        }
        json_write(config, data)
        before = read_json(self.plan)
        key = "gpt-6.1-sol-medium"
        before["evaluations"][key]["execution"] = {"repeats": 2}
        json_write(self.plan, before)
        dest = self.base / "summary.txt"
        cmd = [
            sys.executable,
            "-m",
            "recallbench.workflow",
            "inspect",
            "--plan",
            self.plan,
            "--evaluation",
            key,
            "--param",
            'agent="api-standard-reason"',
        ]

        def run(*extra):
            return subprocess.run(
                [*cmd, *extra], cwd=self.base, capture_output=True, check=True
            ).stdout

        result = run("--format", "text", "--output", dest)
        self.assertEqual(result, dest.read_bytes())
        lines = result.decode().splitlines()
        self.assertEqual(
            lines[1].split(),
            ["Evaluation", "Tier", "Agent", "Repeats", "Scored", "Remaining"],
        )
        self.assertEqual(
            lines[2].split(), [key, "standard", "api-standard-reason", "2", "37", "43"]
        )
        self.assertNotIn(b"glm-5.4", result)
        raw = run()
        self.assertEqual(raw, run("--format", "json"))
        self.assertEqual(
            len(json.loads(raw)["evaluations"][key]["missing_measurements"]), 43
        )
        self.assertFalse(self.invocations)
        self.assertFalse((self.root / "runs").exists())
        with self.assertRaises(subprocess.CalledProcessError) as problem:
            run(
                "--format",
                "text",
                "--output",
                self.root / "evaluations" / key / "results/scores.json",
            )
        self.assertIn(b"must not overwrite", problem.exception.stderr)

        data["inspection"]["options"] = {"discover_results": False}
        json_write(config, data)
        with self.assertRaisesRegex(ValueError, "only the columns option"):
            inspect_plan(self.plan)

    def test_nested_effort_round_trips_through_merge_without_private_options(self):
        from recallbench.workflow_merge import merge_plan

        key = "glm-5.4-high"
        source = self.base / "new"
        target = self.base / "merged"
        execute_plan(
            self.plan, evaluation_ids=[key], results_dir=source, remaining=True
        )
        merge_plan(
            self.plan, evaluation_ids=[key], from_results=[source], results_dir=target
        )
        info = inspect_plan(self.plan, evaluation_ids=[key], results_dir=target)
        self.assertEqual(info["evaluations"][key]["missing_measurements"], [])
        catalog = read_json(source / "conditions.json")
        record = next(iter(catalog.values()))
        self.assertEqual(
            record["overrides"]["request_options"], {"reasoning_effort": "high"}
        )
        record["overrides"]["request_options"]["secret"] = "private-marker"
        json_write(source / "conditions.json", catalog)
        with self.assertRaisesRegex(ValueError, "Saved runtime"):
            merge_plan(
                self.plan,
                evaluation_ids=[key],
                from_results=[source],
                results_dir=target,
            )
        self.assertNotIn("private-marker", (target / "conditions.json").read_text())

    def test_nested_options_reuse_the_same_measurements_as_flat_overrides(self):
        key = "glm-5.4-high"
        plan = read_json(self.plan)
        with patch("gridbench.identity._resolve_crystal", side_effect=AssertionError):
            nested = inspect_plan(self.plan)["evaluations"][key]
        overrides = plan["evaluations"][key]["runtime"]["overrides"]
        overrides["request_options__reasoning_effort"] = overrides.pop(
            "request_options"
        )["reasoning_effort"]
        json_write(self.plan, plan)
        flat = inspect_plan(self.plan)["evaluations"][key]
        self.assertEqual(flat["measurement_revision"], nested["measurement_revision"])
        self.assertEqual(flat["conditions"], nested["conditions"])

    @unittest.skipUnless(
        find_spec("agent_terminal_app"), "requires Crystal Lattice SDK"
    )
    def test_measurement_tracks_the_sdk_result_after_merging_nested_options(self):
        key = "glm-5.4-high"
        path = self.root / "crystal-zai.json"
        config = read_json(path)
        agent = config["agents"]["glm-zai"]
        agent["request_options"] = {"thinking": {"type": "enabled"}}
        json_write(path, config)
        plan = read_json(self.plan)
        settings = plan["evaluations"][key]["runtime"]["overrides"]
        composed = inspect_plan(self.plan)["evaluations"][key]
        del agent["request_options"]
        json_write(path, config)
        settings["request_options"]["thinking"] = {"type": "enabled"}
        json_write(self.plan, plan)
        explicit = inspect_plan(self.plan)["evaluations"][key]
        self.assertEqual(
            composed["measurement_revision"], explicit["measurement_revision"]
        )
        self.assertEqual(composed["conditions"], explicit["conditions"])
        self.assertFalse(self.invocations)

    def test_nested_agent_effort_flat_override_and_safe_inspection(self):
        key = "glm-5.4-high"
        original = inspect_plan(self.plan)["evaluations"][key]
        plan = read_json(self.plan)
        settings = plan["evaluations"][key]["runtime"]["overrides"]
        self.assertEqual(
            settings,
            {"model": "glm-5.4", "request_options": {"reasoning_effort": "high"}},
        )
        self.assertEqual(original["runtime"]["overrides"], settings)
        settings["request_options"]["secret"] = "private-marker"
        json_write(self.plan, plan)
        self.assertNotIn("private-marker", str(inspect_plan(self.plan)))
        path = self.root / "crystal-zai.json"
        config = read_json(path)
        agent = config["agents"]["glm-zai"]
        agent["request_options"] = {"reasoning_effort": "high"}
        json_write(path, config)
        plan["evaluations"][key].pop("runtime")
        json_write(self.plan, plan)
        inherited = inspect_plan(self.plan)["evaluations"][key]
        self.assertEqual(inherited["conditions"], original["conditions"])
        self.assertEqual(inherited["runtime"]["overrides"], {})
        self.assertEqual(
            inherited["measurement_revision"], original["measurement_revision"]
        )
        self.assertNotEqual(
            inherited["condition_revision"], original["condition_revision"]
        )
        agent["request_options"]["reasoning_effort"] = "medium"
        # Exercise the plugin's legacy flat override separately.
        settings.pop("request_options")
        settings["request_options__reasoning_effort"] = "high"
        json_write(path, config)
        settings["api_key"] = "private-marker"
        plan["evaluations"][key]["runtime"] = {"overrides": settings}
        json_write(self.plan, plan)
        self.assertEqual(
            inspect_plan(self.plan)["evaluations"][key]["conditions"]["effort"], "high"
        )
        for kind in ("json", "text"):
            self.assertNotIn(
                "private-marker", str(inspect_plan(self.plan, format=kind))
            )
        settings["request_options__reasoning_effort"] = "low"
        json_write(self.plan, plan)
        changed = inspect_plan(self.plan)["evaluations"][key]
        self.assertEqual(changed["conditions"]["effort"], "low")
        self.assertNotEqual(
            changed["measurement_revision"], original["measurement_revision"]
        )
        self.assertFalse(self.invocations)

    def test_add_and_finish_one_evaluation_then_refresh_the_whole_panel(self):
        self.select_original_panel()
        self.without_plots()
        key = "glm-5.4-high"
        info = inspect_plan(self.plan)
        entry = info["evaluations"][key]
        self.assertEqual(entry["conditions"], {"model": "glm-5.4", "effort": "high"})
        self.assertEqual(entry["runtime"]["agent"], "glm-zai")
        self.assertEqual(
            Path(entry["runtime"]["crystal"]), self.root / "crystal-zai.json"
        )
        self.assertEqual(len(entry["missing_measurements"]), 40)
        self.assertNotIn(key, inspect_plan(self.medium)["evaluations"])
        self.assertNotIn(key, inspect_plan(self.full)["evaluations"])
        case = self.root / "evaluations" / key
        self.assertFalse((case / "results/scores.json").exists())
        execute_plan(self.plan, remaining=True, evaluation_ids=[key])
        self.assertEqual(
            Counter(self.invocations),
            Counter(
                ("glm-5.4", "high", "glm-zai", self.request_hash(entry, i))
                for i in self.groups["balanced"]
            ),
        )
        self.assertEqual(len(read_json(case / "results/scores.json")), 40)
        self.invocations.clear()
        execute_plan(self.plan, remaining=True, evaluation_ids=[key])
        self.assertFalse(self.invocations)
        entries = inspect_plan(self.plan)["evaluations"]
        self.assertFalse(entries[key]["missing_measurements"])
        self.assertEqual(
            sum(len(e["missing_measurements"]) for e in entries.values()), 123
        )
        out = self.base / "preview"
        reports = self.cli(self.plan, "--with-summary", "--output", out)
        self.assertEqual(Path(reports["evaluations"][key]), out / key / "report.md")
        summary = out / "comparisons/combined/report.md"
        self.assertEqual(Path(reports["summary"]), summary)
        self.assertIn("GLM 5.4 · high", summary.read_text())
        totals = {r["evaluation"]: r for r in read_csv(summary.parent / "tables.csv")}
        self.assertEqual(len(totals), 17)
        self.assertEqual(totals[key]["scored"], "40")
        self.assertEqual(totals[key]["requested_effort"], "high")

    def test_only_gaps_run_and_new_attempts_preserve_pinned_archive(self):
        self.select_original_panel()
        self.without_plots()
        for plan, n in [(self.medium, 80), (self.plan, 83)]:
            before = inspect_plan(plan)
            expected = Counter(
                (
                    e["conditions"]["model"],
                    e["conditions"]["effort"],
                    e["runtime"]["agent"],
                    self.request_hash(e, x["sample_id"]),
                )
                for e in before["evaluations"].values()
                for x in e["missing_measurements"]
            )
            execute_plan(plan, remaining=True)
            self.assertEqual(len(self.invocations), n)
            self.assertEqual(Counter(self.invocations), expected)
            execute_plan(plan, remaining=True)
            self.assertEqual(len(self.invocations), n)
            self.invocations.clear()
        for name, size, correct, scored, missing in [
            ("historical", 1200, 497, 771, 398),
            ("matched", 555, 327, 496, 42),
        ]:
            directory = build_comparison(
                self.full, self.root / f"comparisons/{name}/comparison.json"
            ).parent
            cells = read_csv(directory / "prompt-coverage.csv")
            self.assertEqual(len(cells), size)
            self.assertEqual(
                sum(bool(c["source_score_id"]) for c in cells), size - missing
            )
            self.assertEqual(sum(c["outcome"] == "Pass" for c in cells), correct)
            self.assertEqual(
                sum(c["outcome"] in ("Pass", "Fail") for c in cells), scored
            )
        exported = read_json(self.root / "executions/extended.json")
        key = "gpt-6.2-sol-xhigh"
        self.assertEqual(exported["views"]["matched"][key]["observations"], 37)
        path = self.root / "evaluations" / key / "results/scores.json"
        rows = read_json(path)
        rows[0]["correct"] = not rows[0]["correct"]
        json_write(path, rows)
        with self.assertRaisesRegex(ValueError, "Changed archive evidence"):
            build_comparison(
                self.full, self.root / "comparisons/historical/comparison.json"
            )

    def test_invalid_or_empty_group_and_comparison_outside_plan_fail_before_calls(self):
        original = read_json(self.plan)
        for selector in (
            None,
            {},
            {"dimension": "cohort", "group": "absent"},
            {"dimension": "cohort", "group": "balanced", "extra": 1},
        ):
            json_write(self.plan, {**original, "sample_group": selector})
            with self.assertRaisesRegex(ValueError, "sample.group"):
                execute_plan(self.plan, remaining=True)
        json_write(self.plan, original)
        comparison = self.root / "comparisons/combined/comparison.json"
        invalid = next(k for k in self.samples if k not in self.groups["balanced"])
        json_write(comparison, {**read_json(comparison), "sample_ids": [invalid]})
        with self.assertRaisesRegex(ValueError, "Invalid comparison sample"):
            build_comparison(self.plan, comparison)
        path = self.root / "generation/extended/groups.json"
        groups = read_json(path)
        for dimension in groups["dimensions"]:
            if dimension["id"] == "cohort":
                for g in dimension["groups"]:
                    if g["id"] == "balanced":
                        g["sample_ids"] = []
        json_write(path, groups)
        with self.assertRaisesRegex(ValueError, "empty frozen sample group"):
            execute_plan(self.plan, remaining=True)
        self.assertFalse(self.invocations)

    @unittest.skipUnless(find_spec("matplotlib"), "requires plots extra")
    def test_shared_prompt_charts_use_complete_series_and_all_rows_remain_visible(self):
        report = build_comparison(
            self.full, self.root / "comparisons/matched/comparison.json"
        ).parent
        self.assertEqual(len(read_csv(report / "prompt-coverage.csv")), 555)
        self.assertEqual(len(read_csv(report / "charts/open-formulas.csv")), 407)
        self.assertEqual(
            len(read_csv(report / "charts/reasoning-vs-effective.csv")), 284
        )
        self.assertEqual(len(read_csv(report / "tables.csv")), 15)
        self.assertEqual(len(read_csv(report / "workload-bands.csv")), 120)

    def test_selection_reuses_scores_without_changing_original_report(self):
        key = "gpt-6-luna-medium"
        self.without_plots()
        original = build_reports(
            self.root / "plans/cutoff.json",
            evaluations=[key],
            profile=self.root / "reports/measured-accuracy.json",
        )
        before = Path(original[key]).read_bytes()
        output = build_reports(self.plan, evaluations=[key])
        self.assertNotEqual(original[key], output[key])
        self.assertEqual(before, Path(original[key]).read_bytes())
        self.assertEqual(
            len(
                read_json(Path(output[key]).parent / "report-inputs.json")["sample_ids"]
            ),
            40,
        )
