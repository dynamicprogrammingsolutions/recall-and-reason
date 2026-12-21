"""Resolve and run ordered evaluation stages without assuming a scoring format."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from .workflow_documents import Documents, identifier
from .workflow_generation import (
    GenerationContext,
    GenerationWorkflow,
    Stage,
    declarations,
)
from .workflow_results import configured_paths, exclusive_directory


@dataclass(frozen=True)
class StageResult:
    """Optional JSON summary and command exit status supplied by a handler."""

    summary: dict
    failed: bool = False


@dataclass(frozen=True)
class Evaluation:
    path: Path
    config: dict
    stages: dict[str, Stage]
    run_dir: Path
    results_dir: Path

    def description(self) -> dict:
        return {
            "id": self.config["id"],
            "title": self.config["title"],
            "config": str(self.path),
            "run_dir": str(self.run_dir),
            "results_dir": str(self.results_dir),
            "stages": [
                stage.describe(self.results_dir) for stage in self.stages.values()
            ],
        }


@dataclass(frozen=True)
class EvaluationContext(GenerationContext):
    evaluation: Evaluation
    plan: OrderedPlan
    remaining: bool = False
    parameters: dict = field(default_factory=dict)

    @property
    def evaluation_config(self) -> dict:
        return self.evaluation.config

    @property
    def results_dir(self) -> Path:
        return self.evaluation.results_dir

    @property
    def run_dir(self) -> Path:
        return self.evaluation.run_dir


@dataclass(frozen=True)
class OrderedPlan:
    path: Path
    generation: GenerationWorkflow
    evaluations: dict[str, Evaluation]
    documents: Documents
    results_override: Path | None

    @classmethod
    def resolve(
        cls,
        documents: Documents,
        plan_path: Path,
        generation: GenerationWorkflow,
        evaluation_ids: Iterable[str],
        run_dir: Path | None,
        results_dir: Path | None,
    ) -> OrderedPlan:
        plan = generation.plan
        entries = plan.get("evaluations")
        if not isinstance(entries, dict):
            raise ValueError("An evaluation plan must declare an evaluations mapping")
        selected = list(evaluation_ids) or list(entries)
        if set(selected) - entries.keys() or len(set(selected)) != len(selected):
            raise ValueError("Select distinct evaluation IDs from the plan")
        evaluations = {}
        for key in selected:
            identifier(key, "evaluation ID")
            entry = entries[key]
            reference = entry["evaluation"] if isinstance(entry, dict) else entry
            path = documents.file(plan_path, reference)
            config = documents.document(path, "evaluation")
            if config["id"] != key:
                raise ValueError(f"Evaluation entry and document IDs differ: {key}")
            if not isinstance(config.get("title"), str) or not config["title"].strip():
                raise ValueError(f"Missing evaluation title: {key}")
            stages = declarations(
                config.get("stages"), path, documents, allow_reports=True
            )
            scratch, results = configured_paths(
                generation.experiment,
                generation.experiment_path,
                plan["id"],
                key,
                run_dir,
                results_dir,
            )
            evaluations[key] = Evaluation(path, config, stages, scratch, results)
        return cls(plan_path, generation, evaluations, documents, results_dir)

    def evaluation_descriptions(self) -> dict:
        return {
            key: evaluation.description()
            for key, evaluation in self.evaluations.items()
        }

    def description(self) -> dict:
        return {
            "plan": {"id": self.generation.plan["id"], "config": str(self.path)},
            "experiment": {
                "id": self.generation.experiment["id"],
                "config": str(self.generation.experiment_path),
            },
            "generation": self.generation.description(),
            "selected_evaluations": list(self.evaluations),
            "evaluations": self.evaluation_descriptions(),
            "files": self.documents.files,
        }

    def context(
        self, key: str, directory: Path, *, remaining: bool = False, parameters=None
    ) -> EvaluationContext:
        evaluation = self.evaluations[key]
        return EvaluationContext(
            config=evaluation.path,
            workspace=directory,
            workflow=self.generation,
            results_override=self.results_override,
            evaluation=evaluation,
            plan=self,
            remaining=remaining,
            parameters=parameters or {},
        )

    def execute(
        self, *, remaining: bool = False, through: str | None = None, parameters=None
    ) -> dict:
        if through is not None:
            # Validate every selection before calling even the first handler.
            for key, evaluation in self.evaluations.items():
                if through not in evaluation.stages:
                    raise ValueError(f"Unknown stage {through!r} in evaluation {key}")
        dispatched = {}
        with exclusive_directory(self.generation.experiment_path.parent):
            for key, evaluation in self.evaluations.items():
                stages = []
                for stage in evaluation.stages.values():
                    value = stage.invoke(
                        self.context(
                            key,
                            evaluation.results_dir / stage.id,
                            remaining=remaining,
                            parameters=parameters,
                        )
                    )
                    info = stage.describe(evaluation.results_dir)
                    if isinstance(value, StageResult):
                        info["result"] = value.summary
                        if value.failed:
                            info["failed"] = True
                    stages.append(info)
                    if stage.id == through:
                        break
                dispatched[key] = {**evaluation.description(), "stages": stages}
        return {"evaluations": dispatched}
