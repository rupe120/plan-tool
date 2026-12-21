"""Shared deterministic primitives for post-renumber reference sweeping.

Two leaf operations every renumber caller needs once detail files have moved:
rewrite a detail file's ``# Step N — <title>`` line-1 heading to its new id, and
report ``step N`` / ``steps A–B`` prose references to moved or carved ids.
Both are text/path operations with no plan schema, frontmatter or model calls,
so split, merge, and scope-out share them without an import cycle. Both run
beside a structural edit that may already be published, so a detail file they
cannot read or write is warned about and never fails the command.
"""

from __future__ import annotations

import re
import stat
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from plan_tool.fileio import atomic_write_bytes
from plan_tool.style import warn

_STEP_REF_RE = re.compile(r"(?i)\bstep(s?)\s+(\d+)\b")
# A spaced em dash separates a title (``step 1 — 429 retry``), so only an
# unspaced one joins a range.
_DASH_RANGE_RE = re.compile(r"(?:\s*[-–]\s*|—)(\d+)\b")
# Word ranges and lists follow only the plural: ``steps 3, 5 and 7``.
_WORD_RANGE_RE = re.compile(r"(?i)\s+(?:to|through)\s+(\d+)\b")
_LIST_ITEM_RE = re.compile(
    r"(?i)(?:\s*,\s*(?:(?:and|or)\s+)?|\s+(?:and|or)\s+|\s*&\s*)(\d+)\b"
)
_DETAIL_H1_RE = re.compile(r"^# Step (\d+)\b")
_DETAIL_H1_BYTES_RE = re.compile(rb"# Step (\d+)\b")


@dataclass(frozen=True)
class RefSweepHit:
    """One prose reference to a shifted or carved step id."""

    kind: str  # "shifted-id" | "carved-id"
    old_id: int
    new_id: int | None
    path: Path
    line_no: int
    line: str


def rewrite_detail_h1(path: Path, *, old_id: int, new_id: int) -> bool:
    """Rewrite line 1's ``# Step <old_id>`` number to ``new_id``.

    Only the leading heading's digit span changes; every other byte is kept and
    nothing is decoded. The file is replaced atomically. Returns ``False``
    without writing when line 1 is not a matching heading, already carries the
    target id, or the file cannot be read or written.
    """
    try:
        data = path.read_bytes()
        match = _DETAIL_H1_BYTES_RE.match(data)
        if match is None or int(match.group(1)) != old_id or old_id == new_id:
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


def _referenced_spans(line: str, start: int) -> list[tuple[int, int]]:
    """Return the id spans of every ``step``/``steps`` reference from ``start``."""
    spans: list[tuple[int, int]] = []
    for match in _STEP_REF_RE.finditer(line, start):
        plural = bool(match.group(1))
        first = last = int(match.group(2))
        pos = match.end()
        while True:
            ranged = _DASH_RANGE_RE.match(line, pos) or (
                plural and _WORD_RANGE_RE.match(line, pos)
            )
            if ranged:
                last = int(ranged.group(1))
                pos = ranged.end()
                continue
            item = _LIST_ITEM_RE.match(line, pos) if plural else None
            if item is None:
                break
            spans.append((first, last))
            first = last = int(item.group(1))
            pos = item.end()
        spans.append((first, last))
    return spans


def _scan_text(
    text: str,
    old_to_new: Mapping[int, int | None],
    *,
    path: Path,
) -> list[RefSweepHit]:
    """Scan in-memory text with the same rule as :func:`scan_step_refs`."""
    hits: list[RefSweepHit] = []
    seen: set[tuple[int, int]] = set()
    for line_no, line in enumerate(text.splitlines(), start=1):
        # A detail heading's own number is rewritten by the rename, so only the
        # title after it can hold a stale reference.
        heading = _DETAIL_H1_RE.match(line) if line_no == 1 else None
        for first, last in _referenced_spans(line, heading.end() if heading else 0):
            # Walk the mapped ids, not the range, so a large bound costs nothing.
            for old_id in sorted(i for i in old_to_new if first <= i <= last):
                if (old_id, line_no) in seen:
                    continue
                seen.add((old_id, line_no))
                new_id = old_to_new[old_id]
                hits.append(
                    RefSweepHit(
                        kind="carved-id" if new_id is None else "shifted-id",
                        old_id=old_id,
                        new_id=new_id,
                        path=path,
                        line_no=line_no,
                        line=line.strip(),
                    )
                )
    return hits


def scan_step_refs(
    files: Sequence[Path],
    *,
    old_to_new: Mapping[int, int | None],
) -> list[RefSweepHit]:
    """Report ``step N``, range and list references to ids in ``old_to_new``.

    ``old_to_new`` maps each old id of interest to its new id, or ``None`` for
    a carved id. Hits come back in file-then-line order. Missing files are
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
        hits.extend(_scan_text(text, old_to_new, path=path))
    return hits


def warn_ref_hits(hits: Sequence[RefSweepHit]) -> None:
    """Print surviving stale step-id references after a structural edit."""
    for hit in hits:
        what = (
            f"step {hit.old_id} (now step {hit.new_id} after renumber)"
            if hit.new_id is not None
            else f"step {hit.old_id} (carved out)"
        )
        warn(f"  {hit.path.name}:L{hit.line_no} [{hit.kind}] {what}: {hit.line}")
