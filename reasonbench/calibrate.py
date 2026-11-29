"""Run batches of fresh instances and estimate observed all-pass/all-fail bands."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from random import Random

from recallbench.crystal import connect
from recallbench.runner import fingerprint, json_write, read_attempts, run_jobs

from .cli import DEFAULT_REQUESTS_PER_MINUTE, ReasonJob, score, use_model
from .generators import Task, generate

TRACKS = ("depth", "work")


@dataclass(frozen=True)
class Specimen:
    category: str
    track: str
    rung: int
    task: Task

    @property
    def size(self) -> int:
        if self.track == "depth":
            return self.task.depth
        for key in ("updates", "gates", "rules", "doors"):
            if key in self.task.metrics:
                return self.task.metrics[key]
        if self.task.family == "constraints":
            return sum(
                len(line.split(" permits: ")[1].split())
                for line in self.task.prompt.splitlines()
                if " permits: " in line
            )
        raise ValueError(f"No workload metric for {self.task.family}")


def build(
    config: dict, v: dict, track: str, rung: int, model: str, wave: int, index: int
) -> Specimen:
    axis = v[track]
    d, w = (rung, axis["width"]) if track == "depth" else (axis["depth"], rung)
    digest = hashlib.sha256(
        f"{config['master_seed']}:{v['id']}:{track}:{rung}:{model}:{wave}:{index}".encode()
    ).digest()
    seed = int.from_bytes(digest[:8], "big")
    t = generate(
        v["family"],
        d,
        w,
        seed,
        v.get("format", "text"),
        variant=v.get("variant", "standard"),
    )
    return Specimen(v["id"], track, rung, t)


def counts(rows: list[dict]) -> dict[int, Counter]:
    by: dict[int, Counter] = {}
    for x in rows:
        if x["correct"] is not None:
            by.setdefault(x["rung"], Counter())[x["correct"]] += 1
    return by


def edges(by: dict[int, Counter]) -> tuple[int | None, int | None]:
    low = high = None
    for rung in sorted(by):
        if by[rung][False]:
            break
        low = rung
    for rung in sorted(by, reverse=True):
        if by[rung][True]:
            break
        high = rung
    return low, high


def refine(levels: list[int], old: list[dict], budget: int, minimum: int) -> list[int]:
    by = counts(old)
    if not by:
        return [levels[i % len(levels)] for i in range(budget)]
    low, high = edges(by)
    observed = sorted(by)
    picks: list[int] = []
    for side, endpoint in (("low", low), ("high", high)):
        if endpoint is None:
            outside = (
                [x for x in levels if x < observed[0]]
                if side == "low"
                else [x for x in levels if x > observed[-1]]
            )
            if outside:
                targets = [outside[0], outside[-1]] if len(outside) > 1 else outside
                for x in list(dict.fromkeys(targets)):
                    picks += [x] * minimum
        elif by[endpoint].total() < minimum:
            picks += [endpoint] * (minimum - by[endpoint].total())
    if len(picks) >= budget:
        # Interleave tail tests so neither end is starved by a small batch.
        unique = list(dict.fromkeys(picks))
        todo = Counter(picks)
        picks = [k for i in range(max(todo.values())) for k in unique if todo[k] > i][
            :budget
        ]
        return picks
    lo = low if low is not None else observed[0]
    hi = high if high is not None else observed[-1]
    unseen = [x for x in levels if lo < x < hi and x not in by]
    center = (lo * hi) ** 0.5
    unseen.sort(key=lambda x: abs(x - center))
    for x in unseen[:3]:
        picks += [x] * min(2, budget - len(picks))
    choices = [x for x in (low, high) if x is not None]
    if not choices:
        choices = observed
    while len(picks) < budget:
        picks.append(min(choices, key=lambda x: (by[x].total() + picks.count(x), x)))
    return picks


def compare_rungs(levels: list[int], luna_rows: list[dict], budget: int) -> list[int]:
    by = counts(luna_rows)
    low, high = edges(by)
    anchor = low if low is not None else min(by, default=levels[0])
    top = high if high is not None else max(by, default=levels[-1])
    between = [x for x in levels if anchor < x < top]
    above = [x for x in levels if x > top]
    mid = min(between, key=lambda x: abs(x - (anchor * top) ** 0.5)) if between else top
    options = list(dict.fromkeys([anchor, mid, top, *above[-2:]]))
    return [options[i % len(options)] for i in range(budget)]


def thresholds(rows: list[dict], minimum: int) -> dict:
    by = counts(rows)
    low, high = edges(by)
    errors = [x["size"] for x in rows if x["correct"] is False]
    successes = [x["size"] for x in rows if x["correct"] is True]
    first_error = min(errors, default=float("inf"))
    last_success = max(successes, default=float("-inf"))
    lows = []
    highs = []
    for rung in sorted(by):
        if low is not None and rung <= low:
            values = [
                x["size"]
                for x in rows
                if x["rung"] == rung
                and x["correct"] is True
                and x["size"] < first_error
            ]
            if values:
                lows.append((max(values), rung, len(values)))
        if high is not None and rung >= high:
            values = [
                x["size"]
                for x in rows
                if x["rung"] == rung
                and x["correct"] is False
                and x["size"] > last_success
            ]
            if values:
                highs.append((min(values), rung, len(values)))
    # Prefer supported endpoints to a closer rung with too few seeds.
    low_value, low_rung, low_samples = max(
        lows, key=lambda t: (t[2] >= minimum, t[0]), default=(None, None, 0)
    )
    high_value, high_rung, high_samples = min(
        highs, key=lambda t: (t[2] < minimum, t[0]), default=(None, None, 0)
    )
    return dict(
        low=low_value,
        high=high_value,
        midpoint=(
            (low_value + high_value) / 2
            if low_value is not None and high_value is not None
            else None
        ),
        low_rung=low_rung,
        high_rung=high_rung,
        low_confirmations=low_samples,
        high_confirmations=high_samples,
        confirmed_low=low_value is not None and low_samples >= minimum,
        confirmed_high=high_value is not None and high_samples >= minimum,
        min_tested=min(
            (x["size"] for x in rows if x["correct"] is not None), default=None
        ),
        max_tested=max(
            (x["size"] for x in rows if x["correct"] is not None), default=None
        ),
    )


def historical(out: Path, stage: str) -> list[dict]:
    return [
        row
        for p in sorted(out.glob(f"{stage}-*/observations.json"))
        for row in json.loads(p.read_text())
    ]


def prompt_index(out: Path) -> dict[str, str]:
    return {
        record["task"]["id"]: record["task"]["prompt"]
        for path in sorted(out.glob("*/specimens.json"))
        for record in json.loads(path.read_text())
    }


def flag_repeated_prompts(rows: list[dict], prompts: dict[str, str]) -> list[dict]:
    seen: set[str] = set()
    annotated = []
    for row in rows:
        prompt = prompts[row["id"]]
        annotated.append(dict(row, duplicate_prompt=prompt in seen))
        seen.add(prompt)
    return annotated


def write_report(out: Path, design: dict) -> None:
    rows = historical(out, "explore") + historical(out, "compare")
    if not rows:
        return
    rows = flag_repeated_prompts(rows, prompt_index(out))
    report = []
    for model in design["models"].values():
        for category in sorted({r["category"] for r in rows if r["model"] == model}):
            for track in TRACKS:
                matching = [
                    r
                    for r in rows
                    if (r["model"], r["category"], r["track"])
                    == (model, category, track)
                    and not r["duplicate_prompt"]
                ]
                report.append(
                    dict(
                        model=model,
                        category=category,
                        track=track,
                        **thresholds(matching, design["confirmation_samples"]),
                    )
                )
    json_write(out / "thresholds.json", report)
    for filename, records in [("thresholds.csv", report), ("observations.csv", rows)]:
        with (out / filename).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)


def run(args) -> int:
    design = json.loads(args.design.read_text())
    requests_per_minute = design.get("requests_per_minute", DEFAULT_REQUESTS_PER_MINUTE)
    if type(requests_per_minute) is not int or requests_per_minute < 1:
        raise ValueError("requests_per_minute must be a positive integer")
    stage, wave = args.stage, args.wave
    if not 1 <= wave <= (3 if stage == "explore" else 2):
        raise ValueError("Wave exceeds calibration budget")
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    directory = out / f"{stage}-{wave}"
    directory.mkdir(exist_ok=True)
    model = design["models"][stage]
    own = historical(out, stage)
    luna = historical(out, "explore")
    provenance = dict(
        design=fingerprint(args.design),
        config=fingerprint(args.config),
        agent=args.agent,
        categories=sorted(args.include or ()),
    )
    pp = directory / "provenance.json"
    path = directory / "specimens.json"
    if path.exists():
        if json.loads(pp.read_text()) != provenance:
            raise ValueError("Calibration input changed; use a new output directory")
        specs = [
            Specimen(x["category"], x["track"], x["rung"], Task(**x["task"]))
            for x in json.loads(path.read_text())
        ]
    else:
        specs = []
        used = set(prompt_index(out).values())
        for v in design["variants"]:
            if args.include and v["id"] not in args.include:
                continue
            old = [r for r in own if r["category"] == v["id"]]
            budget = min(design["batch_limit"], design[f"{stage}_limit"] - len(old))
            if budget < 0:
                raise ValueError("Category budget exceeded")
            for i, track in enumerate(TRACKS):
                levels = v[track]["levels"]
                n = (budget + (1 - i)) // 2
                past = [r for r in old if r["track"] == track]
                if stage == "explore" and wave == 1:
                    chosen = (v[track]["start"] * 2)[:n]
                elif stage == "compare" and wave == 1:
                    baseline = [
                        r
                        for r in luna
                        if r["category"] == v["id"] and r["track"] == track
                    ]
                    chosen = compare_rungs(levels, baseline, n)
                else:
                    chosen = refine(levels, past, n, design["confirmation_samples"])
                for j, rung in enumerate(chosen):
                    for draw in range(100):
                        specimen = build(
                            design, v, track, rung, model, wave, j + 1000 * draw
                        )
                        if specimen.task.prompt not in used:
                            specs.append(specimen)
                            used.add(specimen.task.prompt)
                            break
                    else:
                        print(
                            f"Skipped exhausted shape: {v['id']} {track}={rung}",
                            flush=True,
                        )
        if not specs:
            return 0
        json_write(pp, provenance)
        json_write(path, [asdict(s) for s in specs])
    if len({s.task.prompt for s in specs}) != len(specs):
        raise ValueError("Duplicate generated prompt in wave")
    assert len({s.task.id for s in specs}) == len(specs)
    jobs = [
        ReasonJob(s.task, model, design["effort"], 1, i) for i, s in enumerate(specs, 1)
    ]
    Random(design["master_seed"] + wave).shuffle(jobs)
    print(f"{stage} wave {wave}: {len(jobs)} fresh prompts on {model}", flush=True)
    log = directory / "requests.jsonl"
    records = read_attempts(log)
    attempted = {x["key"] for x in records}
    pending = [job for job in jobs if job.key not in attempted]
    if pending:
        with connect(
            args.config.resolve(), (directory / "sessions").resolve()
        ) as runtime:
            if args.agent not in runtime.list_agents():
                raise ValueError(f"Unknown agent: {args.agent}")
            run_jobs(
                pending,
                lambda j: use_model(runtime, args.agent, design["timeout"], j),
                log,
                concurrency=min(design["concurrency"], 10),
                attempts=1,
                requests_per_minute=requests_per_minute,
            )
    lookup = {s.task.id: s for s in specs}
    rows = [
        dict(
            row,
            category=lookup[row["id"]].category,
            track=lookup[row["id"]].track,
            rung=lookup[row["id"]].rung,
            size=lookup[row["id"]].size,
            wave=wave,
        )
        for row in score(jobs, read_attempts(log))
    ]
    json_write(directory / "observations.json", rows)
    write_report(out, design)
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("design", "config", "out"):
        p.add_argument(f"--{k}", type=Path, required=True)
    p.add_argument("--agent", required=True)
    p.add_argument("--stage", choices=("explore", "compare"), required=True)
    p.add_argument("--wave", type=int, required=True)
    p.add_argument("--include", action="append", help="limit to named categories")
    return run(p.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
