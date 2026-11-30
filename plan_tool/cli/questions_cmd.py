"""Read-only ``plan-tool questions`` command: lists standing questions due today.

Formats what ``plan_tool/questions.py`` returns; takes no invoker, writes no
file, makes no model call, and exits non-zero only on failure to run.
"""

from __future__ import annotations

import argparse
import datetime
import sys
from pathlib import Path
from typing import Optional

from plan_tool.cli.context import _resolve_cmd_repo_root
from plan_tool.cli.parser import Handler
from plan_tool.locator import ManifestError
from plan_tool.questions import (
    CheckResult,
    Question,
    due_questions,
    parse_date,
    read_questions,
    run_check,
)

QUESTIONS_FILENAME = "QUESTIONS.md"


def _iso_date(value: str) -> datetime.date:
    parsed = parse_date(value)
    if parsed is None:
        raise argparse.ArgumentTypeError(f"not a YYYY-MM-DD date: {value!r}")
    return parsed


def _fmt_field(value: object) -> str:
    if isinstance(value, dict):  # severity counts: `high=1 medium=2`, or an explicit zero
        return " ".join(f"{k}={v}" for k, v in value.items()) or "0 findings"
    return str(value)


def _row_line(row: object) -> str:
    fields = ", ".join(f"{k}={_fmt_field(v)}" for k, v in vars(row).items() if k != "slug")
    return f"    {getattr(row, 'slug')}: {fields}"


def _check_lines(result: CheckResult) -> list[str]:
    head = f"  check {result.check}, plans first reported on or after {result.since.isoformat()}"
    if result.no_plans_yet:
        return [f"{head}: no plans yet (the manifest lists {result.manifest_plans} plan(s))"]
    lines = [f"{head}: {result.matched} plan(s) matched"]
    lines.extend(_row_line(row) for row in result.rows)
    if result.omitted_slugs:
        lines.append(
            f"  omitted (missing this check's input): {', '.join(result.omitted_slugs)}"
        )
    return lines


class _CheckUnavailable(Exception):
    """A due question's check could not run; carries the lines printed so far."""

    def __init__(self, lines: list[str], error: str) -> None:
        super().__init__(error)
        self.lines = lines
        self.error = error


def _question_lines(question: Question, repo_root: Path) -> list[str]:
    backlog = question.backlog or "none"
    lines = [f"{question.id}: {question.text} (Backlog: {backlog})"]
    if question.check_name == "none" or question.check_name is None:
        lines.append("  no check; needs a person to look")
        return lines
    if question.check_since is None:
        raise ValueError(f"{question.id}: named check without since; the reader should have rejected it")
    try:
        lines.extend(_check_lines(run_check(question.check_name, question.check_since, repo_root)))
    except (ManifestError, OSError) as exc:
        reason = f"plan manifest rejected: {exc}" if isinstance(exc, ManifestError) else str(exc)
        lines.append(f"  check unavailable: {reason}")
        raise _CheckUnavailable(lines, reason) from exc
    return lines


def cmd_questions(args: argparse.Namespace) -> int:
    """Print due standing questions, the not-yet-due count, and malformed reports."""
    repo_root = _resolve_cmd_repo_root(args)
    today = getattr(args, "today", None) or datetime.datetime.now(datetime.timezone.utc).date()
    path = repo_root / QUESTIONS_FILENAME
    if not path.exists():
        print(f"{QUESTIONS_FILENAME} is absent at {path}; no standing questions to show.")
        return 0
    try:
        parsed = read_questions(path)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: cannot read {path}: {exc}", file=sys.stderr)
        return 1
    due = due_questions(parsed, today)
    lines: list[str] = [f"Standing questions due on {today.isoformat()}: {len(due)}"]
    check_error: Optional[str] = None
    for question in due:
        try:
            lines.extend(_question_lines(question, repo_root))
        except _CheckUnavailable as unavailable:
            lines.extend(unavailable.lines)
            check_error = unavailable.error
    not_yet_due = sum(
        1
        for q in parsed.questions
        if q.status == "open" and q.revisit is not None and q.revisit > today
    )
    lines.append(f"{not_yet_due} not yet due")
    untracked = sum(1 for q in parsed.questions if q.status == "open" and q.revisit is None)
    lines.append(f"{untracked} open without a revisit date")
    if parsed.malformed:
        lines.append(f"Malformed ({len(parsed.malformed)}):")
        for item in parsed.malformed:
            where = item.id or "file"
            lines.append(f"  {where} (line {item.line}): {item.reason}")
    print("\n".join(lines))
    if check_error is not None:
        print(f"error: {check_error}", file=sys.stderr)
        return 1
    return 0


def register(subparsers) -> dict[str, Handler]:
    """Add the ``questions`` subparser and return its handler map."""
    parser = subparsers.add_parser(
        "questions",
        help="list standing questions in QUESTIONS.md that are due for a look",
    )
    parser.add_argument(
        "--today",
        type=_iso_date,
        default=None,
        metavar="YYYY-MM-DD",
        help="date to compare Revisit: dates with (default: today, UTC; since: dates are UTC too)",
    )
    return {"questions": cmd_questions}
