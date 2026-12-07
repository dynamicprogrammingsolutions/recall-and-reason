"""Inspect experiment, model-plan, and saved-run references without model calls."""

from __future__ import annotations

import re
from pathlib import Path

from .runner import json_write
from .workflow import digest, read_json
from .workflow_runtime import checked_scores, frozen_index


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
    plan_path: Path, *, evaluation_ids=(), execution_path=None, comparison_path=None
):
    documents = Documents()
    plan_path = plan_path.resolve()
    plan = documents.document(plan_path, "evaluation-plan")
    experiment_path = documents.file(plan_path, plan["experiment"])
    experiment = documents.document(experiment_path, "experiment")
    sample_path = documents.file(experiment_path, experiment["inputs"]["samples"])
    samples = frozen_index(read_json(sample_path))
    workflows = documents.workflows(experiment_path, experiment.get("workflows", {}))
    entries = plan["evaluations"]
    if not isinstance(entries, dict) or not entries:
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

    def read_run(owner, reference, evaluation_path, evaluation):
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
        scores = checked_scores(read_json(scores_path), samples)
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
        return {
            "id": manifest["id"],
            "manifest": str(path),
            "scores": str(scores_path),
            "provenance": str(provenance),
            "observations": len(scores),
            "recorded_instances": len({row["sample_id"] for row in scores}),
        }

    evaluations = {}
    for key, reference in entries.items():
        identifier(key, "evaluation entry ID")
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
        references = execution["runs"].get(key, []) if execution else []
        if not isinstance(references, list):
            raise ValueError(f"Expected run references for {key}")
        runs = [read_run(execution_path, ref, path, evaluation) for ref in references]
        if len({row["manifest"] for row in runs}) != len(runs):
            raise ValueError(f"Execution includes a run twice: {key}")
        evaluations[key] = {
            "id": key,
            "title": evaluation["title"],
            "config": str(path),
            "conditions": conditions,
            "runtime": {**runtime, "crystal": str(crystal)},
            "execution": evaluation["execution"],
            "selected": key in selected,
            "evidence": "recorded" if runs else "not-recorded",
            "runs": runs,
        }
    comparison = None
    if comparison_path is not None:
        comparison_path = Path(comparison_path).resolve()
        definition = documents.document(comparison_path, "comparison")
        if documents.file(comparison_path, definition["experiment"]) != experiment_path:
            raise ValueError("Comparison references another experiment")
        linked = {}
        for key, references in definition["runs"].items():
            if key not in evaluations or not isinstance(references, list):
                raise ValueError(f"Invalid comparison run selection: {key}")
            path = Path(evaluations[key]["config"])
            evaluation = read_json(path)
            linked[key] = [
                read_run(comparison_path, ref, path, evaluation) for ref in references
            ]
            if len({row["manifest"] for row in linked[key]}) != len(linked[key]):
                raise ValueError(f"Comparison includes a run twice: {key}")
        comparison = {
            "id": definition["id"],
            "config": str(comparison_path),
            "runs": linked,
        }
    return {
        "version": 1,
        "plan": {"id": plan["id"], "config": str(plan_path)},
        "experiment": {
            "id": experiment["id"],
            "config": str(experiment_path),
            "samples": str(sample_path),
            "instances": len(samples),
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
        comparison_path=args.comparison,
    )
    if args.output:
        target = args.output.resolve()
        if str(target) in result["files"]:
            parser.error("The output must not overwrite an inspected input")
        target.parent.mkdir(parents=True, exist_ok=True)
        json_write(target, result)
    print(json.dumps(result, indent=2, ensure_ascii=False))
