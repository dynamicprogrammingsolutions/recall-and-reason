"""Inspect experiment, model-plan, and saved-run references without model calls."""

from __future__ import annotations

import re
from importlib.util import find_spec
from pathlib import Path

from .runner import json_write
from .workflow import digest, read_json
from .workflow_points import point_snapshot
from .workflow_groups import coverage, group_coverage, validate_groups
from .workflow_runtime import checked_scores, frozen_index
from .workflow_results import (
    configured_paths,
    manifest_scores,
    condition_record,
    matching_rows,
    measurement_slots,
    missing_slots,
    read_scores,
    score_digest,
)


def identifier(value, label):
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_.-]*", value
    ):
        raise ValueError(f"Invalid {label}: {value!r}")
    return value


class Documents:
    def __init__(self):
        self.files = {}

    def file(self, owner: Path, reference: str) -> Path:
        if not isinstance(reference, str) or not reference:
            raise ValueError(f"Expected a file reference in {owner}")
        path = (owner.parent / reference).resolve()
        if not path.is_file():
            raise ValueError(f"Missing referenced file: {path}")
        self.files[str(path)] = digest(path.read_bytes())
        return path

    def document(self, path: Path, kind: str) -> dict:
        path = self.file(path, path.name)
        data = read_json(path)
        if not isinstance(data, dict) or (data.get("version"), data.get("kind")) != (
            1,
            kind,
        ):
            raise ValueError(f"Expected a version 1 {kind} in {path}")
        identifier(data.get("id"), f"{kind} ID")
        return data

    def workflows(self, owner: Path, references: dict) -> dict:
        if not isinstance(references, dict):
            raise ValueError(f"Expected workflow references in {owner}")
        resolved = {}
        for name, reference in references.items():
            path = self.file(owner, reference)
            workflow = read_json(path)
            if workflow.get("version") != 1 or not isinstance(
                workflow.get("stages"), dict
            ):
                raise ValueError(f"Invalid stage workflow: {path}")
            for declaration in workflow["stages"].values():
                if not isinstance(declaration, dict) or set(declaration) - {
                    "use",
                    "options",
                }:
                    raise ValueError(f"Invalid stage declaration: {path}")
                if not isinstance(declaration.get("options", {}), dict):
                    raise ValueError(f"Invalid stage options: {path}")
                implementation = declaration.get("use")
                if implementation is not None:
                    module, separator, function = implementation.rpartition(":")
                    if not separator or not function.isidentifier():
                        raise ValueError(f"Invalid stage implementation: {path}")
                    if module.endswith(".py"):
                        self.file(path, module)
            resolved[name] = {"config": str(path), "stages": workflow["stages"]}
        return resolved


def inspect_plan(
    plan_path: Path,
    *,
    evaluation_ids=(),
    execution_path=None,
    comparison_path=None,
    results_dir=None,
    discover_results=True,
    include_comparison_rows=False,
    saved_points_only=False,
):
    documents = Documents()
    plan_path = plan_path.resolve()
    plan = documents.document(plan_path, "evaluation-plan")
    experiment_path = documents.file(plan_path, plan["experiment"])
    experiment = documents.document(experiment_path, "experiment")
    sample_path = documents.file(experiment_path, experiment["inputs"]["samples"])
    samples = frozen_index(read_json(sample_path))
    groups = None
    group_path = None
    if "groups" in experiment["inputs"]:
        group_path = documents.file(experiment_path, experiment["inputs"]["groups"])
        groups = validate_groups(
            read_json(group_path), samples, documents.files[str(sample_path)]
        )
    workflows = documents.workflows(experiment_path, experiment.get("workflows", {}))
    entries = plan["evaluations"]
    if not isinstance(entries, dict) or not entries:
        raise ValueError("An evaluation plan must contain named evaluations")
    if "skip_instances" in plan:
        raise ValueError(
            "Move the legacy skip_instances configuration into the run handler options"
        )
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

    def read_run(owner, reference, evaluation_path, evaluation, cohort):
        path = documents.file(owner, reference)
        manifest = documents.document(path, "evaluation-run")
        if documents.file(path, manifest["evaluation"]) != evaluation_path:
            raise ValueError(f"Run references another evaluation: {path}")
        if documents.file(path, manifest["experiment"]) != experiment_path:
            raise ValueError(f"Run references another experiment: {path}")
        if manifest["samples_sha256"] != documents.files[str(sample_path)]:
            raise ValueError(f"Run frozen cohort differs from experiment: {path}")
        if manifest["evaluation_sha256"] != documents.files[str(evaluation_path)]:
            raise ValueError(f"Run evaluation changed: {path}")
        scores_path = documents.file(path, manifest["scores"])
        scores = checked_scores(manifest_scores(scores_path, manifest), samples)
        conditions = evaluation["conditions"]
        if any(
            (row["model"], row["effort"]) != (conditions["model"], conditions["effort"])
            for row in scores
        ):
            raise ValueError(
                f"Recorded model or effort differs from evaluation: {path}"
            )
        if len(
            {(row["sample_id"], row["repeat"], row["attempt"]) for row in scores}
        ) != len(scores):
            raise ValueError(f"Duplicate attempt identities: {path}")
        provenance = documents.file(path, manifest["provenance"])
        subset = [row for row in scores if row["sample_id"] in cohort]
        return {
            "id": manifest["id"],
            "manifest": str(path),
            "scores": str(scores_path),
            "provenance": str(provenance),
            **coverage(cohort, subset),
            **(
                {"group_coverage": group_coverage(groups, subset, cohort)}
                if groups
                else {}
            ),
        }, scores

    scoring = experiment.get("scoring")
    grader_path = None
    if scoring:
        module, _, _ = scoring["grader"].rpartition(":")
        grader_path = (
            (experiment_path.parent / module).resolve()
            if module.endswith(".py")
            else Path(find_spec(module).origin)
        )
    elif not discover_results:
        raise ValueError("An executable experiment requires a scorer")

    def runs_from_scores(key, references, owner, cohort):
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
        rows = matching_rows(raw, entry["condition_revision"], samples)
        reports = []
        attempts = matching_rows(
            raw, entry["condition_revision"], samples, include_superseded=True
        )
        known = {r["invocation"] for r in attempts}
        for ref in references if references is not None else sorted(known):
            # Explicit paths in older published comparisons use the original manifest.
            if ref.endswith(".json"):
                config = Path(entry["config"])
                report, legacy = read_run(owner, ref, config, read_json(config), cohort)
                reports.append(report)
                legacy = [{**r, "invocation": report["id"]} for r in legacy]
                rows.extend(legacy)
                attempts.extend(legacy)
                continue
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

    source_rows = {}
    evaluations = {}
    for key, reference in entries.items():
        identifier(key, "evaluation entry ID")
        stage = None
        if isinstance(reference, dict):
            stage = reference.get("run")
            reference = reference["evaluation"]
        path = documents.file(plan_path, reference)
        evaluation = documents.document(path, "evaluation")
        if evaluation["id"] != key:
            raise ValueError(f"Evaluation entry and document IDs differ: {key}")
        if (
            not isinstance(evaluation.get("title"), str)
            or not evaluation["title"].strip()
        ):
            raise ValueError(f"Missing evaluation title: {key}")
        runtime = evaluation["runtime"]
        crystal = documents.file(path, runtime["crystal"])
        crystal_config = read_json(crystal)
        if runtime["agent"] not in crystal_config.get("agents", {}):
            raise ValueError(f"Agent {runtime['agent']} is not declared in {crystal}")
        if not isinstance(runtime["overrides"], dict):
            raise ValueError(f"Expected a Crystal Lattice override object: {key}")
        conditions = evaluation["conditions"]
        if not isinstance(conditions, dict) or any(
            not isinstance(conditions.get(field), str) or not conditions[field]
            for field in ("model", "effort")
        ):
            raise ValueError(f"Declare model and effort conditions: {key}")
        scratch, destination = configured_paths(
            experiment, experiment_path, plan["id"], key, results_dir=results_dir
        )
        condition = (
            condition_record(evaluation, crystal_config, scoring, grader_path)
            if scoring
            else None
        )
        revision = score_digest(condition) if condition is not None else None
        scores_file = destination / "scores.json"
        source_rows[key] = []
        if scores_file.exists() and discover_results:
            documents.file(plan_path, str(scores_file))
            source_rows[key] = [
                r for r in read_scores(destination) if r.get("evaluation") == key
            ]
        evaluations[key] = {
            "id": key,
            "title": evaluation["title"],
            "config": str(path),
            "conditions": conditions,
            "run_dir": str(scratch),
            "results_dir": str(destination),
            "runtime": {**runtime, "crystal": str(crystal)},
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
            source = documents.file(
                plan_path,
                module
                if module.endswith(".py")
                else str(Path(find_spec(module).origin).resolve()),
            )
            entry = evaluations[key]
            entry.update(
                run_stage=stage,
                run_owner=str(plan_path),
                run_sha256=documents.files[str(source)],
            )
            # Report-only reads never run the evaluator. Unselected models need
            # no exported point results when building a selected model report.
            if key in selected or (discover_results and not saved_points_only):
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
        if discover_results:
            refs = execution["runs"].get(key, []) if execution else None
            runs, relevant, _ = runs_from_scores(
                key, refs, execution_path or plan_path, samples
            )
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
            linked[key], active, attempts = runs_from_scores(
                key, refs, comparison_path, cohort
            )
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
    return {
        "version": 1,
        "plan": {"id": plan["id"], "config": str(plan_path)},
        "experiment": {
            "id": experiment["id"],
            "config": str(experiment_path),
            "samples": str(sample_path),
            "instances": len(samples),
            **({"groups": {"file": str(group_path), **groups}} if groups else {}),
            "workflows": workflows,
        },
        "selected_evaluations": selected,
        "evaluations": evaluations,
        "execution": execution["id"] if execution else None,
        "comparison": comparison,
        "files": documents.files,
        "capability": "Reference inspection only; no model requests, scheduling, or report generation.",
    }


def inspect_main(argv):
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--execution", type=Path)
    parser.add_argument(
        "--results-dir",
        type=Path,
        help="Inspect results from an alternative destination",
    )
    parser.add_argument("--comparison", type=Path)
    parser.add_argument("--evaluation", action="append", default=[])
    parser.add_argument(
        "--output", type=Path, help="Optional resolved-plan JSON output file"
    )
    args = parser.parse_args(argv)
    result = inspect_plan(
        args.plan,
        evaluation_ids=args.evaluation,
        execution_path=args.execution,
        results_dir=args.results_dir,
        comparison_path=args.comparison,
    )
    if args.output:
        target = args.output.resolve()
        point_files = {
            entry.get("point_results_path") for entry in result["evaluations"].values()
        }
        if str(target) in result["files"] or str(target) in point_files:
            parser.error("The output must not overwrite an inspected input")
        target.parent.mkdir(parents=True, exist_ok=True)
        json_write(target, result)
    print(json.dumps(result, indent=2, ensure_ascii=False))
