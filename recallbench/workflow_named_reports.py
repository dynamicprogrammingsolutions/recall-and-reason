"""Select one report without executing its producer or interpreting its artifacts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .workflow_documents import Documents, identifier
from .workflow_evaluation import EvaluationContext, OrderedPlan
from .workflow_generation import (
    GenerationContext,
    GenerationWorkflow,
    Stage,
    declarations,
)
from .workflow_results import exclusive_directory


@dataclass(frozen=True)
class Comparison:
    path: Path
    config: dict
    root: Path
    reports: dict[str, Stage]

    def description(self) -> dict:
        return {
            "id": self.config["id"],
            "config": str(self.path),
            "reports": {key: str(self.root / "reports" / key) for key in self.reports},
        }


@dataclass(frozen=True)
class ComparisonContext(GenerationContext):
    comparison_config: dict
    evaluations: dict[str, EvaluationContext]


def comparison_for(plan: OrderedPlan, path: Path | None) -> Comparison | None:
    if path is None:
        reference = plan.generation.plan.get("comparison")
        if reference is None:
            return None
        path = plan.documents.file(plan.path, reference)
    path = Path(path).resolve()
    config = plan.documents.document(path, "comparison")
    experiment = plan.documents.file(path, config["experiment"])
    if experiment != plan.generation.experiment_path:
        raise ValueError("Comparison references another experiment")
    reports = declarations(config.get("reports", []), path, plan.documents)
    root = experiment.parent / "comparisons" / config["id"]
    return Comparison(path, config, root, reports)


def build_named_report(
    plan_path: Path,
    name: str,
    *,
    selector: str | None = None,
    comparison_path: Path | None = None,
    output: Path | None = None,
    results_dir: Path | None = None,
) -> dict:
    if selector is not None and comparison_path is not None:
        raise ValueError("Select one stage or comparison")
    identifier(name, "report ID")
    plan_path = plan_path.resolve()
    generation = GenerationWorkflow.load(plan_path)
    preview = output.resolve() if output is not None else None
    suffix = Path("reports") / name
    context: GenerationContext
    match selector.split("/") if selector is not None else []:
        case ["generation", stage]:
            if stage not in generation.stages:
                raise ValueError(f"Unknown generation stage: {selector}")
            reports = generation.stages[stage].reports
            base = generation.root if preview is None else preview / "generation"
            context = GenerationContext(
                generation.config, base / stage / suffix, generation, results_dir
            )
        case ["evaluations", key, stage]:
            identifier(key, "evaluation ID")
            plan = OrderedPlan.resolve(
                Documents(), plan_path, generation, [key], None, results_dir
            )
            evaluation = plan.evaluations[key]
            if stage not in evaluation.stages:
                raise ValueError(f"Unknown evaluation stage: {selector}")
            reports = evaluation.stages[stage].reports
            base = (
                evaluation.results_dir
                if preview is None
                else preview / "evaluations" / key / "results"
            )
            context = plan.context(key, base / stage / suffix)
        case []:
            plan = OrderedPlan.resolve(
                Documents(), plan_path, generation, (), None, results_dir
            )
            comparison = comparison_for(plan, comparison_path)
            if comparison is None:
                raise ValueError(
                    "Select --stage or --comparison, or declare a default comparison in the plan"
                )
            reports = comparison.reports
            selector = "comparisons/" + comparison.config["id"]
            base = comparison.root if preview is None else preview / selector
            directory = base / suffix
            context = ComparisonContext(
                comparison.path,
                directory,
                generation,
                results_dir,
                comparison.config,
                {k: plan.context(k, directory) for k in plan.evaluations},
            )
        case _:
            raise ValueError("Expected generation/STAGE or evaluations/ID/STAGE")
    if name not in reports:
        raise ValueError(f"Unknown report for {selector}: {name}")
    with exclusive_directory(generation.experiment_path.parent):
        reports[name].invoke(context)
    return {"report": name, "output_dir": str(context.output_dir)}
