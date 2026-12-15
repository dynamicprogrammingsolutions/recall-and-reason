"""An offline example. Both calls must use the same local prefix cache."""

from recallbench.workflow import digest, read_json
from recallbench.workflow_results import score_digest


def local_call(prefix: str, suffix: str, cache: set[str]) -> dict:
    request = f"{prefix}\n{suffix}"
    cached = len(prefix.encode()) if prefix in cache else 0
    cache.add(prefix)
    return {
        "request_sha256": digest(request.encode()),
        "input_bytes": len(request.encode()),
        "reused_prefix_bytes": cached,
    }


def trial(ctx, *, repeats: int) -> None:
    recipe = ctx.generation_config
    first, second = recipe["suffixes"]
    version = score_digest(recipe)
    ledger = ctx.output_dir / "trials.json"
    trials = read_json(ledger) if ledger.exists() else []
    done = {
        t["repeat"] for t in trials if t["recipe"] == version and len(t["calls"]) == 2
    }
    for repeat in range(1, repeats + 1):
        if ctx.remaining and repeat in done:
            continue
        # A partial trial is evidence, but its process-local cache is already gone.
        cache = set()
        calls = []
        trials.append({"recipe": version, "repeat": repeat, "calls": calls})
        for suffix in (first, second):
            calls.append(local_call(recipe["prefix"], suffix, cache))
            ctx.output("trials", trials)
