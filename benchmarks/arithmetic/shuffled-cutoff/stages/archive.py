"""Import the saved shuffled cutoff sweep and reconcile the original bands."""

from collections import Counter

from gridbench.loop_trace_archive import load_catalog, replay, resolve_frozen_spec
from gridbench.workflow import read_csv, sample_record
from recallbench.runner import read_attempts
from recallbench.workflow import digest, read_json
from recallbench.workflow_runtime import checked_scores


def imported_usage(record, score):
    usage = (record or {}).get("usage") or {}
    return {**usage, "reasoning_tokens": score.get("reasoning_tokens")}


def import_archive(ctx, *, suites, runs, run_tree, historical_scores, historical_bands):
    catalog = load_catalog([ctx.path(path) for path in suites])
    paths = [ctx.path(path) for path in runs]
    paths.extend(
        sorted(path.parent for path in ctx.path(run_tree).rglob("scores.json"))
    )
    samples, scores, cache, provenance = {}, [], {}, []
    source_rows = {
        (row["model"], row["effort"], row["id"]): row
        for row in read_csv(ctx.path(historical_scores))
    }
    matched, journal_checks = set(), 0
    for path in paths:
        frozen = {row["id"]: row for row in read_json(path / "frozen-inputs.json")}
        journal = {row["key"]: row for row in read_attempts(path / "requests.jsonl")}
        for row in read_json(path / "scores.json"):
            if row["condition"] != "shuffled-compact-js":
                continue
            key = row["model"], row["effort"], row["id"]
            original = source_rows[key]
            if key in matched or any(
                str(row[field] if row[field] is not None else "") != original[field]
                for field in (
                    "correct",
                    "status",
                    "ops",
                    "gold",
                    "reasoning_tokens",
                    "seed",
                    "pair",
                )
            ):
                raise ValueError(f"Historical score mismatch: {key}")
            matched.add(key)
            point = frozen[row["id"]]
            if any(
                row[field] != point[field] for field in ("condition", "pair", "seed")
            ):
                raise ValueError(f"Historical sample mismatch: {key}")
            sha, trace = replay(point, catalog, cache)
            spec = resolve_frozen_spec(point, catalog)
            if (
                row["gold"] != ",".join(map(str, trace.outputs))
                or row["ops"] != trace.summary["listed"]
            ):
                raise ValueError(f"Historical expected output or work mismatch: {key}")
            record = journal.get("/".join(key))
            if journal and (record is None or record["prompt"] != point["prompt"]):
                raise ValueError(f"Journal prompt mismatch: {key}")
            journal_checks += record is not None
            sample = sample_record(
                row["id"],
                row["pair"],
                row["seed"],
                spec,
                "shuffled",
                point["prompt"],
                trace.outputs,
            )
            if (
                samples.setdefault(row["id"], sample) != sample
                or sample["prompt_sha256"] != sha
            ):
                raise ValueError(f"Conflicting historical sample: {key}")
            scores.append(
                {
                    **imported_usage(record, row),
                    "id": "/".join(key),
                    "sample_id": row["id"],
                    "prompt_sha256": sha,
                    "model": row["model"],
                    "effort": row["effort"],
                    "repeat": 1,
                    "attempt": 1,
                    "invocation": provenance_name(ctx, path),
                    "correct": row["correct"],
                    "status": row["status"],
                    "seconds": row["seconds"],
                }
            )
        provenance.append(
            {
                "source": provenance_name(ctx, path),
                "scores_sha256": digest((path / "scores.json").read_bytes()),
                "frozen_inputs_sha256": digest(
                    (path / "frozen-inputs.json").read_bytes()
                ),
            }
        )
    if matched != set(source_rows):
        raise ValueError("Historical score coverage mismatch")
    bands = read_csv(ctx.path(historical_bands))
    for band in bands:
        counts = Counter(
            row["correct"]
            for row in scores
            if row["model"] == band["model"]
            and int(band["operations_from"])
            <= int(source_rows[row["model"], row["effort"], row["sample_id"]]["ops"])
            <= int(band["operations_through"])
        )
        if (sum(counts.values()), counts[True], counts[False], counts[None]) != tuple(
            int(band[field])
            for field in ("attempted", "correct", "incorrect", "unscored")
        ):
            raise ValueError(f"Historical band mismatch: {band}")
    ctx.output("samples.lock", list(samples.values()))
    ctx.output("scores", checked_scores(scores, samples))
    coverage = {
        "observations": len(scores),
        "verified_renderings": len(samples),
        "journal_verified": journal_checks,
        "original_band_rows": len(bands),
        "correct": sum(row["correct"] is True for row in scores),
        "incorrect": sum(row["correct"] is False for row in scores),
        "unscored": sum(row["correct"] is None for row in scores),
    }
    ctx.output("coverage", coverage)
    ctx.output(
        "provenance",
        {
            "sources": provenance,
            "archived_scores_sha256": digest(ctx.path(historical_scores).read_bytes()),
            "archived_bands_sha256": digest(ctx.path(historical_bands).read_bytes()),
        },
    )
    return coverage


def provenance_name(ctx, path):
    import os

    return os.path.relpath(path, ctx.config.parent)
