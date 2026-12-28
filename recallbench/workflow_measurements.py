"""Opt-in single-prompt execution and scoring for ordered evaluations."""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from .runner import json_write, read_attempts
from .workflow import Context, digest, implementation, read_json
from .workflow_evaluation import EvaluationContext
from .workflow_points import invoke_run
from .workflow_results import (
    append_measurements,
    condition_record,
    matching_rows,
    measurement_slots,
    missing_slots,
    read_scores,
    score_digest,
    scored_rows,
)
from .workflow_runtime import USAGE_FIELDS, frozen_index, score


@dataclass(frozen=True)
class PromptMeasurement:
    """Bridge one rendered prompt to the existing journal and scored export."""

    ctx: EvaluationContext
    sample: dict
    condition: dict
    grader_path: Path
    crystal_path: Path
    score_dir: Path
    measurement_revision: str
    provenance: Callable[[], dict]

    @classmethod
    def from_sample(
        cls,
        ctx: EvaluationContext,
        sample: dict,
        *,
        identity,
        provenance,
        score_stage: str = "score",
        crystal_config: dict | None = None,
    ) -> PromptMeasurement:
        config = ctx.evaluation_config
        frozen_index([sample])
        runtime = config["runtime"]
        crystal_path = ctx.path(runtime["crystal"])
        crystal = read_json(crystal_path) if crystal_config is None else crystal_config
        if runtime["agent"] not in crystal["agents"]:
            raise ValueError(f"Unknown agent: {runtime['agent']}")
        scoring = config["scoring"]
        _, source = implementation(scoring["grader"], ctx)
        if not source:
            raise ValueError("The selected grader needs a recoverable source")
        grader_path = Path(source)
        condition = condition_record(config, crystal, scoring, grader_path)
        return cls(
            ctx,
            sample,
            condition,
            grader_path,
            crystal_path,
            ctx.stage_dir(score_stage, evaluation=config["id"]),
            identity(condition),
            lambda: provenance(condition, grader_path),
        )

    @property
    def revision(self) -> str:
        return score_digest(self.condition)

    @property
    def pending(self) -> Path:
        # Distinguish separate previews using the same disposable workspace.
        destination = digest(str(self.score_dir).encode())
        return (
            self.ctx.run_dir
            / self.ctx.evaluation_config["id"]
            / destination
            / "pending.json"
        )

    @property
    def binding(self) -> dict:
        return {
            "sample": score_digest(self.sample),
            "condition": self.revision,
            "execution": self.ctx.evaluation_config["execution"],
        }

    def journal(self, batch: dict) -> Context:
        if batch["binding"] != self.binding:
            raise ValueError(
                "Pending trial has different inputs. Resume it with its original configuration."
            )
        return Context(self.ctx.config, self.pending.parent / batch["id"])

    def compatible_scores(self, *, include_superseded: bool = False) -> list[dict]:
        """Use the same measurement identity for reporting and remaining work."""
        rows = [
            row
            for row in scored_rows(
                self.score_dir,
                self.ctx.evaluation_config["id"],
                self.measurement_revision,
            )
            if row.get("input_sha256") == self.sample["input_sha256"]
            and row.get("presentation") == self.sample["presentation"]
        ]
        return matching_rows(
            rows,
            self.measurement_revision,
            {self.sample["id"]: self.sample},
            include_superseded=include_superseded,
        )

    def collect(self) -> None:
        config = self.ctx.evaluation_config
        samples = {self.sample["id"]: self.sample}
        if self.pending.exists():
            batch = read_json(self.pending)
        else:
            slots = measurement_slots(samples, config["execution"]["repeats"])
            if self.ctx.remaining:
                slots = missing_slots(slots, self.compatible_scores())
            if not slots:
                print(
                    f"{config['id']}: 0 submissions, all requested repeats scored",
                    file=sys.stderr,
                )
                return
            batch = {
                "id": uuid4().hex,
                "binding": self.binding,
                "repeats": [r for _, r in slots],
            }
            self.pending.parent.mkdir(parents=True, exist_ok=True)
            json_write(self.pending, batch)
        raw = self.journal(batch)
        raw.workspace.mkdir(exist_ok=True)
        raw.output("samples.lock", [self.sample])
        raw.output("selection", list(samples))
        condition = config["conditions"]
        selected = [
            f"{condition['model']}/{condition['effort']}/{self.sample['id']}/{r}"
            for r in batch["repeats"]
        ]
        invoke_run(raw, config, selected_jobs=selected)
        attempts = read_attempts(raw.workspace / "requests.jsonl")
        if {attempt["key"] for attempt in attempts} != set(selected):
            raise ValueError("Request journal does not cover the selected jobs")
        # The public observation links to its score by ID. Keep raw replies private.
        path = self.ctx.output_dir / "observations.json"
        observations = read_json(path) if path.exists() else []
        known = {row["id"]: row for row in observations}
        for attempt in attempts:
            if attempt["prompt"] != self.sample["prompt"]:
                raise ValueError("Submitted prompt differs from the rendered prompt")
            key = f"{batch['id']}/{config['id']}/{attempt['key']}/{attempt['attempt']}"
            usage = attempt.get("usage") or {}
            row = {
                "id": key,
                "evaluation": config["id"],
                "invocation": batch["id"],
                "sample_id": self.sample["id"],
                "presentation": self.sample["presentation"],
                "input_sha256": self.sample["input_sha256"],
                "prompt_sha256": self.sample["prompt_sha256"],
                "condition_revision": self.revision,
                "status": attempt["status"],
                "repeat": attempt["repeat"],
                "attempt": attempt["attempt"],
                "seconds": attempt.get("seconds"),
                "started_at_unix": attempt.get("started_at_unix"),
                **{name: usage.get(name) for name in USAGE_FIELDS},
            }
            if key not in known:
                observations.append(row)
            elif known[key] != row:
                raise ValueError(f"Conflicting saved observation: {key}")
        json_write(path, observations)

    def export_scores(self) -> None:
        if not self.pending.exists():
            return
        batch = read_json(self.pending)
        raw = self.journal(batch)
        config = self.ctx.evaluation_config
        if raw.input("samples.lock") != [self.sample]:
            raise ValueError("The journal inputs differ from the selected sample")
        score(raw, grader=config["scoring"]["grader"])
        rows = raw.input("scores")
        if {row["repeat"] for row in rows} != set(batch["repeats"]):
            raise ValueError("Incomplete scored batch")
        invocation = raw.input("invocation")
        additions = [
            {
                **row,
                "id": f"{batch['id']}/{config['id']}/{row['id']}",
                "invocation": batch["id"],
                "evaluation": config["id"],
                "runtime_version": invocation["runtime_version"],
                "condition_revision": self.revision,
                "measurement_revision": self.measurement_revision,
                "answer_sha256": score_digest(self.sample["answer"]),
                "presentation": self.sample["presentation"],
                "input_sha256": self.sample["input_sha256"],
            }
            for row in rows
        ]
        append_measurements(
            self.score_dir,
            read_scores(self.score_dir),
            additions,
            self.revision,
            self.provenance,
        )
        self.pending.unlink()
        if any(row["correct"] is None for row in rows):
            raise RuntimeError(
                "Unscored model attempt recorded. Inspect the private request journal before retrying."
            )
