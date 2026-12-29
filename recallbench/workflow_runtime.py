"""Crystal Lattice execution and allowlisted scored exports for workflows."""

from __future__ import annotations

import shutil
from dataclasses import dataclass, replace
from importlib.metadata import PackageNotFoundError, version

from .crystal import CrystalBackend, connect
from .runner import SessionUsage, read_attempts, run_jobs
from .workflow import Context, digest, implementation
from .workflow_results import checked_points, score_digest, tool_free_overrides

USAGE_FIELDS = tuple(SessionUsage.__dataclass_fields__) + ("observed_effort",)
SCORE_FIELDS = (
    "id",
    "sample_id",
    "prompt_sha256",
    "model",
    "effort",
    "repeat",
    "attempt",
    "invocation",
    "status",
    "correct",
    "seconds",
    "started_at_unix",
    *USAGE_FIELDS,
)

REQUEST_FIELDS = ("request_prompt_sha256", "request_system_sha256")


def frozen_index(rows: list[dict]) -> dict[str, dict]:
    index = {}
    for row in rows:
        key = row["id"]
        if key in index or digest(row["prompt"].encode("utf8")) != row["prompt_sha256"]:
            raise ValueError(f"Invalid frozen sample identity or prompt: {key}")
        index[key] = row
    return index


def checked_scores(rows: list[dict], samples: dict[str, dict]) -> list[dict]:
    result = []
    identities = set()
    for row in rows:
        sample = samples[row["sample_id"]]
        if row["prompt_sha256"] != sample["prompt_sha256"] or row["id"] in identities:
            raise ValueError(f"Invalid score identity: {row['id']}")
        if row["correct"] is not None and type(row["correct"]) is not bool:
            raise ValueError(f"Invalid scored outcome: {row['id']}")
        identities.add(row["id"])
        result.append(
            {
                **{key: row.get(key) for key in SCORE_FIELDS},
                **{key: row[key] for key in REQUEST_FIELDS if key in row},
            }
        )
    return result


@dataclass(frozen=True)
class Job:
    key: str
    prompt: str
    model: str
    repeat: int
    batch: int = 1


def jobs_for(samples: dict, ids: list[str], model: str, effort: str, repeats: int):
    if not ids or len(set(ids)) != len(ids) or type(repeats) is not int or repeats < 1:
        raise ValueError("Execution requires unique sample IDs and positive repeats")
    return [
        Job(f"{model}/{effort}/{key}/{repeat}", samples[key]["prompt"], model, repeat)
        for key in ids
        for repeat in range(1, repeats + 1)
    ]


def execute(
    ctx: Context,
    *,
    crystal: str,
    agent: str,
    model: str,
    effort: str,
    repeats: int,
    concurrency: int,
    requests_per_minute: int,
    timeout: int,
    auth_mode: str | None = None,
    service_tier: str | None = None,
    overrides: dict | None = None,
    use_job_settings: bool = True,
    retry_unscored: bool = False,
    selected_jobs: list[str] | None = None,
    attempt_offsets: dict | None = None,
    point_results=(),
    prepare_only=False,
    request_builder=None,
):
    if not effort or any(
        type(n) is not int or n < 1 for n in (concurrency, requests_per_minute, timeout)
    ):
        raise ValueError("Set effort, positive concurrency, request rate, and timeout")
    samples = frozen_index(ctx.input("samples.lock"))
    points = checked_points(list(point_results), samples)
    if prepare_only:
        return {"point_results": list(points.values())}
    expected = ctx.workspace / "prepared-points.json"
    if expected.exists() and points != ctx.input("prepared-points"):
        raise ValueError(
            "Evaluator point results changed between preparation and execution"
        )
    ids = ctx.input("selection")
    jobs = jobs_for(samples, ids, model, effort, repeats)
    if points:
        omitted = {
            job.key for job in jobs_for(samples, list(points), model, effort, repeats)
        }
        jobs = [job for job in jobs if job.key not in omitted]
    if selected_jobs is not None:
        selected = set(selected_jobs)
        jobs = [job for job in jobs if job.key in selected]
        if len(jobs) != len(selected_jobs):
            raise ValueError("Unknown or duplicate job in selection")
    config = ctx.path(crystal)
    try:
        runtime_version = version("crystal-lattice-cli")
    except PackageNotFoundError:
        runtime_version = None
    request = tool_free_overrides(overrides or {})
    if use_job_settings:
        # Standalone workflows historically selected the provider fields here.
        for key, value in (("model", model), ("reasoning_effort", effort)):
            if request.get(key, value) != value:
                raise ValueError(
                    f"Request override conflicts with execution condition: {key}"
                )
            request[key] = value
    manifest = {
        "model": model,
        "effort": effort,
        "agent": agent,
        "repeats": repeats,
        "concurrency": concurrency,
        "requests_per_minute": requests_per_minute,
        "timeout": timeout,
        "auth_mode": auth_mode,
        "service_tier": service_tier,
        "runtime_version": runtime_version,
        "crystal_sha256": digest(config.read_bytes()),
        "plan_sha256": ctx.source_sha256 or digest(ctx.config.read_bytes()),
        "samples": ids,
        "sample_sha256": digest((ctx.workspace / "samples.lock.json").read_bytes()),
        "jobs": [job.key for job in jobs],
    }
    if overrides is not None:
        manifest["overrides"] = request
    messages = {}
    if request_builder is not None:
        for job in jobs:
            sample = samples[job.key.rsplit("/", 2)[1]]
            built = request_builder(sample)
            if not isinstance(built.get("prompt"), str) or not isinstance(
                built.get("overrides"), dict
            ):
                raise ValueError(
                    "A prepared request needs prompt text and an override object"
                )
            actual = tool_free_overrides({**request, **built["overrides"]})
            system = actual.get("system_message")
            messages[job.key] = {
                "prompt": built["prompt"],
                "overrides": actual,
                "prompt_sha256": digest(built["prompt"].encode()),
                "system_sha256": digest(system.encode())
                if isinstance(system, str)
                else None,
            }
        manifest["request_inputs_sha256"] = score_digest(messages)
    log = ctx.workspace / "requests.jsonl"
    saved_manifest = ctx.workspace / "invocation.json"
    if saved_manifest.exists() and ctx.input("invocation") != manifest:
        raise ValueError("Invocation inputs changed. Select a fresh workspace.")
    if log.exists() and not saved_manifest.exists():
        raise ValueError("Request journal requires its invocation manifest")
    ctx.output("invocation", manifest)
    if request_builder is not None:
        ctx.output("request-inputs", messages)
    attempts = read_attempts(log)
    by_key = {job.key: job for job in jobs}
    if any(
        row["key"] not in by_key or row["prompt"] != by_key[row["key"]].prompt
        for row in attempts
    ):
        raise ValueError("Request journal differs from the frozen jobs")
    seen = {
        row["key"]
        for row in attempts
        if not retry_unscored or row["status"] == "succeeded"
    }
    offsets = {
        **(attempt_offsets or {}),
        **{row["key"]: row["attempt"] for row in attempts},
    }
    pending = [job for job in jobs if job.key not in seen]
    if pending:
        with connect(config, ctx.workspace / "sessions") as runtime:
            backend = CrystalBackend(
                runtime,
                agent,
                timeout,
                request,
                auth_mode,
                service_tier,
                use_job_model=False,
            )

            def send(job):
                if request_builder is None:
                    return backend(job)
                sent = messages[job.key]
                prepared = CrystalBackend(
                    runtime,
                    agent,
                    timeout,
                    sent["overrides"],
                    auth_mode,
                    service_tier,
                    use_job_model=False,
                )
                return prepared(replace(job, prompt=sent["prompt"]))

            run_jobs(
                pending,
                send if request_builder is not None else backend,
                log,
                concurrency=concurrency,
                attempts=1,
                requests_per_minute=requests_per_minute,
                attempt_offsets=offsets,
            )
    return {"scheduled": len(jobs), "submitted": len(pending)}


def score(ctx: Context, *, grader: str):
    grade, _ = implementation(grader, ctx)
    samples = frozen_index(ctx.input("samples.lock"))
    plan = ctx.input("invocation")
    jobs = jobs_for(
        samples, plan["samples"], plan["model"], plan["effort"], plan["repeats"]
    )
    sample_ids = [key for key in plan["samples"] for _ in range(plan["repeats"])]
    by_key = {job.key: row_id for job, row_id in zip(jobs, sample_ids, strict=True)}
    rows = []
    request_inputs = (
        ctx.input("request-inputs")
        if (ctx.workspace / "request-inputs.json").exists()
        else {}
    )
    for attempt in read_attempts(ctx.workspace / "requests.jsonl"):
        sample = samples[by_key[attempt["key"]]]
        if digest(attempt["prompt"].encode("utf8")) != sample["prompt_sha256"]:
            raise ValueError(f"Journal prompt mismatch: {attempt['key']}")
        correct, status = None, attempt["status"]
        if status == "succeeded":
            correct, status = grade(attempt["response"], sample["answer"])
        rows.append(
            {
                **(attempt.get("usage") or {}),
                "id": f"{attempt['key']}/{attempt['attempt']}",
                "sample_id": sample["id"],
                "prompt_sha256": sample["prompt_sha256"],
                "model": plan["model"],
                "effort": plan["effort"],
                "repeat": attempt["repeat"],
                "attempt": attempt["attempt"],
                "invocation": ctx.workspace.name,
                "correct": correct,
                "status": status,
                "seconds": attempt.get("seconds"),
                "started_at_unix": attempt.get("started_at_unix"),
                **(
                    {
                        "request_prompt_sha256": request_inputs[attempt["key"]][
                            "prompt_sha256"
                        ],
                        "request_system_sha256": request_inputs[attempt["key"]][
                            "system_sha256"
                        ],
                    }
                    if attempt["key"] in request_inputs
                    else {}
                ),
            }
        )
    ctx.output("scores", checked_scores(rows, samples))
    return {"records": len(rows)}


def publish(ctx: Context, *, destination: str):
    from .workflow_import import IMPORTS_FILE, read_scored_run

    samples, scores = read_scored_run(ctx.workspace)
    target = ctx.path(destination)
    source = ctx.workspace / "report"
    if not (source / "report.md").is_file():
        raise ValueError("Generate the report before publication")
    target.mkdir(parents=True, exist_ok=False)
    public = Context(ctx.config, target)
    public.output("samples.lock", list(samples.values()))
    public.output("scores", scores)
    for name in (
        IMPORTS_FILE,
        "metrics.json",
        "coverage.json",
        "memberships.json",
        "provenance.json",
        "invocation.json",
    ):
        artifact = ctx.workspace / name
        if artifact.is_file():
            shutil.copyfile(artifact, target / name)
    for artifact in sorted(ctx.workspace.glob("stage-*.json")):
        shutil.copyfile(artifact, target / artifact.name)
    shutil.copytree(source, target / "report")
    return {"samples": len(samples), "records": len(scores)}
