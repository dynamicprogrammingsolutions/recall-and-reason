"""Append paired, ascending difficulty waves; separate predictions from measurements."""

from __future__ import annotations

import argparse
import csv
import json
from collections.abc import Callable
from dataclasses import asdict
from itertools import pairwise
from pathlib import Path
from random import Random

from recallbench.crystal import connect
from recallbench.runner import Reply, fingerprint, json_write, read_attempts, run_jobs

from .cli import ReasonJob, score, use_model
from .generators import Task, generate
from .preview import design_samples


def waves(spec: dict) -> list[list[Task]]:
    rng = Random(spec["seed"])
    return [
        [
            generate(spec["family"], s.depth, s.width, s.seed)
            for s in design_samples(
                {
                    **spec,
                    "seed": rng.getrandbits(64),
                    "depth_edges": [a, b],
                    "max_evaluations": cap,
                }
            )
        ]
        for (a, b), cap in zip(
            pairwise(spec["depth_edges"]), spec["max_evaluations_by_wave"], strict=True
        )
    ]


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="") as stream:
        return [
            r
            | {
                "correct": {"True": True, "False": False, "": None}[r["correct"]],
                **{
                    k: int(r[k])
                    for k in ("depth", "width", "update_count", "seed", "repeat")
                },
            }
            for r in csv.DictReader(stream)
        ]


def historical(family: str, sources: list[Path], retry_path: Path) -> list[dict]:
    recovered = {
        (r["model"], r["id"]): r
        for r in json.loads(retry_path.read_text())
        if r["family"] == family
    }
    original = [
        row for base in sources for row in read_csv(base / family / "scores.csv")
    ]
    return [
        recovered.get((r["model"], r["id"]), r)
        | {
            "phase": "retry" if (r["model"], r["id"]) in recovered else "original",
            "wave": 0,
            "predicted": None,
            "inference_basis": "",
        }
        for r in original
    ]


def tail_prediction(
    task: Task, observed: list[dict], edges: list[int], support: int
) -> tuple[bool | None, str]:
    """Require strictly ordered depth and work, with no contrary/unscored anchor."""
    a, b = next((a, b) for a, b in pairwise(edges) if a <= task.width < b)
    work = task.depth * task.width
    same_band = [r for r in observed if a <= r["width"] < b]
    for predicted in (False, True):
        # Find recent same-band anchors no harder/easier than the target.
        anchors = [
            r
            for r in same_band
            if r["correct"] is predicted
            and (
                (r["depth"] < task.depth and r["update_count"] <= work)
                if not predicted
                else (r["depth"] > task.depth and r["update_count"] >= work)
            )
        ]
        if not anchors:
            continue
        # A contrary or missing result that is harder in either dimension
        # blocks a failure extrapolation (reverse for pass); don't fill across it.
        if not predicted:
            anchors = [
                r
                for r in anchors
                if all(
                    o["correct"] is False
                    or (
                        o["depth"] < r["depth"]
                        and o["update_count"] <= r["update_count"]
                    )
                    for o in same_band
                )
            ]
        else:
            anchors = [
                r
                for r in anchors
                if all(
                    o["correct"] is True
                    or (
                        o["depth"] > r["depth"]
                        and o["update_count"] >= r["update_count"]
                    )
                    for o in same_band
                )
            ]
        if len(anchors) >= support:
            return (
                predicted,
                f'{len(anchors)} measured {"passes" if predicted else "misses"} in width band {a}–{b-1}',
            )
    return None, ""


def stop_after(rows: list[dict], expected: int) -> bool:
    return (
        len(rows) == expected
        and expected > 0
        and all(r["correct"] is False for r in rows)
    )


def run_waves(
    spec: dict, history: list[dict], out: Path, invoke: Callable[[ReasonJob], Reply]
) -> None:
    all_waves = waves(spec)
    out.mkdir(parents=True, exist_ok=True)
    json_write(
        out / "presets.json", [[asdict(t) for t in group] for group in all_waves]
    )
    previous = list(history)
    measured = list(history)
    stopped: dict[str, int] = {}
    for wave, tasks in enumerate(all_waves, 1):
        jobs = [
            ReasonJob(t, m, spec["effort"], 1, i)
            for i, t in enumerate(tasks, 1)
            for m in spec["models"]
        ]
        predictions: dict[str, tuple[bool | None, str]] = {}
        tested = []
        for j in jobs:
            if j.model in stopped:
                predictions[j.key] = (
                    False,
                    f"All {len(tasks)} points in wave {stopped[j.model]} measured incorrect",
                )
                continue
            if j.model not in spec["full_wave_models"]:
                guess, basis = tail_prediction(
                    j.task,
                    [r for r in measured if r["model"] == j.model],
                    spec["width_edges"],
                    spec["min_tail_support"],
                )
                if guess is not None:
                    predictions[j.key] = (guess, basis)
                    continue
            tested.append(j)
        rng = Random(spec["seed"] + wave)
        rng.shuffle(tested)
        log = out / f"wave-{wave}.jsonl"
        attempted = {r["key"] for r in read_attempts(log)}
        if not attempted.issubset({j.key for j in tested}):
            raise ValueError(f"Wave {wave} selection differs from existing journal")
        print(
            f"Wave {wave}: depths {min(t.depth for t in tasks)}–{max(t.depth for t in tasks)}; {len(tested)} measured requests, {len(predictions)} inferred",
            flush=True,
        )
        pending = [j for j in tested if j.key not in attempted]
        if pending:
            run_jobs(
                pending,
                invoke,
                log,
                concurrency=spec["concurrency"],
                attempts=1,
                requests_per_minute=spec["requests_per_minute"],
            )
        attempts = read_attempts(log)
        actual = score(tested, attempts)
        measured.extend(actual)
        for m in spec["full_wave_models"]:
            if stop_after([r for r in actual if r["model"] == m], len(tasks)):
                stopped[m] = wave
        rows = score(jobs, attempts)
        for r, j in zip(rows, jobs, strict=True):
            predicted, basis = predictions.get(j.key, (None, ""))
            previous.append(
                r
                | {
                    "phase": "inferred" if predicted is not None else "extension",
                    "wave": wave,
                    "predicted": predicted,
                    "inference_basis": basis,
                }
            )
        json_write(out / "results.json", previous)
        json_write(out / "all_fail_waves.json", stopped)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("config", "spec", "retries", "out"):
        p.add_argument(f"--{name}", type=Path, required=True)
    p.add_argument("--history", type=Path, required=True, action="append")
    p.add_argument("--agent", default="codex-reason")
    a = p.parse_args()
    spec = json.loads(a.spec.read_text())
    history = historical(spec["family"], a.history, a.retries)
    a.out.mkdir(parents=True, exist_ok=True)
    provenance = a.out / "provenance.json"
    value = {
        "plan": fingerprint(a.spec),
        "config": fingerprint(a.config),
        "agent": a.agent,
        "retries": fingerprint(a.retries),
        "history": [
            fingerprint(base / spec["family"] / "scores.csv") for base in a.history
        ],
    }
    if provenance.exists() and json.loads(provenance.read_text()) != value:
        raise ValueError("Input changed; use a fresh output directory")
    json_write(provenance, value)
    with connect(a.config.resolve(), (a.out / "sessions").resolve()) as runtime:
        run_waves(
            spec,
            history,
            a.out,
            lambda j: use_model(runtime, a.agent, spec["timeout"], j),
        )


if __name__ == "__main__":
    main()
