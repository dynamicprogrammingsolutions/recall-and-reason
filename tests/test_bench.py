import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from recallbench.benchmark import (
    Question,
    correct,
    make_prompt,
    parse_answers,
    select_questions,
)
from recallbench.crystal import CrystalBackend, session_usage
from recallbench.runner import (
    Reply,
    SessionUsage,
    export_costs,
    export_scores,
    make_jobs,
    read_attempts,
    run_jobs,
    score_jobs,
)


def question(id, answer="Key", kind="text"):
    return Question(
        id, f"What is the answer to {id}?", (answer,), "example", "test", kind
    )


class BenchmarkTests(unittest.TestCase):
    def test_request_overrides_preserve_model_and_tool_gating(self):
        captured = {}

        def run(prompt, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(
                status="succeeded", output_text="A: Key", error=None, final_messages=[]
            )

        job = make_jobs([question("A")], ["test-model"], 1, 1)[0]
        backend = CrystalBackend(
            SimpleNamespace(run=run),
            "test-agent",
            60,
            {
                "request_options__reasoning_effort": "max",
                "model": "not-the-selected-model",
                "disable_all_tools": False,
                "enable_web_search": True,
            },
        )
        self.assertEqual(backend(job).status, "succeeded")
        self.assertEqual(captured["agent_id"], "test-agent")
        self.assertEqual(captured["persistence"], "ephemeral")
        self.assertEqual(
            captured["overrides"],
            {
                "request_options__reasoning_effort": "max",
                "model": "test-model",
                "disable_all_tools": True,
                "enable_web_search": False,
            },
        )

    def test_short_answers(self):
        self.assertTrue(correct(question("A", "25.7", "number"), "**25.70 BLEU;**"))
        self.assertTrue(correct(question("A", "2", "number"), "Rank 2"))
        self.assertTrue(correct(question("A", "7.93%", "number"), "7.93%;"))
        self.assertFalse(correct(question("A", "7.93%", "number"), "7.93 or 7.94"))
        self.assertTrue(
            correct(question("A", "80.0 exact match", "number"), "80.0 exact match;")
        )
        self.assertFalse(
            correct(question("A", "80.0 exact match", "number"), "8.00 exact match;")
        )
        self.assertTrue(correct(question("A", "François"), "Francois;"))
        self.assertFalse(correct(question("A", "François"), "François or Pierre"))
        self.assertTrue(
            correct(question("A", "256, 512, 512", "sequence"), "[256, 512, 512];")
        )
        self.assertFalse(
            correct(question("A", "256, 512, 512", "sequence"), "512, 256, 512")
        )

    def test_parser_and_prompt(self):
        self.assertEqual(
            parse_answers("- **A:** One\nB: Two\nB: Three\nC: UNKNOWN"),
            {"A": "One", "B": None, "C": "UNKNOWN"},
        )
        prompt = make_prompt([question("A", "secret-answer")])
        self.assertIn("A: What is the answer to A?", prompt)
        self.assertNotIn("secret-answer", prompt)

    def test_screen(self):
        items = [question(x) for x in "ABCD"]
        counts = {"A": (3, 3), "B": (0, 0), "C": (1, 3), "D": (0, 1)}
        scores = [
            {"question_id": k, "model": m, "repeat": i, "correct": i <= n}
            for k, ns in counts.items()
            for m, n in zip(("base", "strong"), ns)
            for i in range(1, 4)
        ]
        result = select_questions(
            items,
            scores,
            filter_model="base",
            challenge_model="strong",
            repeats=3,
            count=2,
            min_challenges=1,
        )
        self.assertEqual([q.id for q in result], ["B", "C"])
        with self.assertRaisesRegex(ValueError, "Incomplete screen"):
            select_questions(
                items,
                scores[:-1],
                filter_model="base",
                challenge_model="strong",
                repeats=3,
                count=2,
                min_challenges=1,
            )

    def test_matrix_resume_and_missing_runs(self):
        jobs = make_jobs([question("A"), question("B")], ["example"], 3, 2)
        self.assertEqual(len({j.prompt for j in jobs}), 1)
        with tempfile.TemporaryDirectory() as path:
            out = Path(path)
            log = out / "journal.jsonl"

            def backend(job):
                return (
                    Reply("succeeded", "A: Key\nB: wrong")
                    if job.repeat != 2
                    else Reply("timeout", "")
                )

            done = run_jobs(jobs, backend, log, concurrency=2, attempts=1)
            partial = export_scores(out, score_jobs(jobs, done))["example"]
            self.assertEqual(
                (partial["correct"], partial["scored"], partial["total_expected"]),
                (2, 4, 6),
            )

            def resume(job):
                self.assertEqual(job.repeat, 2)
                return Reply("succeeded", "A: Key\nB: UNKNOWN")

            done = run_jobs(jobs, resume, log, concurrency=2, attempts=1)
            final = export_scores(out, score_jobs(jobs, done))["example"]
            self.assertEqual(
                final["questions_by_number_correct"], {"0": 1, "1": 0, "2": 0, "3": 1}
            )

    def test_anthropic_reported_usage_preserves_unknown_reasoning(self):
        for details, count in [
            ({}, None),
            ({"thinking_tokens": 0}, 0),
            ({"thinking_tokens": 15}, 15),
        ]:
            raw = {
                "input_tokens": 30,
                "output_tokens": 20,
                "output_tokens_details": details,
            }
            usage = session_usage(
                [
                    {
                        "metadata": {
                            "anthropic_usage": raw,
                            "usage_turn_reasoning_tokens_cumulative": 0,
                        }
                    }
                ]
            )
            self.assertEqual(
                (usage.input_tokens, usage.output_tokens, usage.reasoning_tokens),
                (30, 20, count),
            )

    def test_session_usage_uses_latest_cumulative_cost(self):
        messages = [
            {
                "metadata": {
                    "usage": {"total_tokens": 2},
                    "usage_turn_cost_cumulative": 0.01,
                }
            },
            {
                "metadata": {
                    "usage": {"total_tokens": 10},
                    "usage_turn_cost_cumulative": 0.03,
                    "usage_turn_output_tokens_cumulative": 8,
                    "usage_turn_reasoning_tokens_cumulative": 5,
                }
            },
            {"metadata": {}},
        ]
        usage = session_usage(messages)
        self.assertEqual(usage.estimated_cost_usd, "0.03")
        self.assertEqual((usage.output_tokens, usage.reasoning_tokens), (8, 5))
        self.assertIsNone(session_usage([]))
        no_price = session_usage(
            [
                {
                    "metadata": {
                        "usage": {"total_tokens": 10},
                        "usage_turn_cost_cumulative": 0.0,
                    }
                }
            ]
        )
        self.assertIsNone(no_price.estimated_cost_usd)

    def test_costs_separate_completed_sessions_from_all_attempts(self):
        jobs = make_jobs([question("A")], ["priced", "unpriced"], 1, 1)
        with tempfile.TemporaryDirectory() as path:
            out = Path(path)
            log = out / "requests.jsonl"

            def backend(job):
                usage = (
                    SessionUsage(estimated_cost_usd="0.02", output_tokens=42)
                    if job.model == "priced"
                    else None
                )
                return Reply("succeeded", "A: Key", usage=usage)

            run_jobs(jobs, backend, log, concurrency=2, attempts=1)
            attempts = read_attempts(log)
            failed = {
                "key": jobs[0].key,
                "model": "priced",
                "status": "cancelled",
                "usage": {"estimated_cost_usd": "0.01"},
            }
            report = export_costs(out, jobs, [failed, *attempts])
            self.assertEqual(
                report["priced"]["completed_sessions_estimated_usd"], "0.0200000000"
            )
            self.assertEqual(
                report["priced"]["all_attempts_estimated_usd"], "0.0300000000"
            )
            self.assertEqual(report["priced"]["sessions_completed"], 1)
            self.assertEqual(report["priced"]["output_tokens"], 42)
            self.assertEqual(report["unpriced"]["completed_sessions_with_estimate"], 0)
            self.assertIsNone(report["unpriced"]["completed_sessions_estimated_usd"])


if __name__ == "__main__":
    unittest.main()
