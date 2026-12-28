"""Run benchmark stages selected by a versioned JSON configuration."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.util
import json
import platform
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .runner import json_write

BUILTINS = {
    "run": "recallbench.workflow_runtime:execute",
    "score": "recallbench.workflow_runtime:score",
    "import": "recallbench.workflow_import:collect",
    "publish": "recallbench.workflow_runtime:publish",
}
STAGES = (
    "generate",
    "render",
    "select",
    "run",
    "score",
    "import",
    "analyze",
    "report",
    "publish",
)


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf8"))


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


@dataclass(frozen=True)
class Context:
    config: Path
    workspace: Path
    # A resumed invocation retains its source revision across unrelated edits.
    source_sha256: str | None = field(default=None, kw_only=True)

    def path(self, value: str) -> Path:
        return (self.config.parent / value).resolve()

    def input(self, name: str):
        return read_json(self.workspace / f"{name}.json")

    def output(self, name: str, data) -> None:
        json_write(self.workspace / f"{name}.json", data)


def implementation(
    reference: str, context: Context
) -> tuple[Callable[..., Any], str | None]:
    module_name, separator, name = reference.rpartition(":")
    if not separator or not name.isidentifier():
        raise ValueError(f"Expected module or Python file and callable: {reference}")
    if module_name.endswith(".py"):
        path = context.path(module_name)
        spec = importlib.util.spec_from_file_location(
            f"_benchmark_stage_{digest(str(path).encode())}", path
        )
        if spec is None or spec.loader is None:
            raise ValueError(f"Cannot load stage: {path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    else:
        module = importlib.import_module(module_name)
    function = getattr(module, name)
    if not callable(function):
        raise ValueError(f"Not a callable stage: {reference}")
    return function, getattr(module, "__file__", None)


def run_stage(config: Path, workspace: Path, stage: str, *, from_runs=()):
    context = Context(config.resolve(), workspace.resolve())
    return dispatch_stage(context, stage, from_runs=from_runs)


def dispatch_stage(context: Context, stage: str, *, from_runs=()):
    plan = read_json(context.config)
    if plan.get("version") != 1 or set(plan) - {"version", "stages"}:
        raise ValueError("Expected a version 1 workflow with stage declarations")
    declaration = plan["stages"][stage]
    if not isinstance(declaration, dict) or set(declaration) - {"use", "options"}:
        raise ValueError(f"Invalid {stage} stage declaration")
    options = declaration.get("options", {})
    if from_runs:
        if stage != "import" or "use" in declaration:
            raise ValueError("--from-run requires the standard import stage")
        options = {**options, "from_runs": [*options.get("from_runs", []), *from_runs]}
    reference = declaration.get("use", BUILTINS.get(stage))
    if not isinstance(reference, str) or not isinstance(options, dict):
        raise ValueError(f"Expected implementation and options for {stage}")
    function, source = implementation(reference, context)
    context.workspace.mkdir(parents=True, exist_ok=True)
    result = function(context, **options)
    context.output(
        f"stage-{stage}",
        {
            "implementation": reference,
            "options": options,
            "config_sha256": digest(context.config.read_bytes()),
            "implementation_sha256": digest(Path(source).read_bytes())
            if source
            else None,
            "python": platform.python_version(),
        },
    )
    return result


def main() -> None:
    operation = sys.argv[1:2]
    if operation == ["merge"]:
        from .workflow_merge import merge_main

        merge_main(sys.argv[2:])
        return
    if operation == ["prepare"]:
        from .workflow_generation import generation_main

        generation_main(sys.argv[2:])
        return
    if sys.argv[1:2] == ["execute"]:
        from .workflow_execute import execute_main

        execute_main(sys.argv[2:])
        return
    if sys.argv[1:2] == ["report"] and any(
        arg.split("=", 1)[0] == "--plan" for arg in sys.argv[2:]
    ):
        from .workflow_report import report_main

        report_main(sys.argv[2:])
        return
    if sys.argv[1:2] == ["inspect"]:
        from .workflow_plan import inspect_main

        inspect_main(sys.argv[2:])
        return
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Ordered preparation: benchmark-workflow prepare --plan PLAN. Inspect its stages with benchmark-workflow inspect --plan PLAN.",
    )
    parser.add_argument(
        "stage", choices=(*STAGES, "inspect", "execute", "prepare", "merge")
    )
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument(
        "--from-run", action="append", default=[], help="Scored run directory to import"
    )
    args = parser.parse_args()
    result = run_stage(args.config, args.workspace, args.stage, from_runs=args.from_run)
    if result is not None:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
