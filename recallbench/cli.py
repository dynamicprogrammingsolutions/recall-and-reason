"""Entry point for live runs and offline question-set selection."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, replace
from pathlib import Path

from .benchmark import Question, select_questions
from .crystal import CrystalBackend, connect
from .runner import (
    export_costs,
    export_scores,
    fingerprint,
    json_write,
    make_jobs,
    read_attempts,
    read_log,
    run_jobs,
    score_jobs,
)


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_questions(path: Path) -> list[Question]:
    items = [Question.load(row) for row in read(path)]
    if not items or len({q.id for q in items}) != len(items):
        raise ValueError("Expected a non-empty list with unique question IDs")
    return items


def run(args) -> int:
    questions = load_questions(args.questions)
    plan = read(args.plan)
    models = plan["models"]
    repeats = plan.get("repeats", 3)
    batch_size = plan.get("batch_size", 1)
    attempts = plan.get("attempts", 3)
    timeout = plan.get("timeout", 120)
    concurrency = (
        args.concurrency
        if args.concurrency is not None
        else plan.get("concurrency", 10)
    )
    rpm = (
        args.requests_per_minute
        if args.requests_per_minute is not None
        else plan.get("requests_per_minute")
    )
    overrides = plan.get("request_overrides", {})
    if not isinstance(overrides, dict):
        raise ValueError("request_overrides must be an object")
    if rpm is not None and (type(rpm) is not int or rpm < 1):
        raise ValueError("requests_per_minute must be a positive integer")
    if (
        not models
        or len(models) != len(set(models))
        or any(v < 1 for v in (repeats, batch_size, attempts, timeout, concurrency))
    ):
        raise ValueError("Expected distinct model IDs and positive run parameters")
    jobs = make_jobs(questions, models, repeats, batch_size)
    args.out.mkdir(parents=True, exist_ok=True)
    provenance = {
        "config_sha256": fingerprint(args.config),
        "questions_sha256": fingerprint(args.questions),
        "plan_sha256": fingerprint(args.plan),
        "agent": args.agent,
    }
    path = args.out / "provenance.json"
    if path.exists() and read(path) != provenance:
        raise ValueError(
            "Config, question set or run plan changed; use a new output directory"
        )
    json_write(path, provenance)
    log = args.out / "requests.jsonl"
    records = read_log(log)
    if len(records) != len(jobs):
        with connect(
            args.config.resolve(),
            (args.sessions_dir or args.out / "sessions").resolve(),
        ) as runtime:
            if args.agent not in runtime.list_agents():
                raise ValueError(f"Unknown Crystal Lattice agent {args.agent!r}")
            records = run_jobs(
                jobs,
                CrystalBackend(runtime, args.agent, timeout, overrides),
                log,
                concurrency=concurrency,
                attempts=attempts,
                requests_per_minute=rpm,
            )
    scores = export_scores(args.out, score_jobs(jobs, records))
    export_costs(args.out, jobs, read_attempts(log))
    print(json.dumps(scores, indent=2))
    return 0 if len(records) == len(jobs) else 2


def select(args) -> int:
    pool = load_questions(args.questions)
    excluded = set(args.exclude_id)
    if unknown := excluded - {q.id for q in pool}:
        raise ValueError(f"Unknown excluded question IDs: {sorted(unknown)}")
    questions = select_questions(
        [q for q in pool if q.id not in excluded],
        read(args.scores),
        filter_model=args.filter_model,
        challenge_model=args.challenge_model,
        repeats=args.repeats,
        count=args.count,
        min_challenges=args.min_challenges,
    )
    json_write(args.out, [asdict(q) for q in questions])
    print(f"Froze {len(questions)} items: {args.out} (sha256 {fingerprint(args.out)})")
    return 0


def rescore(args) -> int:
    """Apply an audited answer key without issuing or changing prompts."""
    questions = load_questions(args.questions)
    plan = read(args.plan)
    provenance = read(args.out / "provenance.json")
    if provenance["questions_sha256"] != fingerprint(args.questions) or provenance[
        "plan_sha256"
    ] != fingerprint(args.plan):
        raise ValueError("Rescore requires the original manifest and plan")
    aliases = read(args.add_answers) if args.add_answers else {}
    if set(aliases) - {q.id for q in questions}:
        raise ValueError("Answer key addition has an unknown question ID")
    if any(
        not isinstance(v, list) or not all(isinstance(a, str) and a.strip() for a in v)
        for v in aliases.values()
    ):
        raise ValueError("Expected a list of non-empty aliases for each question")
    questions = [
        replace(q, answers=q.answers + tuple(aliases.get(q.id, []))) for q in questions
    ]
    jobs = make_jobs(
        questions, plan["models"], plan.get("repeats", 3), plan.get("batch_size", 1)
    )
    records = read_log(args.out / "requests.jsonl")
    if any(records[j.key]["prompt"] != j.prompt for j in jobs if j.key in records):
        raise ValueError("Recorded prompt differs from the original prompt")
    json_write(
        args.out / "scoring.json",
        {
            "additional_answers_sha256": (
                fingerprint(args.add_answers) if args.add_answers else None
            )
        },
    )
    print(json.dumps(export_scores(args.out, score_jobs(jobs, records)), indent=2))
    return 0 if len(records) == len(jobs) else 2


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True)
    cmd = sub.add_parser("run", help="execute/resume a matrix and write scored results")
    for k in ("config", "plan", "questions", "out"):
        cmd.add_argument(f"--{k}", type=Path, required=True)
    cmd.add_argument("--agent", required=True)
    cmd.add_argument(
        "--sessions-dir",
        type=Path,
        help="override the local runtime's session directory",
    )
    cmd.add_argument(
        "--concurrency",
        type=int,
        help="override the plan's parallelism for this invocation",
    )
    cmd.add_argument(
        "--requests-per-minute",
        type=int,
        help="override the plan's request pacing for this invocation",
    )
    cmd.set_defaults(action=run)
    cmd = sub.add_parser("select", help="freeze a subset from completed screen results")
    for k in ("questions", "scores", "out"):
        cmd.add_argument(f"--{k}", type=Path, required=True)
    cmd.add_argument("--filter-model", required=True)
    cmd.add_argument("--challenge-model", required=True)
    cmd.add_argument("--repeats", type=int, default=3)
    cmd.add_argument("--count", type=int, default=20)
    cmd.add_argument("--min-challenges", type=int, default=6)
    cmd.add_argument(
        "--exclude-id",
        action="append",
        default=[],
        help="omit an ambiguous or unverified candidate",
    )
    cmd.set_defaults(action=select)
    cmd = sub.add_parser(
        "rescore", help="score saved responses without any model calls"
    )
    for k in ("plan", "questions", "out"):
        cmd.add_argument(f"--{k}", type=Path, required=True)
    cmd.add_argument(
        "--add-answers",
        type=Path,
        help="JSON object of question ID to additional correct answers",
    )
    cmd.set_defaults(action=rescore)
    args = parser.parse_args(argv)
    return args.action(args)


if __name__ == "__main__":
    raise SystemExit(main())
