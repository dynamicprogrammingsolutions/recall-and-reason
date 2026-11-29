"""Run paired variants of a frozen loop-grid suite using the grid benchmark runner."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from recallbench.runner import json_write

from .sweep import LIVE, execute


def load_pairs(suite: Path, variants: tuple[str, ...]) -> list[dict]:
    """Map frozen prompts and keys to the shared runner; do not regenerate them."""
    if not variants or len(variants) != len(set(variants)):
        raise ValueError("Choose distinct prompt variants")
    with (suite / "presets.csv").open(encoding="utf8", newline="") as file:
        presets = list(csv.DictReader(file))
    points = []
    for preset in presets:
        pair = preset["id"]
        directory = suite / pair
        meta = json.loads((directory / "analysis.json").read_text(encoding="utf8"))
        m = meta["metrics"]
        for prop in ("computed_rows", "binary_operations", LIVE):
            if int(preset[prop]) != m[prop]:
                raise ValueError(f"Preset and frozen analysis do not match: {pair}")
        for variant in variants:
            prompt = (directory / f"{variant}.txt").read_text(encoding="utf8")
            if len(prompt) != meta["prompt_characters"][variant]:
                raise ValueError(f"Unexpected prompt length: {pair}/{variant}")
            points.append(
                {
                    "id": f"{pair}--{variant}",
                    "pair": pair,
                    "condition": variant,
                    "seed": meta["seed"],
                    "spec": {"rows": m["computed_rows"]},
                    "answer": meta["answer"],
                    "prompt": prompt,
                    "metrics": {
                        "listed_arithmetic_ops": m["binary_operations"],
                        LIVE: m[LIVE],
                        "max_lookback": m["max_lookback"],
                        "max_abs_pre_mod_intermediate": m["peak_pre_modulo_value"],
                    },
                    "stratum": None,
                    "rows_band": None,
                    "live_band": None,
                }
            )
    return points


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--suite", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--settings", type=Path, required=True)
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--effort", required=True)
    p.add_argument("--expect-runs", type=int, required=True)
    p.add_argument("--variant", action="append", required=True)
    a = p.parse_args()
    points = load_pairs(a.suite, tuple(a.variant))
    if len(points) != a.expect_runs or len({x["id"] for x in points}) != len(points):
        p.error(f"Expected {a.expect_runs} unique requests; found {len(points)}")
    a.out.mkdir(parents=True, exist_ok=True)
    input_file = a.out / "frozen-inputs.json"
    if input_file.exists():
        if json.loads(input_file.read_text(encoding="utf8")) != points:
            p.error("Frozen inputs changed, use a new output directory")
    else:
        json_write(input_file, points)
    settings = json.loads(a.settings.read_text(encoding="utf8"))
    settings["stage_call_cap"] = min(settings["stage_call_cap"], a.expect_runs)
    execute(a.out, {a.effort: input_file}, a.config, settings)


if __name__ == "__main__":
    main()
