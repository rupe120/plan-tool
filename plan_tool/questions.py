"""Read-only reader for ``QUESTIONS.md``: finds sections by exact structure.

A near-miss is reported as malformed, never guessed at. No write path, no model
call, and ``BACKLOG.md`` is never read. Fences are masked with
``review.fenced_spans`` (the repo's one fence scanner).
"""

from __future__ import annotations

import datetime
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from plan_tool.review import fenced_spans

CHECK_NAMES = ("audit-rounds", "findings-by-severity", "step-count")

_HEADING_RE = re.compile(r"^## Q(\d+) — (\S.*)$")
_NEAR_MISS_RE = re.compile(r"^## Q\d")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_STATUS_PROMOTED_RE = re.compile(r"^promoted to #\d+$")
_BACKLOG_RE = re.compile(r"^(#\d+|none)$")
_LABELS = ("Status:", "Revisit:", "Check:", "Backlog:")


@dataclass(frozen=True)
class Question:
    id: str
    heading_line: int
    status: str
    revisit: Optional[datetime.date]
    check_name: Optional[str]
    check_since: Optional[datetime.date]
    backlog: Optional[str]


@dataclass(frozen=True)
class Malformed:
    id: Optional[str]
    line: int
    reason: str


@dataclass(frozen=True)
class ParsedQuestions:
    questions: tuple[Question, ...]
    malformed: tuple[Malformed, ...]


def _parse_date(value: str) -> Optional[datetime.date]:
    if not _DATE_RE.match(value):
        return None
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        return None


def _unfenced_lines(text: str) -> list[tuple[int, str]]:
    """Return ``(line_number, trimmed_line)`` for every line outside a fence."""
    spans = fenced_spans(text)
    lines: list[tuple[int, str]] = []
    offset = 0
    for number, raw in enumerate(text.splitlines(keepends=True), start=1):
        start = offset
        offset += len(raw)
        if any(lo <= start < hi for lo, hi in spans):
            continue
        lines.append((number, raw.rstrip()))
    return lines


def _build_section(
    qid: str, heading_line: int, body: list[tuple[int, str]]
) -> tuple[Optional[Question], list[Malformed]]:
    problems: list[Malformed] = []
    values: dict[str, str] = {}
    line_of: dict[str, int] = {}

    def bad(line: int, reason: str) -> None:
        problems.append(Malformed(qid, line, reason))

    for number, line in body:
        for label in _LABELS:
            if not line.startswith(label):
                continue
            if label in values:
                bad(number, f"repeated label {label}")
            else:
                values[label] = line[len(label):].strip()
                line_of[label] = number
            break

    status = values.get("Status:")
    if status is None:
        bad(heading_line, "no Status: line")
    elif status not in ("open", "answered") and not _STATUS_PROMOTED_RE.match(status):
        bad(line_of["Status:"], f"unparseable Status: {status!r}")

    revisit: Optional[datetime.date] = None
    if "Revisit:" in values:
        revisit = _parse_date(values["Revisit:"])
        if revisit is None:
            bad(line_of["Revisit:"], f"Revisit: is not a YYYY-MM-DD date: {values['Revisit:']!r}")
    if ("Revisit:" in values) != ("Check:" in values):
        bad(heading_line, "Revisit: and Check: must appear together")

    check_name: Optional[str] = None
    check_since: Optional[datetime.date] = None
    if "Check:" in values:
        check_line = line_of["Check:"]
        parts = values["Check:"].split()
        if parts == ["none"]:
            check_name = "none"
        elif parts and parts[0] in CHECK_NAMES:
            check_name = parts[0]
            if len(parts) == 3 and parts[1] == "since":
                check_since = _parse_date(parts[2])
                if check_since is None:
                    bad(check_line, f"Check: since is not a YYYY-MM-DD date: {parts[2]!r}")
            elif len(parts) != 1:
                bad(check_line, f"unparseable Check: {values['Check:']!r}")
        else:
            bad(check_line, f"unknown Check: {values['Check:']!r}")

    backlog = values.get("Backlog:")
    if backlog is not None and not _BACKLOG_RE.match(backlog):
        bad(line_of["Backlog:"], f"Backlog: must be #<N> or none: {backlog!r}")

    if problems or status is None:
        return None, problems
    return Question(qid, heading_line, status, revisit, check_name, check_since, backlog), []


def parse_questions(text: str) -> ParsedQuestions:
    """Parse ``QUESTIONS.md`` text into well-formed questions and malformed reports."""
    questions: list[Question] = []
    malformed: list[Malformed] = []
    seen_ids: set[str] = set()

    current: Optional[tuple[str, int]] = None
    body: list[tuple[int, str]] = []

    def close() -> None:
        nonlocal current, body
        if current is None:
            return
        qid, heading_line = current
        if qid in seen_ids:
            malformed.append(Malformed(qid, heading_line, "repeated question id"))
        else:
            seen_ids.add(qid)
            question, problems = _build_section(qid, heading_line, body)
            if question is not None:
                questions.append(question)
            malformed.extend(problems)
        current, body = None, []

    for number, line in _unfenced_lines(text):
        if line.startswith("## "):
            close()
            match = _HEADING_RE.match(line)
            if match:
                current = (f"Q{match.group(1)}", number)
            elif _NEAR_MISS_RE.match(line):
                malformed.append(
                    Malformed(None, number, f"heading is not exactly '## Q<N> — <question>': {line!r}")
                )
        elif current is not None:
            body.append((number, line))
    close()
    return ParsedQuestions(tuple(questions), tuple(malformed))


def read_questions(path: Path) -> ParsedQuestions:
    """Read and parse only the given path."""
    return parse_questions(path.read_text(encoding="utf-8"))


def due_questions(parsed: ParsedQuestions, today: datetime.date) -> list[Question]:
    """Open questions whose ``Revisit:`` date is today or earlier; untracked ones never are."""
    return [
        q
        for q in parsed.questions
        if q.status == "open" and q.revisit is not None and q.revisit <= today
    ]
