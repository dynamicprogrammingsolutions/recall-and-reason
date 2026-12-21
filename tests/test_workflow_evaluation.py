"""Exercise the normal CLI with declared, model-free evaluation handlers."""

import re
import subprocess

from test_loop_render_suite import matrix_entries, table_answer
from test_workflow_generation import EXAMPLE, OrderedWorkflowCase

from gridbench.loop import LoopSpec, generate
from gridbench.loop_render import expand, render_variants, shuffle
from recallbench.runner import json_write
from recallbench.workflow import digest, read_json

TABLE = "table-medium"
JS = "javascript-medium"


class OrderedEvaluationTests(OrderedWorkflowCase):
    def test_parameters_are_typed_and_do_not_replace_stage_options(self):
        json_write(self.recipe, {"stages": []})
        path = self.root / "evaluations" / TABLE / "evaluation.json"
        (path.parent / "local.py").write_text(
            "def run(ctx, *, threads):\n"
            "    ctx.output('seen', [threads, ctx.parameters, ctx.remaining])\n"
        )
        json_write(
            path,
            {
                "version": 1,
                "kind": "evaluation",
                "id": TABLE,
                "title": "local",
                "stages": [
                    {"id": k, "use": "local.py:run", "options": {"threads": 2}}
                    for k in ("a", "b")
                ],
            },
        )
        before = path.read_bytes()
        for args in [("bad",), ("device=cpu",), ("a=1", "a=2")]:
            self.cli(
                "execute",
                "--evaluation",
                TABLE,
                *(v for arg in args for v in ("--param", arg)),
                error="error:",
            )
        self.assertFalse((path.parent / "results").exists())
        self.cli(
            "execute",
            "--evaluation",
            TABLE,
            "--remaining",
            "--param",
            'device="cpu=a"',
            "--param",
            "threads=8",
            "--param",
            "extra=[1,true,null]",
        )
        for k in ("a", "b"):
            self.assertEqual(
                read_json(path.parent / f"results/{k}/seen.json"),
                [2, {"device": "cpu=a", "threads": 8, "extra": [1, True, None]}, True],
            )
        self.cli("execute", "--evaluation", TABLE)
        self.assertEqual(read_json(path.parent / "results/a/seen.json"), [2, {}, False])
        self.assertEqual(path.read_bytes(), before)

    def test_selected_renderers_share_the_program_and_match_reference_prompts(self):
        inspected = self.cli("inspect")
        self.assertEqual(inspected["selected_evaluations"], [TABLE, JS])
        self.assertFalse(self.outputs.exists())
        self.cli("prepare")
        self.assertFalse((self.outputs / "analyze/reports").exists())
        source = self.outputs / "generate/puzzle.json"
        document = read_json(source)
        answer = tuple(document["answer"])
        puzzle = generate(LoopSpec(**document["spec"]), document["seed"])
        reference = render_variants(puzzle)
        # Execution must read the prepared data. It cannot regenerate a puzzle from this recipe.
        recipe = read_json(self.recipe)
        del recipe["instance"]
        json_write(self.recipe, recipe)
        prompts = {}
        for key, variant in ((TABLE, "shuffled-table"), (JS, "shuffled-compact-js")):
            path = self.root / "evaluations" / key / "results"
            self.assertFalse(path.exists())
            selected = self.cli("execute", "--evaluation", key, "--through", "render")[
                "evaluations"
            ]
            self.assertEqual(
                selected[key]["stages"], inspected["evaluations"][key]["stages"][:1]
            )
            output = path / "render"
            self.assertEqual(selected[key]["stages"][0]["output_dir"], str(output))
            prompt = (output / "prompt.txt").read_bytes()
            self.assertEqual(prompt, reference[variant].encode("utf-8"))
            self.assertEqual(
                prompt,
                (EXAMPLE / output.relative_to(self.root) / "prompt.txt").read_bytes(),
            )
            meta = read_json(output / "presentation.json")
            self.assertEqual(
                meta,
                read_json(
                    EXAMPLE / output.relative_to(self.root) / "presentation.json"
                ),
            )
            self.assertEqual((meta["evaluation"], meta["presentation"]), (key, variant))
            self.assertEqual(meta["puzzle_id"], document["id"])
            self.assertEqual(meta["puzzle_sha256"], digest(source.read_bytes()))
            self.assertEqual(meta["prompt_sha256"], digest(prompt))
            self.assertFalse((path / "scores.json").exists())
            prompts[key] = prompt.decode("utf-8")
        self.assertNotEqual(prompts[TABLE], prompts[JS])
        self.assertFalse((self.root / "runs").exists())
        width = len(answer)
        self.assertEqual(
            table_answer(prompts[TABLE], puzzle.spec.modulus, width), answer
        )
        # Verify every displayed reference, including those outside the answer trace.
        cells = [cell for row in matrix_entries(prompts[TABLE], width) for cell in row]
        layout = shuffle(expand(puzzle), puzzle.seed)
        addresses = {
            f"r{i // width + 1}v{i % width + 1}": node.id
            for i, node in enumerate(layout)
        }
        for cell, node in zip(cells, layout, strict=True):
            self.assertEqual(
                tuple(addresses[ref] for ref in re.findall(r"r\d+v\d+", cell)),
                node.arguments,
            )
        js = subprocess.run(
            ["node", "-"],
            input=prompts[JS].split("\n\n", 1)[1],
            text=True,
            capture_output=True,
            check=True,
            timeout=10,
        )
        self.assertEqual(js.stdout.strip(), ",".join(map(str, answer)))
        pilot = (
            EXAMPLE.parents[1]
            / "shuffled-javascript/experiments/structure-pilot/generation/freeze/samples.lock.json"
        )
        saved = next(
            x for x in read_json(pilot) if x["id"] == "s4-k1-n4--shuffled-compact-js"
        )
        self.assertEqual(prompts[JS], saved["prompt"])
        self.assertEqual(list(answer), saved["answer"])

    def test_zero_generation_and_custom_sequence_with_shared_and_overridden_paths(self):
        json_write(self.recipe, {"cases": [{"name": "a", "weight": 3}], "stages": []})
        experiment = self.root / "experiment.json"
        json_write(
            experiment,
            {
                **read_json(experiment),
                "paths": {
                    "run_dir": "scratch/{plan}",
                    "results_dir": "measurements/{evaluation}",
                },
            },
        )
        for key in (TABLE, JS):
            path = self.root / "evaluations" / key / "evaluation.json"
            json_write(
                path,
                {
                    **read_json(path),
                    "offset": 5,
                    "stages": [
                        {
                            "id": "extract",
                            "use": "local.py:extract",
                            "options": {"factor": 2},
                        },
                        {
                            "id": "aggregate",
                            "use": "local.py:aggregate",
                            "reports": [{"id": "summary", "use": "unused.py:report"}],
                        },
                    ],
                },
            )
            (path.parent / "local.py").write_text(
                """from pathlib import Path
import json
from recallbench.runner import json_write

Path(__file__).with_suffix('.loaded').touch()

def extract(ctx, *, factor):
    key = ctx.evaluation_config['id']
    ctx.output(key, ctx.generation_config['cases'][0]['weight'] * factor)

def aggregate(ctx):
    key = ctx.evaluation_config['id']
    source = ctx.stage_dir('extract', evaluation=key) / f'{key}.json'
    total = json.loads(source.read_text()) + ctx.evaluation_config['offset']
    if key == 'javascript-medium':
        earlier = ctx.stage_dir('extract', evaluation='table-medium') / 'table-medium.json'
        assert json.loads(earlier.read_text()) == 6
    ctx.output(key, {'total': total, 'root': str(ctx.results_dir), 'scratch': str(ctx.run_dir)})
    shared = ctx.experiment_dir / 'results'
    shared.mkdir(exist_ok=True)
    json_write(shared / f'{key}.json', total)
""",
                encoding="utf-8",
            )
        info = self.cli("inspect", "--evaluation", TABLE)["evaluations"][TABLE]
        self.assertEqual(info["results_dir"], str(self.root / "measurements" / TABLE))
        self.assertEqual(info["run_dir"], str(self.root / "scratch/grid"))
        self.assertEqual(
            info["stages"][1]["reports"]["summary"],
            str(self.root / "measurements" / TABLE / "aggregate/reports/summary"),
        )
        self.assertFalse(list(self.root.rglob("*.loaded")))
        self.assertFalse((self.root / "measurements").exists())
        self.cli("execute", "--evaluation", TABLE)
        self.assertEqual(
            read_json(
                self.root / "measurements" / TABLE / "aggregate" / f"{TABLE}.json"
            )["total"],
            11,
        )
        args = ["--results-dir", "shared", "--run-dir", "other/{plan}"]
        info = self.cli("inspect", *args)
        selected = self.cli("execute", *args)["evaluations"]
        self.assertEqual(selected, info["evaluations"])
        self.assertFalse(self.outputs.exists())
        for key in (TABLE, JS):
            destination = self.outside / "shared"
            self.assertEqual(read_json(self.root / "results" / f"{key}.json"), 11)
            self.assertEqual(
                read_json(destination / "aggregate" / f"{key}.json"),
                {
                    "total": 11,
                    "root": str(destination),
                    "scratch": str(self.outside / "other/grid"),
                },
            )
            self.assertFalse((destination / "aggregate/reports").exists())
        self.cli("execute", "--results-dir", "preview/{evaluation}")
        for key in (TABLE, JS):
            self.assertTrue(
                (self.outside / "preview" / key / "aggregate" / f"{key}.json").is_file()
            )

    def test_selection_validation_failure_and_measurement_flags(self):
        self.cli("execute", "--evaluation", "unknown", error="distinct evaluation IDs")
        self.cli(
            "execute",
            "--evaluation",
            TABLE,
            "--evaluation",
            TABLE,
            error="distinct evaluation IDs",
        )
        self.cli("execute", "--new-run", error="unrecognized arguments")
        self.cli(
            "execute", "--run-dir", "work/{evaluation}", error="shares one run_dir"
        )
        self.cli(
            "execute", "--run-dir", "work", "--results-dir", "work", error="disjoint"
        )
        js = self.root / "evaluations" / JS / "evaluation.json"
        data = read_json(js)
        data["stages"].append(data["stages"][0])
        json_write(js, data)
        self.cli("execute", error="Duplicate ID")
        self.assertFalse((self.root / "evaluations" / TABLE / "results").exists())
        data["stages"] = [
            {
                "id": "broken",
                "use": "../../stages/grid.py:render",
                "options": {"presentation": "invalid"},
            },
            {
                "id": "later",
                "use": "../../stages/grid.py:render",
                "options": {"presentation": "javascript"},
            },
        ]
        json_write(js, data)
        self.cli("prepare")
        self.cli("execute", "--evaluation", JS, error="Unknown grid presentation")
        self.assertFalse((js.parent / "results/later").exists())

    def test_grid_renderer_protects_the_other_prompt(
        self,
    ):
        self.cli("prepare")
        self.cli(
            "execute",
            "--evaluation",
            TABLE,
            "--through",
            "render",
            "--results-dir",
            "single",
        )
        prompt = self.outside / "single/render/prompt.txt"
        before = prompt.read_bytes()
        self.cli(
            "execute",
            "--evaluation",
            JS,
            "--through",
            "render",
            "--results-dir",
            "single",
            error="Include {evaluation}",
        )
        self.assertEqual(before, prompt.read_bytes())
