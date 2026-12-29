"""Configured execution paths and append-only, per-attempt scored evidence."""

import fcntl
import json
import os
import subprocess
from contextlib import contextmanager
from pathlib import Path

from .runner import json_write
from .workflow import digest, read_json


def configured_paths(
    experiment, experiment_path, plan_id, evaluation_id, run_dir=None, results_dir=None
):
    paths = experiment.get("paths", {})

    def resolve(override, name, default):
        template = str(override) if override is not None else paths.get(name, default)
        if not isinstance(template, str) or not template:
            raise ValueError(f"Expected a path for {name}")
        target = Path(
            template.replace("{plan}", plan_id).replace("{evaluation}", evaluation_id)
        )
        return (
            Path.cwd() / target
            if override is not None
            else experiment_path.parent / target
        ).resolve()

    if "{evaluation}" in str(
        run_dir if run_dir is not None else paths.get("run_dir", "")
    ):
        raise ValueError("An execution shares one run_dir across plan entries")
    scratch = resolve(run_dir, "run_dir", "runs/{plan}")
    results = resolve(results_dir, "results_dir", "evaluations/{evaluation}/results")
    if results.is_relative_to(scratch) or scratch.is_relative_to(results):
        raise ValueError(
            "Run and results directories must be disjoint so run storage is disposable"
        )
    return scratch, results


@contextmanager
def exclusive_directory(path):
    path.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def score_digest(rows):
    return digest(
        json.dumps(
            rows, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
    )


def selected_crystal(crystal: dict, agent_id: str) -> dict:
    # For named agents/providers, adding another independent entry to the
    # same config does not change the selected model's condition.
    agent = crystal.get("agents", {}).get(agent_id, {})
    provider = agent.get("provider") if isinstance(agent, dict) else None
    if isinstance(provider, str) and provider in crystal.get("providers", {}):
        crystal = {
            **crystal,
            "agents": {agent_id: agent},
            "providers": {provider: crystal["providers"][provider]},
        }
    return crystal


PUBLIC_OVERRIDE_KEYS = {
    "model",
    "reasoning_effort",
    "request_options__reasoning_effort",
    "disable_all_tools",
    "enable_web_search",
    "enable_flex_processing",
    "temperature",
    "top_p",
    "seed",
    "max_tokens",
    "max_output_tokens",
}


def public_overrides(overrides: dict) -> dict:
    """Export only known public request fields. Other settings may carry credentials."""
    public = {
        key: value for key, value in overrides.items() if key in PUBLIC_OVERRIDE_KEYS
    }
    options = overrides.get("request_options")
    if isinstance(options, dict) and isinstance(options.get("reasoning_effort"), str):
        public["request_options"] = {"reasoning_effort": options["reasoning_effort"]}
    return public


def tool_free_overrides(overrides: dict) -> dict:
    for key, value in (("disable_all_tools", True), ("enable_web_search", False)):
        if overrides.get(key, value) is not value:
            raise ValueError(f"Evaluation override conflicts with {key}")
    return {**overrides, "disable_all_tools": True, "enable_web_search": False}


def recorded_conditions(record: dict) -> dict:
    """Earlier catalogs stored both requested values in the override object."""
    if "conditions" in record:
        pair = record["conditions"]
    else:
        overrides = record["overrides"]
        pair = {
            "model": overrides.get("model"),
            "effort": overrides.get("reasoning_effort"),
        }
    if (
        not isinstance(pair, dict)
        or set(pair) != {"model", "effort"}
        or not all(isinstance(v, str) and v for v in pair.values())
    ):
        raise ValueError("Invalid recorded model or effort")
    return pair


def condition_record(evaluation, crystal, scoring, grader_path):
    runtime = evaluation["runtime"]
    overrides = tool_free_overrides(runtime["overrides"])
    crystal = selected_crystal(crystal, runtime["agent"])
    settings = evaluation["execution"]
    return {
        "agent": runtime["agent"],
        "crystal": crystal,
        "overrides": overrides,
        "conditions": evaluation["conditions"],
        "required_auth_mode": settings.get("expected_auth_mode"),
        "required_service_tier": settings.get("expected_service_tier"),
        "scoring": scoring,
        "scorer_sha256": digest(grader_path.read_bytes()),
    }


def recoverable_source(path, content):
    """Use a Git revision and path when the exact bytes exist in the checkout."""

    def git(*args, data=None):
        return subprocess.check_output(
            ["git", "-C", str(path.parent), *args],
            input=data,
            stderr=subprocess.DEVNULL,
        )

    try:
        commit = git("rev-parse", "HEAD").decode().strip()
        blob = git("hash-object", "--stdin", data=content).strip()
        for entry in git("ls-tree", "--full-tree", "-rz", commit).split(b"\0"):
            if entry:
                info, name = entry.split(b"\t", 1)
                if info.split()[-1] == blob:
                    return {"commit": commit, "path": os.fsdecode(name)}
    except (OSError, subprocess.CalledProcessError):
        pass
    return {"content": content.decode()}


def condition_provenance(condition, crystal_path, grader_path):
    return {
        **condition,
        "crystal": recoverable_source(crystal_path, crystal_path.read_bytes()),
        "scorer_source": recoverable_source(grader_path, grader_path.read_bytes()),
    }


def read_scores(directory):
    path = directory / "scores.json"
    rows = read_json(path) if path.exists() else []
    catalog_path = directory / "conditions.json"
    validate_scores(rows, read_json(catalog_path) if catalog_path.exists() else {})
    return rows


def validate_scores(rows, catalog=None):
    catalog = catalog or {}
    superseded = set()
    indexed = {}
    for row in rows:
        key = row["id"]
        if key in indexed or (
            row["correct"] is not None and type(row["correct"]) is not bool
        ):
            raise ValueError(f"Invalid score identity or outcome: {key}")
        target = row.get("supersedes")
        if target is not None:
            old = indexed.get(target)
            if (
                not old
                or target in superseded
                or row["correct"] is None
                or old["correct"] is None
                or (
                    old["measurement_revision"] != row["measurement_revision"]
                    and (
                        old["condition_revision"] not in catalog
                        or row["condition_revision"] not in catalog
                        or condition_measurement(catalog[old["condition_revision"]])
                        != condition_measurement(catalog[row["condition_revision"]])
                    )
                )
                or any(
                    old[k] != row[k]
                    for k in (
                        "presentation",
                        "evaluation",
                        "prompt_sha256",
                        "answer_sha256",
                        "repeat",
                    )
                )
            ):
                raise ValueError(f"Invalid replacement: {key}")
            superseded.add(target)
        indexed[key] = row


def matching_rows(rows, revision, samples, *, include_superseded=False):
    # Match the question and its key even if a later cohort gives it a new local ID.
    identities = {
        (s["prompt_sha256"], score_digest(s["answer"])): key
        for key, s in samples.items()
    }
    if len(identities) != len(samples):
        raise ValueError("Duplicate frozen prompt and answer in selected cohort")
    superseded = {r["supersedes"] for r in rows if r.get("supersedes")}
    selected = []
    for row in rows:
        sample_id = identities.get((row["prompt_sha256"], row.get("answer_sha256")))
        if (
            sample_id is not None
            and row.get("measurement_revision") == revision
            and row.get("presentation") == samples[sample_id].get("presentation")
            and (include_superseded or row["id"] not in superseded)
        ):
            selected.append({**row, "sample_id": sample_id})
    return selected


def check_overlap(key: str, active: list[dict], *, pool: bool) -> None:
    """Independent answers for one repeat need an explicit report selection."""
    slots = {}
    for row in active:
        if row["correct"] is None:
            continue
        slot = (row["sample_id"], row["repeat"])
        if slots.setdefault(slot, row["invocation"]) != row["invocation"] and not pool:
            raise ValueError(
                f"Independent measurements overlap for {key}/{slot}. "
                "Select invocations with --run for a standalone report or set "
                "runs or overlap=pool-attempts in the comparison."
            )


def checked_points(rows, samples):
    if not isinstance(rows, list):
        raise ValueError("The run handler must emit a list of point results")
    indexed = {}
    for row in rows:
        if (
            not isinstance(row, dict)
            or not {"sample_id", "basis", "outcome"} <= row.keys()
        ):
            raise ValueError(f"Incomplete evaluator point result: {row}")
        key = row["sample_id"]
        classification = (row["basis"], row["outcome"])
        if (
            not isinstance(key, str)
            or key not in samples
            or key in indexed
            or classification
            not in [("assumed", "pass"), ("assumed", "fail"), ("unclassified", None)]
        ):
            raise ValueError(f"Invalid evaluator point result: {row}")
        indexed[key] = {
            "sample_id": key,
            "basis": row["basis"],
            "outcome": row["outcome"],
        }
    return indexed


def measurement_slots(samples, repeats, skipped=()):
    if type(repeats) is not int or repeats < 1:
        raise ValueError("Set a positive integer repeat target")
    return [
        (key, repeat)
        for key in samples
        if key not in skipped
        for repeat in range(1, repeats + 1)
    ]


def missing_slots(slots, rows):
    completed = {
        (row["sample_id"], row["repeat"]) for row in rows if row["correct"] is not None
    }
    return [slot for slot in slots if slot not in completed]


def append_measurements(directory, existing, additions, revision, condition):
    """Called under the destination lock. Commit the condition before its scores."""
    indexed = {row["id"]: row for row in existing}
    fresh = []
    for row in additions:
        if row["id"] in indexed:
            if indexed[row["id"]] != row:
                raise ValueError(f"Conflicting saved score: {row['id']}")
        else:
            fresh.append(row)
            indexed[row["id"]] = row
    catalog_path = directory / "conditions.json"
    catalog = read_json(catalog_path) if catalog_path.exists() else {}
    if revision not in catalog:
        catalog[revision] = condition()
        json_write(catalog_path, catalog)
    if fresh:
        combined = existing + fresh
        validate_scores(combined, catalog)
        json_write(directory / "scores.json", combined)


def condition_measurement(record):
    identity = record.get("measurement_identity")
    return (
        score_digest(identity)
        if identity is not None
        else record.get("measurement_revision")
    )


def scored_rows(
    directory: Path, key: str, measurement: str, *, rows=None
) -> list[dict]:
    """Use only rows backed by the execution catalog for this measurement."""
    path = directory / "conditions.json"
    catalog = read_json(path) if path.is_file() else {}
    result = []
    if rows is None:
        rows = read_scores(directory)
    for row in rows:
        if row.get("evaluation") != key:
            continue
        record = catalog.get(row["condition_revision"])
        if not record or record.get("measurement_revision") != row.get(
            "measurement_revision"
        ):
            continue
        canonical = condition_measurement(record)
        if canonical != measurement:
            continue
        if recorded_conditions(record) != {
            "model": row["model"],
            "effort": row["effort"],
        }:
            raise ValueError(f"Incompatible model or effort for {key}")
        corrected = row["status"] in record.get("unscored_statuses", ())
        result.append(
            {
                **row,
                "measurement_revision": canonical,
                **({"correct": None} if corrected else {}),
            }
        )
    return result
