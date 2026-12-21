"""Guards for the pull-request test-suite skip in ``bitbucket-pipelines.yml``.

A pull request that touches none of the step's ``includePaths`` skips the suite,
so the list must cover every repository file a test reads. These tests assert
binary facts only: ``main`` runs the suite unconditionally, a path a test names
literally is covered, and a documentation-only path is not.

The literal-path scan is a floor, not a proof: a test that builds a path from
parts (``root / "docs" / "ITERATION.md"``) is invisible to it, so the list also
carries those files by hand. ``main`` always runs the full suite and is the
backstop for anything the scan misses.
"""

from __future__ import annotations

import os
import re
from pathlib import Path, PurePosixPath

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
PIPELINES = REPO_ROOT / "bitbucket-pipelines.yml"

# A quoted repo-relative path to a document or config file.
_LITERAL_PATH = re.compile(
    r"""["']((?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.(?:md|json|toml|yml|yaml|txt|cfg))["']"""
)
# Paths covered by their own entries (code and test trees) need no listing here.
_SELF_COVERED_PREFIXES = ("tests/", "plan_tool/")


@pytest.fixture(scope="module")
def pipelines() -> dict:
    return yaml.safe_load(PIPELINES.read_text(encoding="utf-8"))


def _pr_test_step(pipelines: dict) -> dict:
    parallel = pipelines["pipelines"]["pull-requests"]["**"][0]["parallel"]
    (step,) = [s["step"] for s in parallel if s["step"]["name"] == "Test suite"]
    return step


def _include_paths(pipelines: dict) -> list[str]:
    return _pr_test_step(pipelines)["condition"]["changesets"]["includePaths"]


def _is_file_exact_case(relative: str) -> bool:
    """True when *relative* names a file with this exact spelling.

    ``Path.is_file`` is case-insensitive on macOS, so a fixture literal such as
    ``Readme.md`` would otherwise resolve to the real ``README.md``.
    """
    current = REPO_ROOT
    parts = relative.split("/")
    for index, part in enumerate(parts):
        if part not in os.listdir(current):
            return False
        current = current / part
        if index < len(parts) - 1 and not current.is_dir():
            return False
    return current.is_file()


def _covered(path: str, include_paths: list[str]) -> bool:
    return any(PurePosixPath(path).full_match(pattern) for pattern in include_paths)


def test_main_runs_the_suite_unconditionally(pipelines: dict) -> None:
    """``main`` is the backstop for any document the path list misses, so its
    test step must never carry a ``condition``."""
    (entry,) = pipelines["pipelines"]["branches"]["main"]
    assert entry["step"]["name"] == "Test suite"
    assert "condition" not in entry["step"]


def test_pull_request_test_step_runs_the_same_script_as_main(pipelines: dict) -> None:
    (entry,) = pipelines["pipelines"]["branches"]["main"]
    assert _pr_test_step(pipelines)["script"] == entry["step"]["script"]


def test_every_repo_file_a_test_names_literally_is_covered(pipelines: dict) -> None:
    """A test that reads a repository document must not be skipped when a pull
    request changes only that document."""
    include_paths = _include_paths(pipelines)
    uncovered: dict[str, str] = {}
    for test_file in sorted((REPO_ROOT / "tests").rglob("*.py")):
        if test_file == Path(__file__).resolve():
            continue  # this file names its own carve-out example
        text = test_file.read_text(encoding="utf-8", errors="ignore")
        for match in _LITERAL_PATH.finditer(text):
            relative = match.group(1)
            if relative.startswith(_SELF_COVERED_PREFIXES):
                continue
            if not _is_file_exact_case(relative):
                continue
            if not _covered(relative, include_paths):
                uncovered.setdefault(relative, str(test_file.relative_to(REPO_ROOT)))
    assert not uncovered, (
        "tests name repository files that a documentation-only pull request "
        "could change without running the suite; add them to includePaths in "
        f"bitbucket-pipelines.yml: {uncovered}"
    )


@pytest.mark.parametrize(
    "path",
    [
        "plan_tool/cli/review_cmd.py",
        "tests/test_review_walk.py",
        "pyproject.toml",
        "bitbucket-pipelines.yml",
        "DATA_CONTRACT.md",
        "docs/cli/detail.md",
        "docs/ITERATION.md",
    ],
)
def test_suite_inputs_are_covered(pipelines: dict, path: str) -> None:
    assert _covered(path, _include_paths(pipelines))


def test_a_documentation_only_path_is_not_covered(pipelines: dict) -> None:
    """The deliberate carve-out: without it the skip never fires and the rule is
    dead. A handoff note is neither read by a test nor executed."""
    assert not _covered("handoffs/README.md", _include_paths(pipelines))
