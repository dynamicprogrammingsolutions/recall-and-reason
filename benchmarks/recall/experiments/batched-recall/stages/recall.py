"""Replay a complete historical question batch. No hosted execution or raw reply export."""

from __future__ import annotations

import os
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote

from recallbench.benchmark import Question, apply_aliases, correct, make_prompt
from recallbench.cli import load_questions
from recallbench.runner import Job, SessionUsage, fingerprint, read_attempts, score_jobs
from recallbench.workflow import digest, read_json
from recallbench.workflow_results import score_digest


def select(ctx, *, manifest: str, aliases: str, source_plan: str, batch: int) -> None:
    """Keep the source batch ordinal and ordering, even when selecting just one batch."""
    plan = read_json(ctx.path(source_plan))
    questions = load_questions(ctx.path(manifest))
    additions = read_json(ctx.path(aliases))
    apply_aliases(questions, additions)  # Validate against the full source manifest.
    size = plan["batch_size"]
    if any(type(n) is not int or n < 1 for n in (size, plan["repeats"])):
        raise ValueError("The source plan needs positive batch size and repeats")
    if type(batch) is not int or batch < 1 or (batch - 1) * size >= len(questions):
        raise ValueError("Select an existing, one-based source batch")
    selected = questions[(batch - 1) * size : batch * size]
    prompt = make_prompt(selected).encode("utf-8")
    ctx.output(
        "batch",
        {
            "batch": batch,
            "repeats": plan["repeats"],
            "prompt_sha256": digest(prompt),
            "questions_sha256": fingerprint(ctx.path(manifest)),
            "plan_sha256": fingerprint(ctx.path(source_plan)),
            "additional_answers_sha256": fingerprint(ctx.path(aliases)),
            "questions": [asdict(q) for q in selected],
            "aliases": {q.id: additions[q.id] for q in selected if q.id in additions},
        },
    )
    (ctx.output_dir / "prompt.txt").write_bytes(prompt)


def inputs(ctx) -> tuple[dict, list[Job], dict]:
    directory = ctx.stage_dir("select")
    batch = read_json(directory / "batch.json")
    questions = [Question.load(item) for item in batch["questions"]]
    prompt = (directory / "prompt.txt").read_bytes()
    if (
        digest(prompt) != batch["prompt_sha256"]
        or make_prompt(questions).encode("utf-8") != prompt
    ):
        raise ValueError("Saved prompt differs from the selected questions or order")
    reviewed = tuple(apply_aliases(questions, batch["aliases"]))
    config = ctx.evaluation_config
    model = config["conditions"]["model"]
    runtime = config["runtime"]
    crystal = ctx.path(runtime["crystal"])
    settings = read_json(crystal)
    provider = settings["agents"][runtime["agent"]]["provider"]
    if (
        settings["providers"][provider]["reasoning_effort"]
        != config["conditions"]["effort"]
    ):
        raise ValueError("Requested effort differs from the original runtime")
    jobs = [
        Job(model, repeat, batch["batch"], reviewed)
        for repeat in range(1, batch["repeats"] + 1)
    ]
    identity = {
        "evaluation": config["id"],
        "conditions": config["conditions"],
        "agent": runtime["agent"],
        "config_sha256": fingerprint(crystal),
        "batch_sha256": score_digest(batch),
        "prompt_sha256": batch["prompt_sha256"],
        "batch": batch["batch"],
        "question_ids": [q.id for q in questions],
    }
    return batch, jobs, identity


def verify_export(data: dict, jobs: list[Job], identity: dict) -> None:
    if data["source"] != identity:
        raise ValueError(
            "Recall export does not match the selected batch and evaluation"
        )
    records = data["requests"]
    if [r["key"] for r in records] != [job.key for job in jobs]:
        raise ValueError(
            "Expected exactly one completed request per source repeat in order"
        )
    for job, request in zip(jobs, records, strict=True):
        if (
            set(request) != {"key", "repeat", "attempt", "usage", "items"}
            or set(request["usage"]) - SessionUsage.__dataclass_fields__.keys()
            or any(
                set(item) != {"question_id", "correct", "status", "alias_changed_grade"}
                for item in request["items"]
            )
        ):
            raise ValueError("Unexpected fields in recall export")
        if job.repeat != request["repeat"] or request["attempt"] != 1:
            raise ValueError(
                "Unexpected repeat or attempt identity in the saved recall batch"
            )
        if [item["question_id"] for item in request["items"]] != identity[
            "question_ids"
        ]:
            raise ValueError("Question order differs from the archived batch")
        if any(type(item["correct"]) is not bool for item in request["items"]):
            raise ValueError("Expected a grade for every item in the completed request")


def replay(ctx) -> None:
    batch, jobs, identity = inputs(ctx)
    destination = ctx.output_dir / "scores.json"
    existing = read_json(destination) if destination.exists() else None
    if existing is not None:
        verify_export(existing, jobs, identity)
        if ctx.remaining:
            return
    archive = (ctx.experiment_dir / ctx.generation_config["archive"]).resolve()
    journal = archive / "requests.jsonl"
    if not journal.is_file():
        raise ValueError(
            "Replay needs the local archived requests.jsonl. Use report to rebuild from the saved scores."
        )
    provenance = read_json(archive / "provenance.json")
    if (
        any(provenance[k] != batch[k] for k in ("questions_sha256", "plan_sha256"))
        or any(provenance[k] != identity[k] for k in ("agent", "config_sha256"))
        or read_json(archive / "scoring.json")["additional_answers_sha256"]
        != batch["additional_answers_sha256"]
    ):
        raise ValueError(
            "Archived inputs or reviewed aliases differ from the selected sources"
        )
    attempts = read_attempts(journal)
    reference = read_json(archive / "scores.json")
    original = [Question.load(item) for item in batch["questions"]]
    requests = []
    for job in jobs:
        matches = [r for r in attempts if r["key"] == job.key]
        if len(matches) != 1 or matches[0]["status"] != "succeeded":
            raise ValueError(
                f"Expected a single successful archived attempt for {job.key}"
            )
        attempt = matches[0]
        if any(
            attempt[k] != getattr(job, k)
            for k in ("model", "repeat", "batch", "prompt")
        ):
            raise ValueError(
                f"Archived request differs from the selected job {job.key}"
            )
        scored = score_jobs([job], {job.key: attempt})
        expected = [
            r
            for r in reference
            if (r["model"], r["repeat"], r["batch"])
            == (job.model, job.repeat, job.batch)
        ]
        if scored != expected:
            raise ValueError(
                f"Replayed item grades differ from the archive for {job.key}"
            )
        usage = attempt.get("usage") or {}
        requests.append(
            {
                "key": job.key,
                "repeat": job.repeat,
                "attempt": attempt["attempt"],
                "usage": {k: usage.get(k) for k in SessionUsage.__dataclass_fields__},
                "items": [
                    {
                        "question_id": q.id,
                        "correct": item["correct"],
                        "status": item["status"],
                        "alias_changed_grade": item["correct"]
                        and not correct(q, item["answer"]),
                    }
                    for q, item in zip(original, scored, strict=True)
                ],
            }
        )
    data = {"source": identity, "requests": requests}
    verify_export(data, jobs, identity)
    if existing is not None and existing != data:
        raise ValueError(
            "Replay conflicts with saved evidence. Select a separate results directory."
        )
    ctx.output("scores", data)


USAGE = ("input_tokens", "output_tokens", "reasoning_tokens", "estimated_cost_usd")


def totals(requests: list[dict]) -> dict:
    """Aggregate each completed request once, independently of the item views."""
    items = [item for request in requests for item in request["items"]]
    result = {
        "requests": len(requests),
        "correct": sum(item["correct"] for item in items),
        "scored": len(items),
    }
    for key in USAGE:
        reported = [
            r["usage"][key] for r in requests if r["usage"].get(key) is not None
        ]
        result[key + "_n"] = len(reported)
        result[key] = None
        if reported:
            if key == "estimated_cost_usd":
                result[key] = str(sum(Decimal(str(value)) for value in reported))
            else:
                result[key] = sum(reported)
    return result


def read_evaluation(ctx) -> tuple[dict, list[dict]]:
    batch, jobs, identity = inputs(ctx)
    source = ctx.results_dir / "score/scores.json"
    requests = []
    if source.is_file():
        data = read_json(source)
        verify_export(data, jobs, identity)
        requests = data["requests"]
    questions = []
    for i, question in enumerate(batch["questions"]):
        items = [r["items"][i] for r in requests]
        questions.append(
            {
                "id": question["id"],
                "group": question["group"],
                "correct": sum(item["correct"] for item in items),
                "scored": len(items),
                "alias_changes": sum(item["alias_changed_grade"] for item in items),
            }
        )
    return {
        "id": identity["evaluation"],
        "title": ctx.evaluation_config["title"],
        "expected": len(jobs),
        "request_keys": [r["key"] for r in requests],
        "routes": sorted(
            {
                f"{r['usage'].get('auth_mode') or 'unknown'} / {r['usage'].get('service_tier') or 'unknown'}"
                for r in requests
            }
        ),
        "per_repeat": [{"repeat": r["repeat"], **totals([r])} for r in requests],
        "questions": questions,
        **totals(requests),
    }, requests


def table(lines: list[str], columns: list[str], rows: list[list]) -> None:
    for row in (columns, ["---"] * len(columns), *rows):
        lines.append(
            "| " + " | ".join(str(cell).replace("|", r"\|") for cell in row) + " |"
        )
    lines.append("")


def result(row: dict) -> str:
    return f"{row['correct']}/{row['scored']}" if row["scored"] else "—"


def usage(row: dict, key: str) -> str:
    value = row[key] if row[key] is not None else "—"
    return f"{value} ({row[key + '_n']}/{row['requests']})"


def report(ctx, selected: list, title: str, *, show_groups: bool = True) -> None:
    batch_dir = ctx.stage_dir("select")
    batch = read_json(batch_dir / "batch.json")
    models, requests = [], []
    for evaluation in selected:
        row, group = read_evaluation(evaluation)
        models.append(row)
        requests.extend(group)
    if len({r["key"] for r in requests}) != len(requests):
        raise ValueError("The same archived request appears in multiple evaluations")
    total = {
        "title": "All models",
        "expected": sum(m["expected"] for m in models),
        **totals(requests),
    }

    def link(label: str, path: Path) -> str:
        return f"[{label}]({quote(os.path.relpath(path, ctx.output_dir))})"

    lines = [
        f"# {title}",
        "",
        f"Batch {batch['batch']} · {len(batch['questions'])} questions per request · {batch['repeats']} repeats per model",
        "",
        f"{link('Exact prompt', batch_dir / 'prompt.txt')} · {link('Questions and reviewed aliases', batch_dir / 'batch.json')} · "
        f"{link('Reproduction instructions', ctx.experiment_dir / 'README.md')} · [Report data](data.json)",
        "",
        "## Request accounting",
        "",
    ]
    table(
        lines,
        [
            "Evaluation",
            "Correct / scored",
            "Calls / expected",
            "Input tokens",
            "Output tokens",
            "Reasoning tokens",
            "Estimated USD",
        ],
        [
            [
                m["title"],
                result(m),
                f"{m['requests']}/{m['expected']}",
                *(usage(m, k) for k in USAGE),
            ]
            for m in models + ([total] if len(models) > 1 else [])
        ],
    )
    lines.extend(
        [
            "Parentheses show requests with a reported value out of completed requests. The estimates are API-equivalent values for ChatGPT sessions. Reasoning tokens are included in output tokens.",
            "",
            "Each call answers the whole batch. Filtering or grouping questions does not create additional calls. A dash indicates missing evidence.",
            "",
            "## Item accuracy",
            "",
        ]
    )
    labels = [m["title"] for m in models]
    table(
        lines,
        ["Question", "Source group", *labels],
        [
            [q["id"], q["group"], *(result(m["questions"][i]) for m in models)]
            for i, q in enumerate(batch["questions"])
        ],
    )
    if show_groups:
        lines.extend(["## Source groups", ""])
        groups = dict.fromkeys(q["group"] for q in batch["questions"])
        rows = []
        for group in groups:
            counts = []
            for model in models:
                included = [q for q in model["questions"] if q["group"] == group]
                counts.append(
                    result(
                        {k: sum(q[k] for q in included) for k in ("correct", "scored")}
                    )
                )
            rows.append([group, *counts])
        table(lines, ["Source group", *labels], rows)
    lines.extend(["## Repeats and evidence", ""])
    for evaluation, model in zip(selected, models, strict=True):
        route = ", ".join(model["routes"]) or "unavailable"
        lines.extend(
            [
                f"### {model['title']}",
                "",
                f"Recorded route {route}. Effort comes from the source configuration. Observed effort is unavailable.",
                "",
            ]
        )
        if model["requests"]:
            table(
                lines,
                ["Repeat", "Correct / scored", "Reasoning tokens", "Estimated USD"],
                [
                    [
                        r["repeat"],
                        result(r),
                        usage(r, "reasoning_tokens"),
                        usage(r, "estimated_cost_usd"),
                    ]
                    for r in model["per_repeat"]
                ],
            )
            for q in model["questions"]:
                if q["alias_changes"]:
                    lines.extend(
                        [
                            f"For {q['id']}, {q['alias_changes']} of the {q['scored']} responses received credit through a reviewed alias.",
                            "",
                        ]
                    )
            lines.extend(
                [
                    link(
                        "Scored requests", evaluation.results_dir / "score/scores.json"
                    )
                    + " · "
                    + link("Evaluation", evaluation.config)
                    + " · "
                    + link(
                        "Source runtime",
                        evaluation.path(
                            evaluation.evaluation_config["runtime"]["crystal"]
                        ),
                    ),
                    "",
                ]
            )
        else:
            lines.extend(["No saved measurements for this evaluation.", ""])
    ctx.output(
        "data",
        {
            "prompt_sha256": batch["prompt_sha256"],
            "evaluations": models,
            "total": total,
        },
    )
    (ctx.output_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")


def accuracy(ctx, *, show_groups: bool = True) -> None:
    report(ctx, [ctx], ctx.evaluation_config["title"], show_groups=show_groups)


def compare(ctx, *, evaluations: list[str], show_groups: bool = True) -> None:
    if (
        not isinstance(evaluations, list)
        or not evaluations
        or len(set(evaluations)) != len(evaluations)
        or set(evaluations) - ctx.evaluations.keys()
    ):
        raise ValueError("Select distinct recall evaluations from the plan")
    report(
        ctx,
        [ctx.evaluations[k] for k in evaluations],
        ctx.comparison_config["title"],
        show_groups=show_groups,
    )


def merge(ctx, *, sources: list[Path]) -> set[Path]:
    """Reunite complete archived requests. A request key identifies one original call."""
    from recallbench.runner import json_write

    _, jobs, identity = inputs(ctx)
    requests = {}
    selected = set()
    for root in sources:
        path = root / "score/scores.json"
        if not path.is_file():
            continue
        export = read_json(path)
        if export["source"]["evaluation"] != identity["evaluation"]:
            if root == ctx.results_dir:
                raise ValueError(
                    "Another recall evaluation owns this destination. Use {evaluation} in the path."
                )
            continue
        if export["source"] != identity:
            raise ValueError(f"Incompatible archived batch in {root}")
        seen = set()
        for request in export["requests"]:
            selected.add(root)
            key = request["key"]
            if key in seen or requests.setdefault(key, request) != request:
                raise ValueError(f"Conflicting or duplicate archived request: {key}")
            seen.add(key)
    if not selected - {ctx.results_dir}:
        return set()
    if requests.keys() != {job.key for job in jobs}:
        raise ValueError("Expected complete coverage of the selected archive repeats")
    combined = {"source": identity, "requests": [requests[job.key] for job in jobs]}
    verify_export(combined, jobs, identity)
    directory = ctx.output_dir / "score"
    directory.mkdir()
    json_write(directory / "scores.json", combined)
    return selected
