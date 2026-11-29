import tempfile
import unittest
from pathlib import Path
from threading import Lock
from unittest.mock import patch

from recallbench.benchmark import Question
from recallbench.runner import (
    Reply,
    RequestStartLimiter,
    make_jobs,
    read_attempts,
    run_jobs,
)


class RateLimitTests(unittest.TestCase):
    def test_one_start_per_second_and_no_catch_up_burst(self):
        now = 10.0

        def advance(delay: float) -> None:
            nonlocal now
            now += delay

        limiter = RequestStartLimiter(60, clock=lambda: now, sleep=advance)
        limiter.wait()
        self.assertEqual(now, 10)
        limiter.wait()
        self.assertEqual(now, 11)
        advance(10)
        limiter.wait()
        self.assertEqual(now, 21)
        limiter.wait()
        self.assertEqual(now, 22)

    def test_scheduler_attempts_share_the_same_limiter_and_log_config(self):
        question = Question("A", "What is the key?", ("A",), "test", "test")
        jobs = make_jobs([question], ["first", "second"], 1, 1)
        attempts: dict[str, int] = {}
        guard = Lock()
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("recallbench.runner.RequestStartLimiter") as cls,
            patch("recallbench.runner.time.sleep"),
        ):
            log = Path(tmp) / "requests.jsonl"

            def call(job):
                with guard:
                    attempts[job.model] = attempts.get(job.model, 0) + 1
                    fail = job.model == "first" and attempts[job.model] == 1
                return Reply("failed", "") if fail else Reply("succeeded", "A: A")

            completed = run_jobs(
                jobs, call, log, concurrency=2, attempts=2, requests_per_minute=60
            )
            cls.assert_called_once_with(60)
            self.assertEqual(cls.return_value.wait.call_count, 3)
            self.assertEqual(len(completed), 2)
            recorded = read_attempts(log)
            self.assertEqual(len(recorded), 3)
            self.assertTrue(all(row["requests_per_minute"] == 60 for row in recorded))
            self.assertTrue(all(row["started_at_unix"] > 0 for row in recorded))
