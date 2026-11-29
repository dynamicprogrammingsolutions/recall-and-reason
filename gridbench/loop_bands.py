"""Summarize observed accuracy and reasoning-token usage on workload bands."""

from collections.abc import Iterable, Sequence
from statistics import mean


def summarize_workload_bands(
    rows: Iterable[dict], models: Sequence[str], bands: Iterable[tuple[int, int]]
) -> list[dict]:
    """Use half-open sensitive-operation bands and keep usage coverage explicit."""
    rows = tuple(rows)
    summaries = []
    for lo, hi in bands:
        if lo >= hi:
            raise ValueError(f"Invalid workload band: {lo}, {hi}")
        for model in models:
            selected = [
                row
                for row in rows
                if row["model"] == model and lo <= row["sensitive"] < hi
            ]
            scored = [row for row in selected if row["correct"] is not None]
            tokens = [
                row["reasoning_tokens"]
                for row in scored
                if row["reasoning_tokens"] is not None
            ]
            summaries.append(
                {
                    "model": model,
                    "low_sensitive": lo,
                    "high_sensitive": hi - 1,
                    "correct": sum(row["correct"] is True for row in scored),
                    "miss": sum(row["correct"] is False for row in scored),
                    "unscored": len(selected) - len(scored),
                    "mean_reasoning_tokens": mean(tokens) if tokens else None,
                    "reported_reasoning_tokens_n": len(tokens),
                }
            )
    return summaries
