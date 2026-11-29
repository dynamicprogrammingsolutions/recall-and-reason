"""Sample or freeze fresh arithmetic grids entirely offline."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .analyze import Analysis, analyze
from .generate import VERSION, Grid, Spec, generate, render


def load_spec(raw: dict[str, Any]) -> Spec:
    spec = {**raw, "lags": tuple(raw["lags"])}
    if "operators" in spec:
        spec["operators"] = tuple(spec["operators"])
    return Spec(**spec)


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def describe(grid: Grid, report: Analysis, prompt: str) -> dict:
    return {
        "id": hashlib.sha256(f"{VERSION}\n{prompt}".encode()).hexdigest()[:20],
        "generator_version": VERSION,
        "seed": grid.seed,
        "spec": asdict(grid.spec),
        **asdict(report),
    }


def matches(report: Analysis, bounds: dict) -> bool:
    for name, interval in bounds.items():
        if name not in report.metrics:
            raise ValueError(f"Unknown metric: {name}")
        if not (
            isinstance(interval, list)
            and len(interval) == 2
            and all(type(v) in (int, float) for v in interval)
            and interval[0] <= interval[1]
        ):
            raise ValueError(f"{name}: expected inclusive [minimum, maximum] bounds")
    return all(lo <= report.metrics[name] <= hi for name, (lo, hi) in bounds.items())


def freeze(plan: dict, out: Path) -> None:
    profiles = plan["profiles"]
    if not profiles:
        raise ValueError("Provide at least one profile")
    bundles: list[tuple[str, str, dict]] = []
    seen: set[str] = set()
    for label, settings in profiles.items():
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", label):
            raise ValueError(
                "Profile labels may contain lowercase letters, digits, hyphens, and underscores"
            )
        spec = load_spec(settings["spec"])
        first_seed, count, limit = (
            settings.get(k, default)
            for k, default in (("first_seed", 0), ("count", 1), ("max_candidates", 100))
        )
        if (
            not all(type(v) is int for v in (first_seed, count, limit))
            or not 1 <= count <= limit
        ):
            raise ValueError("Expected integer seed and 1 <= count <= max_candidates")
        accepted = 0
        for step in range(limit):
            grid = generate(spec, first_seed + step)
            report = analyze(grid)
            if not matches(report, settings.get("targets", {})):
                continue
            prompt = render(grid)
            meta = describe(grid, report, prompt)
            if meta["id"] in seen:
                continue
            seen.add(meta["id"])
            accepted += 1
            name = label if count == 1 else f"{label}/{accepted:03d}"
            bundles.append((name, prompt, meta | {"candidates_seen": step + 1}))
            if accepted == count:
                break
        if accepted < count:
            raise ValueError(
                f"{label}: found {accepted}/{count} after {limit} candidates; no prompts written"
            )
    out.mkdir(parents=True, exist_ok=False)
    manifest = []
    for name, prompt, meta in bundles:
        directory = out / name
        directory.mkdir(parents=True)
        (directory / "prompt.txt").write_text(prompt, encoding="utf-8")
        write_json(directory / "analysis.json", meta)
        manifest.append(
            {
                "id": meta["id"],
                "seed": meta["seed"],
                "profile": name,
                "prompt": f"{name}/prompt.txt",
                "analysis": f"{name}/analysis.json",
            }
        )
    write_json(out / "manifest.json", manifest)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="command")
    one = sub.add_parser(
        "sample", help="Print one generated prompt; optionally save private analysis"
    )
    one.add_argument("--spec", type=Path, required=True)
    one.add_argument("--seed", type=int, required=True)
    one.add_argument("--analysis", type=Path)
    batch = sub.add_parser(
        "freeze", help="Generate fresh prompts that meet measured metric bands"
    )
    batch.add_argument("--plan", type=Path, required=True)
    batch.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "sample":
            grid = generate(load_spec(json.loads(args.spec.read_text())), args.seed)
            prompt = render(grid)
            if args.analysis:
                write_json(args.analysis, describe(grid, analyze(grid), prompt))
            sys.stdout.write(prompt)
        else:
            freeze(json.loads(args.plan.read_text()), args.out)
    except (OSError, KeyError, ValueError, TypeError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
