"""Import the corrected, matched shuffled-JavaScript panel."""

from collections import Counter

from gridbench.loop import LoopSpec
from gridbench.loop_trace_archive import load_catalog, resolve_frozen_spec
from gridbench.workflow import sample_record
from recallbench.runner import read_attempts
from recallbench.workflow import digest, read_json
from recallbench.workflow_runtime import checked_scores


def import_panel(ctx, *, presets, suites, runs, effort, band_edges, prompts_per_band):
    frozen_path = ctx.path(presets)
    catalog = load_catalog([ctx.path(path) for path in suites])
    samples, original = {}, {}
    for point in read_json(frozen_path):
        if point["condition"] != "shuffled-compact-js" or point["id"] in samples:
            raise ValueError(f"Unexpected frozen preset {point['id']}")
        spec = (
            LoopSpec(**point["generation_spec"])
            if "generation_spec" in point
            else resolve_frozen_spec(point, catalog)
        )
        if spec.updates != point["spec"]["rows"]:
            raise ValueError(f"Frozen row count mismatch: {point['id']}")
        samples[point["id"]] = sample_record(
            point["id"],
            point["pair"],
            point["seed"],
            spec,
            "shuffled",
            point["prompt"],
            point["answer"],
        )
        original[point["id"]] = point
    stored_bands = Counter(tuple(p["effective_band"]) for p in original.values())
    expected_bands = {
        edge: prompts_per_band for edge in zip(band_edges, band_edges[1:])
    }
    if stored_bands != expected_bands or any(
        not point["effective_band"][0]
        <= point["sensitive"]
        < point["effective_band"][1]
        for point in original.values()
    ):
        raise ValueError(
            "Frozen panel band membership differs from the evaluation plan"
        )

    scores, sources, verified_journal = [], [], 0
    for run in runs:
        model, route = run["model"], run["route"]
        directory = ctx.path(run["directory"])
        score_path = directory / "scores.json"
        journal_path = directory / "requests.jsonl"
        manifest = read_json(directory / "provenance.json")
        config_hash = digest(ctx.path(run["crystal"]).read_bytes())
        if manifest["config"] != config_hash:
            raise ValueError(f"Recorded configuration mismatch: {model}")
        rows = read_json(score_path)
        if {row["id"] for row in rows} != samples.keys() or len(rows) != len(samples):
            raise ValueError(f"Missing or duplicate scores for {model}")
        journal = {row["key"]: row for row in read_attempts(journal_path)}
        for row in rows:
            sample = samples[row["id"]]
            point = original[row["id"]]
            key = f"{model}/{effort}/{row['id']}"
            if (
                (row["model"], row["effort"], row["auth_mode"], row["service_tier"])
                != (model, effort, "api", route)
                or row["seed"] != sample["seed"]
                or row["condition"] != sample["presentation"]
                or row["gold"] != ",".join(map(str, sample["answer"]))
                or row["ops"] != point["metrics"]["listed_arithmetic_ops"]
                or row["sensitive"] != point["sensitive"]
            ):
                raise ValueError(f"Score mismatch: {key}")
            if journal_path.is_file():
                if journal[key]["prompt"] != sample["prompt"]:
                    raise ValueError(f"Journal prompt mismatch: {key}")
                verified_journal += 1
            scores.append(
                {
                    **row,
                    "id": key,
                    "sample_id": sample["id"],
                    "prompt_sha256": sample["prompt_sha256"],
                    "repeat": 1,
                    "attempt": 1,
                    "invocation": model,
                }
            )
        sources.append(
            {
                "model": model,
                "scores_sha256": digest(score_path.read_bytes()),
                "crystal_sha256": config_hash,
                "journal_checked": journal_path.is_file(),
            }
        )
    ctx.output("samples.lock", list(samples.values()))
    ctx.output("scores", checked_scores(scores, samples))
    ctx.output(
        "provenance",
        {
            "sources": sources,
            "presets_sha256": digest(frozen_path.read_bytes()),
            "expected_effective_counts": {
                k: p["sensitive"] for k, p in original.items()
            },
        },
    )
    coverage = {
        "verified_renderings": len(samples),
        "observations": len(scores),
        "journal_verified": verified_journal,
        "archived_presets": sum(
            p["cohort_source"] == "archive" for p in original.values()
        ),
        "supplemental_presets": sum(
            p["cohort_source"] == "supplement" for p in original.values()
        ),
    }
    ctx.output("coverage", coverage)
    return coverage


def import_sol_archive(ctx, *, runs, panel_workspace=None, suites=()):
    from recallbench.workflow_runtime import frozen_index

    panel = (
        frozen_index(read_json(ctx.path(panel_workspace) / "samples.lock.json"))
        if panel_workspace
        else None
    )
    catalog = load_catalog([ctx.path(path) for path in suites])
    scores, matched, evidence = [], {}, []
    for run in runs:
        directory = ctx.path(run["directory"])
        manifest = read_json(directory / run["manifest"])
        config_hash = digest(ctx.path(run["crystal"]).read_bytes())
        if manifest["config"] != config_hash:
            raise ValueError(f"Archived runtime configuration mismatch: {directory}")
        if "frozen_inputs" in run:
            path = ctx.path(run["frozen_inputs"])
            if digest(path.read_bytes()) != manifest["suites"][run["effort"]]:
                raise ValueError(f"Archived suite checksum mismatch: {path}")
            frozen = read_json(path)
        else:
            frozen = manifest["points"]
        inputs = {p["id"]: p for p in frozen}
        score_path = directory / "scores.json"
        journal_path = directory / "requests.jsonl"
        journal = {row["key"]: row for row in read_attempts(journal_path)}
        run_count = 0
        for row in read_json(score_path):
            sample_id = row["id"]
            if row["condition"] != "shuffled-compact-js" or (
                panel is not None and sample_id not in panel
            ):
                continue
            frozen_point = inputs[sample_id]
            if panel is None:
                if sample_id not in matched:
                    spec = resolve_frozen_spec(frozen_point, catalog)
                    matched[sample_id] = sample_record(
                        sample_id,
                        frozen_point["pair"],
                        frozen_point["seed"],
                        spec,
                        "shuffled",
                        frozen_point["prompt"],
                        frozen_point["answer"],
                    )
                sample = matched[sample_id]
            else:
                sample = panel[sample_id]
            key = f"{row['model']}/{row['effort']}/{sample_id}"
            if (
                row["effort"] != run["effort"]
                or frozen_point["prompt"] != sample["prompt"]
                or frozen_point["answer"] != sample["answer"]
                or row["seed"] != sample["seed"]
                or row["gold"] != ",".join(map(str, sample["answer"]))
                or row["ops"] != frozen_point["metrics"]["listed_arithmetic_ops"]
            ):
                raise ValueError(f"Archived Sol score or sample mismatch: {key}")
            attempt = journal.get(key)
            if journal_path.is_file() and (
                not attempt or attempt["prompt"] != sample["prompt"]
            ):
                raise ValueError(f"Archived Sol journal mismatch: {key}")
            usage = (attempt or {}).get("usage") or {}
            scores.append(
                {
                    **row,
                    **usage,
                    "id": key,
                    "sample_id": sample_id,
                    "prompt_sha256": sample["prompt_sha256"],
                    "repeat": 1,
                    "attempt": 1,
                    "invocation": run["id"],
                }
            )
            matched[sample_id] = sample
            run_count += 1
        evidence.append(
            {
                "id": run["id"],
                "directory": run["directory"],
                "observations": run_count,
                "scores_sha256": digest(score_path.read_bytes()),
                "crystal_sha256": config_hash,
                "journal_checked": journal_path.is_file(),
            }
        )
    ctx.output("samples.lock", list(matched.values()))
    ctx.output("scores", checked_scores(scores, matched))
    ctx.output("provenance", {"sources": evidence})
    coverage = {"matched_prompts": len(matched), "observations": len(scores)}
    ctx.output("coverage", coverage)
    return coverage
