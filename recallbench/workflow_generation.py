"""Ordered, model-free preparation and optional reports on generation stages."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from .workflow import Context, implementation, read_json
from .workflow_documents import Documents, identifier
from .workflow_results import configured_paths, exclusive_directory


def declarations(
    rows: object, owner: Path, documents: Documents, *, allow_reports: bool = False
) -> dict[str, Stage]:
    if not isinstance(rows, list):
        raise ValueError(f"Expected an ordered list of declarations in {owner}")
    result = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(f"Invalid declaration in {owner}: {row!r}")
        key = identifier(row.get("id"), "stage or report ID")
        if key in result:
            raise ValueError(f"Duplicate ID {key!r} in {owner}")
        reference = row.get("use")
        module, _, function = (
            reference if isinstance(reference, str) else ""
        ).rpartition(":")
        if not module or not function.isidentifier():
            raise ValueError(f"Expected a callable reference for {key} in {owner}")
        if not isinstance(row.get("options", {}), dict):
            raise ValueError(f"Expected an options object for {key} in {owner}")
        # Hash available sources for inspection. Resolve the selected callable at
        # dispatch so a missing optional reporter cannot block preparation.
        if module.endswith(".py") and (owner.parent / module).is_file():
            documents.file(owner, module)
        reports = row.get("reports", [])
        if not allow_reports and "reports" in row:
            raise ValueError(f"Nested reports are not supported for {key} in {owner}")
        result[key] = Stage(
            key,
            reference,
            row.get("options", {}),
            declarations(reports, owner, documents) if allow_reports else {},
        )
    return result


@dataclass(frozen=True)
class Stage:
    id: str
    use: str
    options: dict
    reports: dict[str, Stage]

    def describe(self, root: Path) -> dict:
        directory = root / self.id
        return {
            "id": self.id,
            "use": self.use,
            "output_dir": str(directory),
            "reports": {
                name: str(directory / "reports" / name) for name in self.reports
            },
        }

    def invoke(self, context: Context) -> None:
        handler, _ = implementation(self.use, context)
        context.workspace.mkdir(parents=True, exist_ok=True)
        handler(context, **self.options)


@dataclass(frozen=True)
class GenerationWorkflow:
    plan: dict
    experiment_path: Path
    experiment: dict
    config: Path
    generation_config: dict
    stages: dict[str, Stage]

    @classmethod
    def from_experiment(cls, documents, plan, experiment_path, experiment):
        reference = experiment.get("workflows", {}).get("generation")
        if reference is None:
            return None
        path = documents.file(experiment_path, reference)
        recipe = read_json(path)
        if not isinstance(recipe, dict) or not isinstance(recipe.get("stages"), list):
            return None
        if recipe.get("version", 1) != 1:
            raise ValueError(f"Unsupported generation recipe version in {path}")
        stages = declarations(recipe["stages"], path, documents, allow_reports=True)
        return cls(plan, experiment_path, experiment, path, recipe, stages)

    @classmethod
    def load(cls, plan_path):
        documents = Documents()
        plan_path = plan_path.resolve()
        plan, path, experiment = documents.plan_and_experiment(plan_path)
        workflow = cls.from_experiment(documents, plan, path, experiment)
        if workflow is None:
            raise ValueError("This command requires an ordered generation.stages list")
        return workflow

    @property
    def root(self):
        return self.experiment_path.parent / "generation"

    def description(self):
        return {
            "config": str(self.config),
            "stages": [stage.describe(self.root) for stage in self.stages.values()],
        }

    def prepare(self):
        with exclusive_directory(self.experiment_path.parent):
            for stage in self.stages.values():
                stage.invoke(
                    GenerationContext(self.config, self.root / stage.id, self, None)
                )
        return self.description()

    def report(self, selector, name, output=None, results_dir=None):
        scope, _, key = selector.partition("/")
        if scope != "generation" or key not in self.stages:
            raise ValueError(f"Unknown generation stage: {selector}")
        stage = self.stages[key]
        if name not in stage.reports:
            raise ValueError(f"Unknown report for {selector}: {name}")
        base = self.root if output is None else output.resolve() / "generation"
        directory = base / key / "reports" / name
        with exclusive_directory(self.experiment_path.parent):
            stage.reports[name].invoke(
                GenerationContext(self.config, directory, self, results_dir)
            )
        return {"report": name, "output_dir": str(directory)}


@dataclass(frozen=True)
class GenerationContext(Context):
    workflow: GenerationWorkflow
    results_override: Path | None

    @property
    def results_dir(self) -> Path | None:
        return self.results_override

    @property
    def run_dir(self) -> Path | None:
        return None

    @property
    def output_dir(self) -> Path:
        return self.workspace

    @property
    def experiment_dir(self) -> Path:
        return self.workflow.experiment_path.parent

    @property
    def generation_config(self) -> dict:
        return self.workflow.generation_config

    def stage_dir(self, stage_id: str, *, evaluation: str | None = None) -> Path:
        identifier(stage_id, "stage ID")
        if evaluation is None:
            if stage_id not in self.workflow.stages:
                raise ValueError(f"Unknown generation stage: {stage_id}")
            return self.workflow.root / stage_id
        identifier(evaluation, "evaluation ID")
        if evaluation not in self.workflow.plan["evaluations"]:
            raise ValueError(f"Unknown evaluation: {evaluation}")
        _, root = configured_paths(
            self.workflow.experiment,
            self.workflow.experiment_path,
            self.workflow.plan["id"],
            evaluation,
            run_dir=self.run_dir,
            results_dir=self.results_override,
        )
        return root / stage_id


def generation_main(argv, *, report=False):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    if report:
        parser.add_argument("--stage", required=True, metavar="generation/STAGE")
        parser.add_argument("--report", required=True, metavar="ID")
        parser.add_argument("--output", type=Path)
        parser.add_argument("--results-dir", type=Path)
    args = parser.parse_args(argv)
    workflow = GenerationWorkflow.load(args.plan)
    result = (
        workflow.report(args.stage, args.report, args.output, args.results_dir)
        if report
        else workflow.prepare()
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
