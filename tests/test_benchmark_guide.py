"""Run the contributor guide's actual example as an independent local benchmark."""

import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

GUIDE = Path(__file__).resolve().parents[1] / "docs/development/creating-benchmarks.md"


class BenchmarkGuideTests(unittest.TestCase):
    def test_create_extend_and_regrade_outside_git(self):
        guide = GUIDE.read_text(encoding="utf-8")
        documents = {
            name: json.loads(text)
            for name, text in re.findall(
                r"\*\*`([\w-]+\.json)`\*\*\n\n```json\n(.*?)\n```", guide, re.S
            )
        }
        handlers = re.findall(r"```python\n(.*?)\n```", guide, re.S)
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()

            def save(name):
                (root / name).write_text(json.dumps(documents[name]), encoding="utf-8")

            def cli(command, *args, error=None):
                run = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "recallbench.workflow",
                        command,
                        "--plan",
                        "plan.json",
                        *args,
                    ],
                    cwd=root,
                    capture_output=True,
                    text=True,
                )
                if error is not None:
                    self.assertNotEqual(run.returncode, 0)
                    self.assertIn(error, run.stderr)
                else:
                    self.assertEqual(run.returncode, 0, run.stderr)

            for name in (
                "experiment.json",
                "generation.json",
                "plan.json",
                "exact.json",
            ):
                save(name)
            (root / "labels.py").write_text(handlers[0], encoding="utf-8")
            cli("inspect")
            cli("prepare")
            cli("execute", "--evaluation", "exact", "--remaining")
            cli("report", "--stage", "evaluations/exact/grade", "--report", "accuracy")
            grade = root / "evaluations/exact/results/grade"
            self.assertIn(
                "1/3 correct labels", (grade / "reports/accuracy/report.md").read_text()
            )
            original = (grade / "grades.json").read_bytes()
            folded = json.loads((root / "exact.json").read_text())
            folded.update(id="folded", title="Case-insensitive match")
            folded["stages"][0]["options"]["ignore_case"] = True
            documents["folded.json"] = folded
            documents["plan.json"]["evaluations"]["folded"] = "folded.json"
            documents["plan.json"]["comparison"] = "comparison.json"
            for name in ("folded.json", "plan.json", "comparison.json"):
                save(name)
            with (root / "labels.py").open("a", encoding="utf-8") as file:
                file.write("\n\n" + handlers[1])
            summary = ("report", "--report", "summary", "--output", "preview")
            report = root / "preview/comparisons/graders/reports/summary/report.md"
            cli("execute", "--remaining")
            cli(*summary)
            self.assertEqual((grade / "grades.json").read_bytes(), original)
            self.assertIn("Exact match scored 1/3", report.read_text())
            self.assertIn("Case-insensitive match scored 2/3", report.read_text())
            self.assertFalse(
                (root / "evaluations/folded/results/grade/reports").exists()
            )
            documents["comparison.json"]["reports"][0]["options"]["order"].reverse()
            save("comparison.json")
            cli(*summary)
            self.assertLess(
                report.read_text().index("Case-insensitive"),
                report.read_text().index("Exact match"),
            )
            documents["generation.json"]["cases"][2]["expected"] = "Milan"
            save("generation.json")
            cli(*summary, error="Stale grades")
            cli("execute", "--remaining")
            cli(*summary)
            self.assertIn("Exact match scored 2/3", report.read_text())
            self.assertIn("Case-insensitive match scored 3/3", report.read_text())
