"""Retry unscored log-sweep prompts without replacing the original results."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from random import Random

from recallbench.crystal import connect
from recallbench.runner import json_write, read_attempts, run_jobs

from .cli import ReasonJob, score, use_model
from .generators import Task


def retry_jobs(source: Path) -> list[ReasonJob]:
    jobs = []
    for name in ("dependency", "rulebook"):
        root = source / name
        tasks = {
            row["id"]: Task(**row)
            for row in json.loads((root / "tasks.json").read_text())
        }
        logs = read_attempts(root / "requests.jsonl")
        latest = {r["key"]: r for r in logs}
        succeeded = {r["key"] for r in logs if r["status"] == "succeeded"}
        for r in latest.values():
            if (
                r["key"] in succeeded
                or r["status"] != "cancelled"
                or "category='timeout'" not in (r["error"] or "")
            ):
                continue
            model, effort, repeat, key = r["key"].split("/")
            job = ReasonJob(tasks[key], model, effort, int(repeat), r["batch"])
            if job.prompt != r["prompt"]:
                raise ValueError("Retry prompt differs from the original attempt")
            jobs.append(job)
    return jobs


def retry(source: Path, config: Path, out: Path, agent: str, timeout: int) -> None:
    jobs = retry_jobs(source)
    jobs.sort(key=lambda j: j.key)
    Random(960131).shuffle(jobs)
    out.mkdir(parents=True, exist_ok=True)
    log = out / "requests.jsonl"
    attempted = {r["key"] for r in read_attempts(log)}
    pending = [j for j in jobs if j.key not in attempted]
    print(
        f"Retrying {len(pending)} exact prompts (one attempt; {timeout}s; 60/min)",
        flush=True,
    )
    if pending:
        with connect(config.resolve(), (out / "sessions").resolve()) as runtime:
            run_jobs(
                pending,
                lambda j: use_model(runtime, agent, timeout, j),
                log,
                concurrency=10,
                attempts=1,
                requests_per_minute=60,
            )
    json_write(out / "scores.json", score(jobs, read_attempts(log)))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "config", "out"):
        p.add_argument(f"--{name}", type=Path, required=True)
    p.add_argument("--agent", default="codex-reason")
    p.add_argument("--timeout", type=int, default=240)
    a = p.parse_args()
    retry(a.source, a.config, a.out, a.agent, a.timeout)


if __name__ == "__main__":
    main()
