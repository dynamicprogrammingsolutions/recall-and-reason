"""Grid-owned request templates and the frozen format-compliance pilot."""

from pathlib import Path
from string import Formatter

from recallbench.workflow import digest, read_json
from recallbench.workflow_runtime import frozen_index

MESSAGE_KEYS = ("system_message", "user_message")
TEMPLATE_FIELDS = {"expected_count", "program", "prompt"}


def validate_templates(templates):
    for key, text in templates.items():
        if key not in MESSAGE_KEYS or not isinstance(text, str) or not text.strip():
            raise ValueError(f"Expected a nonempty grid {key} template")
        for _, name, spec, conversion in Formatter().parse(text):
            if name is not None and (name not in TEMPLATE_FIELDS or spec or conversion):
                raise ValueError(f"Unknown or formatted grid placeholder: {name}")
    return templates


def configured_templates(evaluation):
    """Preserve stage ownership; multiple grid stages may have distinct texts."""
    result = {}
    for stage in evaluation["stages"]:
        if stage["use"] == "gridbench.panel:evaluate":
            options = stage.get("options", {})
            unknown = options.keys() - set(MESSAGE_KEYS)
            if unknown:
                raise ValueError(f"Unknown grid evaluation options: {sorted(unknown)}")
            templates = {k: options[k] for k in MESSAGE_KEYS if k in options}
            if templates:
                result[stage["id"]] = validate_templates(templates)
    return result


def render_request(sample, **templates):
    """Render complete messages without changing the canonical frozen sample."""
    validate_templates(templates)
    needs_program = any(
        name == "program"
        for text in templates.values()
        for _, name, _, _ in Formatter().parse(text)
    )
    program = ""
    if needs_program:
        _, separator, program = sample["prompt"].partition("\n\n")
        if not separator or not program.startswith("const F="):
            raise ValueError(
                "The program placeholder requires a frozen grid JavaScript prompt"
            )
    values = {
        "expected_count": len(sample["answer"]),
        "program": program,
        "prompt": sample["prompt"],
    }
    rendered = {k: text.format_map(values) for k, text in templates.items()}
    return {
        "prompt": rendered.get("user_message", sample["prompt"]),
        "overrides": {"system_message": rendered["system_message"]}
        if "system_message" in rendered
        else {},
    }


def prepare(ctx, *, source, selections):
    root = ctx.path(source)
    original = root / "generation/extended"
    samples = frozen_index(read_json(original / "samples.lock.json"))
    metrics = {row["id"]: row for row in read_json(original / "metrics.json")}
    selected = list(
        dict.fromkeys(
            k
            for cases in selections.values()
            for case in cases
            for k in case["sample_ids"]
        )
    )
    ctx.output("samples.lock", [samples[k] for k in selected])
    ctx.output("metrics", [metrics[k] for k in selected])
    ctx.output(
        "stage-analyze",
        {
            "implementation": "gridbench.answer_format:prepare",
            "implementation_sha256": digest(Path(__file__).read_bytes()),
            "metrics_sha256": digest((ctx.output_dir / "metrics.json").read_bytes()),
            "samples_sha256": digest(
                (ctx.output_dir / "samples.lock.json").read_bytes()
            ),
            "source_samples_sha256": digest(
                (original / "samples.lock.json").read_bytes()
            ),
            "source_metrics_sha256": digest((original / "metrics.json").read_bytes()),
        },
    )
    dimensions = [
        {
            "id": "cohort",
            "groups": [
                {
                    "id": model,
                    "label": model,
                    "sample_ids": [k for case in cases for k in case["sample_ids"]],
                }
                for model, cases in selections.items()
            ],
        }
    ]
    dimensions.extend(
        {"id": model + "-roles", "groups": cases} for model, cases in selections.items()
    )
    ctx.output(
        "groups",
        {
            "version": 1,
            "samples_sha256": digest(
                (ctx.output_dir / "samples.lock.json").read_bytes()
            ),
            "dimensions": dimensions,
        },
    )
    return {"instances": len(selected), "models": len(selections)}
