"""Unit tests for the read-only QUESTIONS.md reader."""

from __future__ import annotations

import builtins
import datetime
import re
from pathlib import Path

from plan_tool import questions
from plan_tool.questions import due_questions, parse_questions, read_questions

TODAY = datetime.date(2026, 12, 30)
REPO_ROOT = Path(__file__).resolve().parent.parent


def section(qid, *lines):
    return "\n".join([f"## {qid} — Is it used?", "", *lines, ""])


def reasons(parsed):
    return [(m.id, m.reason) for m in parsed.malformed]


def test_well_formed_open_section_with_revisit_and_check_parses():
    p = parse_questions(
        section(
            "Q1",
            "Status: open",
            "Revisit: 2026-12-30",
            "Check: audit-rounds since 2026-11-01",
            "Backlog: #540",
        )
    )
    assert p.malformed == ()
    (q,) = p.questions
    assert (q.id, q.heading_line, q.status) == ("Q1", 1, "open")
    assert q.revisit == datetime.date(2026, 12, 30)
    assert (q.check_name, q.check_since) == ("audit-rounds", datetime.date(2026, 11, 1))
    assert q.backlog == "#540"


def test_section_ends_at_next_h2_and_ignores_unrelated_heading():
    text = section("Q1", "Status: open") + "## Rules\n\nRevisit: 2026-01-01\nCheck: none\n"
    p = parse_questions(text)
    assert p.malformed == ()
    assert [q.id for q in p.questions] == ["Q1"]
    assert p.questions[0].revisit is None  # labels under ## Rules are not read


def test_untracked_section_without_revisit_is_never_due_and_not_malformed():
    p = parse_questions(section("Q1", "Status: open"))
    assert p.malformed == ()
    assert due_questions(p, TODAY) == []


def test_answered_question_with_past_revisit_date_is_never_due():
    for status in ("answered", "promoted to #12"):
        p = parse_questions(section("Q1", f"Status: {status}", "Revisit: 2020-01-01", "Check: none"))
        assert p.malformed == ()
        assert due_questions(p, TODAY) == []


def test_due_on_today_and_earlier_but_not_future():
    def due(date):
        p = parse_questions(section("Q1", "Status: open", f"Revisit: {date}", "Check: none"))
        return bool(due_questions(p, TODAY))

    assert due("2026-12-29") and due("2026-12-30")
    assert not due("2026-12-31")


def test_check_none_is_accepted_without_a_number():
    p = parse_questions(section("Q1", "Status: open", "Revisit: 2026-12-30", "Check: none"))
    assert p.malformed == ()
    assert p.questions[0].check_name == "none"
    assert len(due_questions(p, TODAY)) == 1


def test_event_style_trigger_is_refused():
    p = parse_questions(
        section("Q1", "Status: open", "Revisit: after the next release", "Check: none")
    )
    assert [m.id for m in p.malformed] == ["Q1"]
    assert p.questions == ()
    assert due_questions(p, TODAY) == []


def test_invalid_calendar_and_short_dates_are_malformed():
    for bad in ("2026-13-01", "2026-1-5"):
        p = parse_questions(section("Q1", "Status: open", f"Revisit: {bad}", "Check: none"))
        assert p.questions == () and p.malformed


def test_unknown_check_name_is_malformed_and_never_returned_as_runnable():
    p = parse_questions(section("Q1", "Status: open", "Revisit: 2026-12-30", "Check: make-coffee"))
    assert p.questions == ()
    assert p.malformed[0].id == "Q1"


def test_non_date_since_is_malformed():
    p = parse_questions(
        section("Q1", "Status: open", "Revisit: 2026-12-30", "Check: audit-rounds since last week")
    )
    assert p.questions == () and p.malformed


def test_none_with_since_is_malformed():
    p = parse_questions(
        section("Q1", "Status: open", "Revisit: 2026-12-30", "Check: none since 2026-11-01")
    )
    assert p.questions == () and p.malformed


def test_revisit_without_check_and_check_without_revisit_are_malformed():
    a = parse_questions(section("Q1", "Status: open", "Revisit: 2026-12-30"))
    b = parse_questions(section("Q1", "Status: open", "Check: none"))
    for p in (a, b):
        assert p.questions == () and [m.id for m in p.malformed] == ["Q1"]


def test_missing_status_is_malformed_by_id():
    p = parse_questions(section("Q7", "Added: 2026-11-30"))
    assert p.questions == ()
    assert [m.id for m in p.malformed] == ["Q7"]


def test_repeated_label_is_malformed():
    for label in ("Status: open", "Revisit: 2026-12-30"):
        p = parse_questions(
            section("Q1", "Status: open", "Revisit: 2026-12-30", "Check: none", label)
        )
        assert p.questions == ()
        assert any("repeated label" in r for _, r in reasons(p))


def test_unparseable_status_and_backlog_value_are_malformed():
    assert parse_questions(section("Q1", "Status: done")).questions == ()
    assert parse_questions(section("Q1", "Status: open", "Backlog: soon")).questions == ()
    assert parse_questions(section("Q1", "Status: open", "Backlog:")).questions == ()
    for ok in ("#540", "none"):
        p = parse_questions(section("Q1", "Status: open", f"Backlog: {ok}"))
        assert p.malformed == () and p.questions[0].backlog == ok


def test_repeated_question_id_is_malformed():
    p = parse_questions(section("Q1", "Status: open") + section("Q1", "Status: open"))
    assert [q.id for q in p.questions] == ["Q1"]
    assert reasons(p) == [("Q1", "repeated question id")]


def test_near_miss_heading_variants_are_reported_with_line_number():
    text = "# Open questions\n\n## Q1 - hyphen\nStatus: open\n\n## Q2: colon\nStatus: open\n"
    p = parse_questions(text)
    assert p.questions == ()
    assert [(m.id, m.line) for m in p.malformed] == [(None, 3), (None, 6)]


def test_h2_not_starting_q_digit_is_not_a_question():
    p = parse_questions("## Questions\n\n## Quarterly notes\nStatus: open\n")
    assert p.questions == () and p.malformed == ()


def test_indented_label_line_is_not_a_label():
    p = parse_questions(section("Q1", "  Status: open"))
    assert p.questions == ()
    assert [m.id for m in p.malformed] == ["Q1"]  # still missing Status:


def test_trailing_whitespace_and_crlf_are_trimmed():
    lf = section("Q1", "Status: open  ", "Revisit: 2026-12-30\t", "Check: none")
    crlf = lf.replace("\n", "\r\n")
    assert parse_questions(crlf) == parse_questions(lf)
    assert parse_questions(crlf).malformed == ()
    assert len(parse_questions(crlf).questions) == 1


def test_fenced_entry_shape_example_is_ignored():
    text = "## Entry shape\n\n````text\n## Q<number> — <the question>\n\nStatus: <status>\n````\n"
    p = parse_questions(text)
    assert p.questions == () and p.malformed == ()
    # A fenced near-miss heading is ignored too.
    assert parse_questions("```\n## Q1 - x\n```\n").malformed == ()


def test_fenced_h2_does_not_end_the_section_above():
    text = section(
        "Q1", "Status: open", "```", "## Heading", "```", "Revisit: 2026-12-30", "Check: none"
    )
    p = parse_questions(text)
    assert p.malformed == ()
    assert p.questions[0].revisit == datetime.date(2026, 12, 30)


def test_well_formed_section_with_added_why_ask_notes_is_not_reported():
    text = section(
        "Q1",
        "Added: 2026-11-30",
        "Why ask: to see whether it matters",
        "Status: open",
        "",
        "### Notes",
        "",
        "- 2026-11-30: learned a thing.",
        "Status-like prose that is not a label",
    )
    p = parse_questions(text)
    assert p.malformed == ()
    assert [q.id for q in p.questions] == ["Q1"]


def test_reader_never_touches_backlog_md(tmp_path, monkeypatch):
    (tmp_path / "BACKLOG.md").write_text("#540 something\n")
    (tmp_path / "QUESTIONS.md").write_text(section("Q1", "Status: open", "Backlog: #540"))
    real_open, real_read_text = builtins.open, Path.read_text

    def guard(path):
        assert not str(path).endswith("BACKLOG.md"), "reader touched BACKLOG.md"

    def fake_open(file, *a, **k):
        guard(file)
        return real_open(file, *a, **k)

    def fake_read_text(self, *a, **k):
        guard(self)
        return real_read_text(self, *a, **k)

    monkeypatch.setattr(builtins, "open", fake_open)
    monkeypatch.setattr(Path, "read_text", fake_read_text)
    p = read_questions(tmp_path / "QUESTIONS.md")
    assert [q.id for q in p.questions] == ["Q1"]


def test_real_questions_md_has_no_malformed_report_and_only_q_numbered_sections():
    text = (REPO_ROOT / "QUESTIONS.md").read_text(encoding="utf-8")
    p = parse_questions(text)
    assert p.malformed == ()
    assert all(re.fullmatch(r"Q\d+", q.id) for q in p.questions)
    # Mutation guard: the fenced entry shape holds the placeholder `Q<number>`, which is
    # not a question heading. Unfence it and give it a digit, and the reader must see it.
    unfenced = text.replace("````text\n", "", 1).replace("````\n", "", 1).replace("Q<number>", "Q9")
    assert unfenced != text
    mutated = parse_questions(unfenced)
    assert mutated.malformed != () or mutated.questions != ()


def test_module_uses_fenced_spans_and_does_not_import_cli():
    source = Path(questions.__file__).read_text(encoding="utf-8")
    assert "fenced_spans" in source
    assert "plan_tool.cli" not in source
