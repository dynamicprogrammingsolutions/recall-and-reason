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
    overrides = runtime.get("overrides", {})
    if not isinstance(overrides, dict):
        raise ValueError("Expected a Crystal Lattice override object")
    conditions = evaluation.get("conditions")
    if not isinstance(conditions, dict) or any(
        not isinstance(conditions.get(key), str) or not conditions[key]
        for key in ("model", "effort")
    ):
        raise ValueError(f"Declare model and effort conditions: {evaluation['id']}")
    # The reference chat-completions provider consumes effort through the
    # request-options plugin. The Responses provider consumes it directly.
    effort = conditions["effort"]
    settings = _agent_settings(config, agent)
    derived = {"model": conditions["model"], "reasoning_effort": effort}
    option = "request_options__reasoning_effort"
    if settings.get("provider") == "reference_openai_compatible" or option in overrides:
        if overrides.get(option, effort) != effort:
            raise ValueError(f"Evaluation override conflicts with {option}")
        derived[option] = effort
    resolved = {
        **runtime,
        "agent": agent,
        "crystal": str(path),
        "overrides": {**derived, **overrides},
    }
    return resolved, path, config


def _agent_settings(crystal: dict, agent_id: str) -> dict:
    agent = crystal["agents"][agent_id]
    provider = agent.get("provider")
    defaults = (
        provider
        if isinstance(provider, dict)
        else crystal.get("providers", {}).get(provider, {})
    )
    return {**defaults, **agent, "provider": defaults.get("provider", provider)}


def request_settings(condition: dict) -> dict:
    return {
        **_agent_settings(condition["crystal"], condition["agent"]),
        **condition["overrides"],
    }


def configured_route(condition: dict) -> tuple[str | None, str | None]:
    """Describe declared settings for the next request, without resolving secrets."""
    settings = request_settings(condition)
    mode = settings.get("auth_mode")
    if settings.get("provider") == "reference_openai_compatible" and settings.get(
        "api_key"
    ):
        mode = mode or "api"
    tier = settings.get(
        "request_options__service_tier",
        settings.get("request_options", {}).get("service_tier"),
    )
    if settings.get("provider") == "openai_responses":
        if mode == "api" and settings.get("enable_flex_processing") is True:
            tier = "flex"
        elif settings.get("enable_fast_mode") is True:
            tier = "fast"
        elif (
            tier is None
            and mode == "api"
            and settings.get("enable_flex_processing") is False
        ):
            tier = "standard"
    return mode, tier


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


def public_overrides(overrides: dict) -> dict:
    # Only public request settings can be exported. A plugin may carry credentials
    # in an arbitrary override, so keep a fingerprint of all other overrides.
    return {
        key: value
        for key, value in overrides.items()
        if key
        in (
            "model",
            "reasoning_effort",
            "request_options__reasoning_effort",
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
    return {
        **condition,
        "overrides": public_overrides(condition["overrides"]),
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
