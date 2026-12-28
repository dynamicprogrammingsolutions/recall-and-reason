"""Check the panel's provider settings without loading any real credentials."""

import json
import os
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

STUDY = (
    Path(__file__).resolve().parents[1]
    / "benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff"
)


class PanelCredentialTests(unittest.TestCase):
    def test_api_providers_reference_keys_and_use_coding_endpoint(self):
        providers = json.loads((STUDY / "crystal.json").read_bytes())["providers"]
        for name in ("openai-flex", "openai-standard"):
            with self.subTest(provider=name):
                self.assertEqual(
                    providers[name].get("api_key"), "${env:OPENAI_API_KEY}"
                )
        self.assertNotIn("api_key", providers["codex"])
        zai = json.loads((STUDY / "crystal-zai.json").read_bytes())["providers"]["zai"]
        self.assertEqual(zai["api_key"], "${env:ZAI_API_KEY}")
        self.assertEqual(zai["base_url"], "https://api.z.ai/api/coding/paas/v4")

    @unittest.skipUnless(
        find_spec("agent_terminal_app"), "requires Crystal Lattice SDK"
    )
    def test_sdk_resolves_dotenv_and_respects_exported_keys(self):
        from agent_app.config import build_agent_config, load_resolved_config
        from agent_terminal_app.runtime_environment import (
            collect_additional_dotenv_values,
        )

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            home = root / "home"
            (home / ".crystal").mkdir(parents=True)
            (home / ".crystal/.env").write_text(
                "OPENAI_API_KEY=example-openai\nZAI_API_KEY=example-zai\nANTHROPIC_API_KEY=example-anthropic\n"
            )
            (root / ".env").touch()
            for filename, agent, key, expected in (
                ("crystal.json", "api-flex-reason", "OPENAI_API_KEY", "example-openai"),
                (
                    "crystal.json",
                    "api-standard-reason",
                    "OPENAI_API_KEY",
                    "example-openai",
                ),
                ("crystal-zai.json", "glm-zai", "ZAI_API_KEY", "example-zai"),
                (
                    "crystal-anthropic.json",
                    "claude-api",
                    "ANTHROPIC_API_KEY",
                    "example-anthropic",
                ),
            ):
                config = root / filename
                config.write_bytes((STUDY / filename).read_bytes())
                with (
                    self.subTest(agent=agent),
                    patch.dict(
                        os.environ,
                        {"HOME": str(home), "USERPROFILE": str(home)},
                        clear=True,
                    ),
                ):

                    def resolved_key():
                        dotenv = collect_additional_dotenv_values(
                            config, working_directory=root
                        )
                        resolved, errors, _ = load_resolved_config(
                            config, config_env=dotenv
                        )
                        self.assertFalse(errors)
                        return build_agent_config(resolved, agent).get("api_key")

                    self.assertEqual(resolved_key(), expected)
                    self.assertNotIn(key, os.environ)
                    os.environ[key] = "explicit-key"
                    self.assertEqual(resolved_key(), "explicit-key")
