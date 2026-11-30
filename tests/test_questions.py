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


def test_module_uses_one_fence_scanner_and_does_not_import_cli():
    source = Path(questions.__file__).read_text(encoding="utf-8")
    assert "_fenced_code_spans" in source
    assert "plan_tool.cli" not in source


# --- Closed-set checks ---------------------------------------------------------

import ast  # noqa: E402
import dataclasses  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
from datetime import datetime as _dt, timezone  # noqa: E402

import pytest  # noqa: E402

from plan_tool.completeness_report import saved_audit_revision_count  # noqa: E402
from plan_tool.fingerprint import _audit_input_digest  # noqa: E402
from plan_tool.questions import CHECKS, CheckResult, run_check  # noqa: E402
from plan_tool.review import Recommendation  # noqa: E402
from plan_tool.review_persistence import plan_reports_dir, save_review  # noqa: E402

SINCE = datetime.date(2026, 3, 1)
BEFORE = (2026, 2, 20)
AFTER = (2026, 3, 5)
PLAN_TEXT = (
    "---\ntitle: Demo\nstatus: planning\npriority: medium\n"
    "steps:\n  - id: 1\n    title: Step one\n---\n\n# Plan\n"
)


def _rev(plan: str) -> dict:
    details = [
        {"step_id": 1, "resolution": "canonical", "path": "d.md", "state": "present", "digest": "d0"}
    ]
    encoded = json.dumps(details, sort_keys=True, separators=(",", ":")).encode()
    return {
        "version": 4, "detail_grade": "run", "plan_digest": plan,
        "detail_bundle_digest": _audit_input_digest(encoded), "details": details,
        "source_seed_digest": None, "project_context_digest": None,
        "sibling_paths_digest": None,
    }


def _rec(i: int, severity: str) -> Recommendation:
    return Recommendation(
        id="r" + str(i), source="claude", severity=severity, step_id=None, title="t", body="b" + str(i)
    )


def _manifest(root: Path, *slugs: str) -> None:
    (root / ".plan-tool").mkdir(exist_ok=True)
    (root / ".plan-tool" / "plans.json").write_text(
        json.dumps({"plans": ["1-" + s + ".md" for s in slugs]}), encoding="utf-8"
    )


def _save(root, slug, ymd, *, revision="a", recs=(), mass=None, checkpoint=False, with_revision=True):
    (root / ("1-" + slug + ".md")).write_text(PLAN_TEXT, encoding="utf-8")
    kwargs = dict(
        plan_slug=slug, plan_path="1-" + slug + ".md", repo_root=root, report_md="r",
        recommendations=list(recs), kind="completeness",
        now=_dt(*ymd, tzinfo=timezone.utc), is_pre_apply_checkpoint=checkpoint,
        plan_mass=mass,
    )
    if checkpoint:
        kwargs["qualified_result"] = None
        kwargs["checkpoint_audit_revision"] = _rev(revision)
    elif with_revision:
        kwargs["audit_revision"] = _rev(revision)
    save_review(**kwargs)


def _mass(n: int) -> dict:
    return {"step_count": n}


def _run(name, root, since=SINCE) -> CheckResult:
    return run_check(name, since, root)


@pytest.mark.parametrize("name", list(CHECKS))
def test_plan_dated_before_since_is_excluded(tmp_path, name):
    _manifest(tmp_path, "old")
    _save(tmp_path, "old", BEFORE, mass=_mass(2))
    r = _run(name, tmp_path)
    assert (r.matched, r.omitted_slugs, r.rows) == (0, (), ())


def test_since_boundary_date_is_inclusive(tmp_path):
    _manifest(tmp_path, "edge")
    _save(tmp_path, "edge", (2026, 3, 1))
    assert _run("audit-rounds", tmp_path).matched == 1


def test_plan_date_is_earliest_eligible_report_not_latest(tmp_path):
    _manifest(tmp_path, "p")
    _save(tmp_path, "p", BEFORE, revision="a")
    _save(tmp_path, "p", AFTER, revision="b")
    assert _run("audit-rounds", tmp_path).matched == 0


def test_plan_not_in_manifest_is_never_counted(tmp_path):
    _manifest(tmp_path, "listed")
    _save(tmp_path, "listed", AFTER, mass=_mass(1))
    _save(tmp_path, "archived", AFTER, mass=_mass(1))
    for name in CHECKS:
        r = _run(name, tmp_path)
        assert r.matched == 1 and r.omitted_slugs == ()
        assert [row.slug for row in r.rows] == ["listed"]


def test_pre_apply_checkpoint_is_never_counted_or_dated(tmp_path):
    _manifest(tmp_path, "p")
    _save(tmp_path, "p", BEFORE, revision="cp", checkpoint=True, mass=_mass(9))
    _save(tmp_path, "p", AFTER, revision="a", recs=[_rec(1, "high")], mass=_mass(3))
    assert _run("audit-rounds", tmp_path).rows[0].rounds == 1
    row = _run("findings-by-severity", tmp_path).rows[0]
    assert (row.first, row.latest) == ({"high": 1}, {"high": 1})
    step = _run("step-count", tmp_path).rows[0]
    assert (step.first, step.latest) == (3, 3)  # the checkpoint's date and mass are ignored


def test_ineligible_sidecar_is_skipped_not_omitted(tmp_path):
    _manifest(tmp_path, "p")
    _save(tmp_path, "p", AFTER, checkpoint=True)
    for name in CHECKS:
        r = _run(name, tmp_path)
        assert (r.matched, r.omitted_slugs) == (0, ())


def test_unparseable_created_at_leaves_plan_undated(tmp_path):
    _manifest(tmp_path, "p")
    _save(tmp_path, "p", AFTER)
    (sidecar,) = plan_reports_dir(tmp_path / "1-p.md").glob("*.json")
    data = json.loads(sidecar.read_text(encoding="utf-8"))
    data["created_at"] = "not-a-date"
    sidecar.write_text(json.dumps(data), encoding="utf-8")
    r = _run("audit-rounds", tmp_path)
    assert (r.matched, r.omitted_slugs) == (0, ())


@pytest.mark.parametrize("name", list(CHECKS))
def test_no_matching_plans_gives_no_plans_yet(tmp_path, name):
    assert _run(name, tmp_path).no_plans_yet  # no manifest at all
    _manifest(tmp_path)
    assert _run(name, tmp_path).no_plans_yet  # empty manifest
    _manifest(tmp_path, "old")
    _save(tmp_path, "old", BEFORE)
    r = _run(name, tmp_path)
    assert r.matched == 0 and r.no_plans_yet


def test_all_plans_omitted_is_not_no_plans_yet(tmp_path):
    _manifest(tmp_path, "a", "b")
    _save(tmp_path, "a", AFTER)
    _save(tmp_path, "b", AFTER)
    r = _run("step-count", tmp_path)
    assert (r.matched, r.omitted_slugs, r.rows) == (2, ("a", "b"), ())
    assert not r.no_plans_yet


def test_audit_rounds_returns_one_count_per_plan(tmp_path):
    _manifest(tmp_path, "one", "two")
    _save(tmp_path, "one", AFTER, revision="a")
    _save(tmp_path, "two", AFTER, revision="a")
    _save(tmp_path, "two", (2026, 3, 6), revision="b")
    rows = _run("audit-rounds", tmp_path).rows
    assert [(r.slug, r.rounds) for r in rows] == [("one", 1), ("two", 2)]
    assert rows[1].rounds == saved_audit_revision_count("two", tmp_path, tmp_path / "1-two.md")


def test_audit_rounds_omits_plan_with_no_audited_revision(tmp_path):
    _manifest(tmp_path, "a", "b")
    _save(tmp_path, "a", AFTER)
    _save(tmp_path, "b", AFTER, with_revision=False)
    r = _run("audit-rounds", tmp_path)
    assert (r.matched, r.omitted_slugs) == (2, ("b",))


def test_findings_by_severity_reports_first_and_latest_report_not_a_sum(tmp_path):
    """Summing rounds would count a persisting finding once per round; first and
    latest shows the trajectory without that double count."""
    _manifest(tmp_path, "p")
    _save(tmp_path, "p", AFTER, revision="a", recs=[_rec(1, "high"), _rec(2, "high"), _rec(3, "low")])
    _save(tmp_path, "p", (2026, 3, 6), revision="b", recs=[_rec(1, "high")])
    row = _run("findings-by-severity", tmp_path).rows[0]
    assert row.first == {"high": 2, "low": 1} and row.latest == {"high": 1}


def test_findings_by_severity_empty_recommendations_is_a_zero_row_not_an_omission(tmp_path):
    _manifest(tmp_path, "p")
    _save(tmp_path, "p", AFTER)
    r = _run("findings-by-severity", tmp_path)
    assert r.omitted_slugs == () and (r.rows[0].first, r.rows[0].latest) == ({}, {})


def test_step_count_reports_first_and_latest_committed_count(tmp_path):
    _manifest(tmp_path, "p")
    _save(tmp_path, "p", AFTER, revision="a", mass=_mass(4))
    _save(tmp_path, "p", (2026, 3, 6), revision="b", mass=_mass(7))
    row = _run("step-count", tmp_path).rows[0]
    assert (row.first, row.latest) == (4, 7)


def test_legacy_sidecar_without_plan_mass_is_omitted_and_counted_for_step_count(tmp_path):
    _manifest(tmp_path, "legacy")
    _save(tmp_path, "legacy", AFTER)
    r = _run("step-count", tmp_path)
    assert (r.matched, r.omitted_slugs, r.rows) == (1, ("legacy",), ())
    assert _run("audit-rounds", tmp_path).rows[0].rounds == 1  # other checks still count it


def test_step_count_first_skips_legacy_sidecar_to_earliest_with_mass(tmp_path):
    _manifest(tmp_path, "p")
    _save(tmp_path, "p", AFTER, revision="a")
    _save(tmp_path, "p", (2026, 3, 6), revision="b", mass=_mass(5))
    _save(tmp_path, "p", (2026, 3, 7), revision="c", mass=_mass(6))
    row = _run("step-count", tmp_path).rows[0]
    assert (row.first, row.latest) == (5, 6)


@pytest.mark.parametrize("name", list(CHECKS))
def test_each_check_returns_the_documented_shape(tmp_path, name):
    _manifest(tmp_path, "zeta", "alpha")
    for slug in ("zeta", "alpha"):
        _save(tmp_path, slug, AFTER, recs=[_rec(1, "low")], mass=_mass(2))
    r = _run(name, tmp_path)
    assert isinstance(r, CheckResult)
    assert (r.check, r.since, r.matched, r.omitted_slugs) == (name, SINCE, 2, ())
    assert [row.slug for row in r.rows] == ["alpha", "zeta"]
    assert r.no_plans_yet is False


def test_unknown_check_name_raises_value_error(tmp_path):
    with pytest.raises(ValueError):
        run_check("semantic-quality", SINCE, tmp_path)


def _snapshot(root: Path) -> dict:
    return {
        str(p): (p.read_bytes(), p.stat().st_mtime_ns)
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def test_checks_write_nothing_under_reports_dir(tmp_path):
    _manifest(tmp_path, "p", "empty")
    _save(tmp_path, "p", AFTER, mass=_mass(2))
    before = _snapshot(tmp_path)
    dirs_before = sorted(p for p in tmp_path.rglob("*") if p.is_dir())
    for name in CHECKS:
        _run(name, tmp_path)
    assert _snapshot(tmp_path) == before
    assert sorted(p for p in tmp_path.rglob("*") if p.is_dir()) == dirs_before
    assert not plan_reports_dir(tmp_path / "1-empty.md").exists()


def test_checks_issue_no_backend_call(tmp_path, monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("backend spawned")

    monkeypatch.setattr(subprocess, "Popen", refuse)
    monkeypatch.setattr(subprocess, "run", refuse)
    _manifest(tmp_path, "p")
    _save(tmp_path, "p", AFTER, mass=_mass(2))
    for name in CHECKS:
        _run(name, tmp_path)
    tree = ast.parse(Path(questions.__file__).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
        elif isinstance(node, ast.Import):
            imported.update(a.name for a in node.names)
    banned = {"shell", "launcher", "backend", "cli", "subprocess"}
    assert not [m for m in imported if banned & set(m.split("."))]


def test_result_carries_no_verdict_field():
    types = (CheckResult, questions.AuditRoundsRow, questions.FindingsBySeverityRow,
             questions.StepCountRow)
    names = {f.name for t in types for f in dataclasses.fields(t)} | {"no_plans_yet"}
    assert not [n for n in names if re.search(r"verdict|status|due|pass|ok|warn", n)]


def test_named_check_without_since_is_malformed():
    p = parse_questions(
        section("Q1", "Status: open", "Revisit: 2026-12-30", "Check: audit-rounds")
    )
    assert p.questions == () and p.malformed


def test_bom_before_the_first_heading_is_read_not_dropped(tmp_path):
    path = tmp_path / "QUESTIONS.md"
    path.write_bytes(
        b"\xef\xbb\xbf"
        + section("Q1", "Status: open", "Revisit: 2026-12-30", "Check: none").encode("utf-8")
    )
    assert [q.id for q in read_questions(path).questions] == ["Q1"]


def test_unparseable_first_created_at_falls_back_to_the_next_parseable(tmp_path):
    _manifest(tmp_path, "p")
    _save(tmp_path, "p", AFTER, revision="a", recs=[_rec(1, "high")])
    _save(tmp_path, "p", (2026, 3, 9), revision="b", recs=[_rec(1, "high")])
    from plan_tool.questions import _eligible_reviews_oldest_first, _plan_date

    reviews = _eligible_reviews_oldest_first("p", tmp_path, tmp_path / "1-p.md")
    broken = [dataclasses.replace(reviews[0], created_at="garbage"), *reviews[1:]]
    assert _plan_date(broken) == datetime.date(2026, 3, 9)
    assert _plan_date([dataclasses.replace(r, created_at="garbage") for r in reviews]) is None


import pytest as _pytest  # noqa: E402


@_pytest.mark.parametrize(
    "heading",
    ["## q3 — Is it used?", "##  Q3 — Is it used?", "## Q 3 — Is it used?", "### Q3 — Is it used?"],
)
def test_near_miss_heading_variants_are_reported_not_dropped(heading):
    p = parse_questions(heading + "\n\nStatus: open\n")
    assert p.questions == () and [m.id for m in p.malformed] == [None]


def test_notes_heading_and_questions_heading_are_not_near_misses():
    p = parse_questions("## Questions\n\n### Notes\n\n- x\n")
    assert p.questions == () and p.malformed == ()


def test_unclosed_fence_is_reported_not_silently_masking_later_sections():
    text = (
        section("Q1", "Status: open", "Revisit: 2026-12-30", "Check: none")
        + "\n````text\nstray fence\n"
        + section("Q2", "Status: open", "Revisit: 2026-12-30", "Check: none")
    )
    p = parse_questions(text)
    assert [q.id for q in p.questions] == ["Q1"]
    assert any("unclosed code fence" in m.reason for m in p.malformed)


def test_note_lines_below_a_subheading_are_never_read_as_labels():
    text = section(
        "Q1", "Status: open", "Revisit: 2026-12-30", "Check: none", "Backlog: #540",
        "", "### Notes", "", "Backlog: #540 now covers this", "Status: answered",
    )
    p = parse_questions(text)
    assert p.malformed == () and [(q.id, q.status, q.backlog) for q in p.questions] == [("Q1", "open", "#540")]


def test_level_three_note_heading_starting_with_q_is_not_a_near_miss():
    text = section("Q1", "Status: open", "", "### Q1 follow-up", "", "- 2026-12-01: x")
    p = parse_questions(text)
    assert p.malformed == () and [q.id for q in p.questions] == ["Q1"]


def test_inline_triple_backtick_line_does_not_mask_later_sections():
    text = (
        section("Q1", "Status: open", "Revisit: 2026-12-30", "Check: none")
        + "\n```inline``` is not a fence\n\n"
        + section("Q2", "Status: open", "Revisit: 2026-12-30", "Check: none")
    )
    assert [q.id for q in parse_questions(text).questions] == ["Q1", "Q2"]


def test_nested_info_string_fence_does_not_close_an_open_fence_early():
    text = (
        "````text\n```python\n"
        + section("Q9", "Status: open", "Revisit: 2026-12-30", "Check: none")
        + "````\n"
        + section("Q2", "Status: open", "Revisit: 2026-12-30", "Check: none")
    )
    assert [q.id for q in parse_questions(text).questions] == ["Q2"]


def test_leading_zero_id_collides_with_the_plain_id():
    text = section("Q1", "Status: open") + section("Q01", "Status: open")
    p = parse_questions(text)
    assert [q.id for q in p.questions] == ["Q1"]
    assert any("repeated question id" in m.reason for m in p.malformed)
