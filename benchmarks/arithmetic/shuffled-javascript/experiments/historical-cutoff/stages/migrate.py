"""Reconcile the private Task 180 archive into a fresh candidate workspace."""

from pathlib import Path

from gridbench.identity import archived_entry
from gridbench.sweep import grade
from gridbench.workflow import read_csv
from recallbench.runner import json_write, read_attempts
from recallbench.workflow import Context, digest, read_json, run_stage
from recallbench.workflow_plan import inspect_plan
from recallbench.workflow_points import save_points
from recallbench.workflow_results import (
    condition_provenance,
    score_digest,
    validate_scores,
)
from recallbench.workflow_runtime import USAGE_FIELDS, frozen_index


def checksum(path: Path) -> str:
    return digest(path.read_bytes())


def reconcile(
    ctx: Context, *, archived_configs: dict, archive_workflow: str, plan: str
) -> dict:
    if any(ctx.workspace.iterdir()):
        raise ValueError("Import into an empty workspace to preserve existing evidence")
    owner = ctx.path(archive_workflow)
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
    by_model = {e["conditions"]["model"]: key for key, e in entries.items()}
    selection = read_json(plan_path.parent / read_json(plan_path)["comparison"])["runs"]
    root = ctx.workspace / "replay"
    coverage = run_stage(owner, root, "import")
    samples = frozen_index(read_json(root / "samples.lock.json"))
    if list(samples.values()) != read_json(Path(resolved["experiment"]["samples"])):
        raise ValueError("Frozen samples differ from the archive")
    checked = {r["id"]: r for r in read_json(root / "scores.json")}
    scores = {key: [] for key in entries}
    provenance = read_json(root / "provenance.json")
    sources = []
    excluded = 0
    for source in provenance["sources"]:
        path = (owner.parent / source["source"]).resolve()
        original = read_json(path / "provenance.json")
        run = original["run"]
        key = by_model[run["model"]]
        entry = entries[key]
        settings = entry["execution"]
        phase = path.name
        if (
            phase not in selection[key]
            or original["config"] != checksum(Path(entry["runtime"]["crystal"]))
            or original["suites"]
            != {entry["conditions"]["effort"]: source["frozen_inputs_sha256"]}
            or run["agent"] != entry["runtime"]["agent"]
            or run["timeout"] != settings["timeout_seconds"]
            or any(
                run[k] != settings[k] for k in ("concurrency", "requests_per_minute")
            )
        ):
            raise ValueError(f"Unexpected archived conditions for {key}/{phase}")
        journal = path / "requests.jsonl"
        attempts = read_attempts(journal)
        requests = {r["key"]: r for r in attempts}
        originals = read_json(path / "scores.json")
        if len(requests) != len(attempts) or len(requests) != len(originals):
            raise ValueError(f"Expected a unique archived request per score in {path}")
        kept = 0
        for row in originals:
            request_id = "/".join((row["model"], row["effort"], row["id"]))
            attempt = requests.pop(request_id)
            if row["condition"] == "ordered-compact-js":
                excluded += 1
                continue
            item = checked.pop(request_id)
            sample = samples[item["sample_id"]]
            usage = attempt.get("usage") or {}
            outcome = (
                grade(attempt["response"], sample["answer"])
                if attempt["status"] == "succeeded"
                else (None, attempt["status"])
            )
            if (
                item["invocation"] != source["source"]
                or item["model"] != run["model"]
                or (item["correct"], item["status"]) != outcome
                or item["seconds"] != attempt["seconds"]
                or any(item[k] != attempt[k] for k in ("model", "repeat", "attempt"))
                or any(item[k] != usage.get(k) for k in USAGE_FIELDS)
            ):
                raise ValueError(f"Unreconciled score or usage for {request_id}")
            scores[key].append(
                {
                    **item,
                    "id": f"{phase}/{key}-chatgpt/{request_id}",
                    "source_score_id": request_id,
                    "invocation": phase,
                    "evaluation": key,
                    "started_at_unix": attempt["started_at_unix"],
                    "answer_sha256": score_digest(sample["answer"]),
                    "condition_revision": entry["condition_revision"],
                    "measurement_revision": entry["measurement_revision"],
                    "presentation": sample["presentation"],
                }
            )
            kept += 1
        sources.append(
            {
                "evaluation": key,
                "invocation": phase,
                "source": path.relative_to(owner.parents[3]).as_posix(),
                "selected": kept,
                "excluded_ordered": len(originals) - kept,
                "order_seed": run["order_seed"],
                "stage_call_cap": run["stage_call_cap"],
                "sha256": {
                    name: checksum(path / name)
                    for name in (
                        "scores.json",
                        "requests.jsonl",
                        "frozen-inputs.json",
                        "provenance.json",
                    )
                },
            }
        )
    if (
        checked
        or excluded != 32
        or len(sources) != 20
        or coverage
        != {
            "observations": 230,
            "verified_renderings": 77,
            "journal_verified": 230,
            "original_band_rows": 52,
            "correct": 94,
            "incorrect": 134,
            "unscored": 2,
        }
    ):
        raise ValueError("Unexpected archive coverage")
    frozen = read_json(Path(resolved["experiment"]["groups"]["file"]))
    bands = next(
        dim["groups"] for dim in frozen["dimensions"] if dim["id"] == "listed-work"
    )
    original_bands = read_csv(
        owner.parent
        / read_json(owner)["stages"]["import"]["options"]["historical_bands"]
    )
    observed = {}
    for key, rows in scores.items():
        entry = entries[key]
        validate_scores(rows)
        sampled = {r["sample_id"] for r in rows}
        if (
            len(sampled) != len(rows)
            or sampled != samples.keys() - entry["point_results"].keys()
            or list(dict.fromkeys(r["invocation"] for r in rows)) != selection[key]
        ):
            raise ValueError(f"Historical selection differs from the plan for {key}")
        for group in bands:
            lo, hi = group["interval"]
            labels = [
                r["correct"] for r in rows if r["sample_id"] in group["sample_ids"]
            ]
            observed[entry["conditions"]["model"], lo, hi - 1] = (
                len(labels),
                labels.count(True),
                labels.count(False),
                labels.count(None),
            )
    if observed != {
        (b["model"], int(b["operations_from"]), int(b["operations_through"])): tuple(
            int(b[k]) for k in ("attempted", "correct", "incorrect", "unscored")
        )
        for b in original_bands
    }:
        raise ValueError("Frozen listed bands differ from original coverage")
    exports = {}
    for key, rows in scores.items():
        entry = entries[key]
        directory = Path(entry["results_dir"])
        save_points(entry)
        condition = condition_provenance(
            entry["condition"],
            Path(entry["runtime"]["crystal"]),
            Path(entry["grader_path"]),
        )
        condition.update(
            measurement_revision=entry["measurement_revision"], endpoint_sha256=None
        )
        json_write(
            directory / "conditions.json", {entry["condition_revision"]: condition}
        )
        json_write(directory / "scores.json", rows)
        exports[key] = {
            "condition_revision": entry["condition_revision"],
            "evaluation_sha256": checksum(Path(entry["config"])),
            "observations": len(rows),
            "observations_sha256": score_digest(sorted(rows, key=lambda r: r["id"])),
            "scores_sha256": checksum(directory / "scores.json"),
        }
    output = ctx.workspace / "executions"
    output.mkdir()
    json_write(
        output / "historical.json",
        {
            "version": 1,
            "kind": "plan-execution",
            "id": "historical",
            "plan": "../" + plan,
            "plan_sha256": checksum(plan_path),
            "runs": selection,
            "coverage": {**coverage, "excluded_ordered": excluded, "unmatched": 0},
            "source_score_id": "Original request key, formed from model/effort/sample ID",
            "original_scores_sha256": provenance["archived_scores_sha256"],
            "original_bands_sha256": provenance["archived_bands_sha256"],
            "samples_sha256": checksum(root / "samples.lock.json"),
            "groups_sha256": checksum(Path(resolved["experiment"]["groups"]["file"])),
            "exports": exports,
            "sources": sources,
        },
    )
    return coverage
