"""Provider route checks keep wrong-tier responses available for cost accounting."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from gridbench.sweep import GridJob
from recallbench.crystal import CrystalBackend


class BenchmarkRouteTests(unittest.TestCase):
    class Runtime:
        def __init__(self, request):
            self.run = request

    def test_standard_accepts_reported_default_but_not_flex_or_missing(self):
        for tier, expected in (
            ("default", "succeeded"),
            ("standard", "succeeded"),
            ("flex", "unexpected_route"),
            (None, "unexpected_route"),
        ):
            with self.subTest(tier=tier):
                request = Mock(
                    return_value=SimpleNamespace(
                        status="succeeded",
                        output_text="1,2",
                        error=None,
                        final_messages=[
                            {
                                "role": "assistant",
                                "metadata": {
                                    "usage": {"input_tokens": 20},
                                    "usage_effective_auth_mode": "api",
                                    "usage_service_tier": tier,
                                },
                            }
                        ],
                    )
                )
                backend = CrystalBackend(
                    self.Runtime(request),
                    "api-standard-reason",
                    900,
                    required_auth_mode="api",
                    required_service_tier="standard",
                )
                verdict = backend(GridJob("sample", "prompt", "model", "xhigh", 1))
                self.assertEqual(verdict.status, expected)

    def test_unexpected_tier_is_not_scored_but_keeps_usage(self):
        request = Mock(
            return_value=SimpleNamespace(
                status="succeeded",
                output_text="1,2",
                error=None,
                final_messages=[
                    {
                        "role": "assistant",
                        "metadata": {
                            "usage": {"input_tokens": 20, "output_tokens": 12},
                            "usage_effective_auth_mode": "api",
                            "openai_service_tier": "standard",
                            "usage_turn_cost_cumulative": 0.0004,
                        },
                    }
                ],
            )
        )
        backend = CrystalBackend(
            self.Runtime(request),
            "api-flex-reason",
            900,
            {"reasoning_effort": "xhigh", "enable_web_search": True},
            required_auth_mode="api",
            required_service_tier="flex",
        )
        verdict = backend(GridJob("sample", "prompt", "model", "xhigh", 1))
        self.assertEqual(verdict.status, "unexpected_route")
        assert verdict.usage is not None
        self.assertEqual(verdict.usage.estimated_cost_usd, "0.0004")
        passed = request.call_args.kwargs
        self.assertTrue(passed["overrides"]["disable_all_tools"])
        self.assertFalse(passed["overrides"]["enable_web_search"])
        self.assertEqual(passed["overrides"]["reasoning_effort"], "xhigh")

    def test_already_failed_requests_retain_provider_error(self):
        request = Mock(
            return_value=SimpleNamespace(
                status="failed",
                output_text="",
                error="tier unsupported",
                final_messages=[],
            )
        )
        backend = CrystalBackend(
            self.Runtime(request),
            "api-flex-reason",
            900,
            required_service_tier="flex",
        )
        verdict = backend(GridJob("sample", "prompt", "model", "xhigh", 1))
        self.assertEqual(
            (verdict.status, verdict.error), ("failed", "tier unsupported")
        )
        self.assertIsNone(verdict.usage)
