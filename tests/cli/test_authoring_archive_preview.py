"""The split and merge dry-run previews name the detail bodies a real run archives."""

from __future__ import annotations

from pathlib import Path

import pytest

from plan_tool.cli.authoring import _print_archive_preview


def test_the_preview_lists_each_body_by_repo_relative_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    body = tmp_path / "plan-details" / "p" / "02-core.md"
    _print_archive_preview([body], tmp_path)
    captured = capsys.readouterr()
    out = captured.out + captured.err
    assert "detail bodies archived:" in out
    assert "plan-details/p/02-core.md" in out


def test_the_preview_says_none_rather_than_staying_silent(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # An absent list reads as "unknown"; the line proves the question was asked.
    _print_archive_preview([], tmp_path)
    captured = capsys.readouterr()
    assert "detail bodies archived: none" in captured.out + captured.err
