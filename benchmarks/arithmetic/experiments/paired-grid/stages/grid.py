"""Prepare one presentation-independent program and describe its workload."""

from dataclasses import asdict

from gridbench.loop import LoopSpec, generate as generate_loop
from gridbench.loop_analyze import evaluate
from gridbench.loop_render import Definition, Program, expand
from gridbench.loop_trace import analyze_trace
from recallbench.runner import json_write
from recallbench.workflow import digest, read_json


def generate(ctx):
    instance = ctx.generation_config["instance"]
    puzzle = generate_loop(LoopSpec(**instance["spec"]), instance["seed"])
    json_write(
        ctx.output_dir / "puzzle.json",
        {
            "id": instance["id"],
            "seed": puzzle.seed,
            "spec": asdict(puzzle.spec),
            "program": asdict(expand(puzzle)),
            "answer": evaluate(puzzle)[-1],
        },
    )


def analyze(ctx, *, source_stage):
    source = ctx.stage_dir(source_stage) / "puzzle.json"
    puzzle = read_json(source)
    data = puzzle["program"]
    program = Program(
        data["modulus"],
        tuple(
            Definition(
                row["id"], row["constant"], tuple(row["arguments"]), row["functions"]
            )
            for row in data["definitions"]
        ),
        tuple(data["outputs"]),
    )
    # Use logical definition order for the reference trace. No presentation spans are reported.
    positions = {row.id: line for line, row in enumerate(program.definitions, 1)}
    trace = analyze_trace(program, positions)
    if list(trace.outputs) != puzzle["answer"]:
        raise ValueError(
            f"Reference trace disagrees with the saved answer to {puzzle['id']}"
        )
    json_write(
        ctx.output_dir / "metrics.json",
        {
            "id": puzzle["id"],
            "puzzle_sha256": digest(source.read_bytes()),
            "listed": trace.summary["listed"],
            "traced": len(trace.steps),
            "effective": trace.summary["sensitive"],
        },
    )


def workload(ctx, *, source_stage):
    metrics = read_json(ctx.stage_dir(source_stage) / "metrics.json")
    path = ctx.output_dir / "tables" / "workload.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "# Prepared grid workload\n\n"
        "| Puzzle | Listed calculations | Traced calculations | Effective calculations |\n"
        "| --- | ---: | ---: | ---: |\n"
        f"| {metrics['id']} | {metrics['listed']} | {metrics['traced']} | {metrics['effective']} |\n",
        encoding="utf-8",
    )
