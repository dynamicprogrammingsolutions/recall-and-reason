"""Stage a deduplicated subset of the six-direction suite for model execution."""

from __future__ import annotations

import argparse
import csv
import shutil
from pathlib import Path


def _read(path: Path) -> list[dict]:
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def _write(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        writer.writerows(rows)


def stage(
    suite: Path,
    out: Path,
    *,
    minimum_order: int,
    maximum_order: int,
    directions: set[str] | None = None,
) -> tuple[list[dict], list[dict]]:
    memberships = [
        row
        for row in _read(suite / "memberships.csv")
        if minimum_order <= int(row["order"]) <= maximum_order
        and (directions is None or row["direction"] in directions)
    ]
    selected = {row["spec_id"] for row in memberships}
    source = [row for row in _read(suite / "points.csv") if row["spec_id"] in selected]
    out.mkdir(parents=True, exist_ok=False)
    prompts = out / "prompts"
    prompts.mkdir()
    baseline = {row["spec_id"] for row in memberships if int(row["order"]) == 0}
    staged = []
    for index, row in enumerate(
        sorted(source, key=lambda value: (value["spec_id"], int(value["seed"])))
    ):
        prompt = suite / row["shuffled_prompt"]
        target = prompts / f"{row['id']}.txt"
        shutil.copyfile(prompt, target)
        renamed = dict(row)
        for generic in (
            "listed_operations",
            "traced_operations",
            "sensitive_operations",
            "dependency_depth",
            "mean_open_formulas",
            "cumulative_retrieval_distance",
        ):
            renamed[generic] = row[f"shuffled_{generic}"]
        renamed["sensitive_fraction_of_listed"] = int(
            renamed["sensitive_operations"]
        ) / int(renamed["listed_operations"])
        renamed.update(
            {
                "sweep": "shuffled-six-directions",
                "label": "Shuffled six-direction matrix",
                "parameter_name": "point",
                "parameter": index,
                "baseline": row["spec_id"] in baseline,
                "prompt": str(target.relative_to(out)),
            }
        )
        staged.append(renamed)
    _write(out / "points.csv", staged)
    _write(out / "memberships.csv", memberships)
    return staged, memberships


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--minimum-order", type=int, required=True)
    parser.add_argument("--maximum-order", type=int, required=True)
    parser.add_argument("--direction", action="append")
    args = parser.parse_args()
    points, memberships = stage(
        args.suite,
        args.out,
        minimum_order=args.minimum_order,
        maximum_order=args.maximum_order,
        directions=set(args.direction) if args.direction else None,
    )
    print(
        f"Staged {len(points)} points across "
        f"{len({row['spec_id'] for row in memberships})} settings"
    )


if __name__ == "__main__":
    main()
