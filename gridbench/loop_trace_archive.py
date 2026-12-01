"""Verify and analyze archived loop-grid JavaScript runs without a provider."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import defaultdict
from dataclasses import asdict
from itertools import combinations, pairwise
from pathlib import Path
from statistics import median

from .loop import VERSION, LoopSpec, generate
from .loop_render import RENDERER_VERSION, expand, javascript_prompt, shuffle
from .loop_trace import Trace, analyze_trace

FORMATS = {"ordered-compact-js", "shuffled-compact-js"}
WORKLOAD_EDGES = (12, 19, 29, 44, 67, 90, 108, 142, 200, 283, 401, 566, 801, 1132)


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf8"))


def load_catalog(suites: list[Path]) -> dict:
    catalog = {}
    for suite in suites:
        with (suite / "presets.csv").open(encoding="utf8", newline="") as stream:
            for entry in csv.DictReader(stream):
                name = entry["id"]
                meta = _json(suite / name / "analysis.json")
                key = name, meta["seed"]
                if key in catalog and meta != catalog[key]:
                    raise ValueError(f"Conflicting suite metadata: {key}")
                catalog[key] = meta
    return catalog


def resolve_frozen_spec(point: dict, catalog: dict) -> LoopSpec:
    name, seed = point["pair"], point["seed"]
    meta = catalog.get((name, seed))
    if meta is not None:
        if (meta["generator"], meta["renderer"]) != (VERSION, RENDERER_VERSION):
            raise ValueError("unsupported frozen generator/renderer version")
        spec = LoopSpec(**meta["spec"])
    else:
        # Two saved supplements used this preset identity to persist all
        # generation inputs; both used the default modulus and rule rows.
        m = re.fullmatch(r"(?:new|high)-s(\d+)-k(\d+)-n(\d+)-([0-9a-f]{13})", name)
        if not m or int(m[4], 16) != seed:
            raise ValueError("missing structured generator inputs")
        size, calculations, steps = map(int, m.groups()[:3])
        if not size:
            raise ValueError("invalid archived preset size")
        rep, tail = divmod(steps, size)
        spec = LoopSpec(size, calculations, rep, tail=tail)
    if spec.updates != point["spec"]["rows"]:
        raise ValueError("frozen row-count mismatch")
    return spec


def replay(point: dict, catalog: dict, cache: dict) -> tuple[str, Trace]:
    name, seed = point["pair"], point["seed"]
    variant = point["condition"]
    prompt = point["prompt"]
    digest = hashlib.sha256(prompt.encode("utf8")).hexdigest()
    key = name, seed, variant, digest
    if key not in cache:
        meta = catalog.get((name, seed))
        spec = resolve_frozen_spec(point, catalog)
        program = expand(generate(spec, seed))
        defer = variant == "shuffled-compact-js"
        layout = shuffle(program, seed) if defer else program.definitions
        rendered = javascript_prompt(program, layout, defer=defer)
        if rendered.text != prompt:
            raise ValueError("regenerated prompt differs from frozen text")
        logical_rows = {
            d.id: i // spec.columns - spec.window_rows + 1
            for i, d in enumerate(program.definitions)
            if d.constant is None
        }
        trace = analyze_trace(program, rendered.source_lines, logical_rows=logical_rows)
        if meta is not None and trace.outputs != tuple(meta["answer"]):
            raise ValueError("suite answer-key mismatch")
        cache[key] = trace
    trace = cache[key]
    if trace.outputs != tuple(point["answer"]):
        raise ValueError("computed answer differs from frozen answer key")
    if trace.summary["listed"] != point["metrics"]["listed_arithmetic_ops"]:
        raise ValueError("frozen operation-count mismatch")
    return digest, trace


def _band(value: int, edges: tuple[int, ...]) -> str:
    return next(
        (f"{a}–{b - 1}" for a, b in pairwise(edges) if a <= value < b),
        "outside configured bands",
    )


def _csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf8")
        return
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        writer.writerows(rows)


def _jsonl(path: Path, rows) -> None:
    with path.open("w", encoding="utf8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


def _metrics(summary: dict) -> dict:
    metrics = {
        f"work_{k}": summary[k]
        for k in (
            "listed",
            "traced",
            "sensitive",
            "fully_masked",
            "partly_masked",
            "always_consequential",
        )
    }
    metrics["dependency_depth"] = summary["dependency_depth"]
    for key in (
        "traced_fraction_of_listed",
        "sensitive_fraction_of_listed",
        "sensitive_fraction_of_traced",
        "cumulative_retrieval_distance",
        "sensitive_cumulative_retrieval_distance",
        "listed_formula_count",
        "traced_formula_count",
        "listed_operand_reads",
        "traced_operand_reads",
        "listed_constant_reads",
        "traced_constant_reads",
        "listed_computed_result_reads",
        "traced_computed_result_reads",
    ):
        metrics[key] = summary[key]
    for presentation in ("ordered", "shuffled"):
        for key, value in summary[f"{presentation}_work"].items():
            metrics[f"{presentation}_work_{key}"] = value
    for subset in ("all", "sensitive"):
        for metric, stats in summary[f"{subset}_trace_stats"].items():
            metrics.update(
                {f"{subset}_{metric}_{stat}": val for stat, val in stats.items()}
            )
    return metrics


def comparisons(observations: list[dict]) -> list[dict]:
    """Compare ranks within bands; pools add only pairs from the same band."""
    groups = defaultdict(list)
    for row in observations:
        if row["analysis_status"] == "verified":
            groups[
                row["model"], row["effort"], row["condition"], row["workload_band"]
            ].append(row)
    results = []
    pools = defaultdict(list)
    for (model, effort, variant, band), rows in groups.items():
        for metric in sorted(
            k
            for k in rows[0]
            if k.startswith(("work_", "all_", "sensitive_", "dependency_depth"))
            and k != "work_band"
        ):
            valid = [r for r in rows if r[metric] is not None]
            values = {
                pair: [r[metric] for r in valid if r["correct"] is pair]
                for pair in (True, False)
            }
            correct, wrong = values[True], values[False]
            score = sum((a < b) + 0.5 * (a == b) for a in correct for b in wrong)
            relevant = [
                (r[metric], r["reasoning_tokens"])
                for r in valid
                if r["correct"] is not None and r["reasoning_tokens"] is not None
            ]
            token_pairs = [
                (x - y, a - b) for (x, a), (y, b) in combinations(relevant, 2) if a != b
            ]
            result = dict(
                model=model,
                effort=effort,
                condition=variant,
                workload_band=band,
                metric=metric,
                n_verified=len(rows),
                n_correct=len(correct),
                n_incorrect=len(wrong),
                n_unscored=sum(r["correct"] is None for r in rows),
                n_tokens=len(relevant),
                median_correct=median(correct) if correct else None,
                median_incorrect=median(wrong) if wrong else None,
                accuracy_pairs=len(correct) * len(wrong),
                accuracy_credit=score,
                token_pairs=len(token_pairs),
                token_credit=sum(
                    (dx * dt > 0) + 0.5 * (dx == 0) for dx, dt in token_pairs
                ),
            )
            results.append(result)
            pools[model, effort, variant, metric].append(result)
    for (model, effort, variant, metric), bands in pools.items():
        fields = (
            "n_verified",
            "n_correct",
            "n_incorrect",
            "n_unscored",
            "n_tokens",
            "accuracy_pairs",
            "accuracy_credit",
            "token_pairs",
            "token_credit",
        )
        results.append(
            dict(
                model=model,
                effort=effort,
                condition=variant,
                workload_band="pooled within bands",
                metric=metric,
                median_correct=None,
                median_incorrect=None,
                **{k: sum(b[k] for b in bands) for k in fields},
            )
        )
    for row in results:
        for key, label in (
            ("accuracy", "pass_lower_concordance"),
            ("token", "token_rank_concordance"),
        ):
            row[label] = (
                row[f"{key}_credit"] / row[f"{key}_pairs"]
                if row[f"{key}_pairs"]
                else None
            )
    return results


def analyze_archive(
    suites: list[Path],
    runs: list[Path],
    out: Path,
    *,
    edges: tuple[int, ...] = WORKLOAD_EDGES,
) -> dict:
    if not runs or len(edges) < 2 or any(b <= a for a, b in pairwise(edges)):
        raise ValueError("Provide run directories and increasing workload edges")
    catalog = load_catalog(suites)
    cache: dict = {}
    observations = []
    summaries: dict = {}
    requested = set()
    for run in runs:
        frozen = {p["id"]: p for p in _json(run / "frozen-inputs.json")}
        requests = {}
        for line in (run / "requests.jsonl").read_text(encoding="utf8").splitlines():
            request = json.loads(line)
            previous = requests.get(request["key"])
            if previous is None or request["attempt"] >= previous["attempt"]:
                requests[request["key"]] = request
        for score in _json(run / "scores.json"):
            if score["condition"] not in FORMATS:
                continue
            key = f"{score['model']}/{score['effort']}/{score['id']}"
            row = {
                "run": str(run),
                "observation_key": key,
                **score,
                "workload_band": _band(score["ops"], edges),
            }
            point = frozen.get(score["id"])
            request = requests.get(key)
            requested.add((score["pair"], score["condition"], score["seed"]))
            try:
                if point is None or request is None:
                    raise ValueError("missing frozen input or request log")
                if point["prompt"] != request["prompt"]:
                    raise ValueError("frozen prompt differs from logged prompt")
                if any(score[k] != point[k] for k in ("condition", "pair", "seed")):
                    raise ValueError("archived score identity mismatch")
                if score["gold"] != ",".join(map(str, point["answer"])):
                    raise ValueError("archived score answer-key mismatch")
                digest, trace = replay(point, catalog, cache)
                if score["ops"] != trace.summary["listed"]:
                    raise ValueError("archived score operation-count mismatch")
            except (KeyError, TypeError, ValueError) as exc:
                row.update(
                    analysis_status="excluded", exclusion=str(exc), prompt_sha256=None
                )
            else:
                pair_key = point["pair"], point["condition"], point["seed"], digest
                summaries[pair_key] = trace
                row.update(
                    analysis_status="verified",
                    exclusion=None,
                    prompt_sha256=digest,
                    **_metrics(trace.summary),
                )
            observations.append(row)
    out.mkdir(parents=True, exist_ok=False)
    summary_keys = ("pair", "condition", "seed", "prompt_sha256")
    summary_rows = [
        (dict(zip(summary_keys, k, strict=True)), t) for k, t in summaries.items()
    ]
    _jsonl(
        out / "traces.jsonl",
        (
            meta | asdict(step) | {"measurements": step.measurements()}
            for meta, trace in summary_rows
            for step in trace.steps
        ),
    )
    _jsonl(
        out / "summaries.jsonl",
        (
            meta | {"computed_answer": trace.outputs, **trace.summary}
            for meta, trace in summary_rows
        ),
    )
    _csv(
        out / "puzzle-metrics.csv",
        [meta | _metrics(trace.summary) for meta, trace in summary_rows],
    )
    _csv(out / "observations.csv", observations)
    _csv(out / "comparisons.csv", comparisons(observations))
    coverage = dict(
        puzzle_renderings_in_archive=len(requested),
        verified_renderings=len(summaries),
        observations=len(observations),
        verified_observations=sum(
            r["analysis_status"] == "verified" for r in observations
        ),
        exclusions=[
            {k: r[k] for k in ("run", "observation_key", "exclusion")}
            for r in observations
            if r["analysis_status"] == "excluded"
        ],
        unscored_observations=sum(r["correct"] is None for r in observations),
    )
    (out / "coverage.json").write_text(
        json.dumps(coverage, indent=2) + "\n", encoding="utf8"
    )
    return coverage


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--suite", type=Path, action="append", default=[])
    p.add_argument("--run", type=Path, action="append", default=[])
    p.add_argument("--run-tree", type=Path, action="append", default=[])
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--workload-edges", type=int, nargs="+", default=WORKLOAD_EDGES)
    args = p.parse_args()
    runs = set(args.run)
    for tree in args.run_tree:
        runs.update(file.parent for file in tree.rglob("scores.json"))
    coverage = analyze_archive(
        args.suite, sorted(runs), args.out, edges=tuple(args.workload_edges)
    )
    print(json.dumps(coverage, indent=2))


if __name__ == "__main__":
    main()
