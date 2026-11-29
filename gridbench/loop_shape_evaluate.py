"""Evaluate frozen loop-shape points repeatedly and chart majority outcomes."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from html import escape
from math import log
from pathlib import Path
from random import Random
from statistics import mean

from recallbench.crystal import CrystalBackend, connect
from recallbench.runner import export_costs, json_write, read_attempts, run_jobs

from .plot import txt
from .sweep import grade


@dataclass(frozen=True)
class ShapeJob:
    id: str
    prompt: str
    model: str
    effort: str
    repeat: int

    @property
    def batch(self) -> int:
        return 1

    @property
    def key(self) -> str:
        return f"{self.model}/{self.effort}/{self.id}/{self.repeat}"


def _csv(path: Path) -> list[dict]:
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def _write_csv(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _typed(row: dict) -> dict:
    integer = {
        "seed",
        "width",
        "height",
        "repeat",
        "tail",
        "calculations",
        "generated_rows",
        "outputs",
        "listed_operations",
        "traced_operations",
        "sensitive_operations",
        "dependency_depth",
    }
    floating = {
        "reference_density",
        "mean_open_formulas",
        "answer_path_cell_fraction",
        "sensitive_fraction_of_listed",
    }
    out = dict(row)
    for key in integer:
        if out.get(key) not in ("", None):
            out[key] = int(float(out[key]))
    for key in floating:
        out[key] = float(out[key])
    out["baseline"] = out["baseline"] == "True"
    return out


def score(
    jobs: list[ShapeJob], points: dict[str, dict], attempts: list[dict]
) -> list[dict]:
    records = {row["key"]: row for row in attempts}
    rows = []
    for job in jobs:
        point = points[job.id]
        reply = records.get(job.key)
        usage = (reply or {}).get("usage") or {}
        if reply and reply["status"] == "succeeded":
            correct, status = grade(
                reply["response"], list(map(int, point["answer"].split(",")))
            )
        else:
            correct, status = None, (reply or {}).get("status", "unattempted")
        rows.append(
            {
                **{key: value for key, value in point.items() if key != "prompt_text"},
                "model": job.model,
                "effort": job.effort,
                "run_repeat": job.repeat,
                "correct": correct,
                "status": status,
                "answer_text": (reply or {}).get("response", ""),
                "seconds": (reply or {}).get("seconds"),
                "reasoning_tokens": usage.get("reasoning_tokens"),
                "input_tokens": usage.get("input_tokens"),
                "output_tokens": usage.get("output_tokens"),
                "estimated_cost_usd": usage.get("estimated_cost_usd"),
                "auth_mode": usage.get("auth_mode"),
                "service_tier": usage.get("service_tier"),
            }
        )
    return rows


def summarize(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    by_point: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_point[row["id"]].append(row)
    points = []
    for group in by_point.values():
        first = group[0]
        scored = [row for row in group if row["correct"] is not None]
        correct = sum(row["correct"] is True for row in scored)
        tokens = [
            row["reasoning_tokens"]
            for row in scored
            if row["reasoning_tokens"] is not None
        ]
        points.append(
            {
                key: first[key]
                for key in (
                    "id",
                    "sweep",
                    "label",
                    "parameter_name",
                    "parameter",
                    "seed",
                    "width",
                    "height",
                    "repeat",
                    "calculations",
                    "sensitive_operations",
                    "mean_open_formulas",
                    "dependency_depth",
                    "reference_density",
                )
            }
            | {
                "correct_attempts": correct,
                "scored_attempts": len(scored),
                "unscored_attempts": len(group) - len(scored),
                "majority_solved": correct >= 2 and len(scored) >= 2,
                "mean_reasoning_tokens": mean(tokens) if tokens else None,
            }
        )
    by_setting: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for point in points:
        by_setting[(point["sweep"], str(point["parameter"]))].append(point)
    settings = []
    for group in by_setting.values():
        first = group[0]
        settings.append(
            {
                "sweep": first["sweep"],
                "label": first["label"],
                "parameter_name": first["parameter_name"],
                "parameter": first["parameter"],
                "points_solved": sum(row["majority_solved"] for row in group),
                "points_total": len(group),
                "stable_fail": not any(row["majority_solved"] for row in group),
                "raw_correct_attempts": sum(row["correct_attempts"] for row in group),
                "raw_scored_attempts": sum(row["scored_attempts"] for row in group),
                "mean_sensitive_operations": mean(
                    row["sensitive_operations"] for row in group
                ),
                "mean_open_formulas": mean(row["mean_open_formulas"] for row in group),
                "mean_dependency_depth": mean(row["dependency_depth"] for row in group),
                "mean_reasoning_tokens": mean(
                    row["mean_reasoning_tokens"]
                    for row in group
                    if row["mean_reasoning_tokens"] is not None
                ),
            }
        )
    order = {point["sweep"]: index for index, point in enumerate(points)}
    return (
        sorted(
            points,
            key=lambda row: (order[row["sweep"]], float(row["parameter"]), row["seed"]),
        ),
        sorted(
            settings, key=lambda row: (order[row["sweep"]], float(row["parameter"]))
        ),
    )


def chart(points: list[dict]) -> str:
    sweeps = list(dict.fromkeys(row["sweep"] for row in points))
    labels = {row["sweep"]: row["label"] for row in points}
    columns = 2
    panel_width, panel_height = 470, 350
    width = columns * panel_width + 24
    height = 108 + ((len(sweeps) + columns - 1) // columns) * panel_height + 24
    left, right, top, bottom = 66, 444, 70, 296
    x_values = [row["sensitive_operations"] for row in points]
    x_min = max(1, min(x_values) * 0.8)
    x_max = max(x_values) * 1.25
    y_max = max(5, int(max(row["mean_open_formulas"] for row in points) / 5 + 1) * 5)

    def px(value: float) -> float:
        return left + (right - left) * log(value / x_min) / log(x_max / x_min)

    def py(value: float) -> float:
        return bottom - (bottom - top) * value / y_max

    content = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="GPT-6 Luna loop-shape results">',
        f'<rect width="{width}" height="{height}" fill="#edf3f8"/>',
        '<g font-family="system-ui,Arial,sans-serif">',
        txt(22, 35, "GPT-6 Luna medium · natural shape sweeps", size=25, weight=700),
        txt(
            22,
            59,
            "Green: solved in at least 2/3 isolated runs · shared x and y scales",
            size=13,
        ),
        '<circle cx="31" cy="84" r="5.2" fill="#007c66" stroke="white"/>',
        txt(42, 88, "Majority solved", size=11),
        '<rect x="159" y="79" width="10" height="10" rx="1" fill="#b52f46" stroke="white"/>',
        txt(175, 88, "Majority failed", size=11),
        '<circle cx="303" cy="84" r="5.6" fill="white" stroke="#465d72" stroke-width="1.8"/>',
        txt(315, 88, "Insufficient scored runs", size=11),
    ]
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in points:
        grouped[row["sweep"]].append(row)
    for index, sweep in enumerate(sweeps):
        ox = 12 + (index % columns) * panel_width
        oy = 102 + (index // columns) * panel_height
        content.extend(
            (
                f'<g transform="translate({ox},{oy})">',
                '<rect width="458" height="338" rx="10" fill="white" stroke="#dce5ed"/>',
                txt(16, 27, labels[sweep], size=18, weight=700),
                f'<rect x="{left}" y="{top}" width="{right-left}" height="{bottom-top}" fill="#f7fafc" stroke="#dce5ed"/>',
            )
        )
        for tick in (4, 8, 16, 32, 64, 128, 256, 512, 1024):
            if x_min <= tick <= x_max:
                x = px(tick)
                content.extend(
                    (
                        f'<path d="M{x:g},{top}V{bottom}" stroke="#e0e8ef"/>',
                        txt(x, bottom + 15, str(tick), size=10, anchor="middle"),
                    )
                )
        for tick in range(0, y_max + 1, 5):
            y = py(tick)
            content.extend(
                (
                    f'<path d="M{left},{y:g}H{right}" stroke="#e0e8ef"/>',
                    txt(left - 5, y + 3, str(tick), size=10, anchor="end"),
                )
            )
        means: dict[str, list[dict]] = defaultdict(list)
        for row in grouped[sweep]:
            means[str(row["parameter"])].append(row)
            x, y = px(row["sensitive_operations"]), py(row["mean_open_formulas"])
            title = escape(
                f"{row['parameter_name']} {row['parameter']} · seed {row['seed']} · "
                f"{row['correct_attempts']}/{row['scored_attempts']} correct"
            )
            if row["scored_attempts"] < 2:
                content.append(
                    f'<circle cx="{x:g}" cy="{y:g}" r="5.6" fill="white" stroke="#465d72" stroke-width="1.8"><title>{title}</title></circle>'
                )
            elif row["majority_solved"]:
                content.append(
                    f'<circle cx="{x:g}" cy="{y:g}" r="5.2" fill="#007c66" stroke="white"><title>{title}</title></circle>'
                )
            else:
                content.append(
                    f'<rect x="{x-4.6:g}" y="{y-4.6:g}" width="9.2" height="9.2" rx="1" fill="#b52f46" stroke="white"><title>{title}</title></rect>'
                )
        mean_points = sorted(
            (
                float(parameter),
                mean(row["sensitive_operations"] for row in group),
                mean(row["mean_open_formulas"] for row in group),
                parameter,
            )
            for parameter, group in means.items()
        )
        content.append(
            '<path d="'
            + " ".join(
                ("M" if i == 0 else "L") + f"{px(x):g},{py(y):g}"
                for i, (_, x, y, _) in enumerate(mean_points)
            )
            + '" fill="none" stroke="#667085" stroke-width="1.5"/>'
        )
        for _, x, y, parameter in mean_points:
            content.extend(
                (
                    f'<circle cx="{px(x):g}" cy="{py(y):g}" r="7" fill="none" stroke="#34495e" stroke-width="1.3"/>',
                    txt(px(x) + 8, py(y) - 7, parameter, size=10),
                )
            )
        content.extend(
            (
                txt(
                    (left + right) / 2,
                    325,
                    "Output-sensitive operations (log scale)",
                    size=11,
                    anchor="middle",
                    weight=600,
                ),
                '<g transform="translate(18 184) rotate(-90)">',
                txt(0, 0, "Mean open formulas", size=11, anchor="middle", weight=600),
                "</g></g>",
            )
        )
    return "\n".join((*content, "</g></svg>", ""))


def execute(
    source: Path,
    config: Path,
    out: Path,
    *,
    model: str,
    agent: str,
    effort: str,
    repeats: int,
    concurrency: int,
    requests_per_minute: int,
    timeout: int,
    sweeps: set[str],
    required_auth_mode: str,
    required_service_tier: str,
) -> tuple[list[dict], list[dict]]:
    out.mkdir(parents=True, exist_ok=True)
    points = {
        row["id"]: _typed(row)
        for row in _csv(source / "points.csv")
        if row["sweep"] in sweeps
    }
    for point in points.values():
        prompt = source / point["prompt"]
        point["prompt_text"] = prompt.read_text(encoding="utf8")
        point["prompt_sha256"] = hashlib.sha256(
            point["prompt_text"].encode()
        ).hexdigest()
    jobs = [
        ShapeJob(point["id"], point["prompt_text"], model, effort, run)
        for point in points.values()
        for run in range(1, repeats + 1)
    ]
    manifest = {
        "source": hashlib.sha256((source / "points.csv").read_bytes()).hexdigest(),
        "config": hashlib.sha256(config.read_bytes()).hexdigest(),
        "model": model,
        "agent": agent,
        "effort": effort,
        "repeats": repeats,
        "concurrency": concurrency,
        "requests_per_minute": requests_per_minute,
        "timeout": timeout,
        "required_service_tier": required_service_tier,
        "required_auth_mode": required_auth_mode,
        "sweeps": sorted(sweeps),
        "jobs": [job.key for job in jobs],
    }
    manifest_path = out / "manifest.json"
    if manifest_path.exists() and json.loads(manifest_path.read_text()) != manifest:
        raise ValueError("Experiment inputs changed; use a fresh output directory")
    json_write(manifest_path, manifest)
    log = out / "requests.jsonl"
    attempted = read_attempts(log)
    seen = {row["key"] for row in attempted}
    pending = [job for job in jobs if job.key not in seen]
    Random(91020261127).shuffle(pending)
    print(f"Running {len(pending)} of {len(jobs)} requests", flush=True)
    if pending:
        with connect(config.resolve(), (out / "sessions").resolve()) as runtime:
            backend = CrystalBackend(
                runtime,
                agent,
                timeout,
                {"reasoning_effort": effort},
                required_auth_mode=required_auth_mode,
                required_service_tier=required_service_tier,
            )
            run_jobs(
                pending,
                backend,
                log,
                concurrency=concurrency,
                attempts=1,
                requests_per_minute=requests_per_minute,
            )
    attempts = read_attempts(log)
    rows = score(jobs, points, attempts)
    point_rows, setting_rows = summarize(rows)
    _write_csv(out / "attempt-scores.csv", rows)
    _write_csv(out / "point-results.csv", point_rows)
    _write_csv(out / "setting-results.csv", setting_rows)
    export_costs(out, jobs, attempts)
    (out / "results.svg").write_text(chart(point_rows), encoding="utf8")
    return point_rows, setting_rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "config", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--model", default="gpt-6-luna")
    parser.add_argument("--agent", default="api-flex-reason")
    parser.add_argument("--effort", default="medium")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--concurrency", type=int, default=25)
    parser.add_argument("--requests-per-minute", type=int, default=60)
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument(
        "--required-service-tier", choices=("flex", "standard"), default="flex"
    )
    parser.add_argument(
        "--required-auth-mode", choices=("api", "chatgpt"), default="api"
    )
    parser.add_argument("--sweep", action="append", required=True)
    args = parser.parse_args()
    points, settings = execute(
        args.source,
        args.config,
        args.out,
        model=args.model,
        agent=args.agent,
        effort=args.effort,
        repeats=args.repeats,
        concurrency=args.concurrency,
        requests_per_minute=args.requests_per_minute,
        timeout=args.timeout,
        sweeps=set(args.sweep),
        required_auth_mode=args.required_auth_mode,
        required_service_tier=args.required_service_tier,
    )
    print(
        "Point outcomes:",
        Counter(str(row["majority_solved"]) for row in points),
        flush=True,
    )
    print(
        "Stable-fail settings:",
        [(row["sweep"], row["parameter"]) for row in settings if row["stable_fail"]],
        flush=True,
    )


if __name__ == "__main__":
    main()
