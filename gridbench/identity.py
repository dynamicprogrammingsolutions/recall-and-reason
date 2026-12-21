"""Request equivalence for arithmetic grids. Execution routes are evidence."""

from pathlib import Path

from recallbench.workflow import read_json
from recallbench.workflow_results import recoverable_source, score_digest


def select_runtime(owner: Path, evaluation: dict, parameters: dict):
    runtime = evaluation["runtime"]
    for key in ("agent", "crystal"):
        if key in parameters and (
            not isinstance(parameters[key], str) or not parameters[key].strip()
        ):
            raise ValueError(f"Expected a nonempty string for {key}")
    path = (
        Path(parameters["crystal"])
        if "crystal" in parameters
        else owner.parent / runtime["crystal"]
    ).resolve()
    config = read_json(path)
    agent = parameters.get("agent", runtime["agent"])
    if agent not in config.get("agents", {}):
        raise ValueError(f"Agent {agent} is not declared in {path}")
    if not isinstance(runtime["overrides"], dict):
        raise ValueError("Expected a Crystal Lattice override object")
    return {**runtime, "agent": agent, "crystal": str(path)}, path, config


def request_settings(condition: dict) -> dict:
    crystal = condition["crystal"]
    agent = crystal["agents"][condition["agent"]]
    provider = agent.get("provider")
    defaults = (
        provider
        if isinstance(provider, dict)
        else crystal.get("providers", {}).get(provider, {})
    )
    return {**defaults, **agent, **condition["overrides"]}


def measurement_revision(condition: dict) -> str:
    """The request-dependent part of the key, shared across prompts and repeats."""
    settings = request_settings(condition)
    # These are the grid's answer-affecting inputs. Credentials, endpoints,
    # agent names, scheduling and service tiers never identify an answer.
    fields = (
        "model",
        "reasoning_effort",
        "system_message",
        "instructions",
        "developer_message",
        "system_message_as_instructions",
        "strip_leading_system_or_developer_message",
        "disable_all_tools",
        "enable_web_search",
        "temperature",
        "top_p",
        "seed",
        "max_tokens",
        "max_output_tokens",
        "text_verbosity",
        "reasoning_context",
        "enable_reasoning",
        "response_format",
        "tool_choice",
    )
    meaningful = {k: settings[k] for k in fields if k in settings}
    options = {
        k: v
        for k, v in settings.get("request_options", {}).items()
        if k != "service_tier"
    }
    for k, v in settings.items():
        if k.startswith("request_options__") and k != "request_options__service_tier":
            options[k.removeprefix("request_options__")] = v
    return score_digest(
        {
            "settings": meaningful,
            "options": options,
            "scoring": condition["scoring"],
            "scorer_sha256": condition["scorer_sha256"],
        }
    )


def provenance(condition: dict, grader_path: Path) -> dict:
    """Keep a configuration fingerprint, never copy a contributor's credential file."""
    settings = request_settings(condition)
    mode = settings.get("auth_mode")
    endpoint = next(
        (
            settings.get(field)
            for field in (
                f"{mode}_base_url",
                "base_url",
                "api_base",
                "endpoint",
                "api_base_url",
                "chatgpt_base_url",
            )
            if settings.get(field)
        ),
        None,
    )
    # Only public request settings can be exported. A plugin may carry credentials
    # in an arbitrary override, so keep a fingerprint of all other overrides.
    public = {
        key: value
        for key, value in condition["overrides"].items()
        if key
        in (
            "model",
            "reasoning_effort",
            "disable_all_tools",
            "enable_web_search",
            "enable_flex_processing",
            "temperature",
            "top_p",
            "seed",
            "max_tokens",
            "max_output_tokens",
        )
    }
    return {
        **condition,
        "overrides": public,
        "overrides_sha256": score_digest(condition["overrides"]),
        "crystal": {"sha256": score_digest(condition["crystal"])},
        "measurement_revision": measurement_revision(condition),
        "endpoint_sha256": score_digest(endpoint) if endpoint else None,
        "scorer_source": recoverable_source(grader_path, grader_path.read_bytes()),
    }


def archived_entry(entry: dict, path: Path) -> dict:
    """Check a historical configuration independently of the current route."""
    from recallbench.workflow_results import selected_crystal

    runtime = entry["runtime"]
    condition = {
        **entry["condition"],
        "crystal": selected_crystal(read_json(path), runtime["agent"]),
    }
    if measurement_revision(condition) != entry["measurement_revision"]:
        raise ValueError(
            f"Archived instructions or scoring changed for {runtime['agent']}"
        )
    return {
        **entry,
        "runtime": {**runtime, "crystal": str(path)},
        "condition": condition,
        "condition_revision": score_digest(condition),
    }
