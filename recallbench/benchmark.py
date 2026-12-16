"""Prompt, manifest, and scoring logic, independent of Crystal Lattice."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, replace
from decimal import Decimal
from typing import Iterable

ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
ROW = re.compile(r"^\s*(?:[-*] +)?\**([A-Za-z][\w-]*)\**\s*:\s*\**\s*(.*)$")
NUM = r"[-+−]?(?:\d+(?:\.\d+)?|\.\d+)"


@dataclass(frozen=True)
class Question:
    id: str
    prompt: str
    answers: tuple[str, ...]
    group: str
    source: str
    kind: str = "text"

    @classmethod
    def load(cls, row: dict) -> Question:
        q = cls(
            row["id"],
            row["prompt"],
            tuple(row["answers"]),
            row["group"],
            row["source"],
            row.get("kind", "text"),
        )
        if (
            not ID.fullmatch(q.id)
            or len(q.prompt.splitlines()) != 1
            or not q.prompt.strip()
        ):
            raise ValueError(f"Invalid question ID or prompt: {q.id!r}")
        if (
            q.kind not in {"text", "number", "sequence"}
            or isinstance(row["answers"], str)
            or not q.answers
            or any(not a.strip() for a in q.answers)
        ):
            raise ValueError(f"Invalid answer key: {q.id}")
        return q


def apply_aliases(
    questions: list[Question], aliases: dict[str, list[str]]
) -> list[Question]:
    """Extend reviewed answer keys without changing the model-facing text."""
    if set(aliases) - {q.id for q in questions}:
        raise ValueError("Answer key addition has an unknown question ID")
    if any(
        not isinstance(v, list) or not all(isinstance(a, str) and a.strip() for a in v)
        for v in aliases.values()
    ):
        raise ValueError("Expected a list of non-empty aliases for each question")
    return [
        replace(q, answers=q.answers + tuple(aliases.get(q.id, []))) for q in questions
    ]


def _answer_text(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).strip().strip('`*_"“” ;').strip()
    return " ".join(value.casefold().split())


def normalize(value: str, kind: str):
    value = _answer_text(value)
    if kind == "number":
        value = value.replace("−", "-")
        value = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", value)
        match = re.fullmatch(
            rf"(?:rank\s+)?({NUM})\s*(?:%|percent|BLEU(?: points)?|million)?\.?",
            value,
            re.IGNORECASE,
        )
        return Decimal(match[1]) if match else None
    if kind == "sequence":
        if not re.fullmatch(rf"[\[(]?\s*{NUM}(?:[ ,;→/]+{NUM})*\s*[\])]?\.?", value):
            return None
        return tuple(Decimal(x.replace("−", "-")) for x in re.findall(NUM, value))
    value = unicodedata.normalize("NFKD", value).casefold()
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[\W_]+", "", value) or None


def correct(question: Question, answer: str | None) -> bool:
    if answer is None:
        return False
    normalized = normalize(answer, question.kind)
    # A manifest can explicitly allow a display format not covered by the
    # numeric parser, without generally accepting arbitrary extra text.
    return any(
        (normalized is not None and normalized == normalize(key, question.kind))
        or _answer_text(answer) == _answer_text(key)
        for key in question.answers
    )


def make_prompt(questions: Iterable[Question]) -> str:
    lines = [
        "Give one line per question in the form ID: short answer; write UNKNOWN if you cannot answer."
    ]
    return "\n".join(lines + [f"{q.id}: {q.prompt}" for q in questions])


def parse_answers(response: str) -> dict[str, str | None]:
    answers: dict[str, str | None] = {}
    for line in response.splitlines():
        match = ROW.fullmatch(line)
        if match:
            key, value = match.groups()
            answers[key] = value.strip() if key not in answers else None
    return answers


def select_questions(
    questions: list[Question],
    rows: list[dict],
    *,
    filter_model: str,
    challenge_model: str,
    repeats: int,
    count: int,
    min_challenges: int,
) -> list[Question]:
    """Select filter misses, reserving some slots for persistent challenge misses."""
    if not 0 <= min_challenges <= count or count < 1 or repeats < 1:
        raise ValueError(
            "Expected positive count/repeats and 0 <= min_challenges <= count"
        )
    by_key = {(r["question_id"], r["model"], r["repeat"]): r["correct"] for r in rows}

    def hits(q: Question, model: str) -> int:
        values = [by_key.get((q.id, model, i)) for i in range(1, repeats + 1)]
        if any(not isinstance(v, bool) for v in values):
            raise ValueError(f"Incomplete screen on {q.id} for {model}")
        return sum(values)

    counts = {
        q.id: (hits(q, filter_model), hits(q, challenge_model)) for q in questions
    }
    usable = [q for q in questions if counts[q.id][0] < repeats]
    hard = [q for q in usable if counts[q.id][1] < repeats]
    if len(usable) < count or len(hard) < min_challenges:
        raise ValueError(
            f"Found {len(usable)} eligible questions and {len(hard)} challenge misses; need {count} and {min_challenges}"
        )

    def choose(
        candidates: list[Question], n: int, selected: list[Question], challenge: bool
    ) -> list[Question]:
        chosen: list[Question] = []
        for _ in range(n):

            def rank(q: Question):
                filter_hits, challenge_hits = counts[q.id]
                in_group = sum(x.group == q.group for x in selected + chosen)
                return (
                    challenge_hits if challenge else -challenge_hits,
                    in_group,
                    filter_hits,
                    q.id,
                )

            best = min((q for q in candidates if q not in chosen), key=rank)
            chosen.append(best)
        return chosen

    selected = choose(hard, min_challenges, [], True)
    selected += choose(
        [q for q in usable if q not in selected],
        count - min_challenges,
        selected,
        False,
    )
    return sorted(selected, key=lambda q: q.id)
