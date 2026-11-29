import itertools
import csv
import re
import shutil
import subprocess
import tempfile
import unittest
from functools import cache
from pathlib import Path
from types import SimpleNamespace
from xml.etree import ElementTree

from reasonbench.cli import ReasonJob, matrix_tasks, score, score_reply, use_model
from reasonbench.charts import plot
from reasonbench.generators import GENERATORS, generate


class ReasonBenchTests(unittest.TestCase):
    def test_explicit_shapes_keep_update_count_equal(self):
        design = dict(
            families=["registers", "dependency"],
            shapes=[
                {"depth": 12, "width": 1},
                {"depth": 6, "width": 2},
                {"depth": 3, "width": 4},
            ],
            seeds=[7],
            variants={"registers": "round_offsets"},
        )
        tasks = matrix_tasks(design)
        self.assertEqual(len(tasks), 6)
        self.assertTrue(
            all(t.metrics.get("updates", t.metrics.get("gates")) == 12 for t in tasks)
        )
        self.assertNotEqual(tasks[0].id, generate("registers", 12, 1, 7).id)
        self.assertEqual(generate("dependency", 48, 1, 7).metrics["gates"], 48)
        with self.assertRaisesRegex(ValueError, "not both"):
            matrix_tasks(design | dict(depths=[3]))

    def test_chart_exports_separate_views_and_marks_missing_attempts(self):
        row = dict(
            model="toy",
            effort="medium",
            family="dependency",
            format="text",
            id="a",
            repeat="1",
            depth="12",
            width="1",
            update_count="12",
            correct="True",
            reasoning_tokens="30",
        )
        with tempfile.TemporaryDirectory() as root:
            p = Path(root)
            with (p / "scores.csv").open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(row))
                writer.writeheader()
                writer.writerows(
                    [
                        row,
                        row | dict(id="b", depth="6", width="2", correct=""),
                        row | dict(id="c", correct="False"),
                    ]
                )
            plot(p / "scores.csv", p / "charts")
            width = (p / "charts/depth-width.svg").read_text()
            updates = (p / "charts/depth-updates.svg").read_text()
            self.assertIn(">Width<", width)
            self.assertNotIn(">Update count<", width)
            self.assertIn(">Update count<", updates)
            self.assertNotIn(">Width<", updates)
            for view in (width, updates):
                self.assertIn("1 unscored", view)
                self.assertIn("incorrect; depth=", view)
                ElementTree.fromstring(view)
            self.assertEqual(len(list((p / "charts/individual").glob("*.svg"))), 2)

    def test_all_families_are_seeded_and_renderable(self):
        for f, d, w, seed in itertools.product(GENERATORS, [3, 7], [2, 5], range(3)):
            t = generate(f, d, w, seed)
            self.assertEqual(t, generate(f, d, w, seed))
            self.assertNotEqual(t.id, generate(f, d, w, seed + 1).id)
            self.assertIsInstance(t.gold, int)
            self.assertTrue(t.prompt.endswith("integer or UNKNOWN."))
        self.assertEqual(generate("dependency", 6, 1, 7).metrics["gates"], 6)
        with self.assertRaises(ValueError):
            generate("planning", 6, 1, 7)

    def test_dag_key_matches_recursive_evaluation_of_rendered_rows(self):
        task = generate("dependency", 7, 5, 49321)
        rows = dict(
            line.split(" = ")
            for line in task.prompt.splitlines()
            if line.startswith("N")
        )
        targets = next(
            re.findall(r"N\d+", line)
            for line in task.prompt.splitlines()
            if line.startswith("Target order:")
        )

        @cache
        def value(name):
            rhs = rows[name]
            if rhs.isdigit():
                return int(rhs)
            match = re.fullmatch(r"([MS])\((N\d+), (N\d+), (\d+)\)", rhs)
            assert match is not None
            op, a, b, k = match.groups()
            x, y = value(a), value(b)
            subtotal = x + 2 * y if op == "S" else max(x, y) + min(x, y) % 3
            return (subtotal + int(k)) % 17

        self.assertEqual(
            sum(i * value(n) for i, n in enumerate(targets, 1)) % 97, task.gold
        )

    def test_constraint_prompt_has_one_solution(self):
        task = generate("constraints", 5, 4, 1989)
        rows = []
        for left, right, pairs in re.findall(
            r"^\((\d+),(\d+)\) permits: (.+)$", task.prompt, re.MULTILINE
        ):
            rows.append(
                (
                    int(left) - 1,
                    int(right) - 1,
                    {tuple(map(int, p.split(":"))) for p in pairs.split()},
                )
            )
        sols = [
            seq
            for seq in itertools.product(range(4), repeat=5)
            if all((seq[a], seq[b]) in pairs for a, b, pairs in rows)
        ]
        self.assertEqual(len(sols), 1)
        self.assertEqual(sum(i * v for i, v in enumerate(sols[0], 1)) % 97, task.gold)

    def test_planning_prompt_key_matches_exhaustive_paths(self):
        task = generate("planning", 4, 5, 52)
        pickups = dict(re.findall(r"(P\d+) gives ([K-N])", task.prompt))
        roads = {}
        for a, b, cost, cond in re.findall(
            r"^(\w+) -> (\w+): (\d+) \(([^)]+)\)$", task.prompt, re.MULTILINE
        ):
            roads.setdefault(a, []).append((b, int(cost), cond))

        def costs(room, keys, total):
            if room == "GOAL":
                yield total
            else:
                if key := pickups.get(room):
                    keys = keys | {key}
                for nxt, weight, req in roads[room]:
                    if req == "no key" or req in keys:
                        yield from costs(nxt, keys, total + weight)

        self.assertEqual(min(costs("START", set(), 0)), task.gold)

    @unittest.skipUnless(
        shutil.which("node"), "Node is only used to check generated JavaScript"
    )
    def test_javascript_and_text_render_same_register_instance(self):
        tasks = matrix_tasks(
            dict(
                families=["registers"],
                depths=[4],
                widths=[5],
                seeds=[0, 333],
                javascript_pairs=True,
            )
        )
        text, javascript = tasks[:2], tasks[2:]
        for a, b in zip(text, javascript):
            self.assertNotEqual(a.id, b.id)
            js = b.prompt.split("```javascript\n", 1)[1].split("```", 1)[0]
            actual = subprocess.run(
                ["node", "-e", js],
                capture_output=True,
                check=True,
                text=True,
                timeout=5,
            ).stdout
            self.assertEqual(a.gold, int(actual))
            self.assertEqual(a.gold, b.gold)
        variant_text = generate("registers", 8, 4, 7, variant="round_offsets")
        variant_js = generate(
            "registers", 8, 4, 7, "javascript", variant="round_offsets"
        )
        js = variant_js.prompt.split("```javascript\n", 1)[1].split("```", 1)[0]
        actual = subprocess.run(
            ["node", "-e", js], capture_output=True, check=True, text=True, timeout=5
        ).stdout
        self.assertEqual(variant_text.gold, int(actual))
        self.assertEqual(variant_text.gold, variant_js.gold)

    def test_effort_override_and_success_vs_failure(self):
        task = generate("rulebook", 4, 5, 77)
        j = ReasonJob(task, "toy", "high", 1, 1)
        low = ReasonJob(task, "toy", "low", 1, 1)
        self.assertNotEqual(j.key, low.key)
        self.assertEqual(j.prompt, low.prompt)

        def run(prompt, **kwargs):
            self.assertEqual(prompt, j.prompt)
            self.assertEqual(kwargs["persistence"], "ephemeral")
            self.assertEqual(kwargs["overrides"]["reasoning_effort"], "high")
            self.assertTrue(kwargs["overrides"]["disable_all_tools"])
            return SimpleNamespace(
                status="succeeded",
                output_text=str(task.gold),
                error=None,
                final_messages=[
                    {
                        "metadata": {
                            "usage": {"input_tokens": 9, "output_tokens": 7},
                            "usage_turn_reasoning_tokens_cumulative": 5,
                        }
                    }
                ],
            )

        response = use_model(SimpleNamespace(run=run), "local", 100, j)
        assert response.usage is not None
        self.assertEqual(response.usage.reasoning_tokens, 5)
        rows = score(
            [j, low],
            [
                dict(key=j.key, status="succeeded", response=response.text),
                dict(key=low.key, status="failed", response=""),
            ],
        )
        self.assertIs(rows[0]["correct"], True)
        self.assertIsNone(rows[1]["correct"])
        self.assertEqual(score_reply("12 or 13", 12), ("invalid_format", False))
        self.assertEqual(score_reply("UNKNOWN", 12), ("abstained", False))
