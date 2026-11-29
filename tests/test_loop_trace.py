import csv
import json
import tempfile
import unittest
from pathlib import Path

from gridbench.loop import VERSION, LoopSpec, generate
from gridbench.loop_render import (
    RENDERER_VERSION,
    Definition,
    Program,
    expand,
    javascript_prompt,
)
from gridbench.loop_trace import analyze_trace
from gridbench.loop_trace_archive import analyze_archive, comparisons


def fixture():
    givens = tuple(
        Definition(key, v) for key, v in zip("uvwxyz", (2, 3, 4, 1, 2, 4), strict=True)
    )
    formulas = tuple(
        Definition(name, arguments=tuple(args), functions=op)
        for name, op, args in (
            ("C", "F", "uv"),
            ("D", "G", "wx"),
            ("B", "F", "CD"),
            ("H", "F", "Bv"),
            ("I", "G", "yz"),
            ("E", "F", "HI"),
            ("A", "G", "BE"),
        )
    )
    return Program(7, givens + formulas, ("A",))


class TraceTests(unittest.TestCase):
    def test_worked_trace_distinguishes_retention_from_retrieval(self):
        program = fixture()
        positions = dict(
            A=100,
            B=10,
            C=30,
            D=55,
            E=80,
            H=43,
            I=85,
            u=20,
            v=60,
            w=38,
            x=70,
            y=50,
            z=75,
        )
        trace = analyze_trace(program, positions)
        self.assertEqual(trace.outputs, (5,))
        self.assertEqual([s.operation.formula for s in trace.steps], list("CDBHIEA"))
        self.assertEqual(trace.steps[0].operation.open_formulas, ("A", "B", "C"))
        self.assertEqual(
            [s.source_span for s in trace.steps], [90, 90, 90, 57, 20, 20, 0]
        )
        self.assertEqual(trace.steps[1].open_solution_steps, (1,))
        self.assertEqual(trace.steps[1].retrieved_steps, ())
        self.assertEqual(trace.steps[1].solution_span, 0)
        self.assertEqual(trace.steps[2].retrieved_steps, (1, 2))
        self.assertEqual(trace.steps[2].solution_span, 3)
        self.assertEqual(trace.steps[-1].retrieved_steps, (3, 6))
        self.assertEqual(trace.steps[-1].solution_span, 5)
        self.assertEqual(
            [step.measurements()["retrieval_distance"] for step in trace.steps],
            [0, 0, 3, 1, 0, 3, 5],
        )
        self.assertEqual(trace.summary["cumulative_retrieval_distance"], 12)
        self.assertEqual(
            trace.summary["ordered_work"],
            {
                "formula_evaluations": 7,
                "dependency_expansions": 0,
                "binary_operations": 7,
                "operand_reads": 14,
                "constant_reads": 7,
                "computed_result_reads": 7,
                "result_bindings": 7,
                "cache_retrievals": 7,
                "continuation_resumes": 0,
                "output_writes": 1,
                "estimated_total_work": 43,
            },
        )
        self.assertEqual(
            trace.summary["shuffled_work"],
            {
                "formula_evaluations": 7,
                "dependency_expansions": 7,
                "binary_operations": 7,
                "operand_reads": 14,
                "constant_reads": 7,
                "computed_result_reads": 7,
                "result_bindings": 7,
                "cache_retrievals": 1,
                "continuation_resumes": 6,
                "output_writes": 1,
                "estimated_total_work": 50,
            },
        )
        self.assertEqual(
            trace.summary["all_trace_stats"]["source_span"],
            {"sum": 367, "mean": 367 / 7, "peak": 90},
        )

    def test_render_change_changes_only_source_fields(self):
        p = fixture()
        a = javascript_prompt(p, p.definitions, defer=False)
        b = javascript_prompt(
            p, (p.definitions[7], *p.definitions[:7], *p.definitions[8:]), defer=True
        )
        for rendered in (a, b):
            for name, line in rendered.source_lines.items():
                self.assertTrue(
                    rendered.text.splitlines()[line - 1].startswith(f"const {name}=")
                )
        first, second = (analyze_trace(p, r.source_lines) for r in (a, b))
        self.assertEqual(first.outputs, second.outputs)
        self.assertNotEqual(
            [s.source_span for s in first.steps], [s.source_span for s in second.steps]
        )
        for x, y in zip(first.steps, second.steps, strict=True):
            self.assertEqual(
                (
                    x.operation,
                    x.retrieved_steps,
                    x.solution_span,
                    x.consequential_wrong_residues,
                ),
                (
                    y.operation,
                    y.retrieved_steps,
                    y.solution_span,
                    y.consequential_wrong_residues,
                ),
            )

    def test_nested_intermediate_can_be_masked_without_renumbering(self):
        p = Program(
            7,
            (
                Definition("a", 1),
                Definition("b", 1),
                Definition("z", 0),
                Definition("c", 2),
                Definition("q", arguments=("a", "b", "z", "c"), functions="FGF"),
                Definition("unused", arguments=("a", "b"), functions="F"),
            ),
            ("q",),
        )
        trace = analyze_trace(
            p,
            javascript_prompt(p, p.definitions, defer=True).source_lines,
            logical_rows={"q": 1},
        )
        self.assertEqual(trace.outputs, (2,))
        self.assertEqual(
            [s.consequential_wrong_residues for s in trace.steps], [0, 6, 6]
        )
        self.assertEqual(
            [s.operation.step for s in trace.steps if s.consequential_wrong_residues],
            [2, 3],
        )
        self.assertEqual(trace.steps[2].operation.operands[0].origin, "intermediate")
        self.assertEqual(
            (
                trace.summary["listed"],
                trace.summary["traced"],
                trace.summary["sensitive"],
            ),
            (4, 3, 2),
        )
        self.assertEqual(trace.summary["traced_fraction_of_listed"], 0.75)
        self.assertEqual(trace.summary["sensitive_fraction_of_listed"], 0.5)
        self.assertEqual(trace.summary["sensitive_fraction_of_traced"], 2 / 3)
        self.assertEqual(trace.summary["rows"][1]["fully_masked"], 1)

    def test_fault_replays_reconverging_dependencies(self):
        p = Program(
            7,
            (
                Definition("a", 1),
                Definition("z", 0),
                Definition("d", 6),
                Definition("x", arguments=("a", "z"), functions="F"),
                Definition("y", arguments=("x", "d"), functions="G"),
                Definition("q", arguments=("x", "y"), functions="F"),
            ),
            ("q",),
        )
        trace = analyze_trace(
            p, javascript_prompt(p, p.definitions, defer=True).source_lines
        )
        self.assertEqual(trace.outputs, (0,))
        self.assertEqual(
            [s.consequential_wrong_residues for s in trace.steps], [0, 6, 6]
        )


class ArchiveTests(unittest.TestCase):
    def test_command_path_verifies_text_scores_and_unscored(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            suite = base / "suite"
            run = base / "run"
            out = base / "out"
            preset = "example"
            meta = suite / preset
            meta.mkdir(parents=True)
            run.mkdir()
            spec = dict(size=2, calculations=1, repeat=2)
            seed = 42076
            graph = expand(generate(LoopSpec(**spec), seed))
            variant = "ordered-compact-js"
            rendered = javascript_prompt(graph, graph.definitions, defer=False)
            outputs = list(analyze_trace(graph, rendered.source_lines).outputs)
            (suite / "presets.csv").write_text(f"id\n{preset}\n")
            (meta / "analysis.json").write_text(
                json.dumps(
                    dict(
                        generator=VERSION,
                        renderer=RENDERER_VERSION,
                        spec=spec,
                        seed=seed,
                        answer=outputs,
                    )
                )
            )
            point = dict(
                pair=preset,
                condition=variant,
                seed=seed,
                id=f"{preset}--{variant}",
                spec={"rows": 4},
                prompt=rendered.text,
                answer=outputs,
                metrics={"listed_arithmetic_ops": 8},
            )
            scores = []
            logs = []
            for model, correct, logged in [
                ("one", True, rendered.text),
                ("two", None, rendered.text),
                ("three", False, rendered.text + " "),
            ]:
                scores.append(
                    dict(
                        id=point["id"],
                        pair=preset,
                        condition=variant,
                        seed=seed,
                        effort="medium",
                        model=model,
                        ops=8,
                        gold=",".join(map(str, outputs)),
                        correct=correct,
                        reasoning_tokens=100 if correct is not None else None,
                    )
                )
                logs.append(
                    dict(key=f"{model}/medium/{point['id']}", attempt=1, prompt=logged)
                )
            (run / "frozen-inputs.json").write_text(json.dumps([point]))
            (run / "scores.json").write_text(json.dumps(scores))
            (run / "requests.jsonl").write_text("\n".join(map(json.dumps, logs)))
            summary = analyze_archive([suite], [run], out)
            self.assertEqual(summary["verified_renderings"], 1)
            self.assertEqual(summary["verified_observations"], 2)
            self.assertEqual(summary["unscored_observations"], 1)
            self.assertIn("differs", summary["exclusions"][0]["exclusion"])
            with (out / "comparisons.csv").open() as stream:
                for row in csv.DictReader(stream):
                    self.assertEqual(row["n_incorrect"], "0")
            self.assertNotIn("three", (out / "comparisons.csv").read_text())

    def test_pooled_comparison_does_not_pair_different_workloads(self):
        info = dict(
            model="a",
            effort="medium",
            condition="js",
            analysis_status="verified",
            reasoning_tokens=10,
        )
        observations = [
            info | dict(workload_band="a", correct=True, work_listed=1),
            info | dict(workload_band="b", correct=False, work_listed=2),
        ]
        pooled = next(
            r
            for r in comparisons(observations)
            if r["workload_band"] == "pooled within bands"
        )
        self.assertEqual(pooled["accuracy_pairs"], 0)
        self.assertIsNone(pooled["pass_lower_concordance"])
