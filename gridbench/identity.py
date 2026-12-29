"""Request equivalence for arithmetic grids. Execution routes are evidence."""

from pathlib import Path

from recallbench.workflow import read_json
from recallbench.workflow_documents import compose_settings
from recallbench.workflow_results import (
    public_overrides,
    recoverable_source,
    score_digest,
    selected_crystal,
    tool_free_overrides,
)


_CRYSTAL_DIRECTIVES = {
    "$include",
    "$merge",
    "$variants",
    "$code",
    "$template",
    "$runtime",
    "$raw",
    "mixin_refs",
    "mixin_merge",
    "mixin_policy",
}
_PRIVATE_FIELDS = {
    "api_key",
    "password",
    "credentials",
    "access_token",
    "refresh_token",
    "authorization",
    "secret",
}


def _requires_resolver(value) -> bool:
    if isinstance(value, dict):
        return bool(_CRYSTAL_DIRECTIVES & value.keys()) or any(
            _requires_resolver(v) for v in value.values()
        )
    if isinstance(value, list):
        return any(_requires_resolver(v) for v in value)
    return False


def _needs_composition(config: dict, agent: str, request: dict) -> bool:
    """Leave policy interpretation to Crystal. Disjoint fields need no merge."""
    if "$merge" in request:
        return True
    if not _requires_resolver(config):
        return False
    entry = config.get("agents", {}).get(agent, {})
    provider = entry.get("provider")
    if not isinstance(provider, str):
        return True
    defaults = config.get("providers", {}).get(provider, {})
    policy = defaults.get("$merge")
    # The standalone plan declares a provider policy but supplies the whole
    # object in just one layer. Keep offline reporting independent of the SDK.
    if not isinstance(policy, dict) or set(policy) != {"deep"}:
        return True
    names = policy["deep"]
    if not isinstance(names, list) or not all(isinstance(k, str) and k for k in names):
        return True
    if any(
        sum(k in source for source in (defaults, entry, request)) > 1 for k in names
    ):
        return True
    ordinary = {k: v for k, v in defaults.items() if k != "$merge"}
    return _requires_resolver(
        {**config, "providers": {**config["providers"], provider: ordinary}}
    )


def _resolve_crystal(path: Path, agent: str, overrides: dict) -> dict:
    """Use Crystal's config functions for composition without opening a session."""
    try:
        from agent_app.config import (
            build_agent_config,
            load_resolved_config,
            resolve_request_config,
        )
        from agent_terminal_app.runtime_environment import (
            collect_additional_dotenv_values,
        )
        from agent_terminal_app.runtime_layout import load_runtime_layout
    except ImportError as exc:
        raise ValueError(f"Install Crystal Lattice to resolve {path}") from exc
    config, errors, _ = load_resolved_config(
        path,
        config_env=collect_additional_dotenv_values(path),
        env_overrides=load_runtime_layout().env_overrides(),
    )
    if any(error.get("severity") != "warning" for error in errors):
        raise ValueError(f"Cannot resolve Crystal Lattice configuration: {path}")
    if agent not in config.get("agents", {}):
        raise ValueError(f"Agent {agent} is not declared in {path}")
    effective = resolve_request_config(build_agent_config(config, agent), overrides)
    # The SDK has already applied provider defaults and conditional variants.
    # Retain this private view for identity and provenance only.
    return {
        "agents": {agent: effective},
        "source_sha256": score_digest(selected_crystal(config, agent)),
    }


def _request_options(settings: dict) -> dict:
    """Overlay flat request-options keys on nested defaults without changing either."""
    nested = settings.get("request_options")
    options = nested if isinstance(nested, dict) else {}
    for key, value in settings.items():
        if key.startswith("request_options__"):
            for part in reversed(key.split("__")[1:]):
                if part:
                    value = {part: value}
            if isinstance(value, dict):
                options = compose_settings(options, value)
    return options


def _lookup(settings: dict, path: str):
    value = settings
    for key in path.split("."):
        if not key or not isinstance(value, dict) or key.lower() in _PRIVATE_FIELDS:
            return None
        value = value.get(key)
    return value


def _conditions(evaluation: dict, settings: dict) -> dict:
    paths = evaluation.get("condition_paths")
    if (
        not isinstance(paths, dict)
        or set(paths) != {"model", "effort"}
        or "conditions" in evaluation
    ):
        raise ValueError(
            f"Declare condition_paths for model and effort in {evaluation['id']}"
        )
    result = {}
    for name, path in paths.items():
        value = _lookup(settings, path) if isinstance(path, str) else None
        if not isinstance(value, str) or not value.strip() or "${" in value:
            raise ValueError(
                f"Expected a public nonempty string at condition_paths.{name} for {evaluation['id']}"
            )
        result[name] = value
    return result


def resolve_evaluation(
    owner: Path, evaluation: dict, parameters: dict
) -> tuple[dict, dict]:
    """Return the grid evaluation and the private Crystal configuration it uses."""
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
    overrides = runtime.get("overrides", {})
    if not isinstance(overrides, dict):
        raise ValueError("Expected a Crystal Lattice override object")
    request = tool_free_overrides(overrides)
    settings = None
    if not _needs_composition(config, agent, request):
        if agent not in config.get("agents", {}):
            raise ValueError(f"Agent {agent} is not declared in {path}")
        settings = _effective_settings(config, agent, request)
        paths = evaluation.get("condition_paths")
        if isinstance(paths, dict) and any(
            isinstance(field, str) and "${" in str(_lookup(settings, field))
            for field in paths.values()
        ):
            settings = None
    if settings is None:
        config = _resolve_crystal(path, agent, request)
        settings = _effective_settings(config, agent, request)
    conditions = _conditions(evaluation, settings)
    resolved = {**runtime, "agent": agent, "crystal": str(path), "overrides": overrides}
    return {**evaluation, "runtime": resolved, "conditions": conditions}, config


def _agent_settings(crystal: dict, agent_id: str) -> dict:
    agent = crystal["agents"][agent_id]
    provider = agent.get("provider")
    defaults = (
        provider
        if isinstance(provider, dict)
        else crystal.get("providers", {}).get(provider, {})
    )
    return {**defaults, **agent, "provider": defaults.get("provider", provider)}


def _effective_settings(crystal: dict, agent: str, overrides: dict) -> dict:
    # The SDK view already includes the exact request. Overlaying it again
    # would replace partially merged objects and change the measurement key.
    if crystal.keys() == {"agents", "source_sha256"}:
        settings = crystal["agents"][agent]
    else:
        settings = {**_agent_settings(crystal, agent), **overrides}
    return {**settings, "request_options": _request_options(settings)}


def request_settings(condition: dict) -> dict:
    return _effective_settings(
        condition["crystal"], condition["agent"], condition["overrides"]
    )


def configured_route(condition: dict) -> tuple[str | None, str | None]:
    """Describe declared settings for the next request, without resolving secrets."""
    settings = request_settings(condition)
    mode = settings.get("auth_mode")
    if settings.get("provider") == "reference_openai_compatible" and settings.get(
        "api_key"
    ):
        mode = mode or "api"
    tier = settings["request_options"].get("service_tier")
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


def _measurement_data(condition: dict) -> dict:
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
    if "conditions" in condition:
        # Preserve the historical hash layout even when neither field is an override.
        meaningful["model"] = condition["conditions"]["model"]
        meaningful["reasoning_effort"] = condition["conditions"]["effort"]
    options = {
        k: v for k, v in settings["request_options"].items() if k != "service_tier"
    }
    return {
        "settings": meaningful,
        "options": options,
        "scoring": condition["scoring"],
        "scorer_sha256": condition["scorer_sha256"],
    }


def legacy_measurement_revision(condition: dict) -> str:
    return score_digest(_measurement_data(condition))


def measurement_identity(condition: dict) -> dict:
    """The grid's stable identity, separate from instruction/source provenance."""
    data = _measurement_data(condition)
    for key in ("system_message", "instructions", "developer_message"):
        data["settings"].pop(key, None)
    data.pop("scorer_sha256")
    return data


def measurement_revision(condition: dict) -> str:
    return score_digest(measurement_identity(condition))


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
        "measurement_identity": measurement_identity(condition),
        "unscored_statuses": ["invalid_format"],
        "endpoint_sha256": score_digest(endpoint) if endpoint else None,
        "scorer_source": recoverable_source(grader_path, grader_path.read_bytes()),
    }


def archived_entry(entry: dict, path: Path) -> dict:
    """Check a historical configuration independently of the current route."""
    runtime = entry["runtime"]
    condition = {
        **entry["condition"],
        "crystal": selected_crystal(read_json(path), runtime["agent"]),
    }
    # Archive checksums bind the original record shape, including its overrides.
    condition.pop("conditions", None)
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
