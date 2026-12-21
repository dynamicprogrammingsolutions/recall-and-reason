"""Load ordered plans and inspect their structure without submitting requests."""

from pathlib import Path

from .runner import json_write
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


def inspect_plan(
    plan_path,
    *,
    evaluation_ids=(),
    run_dir=None,
    results_dir=None,
    comparison_path=None,
    execution_path=None,
    parameters=None,
    **options,
):
    path = Path(plan_path).resolve()
    documents = Documents()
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
        handler, _ = implementation(inspection["use"], ctx)
        return handler(
            ordered,
            evaluation_ids=evaluation_ids,
            comparison_path=comparison_path,
            execution_path=execution_path,
            parameters=parameters,
            **options,
        )
    if execution_path or options or parameters:
        raise ValueError(
            "This plan provides structural inspection only. Use --report ID for named reports."
        )
    comparison = comparison_for(ordered, comparison_path)
    result = ordered.description()
    if comparison is not None:
        result["comparison"] = comparison.description()
    return result


def inspect_main(argv):
    import argparse
    import json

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
        "--output", type=Path, help="Optional resolved-plan JSON output file"
    )
    from .workflow_execute import add_parameters, parse_parameters

    add_parameters(parser)
    args = parser.parse_args(argv)
    result = inspect_plan(
        args.plan,
        parameters=parse_parameters(parser, args.param),
        evaluation_ids=args.evaluation,
        execution_path=args.execution,
        run_dir=args.run_dir,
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
