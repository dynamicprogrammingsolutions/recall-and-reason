"""Adapter for the public Crystal Lattice SDK; no inferred model names."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Literal, Protocol

from .runner import Reply, Schedulable, SessionUsage


class _RunResult(Protocol):
    @property
    def status(self) -> str: ...
    @property
    def output_text(self) -> str: ...
    @property
    def error(self) -> object: ...
    @property
    def final_messages(self) -> Sequence[Mapping[str, object]]: ...


class _Runtime(Protocol):
    def run(
        self,
        prompt: str,
        *,
        agent_id: str,
        persistence: Literal["ephemeral"],
        timeout: float,
        overrides: dict[str, object],
    ) -> _RunResult: ...


def session_usage(messages: Sequence[Mapping[str, object]]) -> SessionUsage | None:
    # The last usage-bearing message has cumulative totals for the whole turn.
    # In this backend each fresh session has one turn; summing message totals
    # would double-charge any earlier generation in that turn.
    for message in reversed(messages):
        meta = message.get("metadata")
        if not isinstance(meta, Mapping):
            continue
        native = meta.get("anthropic_usage")
        if not isinstance(native, Mapping):
            native = {}
        usage = meta.get("usage") or native
        if not isinstance(usage, Mapping) or not usage:
            continue
        reasoning_tokens = meta.get("usage_turn_reasoning_tokens_cumulative")
        if native:
            # The Anthropic extension normalizes missing thinking detail to zero.
            # These tool-free calls have one response per fresh session.
            detail = native.get("output_tokens_details")
            reasoning_tokens = (
                detail.get("thinking_tokens") if isinstance(detail, Mapping) else None
            )
        cost = meta.get("usage_turn_cost_cumulative", meta.get("usage_total_cost"))
        estimate = Decimal(str(cost)) if type(cost) in (float, int) else None
        if estimate is not None and (
            not estimate.is_finite()
            or estimate < 0
            or (
                estimate == 0
                and usage.get("total_tokens")
                and not meta.get("usage_cost_breakdown")
            )
        ):
            estimate = None
        return SessionUsage(
            estimated_cost_usd=str(estimate) if estimate is not None else None,
            input_tokens=meta.get(
                "usage_turn_input_tokens_cumulative", usage.get("input_tokens")
            ),
            cached_input_tokens=meta.get(
                "usage_turn_cached_tokens_cumulative",
                native.get("cache_read_input_tokens"),
            ),
            cache_write_tokens=meta.get(
                "usage_turn_cache_write_tokens_cumulative",
                native.get("cache_creation_input_tokens"),
            ),
            output_tokens=meta.get(
                "usage_turn_output_tokens_cumulative", usage.get("output_tokens")
            ),
            reasoning_tokens=reasoning_tokens,
            auth_mode=meta.get("usage_effective_auth_mode"),
            service_tier=meta.get("usage_service_tier")
            or meta.get("openai_service_tier")
            or native.get("service_tier"),
        )
    return None


@dataclass(frozen=True)
class CrystalBackend:
    runtime: _Runtime
    agent_id: str
    timeout: float
    request_overrides: Mapping[str, object] | None = None
    required_auth_mode: str | None = None
    required_service_tier: str | None = None
    use_job_model: bool = True

    def __call__(self, job: Schedulable) -> Reply:
        r = self.runtime.run(
            job.prompt,
            agent_id=self.agent_id,
            persistence="ephemeral",
            timeout=self.timeout,
            overrides={
                **(self.request_overrides or {}),
                **({"model": job.model} if self.use_job_model else {}),
                "disable_all_tools": True,
                "enable_web_search": False,
            },
        )
        usage = session_usage(r.final_messages)
        if any(
            m.get("role") == "tool"
            or (
                isinstance(meta := m.get("metadata"), Mapping)
                and meta.get("has_tool_calls")
            )
            for m in r.final_messages
        ):
            return Reply(
                "unexpected_tool",
                r.output_text,
                "Tools were used; response excluded",
                usage,
            )
        if r.status == "succeeded":
            for field, expected, actual in (
                (
                    "auth mode",
                    self.required_auth_mode,
                    usage.auth_mode if usage else None,
                ),
                (
                    "service tier",
                    self.required_service_tier,
                    usage.service_tier if usage else None,
                ),
            ):
                standard_alias = (
                    field == "service tier"
                    and expected == "standard"
                    and actual == "default"
                )
                if expected is not None and actual != expected and not standard_alias:
                    return Reply(
                        "unexpected_route",
                        r.output_text,
                        f"Expected {field} {expected}; provider reported {actual or 'nothing'}",
                        usage,
                    )
        return Reply(r.status, r.output_text, str(r.error) if r.error else None, usage)


def connect(config: Path, sessions: Path):
    from agent_terminal_app import open_runtime

    return open_runtime(config_path=config, session_root=sessions)
