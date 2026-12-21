"""Run selected plan entries and keep each invocation's evidence independent."""

from __future__ import annotations

import argparse
import json
import os
import sys
from contextlib import redirect_stdout
from pathlib import Path
from uuid import uuid4

from .runner import json_write
from .workflow import Context, read_json
from .workflow_evaluation import OrderedPlan
from .workflow_plan import inspect_plan, resolve_plan, selected_samples
from .workflow_points import invoke_run, save_points
from .workflow_results import (
    append_measurements,
    condition_provenance,
    configured_paths,
    exclusive_directory,
    matching_rows,
    measurement_slots,
    missing_slots,
    read_scores,
    score_digest,
)
from .workflow_runtime import score


def relative(owner: Path, target: Path) -> str:
    return os.path.relpath(target, owner.parent)


def retain(path: Path, data: bytes) -> None:
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(
                f"Inputs changed since this execution started: {path.name}"
            )
        return
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_bytes(data)
    temp.replace(path)


def run_evaluation(
    resolved,
    key,
    workspace,
    results,
    ledger,
    grader,
    *,
    force,
    replacement,
    incremental,
    retry_only,
):
    entry = resolved["evaluations"][key]
    samples_path = Path(resolved["experiment"]["samples"])
    samples = selected_samples(resolved)
    all_slots = measurement_slots(
        samples, entry["execution"]["repeats"], entry["point_results"]
    )
    revision = entry["condition_revision"]
    existing = read_scores(results)
    compatible = matching_rows(
        [row for row in existing if row["evaluation"] == key], revision, samples
    )
    current = [row for row in compatible if row["invocation"] == ledger["id"]]
    entry_dir = workspace / ledger["id"] / key
    pending = entry_dir / "pending.json"
    requested = entry["conditions"]

    def job_key(sample, repeat):
        return f"{requested['model']}/{requested['effort']}/{sample}/{repeat}"

    if pending.exists():
        # Recover an interrupted export even when older, independent measurements
        # already satisfy these slots. The local journal prevents resubmission.
        batch = read_json(pending)
    else:
        slots = missing_slots(all_slots, compatible)
        if replacement:
            prior = next(
                (
                    r
                    for r in compatible
                    if r["id"] == replacement and r["correct"] is not None
                ),
                None,
            )
            if prior is None:
                raise ValueError(
                    f"No active compatible scored observation to replace: {replacement}"
                )
            slots = [(prior["sample_id"], prior["repeat"])]
            if slots[0] not in all_slots:
                raise ValueError(
                    "Replacement is outside the selected instances or repeat range"
                )
        elif force:
            slots = all_slots
        elif retry_only:
            # Include an open attempt of this independent execution even if an
            # older run succeeded on the same measurement.
            unresolved_current = set(missing_slots(all_slots, current)).intersection(
                (r["sample_id"], r["repeat"]) for r in current if r["correct"] is None
            )
            unscored = {
                (r["sample_id"], r["repeat"])
                for r in compatible
                if r["correct"] is None
            }
            eligible = unresolved_current.union(set(slots).intersection(unscored))
            slots = [slot for slot in all_slots if slot in eligible]
        elif not incremental:
            attempted = {(r["sample_id"], r["repeat"]) for r in current}
            slots = [slot for slot in slots if slot not in attempted]
        if not slots:
            state = (
                "unscored-attempts"
                if missing_slots(all_slots, compatible)
                else "complete"
            )
            return {"state": state, "submitted": 0}, bool(current)
        offsets = {}
        for row in current:
            k = job_key(row["sample_id"], row["repeat"])
            offsets[k] = max(offsets.get(k, 0), row["attempt"])
        batch = {"slots": slots, "prior_attempts": offsets, "replacement": replacement}
        entry_dir.mkdir(parents=True, exist_ok=True)
        json_write(pending, batch)
    slots = [tuple(slot) for slot in batch["slots"]]
    replacement = batch["replacement"]
    raw_dir = entry_dir / score_digest(batch)
    raw_dir.mkdir(parents=True, exist_ok=True)
    # The runtime and optional classifier must receive exactly the same population.
    snapshot = (
        (
            json.dumps(list(samples.values()), ensure_ascii=False, indent=2) + "\n"
        ).encode()
        if "sample_group" in resolved["experiment"]
        else samples_path.read_bytes()
    )
    retain(raw_dir / "samples.lock.json", snapshot)
    context = Context(Path(entry.get("run_owner", entry["config"])), raw_dir)
    context.output(
        "selection", list(dict.fromkeys(sample_id for sample_id, _ in slots))
    )
    if entry.get("run_stage"):
        context.output("prepared-points", entry["point_results"])
    counts = invoke_run(
        context,
        entry,
        selected_jobs=[job_key(*slot) for slot in slots],
        attempt_offsets=batch["prior_attempts"],
    )
    score(context, grader=grader)
    rows = context.input("scores")
    latest = {(r["sample_id"], r["repeat"]): r for r in rows}
    if set(latest) != set(slots):
        raise ValueError(f"Incomplete execution journal for {key}")
    invocation = context.input("invocation")
    for row in rows:
        row.update(
            runtime_version=invocation["runtime_version"],
            id=f"{ledger['id']}/{key}/{row['id']}",
            invocation=ledger["id"],
            evaluation=key,
            condition_revision=revision,
            answer_sha256=score_digest(samples[row["sample_id"]]["answer"]),
        )
        if replacement and row["correct"] is not None:
            row["supersedes"] = replacement
    append_measurements(
        results,
        existing,
        rows,
        revision,
        lambda: condition_provenance(
            entry["condition"],
            Path(entry["runtime"]["crystal"]),
            Path(entry["grader_path"]),
        ),
    )
    pending.unlink()
    state = (
        "complete"
        if all(r["correct"] is not None for r in latest.values())
        else "unscored-attempts"
    )
    return {"state": state, **counts}, True


def execute_plan(
    plan: Path,
    workspace: Path | None = None,
    *,
    results_dir=None,
    new_run=False,
    evaluation_ids=(),
    remaining=False,
    retry_unscored=False,
    replace=None,
    prepare_only=False,
    through=None,
):
    plan = plan.resolve()
    resolved = resolve_plan(
        plan,
        evaluation_ids=evaluation_ids,
        run_dir=workspace,
        discover_results=False,
        results_dir=results_dir,
    )
    if isinstance(resolved, OrderedPlan):
        if new_run or retry_unscored or replace is not None or prepare_only:
            raise ValueError(
                "This measurement mode is only available for frozen-prompt evaluations"
            )
        return resolved.execute(remaining=remaining, through=through)
    if through is not None:
        raise ValueError("--through requires an ordered evaluation")
    if prepare_only:
        if new_run or retry_unscored or replace or remaining:
            raise ValueError("Preparation cannot be combined with request modes")
        prepared = {}
        for key in resolved["selected_evaluations"]:
            entry = resolved["evaluations"][key]
            if entry.get("run_stage"):
                with exclusive_directory(Path(entry["results_dir"])):
                    save_points(entry)
                prepared[key] = entry["point_results_path"]
        return {"evaluations": {}, "point_results": prepared, "submitted": 0}
    if replace and (new_run or len(resolved["selected_evaluations"]) != 1):
        raise ValueError(
            "Replacement requires one selected evaluation and one observation ID"
        )
    if new_run and (remaining or retry_unscored):
        raise ValueError("Choose independent measurements or missing measurements")
    experiment_path = Path(resolved["experiment"]["config"])
    experiment = read_json(experiment_path)
    grader = experiment["scoring"]["grader"]
    module, _, name = grader.rpartition(":")
    if module.endswith(".py"):
        grader = f"{(experiment_path.parent / module).resolve()}:{name}"
    destinations = {}
    for key in resolved["evaluations"]:
        root, destinations[key] = configured_paths(
            experiment,
            experiment_path,
            resolved["plan"]["id"],
            key,
            workspace,
            results_dir,
        )
    with exclusive_directory(root):
        ledger_path = root / "execution.json"
        # Revise disposable journal context when inputs change. Durable coverage is
        # queried independently for individual prompt/repeat slots in every revision.
        inputs = score_digest(
            {
                "files": resolved["files"],
                "conditions": {
                    k: v["condition_revision"]
                    for k, v in resolved["evaluations"].items()
                },
                "destinations": {k: str(v) for k, v in destinations.items()},
            }
        )
        ledger = read_json(ledger_path) if ledger_path.exists() else {}
        if ledger.get("inputs") != inputs or new_run or replace:
            ledger = {
                "version": 1,
                "kind": "plan-execution",
                "id": uuid4().hex,
                "plan": relative(ledger_path, plan),
                "plan_sha256": resolved["files"][str(plan)],
                "inputs": inputs,
                "runs": {},
            }
            json_write(ledger_path, ledger)
        outcomes = {}
        for key in resolved["selected_evaluations"]:
            # Hold the destination lock across the coverage check and submission so
            # concurrent --remaining executions cannot request the same missing slot.
            with exclusive_directory(destinations[key]):
                save_points(resolved["evaluations"][key])
                outcome, contributes = run_evaluation(
                    resolved,
                    key,
                    root,
                    destinations[key],
                    ledger,
                    grader,
                    force=new_run,
                    replacement=replace,
                    incremental=remaining or retry_unscored,
                    retry_only=retry_unscored,
                )
            if contributes:
                ledger["runs"][key] = [ledger["id"]]
                json_write(ledger_path, ledger)
            if not remaining or outcome["submitted"] or outcome["state"] != "complete":
                outcomes[key] = outcome
        status = inspect_plan(plan, run_dir=workspace, results_dir=results_dir)
        return {
            "execution": str(ledger_path),
            "evaluations": outcomes,
            "remaining": [
                key
                for key, entry in status["evaluations"].items()
                if entry["missing_measurements"]
            ],
        }


def execute_main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument(
        "--run-dir",
        "--workspace",
        dest="workspace",
        type=Path,
        help="Override the configured disposable run directory",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        help="Override the configured results directory, optionally with {evaluation}",
    )
    parser.add_argument(
        "--new-run",
        action="store_true",
        help="Start an independent execution and append its observations",
    )
    parser.add_argument(
        "--replace",
        metavar="OBSERVATION_ID",
        help="Remeasure a scored observation; record which observation the new answer supersedes",
    )
    parser.add_argument("--evaluation", action="append", default=[])
    parser.add_argument(
        "--through",
        metavar="STAGE",
        help="Run ordered stages up to and including this ID",
    )
    parser.add_argument(
        "--remaining",
        action="store_true",
        help="Fill missing work according to the selected evaluator",
    )
    parser.add_argument(
        "--retry-unscored",
        action="store_true",
        help="Retry operationally unscored requests once, retaining prior attempts",
    )
    parser.add_argument(
        "--prepare-only",
        action="store_true",
        help="Export non-measured point results from the configured evaluator without provider requests",
    )
    args = parser.parse_args(argv)
    # Keep the CLI result machine-readable when a handler prints progress.
    with redirect_stdout(sys.stderr):
        result = execute_plan(
            args.plan,
            args.workspace,
            evaluation_ids=args.evaluation,
            results_dir=args.results_dir,
            new_run=args.new_run,
            replace=args.replace,
            prepare_only=args.prepare_only,
            remaining=args.remaining,
            through=args.through,
            retry_unscored=args.retry_unscored,
        )
    print(json.dumps(result, indent=2))
    if any(
        entry.get("state") == "unscored-attempts"
        for entry in result["evaluations"].values()
    ):
        raise SystemExit(1)
