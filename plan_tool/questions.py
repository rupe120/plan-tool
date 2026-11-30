"""Read-only reader for ``QUESTIONS.md``: finds sections by exact structure.

A near-miss is reported as malformed, never guessed at. No write path, no model
call, and ``BACKLOG.md`` is never read. Fences are masked with
``review.fenced_spans`` (the repo's one fence scanner).
"""

from __future__ import annotations

import datetime
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from plan_tool.completeness_report import (
    COMPLETENESS_SIDECAR_SUFFIX,
    is_reusable_audit_sidecar,
    saved_audit_revision_count,
)
from plan_tool.locator import load_manifest_plan_paths, slug_from_filename
from plan_tool.scope_fence import _fenced_code_spans
from plan_tool.review_persistence import (
    ReviewLoadError,
    SavedReview,
    list_saved_reviews,
    load_review,
)

CHECK_NAMES = ("audit-rounds", "findings-by-severity", "step-count")

_HEADING_RE = re.compile(r"^## Q(\d+) — (\S.*)$")
# Near-miss: wrong case or spacing at level 2 (`## q3`, `##  Q3`, `## Q 3`), or a level-3
# line in the exact question shape (`### Q3 — ...`). `### Q1 follow-up` is a note heading.
_NEAR_MISS_RE = re.compile(r"^(##\s*[Qq]\s*\d|###\s*[Qq]\d+\s*[—-])")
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
    text: str = ""


@dataclass(frozen=True)
class Malformed:
    id: Optional[str]
    line: int
    reason: str


@dataclass(frozen=True)
class ParsedQuestions:
    questions: tuple[Question, ...]
    malformed: tuple[Malformed, ...]


def parse_date(value: str) -> Optional[datetime.date]:
    if not _DATE_RE.match(value):
        return None
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        return None


def _unfenced_lines(text: str, spans: tuple[tuple[int, int], ...]) -> list[tuple[int, str]]:
    """Return ``(line_number, trimmed_line)`` for every line outside a fence span."""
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
    qid: str, heading_line: int, body: list[tuple[int, str]], text: str = ""
) -> tuple[Optional[Question], list[Malformed]]:
    problems: list[Malformed] = []
    values: dict[str, str] = {}
    line_of: dict[str, int] = {}

    def bad(line: int, reason: str) -> None:
        problems.append(Malformed(qid, line, reason))

    for number, line in body:
        if line.startswith("###"):
            break  # labels live above the first sub-heading; notes are never read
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
        revisit = parse_date(values["Revisit:"])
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
                check_since = parse_date(parts[2])
                if check_since is None:
                    bad(check_line, f"Check: since is not a YYYY-MM-DD date: {parts[2]!r}")
            else:
                bad(check_line, f"Check: {parts[0]} needs 'since <YYYY-MM-DD>': {values['Check:']!r}")
        else:
            bad(check_line, f"unknown Check: {values['Check:']!r}")

    backlog = values.get("Backlog:")
    if backlog is not None and not _BACKLOG_RE.match(backlog):
        bad(line_of["Backlog:"], f"Backlog: must be #<N> or none: {backlog!r}")

    if problems or status is None:
        return None, problems
    return Question(qid, heading_line, status, revisit, check_name, check_since, backlog, text), []


def parse_questions(text: str) -> ParsedQuestions:
    """Parse ``QUESTIONS.md`` text into well-formed questions and malformed reports."""
    questions: list[Question] = []
    malformed: list[Malformed] = []
    seen_ids: set[str] = set()

    current: Optional[tuple[str, int, str]] = None
    body: list[tuple[int, str]] = []

    def close() -> None:
        nonlocal current, body
        if current is None:
            return
        qid, heading_line, heading_text = current
        if qid in seen_ids:
            malformed.append(Malformed(qid, heading_line, "repeated question id"))
        else:
            seen_ids.add(qid)
            question, problems = _build_section(qid, heading_line, body, heading_text)
            if question is not None:
                questions.append(question)
            malformed.extend(problems)
        current, body = None, []

    # One scanner decides both the mask and the unclosed-opener report.
    scan = _fenced_code_spans(text)
    if scan.unmatched_opening is not None:
        opener_line = text.count("\n", 0, scan.unmatched_opening) + 1
        malformed.append(
            Malformed(None, opener_line, "unclosed code fence: every later section is masked and not read")
        )
    for number, line in _unfenced_lines(text, scan.spans):
        if line.startswith("## "):
            close()
            match = _HEADING_RE.match(line)
            if match:
                current = (f"Q{int(match.group(1))}", number, match.group(2).strip())
            elif _NEAR_MISS_RE.match(line):
                malformed.append(
                    Malformed(None, number, f"heading is not exactly '## Q<N> — <question>': {line!r}")
                )
        elif line.startswith("##") and _NEAR_MISS_RE.match(line):
            # A `### Q3` or `##Q3` line is a near-miss but not a section boundary.
            malformed.append(
                Malformed(None, number, f"heading is not exactly '## Q<N> — <question>': {line!r}")
            )
        elif current is not None:
            body.append((number, line))
    close()
    return ParsedQuestions(tuple(questions), tuple(malformed))


def read_questions(path: Path) -> ParsedQuestions:
    """Read and parse only the given path."""
    return parse_questions(path.read_text(encoding="utf-8-sig"))


def due_questions(parsed: ParsedQuestions, today: datetime.date) -> list[Question]:
    """Open questions whose ``Revisit:`` date is today or earlier; untracked ones never are."""
    return [
        q
        for q in parsed.questions
        if q.status == "open" and q.revisit is not None and q.revisit <= today
    ]


# --- Closed-set checks -------------------------------------------------------
# Read-only counts over saved final completeness sidecars of manifest-listed
# plans. No write, no backend call, no verdict.


@dataclass(frozen=True)
class AuditRoundsRow:
    slug: str
    rounds: int


@dataclass(frozen=True)
class FindingsBySeverityRow:
    slug: str
    first: dict[str, int]
    latest: dict[str, int]


@dataclass(frozen=True)
class StepCountRow:
    slug: str
    first: int
    latest: int


@dataclass(frozen=True)
class CheckResult:
    check: str
    since: datetime.date
    matched: int  # plans qualifying by manifest and date
    manifest_plans: int  # plans the manifest lists, before date and report filters
    omitted_slugs: tuple[str, ...]  # matched plans lacking this check's input
    rows: tuple  # one row per counted plan, sorted by slug

    @property
    def no_plans_yet(self) -> bool:
        """True only when no plan qualifies; all-omitted is a different state."""
        return self.matched == 0


def _eligible_reviews_oldest_first(
    slug: str, repo_root: Path, plan_path: Path
) -> list[SavedReview]:
    """Eligible sidecars for the date and severity/step checks. `audit-rounds` counts
    through `saved_audit_revision_count`, which applies the same suffix and
    `is_reusable_audit_sidecar` predicate."""
    reviews: list[SavedReview] = []
    for candidate in reversed(list_saved_reviews(slug, repo_root, plan_path=plan_path)):
        if not candidate.name.endswith(COMPLETENESS_SIDECAR_SUFFIX):
            continue
        try:
            saved = load_review(candidate)
        except ReviewLoadError:
            continue
        if is_reusable_audit_sidecar(saved):
            reviews.append(saved)
    return reviews


def _plan_date(reviews: list[SavedReview]) -> Optional[datetime.date]:
    """UTC date of the earliest eligible report with a parseable ``created_at``;
    ``None`` when no eligible report has one."""
    for review in reviews:
        try:
            stamp = datetime.datetime.fromisoformat(review.created_at.replace("Z", "+00:00"))
        except ValueError:
            continue
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=datetime.timezone.utc)
        return stamp.astimezone(datetime.timezone.utc).date()
    return None


def _audit_rounds_row(
    slug: str, reviews: list[SavedReview], repo_root: Path, plan_path: Path
) -> Optional[AuditRoundsRow]:
    rounds = saved_audit_revision_count(slug, repo_root, plan_path)
    return AuditRoundsRow(slug, rounds) if rounds > 0 else None


def _findings_row(
    slug: str, reviews: list[SavedReview], repo_root: Path, plan_path: Path
) -> Optional[FindingsBySeverityRow]:
    # First and latest report, never a sum: summing rounds would count a persisting
    # finding once per round, and the pair shows the trajectory.
    def counts(review: SavedReview) -> dict[str, int]:
        return dict(sorted(Counter(rec.severity for rec in review.recommendations).items()))

    return FindingsBySeverityRow(slug, counts(reviews[0]), counts(reviews[-1]))


def _mass_step_count(saved: SavedReview) -> Optional[int]:
    mass = saved.plan_mass
    count = mass.get("step_count") if isinstance(mass, dict) else None
    return count if isinstance(count, int) and not isinstance(count, bool) else None


def _step_count_row(
    slug: str, reviews: list[SavedReview], repo_root: Path, plan_path: Path
) -> Optional[StepCountRow]:
    counts = [c for c in map(_mass_step_count, reviews) if c is not None]
    return StepCountRow(slug, counts[0], counts[-1]) if counts else None


CHECKS: dict[str, Callable[..., Optional[object]]] = {
    "audit-rounds": _audit_rounds_row,
    "findings-by-severity": _findings_row,
    "step-count": _step_count_row,
}


def run_check(name: str, since: datetime.date, repo_root: Path) -> CheckResult:
    """Run a named check over manifest plans first reported on or after ``since``."""
    if name not in CHECKS:
        raise ValueError(f"unknown check {name!r}; known: {', '.join(CHECKS)}")
    check = CHECKS[name]
    matched = 0
    omitted: list[str] = []
    rows: list = []
    plan_paths = load_manifest_plan_paths(repo_root)
    for plan_path in plan_paths:
        slug = slug_from_filename(plan_path)
        reviews = _eligible_reviews_oldest_first(slug, repo_root, plan_path)
        date = _plan_date(reviews)
        if date is None or date < since:
            continue
        matched += 1
        row = check(slug, reviews, repo_root, plan_path)
        if row is None:
            omitted.append(slug)
        else:
            rows.append(row)
    rows.sort(key=lambda r: r.slug)
    return CheckResult(name, since, matched, len(plan_paths), tuple(sorted(omitted)), tuple(rows))
