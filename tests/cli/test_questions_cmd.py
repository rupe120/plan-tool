"""Tests for the read-only ``plan-tool questions`` command."""

from __future__ import annotations

import argparse
from pathlib import Path

import pytest

from plan_tool.capability_catalog import check_capabilities
from plan_tool.cli.app import main
from plan_tool.cli.questions_cmd import cmd_questions
from tests.test_questions import _manifest, _mass, _save

DUE_WITH_CHECK = (
    "## Q1 — Is the step count shrinking?\n\n"
    "Added: 2026-01-01\nWhy ask: x\nStatus: open\n"
    "Revisit: 2026-03-10\nCheck: step-count since 2026-03-01\nBacklog: #540\n"
)
DUE_NO_CHECK = (
    "## Q2 — Does anyone read this?\n\n"
    "Status: open\nRevisit: 2026-03-10\nCheck: none\nBacklog: #545\n"
)
UNDUE = (
    "## Q3 — Later question\n\n"
    "Status: open\nRevisit: 2099-01-01\nCheck: none\nBacklog: none\n"
)
UNTRACKED = "## Q4 — Untracked\n\nStatus: open\n"
MALFORMED = "## Q5 — Bad check\n\nStatus: open\nRevisit: 2026-03-10\nCheck: vibes\n"


def _repo(tmp_path: Path, *sections: str) -> Path:
    (tmp_path / ".git").mkdir()
    (tmp_path / "QUESTIONS.md").write_text("# Open questions\n\n" + "\n".join(sections), encoding="utf-8")
    return tmp_path


def _run(root: Path, capsys, *extra: str):
    rc = main(["--repo-root", str(root), "questions", "--today", "2026-03-15", *extra])
    return rc, capsys.readouterr()


@pytest.mark.integration
class TestQuestionsEndToEnd:
    def test_due_question_is_listed_with_id_text_backlog_and_numbers(self, tmp_path, capsys):
        root = _repo(tmp_path, DUE_WITH_CHECK)
        _manifest(root, "demo")
        _save(root, "demo", (2026, 3, 5), mass=_mass(4))
        rc, out = _run(root, capsys)
        assert rc == 0
        assert "Q1: Is the step count shrinking? (Backlog: #540)" in out.out
        assert "demo" in out.out and "first=4" in out.out and "latest=4" in out.out

    def test_undue_question_is_counted_and_not_listed(self, tmp_path, capsys):
        root = _repo(tmp_path, UNDUE, UNTRACKED, DUE_NO_CHECK)
        rc, out = _run(root, capsys)
        assert rc == 0
        assert "Q3" not in out.out
        assert "1 not yet due" in out.out

    def test_zero_undue_is_stated_explicitly(self, tmp_path, capsys):
        root = _repo(tmp_path, DUE_NO_CHECK)
        _, out = _run(root, capsys)
        assert "0 not yet due" in out.out

    def test_check_none_question_is_printed_as_needing_a_person_with_no_number(self, tmp_path, capsys):
        root = _repo(tmp_path, DUE_NO_CHECK)
        _, out = _run(root, capsys)
        assert "Q2: Does anyone read this? (Backlog: #545)" in out.out
        assert "no check; needs a person" in out.out
        assert "plan(s) matched" not in out.out

    def test_malformed_section_is_reported_with_exit_zero(self, tmp_path, capsys):
        root = _repo(tmp_path, MALFORMED, "## Q6 — missing status\n")
        rc, out = _run(root, capsys)
        assert rc == 0, "a malformed question never changes the exit code"
        assert "Malformed (2)" in out.out
        assert "Q5 (line" in out.out and "Q6 (line" in out.out

    def test_absent_questions_file_prints_a_statement_and_exits_zero(self, tmp_path, capsys):
        (tmp_path / ".git").mkdir()
        rc, out = _run(tmp_path, capsys)
        assert rc == 0
        assert "QUESTIONS.md is absent at" in out.out

    def test_unreadable_manifest_exits_nonzero_with_an_error_line(self, tmp_path, capsys):
        root = _repo(tmp_path, DUE_WITH_CHECK)
        (root / ".plan-tool").mkdir()
        (root / ".plan-tool" / "plans.json").write_text("{not json", encoding="utf-8")
        rc, out = _run(root, capsys)
        assert rc == 1
        assert "error: plan manifest rejected" in out.err

    @pytest.mark.parametrize("body", ["[]", '"oops"'])
    def test_non_object_manifest_is_one_error_line_not_a_traceback(self, tmp_path, capsys, body):
        root = _repo(tmp_path, DUE_WITH_CHECK)
        (root / ".plan-tool").mkdir()
        (root / ".plan-tool" / "plans.json").write_text(body, encoding="utf-8")
        rc, out = _run(root, capsys)
        assert rc == 1
        assert "top-level must be a JSON object" in out.err or "top-level must be a JSON object" in out.out
        assert "Traceback" not in out.err

    def test_manifest_failure_still_prints_the_other_questions_and_the_malformed_list(
        self, tmp_path, capsys
    ):
        root = _repo(tmp_path, DUE_WITH_CHECK, DUE_NO_CHECK, MALFORMED)
        (root / ".plan-tool").mkdir()
        (root / ".plan-tool" / "plans.json").write_text("{not json", encoding="utf-8")
        rc, out = _run(root, capsys)
        assert rc == 1 and "error: plan manifest rejected" in out.err
        assert "check unavailable" in out.out
        assert "Q2:" in out.out and "Malformed (" in out.out and "not yet due" in out.out

    def test_bad_today_value_is_a_usage_error(self, tmp_path, capsys):
        root = _repo(tmp_path, DUE_NO_CHECK)
        with pytest.raises(SystemExit) as exc:
            main(["--repo-root", str(root), "questions", "--today", "not-a-date"])
        assert exc.value.code != 0

    def test_today_flag_fixes_the_date_used_for_due(self, tmp_path, capsys):
        root = _repo(tmp_path, DUE_NO_CHECK)
        _, early = _run(root, capsys)  # default --today is 2026-03-15 (due)
        assert "Q2:" in early.out
        rc = main(["--repo-root", str(root), "questions", "--today", "2026-03-01"])
        late = capsys.readouterr()
        assert rc == 0 and "Q2:" not in late.out and "1 not yet due" in late.out

    def test_command_writes_nothing_to_the_repository(self, tmp_path, capsys):
        root = _repo(tmp_path, DUE_NO_CHECK, UNDUE, MALFORMED)

        def snapshot():
            return {
                str(p.relative_to(root)): p.read_bytes()
                for p in sorted(root.rglob("*"))
                if p.is_file()
            }

        before = snapshot()
        rc, _ = _run(root, capsys)
        assert rc == 0
        assert snapshot() == before

    def test_questions_is_registered_and_has_a_capability(self):
        repo_root = Path(__file__).resolve().parents[2]
        findings = check_capabilities(repo_root)
        assert not [
            f for f in findings if "questions" in str(f) and ("absent-surface" in str(f) or "orphan-subcommand" in str(f))
        ]


def test_handler_runs_on_a_namespace_missing_the_new_flags(tmp_path, monkeypatch, capsys):
    """Hand-built namespaces lack ``today`` and ``repo_root``; the handler must default both."""
    root = _repo(tmp_path, UNDUE)
    monkeypatch.chdir(root)
    assert cmd_questions(argparse.Namespace()) == 0
    assert "1 not yet due" in capsys.readouterr().out


@pytest.mark.integration
def test_questions_md_that_is_a_directory_is_a_failure_to_run_not_absent(tmp_path, capsys):
    (tmp_path / ".git").mkdir()
    (tmp_path / "QUESTIONS.md").mkdir()
    rc, out = _run(tmp_path, capsys)
    assert rc == 1
    assert "cannot read" in out.err
    assert "absent" not in out.out


@pytest.mark.integration
@pytest.mark.parametrize("value", ["20261130", "2026-W49-1"])
def test_today_flag_accepts_only_yyyy_mm_dd(tmp_path, value):
    (tmp_path / ".git").mkdir()
    with pytest.raises(SystemExit) as exc:
        main(["--repo-root", str(tmp_path), "questions", "--today", value])
    assert exc.value.code == 2


@pytest.mark.integration
def test_open_question_without_revisit_is_counted_explicitly(tmp_path, capsys):
    root = _repo(tmp_path, UNTRACKED)
    rc, out = _run(root, capsys)
    assert rc == 0
    assert "1 open without a revisit date" in out.out


@pytest.mark.integration
def test_no_plans_yet_states_how_many_plans_the_manifest_lists(tmp_path, capsys):
    root = _repo(tmp_path, DUE_WITH_CHECK)
    rc, out = _run(root, capsys)
    assert rc == 0
    assert "no plans yet (the manifest lists 0 plan(s))" in out.out


@pytest.mark.integration
def test_severity_counts_render_as_words_and_an_empty_report_says_zero_findings(tmp_path, capsys):
    sev = DUE_WITH_CHECK.replace("step-count", "findings-by-severity")
    root = _repo(tmp_path, sev)
    _manifest(root, "demo")
    _save(root, "demo", (2026, 3, 5))
    rc, out = _run(root, capsys)
    assert rc == 0
    assert "first=0 findings, latest=0 findings" in out.out
