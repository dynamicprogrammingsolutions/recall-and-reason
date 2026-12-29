"""Merge separate public result stores through the plan CLI and its consumers."""

import json
import shutil
import subprocess
import sys
import unittest
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from test_workflow_measurements import reply, valid_wrong_answer

from recallbench.runner import json_write
from recallbench.workflow import digest, read_json
from recallbench.workflow_execute import execute_plan
from recallbench.workflow_merge import merge_plan
from recallbench.workflow_plan import inspect_plan

REPO = Path(__file__).resolve().parents[1]
PILOT = REPO / "benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot"
GRID = REPO / "benchmarks/arithmetic/experiments/paired-grid"
RECALL = REPO / "benchmarks/recall/experiments/batched-recall"
LUNA = "gpt-6-luna-medium"
TERRA = "gpt-6.1-terra-medium"


def hashes(root: Path) -> dict:
    return {
        p.relative_to(root): digest(p.read_bytes())
        for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }


class PlanMergeTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.first = self.base / "first"
        self.second = self.base / "second"
        self.out = self.base / "joined"
        self.plan = PILOT / "plans/luna-terra.json"

    def cli(self, command, *args, error=None):
        run = subprocess.run(
            [
                sys.executable,
                "-m",
                "recallbench.workflow",
                command,
                "--plan",
                self.plan,
                *args,
            ],
            cwd=self.base,
            capture_output=True,
            text=True,
        )
        if error is not None:
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(error, run.stderr)
            return
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def merge(self, *args, error=None):
        return self.cli(
            "merge",
            "--from-results",
            self.first,
            "--from-results",
            self.second,
            "--results-dir",
            self.out,
            *args,
            error=error,
        )

    def copy(self, key, destination):
        shutil.copytree(
            PILOT / "evaluations" / key / "results",
            destination,
            ignore=shutil.ignore_patterns("report"),
        )

    def test_complementary_evaluations_shared_destination_and_offline_consumers(self):
        self.copy(LUNA, self.first)
        self.copy(TERRA, self.second)
        (self.first / "requests.jsonl").write_text("private")
        (self.second / "report").mkdir()
        (self.second / "report/report.md").write_text("old report")
        originals = [hashes(d) for d in (self.first, self.second)]
        self.assertEqual(self.merge()["files_written"], 2)
        before = hashes(self.out)
        self.assertEqual(set(before), {Path("conditions.json"), Path("scores.json")})
        self.assertEqual(self.merge()["files_written"], 0)
        self.assertEqual(hashes(self.out), before)
        self.assertEqual(originals, [hashes(d) for d in (self.first, self.second)])
        self.assertEqual(len(read_json(self.out / "scores.json")), 9)
        self.assertEqual(len(read_json(self.out / "conditions.json")), 2)
        info = self.cli("inspect", "--results-dir", self.out)
        self.assertTrue(
            all(not e["missing_measurements"] for e in info["evaluations"].values())
        )
        with patch(
            "recallbench.workflow_runtime.connect",
            side_effect=AssertionError("unexpected submission"),
        ):
            res = execute_plan(
                self.plan, self.base / "scratch", results_dir=self.out, remaining=True
            )
        self.assertTrue(
            all(
                not e["stages"][0]["result"]["submitted"]
                for e in res["evaluations"].values()
            )
        )
        model = self.cli(
            "report",
            "--results-dir",
            self.out,
            "--output",
            "preview",
            "--profile",
            PILOT / "reports/measured-accuracy.json",
            "--evaluation",
            LUNA,
        )
        self.assertIn("Measured accuracy", Path(model[LUNA]).read_text())
        self.assertEqual(hashes(self.out), before)

    def test_independent_execution_overlap_reimport_and_replacement(self):
        root = self.base / "pilot"
        shutil.copytree(
            PILOT,
            root,
            ignore=shutil.ignore_patterns("results", "report", "runs", "__pycache__"),
        )
        self.plan = root / "plans/luna-terra.json"
        calls = Mock(side_effect=lambda prompt, **kw: reply(valid_wrong_answer(prompt)))
        with (
            patch(
                "recallbench.workflow_runtime.connect",
                return_value=nullcontext(SimpleNamespace(run=calls)),
            ),
            patch("recallbench.runner.RequestStartLimiter.wait"),
        ):
            for i, store in enumerate((self.first, self.second)):
                execute_plan(
                    self.plan,
                    self.base / f"run-{i}",
                    results_dir=store,
                    evaluation_ids=[LUNA],
                    remaining=True,
                )
            self.assertEqual(calls.call_count, 8)
            original = read_json(self.first / "scores.json")[0]
            execute_plan(
                self.plan,
                self.base / "run-0",
                results_dir=self.first,
                evaluation_ids=[LUNA],
                parameters={"replace": original["id"]},
            )
        self.merge("--evaluation", LUNA)
        rows = read_json(self.out / "scores.json")
        self.assertEqual(len(rows), 9)
        self.assertEqual(len({r["id"] for r in rows}), 9)
        self.assertEqual(
            [r["supersedes"] for r in rows if "supersedes" in r], [original["id"]]
        )
        self.assertEqual(self.merge("--evaluation", LUNA)["files_written"], 0)
        standalone = [
            "--results-dir",
            self.out,
            "--evaluation",
            LUNA,
            "--profile",
            root / "reports/measured-accuracy.json",
            "--output",
            "standalone",
        ]
        self.cli("report", *standalone, error="Independent measurements overlap")
        report = self.cli("report", *standalone, "--run", original["invocation"])
        selected = read_json(Path(report[LUNA]).parent / "report-inputs.json")
        self.assertEqual(selected["invocations"], [original["invocation"]])
        comp = root / "comparisons/luna-terra/comparison.json"
        selection = read_json(comp)
        selection["runs"] = {LUNA: sorted({r["invocation"] for r in rows})}
        json_write(comp, selection)
        profile = root / "reports/summary.json"
        config = read_json(profile)
        config["stages"]["report"]["options"]["charts"] = []
        json_write(profile, config)
        args = ["--results-dir", self.out, "--comparison", comp, "--output", "preview"]
        self.cli("report", *args, error="Independent measurements overlap")
        selection["overlap"] = "pool-attempts"
        json_write(comp, selection)
        self.cli("report", *args)
        points = read_json(self.base / "preview/comparisons/luna-terra/points.json")
        self.assertEqual(sum(r["scored"] for r in points), 8)

    def test_conflicts_in_later_evaluation_leave_existing_tree_unchanged(self):
        self.copy(LUNA, self.first)
        self.copy(TERRA, self.second)
        self.copy(TERRA, self.out)
        before = hashes(self.out)
        path = self.second / "scores.json"
        original = read_json(path)
        for field, value, message in [
            ("answer_sha256", "changed", "Incompatible condition"),
            ("prompt_sha256", "changed", "Incompatible condition"),
            ("condition_revision", "stale", "Incompatible condition"),
            ("correct", not original[0]["correct"], "Conflicting observation"),
            ("model", "other", "Incompatible model"),
            ("id", "another-id", "Duplicate request identity"),
            ("service_tier", "default", "Unexpected measured"),
            ("response", "private", "Unexpected score fields"),
        ]:
            with self.subTest(field=field):
                json_write(path, [{**original[0], field: value}, *original[1:]])
                self.merge(error=message)
                self.assertEqual(hashes(self.out), before)
        json_write(path, original)
        catalog = self.second / "conditions.json"
        metadata = read_json(catalog)
        next(iter(metadata.values()))["overrides"]["model"] = "other"
        json_write(catalog, metadata)
        self.merge(error="Saved runtime or grader")
        self.assertEqual(hashes(self.out), before)
        self.cli(
            "merge",
            "--from-results",
            self.first,
            "--results-dir",
            self.first,
            error="disjoint",
        )
        self.cli(
            "merge",
            "--from-results",
            self.first,
            "--results-dir",
            self.first / "merged",
            error="disjoint",
        )

    def test_selected_entry_and_classifications_preserve_unrelated_shared_data(self):
        self.copy(TERRA, self.out)
        before = read_json(self.out / "scores.json")
        self.copy(LUNA, self.first)
        self.cli(
            "merge",
            "--evaluation",
            LUNA,
            "--from-results",
            self.first,
            "--results-dir",
            self.out,
        )
        self.assertEqual(read_json(self.out / "scores.json")[: len(before)], before)
        self.plan = PILOT / "plans/manual-skips.json"
        inputs = PILOT / "evaluations/{evaluation}/results"
        self.cli("merge", "--from-results", inputs, "--results-dir", self.out)
        self.assertEqual(len(list((self.out / "point-results").glob("*.json"))), 1)
        info = inspect_plan(self.plan, results_dir=self.out, saved_points_only=True)
        sol = info["evaluations"]["gpt-6-sol-medium"]
        self.assertEqual(len(sol["point_results"]), 2)
        self.assertEqual(sol["skipped_measurements"], 2)
        self.assertEqual(len(read_json(self.out / "scores.json")), 9)

    def test_complementary_samples_and_older_destination_evidence(self):
        self.copy(LUNA, self.first)
        self.copy(LUNA, self.second)
        self.copy(LUNA, self.out)
        rows = read_json(self.first / "scores.json")
        json_write(self.first / "scores.json", rows[:3])
        json_write(self.second / "scores.json", rows[2:])
        older = {
            **rows[0],
            "id": "prior",
            "condition_revision": "old",
            "invocation": "prior",
        }
        json_write(self.out / "scores.json", [older])
        old_catalog = read_json(self.out / "conditions.json")
        old_catalog["old"] = {"older": "retained"}
        json_write(self.out / "conditions.json", old_catalog)
        self.merge("--evaluation", LUNA)
        self.assertEqual(read_json(self.out / "scores.json"), [older, *rows])
        self.assertEqual(read_json(self.out / "conditions.json"), old_catalog)
        status = self.cli("inspect", "--evaluation", LUNA, "--results-dir", self.out)
        self.assertEqual(status["evaluations"][LUNA]["missing_measurements"], [])
        self.assertEqual(self.merge("--evaluation", LUNA)["files_written"], 0)
        empty = self.base / "empty"
        empty.mkdir()
        before = hashes(self.out)
        self.cli(
            "merge",
            "--from-results",
            empty,
            "--results-dir",
            self.out,
            "--evaluation",
            LUNA,
            error="No matching result evidence",
        )
        self.assertEqual(hashes(self.out), before)

    def test_default_destination_templates_and_reversed_merge_are_reusable(self):
        root = self.base / "copy"
        shutil.copytree(
            PILOT,
            root,
            ignore=shutil.ignore_patterns("results", "report", "runs", "__pycache__"),
        )
        self.plan = root / "plans/luna-terra.json"
        self.copy(LUNA, self.first / "luna-terra" / LUNA)
        self.copy(TERRA, self.second / "luna-terra" / TERRA)
        a = self.first / "{plan}/{evaluation}"
        b = self.second / "{plan}/{evaluation}"
        self.cli("merge", "--from-results", a, "--from-results", b)
        state = self.cli("inspect")
        self.assertTrue(
            all(not r["missing_measurements"] for r in state["evaluations"].values())
        )
        self.assertEqual(
            self.cli("merge", "--from-results", b, "--from-results", a)[
                "files_written"
            ],
            0,
        )
        self.assertFalse((root / "runs").exists())

    def test_unsupported_and_custom_ordered_evidence(self):
        root = self.base / "custom"
        shutil.copytree(
            REPO / "examples/ordered-pair",
            root,
            ignore=shutil.ignore_patterns("evaluations", "__pycache__"),
        )
        self.plan = root / "plan.json"
        self.first.mkdir()
        self.second.mkdir()
        self.merge(error="no merge handler")
        for path, value in [(self.first, "a"), (self.second, "b")]:
            (path / "custom.txt").write_text(value)
        definition = read_json(root / "evaluation.json")
        definition["merge"] = {
            "use": "local.py:merge",
            "options": {"file": "custom.txt"},
        }
        json_write(root / "evaluation.json", definition)
        (root / "local.py").write_text("""def merge(ctx, *, sources, file):
    values = {v for root in sources if (root/file).exists() for v in (root/file).read_text()}
    (ctx.output_dir/file).write_text(''.join(sorted(values)))
""")
        self.merge()
        self.assertEqual((self.out / "custom.txt").read_text(), "ab")
        self.assertEqual(self.merge()["files_written"], 0)

    def test_failed_publication_restores_previous_destination(self):
        import os

        self.copy(LUNA, self.first)
        self.copy(TERRA, self.out)
        before = hashes(self.out)
        replace = os.replace

        def fail_second(src, dest):
            if Path(dest) == self.out / "scores.json":
                raise OSError("simulated failed publication")
            replace(src, dest)

        with patch("recallbench.workflow_merge.os.replace", side_effect=fail_second):
            with self.assertRaisesRegex(OSError, "failed publication"):
                merge_plan(self.plan, from_results=[self.first], results_dir=self.out)
        self.assertEqual(hashes(self.out), before)

    def test_grid_merges_independent_trials_and_reuses_all_repeats(self):
        self.plan = GRID / "plans/grid.json"
        key = "table-medium"
        invoke = Mock(side_effect=[reply("0,1,4,0"), reply("1,1,1,1")])
        with patch(
            "recallbench.workflow_runtime.connect",
            return_value=nullcontext(SimpleNamespace(run=invoke)),
        ):
            for i, dest in enumerate((self.first, self.second)):
                execute_plan(
                    self.plan,
                    self.base / f"runs-{i}",
                    results_dir=dest,
                    evaluation_ids=[key],
                )
            self.merge("--evaluation", key)
            execute_plan(
                self.plan,
                self.base / "merged-run",
                results_dir=self.out,
                evaluation_ids=[key],
                remaining=True,
            )
            self.assertEqual(invoke.call_count, 2)
        scores = read_json(self.out / "score/scores.json")
        obs = read_json(self.out / "execute/observations.json")
        self.assertEqual([r["id"] for r in scores], [r["id"] for r in obs])
        self.assertEqual(self.merge("--evaluation", key)["files_written"], 0)
        report = self.cli(
            "report",
            "--stage",
            f"evaluations/{key}/score",
            "--report",
            "accuracy",
            "--results-dir",
            self.out,
            "--output",
            "preview",
        )
        row = read_json(Path(report["output_dir"]) / "data.json")["evaluations"][0]
        self.assertEqual(
            (row["scored"], row["correct"], row["covered"], row["cost_n"]), (2, 1, 1, 2)
        )
        before = hashes(self.out)
        obs_path = self.second / "execute/observations.json"
        changed = read_json(obs_path)
        changed[0]["reasoning_tokens"] = 987654
        json_write(obs_path, changed)
        self.merge("--evaluation", key, error="disagrees with score")
        self.assertEqual(hashes(self.out), before)

    def test_grid_merges_complementary_sources_and_rejects_tampered_prompts(self):
        self.plan = GRID / "plans/grid.json"
        self.out = self.base / "joined/{evaluation}"
        for source, key in [
            (self.first, "table-medium"),
            (self.second, "javascript-medium"),
        ]:
            shutil.copytree(GRID / "evaluations" / key / "results", source)
        self.merge()
        report = self.cli(
            "report",
            "--results-dir",
            self.out,
            "--report",
            "summary",
            "--output",
            "preview",
        )
        expected = read_json(
            GRID / "comparisons/table-and-javascript/reports/summary/data.json"
        )
        for row in [*expected["evaluations"], expected["total"]]:
            row["invalid_format"] = 0
        self.assertEqual(read_json(Path(report["output_dir"]) / "data.json"), expected)
        self.assertFalse(any((self.base / "joined").rglob("report.md")))
        before = hashes(self.base / "joined")
        prompt = self.second / "render/prompt.txt"
        prompt.write_text("different prompt")
        self.merge(error="Incompatible grid rendering")
        self.assertEqual(hashes(self.base / "joined"), before)

    def test_recall_reunites_split_repeats_and_rejects_regraded_items(self):
        self.plan = RECALL / "plans/replay.json"
        key = "gpt-6-luna-medium"
        original = read_json(RECALL / "evaluations" / key / "results/score/scores.json")
        for source, requests in [
            (self.first, original["requests"][1:]),
            (self.second, original["requests"][:2]),
        ]:
            (source / "score").mkdir(parents=True)
            json_write(source / "score/scores.json", {**original, "requests": requests})
        self.merge("--evaluation", key)
        self.assertEqual(read_json(self.out / "score/scores.json"), original)
        self.assertEqual(self.merge("--evaluation", key)["files_written"], 0)
        self.cli(
            "execute", "--evaluation", key, "--remaining", "--results-dir", self.out
        )
        info = self.cli(
            "report",
            "--stage",
            f"evaluations/{key}/score",
            "--report",
            "accuracy",
            "--results-dir",
            self.out,
            "--output",
            "preview",
        )
        stats = read_json(Path(info["output_dir"]) / "data.json")["total"]
        self.assertEqual(
            (stats["scored"], stats["requests"], stats["input_tokens"]), (30, 3, 1197)
        )
        before = hashes(self.out)
        path = self.second / "score/scores.json"
        changed = read_json(path)
        changed["requests"][0]["items"][0]["correct"] = not changed["requests"][0][
            "items"
        ][0]["correct"]
        json_write(path, changed)
        self.merge(
            "--evaluation", key, error="Conflicting or duplicate archived request"
        )
        self.assertEqual(hashes(self.out), before)
