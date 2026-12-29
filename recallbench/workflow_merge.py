"""Merge completed plan evidence offline, leaving the source stores untouched."""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from collections.abc import Sequence
from contextlib import ExitStack
from pathlib import Path

from .runner import json_write
from .workflow import digest, implementation, read_json
from .workflow_evaluation import OrderedPlan
from .workflow_plan import resolve_plan
from .workflow_points import point_provenance
from .workflow_results import (
    checked_points,
    configured_paths,
    exclusive_directory,
    matching_rows,
    public_overrides,
    read_scores,
    recorded_conditions,
    condition_measurement,
    score_digest,
    validate_scores,
)
from .workflow_runtime import REQUEST_FIELDS, SCORE_FIELDS, frozen_index

MEASUREMENT_FIELDS = (
    set(SCORE_FIELDS)
    | set(REQUEST_FIELDS)
    | {
        "evaluation",
        "runtime_version",
        "answer_sha256",
        "condition_revision",
        "supersedes",
        "source_score_id",
        "measurement_revision",
        "presentation",
    }
)


def _check_condition(record: dict, expected: dict, measurement: str) -> None:
    if (
        not isinstance(record, dict)
        or expected.keys() - record.keys() - {"conditions", "request_templates_sha256"}
        or set(record)
        - expected.keys()
        - {
            "scorer_source",
            "import_source",
            "measurement_revision",
            "endpoint_sha256",
            "overrides_sha256",
            "measurement_identity",
            "unscored_statuses",
            "request_templates_sha256",
        }
    ):
        raise ValueError("Invalid condition record")
    if (
        not isinstance(record.get("overrides"), dict)
        or public_overrides(record["overrides"]) != record["overrides"]
        or condition_measurement(record) != measurement
        or record.get("scoring") != expected["scoring"]
        or (
            "measurement_identity" not in record
            and record["scorer_sha256"] != expected["scorer_sha256"]
        )
        or recorded_conditions(record) != recorded_conditions(expected)
        or any(
            record["overrides"].get(k) != expected["overrides"][k]
            for k in ("disable_all_tools", "enable_web_search")
        )
    ):
        raise ValueError("Saved runtime or grader does not match the plan condition")
    for key in ("crystal", "scorer_source"):
        ref = record[key]
        if (
            not isinstance(ref, dict)
            or set(ref)
            not in ({"commit", "path"}, {"sha256"} if key == "crystal" else {"content"})
            or not all(isinstance(v, str) and v for v in ref.values())
        ):
            raise ValueError(f"Missing condition provenance for {key}")
    if "import_source" in record and (
        not isinstance(record["import_source"], dict)
        or not all(isinstance(v, str) for v in record["import_source"].values())
        or set(record["import_source"])
        - {"source_run", "source_score_sha256", "source_journal_sha256"}
    ):
        raise ValueError("Invalid import provenance")
    scorer = record["scorer_source"]
    if (
        "content" in scorer
        and digest(scorer["content"].encode()) != record["scorer_sha256"]
    ):
        raise ValueError("Embedded grader differs from its recorded revision")


def _check_attempt(
    row: dict, sample: dict, condition: dict, key: str, allowed: set[str], ordered: bool
) -> None:
    if ordered and any(
        row.get(k) != sample[k] for k in ("presentation", "input_sha256")
    ):
        raise ValueError(f"Incompatible presentation or input for {key}")
    if set(row) - allowed or any(isinstance(v, (list, dict)) for v in row.values()):
        raise ValueError(f"Unexpected score fields for {key}")
    if recorded_conditions(condition) != {
        "model": row.get("model"),
        "effort": row.get("effort"),
    }:
        raise ValueError(f"Incompatible model or effort for {key}")
    if not all(
        isinstance(row.get(k), str) and row[k]
        for k in ["invocation", "id", "sample_id", "status"]
    ) or any(type(row.get(k)) is not int or row[k] < 1 for k in ["repeat", "attempt"]):
        raise ValueError(f"Invalid attempt identity for {key}")
    if row["correct"] is not None:
        for name in ("auth_mode", "service_tier"):
            required = condition[f"required_{name}"]
            actual = row.get(name)
            if (
                name == "service_tier"
                and required == "standard"
                and actual == "default"
            ):
                continue
            if required is not None and actual != required:
                raise ValueError(f"Unexpected measured {name} for {row['id']}")


def combine_scores(
    directory: Path,
    sources: Sequence[Path],
    *,
    key: str,
    condition: dict,
    measurement: str,
    samples: dict,
    ordered: bool = False,
) -> list[dict]:
    """Merge one evaluation into a staged store. The first path is the current destination."""
    indexed = {}
    identities = {}
    path = directory / "conditions.json"
    existing = directory if path.exists() else sources[0]
    catalog_path = existing / "conditions.json"
    catalog = read_json(catalog_path) if catalog_path.exists() else {}
    prior = read_scores(existing)
    allowed = MEASUREMENT_FIELDS | (
        {"presentation", "input_sha256"} if ordered else set()
    )
    for source in sources:
        rows = [r for r in read_scores(source) if r["evaluation"] == key]
        if source == sources[0]:
            # Keep older destination evidence even if it is outside this cohort.
            identities_in_plan = {
                (s["prompt_sha256"], score_digest(s["answer"]))
                for s in samples.values()
            }
            rows = [
                r
                for r in rows
                if r["condition_revision"] in catalog
                and condition_measurement(catalog[r["condition_revision"]])
                == measurement
                and (r["prompt_sha256"], r["answer_sha256"]) in identities_in_plan
            ]
        if not rows:
            continue
        conditions = source / "conditions.json"
        records = read_json(conditions) if conditions.is_file() else {}
        for revision in {row["condition_revision"] for row in rows}:
            if revision not in records:
                raise ValueError(f"Incompatible condition for {key} in {source}")
            saved = records[revision]
            _check_condition(saved, condition, measurement)
            previous = catalog.setdefault(revision, saved)
            if any(
                previous.get(k) != saved.get(k)
                for k in saved.keys() | previous.keys()
                if k not in ("scorer_source", "import_source", "crystal")
            ):
                raise ValueError(f"Conflicting condition provenance for {key}")
            if (
                "sha256" in previous["crystal"]
                and "sha256" in saved["crystal"]
                and previous["crystal"] != saved["crystal"]
            ):
                raise ValueError(f"Conflicting condition provenance for {key}")
            if "import_source" in saved:
                if (
                    previous.setdefault("import_source", saved["import_source"])
                    != saved["import_source"]
                ):
                    raise ValueError(f"Conflicting import provenance for {key}")
        matched = matching_rows(
            [{**r, "measurement_revision": measurement} for r in rows],
            measurement,
            samples,
            include_superseded=True,
        )
        if len(matched) != len(rows):
            raise ValueError(
                f"Incompatible condition, prompt or answer for {key} in {source}"
            )
        for row, bound in zip(rows, matched, strict=True):
            sample = samples[bound["sample_id"]]
            _check_attempt(
                row, sample, records[row["condition_revision"]], key, allowed, ordered
            )
            identity = (
                row["invocation"],
                row["prompt_sha256"],
                row["answer_sha256"],
                row["repeat"],
                row["attempt"],
            )
            if identities.setdefault(identity, row["id"]) != row["id"]:
                raise ValueError(f"Duplicate request identity: {row['id']}")
            if indexed.setdefault(row["id"], row) != row:
                raise ValueError(f"Conflicting observation: {row['id']}")
    rows = list(indexed.values())
    if not rows:
        return prior
    known = {row["id"]: row for row in prior}
    for row in rows:
        if known.setdefault(row["id"], row) != row:
            raise ValueError(f"Conflicting observation: {row['id']}")
    combined = list(known.values())
    validate_scores(combined, catalog)
    directory.mkdir(parents=True, exist_ok=True)
    json_write(path, catalog)
    json_write(directory / "scores.json", combined)
    return combined


def merge_panel(plan: dict, key: str, sources: list[Path], output: Path) -> set[Path]:
    entry = plan["evaluations"][key]
    path = Path(plan["experiment"]["samples"])
    samples = frozen_index(read_json(path))
    consumed = {
        root
        for root in sources[1:]
        if any(row["evaluation"] == key for row in read_scores(root))
    }
    if consumed:
        combine_scores(
            output,
            sources,
            key=key,
            condition=entry["condition"],
            measurement=entry["measurement_revision"],
            samples=samples,
        )
    if "run_stage" not in entry:
        return consumed
    if "sample_ids" in plan["experiment"]:
        samples = {k: samples[k] for k in plan["experiment"]["sample_ids"]}
    provenance = point_provenance(
        entry, path, Path(plan["plan"]["config"]), plan["files"]
    )
    relative = Path("point-results") / f"{score_digest(provenance)}.json"
    snapshot = None
    for root in sources:
        if (root / relative).exists():
            consumed.add(root)
            doc = read_json(root / relative)
            if doc["provenance"] != provenance or (
                snapshot is not None and doc != snapshot
            ):
                raise ValueError(f"Conflicting point classifications for {key}")
            points = checked_points(doc["points"], samples)
            snapshot = {"provenance": provenance, "points": list(points.values())}
            if doc != snapshot:
                raise ValueError(f"Unexpected point fields for {key}")
    if not consumed:
        return consumed
    if snapshot is None:
        raise ValueError(f"Missing compatible saved point classifications for {key}")
    (output / relative).parent.mkdir(exist_ok=True, parents=True)
    json_write(output / relative, snapshot)
    return consumed


def _publish(files: dict[Path, bytes]) -> None:
    """Use sibling temporary files, restoring previous versions on a write failure."""
    originals = {}
    try:
        for target in sorted(files, key=lambda p: p.name == "scores.json"):
            content = files[target]
            target.parent.mkdir(parents=True, exist_ok=True)
            previous = target.read_bytes() if target.exists() else None
            _replace(target, content)
            originals[target] = previous
    except BaseException:
        for target, previous in reversed(list(originals.items())):
            if previous is None:
                target.unlink(missing_ok=True)
            else:
                _replace(target, previous)
        raise


def _replace(path: Path, content: bytes) -> None:
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(content)
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def _locations(
    resolved: OrderedPlan, from_results: Sequence[Path]
) -> tuple[Path, dict[str, Path], dict[str, list[Path]]]:
    experiment_path = resolved.generation.experiment_path
    experiment = resolved.generation.experiment
    plan_id = resolved.generation.plan["id"]
    targets = {key: e.results_dir for key, e in resolved.evaluations.items()}
    inputs = {
        key: [
            configured_paths(experiment, experiment_path, plan_id, key, results_dir=p)[
                1
            ]
            for p in from_results
        ]
        for key in targets
    }
    for i, template in enumerate(from_results):
        if not any(paths[i].is_dir() for paths in inputs.values()):
            raise ValueError(f"No selected source directory for {template}")
    destinations = set(targets.values())
    for root in destinations:
        for paths in inputs.values():
            if any(
                root.is_relative_to(src) or src.is_relative_to(root) for src in paths
            ):
                raise ValueError(
                    "Source and destination result directories must be disjoint"
                )
    return experiment_path, targets, inputs


def _ordered(
    resolved: OrderedPlan, key: str, staging: Path, sources: list[Path]
) -> set[Path]:
    ctx = resolved.context(key, staging)
    declaration = ctx.evaluation_config.get("merge")
    if not isinstance(declaration, dict) or not isinstance(declaration.get("use"), str):
        raise ValueError(f"Evaluation {key} has no merge handler")
    options = declaration.get("options", {})
    if not isinstance(options, dict) or "sources" in options:
        raise ValueError(f"Invalid merge options for {key}")
    function, _ = implementation(declaration["use"], ctx)
    used = function(ctx, sources=sources, **options)
    return set(used if used is not None else sources[1:])


def _changes(staged: dict[Path, Path]) -> dict[Path, bytes]:
    files = {}
    for staging, destination in staged.items():
        for path in staging.rglob("*"):
            if path.is_symlink():
                raise ValueError(f"Unexpected linked output: {path}")
            if not path.is_file():
                continue
            target = destination / path.relative_to(staging)
            if target.resolve() != target:
                raise ValueError(f"Unexpected linked result path: {target}")
            payload = path.read_bytes()
            if files.setdefault(target, payload) != payload:
                raise ValueError(f"Conflicting shared output: {target}")
    if not files:
        raise ValueError("No matching result evidence in the selected stores")
    return {
        path: content
        for path, content in files.items()
        if not path.exists() or path.read_bytes() != content
    }


def merge_plan(
    plan: Path,
    *,
    from_results: Sequence[Path],
    results_dir: Path | None = None,
    evaluation_ids: Sequence[str] = (),
) -> dict:
    if not from_results:
        raise ValueError("Supply at least one --from-results source")
    resolved = resolve_plan(
        plan,
        evaluation_ids=evaluation_ids,
        results_dir=results_dir,
    )
    experiment_path, targets, inputs = _locations(resolved, from_results)
    with ExitStack() as locks, tempfile.TemporaryDirectory() as tmp:
        locks.enter_context(exclusive_directory(experiment_path.parent))
        for path in sorted(set(targets.values())):
            if path != experiment_path.parent:
                locks.enter_context(exclusive_directory(path))
        consumed: set[Path] = set()
        staged: dict[Path, Path] = {}
        shared: dict[Path, Path] = {}
        for key, destination in targets.items():
            sources = list(dict.fromkeys([destination, *inputs[key]]))
            staging = shared.setdefault(destination, Path(tmp) / key)
            staging.mkdir(exist_ok=True)
            consumed.update(_ordered(resolved, key, staging, sources))
            staged[staging] = destination
        for i, template in enumerate(from_results):
            if not any(paths[i] in consumed for paths in inputs.values()):
                raise ValueError(f"No matching result evidence in {template}")
        changes = _changes(staged)
        _publish(changes)
    return {
        "evaluations": {k: str(v) for k, v in targets.items()},
        "files_written": len(changes),
    }


def merge_main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument(
        "--from-results",
        type=Path,
        action="append",
        required=True,
        metavar="DIR",
        help="Source results path or template, repeat for each independent store",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        help="Destination path or template, defaults to the experiment setting",
    )
    parser.add_argument("--evaluation", action="append", default=[], metavar="ID")
    args = parser.parse_args(argv)
    try:
        result = merge_plan(
            args.plan,
            from_results=args.from_results,
            results_dir=args.results_dir,
            evaluation_ids=args.evaluation,
        )
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
