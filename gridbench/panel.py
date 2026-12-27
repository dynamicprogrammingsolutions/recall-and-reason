"""Run, inspect and merge ordered evaluations of frozen arithmetic panels."""

from __future__ import annotations

import os
from contextlib import nullcontext
from importlib.util import find_spec
from pathlib import Path
from uuid import uuid4

from recallbench.runner import json_write
from recallbench.workflow import read_json
from recallbench.workflow_documents import identifier
from recallbench.workflow_evaluation import OrderedPlan, StageResult
from recallbench.workflow_execute import run_evaluation
from recallbench.workflow_groups import coverage, group_coverage, validate_groups
from recallbench.workflow_points import point_snapshot, save_points
from recallbench.workflow_results import (
    condition_record,
    exclusive_directory,
    matching_rows,
    measurement_slots,
    missing_slots,
    score_digest,
    scored_rows,
)
from recallbench.workflow_runtime import frozen_index

from .identity import (
    configured_route,
    measurement_revision,
    provenance,
    public_overrides,
    select_runtime,
)
from .inspection import format_panel


def selected_samples(resolved: dict) -> dict:
    """Use the same ordered frozen selection for submission and offline reports."""
    experiment = resolved["experiment"]
    samples = frozen_index(read_json(Path(experiment["samples"])))
    if "sample_ids" not in experiment:
        return samples
    return {key: samples[key] for key in experiment["sample_ids"]}


def _source_path(owner: Path, module: str) -> Path:
    if module.endswith(".py"):
        return (owner.parent / module).resolve()
    spec = find_spec(module)
    if spec is None or spec.origin is None:
        raise ValueError(f"Missing source for {module}")
    return Path(spec.origin).resolve()


def inspect(
    ordered: OrderedPlan, *, format="json", columns=None, **options
) -> dict | str:
    """Render text only at the inspection boundary, never for stage consumers."""
    # Report and execution callers can request internal data. A display option
    # must never enable those modes or expose the private runtime configuration.
    declared = ordered.generation.experiment.get("inspection", {}).get("options", {})
    if declared.keys() - {"columns"}:
        raise ValueError("Grid inspection accepts only the columns option")
    result = _resolve_panel(ordered, **options)
    if format == "text":
        selected = [
            result["evaluations"][key] for key in result["selected_evaluations"]
        ]
        return format_panel(result["plan"]["id"], selected, columns)
    return result


def _resolve_panel(
    ordered: OrderedPlan,
    *,
    evaluation_ids=(),
    execution_path=None,
    comparison_path=None,
    discover_results=True,
    include_comparison_rows=False,
    saved_points_only=False,
    resolve_points=True,
    parameters=None,
) -> dict:
    documents = ordered.documents
    plan_path = ordered.path
    generation = ordered.generation
    plan, experiment_path, experiment = (
        generation.plan,
        generation.experiment_path,
        generation.experiment,
    )
    parameters = parameters or {}
    sample_path = documents.file(experiment_path, experiment["inputs"]["samples"])
    samples = frozen_index(read_json(sample_path))
    groups = None
    group_path = None
    if "groups" in experiment["inputs"]:
        group_path = documents.file(experiment_path, experiment["inputs"]["groups"])
        groups = validate_groups(
            read_json(group_path), samples, documents.files[str(sample_path)]
        )
    selection = {}
    if "sample_group" in plan:
        selector = plan["sample_group"]
        if (
            not isinstance(selector, dict)
            or set(selector) != {"dimension", "group"}
            or not groups
        ):
            raise ValueError("sample_group requires a frozen dimension and group")
        ids = next(
            (
                g["sample_ids"]
                for d in groups["dimensions"]
                if d["id"] == selector["dimension"]
                for g in d["groups"]
                if g["id"] == selector["group"]
            ),
            None,
        )
        if not ids:
            raise ValueError(f"Unknown or empty frozen sample group: {selector}")
        selection = {
            "sample_group": selector,
            "sample_ids": ids,
            "manifest_instances": len(samples),
        }
        samples = {key: samples[key] for key in ids}
    entries = {key: plan["evaluations"][key] for key in ordered.evaluations}
    if not entries:
        raise ValueError("An evaluation plan must contain named evaluations")
    selected = list(evaluation_ids) or list(entries)
    if len(set(selected)) != len(selected) or set(selected) - entries.keys():
        raise ValueError("Select distinct evaluation IDs from the plan")
    execution = None
    if execution_path is not None:
        execution_path = Path(execution_path).resolve()
        execution = documents.document(execution_path, "plan-execution")
        linked_plan = documents.file(execution_path, execution["plan"])
        if (
            linked_plan != plan_path
            or execution["plan_sha256"] != documents.files[str(plan_path)]
        ):
            raise ValueError("Execution does not reference this exact plan revision")
        if (
            not isinstance(execution["runs"], dict)
            or set(execution["runs"]) - entries.keys()
        ):
            raise ValueError("Execution references evaluations outside the plan")

    scoring = experiment.get("scoring")
    if scoring:
        module, _, _ = scoring["grader"].rpartition(":")
        grader_path = _source_path(experiment_path, module)
    else:
        raise ValueError("A grid panel requires a scorer")

    def runs_from_scores(key, references, cohort):
        entry = evaluations[key]
        if references is not None and not isinstance(references, list):
            raise ValueError(f"Expected run references for {key}")
        if references and len(set(references)) != len(references):
            raise ValueError(f"Duplicate run reference for {key}")
        path = Path(entry["results_dir"]) / "scores.json"
        raw = (
            source_rows[key]
            if references is None
            else [row for row in source_rows[key] if row["invocation"] in references]
        )
        rows = matching_rows(raw, entry["measurement_revision"], samples)
        reports = []
        attempts = matching_rows(
            raw, entry["measurement_revision"], samples, include_superseded=True
        )
        known = {r["invocation"] for r in attempts}
        for ref in references if references is not None else sorted(known):
            if ref not in known:
                raise ValueError(
                    f"Run evaluation changed or no compatible score rows for {key}/{ref}"
                )
            selected_rows = [
                r for r in rows if r["invocation"] == ref and r["sample_id"] in cohort
            ]
            if len(
                {
                    (r.get("evaluation"), r["sample_id"], r["repeat"], r["attempt"])
                    for r in selected_rows
                }
            ) != len(selected_rows):
                raise ValueError(f"Duplicate attempt identities: {key}/{ref}")
            reports.append(
                {
                    "id": ref,
                    "scores": str(path),
                    **coverage(cohort, selected_rows),
                    **(
                        {
                            "group_coverage": group_coverage(
                                groups, selected_rows, cohort
                            )
                        }
                        if groups
                        else {}
                    ),
                }
            )
        return reports, rows, attempts

    documents.protect(grader_path)
    source_rows = {}
    evaluations = {}
    for key, reference in entries.items():
        identifier(key, "evaluation entry ID")
        stage = None
        if isinstance(reference, dict):
            stage = reference.get("run")
        declared = ordered.evaluations[key]
        if key not in selected and not discover_results:
            evaluations[key] = declared.description()
            continue
        path = declared.path
        evaluation = declared.config
        runtime, crystal, crystal_config = select_runtime(
            path, evaluation, parameters if key in selected else {}
        )
        documents.file(path, str(crystal))
        destination = declared.results_dir
        condition = condition_record(
            {**evaluation, "runtime": runtime}, crystal_config, scoring, grader_path
        )
        revision = score_digest(condition)
        measurement = measurement_revision(condition)
        scores_file = destination / "scores.json"
        documents.protect(scores_file)
        documents.protect(destination / "conditions.json")
        source_rows[key] = []
        if scores_file.exists() and discover_results:
            documents.file(plan_path, str(scores_file))
            if (destination / "conditions.json").is_file():
                documents.file(plan_path, str(destination / "conditions.json"))
            source_rows[key] = scored_rows(destination, key, measurement)
        evaluations[key] = {
            **declared.description(),
            "measurement_revision": measurement,
            "conditions": evaluation["conditions"],
            "runtime": runtime,
            "execution": evaluation["execution"],
            "selected": key in selected,
            "point_results": {},
            "grader_path": str(grader_path),
            "condition_revision": revision,
            "condition": condition,
        }
        if stage is not None:
            if (
                not isinstance(stage, dict)
                or set(stage) - {"use", "options"}
                or not isinstance(stage.get("options", {}), dict)
            ):
                raise ValueError(f"Invalid run stage declaration for {key}")
            if not isinstance(stage.get("use"), str):
                raise ValueError(f"Run stage needs a callable for {key}")
            module, separator, function = stage["use"].rpartition(":")
            if not separator or not function.isidentifier():
                raise ValueError(f"Invalid run implementation for {key}")
            source = documents.file(plan_path, str(_source_path(plan_path, module)))
            entry = evaluations[key]
            entry.update(
                run_stage=stage,
                run_owner=str(plan_path),
                run_sha256=documents.files[str(source)],
                **(
                    {"selection_sha256": score_digest(selection["sample_ids"])}
                    if selection
                    else {}
                ),
            )
            # Merging reads snapshots from its sources and never prepares new
            # decisions. Reports need only the selected evaluations' snapshots.
            if resolve_points and (
                key in selected or (discover_results and not saved_points_only)
            ):
                entry.update(
                    point_snapshot(
                        entry,
                        samples,
                        sample_path,
                        plan_path,
                        documents.files,
                        saved_only=saved_points_only,
                    )
                )
                documents.protect(Path(entry["point_results_path"]))
        if discover_results:
            refs = execution["runs"].get(key, []) if execution else None
            runs, relevant, _ = runs_from_scores(key, refs, samples)
            target = measurement_slots(
                samples,
                evaluation["execution"]["repeats"],
                evaluations[key]["point_results"],
            )
            pending = missing_slots(target, relevant)
            evaluations[key].update(
                evidence="recorded" if runs else "not-recorded",
                runs=runs,
                coverage=coverage(samples, relevant),
                target_measurements=len(target),
                skipped_measurements=len(evaluations[key]["point_results"])
                * evaluation["execution"]["repeats"],
                missing_measurements=[
                    {"sample_id": sample_id, "repeat": repeat}
                    for sample_id, repeat in pending
                ],
            )
    comparison = None
    if comparison_path is not None:
        comparison_path = Path(comparison_path).resolve()
        definition = documents.document(comparison_path, "comparison")
        if documents.file(comparison_path, definition["experiment"]) != experiment_path:
            raise ValueError("Comparison references another experiment")
        requested_samples = definition.get("sample_ids", list(samples))
        if (
            len(set(requested_samples)) != len(requested_samples)
            or set(requested_samples) - samples.keys()
        ):
            raise ValueError("Invalid comparison sample selection")
        cohort = {key: samples[key] for key in requested_samples}
        linked = {}
        observations = {}
        for key, refs in definition.get("runs", dict.fromkeys(entries)).items():
            if key not in evaluations:
                raise ValueError(f"Unknown comparison evaluation: {key}")
            linked[key], active, attempts = runs_from_scores(key, refs, cohort)
            if include_comparison_rows:
                observations[key] = {
                    "active_scores": [r for r in active if r["sample_id"] in cohort],
                    "all_attempts": [r for r in attempts if r["sample_id"] in cohort],
                }
        comparison = {
            "id": definition["id"],
            "config": str(comparison_path),
            "runs": linked,
            "sample_ids": requested_samples,
            **({"observations": observations} if include_comparison_rows else {}),
        }
    if discover_results:
        for entry in evaluations.values():
            mode, tier = configured_route(entry.pop("condition"))
            entry["configured_auth_mode"] = mode
            entry["configured_service_tier"] = tier
            runtime = entry["runtime"]
            entry["runtime"] = {
                "agent": runtime["agent"],
                "crystal": runtime["crystal"],
                "overrides": public_overrides(runtime["overrides"]),
            }
    return {
        "version": 1,
        "generation": generation.description(),
        "plan": {"id": plan["id"], "config": str(plan_path)},
        "experiment": {
            "id": experiment["id"],
            "config": str(experiment_path),
            "samples": str(sample_path),
            "instances": len(samples),
            **selection,
            **({"groups": {"file": str(group_path), **groups}} if groups else {}),
        },
        "selected_evaluations": selected,
        "evaluations": evaluations,
        "execution": execution["id"] if execution else None,
        "comparison": comparison,
        "files": documents.files,
    }


def _execution_ledger(
    root: Path, entry: dict, samples: dict, files: dict, plan_path: Path, *, fresh: bool
) -> dict:
    """Bind a batch to this evaluation, retaining the original source revisions."""
    state = root / "execution.json"
    previous = read_json(state) if state.exists() else {}
    pending = bool(previous) and (root / previous["id"] / "pending.json").exists()
    plan_sha = files[str(plan_path)]
    source_sha = files[entry.get("run_owner", entry["config"])]
    binding = {
        "crystal": files[entry["runtime"]["crystal"]],
        "condition": entry["condition_revision"],
        "samples": samples,
        "execution": entry["execution"],
        "points": entry["point_results"],
    }
    # A custom run can change how a request is made independently of the
    # classifications it returns. Keep its options and implementation bound.
    inputs = score_digest(
        {
            **binding,
            "sample_order": list(samples),
            "run": entry.get("run_stage"),
            "implementation": entry.get("run_sha256"),
        }
    )
    current = {
        "inputs": inputs,
        "plan_sha256": plan_sha,
        "source_sha256": source_sha,
    }
    if previous and "plan_sha256" not in previous:
        # Older ledgers included the entire plan in their only fingerprint.
        # Upgrade only after verifying that original binding in full.
        if previous["inputs"] == score_digest({"plan": plan_sha, **binding}):
            previous = {"id": previous["id"], **current}
            json_write(state, previous)
    if pending:
        if previous["inputs"] != inputs or "source_sha256" not in previous:
            raise ValueError(
                f"Pending trial has different inputs for {entry['id']}. "
                "Resume it with its original evaluation settings and frozen inputs."
            )
        return previous
    # A subsequent batch gets its own current provenance after a source edit.
    if not fresh and all(previous.get(k) == v for k, v in current.items()):
        return previous
    ledger = {"id": uuid4().hex, **current}
    root.mkdir(parents=True, exist_ok=True)
    json_write(state, ledger)
    return ledger


def evaluate(ctx):
    """One ordered stage owns coverage, journal recovery and scored export."""

    params = ctx.parameters
    unknown = set(params) - {
        "agent",
        "crystal",
        "new_run",
        "replace",
        "retry_unscored",
        "prepare_only",
    }
    if unknown:
        raise ValueError(f"Unknown grid parameters: {sorted(unknown)}")
    for name in ("new_run", "retry_unscored", "prepare_only"):
        if type(params.get(name, False)) is not bool:
            raise ValueError(f"Expected boolean {name}")
    force = params.get("new_run", False)
    retry = params.get("retry_unscored", False)
    replace = params.get("replace")
    if "replace" in params and (
        not isinstance(replace, str) or not replace or len(ctx.plan.evaluations) != 1
    ):
        raise ValueError(
            "Replacement requires one selected evaluation and one observation ID"
        )
    if (
        sum(
            map(
                bool, (ctx.remaining, force, retry, replace, params.get("prepare_only"))
            )
        )
        > 1
    ):
        raise ValueError("Choose one grid execution mode")
    key = ctx.evaluation_config["id"]
    resolved = _resolve_panel(
        ctx.plan,
        evaluation_ids=[key],
        parameters=params,
        discover_results=False,
    )
    entry = resolved["evaluations"][key]
    samples = selected_samples(resolved)
    root = ctx.run_dir / key / score_digest(str(ctx.results_dir))

    lock = (
        exclusive_directory(ctx.results_dir)
        if ctx.results_dir != ctx.experiment_dir
        else nullcontext()
    )
    with lock:
        save_points(entry)
        if params.get("prepare_only"):
            return StageResult(
                {"submitted": 0, "point_results": entry.get("point_results_path")}
            )
        grader = ctx.workflow.experiment["scoring"]["grader"]
        if grader.rpartition(":")[0].endswith(".py"):
            grader = entry["grader_path"] + ":" + grader.rpartition(":")[2]
        ledger = _execution_ledger(
            root,
            entry,
            samples,
            resolved["files"],
            ctx.plan.path,
            fresh=bool(force or replace),
        )
        entry["provenance"] = lambda: provenance(
            entry["condition"], Path(entry["grader_path"])
        )
        result, contributes = run_evaluation(
            entry,
            samples,
            key,
            root,
            ctx.results_dir,
            ledger,
            grader,
            force=force,
            replacement=replace,
            incremental=ctx.remaining or retry,
            retry_only=retry,
        )
        if contributes:
            path = ctx.run_dir / "execution.json"
            run = read_json(path) if path.exists() else {}
            sha = resolved["files"][str(ctx.plan.path)]
            if run.get("plan_sha256") != sha or run.get("results_override") != str(
                ctx.results_override
            ):
                run = {
                    "version": 1,
                    "kind": "plan-execution",
                    "id": uuid4().hex,
                    "plan": os.path.relpath(ctx.plan.path, path.parent),
                    "plan_sha256": sha,
                    "results_override": str(ctx.results_override),
                    "runs": {},
                }
            run["runs"][key] = [ledger["id"]]
            json_write(path, run)
        return StageResult(result, failed=result["state"] == "unscored-attempts")


def merge(ctx, *, sources):
    from recallbench.workflow_merge import merge_panel

    key = ctx.evaluation_config["id"]
    resolved = _resolve_panel(
        ctx.plan,
        evaluation_ids=[key],
        discover_results=False,
        resolve_points=False,
    )
    return merge_panel(resolved, key, sources, ctx.output_dir)
