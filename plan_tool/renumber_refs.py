"""Shared deterministic primitives for post-renumber reference sweeping.

Two leaf operations every renumber caller needs once detail files have moved:
rewrite a detail file's ``# Step N — <title>`` line-1 heading to its new id, and
report ``step N`` / ``steps A–B`` prose references to moved or carved ids.
Both are stdlib-only text/path operations — no plan schema, no frontmatter,
no model calls — so split, merge, and scope-out can share them without an
import cycle.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

# ``step N``, or a range ``steps A–B`` (hyphen, en or em dash) covering A to B.
_STEP_REF_RE = re.compile(r"(?i)\bsteps?\s+(\d+)(?:\s*[-–—]\s*(\d+))?\b")
_DETAIL_H1_RE = re.compile(r"^# Step (\d+)\b")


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
    """Rewrite line 1's ``# Step <old_id>`` number to ``new_id`` in place.

    Only the leading heading's digit span changes; the rest of the file is
    copied byte-for-byte (line endings included). Returns ``False`` without
    writing when line 1 is not a matching ``# Step <N>`` heading or already
    carries the target id.
    """
    text = path.read_bytes().decode("utf-8")
    first_line, separator, rest = text.partition("\n")
    match = _DETAIL_H1_RE.match(first_line)
    if match is None or int(match.group(1)) != old_id or old_id == new_id:
        return False
    rewritten = (
        first_line[: match.start(1)] + str(new_id) + first_line[match.end(1) :]
    )
    path.write_bytes((rewritten + separator + rest).encode("utf-8"))
    return True


def _scan_text(
    text: str,
    old_to_new: Mapping[int, int | None],
    *,
    path: Path,
) -> list[RefSweepHit]:
    """Scan in-memory text with the same rule as :func:`scan_step_refs`."""
    hits: list[RefSweepHit] = []
    seen: set[tuple[Path, str, str, int]] = set()
    for line_no, line in enumerate(text.splitlines(), start=1):
        for match in _STEP_REF_RE.finditer(line):
            first = int(match.group(1))
            last = int(match.group(2) or first)
            # Walk the mapped ids, not the range, so a large bound costs nothing.
            for old_id in sorted(i for i in old_to_new if first <= i <= last):
                new_id = old_to_new[old_id]
                kind = "carved-id" if new_id is None else "shifted-id"
                key = (path, kind, str(old_id), line_no)
                if key in seen:
                    continue
                seen.add(key)
                hits.append(
                    RefSweepHit(
                        kind=kind,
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
    """Report ``step N`` / ``steps A–B`` references to ids in ``old_to_new``.

    ``old_to_new`` maps each old id of interest to its new id, or ``None`` for
    a carved id. Hits come back in file-then-line order; missing files are
    skipped. The scanner never rewrites anything.
    """
    hits: list[RefSweepHit] = []
    for path in files:
        if not path.exists():
            continue
        hits.extend(
            _scan_text(
                path.read_text(encoding="utf-8"),
                old_to_new,
                path=path,
            )
        )
    return hits
