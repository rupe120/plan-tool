"""Shared deterministic primitives for post-renumber reference sweeping.

Two leaf operations every renumber caller needs once detail files have moved:
rewrite a detail file's ``# Step N — <title>`` line-1 heading to its new id, and
report ``step N`` / ``steps A–B`` prose references to moved or carved ids. The
report lists lines to check; it does not say what became of each step.
Both are text/path operations with no plan schema, frontmatter or model calls,
so split, merge, and scope-out share them without an import cycle. Both run
beside a structural edit that may already be published, so a detail file they
cannot read or write is warned about and never fails the command.
"""

from __future__ import annotations

import re
import stat
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from plan_tool.fileio import atomic_write_bytes
from plan_tool.style import info, warn

# Hard wrapping can put the first number on the next line. Lists and ranges stay
# on that number's line, so a following list item is not joined to them.
_STEP_REF_RE = re.compile(r"(?i)\bstep(s?)(?:[^\S\n]+|[^\S\n]*\n(?:[^\S\n]|>)*)(\d+)\b")
# A spaced dash after a number usually starts a title or a clause
# (``step 1 — 429 retry``). It joins a range only after the plural, and never
# for an em dash.
_DASH_RANGE_RE = re.compile(r"[-–—](\d+)\b")
_SPACED_DASH_RANGE_RE = re.compile(r"[^\S\n]*[-–][^\S\n]*(\d+)\b")
# Word ranges and lists follow only the plural: ``steps 3, 5 and 7``.
_WORD_RANGE_RE = re.compile(r"(?i)[^\S\n]+(?:to|through)[^\S\n]+(\d+)\b")
_LIST_ITEM_RE = re.compile(
    r"(?i)(?:[^\S\n]*,[^\S\n]*(?:(?:and|or)[^\S\n]+)?|[^\S\n]+(?:and|or)[^\S\n]+|[^\S\n]*&[^\S\n]*)(\d+)\b"
)
_DETAIL_H1_RE = re.compile(r"^# Step (\d+)\b")
_DETAIL_H1_BYTES_RE = re.compile(rb"# Step (\d+)\b")
# A rename sets the heading of an ``NN-`` file to its new number.
_NUMBERED_NAME_RE = re.compile(r"\d+-")


@dataclass(frozen=True)
class RefSweepHit:
    """One prose reference to a moved or carved step id."""

    old_id: int
    path: Path
    line_no: int
    line: str

    @property
    def description(self) -> str:
        return f"mentions step {self.old_id}"


def moved_or_carved(
    renumber: Iterable[tuple[int, int]],
    *,
    carved_ids: Iterable[int] = (),
) -> set[int]:
    """The old ids a structural operation moved or carved.

    Unchanged ids must stay absent, or clean prose is flagged.
    """
    return {old for old, new in renumber if old != new} | set(carved_ids)


def read_detail_h1(path: Path) -> int | None:
    """The number in a file's ``# Step N`` first line, for a rollback to restore."""
    try:
        match = _DETAIL_H1_BYTES_RE.match(path.read_bytes())
    except OSError:
        return None
    return int(match.group(1)) if match else None


def report_renumber(pairs: Iterable[tuple[int, int]]) -> None:
    """Print the old→new step numbers a split or merge changes."""
    moved = [(old, new) for old, new in pairs if old != new]
    if moved:
        info("  renumber:")
        for old, new in moved:
            info(f"    step {old} → {new}")


def rewrite_detail_h1(path: Path, *, new_id: int) -> bool:
    """Set the number of a renamed file's ``# Step N`` heading to ``new_id``.

    The heading names the file's own step, so a number already stale before the
    rename is corrected too.

    Only the leading heading's digit span changes; every other byte is kept and
    nothing is decoded. The file is replaced atomically. Returns ``False``
    without writing when line 1 is not a step heading, already carries the
    target id, or the file cannot be read or written.
    """
    try:
        data = path.read_bytes()
        match = _DETAIL_H1_BYTES_RE.match(data)
        if match is None or int(match.group(1)) == new_id:
            return False
        target = path.resolve()  # replace a symlink's target, not the link
        mode = stat.S_IMODE(target.stat().st_mode)
        atomic_write_bytes(
            target,
            data[: match.start(1)] + str(new_id).encode() + data[match.end(1) :],
        )
        target.chmod(mode)
    except OSError as exc:
        warn(f"could not rewrite the step heading of {path.name}: {exc}")
        return False
    return True


def _referenced_spans(
    window: str, start: int, *, before: int
) -> list[tuple[int, int, bool]]:
    """Return ``(first, last, wrapped)`` for each reference in a two-line window.

    Only references whose ``step`` word begins in ``[start, before)``, the first
    line, are returned. ``wrapped`` marks one whose number is on the second.
    """
    spans: list[tuple[int, int, bool]] = []
    for match in _STEP_REF_RE.finditer(window, start):
        if match.start() >= before:
            break
        wrapped = match.start(2) > before
        plural = bool(match.group(1))
        first = last = int(match.group(2))
        pos = match.end()
        while True:
            ranged = _DASH_RANGE_RE.match(window, pos) or (
                plural
                and (
                    _SPACED_DASH_RANGE_RE.match(window, pos)
                    or _WORD_RANGE_RE.match(window, pos)
                )
            )
            # ``step 5 - 3 retries`` counts down, so it is not a range.
            if ranged and int(ranged.group(1)) > last:
                last = int(ranged.group(1))
                pos = ranged.end()
                continue
            item = _LIST_ITEM_RE.match(window, pos) if plural else None
            if item is None:
                break
            spans.append((first, last, wrapped))
            first = last = int(item.group(1))
            pos = item.end()
        spans.append((first, last, wrapped))
    return spans


def _scan_text(
    text: str,
    moved_ids: Collection[int],
    *,
    path: Path,
) -> list[RefSweepHit]:
    """Scan in-memory text with the same rule as :func:`scan_step_refs`."""
    hits: list[RefSweepHit] = []
    seen: set[tuple[int, int]] = set()
    lines = text.splitlines()
    for line_no, (line, following) in enumerate(zip(lines, [*lines[1:], ""]), start=1):
        # The rename rewrites a numbered file's heading number, so only the
        # title after it can hold a stale reference.
        heading = (
            _DETAIL_H1_RE.match(line)
            if line_no == 1 and _NUMBERED_NAME_RE.match(path.name)
            else None
        )
        spans = _referenced_spans(
            f"{line}\n{following}",
            heading.end() if heading else 0,
            before=len(line),
        )
        for first, last, wrapped in spans:
            # Walk the mapped ids, not the range, so a large bound costs nothing.
            for old_id in sorted(i for i in moved_ids if first <= i <= last):
                if (old_id, line_no) in seen:
                    continue
                seen.add((old_id, line_no))
                hits.append(
                    RefSweepHit(
                        old_id=old_id,
                        path=path,
                        line_no=line_no,
                        line=(
                            f"{line.strip()} {following.strip()}"
                            if wrapped
                            else line.strip()
                        ),
                    )
                )
    return hits


def scan_step_refs(
    files: Sequence[Path],
    *,
    moved_ids: Collection[int],
) -> list[RefSweepHit]:
    """Report ``step N``, range and list references to ids in ``moved_ids``.

    Hits come back in file-then-line order. Missing files are
    skipped, unreadable ones are warned about, and undecodable bytes are
    replaced. The scanner never rewrites anything.
    """
    hits: list[RefSweepHit] = []
    for path in files:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except FileNotFoundError:
            continue
        except OSError as exc:
            warn(f"could not check {path.name} for stale step references: {exc}")
            continue
        hits.extend(_scan_text(text, moved_ids, path=path))
    return hits


def warn_ref_hits(hits: Sequence[RefSweepHit]) -> None:
    """Print the lines to check after a structural edit or its preview."""
    if not hits:
        return
    warn(
        "these lines mention a step number that moves, is merged or is removed; "
        "older text uses the numbers from before this change. Check each:"
    )
    for hit in hits:
        warn(f"  {hit.path.name}:L{hit.line_no} {hit.description}: {hit.line}")
