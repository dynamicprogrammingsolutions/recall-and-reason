"""Generate and run controlled, tool-free reasoning experiments."""

from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import asdict, dataclass
from itertools import product
from pathlib import Path
from random import Random
from statistics import median

from recallbench.crystal import connect, session_usage
from recallbench.runner import Reply, fingerprint, json_write, read_attempts, run_jobs

from .generators import Task, VERSION, generate

DEFAULT_REQUESTS_PER_MINUTE = 60


@dataclass(frozen=True)
class ReasonJob:
    task: Task
    model: str
    effort: str
    repeat: int
    batch: int

    @property
    def key(self) -> str:
        return f"{self.model}/{self.effort}/{self.repeat}/{self.task.id}"

    @property
    def prompt(self) -> str:
        return self.task.prompt


def matrix_tasks(matrix: dict) -> list[Task]:
    if "samples" in matrix:
        if {"shapes", "depths", "widths", "seeds"} & matrix.keys():
            raise ValueError("Specify explicit samples or the grid, not both")
        settings = [(s["depth"], s["width"], s["seed"]) for s in matrix["samples"]]
    else:
        if "shapes" in matrix and ("depths" in matrix or "widths" in matrix):
            raise ValueError("Specify shapes or the depth × width grid, not both")
        shapes = (
            [(s["depth"], s["width"]) for s in matrix["shapes"]]
            if "shapes" in matrix
            else list(product(matrix["depths"], matrix["widths"]))
        )
        settings = [(d, w, seed) for d, w in shapes for seed in matrix["seeds"]]
    variants = matrix.get("variants", {})
    if set(variants) - set(matrix["families"]):
        raise ValueError("Variants must refer to families in the matrix")
    tasks = [
        generate(f, d, w, seed, variant=variants.get(f, "standard"))
        for f in matrix["families"]
        for d, w, seed in settings
    ]
    if matrix.get("javascript_pairs") and "registers" in matrix["families"]:
        tasks.extend(
            generate(
                "registers",
                d,
                w,
                seed,
                "javascript",
                variant=variants.get("registers", "standard"),
            )
            for d, w, seed in settings
        )
    if not tasks or len({t.id for t in tasks}) != len(tasks):
        raise ValueError("Expected a non-empty matrix with distinct task IDs")
    return tasks


def score_reply(reply: str, gold: int) -> tuple[str, bool]:
    answer = reply.strip().strip("`* ").rstrip(".").strip()
    if re.fullmatch(r"\d{1,12}", answer):
        return "answered", int(answer) == gold
    return ("abstained" if answer.upper() == "UNKNOWN" else "invalid_format"), False


def score(jobs: list[ReasonJob], attempts: list[dict]) -> list[dict]:
    latest = {r["key"]: r for r in attempts}
    completed = {r["key"]: r for r in attempts if r["status"] == "succeeded"}
    rows = []
    for j in jobs:
        r = completed.get(j.key) or latest.get(j.key, {})
        usage = r.get("usage") or {}
        output = r.get("response", "")
        status, ok = (
            score_reply(output, j.task.gold)
            if r.get("status") == "succeeded"
            else (r.get("status", "missing"), None)
        )
        rows.append(
            dict(
                id=j.task.id,
                model=j.model,
                effort=j.effort,
                repeat=j.repeat,
                family=j.task.family,
                format=j.task.format,
                depth=j.task.depth,
                width=j.task.width,
                update_count=next(
                    (
                        j.task.metrics[k]
                        for k in ("updates", "gates", "rules")
                        if k in j.task.metrics
                    ),
                    None,
                ),
                seed=j.task.seed,
                gold=j.task.gold,
                answer=output,
                status=status,
                correct=ok,
                seconds=r.get("seconds"),
                input_tokens=usage.get("input_tokens"),
                output_tokens=usage.get("output_tokens"),
                reasoning_tokens=usage.get("reasoning_tokens"),
                estimated_cost_usd=usage.get("estimated_cost_usd"),
            )
        )
    return rows


def summarize(rows: list[dict], axes: tuple[str, ...]) -> list[dict]:
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        groups.setdefault(tuple(row[k] for k in axes), []).append(row)

    def med(items: list[dict]):
        tokens = [
            r["reasoning_tokens"] for r in items if r["reasoning_tokens"] is not None
        ]
        return median(tokens) if tokens else None

    out = []
    for group, items in sorted(groups.items()):
        right = [r for r in items if r["correct"] is True]
        wrong = [r for r in items if r["correct"] is False]
        out.append(
            dict(zip(axes, group))
            | dict(
                correct=len(right),
                wrong=len(wrong),
                operational_failures=len(items) - len(right) - len(wrong),
                with_reasoning_usage=sum(
                    r["reasoning_tokens"] is not None for r in items
                ),
                median_reasoning_tokens=med(items),
                median_if_correct=med(right),
                median_if_wrong=med(wrong),
            )
        )
    return out


def use_model(runtime, agent: str, timeout: float, j: ReasonJob) -> Reply:
    r = runtime.run(
        j.prompt,
        agent_id=agent,
        persistence="ephemeral",
        timeout=timeout,
        overrides={
            "model": j.model,
            "reasoning_effort": j.effort,
            "disable_all_tools": True,
            "enable_web_search": False,
        },
    )
    messages = r.final_messages
    usage = session_usage(messages)
    if any(
        m.get("role") == "tool" or (m.get("metadata") or {}).get("has_tool_calls")
        for m in messages
    ):
        return Reply(
            "unexpected_tool",
            r.output_text,
            "Tools were used; response excluded",
            usage,
        )
    return Reply(r.status, r.output_text, str(r.error) if r.error else None, usage)


def run(args) -> int:
    plan = json.loads(args.plan.read_text())
    tasks = matrix_tasks(plan["matrix"])
    models, efforts = plan["models"], plan["efforts"]
    requests_per_minute = plan.get("requests_per_minute", DEFAULT_REQUESTS_PER_MINUTE)
    repeats, concurrency, attempts, timeout = [
        plan.get(k, val)
        for k, val in [
            ("repeats", 1),
            ("concurrency", 10),
            ("attempts", 2),
            ("timeout", 120),
        ]
    ]
    if (
        any(
            type(v) is not int or v < 1
            for v in (repeats, concurrency, attempts, timeout, requests_per_minute)
        )
        or not 1 <= concurrency <= 10
    ):
        raise ValueError(
            "Expected positive integer run settings; concurrency capped at 10"
        )
    if (
        not models
        or not efforts
        or len(set(models)) != len(models)
        or len(set(efforts)) != len(efforts)
    ):
        raise ValueError(
            "Expected non-empty lists of distinct models and effort levels"
        )
    jobs = [
        ReasonJob(t, m, e, r, i)
        for (i, t), (m, e), r in product(
            enumerate(tasks, 1), product(models, efforts), range(1, repeats + 1)
        )
    ]
    Random(14731).shuffle(jobs)
    args.out.mkdir(parents=True, exist_ok=True)
    manifest = [asdict(t) for t in tasks]
    manifest_path = args.out / "tasks.json"
    provenance = {
        "version": VERSION,
        "agent": args.agent,
        "config": fingerprint(args.config),
        "plan": fingerprint(args.plan),
    }
    provenance_path = args.out / "provenance.json"
    if provenance_path.exists() and (
        provenance != json.loads(provenance_path.read_text())
        or manifest != json.loads(manifest_path.read_text())
    ):
        raise ValueError(
            "Config, plan, or generated tasks changed; use a fresh output directory"
        )
    json_write(manifest_path, manifest)
    json_write(provenance_path, provenance)
    log = args.out / "requests.jsonl"
    records = read_attempts(log)
    if len({r["key"] for r in records if r["status"] == "succeeded"}) != len(jobs):
        with connect(
            args.config.resolve(), (args.out / "sessions").resolve()
        ) as runtime:
            if args.agent not in runtime.list_agents():
                raise ValueError(f"Unknown agent: {args.agent}")
            run_jobs(
                jobs,
                lambda j: use_model(runtime, args.agent, timeout, j),
                log,
                concurrency=concurrency,
                attempts=attempts,
                requests_per_minute=requests_per_minute,
            )
    rows = sorted(
        score(jobs, read_attempts(log)),
        key=lambda r: (
            r["model"],
            r["effort"],
            r["family"],
            r["depth"],
            r["width"],
            r["seed"],
            r["format"],
            r["repeat"],
        ),
    )
    metrics = {
        "effort": summarize(rows, ("model", "effort")),
        "family": summarize(rows, ("model", "effort", "family")),
        "cells": summarize(
            rows, ("model", "effort", "family", "format", "depth", "width")
        ),
    }
    with (args.out / "scores.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    json_write(args.out / "summary.json", metrics)
    print(json.dumps(metrics["effort"], indent=2))
    return 0 if all(r["correct"] is not None for r in rows) else 2


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True)
    p = sub.add_parser(
        "sample", help="render one generated prompt (answer key with --with-key)"
    )
    for k in ("family", "format"):
        p.add_argument(
            f"--{k}", required=k == "family", default="text" if k == "format" else None
        )
    for k, v in [("depth", 3), ("width", 2), ("seed", 49321)]:
        p.add_argument(f"--{k}", type=int, default=v)
    p.add_argument("--with-key", action="store_true")

    def sample(a):
        task = generate(a.family, a.depth, a.width, a.seed, a.format)
        print(
            json.dumps(asdict(task), indent=2, ensure_ascii=False)
            if a.with_key
            else task.prompt
        )
        return 0

    p.set_defaults(action=sample)
    p = sub.add_parser("run", help="run or resume a model × effort matrix")
    for k in ("plan", "config", "out"):
        p.add_argument(f"--{k}", type=Path, required=True)
    p.add_argument("--agent", required=True)
    p.set_defaults(action=run)
    args = parser.parse_args(argv)
    return args.action(args)


if __name__ == "__main__":
    raise SystemExit(main())
