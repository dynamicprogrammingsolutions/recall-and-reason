"""Readable inspection of grid execution settings and repeat coverage."""

HEADINGS = {
    "id": "Evaluation",
    "title": "Title",
    "model": "Model",
    "effort": "Effort",
    "agent": "Agent",
    "auth_mode": "Auth",
    "service_tier": "Tier",
    "concurrency": "Concurrency",
    "requests_per_minute": "RPM",
    "timeout_seconds": "Timeout (s)",
    "repeats": "Repeats",
    "scored": "Scored",
    "remaining": "Remaining",
    "invalid_format": "Invalid format",
    "assumed": "Assumed",
    "held": "Held",
}
DEFAULT_COLUMNS = [
    key
    for key in HEADINGS
    if key not in ("title", "timeout_seconds", "assumed", "held", "invalid_format")
]


def _row(entry: dict) -> dict:
    remaining = len(entry["missing_measurements"])
    return {
        "id": entry["id"],
        "title": entry["title"],
        "model": entry["conditions"]["model"],
        "effort": entry["conditions"]["effort"],
        "agent": entry["runtime"]["agent"],
        "auth_mode": entry["configured_auth_mode"] or "—",
        "service_tier": entry["configured_service_tier"] or "—",
        **{
            k: entry["execution"][k]
            for k in (
                "concurrency",
                "requests_per_minute",
                "timeout_seconds",
                "repeats",
            )
        },
        "scored": entry["scored_measurements"],
        "assumed": entry["assumed_measurements"],
        "held": entry["held_measurements"],
        "remaining": remaining,
        "invalid_format": entry["coverage"].get("invalid_format", 0),
    }


def format_panel(plan_id: str, entries: list[dict], columns: list[str] | None) -> str:
    keys = DEFAULT_COLUMNS if columns is None else columns
    if (
        not isinstance(keys, list)
        or not keys
        or any(not isinstance(k, str) or k not in HEADINGS for k in keys)
        or len(set(keys)) != len(keys)
    ):
        raise ValueError(
            "Expected distinct grid inspection columns from " + ", ".join(HEADINGS)
        )
    rows = [_row(e) for e in entries]
    cells = [
        [HEADINGS[k] for k in keys],
        *[[str(row[k]) for k in keys] for row in rows],
    ]
    widths = [max(map(len, column)) for column in zip(*cells, strict=True)]
    lines = [f"Plan {plan_id} · configured requests and repeat coverage"]
    for row in cells:
        lines.append(
            "  ".join(
                value.ljust(width) for value, width in zip(row, widths, strict=True)
            ).rstrip()
        )
    totals = [f"{len(rows)} {'evaluation' if len(rows) == 1 else 'evaluations'}"]
    for key in ("scored", "assumed", "held", "remaining"):
        if key in ("scored", "remaining") or key in keys:
            totals.append(f"{sum(row[key] for row in rows)} {key}")
    lines.append(" · ".join(totals))
    return "\n".join(lines) + "\n"
