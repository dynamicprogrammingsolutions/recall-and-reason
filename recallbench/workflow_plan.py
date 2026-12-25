"""Load ordered plans and inspect their structure without submitting requests."""

import argparse
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Literal, overload

from .workflow import Context, implementation
from .workflow_documents import Documents
from .workflow_evaluation import OrderedPlan
from .workflow_generation import GenerationWorkflow
from .workflow_named_reports import comparison_for


def resolve_plan(
    plan_path, *, evaluation_ids=(), run_dir=None, results_dir=None
) -> OrderedPlan:
    path = Path(plan_path).resolve()
    documents = Documents()
    plan, owner, experiment = documents.plan_and_experiment(path)
    generation = GenerationWorkflow.from_experiment(documents, plan, owner, experiment)
    return OrderedPlan.resolve(
        documents, path, generation, evaluation_ids, run_dir, results_dir
    )


def _structural_text(result: dict) -> str:
    lines = [
        f"Plan {result['plan']['id']}  {result['plan']['config']}",
        f"Experiment {result['experiment']['id']}  {result['experiment']['config']}",
    ]

    def stages(owner):
        for stage in owner["stages"]:
            lines.append(f"  {stage['id']}  {stage['output_dir']}")
            for name, directory in stage["reports"].items():
                lines.append(f"    Report {name}  {directory}")

    lines.append(f"Generation  {result['generation']['config']}")
    stages(result["generation"])
    for key, entry in result["evaluations"].items():
        lines.extend(
            [
                f"Evaluation {key}  {entry['title']}",
                f"  Definition  {entry['config']}",
                f"  Runs  {entry['run_dir']}",
                f"  Results  {entry['results_dir']}",
            ]
        )
        stages(entry)
    if comparison := result.get("comparison"):
        lines.append(f"Comparison {comparison['id']}  {comparison['config']}")
        for name, directory in comparison["reports"].items():
            lines.append(f"  Report {name}  {directory}")
    return "\n".join(lines) + "\n"


@overload
def inspect_plan(plan_path, *, format: Literal["json"] = "json", **options) -> dict: ...


@overload
def inspect_plan(plan_path, *, format: Literal["text"], **options) -> str: ...


def inspect_plan(
    plan_path,
    *,
    evaluation_ids=(),
    run_dir=None,
    results_dir=None,
    comparison_path=None,
    execution_path=None,
    parameters=None,
    format="json",
    documents: Documents | None = None,
    **options,
) -> dict | str:
    if format not in ("json", "text"):
        raise ValueError(f"Unknown inspection format: {format}")
    path = Path(plan_path).resolve()
    documents = documents or Documents()
    plan, owner, experiment = documents.plan_and_experiment(path)
    generation = GenerationWorkflow.from_experiment(documents, plan, owner, experiment)
    inspection = experiment.get("inspection")
    ordered = OrderedPlan.resolve(
        documents,
        path,
        generation,
        () if inspection else evaluation_ids,
        run_dir,
        results_dir,
    )
    if inspection:
        if not isinstance(inspection, dict) or not isinstance(
            inspection.get("use"), str
        ):
            raise ValueError("An inspection requires a callable use reference")
        ctx = Context(generation.experiment_path, generation.root)
        settings = inspection.get("options", {})
        if not isinstance(settings, dict):
            raise ValueError("Expected an inspection options object")
        handler, source = implementation(inspection["use"], ctx)
        if source:
            documents.protect(Path(source))
        arguments = dict(
            evaluation_ids=evaluation_ids,
            comparison_path=comparison_path,
            execution_path=execution_path,
            parameters=parameters,
            **options,
        )
        if "format" in settings or settings.keys() & arguments.keys():
            raise ValueError("Inspection options conflict with invocation arguments")
        # JSON-only inspectors keep their original signature.
        if format == "text":
            arguments["format"] = format
        result = handler(ordered, **arguments, **settings)
        if format == "text" and isinstance(result, str):
            return result
        if format == "json" and isinstance(result, dict):
            return result
        raise ValueError(f"Unexpected result for {format} inspection")
    if execution_path or options or parameters:
        raise ValueError(
            "This plan provides structural inspection only. Use --report ID for named reports."
        )
    comparison = comparison_for(ordered, comparison_path)
    result = ordered.description()
    if comparison is not None:
        result["comparison"] = comparison.description()
    return _structural_text(result) if format == "text" else result


def inspect_main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--execution", type=Path)
    parser.add_argument(
        "--run-dir", type=Path, help="Resolve an alternative execution workspace"
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        help="Inspect results from an alternative destination",
    )
    parser.add_argument("--comparison", type=Path)
    parser.add_argument("--evaluation", action="append", default=[])
    parser.add_argument(
        "--format",
        choices=("json", "text"),
        default="json",
        help="Inspection output (default: json)",
    )
    parser.add_argument(
        "--output", type=Path, help="Also save the inspection in the selected format"
    )
    from .workflow_execute import add_parameters, parse_parameters

    add_parameters(parser)
    args = parser.parse_args(argv)
    documents = Documents()
    # Keep handler diagnostics out of both CLI formats.
    with redirect_stdout(sys.stderr):
        result = inspect_plan(
            args.plan,
            documents=documents,
            format=args.format,
            parameters=parse_parameters(parser, args.param),
            evaluation_ids=args.evaluation,
            execution_path=args.execution,
            run_dir=args.run_dir,
            results_dir=args.results_dir,
            comparison_path=args.comparison,
        )
    text = (
        result
        if isinstance(result, str)
        else json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    )
    if args.output:
        target = args.output.resolve()
        if target in documents.protected or (
            isinstance(result, dict) and str(target) in result["files"]
        ):
            parser.error("The output must not overwrite an inspected input")
        target.parent.mkdir(parents=True, exist_ok=True)
        # Replace the output atomically, including when an existing output is a hard link.
        tmp = NamedTemporaryFile(dir=target.parent, delete=False)
        path = Path(tmp.name)
        try:
            with tmp:
                tmp.write(text.encode("utf-8"))
            path.replace(target)
        finally:
            path.unlink(missing_ok=True)
    sys.stdout.write(text)
