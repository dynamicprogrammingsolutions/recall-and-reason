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

    def workflows(self, owner: Path, references: dict) -> dict:
        if not isinstance(references, dict):
            raise ValueError(f"Expected workflow references in {owner}")
        resolved = {}
        for name, reference in references.items():
            path = self.file(owner, reference)
            workflow = read_json(path)
            if workflow.get("version") != 1 or not isinstance(
                workflow.get("stages"), dict
            ):
                raise ValueError(f"Invalid stage workflow: {path}")
            for declaration in workflow["stages"].values():
                if not isinstance(declaration, dict) or set(declaration) - {
                    "use",
                    "options",
                }:
                    raise ValueError(f"Invalid stage declaration: {path}")
                if not isinstance(declaration.get("options", {}), dict):
                    raise ValueError(f"Invalid stage options: {path}")
                implementation = declaration.get("use")
                if implementation is not None:
                    module, separator, function = implementation.rpartition(":")
                    if not separator or not function.isidentifier():
                        raise ValueError(f"Invalid stage implementation: {path}")
                    if module.endswith(".py"):
                        self.file(path, module)
            resolved[name] = {"config": str(path), "stages": workflow["stages"]}
        return resolved

    def plan_and_experiment(self, plan_path: Path):
        plan = self.document(plan_path, "evaluation-plan")
        experiment_path = self.file(plan_path, plan["experiment"])
        return plan, experiment_path, self.document(experiment_path, "experiment")
