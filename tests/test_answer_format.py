"""Output validity and request wording stay separate from puzzle correctness."""

import json
import shutil
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_workflow_measurements import valid_wrong_answer

from gridbench.answer_format import (
    configured_templates,
    render_request,
    validate_templates,
)
from gridbench.sweep import grade
from gridbench.workflow_report import summary
from recallbench.runner import run_jobs
from recallbench.workflow import digest
from recallbench.workflow_execute import execute_plan
from recallbench.workflow_plan import inspect_plan
from recallbench.workflow_results import scored_rows

ROOT = Path(__file__).resolve().parents[1]
STUDY = (
    ROOT / "benchmarks/arithmetic/shuffled-javascript/experiments/answer-format-pilot"
)
HISTORICAL = STUDY.parent / "historical-cutoff"


class AnswerFormatTests(unittest.TestCase):
    def test_invalid_is_unscored_without_extracting_a_number_list(self):
        for text in ("Answer: 1,2", "1", "1,2,3", "", "UNKNOWN", "I cannot solve this"):
            self.assertEqual(grade(text, [1, 2]), (None, "invalid_format"))
        self.assertEqual(grade("1,2", [1, 2]), (True, "answered"))
        self.assertEqual(grade("1,3", [1, 2]), (False, "answered"))
        counts = summary(
            [
                {
                    "correct": value,
                    "status": status,
                    "reasoning_tokens": None,
                    "estimated_cost_usd": None,
                }
                for value, status in [
                    (True, "answered"),
                    (False, "answered"),
                    (False, "invalid_format"),
                ]
            ]
        )
        self.assertEqual(
            (counts["correct"], counts["scored"], counts["invalid_format"]), (1, 2, 1)
        )

    def test_full_config_text_changes_only_instructions_and_supplies_count(self):
        samples = json.loads(
            (HISTORICAL / "generation/extended/samples.lock.json").read_text()
        )
        entries = json.loads((STUDY / "plans/luna.json").read_text())["evaluations"]
        for entry in entries.values():
            options = entry["stages"][0]["options"]
            for sample in samples:
                request = render_request(sample, **options)
                self.assertEqual(
                    request["prompt"].partition("\n\n")[2],
                    sample["prompt"].partition("\n\n")[2],
                )
                system = request["overrides"]["system_message"]
                self.assertEqual(
                    system,
                    options["system_message"].replace(
                        "{expected_count}", str(len(sample["answer"]))
                    ),
                )

    def test_optional_messages_preserve_crystal_or_canonical_defaults(self):
        sample = {"prompt": "canonical prompt", "answer": [1, 2]}
        self.assertEqual(
            render_request(sample), {"prompt": "canonical prompt", "overrides": {}}
        )
        self.assertEqual(
            render_request(sample, system_message="Return {expected_count} integers."),
            {
                "prompt": "canonical prompt",
                "overrides": {"system_message": "Return 2 integers."},
            },
        )
        self.assertEqual(
            render_request(sample, user_message="Question: {prompt}"),
            {"prompt": "Question: canonical prompt", "overrides": {}},
        )
        literal = render_request(
            sample, system_message="Literal {{program}}, count {expected_count}"
        )
        self.assertEqual(
            literal["overrides"]["system_message"], "Literal {program}, count 2"
        )
        with self.assertRaisesRegex(ValueError, "Unknown grid evaluation options"):
            configured_templates(
                {
                    "stages": [
                        {
                            "id": "evaluate",
                            "use": "gridbench.panel:evaluate",
                            "options": {"wording": "system-format"},
                        }
                    ]
                }
            )
        for templates in (
            {"system_message": "{answer}"},
            {"user_message": ""},
            {"system_message": 1},
        ):
            with self.assertRaises(ValueError):
                validate_templates(templates)

    def test_pilot_templates_reproduce_saved_actual_messages(self):
        samples = {
            s["id"]: s
            for s in json.loads(
                (STUDY / "generation/frozen/samples.lock.json").read_text()
            )
        }
        for plan in (STUDY / "plans").glob("*.json"):
            for key, entry in json.loads(plan.read_text())["evaluations"].items():
                templates = entry["stages"][0]["options"]
                rows = json.loads(
                    (STUDY / "evaluations" / key / "results/scores.json").read_text()
                )
                for row in rows:
                    request = render_request(samples[row["sample_id"]], **templates)
                    self.assertEqual(
                        digest(request["prompt"].encode()), row["request_prompt_sha256"]
                    )
                    self.assertEqual(
                        digest(request["overrides"]["system_message"].encode()),
                        row["request_system_sha256"],
                    )

    def test_shared_defaults_use_the_complete_best_answer_instruction(self):
        expected = (
            "If uncertain, still provide your best numeric answer in that format."
        )
        for name in ("gpt.json", "glm.json", "anthropic.json"):
            evaluation = json.loads((HISTORICAL / "evaluations" / name).read_text())
            system = evaluation["stages"][0]["options"]["system_message"]
            self.assertTrue(system.endswith(expected), name)
            self.assertIn("{expected_count}", system)

    def test_instruction_edits_do_not_change_measurement_identity(self):
        from gridbench.identity import measurement_revision
        from gridbench.panel import _resolve_panel
        from recallbench.workflow_plan import resolve_plan

        e = _resolve_panel(
            resolve_plan(HISTORICAL / "plans/combined.json"),
            evaluation_ids=["gpt-6-luna-medium"],
            discover_results=False,
        )["evaluations"]["gpt-6-luna-medium"]
        condition = e["condition"]
        changed = {
            **condition,
            "overrides": {
                **condition["overrides"],
                "system_message": "Return exactly N integers.",
            },
            "scorer_sha256": "a different source revision",
        }
        self.assertEqual(measurement_revision(condition), measurement_revision(changed))
        changed["overrides"]["temperature"] = 0.7
        self.assertNotEqual(
            measurement_revision(condition), measurement_revision(changed)
        )

    def test_historical_catalog_preserves_valid_answers_and_reclassifies_invalid(self):
        info = inspect_plan(HISTORICAL / "plans/combined.json")
        entry = info["evaluations"]["claude-opus-5-6-medium"]
        rows = scored_rows(
            Path(entry["results_dir"]), entry["id"], entry["measurement_revision"]
        )
        self.assertTrue(rows)
        self.assertTrue(
            all(r["correct"] is None for r in rows if r["status"] == "invalid_format")
        )
        self.assertTrue(any(r["correct"] is True for r in rows))

    def test_full_templates_preserve_custom_skip_handler(self):
        key = "gpt-6-sol-medium"
        sent = []

        def answer(prompt, *, overrides, **kw):
            sent.append(prompt)
            count = valid_wrong_answer(prompt).count(",") + 1
            self.assertIn(
                f"exactly {count} comma-separated integers", overrides["system_message"]
            )
            self.assertNotIn("Return only", prompt.splitlines()[0])
            return SimpleNamespace(
                status="succeeded",
                output_text=valid_wrong_answer(prompt),
                error=None,
                final_messages=[],
            )

        with TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            experiment = folder / "custom-skips"
            shutil.copytree(
                STUDY.parent / "structure-pilot",
                experiment,
                ignore=shutil.ignore_patterns(
                    "runs", "report", ".plugin_cache", "__pycache__"
                ),
            )
            plan = experiment / "plans/manual-skips.json"
            config = experiment / "evaluations" / key / "evaluation.json"
            evaluation = json.loads(config.read_text())
            evaluation["stages"][0]["options"] = json.loads(
                (HISTORICAL / "evaluations/gpt.json").read_text()
            )["stages"][0]["options"]
            config.write_text(json.dumps(evaluation))
            before = inspect_plan(
                plan, evaluation_ids=[key], results_dir=folder / "results"
            )["evaluations"][key]
            self.assertGreater(before["skipped_measurements"], 0)
            with (
                patch(
                    "recallbench.workflow_runtime.connect",
                    return_value=nullcontext(SimpleNamespace(run=answer)),
                ),
                patch("recallbench.runner.RequestStartLimiter.wait"),
            ):
                execute_plan(
                    plan,
                    evaluation_ids=[key],
                    workspace=folder / "runs",
                    results_dir=folder / "results",
                    remaining=True,
                )
                execute_plan(
                    plan,
                    evaluation_ids=[key],
                    workspace=folder / "runs",
                    results_dir=folder / "results",
                    remaining=True,
                )
            self.assertEqual(len(sent), before["target_measurements"])
            samples = json.loads(
                (experiment / "generation/freeze/samples.lock.json").read_text()
            )
            omitted = {
                s["prompt"].partition("\n\n")[2]
                for s in samples
                if s["id"] in before["point_results"]
            }
            self.assertTrue(
                all(prompt.partition("\n\n")[2] not in omitted for prompt in sent)
            )
            after = inspect_plan(
                plan, evaluation_ids=[key], results_dir=folder / "results"
            )["evaluations"][key]
            self.assertEqual(after["point_results"], before["point_results"])
            self.assertEqual(after["missing_measurements"], [])

    def copy_pilot(self, folder):
        pilot = folder / "pilot"
        shutil.copytree(
            STUDY,
            pilot,
            ignore=shutil.ignore_patterns("runs", "results", "report", ".plugin_cache"),
        )
        config = pilot / "evaluations/gpt.json"
        data = json.loads(config.read_text())
        data["runtime"]["crystal"] = str(HISTORICAL / "crystal.json")
        config.write_text(json.dumps(data))
        return pilot

    def test_interrupted_template_change_retains_original_request_evidence(self):
        key = "gpt-6-luna-system-format"
        sent = []

        def answer(prompt, *, overrides, **kw):
            sent.append(overrides["system_message"])
            return SimpleNamespace(
                status="succeeded",
                output_text=valid_wrong_answer(prompt),
                error=None,
                final_messages=[],
            )

        def interrupt(jobs, *args, **kw):
            run_jobs(jobs[:2], *args, **kw)
            raise InterruptedError

        with TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            pilot = self.copy_pilot(folder)
            plan = pilot / "plans/luna.json"
            kwargs = dict(
                evaluation_ids=[key],
                workspace=folder / "runs",
                results_dir=folder / "results",
                remaining=True,
            )
            with (
                patch(
                    "recallbench.workflow_runtime.connect",
                    return_value=nullcontext(SimpleNamespace(run=answer)),
                ),
                patch("recallbench.runner.RequestStartLimiter.wait"),
            ):
                with (
                    patch(
                        "recallbench.workflow_runtime.run_jobs", side_effect=interrupt
                    ),
                    self.assertRaises(InterruptedError),
                ):
                    execute_plan(plan, **kwargs)
                data = json.loads(plan.read_text())
                data["evaluations"][key]["stages"][0]["options"]["system_message"] += (
                    " Keep one line."
                )
                plan.write_text(json.dumps(data))
                execute_plan(plan, **kwargs)
                execute_plan(plan, **kwargs)
            self.assertEqual(len(sent), 16)
            self.assertTrue(
                all(not text.endswith("Keep one line.") for text in sent[:2])
            )
            self.assertTrue(all(text.endswith("Keep one line.") for text in sent[2:]))
            rows = json.loads((folder / "results/scores.json").read_text())
            self.assertEqual(len({r["measurement_revision"] for r in rows}), 1)
            self.assertEqual(len({r["condition_revision"] for r in rows}), 2)
            self.assertEqual(len({r["invocation"] for r in rows}), 2)
            self.assertTrue(all(r["request_system_sha256"] for r in rows))

    def test_local_execution_records_actual_requests_and_resumes_valid_slots(self):
        sent = []

        def answer(prompt, *, overrides, **kw):
            sent.append((prompt, overrides["system_message"]))
            return SimpleNamespace(
                status="succeeded",
                output_text=valid_wrong_answer(prompt),
                error=None,
                final_messages=[],
            )

        with TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            pilot = self.copy_pilot(folder)
            with (
                patch(
                    "recallbench.workflow_runtime.connect",
                    return_value=nullcontext(SimpleNamespace(run=answer)),
                ),
                patch("recallbench.runner.RequestStartLimiter.wait"),
            ):
                execute_plan(
                    pilot / "plans/luna.json",
                    evaluation_ids=["gpt-6-luna-system-format"],
                    workspace=folder / "runs",
                    results_dir=folder / "results",
                )
            self.assertEqual(len(sent), 16)
            config = pilot / "plans/luna.json"
            data = json.loads(config.read_text())
            data["evaluations"]["gpt-6-luna-system-format"]["stages"][0]["options"][
                "system_message"
            ] += " Return one line."
            config.write_text(json.dumps(data))
            with patch(
                "recallbench.workflow_runtime.connect",
                side_effect=AssertionError("Wording change discarded valid coverage"),
            ):
                execute_plan(
                    config,
                    evaluation_ids=["gpt-6-luna-system-format"],
                    workspace=folder / "runs",
                    results_dir=folder / "results",
                    remaining=True,
                )
            rows = json.loads((folder / "results/scores.json").read_text())
            self.assertTrue(
                all(
                    r.get("request_prompt_sha256") and r.get("request_system_sha256")
                    for r in rows
                )
            )
            hashes = {
                (digest(prompt.encode()), digest(system.encode()))
                for prompt, system in sent
            }
            self.assertTrue(
                all(
                    (r["request_prompt_sha256"], r["request_system_sha256"]) in hashes
                    for r in rows
                )
            )
