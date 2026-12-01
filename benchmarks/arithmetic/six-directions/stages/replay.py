"""Map shape-suite renderings to the original corrected wave identities."""

from gridbench.loop import LoopSpec
from gridbench.workflow import read_csv, sample_record
from recallbench.workflow import digest, read_json
from recallbench.workflow_runtime import checked_scores, frozen_index
from recallbench.runner import read_attempts


def keep_presentation(ctx, *, presentation):
    rows = ctx.input("samples.lock")
    chosen = [row["id"] for row in rows if row["presentation"] == presentation]
    if not chosen:
        raise ValueError(f"Unknown presentation: {presentation}")
    ctx.output("selection", chosen)
    return {"selected": len(chosen)}


def import_waves(ctx, *, suite, waves, crystal, followups=()):
    archived = read_csv(ctx.path(suite) / "points.csv")
    samples = frozen_index(
        [row for row in ctx.input("samples.lock") if "cohort" not in row]
    )
    by_hash = {
        (row["prompt_sha256"], row["presentation"], tuple(row["answer"])): row
        for row in samples.values()
    }
    id_map = {}
    for row in archived:
        key = tuple(map(int, row["answer"].split(",")))
        for variant in ("ordered", "shuffled"):
            presentation = f"{variant}-compact-js"
            rendered = by_hash[row[f"{variant}_prompt_sha256"], presentation, key]
            id_map[f"{row['id']}--{presentation}"] = rendered["id"]
    if set(id_map.values()) != set(samples) or len(id_map) != len(samples):
        raise ValueError("Frozen rendering mapping is not a bijection")
    config_hash = digest(ctx.path(crystal).read_bytes())
    scores, proven = [], []
    for wave in waves:
        directory = ctx.path(wave)
        manifest = read_json(directory / "manifest.json")
        journal = directory / "requests.jsonl"
        attempts = {row["key"]: row for row in read_attempts(journal)}
        rows = read_csv(directory / "attempt-scores.csv")
        jobs = {
            f"{row['model']}/{row['effort']}/{row['id']}/{row['run_repeat']}"
            for row in rows
        }
        if manifest["config"] != config_hash or jobs != set(manifest["jobs"]):
            raise ValueError(f"Archived wave manifest mismatch: {wave}")
        for row in rows:
            id_ = id_map[f"{row['id']}--shuffled-compact-js"]
            if row["prompt_sha256"] != samples[id_]["prompt_sha256"]:
                raise ValueError(f"Wave prompt mismatch: {row['id']}")
            key = f"{row['model']}/{row['effort']}/{row['id']}/{row['run_repeat']}"
            if journal.exists() and attempts[key]["prompt"] != samples[id_]["prompt"]:
                raise ValueError(f"Saved journal prompt mismatch: {key}")
            if row["correct"] not in ("True", "False", ""):
                raise ValueError(f"Unknown archived outcome: {key}")
            scores.append(
                {
                    **row,
                    "id": key,
                    "sample_id": id_,
                    "repeat": int(row["run_repeat"]),
                    "attempt": 1,
                    "invocation": directory.name,
                    "correct": {"True": True, "False": False, "": None}[row["correct"]],
                }
            )
        proven.append(
            {
                "wave": directory.name,
                "manifest": manifest,
                "journal_checked": journal.exists(),
            }
        )
    if len(
        {
            (row["sample_id"], row["model"], row["effort"], row["repeat"])
            for row in scores
        }
    ) != len(scores):
        raise ValueError("Duplicate sample repeat across waves")
    followup_coverage = []
    for cohort in followups:
        records, attempts, evidence = import_followup(ctx, **cohort)
        if samples.keys() & records.keys():
            raise ValueError(
                "Follow-up sample IDs overlap the existing sample manifest"
            )
        samples.update(records)
        scores.extend(attempts)
        followup_coverage.append(evidence)
    ctx.output("samples.lock", list(samples.values()))
    ctx.output("scores", checked_scores(scores, samples))
    ctx.output(
        "provenance",
        {
            "crystal_sha256": config_hash,
            "historical_id_map": id_map,
            "waves": proven,
            "followups": followup_coverage,
        },
    )
    coverage = {
        "verified_renderings": len(id_map),
        "observations": len(scores),
        "six_direction_observations": len(scores)
        - sum(c["observations"] for c in followup_coverage),
        "followups": followup_coverage,
        "correct": sum(row["correct"] is True for row in scores),
    }
    ctx.output("coverage", coverage)
    return coverage


def import_followup(ctx, *, id, label, source, runs):
    directory = ctx.path(source)
    records = {}
    archived = {}
    for row in read_csv(directory / "points.csv"):
        spec = LoopSpec(
            **{
                name: int(row[name]) if row[name] else None
                for name in LoopSpec.__dataclass_fields__
            }
        )
        prompt = (directory / row["prompt"]).read_text(encoding="utf8")
        key = f"{id}/{row['id']}--shuffled-compact-js"
        record = sample_record(
            key,
            row["spec_id"],
            int(row["seed"]),
            spec,
            "shuffled",
            prompt,
            map(int, row["answer"].split(",")),
        )
        if record["prompt_sha256"] != row["shuffled_prompt_sha256"]:
            raise ValueError(f"Frozen follow-up hash mismatch: {key}")
        records[key] = {**record, "cohort": id}
        archived[row["id"]] = record
    scores, sources = [], []
    for run in runs:
        directory = ctx.path(run["directory"])
        manifest = read_json(directory / "manifest.json")
        crystal_hash = digest(ctx.path(run["crystal"]).read_bytes())
        if manifest["config"] != crystal_hash or manifest["effort"] != "medium":
            raise ValueError(f"Follow-up run config mismatch: {directory.name}")
        journal_path = directory / "requests.jsonl"
        journal = {attempt["key"]: attempt for attempt in read_attempts(journal_path)}
        selected_keys = set()
        score_path = directory / "attempt-scores.csv"
        for row in read_csv(score_path):
            if row["id"] not in archived:
                continue
            record = archived[row["id"]]
            key = f"{row['model']}/{row['effort']}/{row['id']}/{row['run_repeat']}"
            if (
                key in selected_keys
                or row["model"] != manifest["model"]
                or row["effort"] != manifest["effort"]
                or row["prompt_sha256"] != record["prompt_sha256"]
                or row["answer"] != ",".join(map(str, record["answer"]))
            ):
                raise ValueError(f"Follow-up score mismatch: {key}")
            if journal_path.is_file() and journal[key]["prompt"] != record["prompt"]:
                raise ValueError(f"Follow-up journal mismatch: {key}")
            selected_keys.add(key)
            scores.append(
                {
                    **row,
                    "id": f"{id}/{key}",
                    "sample_id": record["id"],
                    "repeat": int(row["run_repeat"]),
                    "attempt": 1,
                    "invocation": f"{id}/{directory.name}",
                    "correct": {"True": True, "False": False, "": None}[row["correct"]],
                }
            )
        expected_keys = {
            f"{manifest['model']}/{manifest['effort']}/{sample_id}/{repeat}"
            for sample_id in archived
            for repeat in range(1, manifest["repeats"] + 1)
        }
        if selected_keys != expected_keys or not selected_keys <= set(manifest["jobs"]):
            raise ValueError(f"Incomplete follow-up archive: {directory.name}")
        sources.append(
            {
                "model": manifest["model"],
                "manifest": manifest,
                "scores_sha256": digest(score_path.read_bytes()),
                "journal_checked": journal_path.is_file(),
            }
        )
    return (
        records,
        scores,
        {
            "id": id,
            "label": label,
            "observations": len(scores),
            "prompts": len(records),
            "sources": sources,
        },
    )
