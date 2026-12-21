"""Ordered recall study handlers. A completed batch covers its ordered questions once."""

from __future__ import annotations

from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from .benchmark import apply_aliases, correct
from .cli import load_questions
from .crystal import CrystalBackend, connect
from .runner import (
    Job,
    SessionUsage,
    fingerprint,
    make_jobs,
    read_attempts,
    run_jobs,
    score_jobs,
)
from .workflow import digest, read_json
from .workflow_results import score_digest


def batch_manifest(manifest: Path, size: int):
    questions = load_questions(manifest)
    if type(size) is not int or size < 1:
        raise ValueError("Expected positive batch size")
    batches = make_jobs(questions, ["prepare"], 1, size)
    return {
        "manifest_sha256": fingerprint(manifest),
        "batch_size": size,
        "batches": [
            {
                "batch": j.batch,
                "prompt": j.prompt,
                "question_ids": [q.id for q in j.questions],
                "prompt_sha256": digest(j.prompt.encode()),
            }
            for j in batches
        ],
    }


def prepare(ctx, *, manifest, batch_size):
    ctx.output("batches", batch_manifest(ctx.path(manifest), batch_size))


def inputs(ctx):
    config = ctx.evaluation_config
    settings = config["execution"]
    runtime = config["runtime"]
    model = config["conditions"]["model"]
    if runtime["overrides"].get("model", model) != model or any(
        type(settings[k]) is not int or settings[k] < 1
        for k in ("repeats", "attempts", "timeout_seconds", "concurrency")
    ):
        raise ValueError(
            "Check the model override and positive recall execution settings"
        )
    recipe = ctx.generation_config["stages"][0]["options"]
    manifest = ctx.experiment_dir / recipe["manifest"]
    batches = read_json(ctx.stage_dir("prepare") / "batches.json")
    if batches != batch_manifest(manifest, recipe["batch_size"]):
        raise ValueError(
            "Frozen recall prompts or order changed. Review the prepared batches."
        )
    crystal = ctx.path(runtime["crystal"])
    options = read_json(crystal)
    provider = options["agents"][runtime["agent"]]["provider"]
    effort = options["providers"][provider]["reasoning_effort"]
    if (
        config["conditions"]["effort"] != effort
        or runtime["overrides"].get("reasoning_effort", effort) != effort
    ):
        raise ValueError("Recall effort differs from the selected runtime")
    aliases = ctx.path(config["scoring"]["aliases"])
    original = load_questions(manifest)
    reviewed = apply_aliases(original, read_json(aliases))
    jobs = make_jobs(reviewed, [model], settings["repeats"], batches["batch_size"])
    identity = {
        "evaluation": config["id"],
        "model": model,
        "requested_effort": effort,
        "agent": runtime["agent"],
        "overrides": runtime["overrides"],
        "runtime_sha256": fingerprint(crystal),
        "aliases_sha256": fingerprint(aliases),
        "batches_sha256": score_digest(batches),
    }
    return identity, jobs, {q.id: q for q in original}


def scored_attempt(job: Job, request, *, source, original):
    if (
        request["model"] != job.model
        or request["repeat"] != job.repeat
        or request["prompt"] != job.prompt
        or request["key"] != f"{job.model}/{job.repeat}/{request['batch']}"
    ):
        raise ValueError(f"Archived request mismatch for {job.key}")
    rows = (
        score_jobs([job], {job.key: request})
        if request["status"] == "succeeded"
        else []
    )
    usage = request.get("usage") or {}
    return {
        "source_run": source,
        "source_key": request["key"],
        "batch": job.batch,
        "repeat": job.repeat,
        "prompt_sha256": digest(job.prompt.encode()),
        "attempt": request["attempt"],
        "status": request["status"],
        "seconds": request["seconds"],
        "started_at_unix": request.get("started_at_unix"),
        "usage": {k: usage.get(k) for k in SessionUsage.__dataclass_fields__},
        "items": [
            {
                "question_id": r["question_id"],
                "correct": r["correct"],
                "status": r["status"],
                "alias_changed_grade": r["correct"]
                and not correct(original[r["question_id"]], r["answer"]),
            }
            for r in rows
        ],
    }


def validate(data, identity, jobs):
    if set(data) != {"condition", "requests"} or data["condition"] != identity:
        raise ValueError(
            "Recall measurement condition changed. Use a separate result directory."
        )
    index = {(j.repeat, j.batch): j for j in jobs}
    seen = set()
    complete = set()
    for r in data["requests"]:
        slot = r["repeat"], r["batch"]
        source = r["source_run"], r["source_key"], r["attempt"]
        job = index.get(slot)
        if (
            not job
            or set(r)
            != {
                "source_run",
                "source_key",
                "batch",
                "repeat",
                "prompt_sha256",
                "attempt",
                "status",
                "seconds",
                "started_at_unix",
                "usage",
                "items",
            }
            or not r["source_run"]
            or source in seen
            or slot in complete
            or r["prompt_sha256"] != digest(job.prompt.encode())
            or not r["source_key"].startswith(f"{job.model}/{job.repeat}/")
            or r["attempt"] < 1
            or set(r["usage"]) != SessionUsage.__dataclass_fields__.keys()
        ):
            raise ValueError(f"Conflicting request or prompt in {source}")
        seen.add(source)
        if r["status"] == "succeeded":
            if [x["question_id"] for x in r["items"]] != [
                q.id for q in job.questions
            ] or any(
                set(x) != {"question_id", "status", "correct", "alias_changed_grade"}
                or type(x["correct"]) is not bool
                or type(x["alias_changed_grade"]) is not bool
                for x in r["items"]
            ):
                raise ValueError("Recall grade coverage or question order changed")
            complete.add(slot)
        elif r["items"]:
            raise ValueError("An unsuccessful request cannot supply grades")
    return complete


def saved(ctx, identity, jobs):
    path = ctx.results_dir / "score/scores.json"
    data = (
        read_json(path) if path.is_file() else {"condition": identity, "requests": []}
    )
    return data, validate(data, identity, jobs)


def measure(ctx):
    """Use isolated sessions for remaining batches. Recover already journaled replies first."""
    identity, jobs, original = inputs(ctx)
    data, done = saved(ctx, identity, jobs)
    pending = [job for job in jobs if (job.repeat, job.batch) not in done]
    if not pending:
        return
    if data["requests"] and not ctx.remaining:
        raise ValueError(
            "Use --remaining to resume recall or choose a fresh results directory"
        )
    settings = ctx.evaluation_config["execution"]
    source = score_digest(
        [identity, str(ctx.results_dir), score_digest(data["requests"])]
    )
    directory = ctx.run_dir / identity["evaluation"] / source
    directory.mkdir(exist_ok=True, parents=True)
    journal = directory / "requests.jsonl"
    lookup = {j.key: j for j in pending}
    earlier = read_attempts(journal)
    offsets = Counter()
    for row in earlier:
        if row["key"] not in lookup or row["prompt"] != lookup[row["key"]].prompt:
            raise ValueError("Private recall journal does not match pending batches")
        offsets[row["key"]] = max(offsets[row["key"]], row["attempt"])
    known = {row["key"] for row in earlier if row["status"] == "succeeded"}
    if known != lookup.keys():
        with connect(
            ctx.path(ctx.evaluation_config["runtime"]["crystal"]),
            directory / "sessions",
        ) as runtime:
            backend = CrystalBackend(
                runtime,
                identity["agent"],
                settings["timeout_seconds"],
                identity["overrides"],
            )
            run_jobs(
                pending,
                backend,
                journal,
                concurrency=settings["concurrency"],
                attempts=settings["attempts"],
                requests_per_minute=settings.get("requests_per_minute"),
                attempt_offsets=offsets,
            )
    records = [
        scored_attempt(lookup[row["key"]], row, source=source, original=original)
        for row in read_attempts(journal)
    ]
    updated = {"condition": identity, "requests": data["requests"] + records}
    complete = validate(updated, identity, jobs)
    ctx.output("scores", updated)
    if len(complete) != len(jobs):
        raise ValueError(
            "Incomplete recall batches. The attempts were saved. Resume with --remaining."
        )


def summarize(ctx):
    identity, jobs, original = inputs(ctx)
    data, completed = saved(ctx, identity, jobs)
    calls = data["requests"]
    by_question = defaultdict(list)
    by_repeat = defaultdict(list)
    for request in calls:
        for item in request["items"]:
            by_question[item["question_id"]].append(item)
            by_repeat[request["repeat"]].append(item)

    def counts(items):
        return {
            "correct": sum(x["correct"] for x in items),
            "scored": len(items),
            "alias_changes": sum(x["alias_changed_grade"] for x in items),
        }

    raw = read_json(
        ctx.experiment_dir / ctx.generation_config["stages"][0]["options"]["manifest"]
    )
    questions = [
        {
            "id": q["id"],
            "group": q["group"],
            "depth": q.get("depth"),
            **counts(by_question[q["id"]]),
        }
        for q in raw
    ]
    subsets = ctx.generation_config.get("subsets", {})
    if any(
        len(ids) != len(set(ids)) or set(ids) - original.keys()
        for ids in subsets.values()
    ):
        raise ValueError("Unknown or repeated recall question in report subset")
    groups = {
        q.group: [k for k, v in original.items() if v.group == q.group]
        for q in original.values()
    }
    usage = {}
    for k in (
        "estimated_cost_usd",
        "input_tokens",
        "output_tokens",
        "reasoning_tokens",
    ):
        values = [x["usage"][k] for x in calls if x["usage"][k] is not None]
        total = sum(Decimal(str(v)) for v in values) if values else None
        usage[k] = (
            str(total)
            if total is not None and k == "estimated_cost_usd"
            else int(total)
            if total is not None
            else None
        )
        usage[k + "_n"] = len(values)
    items = [x for q in by_question.values() for x in q]
    repeats = ctx.evaluation_config["execution"]["repeats"]
    return {
        **identity,
        **counts(items),
        "expected": len(original) * repeats,
        "expected_requests": len(jobs),
        "completed": len(completed),
        "attempts": len(calls),
        "usage": usage,
        "routes": dict(
            Counter(
                f"{r['usage']['auth_mode'] or 'unknown'} / {r['usage']['service_tier'] or 'unknown'}"
                for r in calls
            )
        ),
        "per_repeat": [counts(by_repeat[i]) for i in range(1, repeats + 1)],
        "questions": questions,
        "questions_by_number_correct": {
            str(i): sum(q["correct"] == i and q["scored"] == repeats for q in questions)
            for i in range(repeats + 1)
        },
        "groups": {
            name: counts([x for k in ids for x in by_question[k]])
            for name, ids in groups.items()
        },
        "subsets": {
            name: counts([x for k in ids for x in by_question[k]])
            for name, ids in subsets.items()
        },
    }
