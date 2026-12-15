"""Prepare, analyze and render one grid from a shared structured program."""

from dataclasses import asdict

from gridbench.loop import LoopSpec, generate as generate_loop
from gridbench.loop_analyze import evaluate
from gridbench.loop_render import (
    RENDERER_VERSION,
    Definition,
    Program,
    expand,
    javascript_prompt,
    shuffle,
    table_prompt,
)
from gridbench.loop_trace import analyze_trace
from recallbench.runner import json_write
from recallbench.workflow import digest, read_json
from recallbench.workflow_measurements import PromptMeasurement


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


def read_program(puzzle: dict) -> Program:
    data = puzzle["program"]
    return Program(
        data["modulus"],
        tuple(
            Definition(
                row["id"], row["constant"], tuple(row["arguments"]), row["functions"]
            )
            for row in data["definitions"]
        ),
        tuple(data["outputs"]),
    )


def analyze(ctx, *, source_stage):
    source = ctx.stage_dir(source_stage) / "puzzle.json"
    puzzle = read_json(source)
    program = read_program(puzzle)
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


def render(ctx, *, presentation: str, source_stage: str = "generate") -> None:
    source = ctx.stage_dir(source_stage) / "puzzle.json"
    puzzle = read_json(source)
    program = read_program(puzzle)
    layout = shuffle(program, puzzle["seed"])
    if presentation == "positional-table":
        variant = "shuffled-table"
        prompt = table_prompt(program, layout)
    elif presentation == "javascript":
        variant = "shuffled-compact-js"
        prompt = javascript_prompt(program, layout, defer=True).text
    else:
        raise ValueError(f"Unknown grid presentation: {presentation}")

    evaluation_id = ctx.evaluation_config["id"]
    metadata = ctx.output_dir / "presentation.json"
    if metadata.exists() and read_json(metadata)["evaluation"] != evaluation_id:
        raise ValueError(
            "This grid renderer uses one prompt per directory. Include {evaluation} in the results path."
        )
    payload = prompt.encode("utf-8")
    (ctx.output_dir / "prompt.txt").write_bytes(payload)
    json_write(
        metadata,
        {
            "evaluation": evaluation_id,
            "puzzle_id": puzzle["id"],
            "puzzle_sha256": digest(source.read_bytes()),
            "presentation": variant,
            "renderer": RENDERER_VERSION,
            "prompt_sha256": digest(payload),
        },
    )


def measurement(ctx) -> PromptMeasurement:
    key = ctx.evaluation_config["id"]
    rendered = ctx.stage_dir("render", evaluation=key)
    metadata = read_json(rendered / "presentation.json")
    source = ctx.stage_dir("generate") / "puzzle.json"
    puzzle = read_json(source)
    if metadata["evaluation"] != key or metadata["puzzle_sha256"] != digest(
        source.read_bytes()
    ):
        raise ValueError(
            "Rendered grid does not match the selected evaluation and input"
        )
    return PromptMeasurement.from_sample(
        ctx,
        {
            "id": metadata["puzzle_id"],
            "presentation": metadata["presentation"],
            "input_sha256": metadata["puzzle_sha256"],
            "prompt": (rendered / "prompt.txt").read_bytes().decode("utf-8"),
            "prompt_sha256": metadata["prompt_sha256"],
            "answer": puzzle["answer"],
        },
    )


def submit(ctx) -> None:
    measurement(ctx).collect()


def score(ctx) -> None:
    measurement(ctx).export_scores()
