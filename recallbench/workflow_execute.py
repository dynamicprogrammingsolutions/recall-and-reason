"""Run selected plan entries and keep each invocation's evidence independent."""

from __future__ import annotations

import argparse
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

from .runner import json_write
from .workflow import Context, read_json
from .workflow_plan import resolve_plan
from .workflow_points import invoke_run
from .workflow_results import (
    append_measurements,
    matching_rows,
    measurement_slots,
    missing_slots,
    read_scores,
    score_digest,
    scored_rows,
)
from .workflow_runtime import score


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
    entry,
    samples,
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
    all_slots = measurement_slots(
        samples, entry["execution"]["repeats"], entry["point_results"]
    )
    existing = read_scores(results)
    compatible = matching_rows(
        scored_rows(results, key, entry["measurement_revision"], rows=existing),
        entry["measurement_revision"],
        samples,
    )
    current = [row for row in compatible if row["invocation"] == ledger["id"]]
    entry_dir = workspace / ledger["id"]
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
    raw_dir = entry_dir / score_digest(batch)
    raw_dir.mkdir(parents=True, exist_ok=True)
    # The runtime and optional classifier must receive exactly the same population.
    snapshot = (
        json.dumps(list(samples.values()), ensure_ascii=False, indent=2) + "\n"
    ).encode()
    retain(raw_dir / "samples.lock.json", snapshot)
    context = Context(
        Path(entry.get("run_owner", entry["config"])),
        raw_dir,
        source_sha256=ledger["source_sha256"],
    )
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
    latest = export_journal(
        context,
        grader,
        samples,
        batch,
        results,
        existing,
        key,
        ledger,
        complete=True,
    )
    pending.unlink()
    state = (
        "complete"
        if all(r["correct"] is not None for r in latest.values())
        else "unscored-attempts"
    )
    return {"state": state, **counts}, True


def export_journal(
    context,
    grader,
    samples,
    batch,
    results,
    existing,
    key,
    ledger,
    *,
    complete,
):
    """Export only recorded attempts under the condition that made them."""
    score(context, grader=grader)
    rows = context.input("scores")
    latest = {(r["sample_id"], r["repeat"]): r for r in rows}
    slots = {tuple(slot) for slot in batch["slots"]}
    if not set(latest) <= slots or (complete and set(latest) != slots):
        raise ValueError(f"Unexpected or incomplete execution journal for {key}")
    invocation = context.input("invocation")
    for row in rows:
        row.update(
            runtime_version=invocation["runtime_version"],
            id=f"{ledger['id']}/{key}/{row['id']}",
            invocation=ledger["id"],
            evaluation=key,
            condition_revision=ledger["condition_revision"],
            measurement_revision=ledger["condition"]["measurement_revision"],
            presentation=samples[row["sample_id"]]["presentation"],
            answer_sha256=score_digest(samples[row["sample_id"]]["answer"]),
        )
        if batch["replacement"] and row["correct"] is not None:
            row["supersedes"] = batch["replacement"]
    append_measurements(
        results,
        existing,
        rows,
        ledger["condition_revision"],
        lambda: ledger["condition"],
    )
    return latest


def execute_plan(
    plan: Path,
    workspace: Path | None = None,
    *,
    results_dir=None,
    evaluation_ids=(),
    remaining=False,
    through=None,
    parameters=None,
):
    ordered = resolve_plan(
        plan, evaluation_ids=evaluation_ids, run_dir=workspace, results_dir=results_dir
    )
    return ordered.execute(remaining=remaining, through=through, parameters=parameters)


def add_parameters(parser):
    parser.add_argument(
        "--param",
        action="append",
        default=[],
        metavar="NAME=JSON",
        help="Supply a JSON value to evaluation handlers. Repeat for distinct names.",
    )


def reject_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def parse_parameters(parser, items):
    parameters = {}
    for item in items:
        name, sep, raw = item.partition("=")
        if not sep or not name.strip() or name in parameters:
            parser.error("--param requires distinct NAME=JSON arguments")
        try:
            parameters[name] = json.loads(raw, parse_constant=reject_constant)
        except ValueError:
            parser.error(f"Expected a JSON value for {name}")
    return parameters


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
    add_parameters(parser)
    args = parser.parse_args(argv)
    parameters = parse_parameters(parser, args.param)
    # Keep the CLI result machine-readable when a handler prints progress.
    with redirect_stdout(sys.stderr):
        result = execute_plan(
            args.plan,
            args.workspace,
            evaluation_ids=args.evaluation,
            results_dir=args.results_dir,
            remaining=args.remaining,
            through=args.through,
            parameters=parameters,
        )
    print(json.dumps(result, indent=2))
    if any(
        stage.get("failed")
        for entry in result["evaluations"].values()
        for stage in entry["stages"]
    ):
        raise SystemExit(1)
