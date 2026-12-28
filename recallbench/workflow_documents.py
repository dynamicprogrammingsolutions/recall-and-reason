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


def compose_settings(defaults: dict, overrides: dict) -> dict:
    """Merge nested settings. Lists (including ordered stages) are indivisible."""
    result = {**defaults}
    for key, value in overrides.items():
        previous = defaults.get(key)
        result[key] = (
            compose_settings(previous, value)
            if isinstance(previous, dict) and isinstance(value, dict)
            else value
        )
    return result


class Documents:
    def __init__(self):
        self.files = {}
        self.protected: set[Path] = set()

    def protect(self, path: Path) -> None:
        """Reserve an input or evidence path even when its contents are optional."""
        self.protected.add(path.resolve())

    def file(self, owner: Path, reference: object) -> Path:
        if not isinstance(reference, str) or not reference:
            raise ValueError(f"Expected a file reference in {owner}")
        path = (owner.parent / reference).resolve()
        if not path.is_file():
            raise ValueError(f"Missing referenced file: {path}")
        self.protected.add(path)
        self.files[str(path)] = digest(path.read_bytes())
        return path

    def _read(self, path: Path, kind: str) -> dict:
        data = read_json(path)
        if not isinstance(data, dict) or (data.get("version"), data.get("kind")) != (
            1,
            kind,
        ):
            raise ValueError(f"Expected a version 1 {kind} in {path}")
        return data

    def document(self, path: Path, kind: str) -> dict:
        data = self._read(self.file(path, path.name), kind)
        identifier(data.get("id"), f"{kind} ID")
        return data

    def evaluation(self, plan: Path, key: str, entry: str | dict) -> tuple[Path, dict]:
        """Bind a plan entry to a definition while keeping its file as the path base."""
        inline = isinstance(entry, dict)
        path = self.file(plan, entry.get("evaluation") if inline else entry)
        definition = self._read(path, "evaluation")
        if not inline or "id" in definition:
            if identifier(definition.get("id"), "evaluation ID") != key:
                raise ValueError(f"Evaluation entry and document IDs differ: {key}")
        if inline:
            for field, expected in (
                ("id", key),
                ("version", 1),
                ("kind", "evaluation"),
            ):
                if field in entry and entry[field] != expected:
                    raise ValueError(f"Conflicting evaluation {field} for {key}")
            settings = {
                k: v
                for k, v in entry.items()
                if k not in {"evaluation", "run", "id", "kind", "version"}
            }
            definition = compose_settings(definition, settings)
        if (
            not isinstance(definition.get("title"), str)
            or not definition["title"].strip()
        ):
            raise ValueError(f"Missing evaluation title: {key}")
        return path, {**definition, "id": key}

    def plan_and_experiment(self, plan_path: Path):
        plan = self.document(plan_path, "evaluation-plan")
        experiment_path = self.file(plan_path, plan["experiment"])
        return plan, experiment_path, self.document(experiment_path, "experiment")
