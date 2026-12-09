#!/usr/bin/env python3
"""Cut a release commit: derive the next version from the pending changelog fragments.

    uv run scripts/release.py [--minor | --patch] [--no-fragment-ok N] [--dry-run]
    uv run scripts/release.py --publish [--remote NAME] [--dry-run]
    uv run scripts/release.py --check-fragment BASE

Runs the release-commit step of docs/RELEASING.md; --publish tags and pushes
an already merged release on main and, for a GitHub destination, creates the
tag's GitHub release from its changelog section. Release preparation restores its four paths
to HEAD on failure before the commit. Publication preserves local tags on failure.

The fragment parse mirrors scriv's markdown parser because scriv consumes the
fragments; after `scriv collect`, its output categories are compared with the
derived ones, so a parser drift fails the release instead of mis-numbering it.
Not mirrored: scriv's `scriv-insert-here` start marker, which fragments do not
carry; a fragment that does is caught by that same comparison.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Callable, Sequence
from pathlib import Path

MAJOR_CATEGORIES = ("Breaking",)
MINOR_CATEGORIES = ("Added", "Changed", "Deprecated", "Removed")
PATCH_CATEGORIES = ("Fixed", "Security")
FRAGMENT_DIR = "changelog.d"
SHIPPED_PREFIX = "plan_tool/"
INSTALLED_SKILL_FILES = frozenset({
    "integrations/claude/SKILL.md",
    "integrations/codex/SKILL.md",
    "integrations/cursor/SKILL.md",
    "integrations/shared/DIRECTIVES.md",
})
MERGE_SUBJECT_RE = re.compile(r"^Merged in .+ \(pull request #(\d+)\)$")
NO_CHANGELOG_RE = re.compile(r"^No-changelog:[ \t]*\S", re.M)
RELEASE_PATHS = ("pyproject.toml", "uv.lock", "CHANGELOG.md", FRAGMENT_DIR)
VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
VERSION_LINE_RE = re.compile(r'^version\s*=\s*"[^"]*"\s*(?:#.*)?$')
TABLE_RE = re.compile(r"^\[\[?[A-Za-z0-9_.-]+\]\]?\s*(?:#.*)?$")
ANCHOR_RE = re.compile(r"^<a id='changelog-[^']*'></a>$")
GITHUB_URL_RE = re.compile(
    r"^(?:git@github\.com:|ssh://git@github\.com/|https://github\.com/)([^/]+/[^/]+?)(?:\.git)?/?$"
)

ToolRunner = Callable[[Sequence[str], Path], None]


class ReleaseError(Exception):
    pass


def _git(root: Path, *args: str) -> str:
    try:
        proc = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    except FileNotFoundError:
        raise ReleaseError("'git' is not on PATH") from None
    if proc.returncode != 0:
        raise ReleaseError(f"git {args[0]} failed: {proc.stderr.strip()}")
    return proc.stdout


def _git_ok(root: Path, *args: str) -> bool:
    return subprocess.run(["git", *args], cwd=root, capture_output=True).returncode == 0


def run_tool(argv: Sequence[str], cwd: Path) -> None:
    try:
        proc = subprocess.run(list(argv), cwd=cwd)
    except FileNotFoundError:
        raise ReleaseError(f"{argv[0]!r} is not on PATH") from None
    if proc.returncode != 0:
        raise ReleaseError(f"`{' '.join(argv)}` exited {proc.returncode}")


def fragment_sections(text: str) -> list[str | None]:
    """Section titles scriv sees in one fragment; None marks text before any heading."""
    titles: list[str | None] = []
    in_comment = False
    section_mark: str | None = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if in_comment:
            in_comment = not re.search(r"-->$", line)
            continue
        if re.search(r"^\s*<!--.*-->$", line) or re.search(r"""^<a id=(['"])[-.\w]+\1></a>$""", line):
            continue
        if re.search(r"^\s*<!--", line):
            in_comment = True
            continue
        if re.search(r"^#+ ", line) and (section_mark is None or line.startswith(section_mark)):
            titles.append(line.split(maxsplit=1)[1])
            section_mark = line.partition(" ")[0] + " "
        elif line and section_mark is None and None not in titles:
            titles.append(None)
    return titles


def fragment_paths(root: Path) -> list[Path]:
    """The files scriv collects: `*.rst` and `*.md` in the fragment directory, minus `README.*`."""
    directory = root / FRAGMENT_DIR
    found = [p for pattern in ("*.rst", "*.md") for p in directory.glob(pattern)]
    return sorted(p for p in found if not p.match("README.*"))


def derive(fragments: dict[str, list[str | None]]) -> tuple[str, dict[str, list[str]]]:
    """The bump ("major", "minor" or "patch") and which fragments carry each category."""
    known = MAJOR_CATEGORIES + MINOR_CATEGORIES + PATCH_CATEGORIES
    by_category: dict[str, list[str]] = {}
    for name, titles in fragments.items():
        if not titles:
            raise ReleaseError(f"{name} has no category heading; use one of {', '.join(known)}")
        for title in titles:
            if title is None:
                raise ReleaseError(f"{name} has text before its first category heading")
            if title not in known:
                raise ReleaseError(f"{name} has unknown category {title!r}; use one of {', '.join(known)}")
            if name not in by_category.setdefault(title, []):
                by_category[title].append(name)
    if any(c in by_category for c in MAJOR_CATEGORIES):
        bump = "major"
    else:
        bump = "minor" if any(c in by_category for c in MINOR_CATEGORIES) else "patch"
    return bump, by_category


def next_version(current: tuple[int, int, int], bump: str) -> str:
    major, minor, patch = current
    if bump == "major":
        return f"{major + 1}.0.0"
    if bump == "minor":
        return f"{major}.{minor + 1}.0"
    if bump == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise ReleaseError(f"unknown release bump {bump!r}")


def set_project_version(text: str, new: str) -> str:
    """Replace the `version` line under `[project]`; the caller re-reads the result."""
    lines = text.splitlines(keepends=True)
    in_project = False
    for i, line in enumerate(lines):
        stripped = line.strip()
        if TABLE_RE.match(stripped):
            in_project = stripped.split("#")[0].strip() == "[project]"
        elif in_project and VERSION_LINE_RE.match(line.rstrip("\r\n")):
            lines[i] = re.sub(r'"[^"]*"', f'"{new}"', line, count=1)
            return "".join(lines)
    raise ReleaseError('no `version = "..."` line under [project] in pyproject.toml')


def github_repository(destination: str) -> str | None:
    """`owner/repo` for a github.com push URL, else None (no GitHub release step)."""
    match = GITHUB_URL_RE.match(destination)
    return match.group(1) if match else None


def release_notes(changelog: str, version: str) -> str:
    """The body of `version`'s changelog section, without its anchor and heading."""
    lines = changelog.splitlines()
    try:
        start = lines.index(f"<a id='changelog-{version}'></a>")
    except ValueError:
        raise ReleaseError(f"CHANGELOG.md has no `changelog-{version}` section") from None
    body: list[str] = []
    for line in lines[start + 2 :]:
        if ANCHOR_RE.match(line):
            break
        body.append(line)
    return "\n".join(body).strip() + "\n"


def _gh(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(["gh", *args], cwd=root, capture_output=True, text=True)
    except FileNotFoundError:
        raise ReleaseError("'gh' is not on PATH") from None


def ensure_github_release(root: Path, repository: str, tag: str, notes: str, *, dry_run: bool) -> None:
    """Create `tag`'s GitHub release once; an existing release is left as it is."""
    manual = f"gh release create {tag} -R {repository} --title {tag} --notes-file <notes> --verify-tag"
    if dry_run:
        print(f"Ensure GitHub release {tag} on {repository}")
        return
    try:
        if _gh(root, "release", "view", tag, "-R", repository).returncode == 0:
            print(f"GitHub release {tag} already exists on {repository}")
            return
        with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8") as handle:
            handle.write(notes)
            handle.flush()
            created = _gh(
                root, "release", "create", tag, "-R", repository,
                "--title", tag, "--notes-file", handle.name, "--verify-tag",
            )
    except ReleaseError as exc:
        raise ReleaseError(f"{tag} is published but its GitHub release is not ({exc}); run: {manual}") from None
    if created.returncode != 0:
        raise ReleaseError(
            f"{tag} is published but creating its GitHub release failed: {created.stderr.strip()}; "
            f"fix the cause and re-run --publish, or run: {manual}"
        )
    print(f"Created GitHub release {tag} on {repository}")


def needs_fragment(files: Sequence[str], messages: str) -> bool:
    """Require release notes for changes to the package or installed skill."""
    fragment = any(f.startswith(f"{FRAGMENT_DIR}/") and f != f"{FRAGMENT_DIR}/README.md" for f in files)
    return (
        any(f.startswith(SHIPPED_PREFIX) or f in INSTALLED_SKILL_FILES for f in files)
        and not fragment
        and not NO_CHANGELOG_RE.search(messages)
    )


def check_branch_fragment(root: Path, base: str) -> None:
    """Check the fragment requirement against the pull request base."""
    files = _git(root, "diff", "--name-only", f"{base}...HEAD").splitlines()
    messages = _git(root, "log", "--first-parent", f"{base}..HEAD", "--format=%B")
    if needs_fragment(files, messages):
        raise ReleaseError(
            f"this branch changes {SHIPPED_PREFIX} or installed skill files "
            f"but adds no {FRAGMENT_DIR}/ fragment; add one "
            f"({FRAGMENT_DIR}/README.md), or put `No-changelog: <reason>` in a commit message when the change "
            "has no user-visible effect"
        )


def unfragmented_prs(root: Path, tag: str, acknowledged: Sequence[int]) -> list[str]:
    """Merged pull requests since `tag` with uncovered package or skill changes.

    The binary fact checked is path presence; whether a change is user-visible is
    left to the author, who acknowledges a deliberate omission by PR number.
    """
    log = _git(root, "log", "--first-parent", "--merges", "--format=%H%x09%s", f"refs/tags/{tag}..HEAD")
    flagged = []
    for line in log.splitlines():
        sha, _, subject = line.partition("\t")
        match = MERGE_SUBJECT_RE.match(subject)
        if not match or int(match[1]) in acknowledged:
            continue
        files = _git(root, "diff", "--name-only", f"{sha}^1", sha).splitlines()
        messages = _git(root, "log", "--first-parent", f"{sha}^1..{sha}^2", "--format=%B")
        if needs_fragment(files, messages):
            flagged.append(f"#{match[1]} {subject}")
    return flagged


def collected_titles(changelog: str, version: str) -> list[str]:
    """Category headings in the section scriv wrote for `version`, bounded by scriv's anchors."""
    lines = changelog.splitlines()
    try:
        start = lines.index(f"<a id='changelog-{version}'></a>")
    except ValueError:
        raise ReleaseError(f"scriv wrote no `changelog-{version}` section into CHANGELOG.md") from None
    titles: list[str] = []
    for line in lines[start + 1 :]:
        if ANCHOR_RE.match(line):
            break
        if line.startswith("### "):
            titles.append(line[4:].strip())
    return titles


def check_collected(root: Path, version: str, by_category: dict[str, list[str]]) -> None:
    left = fragment_paths(root)
    if left:
        raise ReleaseError(f"scriv left fragments behind: {', '.join(p.name for p in left)}")
    got = set(collected_titles((root / "CHANGELOG.md").read_text(encoding="utf-8"), version))
    if got != set(by_category):
        raise ReleaseError(
            f"scriv collected categories {sorted(got)} but the fragments parse as "
            f"{sorted(by_category)}; the bump may be wrong"
        )


def _read_version(root: Path) -> tuple[str, tuple[int, int, int], tuple[str, ...]]:
    try:
        data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ReleaseError(f"cannot read pyproject.toml: {exc}") from None
    current = data.get("project", {}).get("version", "")
    match = VERSION_RE.match(current)
    if not match:
        raise ReleaseError(f"[project].version {current!r} is not X.Y.Z; cut this release by hand")
    return current, tuple(int(g) for g in match.groups()), tuple(
        data.get("tool", {}).get("scriv", {}).get("categories", ())
    )


def cut(
    root: Path,
    *,
    force_minor: bool,
    dry_run: bool,
    force_patch: bool = False,
    tool: ToolRunner = run_tool,
    acknowledged: Sequence[int] = (),
) -> int:
    if force_minor and force_patch:
        raise ReleaseError("--minor and --patch cannot be combined")
    current, parts, configured = _read_version(root)
    if set(configured) != set(MAJOR_CATEGORIES + MINOR_CATEGORIES + PATCH_CATEGORIES):
        raise ReleaseError(
            f"[tool.scriv].categories {list(configured)} differ from the categories this script maps to a bump"
        )
    if _git(root, "status", "--porcelain").strip():
        raise ReleaseError("uncommitted changes (untracked files count); commit or stash them first")
    if not _git_ok(root, "symbolic-ref", "--quiet", "HEAD"):
        raise ReleaseError("HEAD is detached; check out a release branch first")
    if _git(root, "symbolic-ref", "--short", "HEAD").strip() == "main":
        raise ReleaseError("on main; cut the release on a branch off main and open a pull request")
    if not _git_ok(root, "rev-parse", "--verify", "--quiet", f"refs/tags/v{current}"):
        raise ReleaseError(f"no tag v{current}: the current version is unreleased; cut it by hand")
    if not _git_ok(root, "merge-base", "--is-ancestor", f"refs/tags/v{current}", "HEAD"):
        raise ReleaseError(f"tag v{current} is not an ancestor of HEAD; branch from a commit that contains it")
    flagged = unfragmented_prs(root, f"v{current}", acknowledged)
    if flagged:
        raise ReleaseError(
            f"merged pull requests changed {SHIPPED_PREFIX} or installed skill files "
            f"with no fragment since v{current}:\n  "
            + "\n  ".join(flagged)
            + f"\nadd a fragment for each on a branch and merge it first, or pass --no-fragment-ok N when the change"
            " has no user-visible effect (docs/RELEASING.md)"
        )
    paths = fragment_paths(root)
    if not paths:
        raise ReleaseError(f"no fragments in {FRAGMENT_DIR}/: nothing to release")

    for path in paths:
        if path.suffix != ".md":
            raise ReleaseError(f"{path.name} is not a Markdown fragment; the script reads .md fragments only")
    bump, by_category = derive({p.name: fragment_sections(p.read_text(encoding="utf-8")) for p in paths})
    if force_patch and "Breaking" in by_category:
        raise ReleaseError("--patch cannot override Breaking fragments")
    pre_one_breaking = parts[0] == 0 and bump == "major"
    if pre_one_breaking:
        bump = "minor"
    raised = force_minor and bump == "patch"
    if raised:
        bump = "minor"
    if force_patch:
        bump = "patch"
    new = next_version(parts, bump)
    if _git_ok(root, "rev-parse", "--verify", "--quiet", f"refs/tags/v{new}"):
        raise ReleaseError(f"tag v{new} already exists, so v{current} is not the latest release; check the tags")

    reason = " (selected by --patch)" if force_patch else " (raised by --minor)" if raised else ""
    print(f"{current} (tag v{current}) -> {new}: {bump}{reason}")
    if pre_one_breaking:
        print("  Breaking changes before 1.0 use a minor bump.")
    for category in MAJOR_CATEGORIES + MINOR_CATEGORIES + PATCH_CATEGORIES:
        if category in by_category:
            print(f"  {category:<10} {', '.join(by_category[category])}")
    if dry_run:
        return 0

    pyproject = root / "pyproject.toml"
    try:
        pyproject.write_text(set_project_version(pyproject.read_text(encoding="utf-8"), new), encoding="utf-8")
        if _read_version(root)[0] != new:
            raise ReleaseError(f"pyproject.toml does not read back as version {new}")
        tool(["uv", "lock"], root)
        if _git(root, "diff", "--numstat", "--", "uv.lock").split()[:2] != ["1", "1"]:
            raise ReleaseError("`uv lock` did not change exactly plan-tool's own version line in uv.lock; commit that lock update first")
        tool(["uvx", "scriv", "collect", "--no-edit", "--no-add"], root)
        check_collected(root, new, by_category)
        _git(root, "add", "--", *RELEASE_PATHS)
        _git(root, "commit", "-q", "-m", f"Release {new}")
    except BaseException:
        if _git_ok(root, "restore", "--source=HEAD", "--staged", "--worktree", "--", *RELEASE_PATHS):
            print(f"release: restored {', '.join(RELEASE_PATHS)} to HEAD", file=sys.stderr)
        else:
            print(
                f"release: could NOT restore {', '.join(RELEASE_PATHS)}; run "
                f"`git restore --source=HEAD --staged --worktree -- {' '.join(RELEASE_PATHS)}` before retrying",
                file=sys.stderr,
            )
        raise
    print(
        f"\nCommitted Release {new}. Push this branch and open a pull request; after it merges,\n"
        f"run `uv run scripts/release.py --publish` on updated main with the maintainer's go-ahead (docs/RELEASING.md)."
    )
    return 0


def publish(root: Path, *, remote: str, dry_run: bool) -> int:
    """Publish only the current merged release tag to one remote destination."""
    current, _, _ = _read_version(root)
    tag = f"v{current}"
    ref = f"refs/tags/{tag}"
    if _git(root, "status", "--porcelain").strip():
        raise ReleaseError("uncommitted changes; publish from a clean main branch")
    if not _git_ok(root, "symbolic-ref", "--quiet", "HEAD") or _git(
        root, "symbolic-ref", "--short", "HEAD"
    ).strip() != "main":
        raise ReleaseError("publish requires the merged release on main")
    head = _git(root, "rev-parse", "HEAD").strip()
    destinations = _git(root, "remote", "get-url", "--push", "--all", remote).splitlines()
    if len(destinations) != 1:
        raise ReleaseError("publish requires one push destination; publish each host separately")
    destination = destinations[0]
    if destination.startswith("-"):
        raise ReleaseError("invalid push destination")
    remote_main = dict(
        reversed(line.split()) for line in _git(root, "ls-remote", destination, "refs/heads/main").splitlines()
    )
    if remote_main.get("refs/heads/main") != head:
        raise ReleaseError("HEAD must equal the destination's main; fetch and update main first")
    try:
        lock = tomllib.loads((root / "uv.lock").read_text(encoding="utf-8"))
        versions = [p.get("version") for p in lock.get("package", []) if p.get("name") == "plan-tool"]
        notes = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ReleaseError(f"cannot read release artifacts: {exc}") from None
    if versions != [current] or f"<a id='changelog-{current}'></a>" not in notes:
        raise ReleaseError("package version, lockfile and changelog must describe the same release")
    if fragment_paths(root):
        raise ReleaseError("pending fragments: publish the release before further changes")
    if _git_ok(root, "show-ref", "--verify", "--quiet", ref):
        if _git(root, "rev-parse", f"{ref}^{{}}").strip() != head:
            raise ReleaseError(f"local {tag} points elsewhere; no tag is overwritten")
    existing = dict(
        reversed(line.split()) for line in _git(root, "ls-remote", destination, ref, f"{ref}^{{}}").splitlines()
    )
    target = existing.get(f"{ref}^{{}}", existing.get(ref))
    repository = github_repository(destination)
    if target is not None:
        if target != head:
            raise ReleaseError(f"remote {tag} points elsewhere; no tag is overwritten")
        print(f"{tag} already published at {head}")
        # A retry after the tag pushed but the release step failed completes it.
        if repository is not None:
            ensure_github_release(root, repository, tag, release_notes(notes, current), dry_run=dry_run)
        return 0
    print(f"Publish {tag} at {head} to {remote}")
    if dry_run:
        if repository is not None:
            ensure_github_release(root, repository, tag, release_notes(notes, current), dry_run=True)
        return 0
    if not _git_ok(root, "show-ref", "--verify", "--quiet", ref):
        _git(root, "tag", "-a", tag, head, "-m", f"plan-tool {current}")
    # Preserve the local tag if push or read-back fails; retries re-check both ends.
    _git(root, "push", destination, f"{ref}:{ref}")
    published = dict(
        reversed(line.split()) for line in _git(root, "ls-remote", destination, ref, f"{ref}^{{}}").splitlines()
    )
    if published.get(f"{ref}^{{}}", published.get(ref)) != head:
        raise ReleaseError(f"cannot verify remote {tag}; inspect the destination before retrying")
    print(f"Verified {tag} at {head} on {remote}")
    if repository is not None:
        ensure_github_release(root, repository, tag, release_notes(notes, current), dry_run=False)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prepare a release commit or publish a merged release tag.")
    parser.add_argument(
        "--publish",
        action="store_true",
        help="tag and push the merged current release on main; on a GitHub remote, also create its GitHub release",
    )
    parser.add_argument("--remote", default=None, help="publication remote (default: origin)")
    bump_flags = parser.add_mutually_exclusive_group()
    bump_flags.add_argument("--minor", action="store_true", help="raise a patch bump to a minor bump")
    bump_flags.add_argument(
        "--patch", action="store_true", help="select a patch release unless a fragment declares Breaking"
    )
    parser.add_argument("--dry-run", action="store_true", help="preview preparation or publication without changing anything")
    parser.add_argument(
        "--no-fragment-ok",
        type=int,
        action="append",
        default=[],
        metavar="N",
        help="acknowledge merged pull request #N as a package or skill change that needs no fragment (repeatable)",
    )
    parser.add_argument(
        "--check-fragment",
        metavar="BASE",
        help="check that this branch's diff against BASE carries a fragment or a `No-changelog:` line; changes nothing",
    )
    args = parser.parse_args(argv)
    if args.check_fragment and (args.publish or args.minor or args.patch or args.dry_run or args.remote or args.no_fragment_ok):
        parser.error("--check-fragment takes no other option")
    if args.publish and args.no_fragment_ok:
        parser.error("--no-fragment-ok applies to release preparation, not --publish")
    if args.publish and (args.minor or args.patch):
        parser.error("--publish cannot be combined with --minor or --patch")
    if args.remote is not None and not args.publish:
        parser.error("--remote requires --publish")
    try:
        root = Path(_git(Path.cwd(), "rev-parse", "--show-toplevel").strip())
        if args.check_fragment:
            check_branch_fragment(root, args.check_fragment)
            print(f"fragment check: ok against {args.check_fragment}")
            return 0
        if args.publish:
            return publish(root, remote=args.remote or "origin", dry_run=args.dry_run)
        return cut(
            root,
            force_minor=args.minor,
            force_patch=args.patch,
            dry_run=args.dry_run,
            acknowledged=args.no_fragment_ok,
        )
    except ReleaseError as exc:
        print(f"release: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
