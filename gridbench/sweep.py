"""Freeze and score a two-axis arithmetic-grid experiment."""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from random import Random
from statistics import median

from recallbench.crystal import CrystalBackend, connect
from recallbench.runner import (
    export_costs,
    fingerprint,
    json_write,
    read_attempts,
    run_jobs,
)

from .analyze import analyze
from .cli import describe, load_spec
from .generate import generate, render

LIVE = "peak_live_computed_values"


def freeze_design(
    plan: dict, path: Path, *, exclude: set[str] | None = None
) -> list[dict]:
    points: list[dict] = []
    used_ids = set() if exclude is None else set(exclude)
    for index, stratum in enumerate(plan["strata"]):
        rng = Random(f"{plan['seed']}/{index}")
        lo, hi = stratum["rows"]
        ylo, yhi = stratum["live"]
        row_options = list(range(lo, hi + 1))
        weights = [1 / r for r in row_options]
        accepted = 0
        for n in range(1, plan.get("candidates_per_stratum", 1200) + 1):
            rows = rng.choices(row_options, weights=weights, k=1)[0]
            cap = rng.choice(stratum.get("lag_caps", plan["lag_caps"]))
            seed = rng.getrandbits(64)
            spec = load_spec(
                plan["grid"] | {"rows": rows, "lags": list(range(1, cap + 1))}
            )
            grid = generate(spec, seed)
            result = analyze(grid)
            if not ylo <= result.metrics[LIVE] <= yhi or not (
                result.metrics["sensitive_early_cells"]
                and result.metrics["sensitive_seed_cells"]
            ):
                continue
            prompt = render(grid)
            meta = describe(grid, result, prompt)
            if meta["id"] in used_ids:
                continue
            used_ids.add(meta["id"])
            points.append(
                meta
                | {
                    "prompt": prompt,
                    "stratum": index,
                    "rows_band": stratum["rows"],
                    "live_band": stratum["live"],
                    "candidate_index": n,
                }
            )
            accepted += 1
            if accepted == stratum["count"]:
                break
        if accepted != stratum["count"] and not plan.get("allow_partial", False):
            raise ValueError(
                f"Stratum {index} {stratum}: found {accepted}/{stratum['count']} points"
            )
    json_write(path, points)
    return points


@dataclass(frozen=True)
class GridJob:
    id: str
    prompt: str
    model: str
    effort: str
    batch: int
    repeat: int = 1

    @property
    def key(self) -> str:
        return f"{self.model}/{self.effort}/{self.id}"


def grade(response: str, expected: list[int]) -> tuple[bool, str]:
    text = response.strip()
    if text.upper() == "UNKNOWN":
        return False, "abstained"
    if text.startswith("(") and text.endswith(")"):
        text = text[1:-1].strip()
    if not re.fullmatch(r"[+-]?\d{1,12}(?:\s*,\s*[+-]?\d{1,12})*", text):
        return False, "invalid_format"
    actual = [int(x) for x in text.split(",")]
    return actual == expected, (
        "answered" if len(actual) == len(expected) else "invalid_format"
    )


def score(jobs: list[GridJob], points: dict, records: list[dict]) -> list[dict]:
    attempts = {r["key"]: r for r in records}
    rows = []
    for j in jobs:
        task = points[j.id]
        reply = attempts.get(j.key, {})
        if reply and j.prompt != reply["prompt"]:
            raise ValueError("Frozen prompt and logged prompt differ")
        answer = reply.get("response", "")
        if reply.get("status") == "succeeded":
            correct, status = grade(answer, task["answer"])
        else:
            correct, status = None, reply.get("status", "unattempted")
        metrics = task["metrics"]
        usage = reply.get("usage") or {}
        rows.append(
            dict(
                id=j.id,
                model=j.model,
                effort=j.effort,
                rows=task["spec"]["rows"],
                ops=metrics["listed_arithmetic_ops"],
                live=metrics[LIVE],
                lookback=metrics["max_lookback"],
                max_intermediate=metrics["max_abs_pre_mod_intermediate"],
                stratum=task["stratum"],
                rows_band=task["rows_band"],
                live_band=task["live_band"],
                condition=task.get("condition"),
                pair=task.get("pair"),
                seed=task["seed"],
                gold=",".join(map(str, task["answer"])),
                answer=answer,
                correct=correct,
                status=status,
                seconds=reply.get("seconds"),
                reasoning_tokens=usage.get("reasoning_tokens"),
                input_tokens=usage.get("input_tokens"),
                output_tokens=usage.get("output_tokens"),
                estimated_cost_usd=usage.get("estimated_cost_usd"),
                auth_mode=usage.get("auth_mode"),
                service_tier=usage.get("service_tier"),
                sensitive=task.get("sensitive"),
                mean_open=task.get("mean_open"),
            )
        )
    return rows


def write_scores(path: Path, rows: list[dict]) -> None:
    json_write(path / "scores.json", rows)
    with (path / "scores.csv").open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def execute(root: Path, specs: dict[str, Path], config: Path, run: dict) -> list[dict]:
    root.mkdir(parents=True, exist_ok=True)
    expected = {
        "run": run,
        "config": fingerprint(config),
        "suites": {effort: fingerprint(p) for effort, p in specs.items()},
    }
    prov = root / "provenance.json"
    if prov.exists() and json.loads(prov.read_text()) != expected:
        raise ValueError("Inputs changed; select a fresh output directory")
    json_write(prov, expected)
    points = {}
    jobs = []
    for effort, suite in specs.items():
        prompts = json.loads(suite.read_text())
        for k, t in enumerate(prompts, 1):
            points[t["id"]] = t
            jobs.append(GridJob(t["id"], t["prompt"], run["model"], effort, k))
    if (
        not jobs
        or len({j.key for j in jobs}) != len(jobs)
        or len(jobs) > run["stage_call_cap"]
    ):
        raise ValueError("Invalid or oversized stage matrix")
    Random(run["order_seed"]).shuffle(jobs)
    log = root / "requests.jsonl"
    attempted = read_attempts(log)
    keys = {j.key for j in jobs}
    completed = {r["key"] for r in attempted}
    if not completed <= keys or len(completed) != len(attempted):
        raise ValueError("Existing requests do not match one attempt per frozen job")
    pending = [j for j in jobs if j.key not in completed]
    print(f"Running {len(pending)} new requests in {root.name}", flush=True)
    if pending:
        with connect(config.resolve(), (root / "sessions").resolve()) as runtime:

            def invoke(j: GridJob):
                backend = CrystalBackend(
                    runtime,
                    run["agent"],
                    run["timeout"],
                    {"reasoning_effort": j.effort},
                    run.get("required_auth_mode"),
                    run.get("required_service_tier"),
                )
                return backend(j)

            run_jobs(
                pending,
                invoke,
                log,
                concurrency=run["concurrency"],
                attempts=1,
                requests_per_minute=run["requests_per_minute"],
            )
    attempts = read_attempts(log)
    rows = score(jobs, points, attempts)
    write_scores(root, rows)
    export_costs(root, jobs, attempts)
    for effort in specs:
        group = [r for r in rows if r["effort"] == effort]
        usage = [
            r["reasoning_tokens"] for r in group if r["reasoning_tokens"] is not None
        ]
        print(
            effort,
            dict(Counter(str(r["correct"]) for r in group)),
            "median reasoning tokens:",
            median(usage) if usage else None,
            flush=True,
        )
    return rows


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("freeze")
    g.add_argument("--plan", type=Path, required=True)
    g.add_argument("--out", type=Path, required=True)
    r = sub.add_parser("run")
    r.add_argument("--settings", type=Path, required=True)
    r.add_argument("--config", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--suite", action="append", required=True, help="effort=path")
    args = p.parse_args()
    if args.cmd == "freeze":
        if args.out.exists():
            p.error("Freeze to a new path")
        freeze_design(json.loads(args.plan.read_text()), args.out)
    else:
        execute(
            args.out,
            {e: Path(f) for e, f in (item.split("=", 1) for item in args.suite)},
            args.config,
            json.loads(args.settings.read_text()),
        )


if __name__ == "__main__":
    main()
