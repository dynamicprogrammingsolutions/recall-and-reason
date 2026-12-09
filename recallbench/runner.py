"""Bounded scheduling and resumable, prompt-bound result records."""

from __future__ import annotations

import csv
import hashlib
import json
import time
from collections import Counter
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path
from threading import Lock
from typing import Callable, Protocol, TypeVar

from .benchmark import Question, correct, make_prompt, parse_answers


class Schedulable(Protocol):
    @property
    def model(self) -> str: ...
    @property
    def repeat(self) -> int: ...
    @property
    def batch(self) -> int: ...
    @property
    def key(self) -> str: ...
    @property
    def prompt(self) -> str: ...


JobT = TypeVar("JobT", bound=Schedulable)


@dataclass(frozen=True)
class Job:
    model: str
    repeat: int
    batch: int
    questions: tuple[Question, ...]

    @property
    def key(self) -> str:
        return f"{self.model}/{self.repeat}/{self.batch}"

    @property
    def prompt(self) -> str:
        return make_prompt(self.questions)


@dataclass(frozen=True)
class SessionUsage:
    """Provider-reported usage for one benchmark attempt."""

    estimated_cost_usd: str | None = None
    input_tokens: int | None = None
    cached_input_tokens: int | None = None
    cache_write_tokens: int | None = None
    output_tokens: int | None = None
    reasoning_tokens: int | None = None
    auth_mode: str | None = None
    service_tier: str | None = None


@dataclass(frozen=True)
class Reply:
    status: str
    text: str
    error: str | None = None
    usage: SessionUsage | None = None


def json_write(path: Path, value) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    tmp.replace(path)


def make_jobs(
    questions: list[Question], models: list[str], repeats: int, batch_size: int
) -> list[Job]:
    batches = [
        tuple(questions[i : i + batch_size])
        for i in range(0, len(questions), batch_size)
    ]
    return [
        Job(m, r, b, qs)
        for r in range(1, repeats + 1)
        for b, qs in enumerate(batches, 1)
        for m in models
    ]


def read_attempts(log: Path) -> list[dict]:
    if not log.exists():
        return []
    with log.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def read_log(log: Path) -> dict[str, dict]:
    return {r["key"]: r for r in read_attempts(log) if r["status"] == "succeeded"}


class RequestStartLimiter:
    """Space attempt starts across all workers without accumulating burst credit."""

    def __init__(
        self,
        requests_per_minute: int,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if type(requests_per_minute) is not int or requests_per_minute < 1:
            raise ValueError("requests_per_minute must be a positive integer")
        self._interval = 60.0 / requests_per_minute
        self._clock = clock
        self._sleep = sleep
        self._next_start: float | None = None
        self._lock = Lock()

    def wait(self) -> None:
        with self._lock:
            now = self._clock()
            if self._next_start is not None:
                while (delay := self._next_start - now) > 0:
                    self._sleep(delay)
                    now = self._clock()
            self._next_start = now + self._interval


def run_jobs(
    jobs: list[JobT],
    invoke: Callable[[JobT], Reply],
    log: Path,
    *,
    concurrency: int,
    attempts: int,
    requests_per_minute: int | None = None,
    attempt_offsets: dict[str, int] | None = None,
) -> dict[str, dict]:
    limiter = (
        RequestStartLimiter(requests_per_minute)
        if requests_per_minute is not None
        else None
    )

    def worker(job: JobT) -> list[dict]:
        history = []
        for try_no in range(1, attempts + 1):
            if limiter is not None:
                limiter.wait()
            started_at = time.time()
            start = time.monotonic()
            try:
                reply = invoke(job)
            except Exception as e:
                reply = Reply("exception", "", f"{type(e).__name__}: {e}")
            history.append(
                {
                    "key": job.key,
                    "model": job.model,
                    "repeat": job.repeat,
                    "batch": job.batch,
                    "attempt": try_no + (attempt_offsets or {}).get(job.key, 0),
                    "started_at_unix": started_at,
                    "requests_per_minute": requests_per_minute,
                    "seconds": round(time.monotonic() - start, 3),
                    "prompt": job.prompt,
                    "status": reply.status,
                    "response": reply.text,
                    "error": reply.error,
                    "usage": asdict(reply.usage) if reply.usage is not None else None,
                }
            )
            if reply.status == "succeeded":
                break
            if try_no < attempts:
                time.sleep(min(2**try_no, 10))
        return history

    complete = read_log(log)
    pending = [j for j in jobs if j.key not in complete]
    if any(complete[j.key]["prompt"] != j.prompt for j in jobs if j.key in complete):
        raise ValueError(
            "Recorded prompt differs from the current prompt; use a new output directory"
        )
    with (
        ThreadPoolExecutor(max_workers=concurrency) as pool,
        log.open("a", encoding="utf-8") as f,
    ):
        for fut in as_completed(pool.submit(worker, job) for job in pending):
            history = fut.result()
            for attempt in history:
                f.write(json.dumps(attempt, ensure_ascii=False) + "\n")
            f.flush()
            last = history[-1]
            print(
                f"{last['key']}: {last['status']} ({len(history)} attempt(s))",
                flush=True,
            )
            if last["status"] == "succeeded":
                complete[last["key"]] = last
    return complete


def score_jobs(jobs: list[Job], records: dict[str, dict]) -> list[dict]:
    scored = []
    for j in jobs:
        row = records.get(j.key)
        parsed = parse_answers(row["response"]) if row else {}
        for q in j.questions:
            answer = parsed.get(q.id)
            scored.append(
                {
                    "model": j.model,
                    "repeat": j.repeat,
                    "batch": j.batch,
                    "question_id": q.id,
                    "question": q.prompt,
                    "gold": q.answers[0],
                    "answer": answer,
                    "correct": correct(q, answer) if row else None,
                    "group": q.group,
                    "source": q.source,
                    "status": (
                        "answered"
                        if answer
                        else "missing_answer"
                        if row
                        else "missing_run"
                    ),
                }
            )
    return scored


def export_scores(out: Path, rows: list[dict]) -> dict:
    summary = {}
    for model in dict.fromkeys(r["model"] for r in rows):
        scores = [r for r in rows if r["model"] == model]
        repeats = [
            Counter(r["correct"] for r in scores if r["repeat"] == i)
            for i in sorted({r["repeat"] for r in scores})
        ]
        hits = Counter(
            sum(r["correct"] is True for r in scores if r["question_id"] == qid)
            for qid in {r["question_id"] for r in scores}
            if all(r["correct"] is not None for r in scores if r["question_id"] == qid)
        )
        summary[model] = {
            "correct": sum(c[True] for c in repeats),
            "scored": sum(c[True] + c[False] for c in repeats),
            "total_expected": len(scores),
            "per_repeat": [
                {"correct": c[True], "wrong": c[False], "missing": c[None]}
                for c in repeats
            ],
            "questions_by_number_correct": {
                str(i): hits[i] for i in range(len(repeats) + 1)
            },
        }
    json_write(out / "scores.json", rows)
    json_write(out / "summary.json", summary)
    with (out / "scores.csv").open("w", newline="", encoding="utf-8") as file:
        w = csv.DictWriter(file, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return summary


def export_costs(out: Path, jobs: Sequence[Schedulable], attempts: list[dict]) -> dict:
    """Aggregate benchmark attempts without treating missing estimates as zero."""

    def total(values: list[Decimal]) -> str | None:
        return (
            format(sum(values, Decimal(0)).quantize(Decimal("0.0000000001")), "f")
            if values
            else None
        )

    costs = {}
    for model, expected in Counter(j.model for j in jobs).items():
        observed = [r for r in attempts if r["model"] == model]
        successful = [r for r in observed if r["status"] == "succeeded"]
        estimates = [
            (r, Decimal(value))
            for r in observed
            if (value := (r.get("usage") or {}).get("estimated_cost_usd")) is not None
        ]
        success_values = [v for r, v in estimates if r["status"] == "succeeded"]
        success_usages = [r["usage"] for r in successful if r.get("usage") is not None]
        costs[model] = {
            "sessions_expected": expected,
            "sessions_completed": len({r["key"] for r in successful}),
            "completed_sessions_with_estimate": sum(
                (r.get("usage") or {}).get("estimated_cost_usd") is not None
                for r in successful
            ),
            "completed_sessions_estimated_usd": total(success_values),
            "attempts_observed": len(observed),
            "attempts_with_estimate": len(estimates),
            "all_attempts_estimated_usd": total([v for _, v in estimates]),
        }
        for key in ("input_tokens", "output_tokens", "reasoning_tokens"):
            reported = [u[key] for u in success_usages if u.get(key) is not None]
            costs[model][key] = sum(reported) if reported else None
    json_write(out / "costs.json", costs)
    with (out / "costs.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["model", *next(iter(costs.values()))])
        writer.writeheader()
        writer.writerows({"model": model, **row} for model, row in costs.items())
    return costs


def fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
