"""Trace structured arithmetic independently of text layout and model runs."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from heapq import heappop, heappush
from statistics import mean
from typing import Mapping

from .loop_render import Program


@dataclass(frozen=True)
class OperandValue:
    formula: str
    value: int
    step: int | None = None
    origin: str = "given"


@dataclass(frozen=True)
class Operation:
    step: int
    formula: str
    operator: str
    operands: tuple[OperandValue, OperandValue]
    result: int
    open_formulas: tuple[str, ...]
    dependency_depth: int


@dataclass(frozen=True)
class TraceStep:
    operation: Operation
    logical_row: int | None
    open_formula_lines: tuple[int, ...]
    source_span: int
    retrieved_steps: tuple[int, ...]
    solution_span: int
    open_solution_steps: tuple[int, ...]
    wrong_residues: int
    consequential_wrong_residues: int

    def measurements(self) -> dict[str, int]:
        return {
            "open_formulas": len(self.operation.open_formulas),
            "source_span": self.source_span,
            "retrieved_results": len(self.retrieved_steps),
            "retrieval_distance": sum(
                self.operation.step - step for step in self.retrieved_steps
            ),
            "solution_span": self.solution_span,
            "open_solution_steps": len(self.open_solution_steps),
        }


@dataclass(frozen=True)
class Trace:
    outputs: tuple[int, ...]
    steps: tuple[TraceStep, ...]
    summary: dict


def _apply(operator: str, a: int, b: int, modulus: int) -> int:
    if operator == "F":
        return (a + b) % modulus
    if operator == "G":
        return (a * b) % modulus
    raise ValueError(f"Unsupported arithmetic operator: {operator}")


def _operations(program: Program) -> tuple[list[Operation], list[OperandValue]]:
    """Visit the expression DAG in the same operand order as its nested calls."""
    by_id = {d.id: d for d in program.definitions}
    if len(by_id) != len(program.definitions):
        raise ValueError("Duplicate formula IDs")
    ops: list[Operation] = []
    resolved: dict[str, OperandValue] = {}
    frames: list[str] = []
    opened: set[str] = set()
    operands: list[OperandValue] = []
    actions = [("resolve", name, 0) for name in reversed(program.outputs)]
    while actions:
        action, name, index = actions.pop()
        d = by_id[name]
        if action == "resolve":
            if name in resolved:
                operands.append(resolved[name])
            elif d.constant is not None:
                resolved[name] = OperandValue(name, d.constant)
                operands.append(resolved[name])
            else:
                if name in opened:
                    raise ValueError(f"Cyclic formula dependency: {name}")
                if not d.functions or len(d.arguments) != len(d.functions) + 1:
                    raise ValueError(f"Invalid formula arity: {name}")
                opened.add(name)
                frames.append(name)
                actions.append(("finish", name, 0))
                for i in reversed(range(len(d.functions))):
                    actions.extend(
                        (("apply", name, i), ("resolve", d.arguments[i + 1], 0))
                    )
                actions.append(("resolve", d.arguments[0], 0))
        elif action == "apply":
            b, a = operands.pop(), operands.pop()
            operator = d.functions[index]
            result = _apply(operator, a.value, b.value, program.modulus)
            depth = 1 + max(
                ops[v.step - 1].dependency_depth if v.step else 0 for v in (a, b)
            )
            step = len(ops) + 1
            ops.append(
                Operation(step, name, operator, (a, b), result, tuple(frames), depth)
            )
            operands.append(OperandValue(name, result, step, "intermediate"))
        else:
            val = operands.pop()
            resolved[name] = OperandValue(name, val.value, val.step, "named")
            operands.append(resolved[name])
            frames.pop()
            opened.remove(name)
    return ops, operands


def _parents(operation: Operation) -> tuple[int, ...]:
    return tuple(
        dict.fromkeys(v.step for v in operation.operands if v.step is not None)
    )


def _consequential(
    ops: list[Operation], outputs: list[OperandValue], modulus: int
) -> list[int]:
    """Replay a fault's changed descendants in topological step order."""
    roots = {v.step for v in outputs if v.step is not None}
    children: dict[int, list[int]] = defaultdict(list)
    for op in ops:
        for parent in _parents(op):
            children[parent].append(op.step)
    counts = []
    for origin in ops:
        if origin.step in roots:
            counts.append(modulus - 1)
            continue
        hits = 0
        for value in range(modulus):
            if value == origin.result:
                continue
            agenda = children[origin.step][:]  # already in increasing order
            queued = set(agenda)
            changed = {origin.step: value}
            while agenda:
                child = heappop(agenda)
                op = ops[child - 1]
                a, b = (
                    changed.get(v.step, v.value) if v.step is not None else v.value
                    for v in op.operands
                )
                new = _apply(op.operator, a, b, modulus)
                if new == op.result:
                    continue
                if child in roots:
                    hits += 1
                    break
                changed[child] = new
                for dependent in children[child]:
                    if dependent not in queued:
                        heappush(agenda, dependent)
                        queued.add(dependent)
        counts.append(hits)
    return counts


def _stats(steps: list[TraceStep]) -> dict:
    values: dict[str, list[int]] = {
        key: []
        for key in (
            "open_formulas",
            "source_span",
            "retrieved_results",
            "retrieval_distance",
            "solution_span",
            "open_solution_steps",
        )
    }
    for step in steps:
        for key, val in step.measurements().items():
            values[key].append(val)
    return {
        key: {
            "sum": sum(series),
            "mean": mean(series) if series else None,
            "peak": max(series, default=None),
        }
        for key, series in values.items()
    }


def _error_profile(steps: list[TraceStep]) -> dict[str, int]:
    return {
        "traced": len(steps),
        "fully_masked": sum(s.consequential_wrong_residues == 0 for s in steps),
        "partly_masked": sum(
            0 < s.consequential_wrong_residues < s.wrong_residues for s in steps
        ),
        "always_consequential": sum(
            s.consequential_wrong_residues == s.wrong_residues for s in steps
        ),
    }


def _work_estimates(program: Program, ops: list[Operation]) -> dict:
    """Unweighted action counts derived from the two observed solve strategies."""
    definitions = {definition.id: definition for definition in program.definitions}
    listed = {
        definition.id for definition in program.definitions if definition.functions
    }
    traced = {operation.formula for operation in ops}

    def references(formulas: set[str]) -> tuple[int, int, int]:
        operand_reads = constant_reads = computed_reads = 0
        for name in formulas:
            definition = definitions[name]
            operand_reads += len(definition.arguments)
            for argument in definition.arguments:
                if definitions[argument].functions:
                    computed_reads += 1
                else:
                    constant_reads += 1
        return operand_reads, constant_reads, computed_reads

    listed_reads, listed_constants, listed_computed = references(listed)
    traced_reads, traced_constants, traced_computed = references(traced)
    use_counts = Counter(
        argument
        for name in traced
        for argument in definitions[name].arguments
        if argument in traced
    )
    cache_retrievals = sum(max(0, uses - 1) for uses in use_counts.values())
    continuation_resumes = traced_computed - cache_retrievals
    output_writes = len(program.outputs)

    ordered = {
        "formula_evaluations": len(listed),
        "dependency_expansions": 0,
        "binary_operations": sum(len(definitions[name].functions) for name in listed),
        "operand_reads": listed_reads,
        "constant_reads": listed_constants,
        "computed_result_reads": listed_computed,
        "result_bindings": len(listed),
        "cache_retrievals": listed_computed,
        "continuation_resumes": 0,
        "output_writes": output_writes,
    }
    shuffled = {
        "formula_evaluations": len(traced),
        "dependency_expansions": len(traced),
        "binary_operations": len(ops),
        "operand_reads": traced_reads,
        "constant_reads": traced_constants,
        "computed_result_reads": traced_computed,
        "result_bindings": len(traced),
        "cache_retrievals": cache_retrievals,
        "continuation_resumes": continuation_resumes,
        "output_writes": output_writes,
    }
    # constant_reads and computed_result_reads partition operand_reads and are
    # diagnostic, so they do not enter the unweighted totals a second time.
    included = (
        "formula_evaluations",
        "dependency_expansions",
        "binary_operations",
        "operand_reads",
        "result_bindings",
        "cache_retrievals",
        "continuation_resumes",
        "output_writes",
    )
    ordered["estimated_total_work"] = sum(ordered[key] for key in included)
    shuffled["estimated_total_work"] = sum(shuffled[key] for key in included)
    return {
        "listed_formula_count": len(listed),
        "traced_formula_count": len(traced),
        "listed_operand_reads": listed_reads,
        "traced_operand_reads": traced_reads,
        "listed_constant_reads": listed_constants,
        "traced_constant_reads": traced_constants,
        "listed_computed_result_reads": listed_computed,
        "traced_computed_result_reads": traced_computed,
        "ordered_work": ordered,
        "shuffled_work": shuffled,
    }


def analyze_trace(
    program: Program,
    source_lines: Mapping[str, int],
    *,
    logical_rows: Mapping[str, int] | None = None,
) -> Trace:
    if program.modulus < 2 or not program.outputs:
        raise ValueError("Trace requires modulus >= 2 and at least one output")
    if any(source_lines.get(d.id, 0) < 1 for d in program.definitions):
        raise ValueError("Every definition requires a positive source line")
    ops, outputs = _operations(program)
    pending = Counter(parent for op in ops for parent in _parents(op))
    live: dict[int, None] = {}
    steps = []
    for op, consequential in zip(
        ops, _consequential(ops, outputs, program.modulus), strict=True
    ):
        lines = tuple(source_lines[name] for name in op.open_formulas)
        reads = _parents(op)
        steps.append(
            TraceStep(
                op,
                logical_rows.get(op.formula) if logical_rows else None,
                lines,
                max(lines) - min(lines),
                reads,
                op.step - min(reads) + 1 if reads else 0,
                tuple(live),
                program.modulus - 1,
                consequential,
            )
        )
        for step in reads:
            pending[step] -= 1
            if pending[step] == 0:
                del live[step]
        if pending[op.step]:
            live[op.step] = None
    sensitive = [s for s in steps if s.consequential_wrong_residues]
    listed = sum(len(d.functions) for d in program.definitions)
    by_row: dict[int, list[TraceStep]] = defaultdict(list)
    for step in steps:
        if step.logical_row is not None:
            by_row[step.logical_row].append(step)
    row_sizes: Counter[int] = Counter()
    if logical_rows is not None:
        for d in program.definitions:
            if d.functions and d.id in logical_rows:
                row_sizes[logical_rows[d.id]] += len(d.functions)
    work = _work_estimates(program, ops)
    summary = {
        "listed": listed,
        "not_traced": listed - len(steps),
        "sensitive": len(sensitive),
        "traced_fraction_of_listed": len(steps) / listed if listed else None,
        "sensitive_fraction_of_listed": len(sensitive) / listed if listed else None,
        "sensitive_fraction_of_traced": (
            len(sensitive) / len(steps) if steps else None
        ),
        **_error_profile(steps),
        "dependency_depth": max((op.dependency_depth for op in ops), default=0),
        "cumulative_retrieval_distance": sum(
            step.measurements()["retrieval_distance"] for step in steps
        ),
        "sensitive_cumulative_retrieval_distance": sum(
            step.measurements()["retrieval_distance"] for step in sensitive
        ),
        **work,
        "all_trace_stats": _stats(steps),
        "sensitive_trace_stats": _stats(sensitive),
        "rows": {
            r: {
                "listed": count,
                "not_traced": count - len(by_row[r]),
                **_error_profile(by_row[r]),
            }
            for r, count in sorted(row_sizes.items())
        },
    }
    return Trace(tuple(v.value for v in outputs), tuple(steps), summary)
