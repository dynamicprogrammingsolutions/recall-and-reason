"""Pure generators: render a problem and solve its stored instance locally."""

from __future__ import annotations

import hashlib
import json
from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush
from random import Random
from typing import Callable

VERSION = 1
MOD = 17
CHECKSUM = 97


@dataclass(frozen=True)
class Task:
    id: str
    family: str
    depth: int
    width: int
    seed: int
    format: str
    prompt: str
    gold: int
    metrics: dict[str, int]


def cells(values) -> str:
    return " ".join(map(str, values))


def weighted(values: list[int]) -> int:
    return sum((i + 1) * v for i, v in enumerate(values)) % CHECKSUM


def random_stream(seed: int, family: str, depth: int, width: int) -> Random:
    digest = hashlib.sha256(
        f"{VERSION}:{seed}:{family}:{depth}:{width}".encode()
    ).digest()
    return Random(int.from_bytes(digest, "big"))


def nonself_permutation(rng: Random, w: int) -> list[int]:
    order = rng.sample(range(w), w)
    return [order[(order.index(i) + 1) % w] for i in range(w)]


def affine_checksum_text(subject: str) -> str:
    return f"Return the remainder of the weighted sum of {subject} divided by {CHECKSUM}. Multiply the first value by 1, the second by 2, and so on."


def solve_registers(
    initial: list[int], wiring: list[list[int]], offsets: list[int] | None = None
) -> int:
    a = initial
    for k, links in enumerate(wiring):
        offset = 0 if offsets is None else offsets[k]
        a = [(v + a[j] * (1 + a[j] % 2) + offset) % MOD for v, j in zip(a, links)]
    return weighted(a)


def registers(
    rng: Random, d: int, w: int, fmt: str, *, vary_offsets: bool = False
) -> tuple[str, int, dict]:
    initial = [rng.randrange(MOD) for _ in range(w)]
    wiring = [nonself_permutation(rng, w) for _ in range(d)]
    offsets = [rng.randrange(MOD) for _ in range(d)] if vary_offsets else None
    if fmt == "javascript":
        declarations = (
            f"const q = {wiring};\n"
            if offsets is None
            else f"const q = {json.dumps(list(zip(offsets, wiring)))};\n"
        )
        loop = "for (const r of q)" if offsets is None else "for (const [b, r] of q)"
        increment = "" if offsets is None else " + b"
        prompt = (
            "Determine the integer this JavaScript prints. Do not execute it.\n"
            "All arithmetic is on nonnegative integers; % is the remainder operator.\n"
            "```javascript\n"
            f"let a = {initial};\n{declarations}"
            f"{loop} {{\n"
            f"  a = r.map((j, i) => (a[i] + a[j] * (1 + a[j] % 2){increment}) % {MOD});\n"
            "}\n"
            f"console.log(a.reduce((t, v, i) => t + (i + 1) * v, 0) % {CHECKSUM});\n```"
        )
    elif offsets is None:
        prompt = "\n".join(
            [
                f"Registers are numbered 0 through {w - 1}. Initial values in that order: {cells(initial)}.",
                "For each round, column i gives the source register j for destination i. Read everything from the previous round; update all registers simultaneously.",
                f"If old[j] is even, new[i] is the remainder of old[i] + old[j] divided by {MOD}. If old[j] is odd, use old[i] + 2 * old[j] instead.",
                "Round rows, first to last:",
                *(cells(row) for row in wiring),
                affine_checksum_text("the final registers in index order"),
            ]
        )
    else:
        prompt = "\n".join(
            [
                f"Registers are numbered 0 through {w - 1}. Initial values in that order: {cells(initial)}.",
                "Each round starts with an offset b, followed by one source register j for each destination i in index order. Read everything from the previous round; update all registers simultaneously.",
                f"If old[j] is even, new[i] = (old[i] + old[j] + b) modulo {MOD}. If old[j] is odd, new[i] = (old[i] + 2 * old[j] + b) modulo {MOD}.",
                "Round rows, first to last:",
                *(cells([b, *row]) for b, row in zip(offsets, wiring)),
                affine_checksum_text("the final registers in index order"),
            ]
        )
    return (
        prompt,
        solve_registers(initial, wiring, offsets),
        {"updates": d * w, "layer_width": w, "dependent_layers": d},
    )


def solve_dag(initial: list[int], gates: list[list[tuple[int, bool, int]]]) -> int:
    a = initial
    for layer in gates:
        a = [
            ((max(v, a[j]) + min(v, a[j]) % 3 if op else v + 2 * a[j]) + bias) % MOD
            for v, (j, op, bias) in zip(a, layer)
        ]
    return weighted(a)


def dependency(rng: Random, d: int, w: int, fmt: str) -> tuple[str, int, dict]:
    names = iter(rng.sample(range(100, 10000), (d + 1) * w))
    labels = [[f"N{next(names)}" for _ in range(w)] for _ in range(d + 1)]
    initial = [rng.randrange(MOD) for _ in range(w)]
    rows = [f"{n} = {v}" for n, v in zip(labels[0], initial)]
    gates = []
    for k in range(d):
        layer = [
            (j, bool(rng.randrange(2)), rng.randint(0, 4))
            for j in nonself_permutation(rng, w)
        ]
        gates.append(layer)
        for i, (j, op, bias) in enumerate(layer):
            a, b = labels[k][i], labels[k][j]
            rows.append(f'{labels[k+1][i]} = {"M" if op else "S"}({a}, {b}, {bias})')
    rng.shuffle(rows)
    prompt = "\n".join(
        [
            "These rows define values; the rows are in arbitrary order. S and M are defined below.",
            f"S(a,b,k) is (a + 2*b + k) reduced to its remainder modulo {MOD}.",
            f"M(a,b,k) is (larger of a and b) + (remainder of the smaller modulo 3) + k, then reduced modulo {MOD}.",
            *rows,
            f"Target order: {cells(labels[-1])}.",
            affine_checksum_text("the targets in the given order"),
        ]
    )
    return (
        prompt,
        solve_dag(initial, gates),
        {"gates": d * w, "layer_width": w, "dependent_layers": d},
    )


def solve_constraints(
    w: int, restrictions: list[list[tuple[int, set[tuple[int, int]]]]], limit: int = 2
) -> tuple[list[list[int]], int]:
    solutions: list[list[int]] = []
    visited = 0

    def search(path: list[int]):
        nonlocal visited
        visited += 1
        i = len(path)
        if i == len(restrictions):
            solutions.append(path)
            return
        for v in range(w):
            if all((path[j], v) in allowed for j, allowed in restrictions[i]):
                search(path + [v])
                if len(solutions) >= limit:
                    return

    search([])
    return solutions, visited


def solve_propagated_constraints(
    w: int, restrictions: list[list[tuple[int, set[tuple[int, int]]]]]
) -> tuple[list[list[int]], int]:
    """Use arc consistency and branch on the smallest remaining domain."""
    links: list[dict[int, dict[int, set[int]]]] = [{} for _ in restrictions]
    for i, incoming in enumerate(restrictions):
        for j, allowed in incoming:
            forward: dict[int, set[int]] = {}
            backward: dict[int, set[int]] = {}
            for a, b in allowed:
                forward.setdefault(a, set()).add(b)
                backward.setdefault(b, set()).add(a)
            links[j][i] = forward
            links[i][j] = backward

    solutions: list[list[int]] = []
    visited = 0

    def search(domains: list[set[int]], pending: deque[tuple[int, int]]) -> None:
        nonlocal visited
        visited += 1
        while pending:
            i, j = pending.popleft()
            link = links[i][j]
            current = {a for a in domains[i] if link.get(a, set()) & domains[j]}
            if not current:
                return
            if current != domains[i]:
                domains[i] = current
                pending.extend((k, i) for k in links[i] if k != j)
        variable = min(
            (i for i, d in enumerate(domains) if len(d) > 1),
            key=lambda i: (len(domains[i]), -len(links[i]), i),
            default=None,
        )
        if variable is None:
            solutions.append([next(iter(d)) for d in domains])
            return
        for value in sorted(domains[variable]):
            branch = domains.copy()
            branch[variable] = {value}
            search(branch, deque((k, variable) for k in links[variable]))
            if len(solutions) >= 2:
                break

    search(
        [set(range(w)) for _ in restrictions],
        deque((i, j) for i, neighbours in enumerate(links) for j in neighbours),
    )
    return solutions, visited


def constraints(rng: Random, d: int, w: int, fmt: str) -> tuple[str, int, dict]:
    planted = [rng.randrange(w) for _ in range(d)]
    restrictions: list[list[tuple[int, set[tuple[int, int]]]]] = [[] for _ in range(d)]
    for i in range(1, d):
        parents = [i - 1] + ([rng.randrange(i - 1)] if i > 1 else [])
        for j in parents:
            allowed = {
                (a, b)
                for a in range(w)
                for b in range(w)
                if rng.random() < min(0.80, 1.95 / w)
            }
            allowed.add((planted[j], planted[i]))
            restrictions[i].append((j, allowed))
    # Eliminate alternate assignments without removing any pair in the
    # planted assignment. Every slot occurs in at least one constraint.
    while True:
        solutions, visited = (
            solve_propagated_constraints(w, restrictions)
            if d > 16 or w > 12
            else solve_constraints(w, restrictions)
        )
        if len(solutions) == 1:
            break
        alternative = next(s for s in solutions if s != planted)
        removable = [
            (allowed, (alternative[j], alternative[i]))
            for i, gates in enumerate(restrictions)
            for j, allowed in gates
            if (alternative[j], alternative[i]) != (planted[j], planted[i])
        ]
        allowed, pair = rng.choice(removable)
        allowed.remove(pair)
    rows = [
        f"({j+1},{i+1}) permits: " + " ".join(f"{a}:{b}" for a, b in sorted(allowed))
        for i, gates in enumerate(restrictions)
        for j, allowed in gates
    ]
    rng.shuffle(rows)
    prompt = "\n".join(
        [
            f"Find the unique assignment to slots 1 through {d}. Each slot takes an integer from 0 through {w - 1}. Values may repeat.",
            "Each constraint names two ordered slots. The first slot value and second slot value, in that order, must be one of the listed a:b pairs. All constraints must hold.",
            *rows,
            affine_checksum_text("the slot values in slot order"),
        ]
    )
    return (
        prompt,
        weighted(solutions[0]),
        {
            "variables": d,
            "domain_size": w,
            "constraints": len(rows),
            "solver_prefixes_visited": visited,
            "solutions": 1,
        },
    )


def shortest_cost(
    graph: dict[str, list[tuple[str, int, int]]], pickups: dict[str, int]
) -> tuple[int, int]:
    queue = [(0, "START", 0)]
    seen = set()
    while queue:
        cost, room, keys = heappop(queue)
        keys |= pickups.get(room, 0)
        if (room, keys) in seen:
            continue
        seen.add((room, keys))
        if room == "GOAL":
            return cost, len(seen)
        for dest, price, requirement in graph.get(room, []):
            if keys & requirement == requirement:
                heappush(queue, (cost + price, dest, keys))
    raise ValueError("Goal is unreachable")


def planning(rng: Random, d: int, w: int, fmt: str) -> tuple[str, int, dict]:
    names = iter(rng.sample(range(100, 10000), d * w))
    levels = [
        ["START"],
        *[[f"P{next(names)}" for _ in range(w)] for _ in range(d)],
        ["GOAL"],
    ]
    key_count = min(w, 4)
    keynames = {1 << i: chr(75 + i) for i in range(key_count)}
    pickups = {
        r: rng.choice([0, 0, *keynames]) for level in levels[1:-1] for r in level
    }
    witness = [rng.choice(level) for level in levels]
    graph: dict[str, list[tuple[str, int, int]]] = {}
    held = 0
    for k, (level, next_level) in enumerate(zip(levels, levels[1:])):
        held |= pickups.get(witness[k], 0)
        for room in level:
            dests = set(rng.sample(next_level, min(len(next_level), 3)))
            if room == witness[k]:
                dests.add(witness[k + 1])
            for dest in sorted(dests):
                requirement = rng.choice([0, 0, *keynames]) if k else 0
                if (
                    room == witness[k]
                    and dest == witness[k + 1]
                    and not held & requirement
                ):
                    requirement = 0
                graph.setdefault(room, []).append(
                    (dest, rng.randint(1, 9), requirement)
                )
    gold, visited = shortest_cost(graph, pickups)
    rows = [
        f'{a} -> {b}: {price} ({keynames.get(req, "no key")})'
        for a, doors in graph.items()
        for b, price, req in doors
    ]
    rng.shuffle(rows)
    prompt = "\n".join(
        [
            "Start at START with no keys. What is the minimum total cost to reach GOAL?",
            "Only the listed directed moves are legal. Each move has a cost and may require a key. Keys are gained on entering a room for free, kept forever, and not consumed by moves.",
            "Rooms giving a key: "
            + (
                ", ".join(
                    f"{room} gives {keynames[k]}" for room, k in pickups.items() if k
                )
                or "none"
            )
            + ".",
            *rows,
        ]
    )
    return (
        prompt,
        gold,
        {
            "moves_in_any_route": d + 1,
            "rooms": d * w + 2,
            "doors": len(rows),
            "key_types": key_count,
            "solver_states_visited": visited,
        },
    )


def evaluate_rules(
    initial: list[int], layers: list[list[tuple[int, int, int, int]]]
) -> list[int]:
    state = initial
    for rules in layers:
        outcome = []
        for source, offset, permit, block in rules:
            value = (state[source] + offset) % 3
            if state[permit] == 1 and state[block] != 2:
                value = 2
            outcome.append(value)
        state = outcome
    return state


def rulebook(rng: Random, d: int, w: int, fmt: str) -> tuple[str, int, dict]:
    initial = [rng.randrange(3) for _ in range(w)]
    layers = [
        [
            (i, rng.randrange(3), j, rng.randrange(w))
            for i, j in enumerate(nonself_permutation(rng, w))
        ]
        for _ in range(d)
    ]
    rows = [
        f"Layer {s+1} slot {i}: {a} {offset} {b} {c}"
        for s, rules in enumerate(layers)
        for i, (a, offset, b, c) in enumerate(rules)
    ]
    prompt = "\n".join(
        [
            f"Each layer contains slots numbered 0 through {w - 1}. Layer 0 values in index order: {cells(initial)}.",
            "Evaluate layers in order. All rules in a layer read only the immediately preceding layer. Each line gives base slot, offset, permit slot, blocker slot.",
            "A slot defaults to (previous value of the base slot + offset) modulo 3. If the permit slot previously held 1, override the default with 2, except when the blocker slot previously held 2; then keep the default.",
            *rows,
            affine_checksum_text("the last layer’s slots in index order"),
        ]
    )
    return (
        prompt,
        weighted(evaluate_rules(initial, layers)),
        {"rules": d * w, "slots_per_layer": w, "precedence_layers": d},
    )


GENERATORS: dict[str, Callable] = {
    "registers": registers,
    "dependency": dependency,
    "constraints": constraints,
    "planning": planning,
    "rulebook": rulebook,
}


def generate(
    family: str,
    depth: int,
    width: int,
    seed: int,
    format: str = "text",
    *,
    variant: str = "standard",
) -> Task:
    min_width = 1 if family in {"registers", "dependency"} else 2
    max_depth, max_width = {
        "registers": (512, 64),
        "dependency": (384, 64),
        "constraints": (112, 24),
        "planning": (100, 64),
        "rulebook": (1024, 80),
    }.get(family, (30, 12))
    if (
        family not in GENERATORS
        or not 2 <= depth <= max_depth
        or not min_width <= width <= max_width
        or (family in {"dependency", "planning"} and (depth + 1) * width > 9800)
    ):
        raise ValueError(
            f"Unsupported family or shape; maximum depth {max_depth}, width {max_width}, subject to total grid limits"
        )
    if format not in ("text", "javascript") or (
        format == "javascript" and family != "registers"
    ):
        raise ValueError("JavaScript rendering is available for registers only")
    if variant == "round_offsets" and family == "registers":
        rng = random_stream(seed, f"{family}:{variant}", depth, width)
        prompt, gold, metrics = registers(rng, depth, width, format, vary_offsets=True)
    elif variant == "standard":
        rng = random_stream(seed, family, depth, width)
        prompt, gold, metrics = GENERATORS[family](rng, depth, width, format)
    else:
        raise ValueError(f"Unknown variant {variant!r} for {family}")
    identity = [VERSION, family, depth, width, seed, format]
    if variant != "standard":
        identity.append(variant)
    id = hashlib.sha256(json.dumps(identity).encode()).hexdigest()[:16]
    return Task(
        id,
        family,
        depth,
        width,
        seed,
        format,
        prompt + "\nReturn only the requested integer or UNKNOWN.",
        gold,
        metrics,
    )
