"""Regrade the shuffled Sol and corrected panel sources into a fresh export."""

from pathlib import Path

from gridbench.identity import archived_entry
from gridbench.panel import selected_samples
from gridbench.sweep import grade
from recallbench.runner import fingerprint, json_write, read_attempts
from recallbench.workflow import Context, read_json, run_stage
from recallbench.workflow_plan import inspect_plan
from recallbench.workflow_results import (
    condition_provenance,
    score_digest,
    validate_scores,
)
from recallbench.workflow_runtime import USAGE_FIELDS, checked_scores


def checked_source(owner, declaration):
    directory = (owner.parent / declaration["directory"]).resolve()
    name = declaration.get("manifest", "provenance.json")
    manifest = read_json(directory / name)
    files = {
        f: fingerprint(directory / f) for f in (name, "scores.json", "requests.jsonl")
    }
    attempts = read_attempts(directory / "requests.jsonl")
    journal = {r["key"]: r for r in attempts}
    original = read_json(directory / "scores.json")
    if len(journal) != len(attempts) or len(journal) != len(original):
        raise ValueError(f"Expected one request per saved result in {directory}")
    if "jobs" in manifest and set(manifest["jobs"]) != journal.keys():
        raise ValueError(f"Archived job selection changed in {directory}")
    selected = {}
    for row in original:
        request = "/".join((row["model"], row["effort"], row["id"]))
        if row["condition"] == "shuffled-compact-js":
            selected[request] = (row, journal.pop(request))
        elif row["condition"] != "ordered-compact-js":
            raise ValueError(f"Unexpected archived presentation for {request}")
    if any(not k.endswith("--ordered-compact-js") for k in journal):
        raise ValueError("Unmatched shuffled requests")
    return (
        manifest,
        selected,
        {
            "source": directory.relative_to(owner.parents[3]).as_posix(),
            "selected": len(selected),
            "excluded_ordered": len(journal),
            "sha256": files,
        },
    )


def check_condition(entry, manifest, suite):
    schedule = entry["execution"]
    runtime = entry["runtime"]
    model = entry["conditions"]["model"]
    effort = entry["conditions"]["effort"]
    if (
        manifest["config"] != fingerprint(Path(runtime["crystal"]))
        or schedule["repeats"] != 1
    ):
        raise ValueError(f"Incompatible archive config for {model}")
    if "run" in manifest:
        settings = manifest["run"]
        if (
            settings["agent"] != runtime["agent"]
            or settings["model"] != model
            or settings["required_auth_mode"] != "api"
            or settings["required_service_tier"] not in ("flex", "standard")
            or manifest["suites"] != {effort: fingerprint(suite)}
        ):
            raise ValueError(f"Archived route or suite changed for {model}")
        entry["condition"] = {
            **entry["condition"],
            "required_auth_mode": "api",
            "required_service_tier": settings["required_service_tier"],
        }
        entry["condition_revision"] = score_digest(entry["condition"])
    else:
        settings = manifest
        if runtime["agent"] != "codex-reason" or effort != "medium":
            raise ValueError(f"Invalid historical ChatGPT condition for {model}")
    if (
        schedule["timeout_seconds"] != settings["timeout"]
        or schedule["concurrency"] != settings["concurrency"]
        or schedule["requests_per_minute"]
        != settings.get("requests_per_minute", settings.get("rate"))
    ):
        raise ValueError(f"Archive execution schedule changed for {model}")


def import_source(ctx, source, owner, entries, samples, members):
    path = ctx.workspace / source
    run_stage(owner, path, "import")
    frozen = read_json(path / "samples.lock.json")
    if {s["id"] for s in frozen} != set(members) or any(
        s != samples[s["id"]] for s in frozen
    ):
        raise ValueError(
            f"Prompt, presentation, key or membership mismatch in {source}"
        )
    options = read_json(owner)["stages"]["import"]["options"]
    runs = {r.get("model", r.get("id")): r for r in options["runs"]}
    sources = {name: checked_source(owner, decl) for name, decl in runs.items()}
    index = {
        (e["conditions"]["model"], e["conditions"]["effort"]): key
        for key, e in entries.items()
    }
    by_key = {}
    for item in read_json(path / "scores.json"):
        run = item["invocation"]
        manifest, original, record = sources[run]
        key = index[item["model"], item["effort"]]
        if key not in by_key:
            suite = runs[run].get("frozen_inputs", options.get("presets"))
            check_condition(
                entries[key], manifest, owner.parent / suite if suite else None
            )
            record.setdefault("evaluations", []).append(key)
            by_key[key] = []
        row, request = original.pop(item["id"])
        sample = samples[item["sample_id"]]
        usage = request["usage"]
        if (
            request["status"] != "succeeded"
            or request["prompt"] != sample["prompt"]
            or request["response"] != row["answer"]
            or request["model"] != item["model"]
            or usage["auth_mode"] != ("api" if "run" in manifest else "chatgpt")
            or usage["service_tier"]
            != (
                "flex"
                if entries[key]["condition"]["required_service_tier"] == "flex"
                else "default"
            )
            or grade(request["response"], sample["answer"])
            != (item["correct"], item["status"])
            or any(request[k] != item[k] for k in ("repeat", "attempt", "seconds"))
            or any(row[k] != usage.get(k) for k in USAGE_FIELDS if k in row)
        ):
            raise ValueError(f"Unreconciled request {item['id']}")
        phase = "explicit-medium" if source == "panel" else run
        scored = checked_scores(
            [{**item, **usage, "started_at_unix": request["started_at_unix"]}], samples
        )[0]
        route = entries[key]["condition"]["required_service_tier"] or "chatgpt"
        by_key[key].append(
            {
                **scored,
                "id": f"{phase}/{key}-{route}/{item['id']}",
                "invocation": phase,
                "source_score_id": item["id"],
                "evaluation": key,
                "answer_sha256": score_digest(sample["answer"]),
                "condition_revision": entries[key]["condition_revision"],
                "measurement_revision": entries[key]["measurement_revision"],
                "presentation": sample["presentation"],
            }
        )
    if any(remaining for _, remaining, _ in sources.values()):
        raise ValueError(f"Unreconciled journal in {source}")
    for key, rows in by_key.items():
        validate_scores(rows)
        if {x["sample_id"] for x in rows} != set(members) or len(rows) != len(members):
            raise ValueError(f"Incomplete historical coverage for {key}")
        entry = entries[key]
        output = Path(entry["results_dir"])
        output.mkdir(parents=True)
        condition = condition_provenance(
            entry["condition"],
            Path(entry["runtime"]["crystal"]),
            Path(entry["grader_path"]),
        )
        condition.update(
            measurement_revision=entry["measurement_revision"], endpoint_sha256=None
        )
        json_write(output / "conditions.json", {entry["condition_revision"]: condition})
        json_write(output / "scores.json", rows)
    return by_key, [record for _, _, record in sources.values()]


def reconcile(
    ctx: Context,
    *,
    archived_configs: dict,
    plan: str,
    cutoff: str,
    sol: str,
    panel: str,
) -> dict:
    if any(ctx.workspace.iterdir()):
        raise ValueError("Choose an empty workspace for archive reconciliation")
    plan_path = ctx.path(plan)
    resolved = inspect_plan(
        plan_path,
        discover_results=False,
        results_dir=ctx.workspace / "evaluations/{evaluation}/results",
    )
    entries = {
        key: archived_entry(
            entry, ctx.path(archived_configs[entry["runtime"]["agent"]])
        )
        for key, entry in resolved["evaluations"].items()
    }
    samples = selected_samples(resolved)
    experiment = resolved["experiment"]
    groups = {
        g["id"]: g["sample_ids"]
        for d in experiment["groups"]["dimensions"]
        if d["id"] == "cohort"
        for g in d["groups"]
    }
    if (
        len(samples) != 80
        or len(groups["balanced"]) != 40
        or len(groups["sol"]) != 73
        or len(groups["matched"]) != 37
        or set(groups["matched"])
        != set(groups["cutoff"]) & set(groups["sol"]) & set(groups["balanced"])
    ):
        raise ValueError("Unexpected frozen cohort selection")
    prior = read_json(ctx.path(cutoff))
    rows = {}
    sources = []
    for key, saved in prior["exports"].items():
        directory = Path(entries[key]["config"]).parent / "results"
        rows[key] = [
            r
            for r in read_json(directory / "scores.json")
            if r["invocation"] in prior["runs"][key]
        ]
        if (
            score_digest(sorted(rows[key], key=lambda r: r["id"]))
            != saved["observations_sha256"]
            or entries[key]["condition_revision"] != saved["condition_revision"]
        ):
            raise ValueError(f"Original cutoff changed for {key}")
    for source, workflow, group in [("sol", sol, "sol"), ("panel", panel, "balanced")]:
        imported, records = import_source(
            ctx, source, ctx.path(workflow), entries, samples, groups[group]
        )
        rows.update(imported)
        sources.extend(records)
    if (
        rows.keys() != entries.keys()
        or sum(map(len, rows.values())) != 802
        or sum(r["excluded_ordered"] for r in sources) != 95
    ):
        raise ValueError("Unexpected combined archive coverage")
    views = {}
    for group in ("all", "matched"):
        selected = set(groups[group])
        exports = {}
        for key in entries:
            data = [r for r in rows[key] if r["sample_id"] in selected]
            exports[key] = {
                "evaluation_sha256": fingerprint(Path(entries[key]["config"])),
                "condition_revision": entries[key]["condition_revision"],
                "observations": len(data),
                "scored": sum(r["correct"] is not None for r in data),
                "observations_sha256": score_digest(
                    sorted(data, key=lambda r: r["id"])
                ),
            }
        views[group] = exports
    record = {
        "version": 1,
        "kind": "plan-execution",
        "id": "extended",
        "plan": "../plans/" + plan_path.name,
        "plan_sha256": fingerprint(plan_path),
        "samples_sha256": fingerprint(Path(experiment["samples"])),
        "groups_sha256": fingerprint(Path(experiment["groups"]["file"])),
        "runs": {
            k: list(dict.fromkeys(r["invocation"] for r in rows[k])) for k in entries
        },
        "cutoff": {"file": Path(cutoff).name, "sha256": fingerprint(ctx.path(cutoff))},
        "sources": sources,
        "views": views,
    }
    ctx.output("extended", record)
    return {
        name: sum(v["observations"] for v in data.values())
        for name, data in views.items()
    }
