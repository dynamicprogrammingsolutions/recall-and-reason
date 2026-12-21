"""Configuration references and file identities shared by benchmark workflows."""

import re
from pathlib import Path

from .workflow import digest, read_json


def identifier(value, label):
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_.-]*", value
    ):
        raise ValueError(f"Invalid {label}: {value!r}")
    return value


class Documents:
    def __init__(self):
        self.files = {}

    def file(self, owner: Path, reference: str) -> Path:
        if not isinstance(reference, str) or not reference:
            raise ValueError(f"Expected a file reference in {owner}")
        path = (owner.parent / reference).resolve()
        if not path.is_file():
            raise ValueError(f"Missing referenced file: {path}")
        self.files[str(path)] = digest(path.read_bytes())
        return path

    def document(self, path: Path, kind: str) -> dict:
        path = self.file(path, path.name)
        data = read_json(path)
        if not isinstance(data, dict) or (data.get("version"), data.get("kind")) != (
            1,
            kind,
        ):
            raise ValueError(f"Expected a version 1 {kind} in {path}")
        identifier(data.get("id"), f"{kind} ID")
        return data

    def plan_and_experiment(self, plan_path: Path):
        plan = self.document(plan_path, "evaluation-plan")
        experiment_path = self.file(plan_path, plan["experiment"])
        return plan, experiment_path, self.document(experiment_path, "experiment")
