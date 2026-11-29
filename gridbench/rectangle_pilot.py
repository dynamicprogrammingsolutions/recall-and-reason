"""Freeze and verify a rectangular ordered-JavaScript pilot without model calls."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
from dataclasses import asdict
from html import escape
from pathlib import Path
from random import Random

from .loop_render import RENDERER_VERSION, RenderedJavaScript, javascript_prompt
from .loop_trace import Trace, analyze_trace
from .plot import txt
from .rectangle import VERSION, RectangleSpec, formula_shape, generate_rectangle

PROFILES = ("baseline", "more-work", "deeper", "wider")
COLORS = dict(zip(PROFILES, ("#495b6e", "#1168a7", "#9b4b32", "#008162"), strict=True))


def measure(spec: RectangleSpec, seed: int) -> tuple[RenderedJavaScript, Trace, dict]:
    rectangle = generate_rectangle(spec, seed)
    program = rectangle.program
    rendered = javascript_prompt(program, program.definitions, defer=False)
    trace = analyze_trace(
        program, rendered.source_lines, logical_rows=rectangle.logical_rows
    )
    shape = formula_shape(program)
    summary = trace.summary
    if summary["listed"] != summary["traced"] or shape.formulas != len(
        rectangle.logical_rows
    ):
        raise AssertionError("The wired rectangle contains disconnected arithmetic")
    metrics = {
        "listed": summary["listed"],
        "traced": summary["traced"],
        "sensitive": summary["sensitive"],
        "sensitive_fraction": summary["sensitive"] / summary["traced"],
        "formula_depth": shape.depth,
        "arithmetic_depth": summary["dependency_depth"],
        "peak_breadth": shape.breadth,
        "traced_formulas": shape.formulas,
        "level_widths": shape.level_widths,
        "depth_per_operation": summary["dependency_depth"] / summary["traced"],
        "breadth_per_formula": shape.breadth / shape.formulas,
        "mean_open": summary["all_trace_stats"]["open_formulas"]["mean"],
        "mean_retrieved": summary["all_trace_stats"]["retrieved_results"]["mean"],
    }
    return rendered, trace, metrics


def _checks(picks: dict) -> list[str]:
    b, w, d, t = (picks[p][2] for p in PROFILES)
    checks = (
        (w["sensitive"] > b["sensitive"], "more-work has no additional sensitive work"),
        (
            d["formula_depth"] > b["formula_depth"],
            "deeper does not extend the formula chain",
        ),
        (t["peak_breadth"] > b["peak_breadth"], "wider does not broaden the graph"),
        (
            d["depth_per_operation"] > t["depth_per_operation"],
            "deep and wide lack relative depth contrast",
        ),
        (
            t["breadth_per_formula"] > d["breadth_per_formula"],
            "wide and deep lack relative breadth contrast",
        ),
    )
    return [reason for ok, reason in checks if not ok]


def _write_csv(path: Path, rows: list[dict], header=None) -> None:
    fields = header if header is not None else list(rows[0])
    with path.open("w", encoding="utf8", newline="") as file:
        writer = csv.DictWriter(file, fields)
        writer.writeheader()
        writer.writerows(rows)


def freeze(plan: dict, out: Path, *, node: str = "node") -> list[dict]:
    specs = {p: RectangleSpec(**plan["profiles"][p]) for p in PROFILES}
    seeds = tuple(plan["seeds"])
    draws = plan["max_draws"]
    if (
        not seeds
        or len(set(seeds)) != len(seeds)
        or type(draws) is not int
        or not 1 <= draws <= 100
    ):
        raise ValueError("Provide distinct seeds and up to 100 draws")
    if len({s.outputs for s in specs.values()}) != 1:
        raise ValueError("Every profile must request the same number of outputs")
    if len({s.modulus for s in specs.values()}) != 1:
        raise ValueError("Keep the arithmetic modulus fixed across profiles")
    out.mkdir(parents=True, exist_ok=False)
    (out / "plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf8")
    rows, rejected = [], []
    for anchor in seeds:
        rng = Random(f"rectangle-pilot-v1/{anchor}/draw")
        for draw in range(draws):
            seed = anchor if draw == 0 else rng.getrandbits(52)
            picks = {p: measure(specs[p], seed) for p in PROFILES}
            reasons = _checks(picks)
            reasons.extend(
                f"{p}: all-zero output"
                for p, (_, t, _) in picks.items()
                if not any(t.outputs)
            )
            reasons.extend(
                f"{p}: sensitive fraction below one third"
                for p, (_, _, m) in picks.items()
                if 3 * m["sensitive"] < m["traced"]
            )
            if not reasons:
                break
            rejected.append(
                {
                    "anchor_seed": anchor,
                    "candidate_seed": seed,
                    "reason": "; ".join(reasons),
                }
            )
        else:
            _write_csv(out / "rejections.csv", rejected)
            raise ValueError(
                f"No qualifying profile family for seed {anchor} in {draws} draws"
            )
        for p, (rendered, trace, metrics) in picks.items():
            js = rendered.text.split("\n\n", 1)[1]
            actual = subprocess.run(
                [node, "-"],
                input=js,
                text=True,
                capture_output=True,
                check=True,
                timeout=30,
            )
            key = ",".join(map(str, trace.outputs))
            if actual.stdout.strip() != key or len(trace.outputs) != specs[p].outputs:
                raise ValueError(
                    f"Literal JavaScript output disagrees with trace for {anchor}/{p}"
                )
            name = f"{anchor}-{p}"
            (out / f"{name}.txt").write_text(rendered.text, encoding="utf8")
            row = {
                "profile": p,
                "anchor_seed": anchor,
                "seed": seed,
                **asdict(specs[p]),
                **metrics,
                "answer": key,
                "prompt": f"{name}.txt",
            }
            rows.append(row)
            provenance = {
                "generator": VERSION,
                "renderer": RENDERER_VERSION,
                "spec": asdict(specs[p]),
                "seed": seed,
                "trace_summary": trace.summary,
            }
            (out / f"{name}.json").write_text(
                json.dumps(provenance, indent=2) + "\n", encoding="utf8"
            )
    _write_csv(out / "presets.csv", rows)
    _write_csv(
        out / "rejections.csv", rejected, ("anchor_seed", "candidate_seed", "reason")
    )
    for metric, name in (
        ("arithmetic_depth", "work-vs-depth"),
        ("formula_depth", "work-vs-formula-depth"),
        ("peak_breadth", "work-vs-breadth"),
    ):
        (out / f"{name}.svg").write_text(plot(rows, metric), encoding="utf8")
    return rows


def plot(rows: list[dict], metric: str) -> str:
    labels = {
        "arithmetic_depth": "Longest arithmetic chain",
        "formula_depth": "Longest formula chain",
        "peak_breadth": "Peak formulas per dependency level",
    }
    x_max = ((max(r["sensitive"] for r in rows) + 19) // 20) * 20
    y_step = 2 if metric == "peak_breadth" else 5
    y_max = ((max(r[metric] for r in rows) + y_step) // y_step) * y_step
    left, right, top, bottom = 80, 744, 92, 397

    def x_at(n):
        return left + (right - left) * n / x_max

    def y_at(n):
        return bottom - (bottom - top) * n / y_max

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 772 450" role="img" aria-label="Ordered rectangle pilot">',
        '<rect width="772" height="450" fill="#edf3f8"/><g font-family="system-ui,sans-serif" fill="#21354b">',
        txt(
            18,
            32,
            f"Output-sensitive work × {labels[metric].lower()}",
            size=23,
            weight=700,
        ),
        f'<rect x="{left}" y="{top}" width="{right-left}" height="{bottom-top}" fill="white" stroke="#dce5ee"/>',
    ]
    for i, p in enumerate(PROFILES):
        x = 25 + i * 145
        out.extend(
            (f'<circle cx="{x}" cy="61" r="5" fill="{COLORS[p]}"/>', txt(x + 11, 65, p))
        )
    for tick in range(0, x_max + 1, 20):
        x = x_at(tick)
        out.extend(
            (
                f'<path d="M{x:g},{top}V{bottom}" stroke="#e1e9f0"/>',
                txt(x, bottom + 17, str(tick), anchor="middle"),
            )
        )
    for tick in range(0, y_max + 1, y_step):
        y = y_at(tick)
        out.extend(
            (
                f'<path d="M{left},{y:g}H{right}" stroke="#e1e9f0"/>',
                txt(left - 8, y + 4, str(tick), anchor="end"),
            )
        )
    seen = {}
    for row in rows:
        a, b = row["sensitive"], row[metric]
        dx = 6 * seen.get((a, b), 0)
        seen[a, b] = seen.get((a, b), 0) + 1
        dot = escape(f'{row["profile"]} · seed {row["anchor_seed"]} · ({a}, {b})')
        out.append(
            f'<circle cx="{x_at(a)+dx:g}" cy="{y_at(b):g}" r="6.3" fill="{COLORS[row["profile"]]}" stroke="white"><title>{dot}</title></circle>'
        )
    out.extend(
        (
            txt(
                (left + right) / 2,
                435,
                "Output-sensitive binary operations",
                anchor="middle",
                weight=600,
            ),
            '<g transform="translate(22 239) rotate(-90)">',
            txt(0, 0, labels[metric], anchor="middle", weight=600),
            "</g></g></svg>",
        )
    )
    return "\n".join(out) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--node", default="node", help="Node executable for independent answer checks"
    )
    args = parser.parse_args()
    rows = freeze(
        json.loads(args.plan.read_text(encoding="utf8")), args.out, node=args.node
    )
    print(f"Verified {len(rows)} ordered JavaScript prompts with Node in {args.out}")


if __name__ == "__main__":
    main()
