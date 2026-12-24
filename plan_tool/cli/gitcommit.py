"""Shared git-commit plumbing for the opt-in ``--commit`` flags.

``commit_all`` stages and commits only the footprint it is given; every
``--commit`` verb (``detail``, ``completeness-audit``, ``manifest sweep``,
``run``, ``reconcile-plan``, ``reconcile-code``) goes through it, and a footprint path left dirty after the commit is a
failure. Imports nothing from the cli package (its only first-party import is
the ``git_state`` leaf, which owns the working-tree read), so any command
module can import it without a cycle.
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

from plan_tool.git_state import (
    STOP_REQUEST_PATH,
    changed_paths_excluding_stop_or_none,
    status_records_or_none,
    stop_path_untracked_or_none,
    toplevel_or_none,
)


def working_tree_dirty(repo_root: Path) -> bool:
    """True for unreadable Git state or dirt beyond an eligible stop request.

    A non-zero git rc (e.g. ``repo_root`` isn't a git work tree) also counts
    as dirty so ``--commit`` refuses rather than risk folding unrelated work
    into the commit.
    """
    paths = changed_paths_excluding_stop_or_none(repo_root, honor_untracked_config=True)
    return paths is None or bool(paths)


def _covers(entries: Sequence[str], rel: str) -> bool:
    """True when ``rel`` equals, or is nested under, any of ``entries``
    (top-level-relative POSIX paths; ``"."`` covers everything)."""
    return any(
        exp == "." or rel == exp or rel.startswith(exp + "/") for exp in entries
    )


def unexpected_dirty_paths(
    repo_root: Path, expected: Sequence[Path]
) -> "list[str] | None":
    """Dirty paths in the work tree not covered by ``expected``, as ``git status``
    reports them (relative to the git top level), sorted.

    Reads ``git status -z --untracked-files=all`` through
    ``git_state.status_records_or_none``: ``-z`` keeps a name with a space or
    non-ASCII character verbatim, a rename reports both sides, and ``-uall`` lists
    files in a wholly-new directory individually (git otherwise collapses it to
    one ``?? dir/`` line that would mask an expected file inside it and hide a
    stranger beside it). A reported path is expected when it equals, or is nested
    under, an ``expected`` entry, so a directory covers its files.

    ``expected`` paths are made top-level-relative, so a project root below the
    top level matches; one outside the work tree can't appear in its status and
    is skipped. ``None`` when git can't be read — a caller that must fail closed
    treats it like a non-empty list, never as "clean".
    """
    records = status_records_or_none(repo_root)
    top = toplevel_or_none(repo_root)
    if records is None or top is None:
        return None
    expected_rel = [
        rel for rel in (repo_relative(top, path) for path in expected) if rel is not None
    ]
    reported = {
        rel
        for path, origin in records
        for rel in (path, origin)
        if rel is not None and not _covers(expected_rel, rel)
    }
    return sorted(reported)


def path_is_gitignored(repo_root: Path, path: Path) -> bool:
    """True when ``path`` is excluded by gitignore rules (``git check-ignore``).

    Lets ``init`` warn when a file it writes for the team sits on an ignored
    path. ``check-ignore`` exits 0 when one or more paths match an ignore rule,
    1 when none do, 128 on a fatal error (not a work tree, …); only an exit of
    0 is a positive "ignored", so any other rc returns False rather than
    false-warning.
    """
    proc = subprocess.run(
        ["git", "check-ignore", "-q", "--", str(path)],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="surrogateescape",
    )
    return proc.returncode == 0


# Durable plan-tool state the project is meant to COMMIT (see the README's
# "The .plan-tool/ directory" split). When a repo gitignores these — e.g. by
# excluding ``.plan-tool/`` wholesale — they silently never reach version
# control and the team loses the shared manifest / lessons. ``bench/runs`` is
# intentionally omitted: it's deliberately mostly-ignored (only a pinned
# fixture is force-kept), so it would false-positive here.
RECOMMENDED_COMMITTED_SUBPATHS = (
    Path(".plan-tool") / "plans.json",
    Path(".plan-tool") / "lessons",
    Path(".plan-tool") / "project.json",
)


def ignored_recommended_paths(repo_root: Path) -> "list[Path]":
    """Return the recommended-to-commit plan-tool paths that gitignore excludes.

    Only paths that actually exist on disk are checked (an absent ``lessons/``
    isn't a problem). Returns repo-relative ``Path``s so the caller can name
    them. Empty when nothing is ignored or git can't answer (not a work tree,
    …) — ``check-ignore`` exits 0 with the ignored paths on stdout, 1 when none
    match, 128 on a fatal error, so only rc 0 is read.
    """
    existing = [
        sub for sub in RECOMMENDED_COMMITTED_SUBPATHS
        if (repo_root / sub).exists()
    ]
    if not existing:
        return []
    proc = subprocess.run(
        ["git", "check-ignore", "--", *(str(repo_root / s) for s in existing)],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return []
    ignored = {line.strip() for line in proc.stdout.splitlines() if line.strip()}
    return [s for s in existing if str(repo_root / s) in ignored]


def warn_recommended_paths_ignored(repo_root: Path, emit) -> None:
    """Warn (via ``emit``) when a recommended-to-commit path is gitignored.

    ``emit`` is a ``style.warn``-style callable taking one string. A no-op when
    nothing is ignored, so callers can fire it unconditionally after writing the
    manifest. Kept here (not in ``style``) so the detection and its message stay
    next to ``ignored_recommended_paths``.
    """
    ignored = ignored_recommended_paths(repo_root)
    if not ignored:
        return
    names = ", ".join(p.as_posix() for p in ignored)
    emit(
        f"gitignored but meant to be committed: {names} — these won't be "
        "shared with your team. Remove the matching .plan-tool/ rule from "
        ".gitignore."
    )


def _git_literal(
    repo_root: Path, *args: str, input: "str | None" = None
) -> "subprocess.CompletedProcess[str]":
    """Run git with literal pathspecs so ``*`` / ``?`` in a name match only itself."""
    return subprocess.run(
        ["git", *args],
        cwd=repo_root,
        input=input,
        stdin=None if input is not None else subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="surrogateescape",
        env={**os.environ, "GIT_LITERAL_PATHSPECS": "1"},
    )


def _dirty_footprint_paths(
    top: Path, entries: Sequence[str], *, exclude_stop: bool
) -> "list[str] | None":
    """Dirty paths (either side of a rename) covered by ``entries``, which, like
    ``git status`` paths, are relative to the work-tree top level ``top``;
    ``None`` when git status cannot be read."""
    # Untracked content inside a committed submodule is not something this
    # commit could have held, so it is not a footprint path left dirty. Tracked
    # changes in a submodule, and every other path, still count.
    paths = changed_paths_excluding_stop_or_none(
        top, exclude_stop=exclude_stop, ignore_submodules="untracked"
    )
    if paths is None:
        return None
    return sorted(rel for rel in paths if _covers(entries, rel))


def repo_relative(repo_root: Path, path: Path) -> "str | None":
    """``path`` relative to ``repo_root`` as POSIX, or ``None`` when outside it.
    A relative ``path`` is cwd-relative, as when it was written. Only the
    parent is resolved: a leaf symlink is itself what git tracks."""
    root = repo_root.resolve()
    absolute = path.absolute()
    lexical = absolute.parent.resolve() / absolute.name
    try:
        rel = lexical.relative_to(root).as_posix()
    except ValueError:
        return None
    return "." if rel in ("", ".") else rel


def _in_index(repo_root: Path, rel: str) -> bool:
    return bool(_git_literal(repo_root, "ls-files", "--", rel).stdout.strip())


def _matches_ignore_rules(repo_root: Path, rel: str) -> bool:
    """True when ``rel`` matches an ignore rule, tracked or not (``--no-index``).
    No literal-pathspec env: ``check-ignore`` takes paths and rejects it."""
    return subprocess.run(
        ["git", "check-ignore", "-q", "--no-index", "--", rel],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
    ).returncode == 0


def _in_head(repo_root: Path, rel: str) -> bool:
    return bool(
        _git_literal(
            repo_root, "ls-tree", "--name-only", "HEAD", "--", rel
        ).stdout.strip()
    )


def commits_move(repo_root: Path, src: Path, dest: Path) -> bool:
    """Whether a footprint commit records either side of a file move: the
    delete of a tracked ``src``, or the add of a ``dest`` git does not ignore."""
    src_rel = repo_relative(repo_root, src)
    if src_rel is None:
        return False
    if _in_index(repo_root, src_rel):
        return True
    dest_rel = repo_relative(repo_root, dest)
    return dest_rel is not None and not _matches_ignore_rules(repo_root, dest_rel)


class CommitOutcome(NamedTuple):
    """``commit_all``'s result. ``committed`` says whether HEAD moved, so a
    caller never infers it from ``rc``: ``rc == 0`` can mean "nothing to
    commit", and a non-zero ``rc`` can follow a commit that landed."""

    rc: int
    tail: str
    committed: bool

    def describe(self, what: str) -> str:
        """Error line for a non-zero outcome; says whether HEAD moved."""
        lead = (
            f"{what} was committed, but the commit check failed (rc={self.rc})"
            if self.committed
            else f"{what} not committed (rc={self.rc})"
        )
        return lead + (f": {self.tail}" if self.tail else "")


def commit_all(
    repo_root: Path, subject: str, paths: Sequence[Path]
) -> CommitOutcome:
    """Stage and commit only the ``paths`` footprint with ``subject``, never
    with ``--no-verify`` or an attribution trailer. Never raises: a git
    subprocess or decoding error is an uncommitted failure. Entry rules and the
    post-commit clean check: docs/how-to/pipeline/run.md § "Commit footprint".
    """
    try:
        return _commit_footprint(repo_root, subject, paths)
    except (OSError, ValueError) as exc:
        return CommitOutcome(1, f"git subprocess error: {exc}", False)


def _commit_footprint(
    repo_root: Path, subject: str, paths: Sequence[Path]
) -> CommitOutcome:
    # Work from the git top level: a project root holding .plan-tool/plans.json
    # can sit below it, and a step may edit files outside the project root.
    top = toplevel_or_none(repo_root)
    if top is None:
        return CommitOutcome(1, "could not find the git work tree to commit in", False)
    repo_root = top
    exclude_stop = stop_path_untracked_or_none(repo_root)
    if exclude_stop is None:
        return CommitOutcome(1, "could not read git state for the commit footprint", False)

    nothing = CommitOutcome(
        0, "nothing changed in the footprint; no commit made", False
    )
    entries: list[str] = []
    stage_all: list[str] = []
    stage_tracked: list[str] = []
    for path in paths:
        rel = repo_relative(repo_root, path)
        if rel is None:
            continue  # outside the work tree — nothing here to commit
        absolute = repo_root.resolve() / rel
        if exclude_stop and rel == STOP_REQUEST_PATH and (
            absolute.is_symlink() or not absolute.is_dir()
        ):
            continue
        in_index = _in_index(repo_root, rel)
        on_disk_or_index = os.path.lexists(absolute) or in_index
        in_head = not on_disk_or_index and _in_head(repo_root, rel)
        if not on_disk_or_index and not in_head:
            continue  # nothing there to commit, ignored or not
        if in_head:
            entries.append(rel)  # staged delete: committed, never passed to add
            continue
        if rel != "." and _matches_ignore_rules(repo_root, rel):
            # Naming an ignored path makes ``git add -A`` fail, so stage only
            # its tracked files (``add -u``); untracked ones stay ignored.
            if in_index:
                stage_tracked.append(rel)
                entries.append(rel)
            elif not absolute.is_dir():
                # An ignored directory is the repo opting that area out; an
                # ignored file the verb meant to commit is worth saying.
                print(
                    f"warning: not committing gitignored path: {rel}",
                    file=sys.stderr,
                )
            continue
        stage_all.append(rel)
        entries.append(rel)
    if not entries:
        return nothing

    # An eligible request is operator input: unstage it, so no selection or
    # commit below can hold it. A directory occupying the name is ordinary content.
    stop_absolute = repo_root.resolve() / STOP_REQUEST_PATH
    def unstage_request() -> "subprocess.CompletedProcess[str] | None":
        if exclude_stop and (stop_absolute.is_symlink() or not stop_absolute.is_dir()):
            return _git_literal(repo_root, "reset", "-q", "--", STOP_REQUEST_PATH)
        return None

    # Pathspecs go through stdin, NUL-separated: a step touching thousands of
    # files would otherwise exceed the argv length limit.
    for mode, group in (("-A", stage_all), ("-u", stage_tracked)):
        if group:
            add = _git_literal(
                repo_root, "add", mode,
                "--pathspec-from-file=-", "--pathspec-file-nul",
                input="\0".join(group),
            )
            if add.returncode != 0:
                unstage_request()  # a failed add must not leave the request staged
                return CommitOutcome(add.returncode, add.stderr.strip(), False)

    unstage = unstage_request()
    if unstage is not None and unstage.returncode != 0:
        return CommitOutcome(unstage.returncode, unstage.stderr.strip(), False)

    # Only entries with a staged change: an entry git knows nothing about
    # (empty directory, only ignored files) would fail ``commit -- <pathspec>``.
    changed: list[str] = []
    for entry in entries:
        diff = _git_literal(
            repo_root, "diff", "--cached", "--name-only", "--", entry
        )
        if diff.returncode != 0:  # unreadable index never reads as "no change"
            return CommitOutcome(diff.returncode, diff.stderr.strip(), False)
        if diff.stdout.strip():
            changed.append(entry)
    if not changed:
        return nothing

    # Literal pathspecs by magic prefix, not GIT_LITERAL_PATHSPECS: commit runs
    # hooks, which would inherit the variable and read their own globs literally.
    commit = subprocess.run(
        ["git", "commit", "-m", subject,
         "--pathspec-from-file=-", "--pathspec-file-nul"],
        cwd=repo_root,
        input="\0".join(f":(literal){entry}" for entry in changed),
        capture_output=True,
        text=True,
        errors="surrogateescape",
    )
    if commit.returncode != 0:
        return CommitOutcome(commit.returncode, commit.stderr.strip(), False)

    dirty = _dirty_footprint_paths(repo_root, entries, exclude_stop=exclude_stop)
    if dirty is None:
        return CommitOutcome(
            1,
            "committed, but could not read git status to confirm the "
            "footprint is clean",
            True,
        )
    if dirty:
        return CommitOutcome(
            1,
            "committed, but a footprint path is still dirty after the commit "
            "(e.g. a hook rewrote it): " + ", ".join(dirty),
            True,
        )
    return CommitOutcome(0, commit.stderr.strip(), True)


def commit_receipt(
    repo_root: Path, receipt_path: Path, subject: str
) -> "tuple[int, str]":
    """Force-stage and commit only ``receipt_path``. Returns ``(rc, tail)``.

    The path-limited commit leaves pre-existing index entries alone. If staging
    succeeds but committing cannot, unstage only the receipt while keeping its
    on-disk bytes for the caller's retry or recovery path.
    """
    try:
        relative_path = receipt_path.resolve().relative_to(repo_root.resolve()).as_posix()
        receipt_data = receipt_path.read_bytes()
    except (OSError, ValueError) as exc:
        return 1, f"receipt path is unavailable: {exc}"

    try:
        raw_hash = subprocess.run(
            ["git", "hash-object", "--stdin"],
            cwd=repo_root,
            input=receipt_data,
            capture_output=True,
        )
        filtered_hash = subprocess.run(
            ["git", "hash-object", f"--path={relative_path}", "--stdin"],
            cwd=repo_root,
            input=receipt_data,
            capture_output=True,
        )
    except OSError as exc:
        return 1, f"git subprocess error: {exc}"
    if raw_hash.returncode != 0:
        return raw_hash.returncode, raw_hash.stderr.decode(errors="replace").strip()
    if filtered_hash.returncode != 0:
        return filtered_hash.returncode, filtered_hash.stderr.decode(errors="replace").strip()
    if raw_hash.stdout != filtered_hash.stdout:
        return 1, "Git attributes would transform receipt bytes"

    pathspec = f":(literal){relative_path}"
    try:
        add = subprocess.run(
            ["git", "add", "--force", "--", pathspec],
            cwd=repo_root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
    except OSError as exc:
        return 1, f"git subprocess error: {exc}"
    if add.returncode != 0:
        return add.returncode, add.stderr.strip()

    try:
        commit = subprocess.run(
            ["git", "commit", "--only", "-m", subject, "--", pathspec],
            cwd=repo_root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
    except OSError as exc:
        failure = 1, f"git subprocess error: {exc}"
    else:
        if commit.returncode == 0:
            return 0, commit.stderr.strip()
        failure = commit.returncode, commit.stderr.strip()

    try:
        unstage = subprocess.run(
            ["git", "reset", "--", pathspec],
            cwd=repo_root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
    except OSError as exc:
        return failure[0], (
            f"{failure[1]}\nreceipt unstage failed: {exc}".strip()
        )
    if unstage.returncode != 0:
        return failure[0], (
            f"{failure[1]}\nreceipt unstage failed: {unstage.stderr.strip()}".strip()
        )
    return failure


# Environment override the branch-awareness feature reads when a local-only
# repo has no ``origin/HEAD`` to derive a default branch from. Matches the
# existing ``PLAN_TOOL_*`` env convention (``PLAN_TOOL_BACKEND``, …).
DEFAULT_BRANCH_ENV = "PLAN_TOOL_DEFAULT_BRANCH"


def current_branch(repo_root: Path) -> str | None:
    """The checked-out branch name, or ``None`` when undeterminable.

    Uses ``git symbolic-ref --short HEAD`` whose native non-zero exit folds
    detached HEAD *and* "not a work tree" into the same ``None`` answer — no
    magic-string check (``rev-parse --abbrev-ref`` would print ``"HEAD"`` on a
    detached head). The same reader is reused on producer and consumer sides
    so normalized comparisons can't diverge.
    """
    proc = subprocess.run(
        ["git", "symbolic-ref", "--short", "HEAD"],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def default_branch(repo_root: Path) -> str | None:
    """The repo's default branch name, or ``None`` when undeterminable.

    Precedence: a non-empty ``PLAN_TOOL_DEFAULT_BRANCH`` env override (the
    escape hatch for local-only repos with no ``origin/HEAD``), else the
    branch ``refs/remotes/origin/HEAD`` points at with its ``origin/`` prefix
    stripped, else ``None``.
    """
    override = os.environ.get(DEFAULT_BRANCH_ENV)
    if override is not None and override.strip():
        return override.strip()
    proc = subprocess.run(
        ["git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return None
    # Short form is ``origin/<branch>``; drop the leading ``origin/`` segment.
    short = proc.stdout.strip()
    _, _, branch = short.partition("/")
    return branch or None


def branch_exists(repo_root: Path, name: str) -> bool:
    """True only when a local ``refs/heads/<name>`` branch exists.

    Scoped to ``refs/heads/`` so existence means a local branch (what the run
    guard checks before switching), not a tag or remote-tracking ref. Mirrors
    ``path_is_gitignored``'s rc-0-is-the-only-positive posture: any non-zero
    rc (absent ref, non-repo) returns False.
    """
    proc = subprocess.run(
        ["git", "show-ref", "--verify", "--quiet", "--", f"refs/heads/{name}"],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0


def list_branches(repo_root: Path) -> list[str]:
    """Short names of every local branch and remote-tracking ref.

    Uses ``git for-each-ref`` over ``refs/heads`` and ``refs/remotes`` — reads
    local ref storage only, issues no network call. Returns the non-empty
    stripped lines on rc 0, ``[]`` on any failure. Kept raw (no sort/filter)
    so the caller owns dedup/normalization for the collision scan.
    """
    proc = subprocess.run(
        [
            "git",
            "for-each-ref",
            "--format=%(refname:short)",
            "refs/heads",
            "refs/remotes",
        ],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return []
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def remote_collisions(
    refs: Sequence[str], derived: str, prefixes: Sequence[str]
) -> list[str]:
    """Remote-tracking short refs whose branch name equals ``derived``.

    Pure (no git read): the caller does the single ``list_branches`` read and
    passes its raw output as ``refs``. ``derived`` is the canonical branch name
    to test against (e.g. ``plan/<slug>``); ``prefixes`` are the configured
    convention prefixes, used only to exclude local convention branches from the
    remote scan.

    Per ``refs`` entry: skip single-segment names (no ``/``, can't be
    ``<remote>/<branch>``); skip local convention branches (an entry whose own
    first segment is a configured prefix); split once on ``/`` to strip the
    ``<remote>/`` segment (``partition`` keeps slash-bearing branch names
    whole); filter the symbolic ``<remote>/HEAD`` and empty tails; and collect
    the full entry when the stripped tail equals ``derived``. Returns the
    sorted, de-duplicated full short refs (e.g. ``origin/plan/<slug>``) so the
    caller can name the offending remote; ``[]`` when nothing collides.
    """
    collected: list[str] = []
    for entry in refs:
        if "/" not in entry:
            continue
        if any(entry.startswith(p) and len(entry) > len(p) for p in prefixes):
            continue
        _, _, tail = entry.partition("/")
        if not tail or tail == "HEAD":
            continue
        if tail == derived:
            collected.append(entry)
    return sorted(set(collected))


def _switch_outcome(
    repo_root: Path, name: str, before: "str | None", proc: "subprocess.CompletedProcess[str]"
) -> "tuple[int, str]":
    """``(rc, tail)`` decided by where HEAD ended up, not by git's exit code.

    A failing ``post-checkout`` hook exits non-zero after HEAD already moved, so a
    non-zero exit with HEAD newly on ``name`` reads as success (``rc`` 0) and the
    complaint stays in ``tail`` for the caller to surface. A switch that left HEAD
    where it started keeps git's exit code.
    """
    tail = proc.stderr.strip()
    if proc.returncode == 0:
        return 0, ""  # a clean exit keeps no tail: stderr noise is not a failure
    if before != name and current_branch(repo_root) == name:
        return 0, tail or f"git exit {proc.returncode}"  # a silent hook still says why
    return proc.returncode, tail


def create_and_checkout_branch(repo_root: Path, name: str) -> "tuple[int, str]":
    """Create branch ``name`` and switch to it (``git switch -c``).

    Returns ``(rc, stderr-tail)`` and never raises; ``rc`` is 0 exactly when HEAD
    ended on ``name``, and a non-empty tail with ``rc`` 0 means a failing hook
    complained after HEAD moved. ``switch -c`` fails when the branch already
    exists (correct for the create-at-attach path) and refuses to clobber
    uncommitted work absent ``--discard-changes``/``--merge`` (neither passed).
    ``--quiet`` drops the "Switched to" feedback so a clean success yields an
    empty tail; real errors still surface. Stays policy-free: the clean-tree
    precondition is the caller's, so both attach-branch and the create-gate
    reuse this primitive.
    """
    before = current_branch(repo_root)
    proc = subprocess.run(
        ["git", "switch", "--quiet", "-c", name],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    return _switch_outcome(repo_root, name, before, proc)


def checkout_existing_branch(repo_root: Path, name: str) -> "tuple[int, str]":
    """Switch to the existing branch ``name``, never overwriting ignored files.

    Git replaces an ignored file by default when the target branch tracks that
    path; ``--no-overwrite-ignore`` makes it refuse instead.
    Returns ``(rc, stderr-tail)`` and never raises; ``rc`` is 0 exactly when HEAD
    ended on ``name``, and a non-empty tail with ``rc`` 0 means a failing hook
    complained after HEAD moved. The switch verb, distinct
    from ``create_and_checkout_branch``'s create verb: the bound branch already
    exists when the run guard wants to switch to it, so ``switch -c`` would
    error "branch already exists".
    """
    before = current_branch(repo_root)
    proc = subprocess.run(
        ["git", "switch", "--quiet", "--no-overwrite-ignore", name],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    return _switch_outcome(repo_root, name, before, proc)


def head_commit(repo_root: Path) -> "str | None":
    """The full commit id HEAD points at, or ``None`` when undeterminable."""
    proc = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", "HEAD"],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    return proc.stdout.strip() or None if proc.returncode == 0 else None


def restore_branch(
    repo_root: Path, name: "str | None", *, start_commit: "str | None" = None
) -> str:
    """Best-effort return to ``name``; the phrase says where HEAD ended up.

    Git's own output goes last, so a multi-line refusal never splits a sentence.
    ``start_commit`` is the commit HEAD sat on when it started detached (``name``
    is ``None``); it is named so the developer can return to it by hand.
    """
    here = current_branch(repo_root)
    if name is None:
        started = f" at {start_commit[:12]}" if start_commit else ""
        return (
            f"no starting branch to restore (HEAD was detached{started}); "
            f"now on {here or 'a detached HEAD'}"
        )
    if here == name:
        return f"still on branch {name}"
    rc, tail = checkout_existing_branch(repo_root, name)
    now = current_branch(repo_root)
    if now == name:  # a failing post-checkout hook leaves its complaint in the tail
        return f"restored branch {name}" + (f" (git reported: {tail})" if tail else "")
    tail = tail or f"git exit {rc}"  # a silent refusal still says why
    return f"could not restore branch {name}; now on {now or 'a detached HEAD'}: {tail}"


@dataclass(frozen=True)
class WorktreeEntry:
    """One record parsed from ``git worktree list --porcelain``.

    ``path`` is the raw porcelain string (callers ``resolve()`` for
    comparison); ``branch`` is the short name with ``refs/heads/`` stripped,
    ``None`` when detached or bare.
    """

    path: str
    branch: str | None
    head: str | None
    detached: bool
    bare: bool


def worktree_add(
    repo_root: Path,
    path: Path,
    branch: str,
    *,
    create: bool,
    start_point: str,
) -> "tuple[int, str]":
    """Add a worktree at ``path`` checked out on ``branch``. ``(rc, tail)``.

    ``create=True`` births the branch inside the add off ``start_point``
    (``git worktree add -b <branch> <path> <start_point>``); ``create=False``
    attaches the existing branch (``git worktree add <path> <branch>``, which
    ignores ``start_point``). The single most important rule: the branch is
    created/checked out *inside* the add, never via a main-tree ``switch -c``
    first — git refuses to add a worktree on a branch already checked out in
    another tree. On the ``create=True`` path ``start_point`` must be a
    non-empty, locally-resolvable commit-ish (the caller resolves it); this
    primitive neither defaults nor validates it. Returns ``(rc, stderr-tail)``
    and never raises — the same-branch-twice and non-empty-target cases surface
    as a non-zero rc + git's stderr tail for the caller to message.
    """
    if create:
        argv = [
            "git",
            "worktree",
            "add",
            "--quiet",
            "-b",
            branch,
            str(path),
            start_point,
        ]
    else:
        argv = ["git", "worktree", "add", "--quiet", str(path), branch]
    proc = subprocess.run(
        argv,
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stderr.strip()


def worktree_list(repo_root: Path) -> list[WorktreeEntry]:
    """Parse ``git worktree list --porcelain`` into ``WorktreeEntry`` records.

    Returns ``[]`` on any non-zero rc (non-repo, old git), matching
    ``list_branches``. Blocks are separated by blank lines; a block without a
    ``worktree <path>`` line is skipped. The main working tree is the first
    entry and is *not* filtered here — the caller decides (step 3). The parser
    ignores unknown lines (``locked``, ``prunable``, …) so a future git field
    doesn't break the read.
    """
    proc = subprocess.run(
        ["git", "worktree", "list", "--porcelain"],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return []
    entries: list[WorktreeEntry] = []
    path: str | None = None
    head: str | None = None
    branch: str | None = None
    detached = False
    bare = False

    def _flush() -> None:
        nonlocal path, head, branch, detached, bare
        if path is not None:
            entries.append(
                WorktreeEntry(
                    path=path,
                    branch=branch,
                    head=head,
                    detached=detached,
                    bare=bare,
                )
            )
        path, head, branch, detached, bare = None, None, None, False, False

    for line in proc.stdout.splitlines():
        if not line.strip():
            _flush()
            continue
        key, _, value = line.partition(" ")
        if key == "worktree":
            path = value
        elif key == "HEAD":
            head = value
        elif key == "branch":
            branch = value.removeprefix("refs/heads/")
        elif line == "detached":
            detached = True
        elif line == "bare":
            bare = True
    _flush()
    return entries


def worktree_remove(
    repo_root: Path, path: Path, *, force: bool
) -> "tuple[int, str]":
    """Remove the worktree at ``path`` (``git worktree remove``). ``(rc, tail)``.

    Appends ``--force`` when ``force`` is true. Policy-free: the clean-tree gate
    is the caller's (step 4) — git's own dirty-tree refusal surfaces as a
    non-zero rc, mirroring how ``create_and_checkout_branch`` leaves the
    clean-tree precondition to the caller. Never raises.
    """
    argv = ["git", "worktree", "remove"]
    if force:
        argv.append("--force")
    argv.append(str(path))
    proc = subprocess.run(
        argv,
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stderr.strip()


def worktree_prune(repo_root: Path) -> "tuple[int, str]":
    """Drop admin files for worktrees whose directory is gone. ``(rc, tail)``.

    Plain ``git worktree prune`` — no flags. Step 4's prune verb layers the
    discovery/confirmation/dirty-surfacing policy on top. Never raises.
    """
    proc = subprocess.run(
        ["git", "worktree", "prune"],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stderr.strip()


def _resolve_start_in_clone(path: Path, start_point: str) -> str:
    """Resolve ``start_point`` against a fresh clone's refs.

    A local clone materializes only ONE local branch (the source's checked-out
    HEAD); every other branch exists only as ``origin/<name>``. So a bare
    ``start_point`` like ``main`` fails ``switch -c`` unless it happens to be the
    source's current branch. Prefer the literal name, then ``origin/<name>``,
    then the clone's ``HEAD`` — the first that resolves to a commit.
    """
    for candidate in (start_point, f"origin/{start_point}"):
        probe = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "--verify", "--quiet",
             f"{candidate}^{{commit}}"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
        if probe.returncode == 0:
            return candidate
    return "HEAD"


def clone_repo(
    repo_root: Path,
    path: Path,
    *,
    branch: str,
    create: bool,
    start_point: str,
) -> "tuple[int, str]":
    """Clone ``repo_root`` to ``path`` and land ``branch`` inside the clone.

    Two-phase because a clone is an independent repo with no main-tree
    co-checkout conflict, so the worktree ``-b`` rationale does not apply:
    (1) ``git clone <repo_root> <path>`` — on non-zero rc return ``(rc, tail)``
    immediately, never attempting the switch; (2) inside the clone, either
    ``git -C <path> switch -c <branch> <start>`` (``create=True``, new branch
    off ``start`` — ``start_point`` resolved against the clone's refs by
    :func:`_resolve_start_in_clone`, since a fresh clone has only one local
    branch) or ``git -C <path> switch <branch>``
    (``create=False``, DWIM onto the cloned ``origin/<branch>``). Never uses
    ``git clone -b`` — it fails for a not-yet-existing branch. The ``create``
    keyword is the new-vs-existing discriminator, mirroring ``worktree_add``.
    Returns ``(rc, stderr-tail)`` from whichever phase ran last; never raises.
    """
    clone = subprocess.run(
        ["git", "clone", "--quiet", str(repo_root), str(path)],
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if clone.returncode != 0:
        return clone.returncode, clone.stderr.strip()
    if create:
        switch_argv = [
            "git",
            "-C",
            str(path),
            "switch",
            "--quiet",
            "-c",
            branch,
            _resolve_start_in_clone(path, start_point),
        ]
    else:
        switch_argv = ["git", "-C", str(path), "switch", "--quiet", branch]
    switch = subprocess.run(
        switch_argv,
        cwd=repo_root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    return switch.returncode, switch.stderr.strip()
