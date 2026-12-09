"""Tests for loop policy and filesystem stop requests at simulated boundaries."""

from __future__ import annotations

import dataclasses
import io
import json
import re
from pathlib import Path

import pytest

from plan_tool.convergence import (
    DEFAULT_ITERATION_BUDGET_SECONDS,
    DEFAULT_MAX_ITERATIONS,
    MARGINAL_OVERLAP_THRESHOLD,
    ConvergenceState,
    IterativeBudget,
    STAGE_BARE,
    STAGE_DETAIL,
    StopRequest,
    finding_set_delta,
    is_blocking,
    is_blocking_finding,
    is_blocking_impact,
    is_marginal,
    larger_iteration_budget_seconds,
    larger_max_iterations,
    loop_resume_command,
    record_iteration,
    render_round_summary,
    should_continue,
    stop_continuation,
    touch,
)
from plan_tool.review import Recommendation, classify_finding_domain
from tests.test_review import (
    docs_detail_body_fixture,
    merge_bridge_reauthor_context_fixture,
)


def test_round_summary_renders_known_facts_in_order(tmp_path):
    root = tmp_path / "selected checkout"
    root.mkdir()
    stop = StopRequest.start(root, eligible=True)
    introduced, resolved, persisted = finding_set_delta(
        {"a", "b", "c", "d", "e"}, {"c", "d", "e", "f"},
    )
    summary = render_round_summary(
        3,
        open_severities=["nit", "high", "critical", "high"],
        resolved=len(resolved),
        new=len(introduced),
        carried_over=len(persisted),
        elapsed_seconds=12.5,
        stall_rounds=1,
        max_stall_rounds=2,
        stop_path=stop.announced_path,
    )
    assert summary.splitlines() == [
        "Repair round: 3",
        "Open findings: 1 critical, 2 high, 1 nit",
        "Resolved: 2",
        "New: 1",
        "Carried over: 3",
        "Elapsed: 12.5s",
        "Stall progress: 1/2 rounds",
        f"Graceful stop: touch -- '{stop.path}'",
        "The request takes effect at the next safe point. "
        "A late request, or one made after an error, may not be honored.",
    ]


def test_round_summary_distinguishes_unknown_facts_from_zero():
    introduced, resolved, persisted = finding_set_delta((), ())
    unknown = render_round_summary(1).splitlines()
    measured = render_round_summary(
        1, open_severities=(), resolved=len(resolved), new=len(introduced),
        carried_over=len(persisted), elapsed_seconds=0, stall_rounds=0, max_stall_rounds=2,
    ).splitlines()
    assert unknown[1:7] == [
        "Open findings: unavailable", "Resolved: unavailable", "New: unavailable",
        "Carried over: unavailable", "Elapsed: unavailable", "Stall progress: unavailable",
    ]
    assert measured[1:7] == [
        "Open findings: 0", "Resolved: 0", "New: 0", "Carried over: 0",
        "Elapsed: 0.0s", "Stall progress: 0/2 rounds",
    ]


@pytest.mark.parametrize(
    ("streak", "limit", "display"),
    [(None, 0, "disabled"), (1, 2, "1/2 rounds"), (2, 2, "2/2 rounds"),
     (None, 2, "unavailable"), (1, None, "unavailable")],
)
def test_round_summary_distinguishes_disabled_stall_limit_from_threshold_progress(
    streak, limit, display,
):
    summary = render_round_summary(2, stall_rounds=streak, max_stall_rounds=limit)
    assert f"Stall progress: {display}" in summary.splitlines()


def test_round_summary_shows_unavailable_stop_and_supports_closing_without_instructions():
    repair = render_round_summary(1)
    closing = render_round_summary(1, include_stop=False)
    assert repair.splitlines()[-1] == "Graceful stop: unavailable"
    assert closing.splitlines() == repair.splitlines()[:-1]


def test_stale_request_is_cleared_before_the_single_flushed_announcement(
    tmp_path, monkeypatch,
):
    path = tmp_path / ".plan-tool" / "stop"
    path.parent.mkdir()
    path.touch()
    announcements = []

    class RecordingStderr(io.StringIO):
        def flush(self):
            assert not path.exists()
            announcements.append(self.getvalue())

    stderr = RecordingStderr()
    monkeypatch.setattr("sys.stderr", stderr)
    stop = StopRequest.start(tmp_path, eligible=True)
    assert stop.announced_path == path
    assert stop.announced_path == path
    assert not stop.observe()
    assert stop.consume() is None
    assert announcements == [f"Graceful stop request path: {path}\n"]
    assert stderr.getvalue() == announcements[0]


def test_fresh_request_is_consumed_after_bookkeeping_even_on_natural_stop(tmp_path):
    stop = StopRequest.start(tmp_path, eligible=True)
    stop.path.touch()
    assert stop.announced_path == stop.path
    assert stop.path.is_file()
    assert stop.observe()
    assert stop.path.is_file()

    saved_round = tmp_path / "round"
    saved_round.write_text("saved")
    result = stop.consume() or "converged"
    assert result == "stop_requested"
    assert saved_round.read_text() == "saved"
    assert not stop.path.exists()
    assert stop.announced_path is None


@pytest.mark.parametrize("failure", ["work_failed", "save_failed"])
def test_failure_before_successful_boundary_preserves_failure_and_request(
    tmp_path, failure,
):
    stop = StopRequest.start(tmp_path, eligible=True)
    stop.path.touch()

    def run_round():
        if failure == "work_failed":
            return "work_failed"
        assert stop.observe()
        if failure == "save_failed":
            return "save_failed"
        return stop.consume()

    assert run_round() == failure
    assert stop.path.is_file()


def test_repeated_boundary_keeps_honored_stop_without_consuming_again(tmp_path, capsys):
    stop = StopRequest.start(tmp_path, eligible=True)
    stop.path.touch()
    assert stop.consume() == "stop_requested"
    assert stop.observe()
    stop.path.write_text("later request")
    assert stop.consume() == "stop_requested"
    assert stop.path.read_text() == "later request"
    assert capsys.readouterr().err == f"Graceful stop request path: {stop.path}\n"


@pytest.mark.parametrize("kind", ["directory", "symlink", "dangling symlink"])
@pytest.mark.parametrize("at_startup", [True, False])
def test_invalid_request_entry_disables_stop_support_without_touching_entry_or_target(
    tmp_path, capsys, kind, at_startup,
):
    path = tmp_path / ".plan-tool" / "stop"
    path.parent.mkdir()
    target = tmp_path / "target"
    if kind == "symlink":
        target.write_text("keep")
    if not at_startup:
        stop = StopRequest.start(tmp_path, eligible=True)
    if kind == "directory":
        path.mkdir()
    else:
        path.symlink_to(target)
    if at_startup:
        stop = StopRequest.start(tmp_path, eligible=True)
    assert stop.announced_path == (None if at_startup else path)
    assert stop.consume() is None
    assert stop.announced_path is None
    assert not stop.observe()
    stderr = capsys.readouterr().err
    assert "Warning: graceful stop disabled" in stderr
    assert ("Graceful stop request path:" in stderr) is not at_startup
    if kind == "directory":
        assert path.is_dir()
        path.rmdir()
    else:
        assert path.readlink() == target
        path.unlink()
    if kind == "symlink":
        assert target.read_text() == "keep"
    else:
        assert not target.exists()
    path.touch()
    assert stop.consume() is None
    assert path.is_file()


def test_ineligible_request_is_preserved_without_announcing_support(tmp_path, capsys):
    path = tmp_path / ".plan-tool" / "stop"
    path.parent.mkdir()
    path.write_text("tracked")
    stop = StopRequest.start(tmp_path, eligible=False)
    assert stop.path == path
    assert stop.announced_path is None
    assert stop.consume() is None
    assert path.read_text() == "tracked"
    stderr = capsys.readouterr().err
    assert "tracked or staged" in stderr
    assert "Graceful stop request path:" not in stderr


def test_stop_request_constructed_without_start_has_no_announced_path(tmp_path):
    assert StopRequest(tmp_path / "stop").announced_path is None


def test_stop_continuation_formats_safe_pending_work_or_gives_manual_guidance(tmp_path):
    plan_path = tmp_path / "demo.md"
    budget = IterativeBudget()
    base = "plan-tool detail demo --step 2"
    flags = "--iterate --no-completeness"
    assert stop_continuation(
        plan_path, tmp_path, "step 2", budget, safe_base=base, loop_flags=flags,
    ) == f"{base} {flags}"
    for pending in ("step 2 has a saved body with unfinished quality rounds", "audit"):
        assert stop_continuation(
            plan_path, tmp_path, pending, budget, loop_flags="--force",
        ) == f"Resume manually in {tmp_path} for plan {plan_path}. Pending work: {pending}"


def _recommendation(severity: str, impact: str | None = None) -> Recommendation:
    return Recommendation(
        id="finding-1",
        source="claude",
        severity=severity,
        step_id=None,
        title="Test finding",
        body="Test recommendation body.",
        impact=impact,
    )


def _conceptual_recommendation(
    *,
    source: str,
    severity: str,
    rec_id: str = "conceptual-1",
) -> Recommendation:
    return Recommendation(
        id=rec_id,
        source=source,
        severity=severity,
        step_id=None,
        title="Conceptual finding",
        body="Conceptual finding body.",
    )


def _state(
    *,
    iteration: int = 0,
    previous: tuple[str, ...] = (),
    current: tuple[str, ...] = (),
    budget: IterativeBudget | None = None,
    started_at: float = 0.0,
    last_activity_at: float | None = None,
) -> ConvergenceState:
    s = ConvergenceState(budget=budget or IterativeBudget())
    s.iteration = iteration
    s.previous_finding_ids = frozenset(previous)
    s.current_finding_ids = frozenset(current)
    s.started_at = started_at
    # Default last_activity_at mirrors started_at so existing tests
    # that only set started_at keep working under the debounced
    # deadline semantics.
    s.last_activity_at = (
        started_at if last_activity_at is None else last_activity_at
    )
    return s


# ---------- IterativeBudget construction ----------

def test_default_budget_uses_module_constants() -> None:
    b = IterativeBudget()
    assert b.max_iterations == DEFAULT_MAX_ITERATIONS
    assert b.budget_seconds == DEFAULT_ITERATION_BUDGET_SECONDS
    assert b.enabled is True


def test_every_stop_reason_should_continue_returns_is_documented() -> None:
    """``docs/ITERATION.md`` § "How the loop terminates" names each stop by its
    code, so a stop added to ``should_continue`` without a bullet there leaves
    an unexplained code. Each code must be introduced once, as ``(`code`)``; a
    passing mention in another bullet does not count."""
    import ast
    import inspect
    import textwrap

    from plan_tool import convergence

    tree = ast.parse(textwrap.dedent(inspect.getsource(convergence.should_continue)))
    returned = {
        node.value.elts[1].value
        for node in ast.walk(tree)
        if isinstance(node, ast.Return)
        and isinstance(node.value, ast.Tuple)
        and len(node.value.elts) == 2
        and isinstance(node.value.elts[1], ast.Constant)
        and isinstance(node.value.elts[1].value, str)
    } - {"continue"}
    doc = (Path(__file__).resolve().parent.parent / "docs" / "ITERATION.md").read_text(
        encoding="utf-8"
    )
    section = doc.split("## How the loop terminates", 1)[1].split("\n## ", 1)[0]
    assert len(returned) == 8, "reason-code extraction changed; update this test"
    assert {
        code: section.count(f"(`{code}`") for code in sorted(returned)
    } == dict.fromkeys(sorted(returned), 1)
    # Reverse direction: a bullet for a code ``should_continue`` no longer
    # returns is stale. The extraction reads only ``return False, "<code>"``
    # tuples, so a stop written another way needs this test updated.
    listed = set(re.findall(r"\(`(\w+)`", section))
    assert sorted(listed - returned) == []


@pytest.mark.parametrize("effective", [0, 1, 600, 900, 1800, 5000])
def test_resume_hint_budget_always_exceeds_the_deadline_that_expired(
    effective: int,
) -> None:
    """A hint that repeats the expired value, or the default, would change
    nothing on resume: the printed value must be strictly larger."""
    assert larger_iteration_budget_seconds(effective) > effective


def test_resume_hint_budget_floors_at_the_default_and_otherwise_doubles() -> None:
    assert larger_iteration_budget_seconds(0) == DEFAULT_ITERATION_BUDGET_SECONDS
    assert larger_iteration_budget_seconds(1800) == 3600


def test_budget_rejects_negative_max_iterations() -> None:
    with pytest.raises(ValueError):
        IterativeBudget(max_iterations=-1)


def test_budget_rejects_negative_budget_seconds() -> None:
    with pytest.raises(ValueError):
        IterativeBudget(budget_seconds=-1)


def test_budget_rejects_negative_hard_budget_seconds() -> None:
    with pytest.raises(ValueError):
        IterativeBudget(hard_budget_seconds=-1)


def test_budget_hard_budget_defaults_off() -> None:
    assert IterativeBudget().hard_budget_seconds == 0


def test_budget_accepts_zero_max_iterations() -> None:
    b = IterativeBudget(max_iterations=0)
    assert b.max_iterations == 0


def test_budget_is_frozen() -> None:
    b = IterativeBudget()
    with pytest.raises(dataclasses.FrozenInstanceError):
        b.max_iterations = 5  # type: ignore[misc]


# ---------- finding_set_delta ----------


def test_nit_and_info_are_non_blocking_under_current_rule() -> None:
    """The severity-only continuation rule leaves advisory findings open."""
    assert is_blocking("nit") is False
    assert is_blocking("info") is False


def test_high_impact_nit_blocks() -> None:
    assert is_blocking_impact(_recommendation("nit", "high")) is True


def test_high_impact_info_blocks() -> None:
    assert is_blocking_impact(_recommendation("info", "high")) is True


@pytest.mark.parametrize("severity", ["nit", "info", "medium", "high", "critical"])
def test_is_blocking_impact_preserves_current_augment(severity: str) -> None:
    """High impact augments, but never replaces, severity blocking."""
    assert is_blocking_impact(_recommendation(severity, "high")) is True
    assert is_blocking_impact(_recommendation(severity, "low")) is is_blocking(
        severity
    )


@pytest.mark.parametrize(
    ("severity", "impact"),
    [
        ("medium", None),  # Parser-normalized LOW control case.
        ("medium", "low"),
        ("medium", "medium"),
        ("high", None),
        ("high", "low"),
        ("high", "medium"),
        ("critical", None),
        ("critical", "low"),
        ("critical", "medium"),
    ],
)
def test_medium_or_higher_severity_remains_blocking(
    severity: str, impact: str | None
) -> None:
    assert is_blocking_impact(_recommendation(severity, impact)) is True


@pytest.mark.parametrize("severity", ["nit", "info", "medium", "high", "critical"])
def test_missing_impact_falls_back_to_severity_rule(severity: str) -> None:
    rec = _recommendation(severity)
    assert is_blocking_impact(rec) is is_blocking(rec.severity)


@pytest.mark.parametrize("severity", ["nit", "info"])
@pytest.mark.parametrize("impact", [None, "low", "medium"])
def test_low_and_medium_impact_do_not_promote_advisories(
    severity: str, impact: str | None
) -> None:
    assert is_blocking_impact(_recommendation(severity, impact)) is False


def test_demotion_callback_can_demote_low_impact_medium_block() -> None:
    rec = _recommendation("medium", "low")
    callback_calls: list[Recommendation] = []

    def demote_low_impact_medium(candidate: Recommendation) -> bool:
        callback_calls.append(candidate)
        return True

    assert (
        is_blocking_impact(
            rec, demote_low_impact_medium=demote_low_impact_medium
        )
        is False
    )
    assert callback_calls == [rec]


@pytest.mark.parametrize(
    ("severity", "impact"),
    [
        ("medium", None),
        ("medium", "medium"),
        ("medium", "high"),
        ("high", "low"),
        ("critical", "low"),
        ("nit", "low"),
        ("info", "low"),
    ],
)
def test_demotion_callback_cannot_override_fixed_outcomes(
    severity: str, impact: str | None
) -> None:
    callback_calls: list[Recommendation] = []

    def always_demote(candidate: Recommendation) -> bool:
        callback_calls.append(candidate)
        return True

    rec = _recommendation(severity, impact)
    assert is_blocking_impact(rec, demote_low_impact_medium=always_demote) is (
        rec.impact == "high" or is_blocking(rec.severity)
    )
    assert callback_calls == []


# ---------- is_blocking_impact classify_domain (docs exemption) ----------


def test_impact_docs_domain_medium_conceptual_non_blocking() -> None:
    rec = _conceptual_recommendation(source="plan-completeness", severity="medium")
    assert (
        is_blocking_impact(rec, classify_domain=lambda _: "docs") is False
    )


def test_impact_unknown_domain_medium_conceptual_stays_material() -> None:
    rec = _conceptual_recommendation(source="plan-correctness", severity="medium")
    assert is_blocking_impact(rec, classify_domain=lambda _: "unknown") is True


def test_impact_non_conceptual_never_invokes_classify_domain() -> None:
    rec = _recommendation("medium")

    def _raise(_: Recommendation) -> str:
        raise AssertionError("classify_domain must not run for non-conceptual")

    assert is_blocking_impact(rec, classify_domain=_raise) is True


def test_impact_high_severity_docs_domain_still_blocks() -> None:
    rec = _conceptual_recommendation(source="plan-correctness", severity="high")
    assert is_blocking_impact(rec, classify_domain=lambda _: "docs") is True


def test_impact_high_impact_docs_domain_still_blocks() -> None:
    rec = _conceptual_recommendation(source="plan-completeness", severity="medium")
    rec = dataclasses.replace(rec, impact="high")
    assert is_blocking_impact(rec, classify_domain=lambda _: "docs") is True


def test_impact_missing_classify_domain_skips_docs_exemption() -> None:
    rec = _conceptual_recommendation(source="plan-completeness", severity="medium")
    assert is_blocking_impact(rec) is True


def test_delta_returns_three_sets() -> None:
    introduced, resolved, persisted = finding_set_delta({"a"}, {"b"})
    assert introduced == frozenset({"b"})
    assert resolved == frozenset({"a"})
    assert persisted == frozenset()


def test_delta_handles_empty_previous() -> None:
    introduced, resolved, persisted = finding_set_delta((), ("a", "b"))
    assert introduced == frozenset({"a", "b"})
    assert resolved == frozenset()
    assert persisted == frozenset()


def test_delta_handles_empty_current() -> None:
    introduced, resolved, persisted = finding_set_delta(("a", "b"), ())
    assert introduced == frozenset()
    assert resolved == frozenset({"a", "b"})
    assert persisted == frozenset()


def test_delta_persisted_is_intersection() -> None:
    _, _, persisted = finding_set_delta(("a", "b", "c"), ("b", "c", "d"))
    assert persisted == frozenset({"b", "c"})


def test_delta_inputs_can_be_any_iterable() -> None:
    from_gen = finding_set_delta((x for x in ["a", "b"]), (x for x in ["b", "c"]))
    from_list = finding_set_delta(["a", "b"], ["b", "c"])
    from_tuple = finding_set_delta(("a", "b"), ("b", "c"))
    assert from_gen == from_list == from_tuple


# ---------- is_marginal ----------

def test_marginal_false_when_current_empty() -> None:
    state = _state(previous=("a", "b"), current=())
    assert is_marginal(state) is False


def test_marginal_false_when_previous_empty() -> None:
    state = _state(previous=(), current=("a", "b"))
    assert is_marginal(state) is False


def test_marginal_true_when_full_overlap() -> None:
    state = _state(previous=("a", "b"), current=("a", "b"))
    assert is_marginal(state) is True


def test_marginal_false_below_threshold() -> None:
    state = _state(previous=("a", "b", "c", "d"), current=("a", "e", "f", "g"))
    assert is_marginal(state) is False


def test_marginal_true_at_threshold() -> None:
    state = _state(previous=("a", "b"), current=("a", "x"))
    assert is_marginal(state) is True


def test_marginal_honors_threshold_override() -> None:
    state = _state(previous=("a", "b"), current=("a", "x"))
    assert is_marginal(state, threshold=0.9) is False


def test_marginal_threshold_constant_is_half() -> None:
    assert MARGINAL_OVERLAP_THRESHOLD == 0.5


# ---------- should_continue ----------

def test_disabled_budget_returns_disabled_reason() -> None:
    state = _state(budget=IterativeBudget(enabled=False))
    cont, reason = should_continue(state)
    assert cont is False
    assert reason == "disabled"


def test_max_iterations_reached_stops() -> None:
    # Use the constant so future retuning doesn't false-fail this
    # test (originally hardcoded `iteration=3` against the legacy
    # default; bumped to use the live constant after #20 retune).
    state = _state(iteration=DEFAULT_MAX_ITERATIONS, current=("still-open",))
    cont, reason = should_continue(state)
    assert cont is False
    assert reason == "max_iterations"


def test_deadline_exceeded_stops() -> None:
    state = _state(iteration=1, current=("a",), started_at=0.0)
    cont, reason = should_continue(
        state, now_fn=lambda: DEFAULT_ITERATION_BUDGET_SECONDS + 1.0
    )
    assert cont is False
    assert reason == "deadline_exceeded"


# ---------- cooperative hard wall-clock cap (#123) ----------

def test_time_budget_exceeded_stops_a_progressing_loop() -> None:
    # A loop still making progress (disjoint prev/current -> not marginal)
    # is stopped once the hard cap elapses.
    state = _state(
        iteration=1,
        previous=("a",),
        current=("b", "c"),
        budget=IterativeBudget(hard_budget_seconds=60),
        started_at=0.0,
    )
    cont, reason = should_continue(state, now_fn=lambda: 120.0)
    assert cont is False
    assert reason == "time_budget_exceeded"


def test_time_budget_zero_disables_cap() -> None:
    # Default hard_budget_seconds=0: no clock consulted for the hard cap,
    # so a progressing loop keeps going even at a huge wall-clock.
    state = _state(
        iteration=1,
        previous=("a",),
        current=("b", "c"),
        started_at=0.0,
        last_activity_at=99_999.0,  # keep the debounced deadline from firing
    )
    cont, reason = should_continue(state, now_fn=lambda: 99_999.0)
    assert cont is True
    assert reason == "continue"


def test_time_budget_not_exceeded_continues() -> None:
    state = _state(
        iteration=1,
        previous=("a",),
        current=("b", "c"),
        budget=IterativeBudget(hard_budget_seconds=300),
        started_at=0.0,
    )
    cont, reason = should_continue(state, now_fn=lambda: 120.0)
    assert cont is True
    assert reason == "continue"


def test_time_budget_anchored_on_started_at_not_debounced() -> None:
    # The hard cap must NOT reset on activity: a freshly-touched
    # last_activity_at still trips the cap because it is anchored on
    # started_at (the key difference from the debounced deadline).
    state = _state(
        iteration=1,
        previous=("a",),
        current=("b", "c"),
        budget=IterativeBudget(hard_budget_seconds=60),
        started_at=0.0,
        last_activity_at=119.0,  # just touched
    )
    cont, reason = should_continue(state, now_fn=lambda: 120.0)
    assert cont is False
    assert reason == "time_budget_exceeded"


def test_time_budget_uses_op_anchor_over_per_loop_started_at() -> None:
    # op_started_at (the op-level anchor) trips the cap even though this
    # per-loop state's own started_at is recent — proving a multi-step op
    # measures TOTAL elapsed, not just this loop's. (detail rebuilds a
    # ConvergenceState per step; the cap must not reset with it.)
    state = _state(
        iteration=1,
        previous=("a",),
        current=("b", "c"),
        budget=IterativeBudget(hard_budget_seconds=60, op_started_at=0.0),
        started_at=115.0,          # per-loop anchor: only 5s elapsed
        last_activity_at=115.0,
    )
    cont, reason = should_continue(state, now_fn=lambda: 120.0)
    assert cont is False
    assert reason == "time_budget_exceeded"


def test_time_budget_op_anchor_absent_falls_back_to_started_at() -> None:
    # op_started_at None -> anchor on the per-loop started_at; a recent
    # started_at means the cap has NOT elapsed for this loop.
    state = _state(
        iteration=1,
        previous=("a",),
        current=("b", "c"),
        budget=IterativeBudget(hard_budget_seconds=60, op_started_at=None),
        started_at=115.0,
        last_activity_at=115.0,
    )
    cont, reason = should_continue(state, now_fn=lambda: 120.0)
    assert cont is True
    assert reason == "continue"


def test_natural_converged_outranks_time_budget() -> None:
    # A clean final scan reports "converged", not the hard cap, even when
    # the wall-clock is past budget.
    state = _state(
        iteration=1,
        previous=("a",),
        current=(),
        budget=IterativeBudget(hard_budget_seconds=60),
        started_at=0.0,
    )
    cont, reason = should_continue(state, now_fn=lambda: 120.0)
    assert cont is False
    assert reason == "converged"


def test_max_iterations_outranks_time_budget() -> None:
    state = _state(
        iteration=DEFAULT_MAX_ITERATIONS,
        current=("still-open",),
        budget=IterativeBudget(hard_budget_seconds=60),
        started_at=0.0,
    )
    cont, reason = should_continue(state, now_fn=lambda: 120.0)
    assert cont is False
    assert reason == "max_iterations"


def test_converged_when_current_empty_after_first_iteration() -> None:
    state = _state(iteration=1, previous=("a", "b"), current=())
    cont, reason = should_continue(state, now_fn=lambda: 0.0)
    assert cont is False
    assert reason == "converged"


def test_converged_outranks_max_iterations_when_final_scan_clean() -> None:
    state = _state(
        iteration=1,
        previous=("a",),
        current=(),
        budget=IterativeBudget(max_iterations=1),
    )
    cont, reason = should_continue(state, now_fn=lambda: 0.0)
    assert cont is False
    assert reason == "converged"


def test_marginal_stop_after_first_iteration() -> None:
    state = _state(iteration=1, previous=("a", "b"), current=("a", "b"))
    cont, reason = should_continue(state, now_fn=lambda: 0.0)
    assert cont is False
    assert reason == "marginal"


def test_should_continue_returns_continue_otherwise() -> None:
    state = _state(iteration=1, previous=("a",), current=("b", "c", "d"))
    cont, reason = should_continue(state, now_fn=lambda: 0.0)
    assert cont is True
    assert reason == "continue"


# ---------- no_progress (net-progress stall) ----------

def _round_ids(round_number: int, count: int) -> tuple[str, ...]:
    return tuple(f"round-{round_number}-finding-{index}" for index in range(count))


def test_uncapped_progress_continues_through_four_repairs_then_stalls() -> None:
    state = _state(
        current=_round_ids(0, 6),
        budget=IterativeBudget(max_iterations=None, track_lowest_open_count=True),
    )
    for round_number, count in enumerate((5, 4, 3, 2, 2), start=1):
        record_iteration(state, _round_ids(round_number, count))
        assert should_continue(state) == (True, "continue")
    record_iteration(state, _round_ids(6, 2))
    assert should_continue(state) == (False, "no_progress")


def test_initial_scan_is_free_and_first_flat_repair_charges_stall() -> None:
    state = _state(
        current=_round_ids(0, 3),
        budget=IterativeBudget(max_iterations=None, track_lowest_open_count=True),
    )
    assert state.stall_rounds == 0
    record_iteration(state, _round_ids(1, 3))
    assert state.stall_rounds == 1
    assert should_continue(state) == (True, "continue")
    record_iteration(state, _round_ids(2, 3))
    assert should_continue(state) == (False, "no_progress")


def test_return_to_previous_low_counts_as_a_stall() -> None:
    state = _state(
        current=_round_ids(0, 3),
        budget=IterativeBudget(max_iterations=None, track_lowest_open_count=True),
    )
    record_iteration(state, _round_ids(1, 4))
    assert should_continue(state) == (True, "continue")
    record_iteration(state, _round_ids(2, 3))
    assert should_continue(state) == (False, "no_progress")


def test_new_low_resets_a_nonzero_stall_streak() -> None:
    state = _state(
        current=_round_ids(0, 3),
        budget=IterativeBudget(max_iterations=None, track_lowest_open_count=True),
    )
    record_iteration(state, _round_ids(1, 4))
    assert state.stall_rounds == 1
    record_iteration(state, _round_ids(2, 2))
    assert state.stall_rounds == 0
    record_iteration(state, _round_ids(3, 2))
    assert state.stall_rounds == 1
    assert should_continue(state) == (True, "continue")


def test_explicit_cap_stops_lowest_count_mode_while_progressing() -> None:
    state = _state(
        current=_round_ids(0, 3),
        budget=IterativeBudget(max_iterations=2, track_lowest_open_count=True),
    )
    record_iteration(state, _round_ids(1, 2))
    assert should_continue(state) == (True, "continue")
    record_iteration(state, _round_ids(2, 1))
    assert should_continue(state) == (False, "max_iterations")


@pytest.mark.parametrize(
    ("previous", "current", "blocking", "stall_rounds", "idle_seconds", "reason"),
    [
        (("a",), (), False, 2, 10, "converged"),
        (("a",), ("a",), False, 2, 10, "deadline_exceeded"),
        (("a",), ("a",), False, 2, 0, "no_blocking_findings"),
        (("a",), ("a",), True, 2, 0, "marginal"),
        (("a",), ("b",), True, 2, 0, "no_progress"),
        (("a",), ("b",), True, 0, 0, "time_budget_exceeded"),
    ],
)
def test_uncapped_budget_preserves_other_stop_reasons_and_precedence(
    previous, current, blocking, stall_rounds, idle_seconds, reason,
) -> None:
    state = _state(
        iteration=4,
        previous=previous,
        current=current,
        last_activity_at=20.0 - idle_seconds,
        budget=IterativeBudget(
            max_iterations=None, track_lowest_open_count=True,
            budget_seconds=10, hard_budget_seconds=5,
        ),
    )
    state.has_blocking_findings = blocking
    state.stall_rounds = stall_rounds
    assert should_continue(state, now_fn=lambda: 20.0) == (False, reason)


def test_zero_stall_limit_allows_oscillation_until_explicit_cap() -> None:
    state = _state(
        current=_round_ids(0, 3),
        budget=IterativeBudget(
            max_iterations=3, track_lowest_open_count=True, max_stall_rounds=0,
        ),
    )
    record_iteration(state, _round_ids(1, 4))
    record_iteration(state, _round_ids(2, 3))
    assert state.stall_rounds == 2
    assert should_continue(state) == (True, "continue")
    record_iteration(state, _round_ids(3, 4))
    assert should_continue(state) == (False, "max_iterations")


def test_legacy_policy_resets_stall_when_only_the_previous_count_shrinks() -> None:
    state = _state(current=_round_ids(0, 3))
    record_iteration(state, _round_ids(1, 4))
    assert state.stall_rounds == 1
    record_iteration(state, _round_ids(2, 3))
    assert state.stall_rounds == 0
    assert should_continue(state) == (True, "continue")


def test_no_progress_stop_after_stall_threshold() -> None:
    """When the open-finding count fails to shrink for
    ``max_stall_rounds`` consecutive rounds, the loop stops with
    ``no_progress`` even though the IDs churn (so marginal/converged
    never fire). Models the body-hash treadmill: each round resolves N
    and introduces N fresh ids, count steady."""
    budget = IterativeBudget(max_iterations=10, max_stall_rounds=2)
    state = ConvergenceState(budget=budget)
    # Round 1 (seed): empty -> {a,b}. Seed roll never charges stall.
    record_iteration(state, ("a", "b"))
    assert state.stall_rounds == 0
    cont, _ = should_continue(state, now_fn=lambda: 0.0)
    assert cont is True
    # Round 2: {a,b} -> {c,d} (count steady, fully churned ids). Stall=1.
    record_iteration(state, ("c", "d"))
    assert state.stall_rounds == 1
    cont, _ = should_continue(state, now_fn=lambda: 0.0)
    assert cont is True
    # Round 3: {c,d} -> {e,f} (still no net progress). Stall=2 -> stop.
    record_iteration(state, ("e", "f"))
    assert state.stall_rounds == 2
    cont, reason = should_continue(state, now_fn=lambda: 0.0)
    assert cont is False
    assert reason == "no_progress"


def test_net_progress_resets_stall_streak() -> None:
    """A round that strictly shrinks the open set resets the stall
    counter, so genuine forward progress keeps the loop alive."""
    budget = IterativeBudget(max_iterations=10, max_stall_rounds=2)
    state = ConvergenceState(budget=budget)
    record_iteration(state, ("a", "b", "c"))  # seed
    record_iteration(state, ("d", "e", "f"))  # steady count -> stall=1
    assert state.stall_rounds == 1
    # Shrink 3->2 with fresh ids: resets stall AND avoids marginal
    # (no overlap with the prior set), so the loop genuinely continues.
    record_iteration(state, ("g", "h"))
    assert state.stall_rounds == 0
    cont, reason = should_continue(state, now_fn=lambda: 0.0)
    assert cont is True
    assert reason == "continue"


def test_max_stall_rounds_zero_disables_no_progress_stop() -> None:
    """``max_stall_rounds=0`` is the legacy kill-switch: the
    ``no_progress`` stop never fires no matter how long the count
    stalls."""
    budget = IterativeBudget(max_iterations=10, max_stall_rounds=0)
    state = ConvergenceState(budget=budget)
    record_iteration(state, ("a", "b"))
    for ids in (("c", "d"), ("e", "f"), ("g", "h"), ("i", "j")):
        record_iteration(state, ids)
        cont, reason = should_continue(state, now_fn=lambda: 0.0)
        assert cont is True
        assert reason == "continue"


def test_budget_rejects_negative_max_stall_rounds() -> None:
    with pytest.raises(ValueError):
        IterativeBudget(max_stall_rounds=-1)


def test_seed_roll_does_not_charge_stall() -> None:
    """The first record_iteration (previous set still empty) must not
    count as a stall, or every loop would start pre-charged."""
    state = ConvergenceState(budget=IterativeBudget(max_stall_rounds=2))
    record_iteration(state, ("a", "b", "c"))
    assert state.stall_rounds == 0


def test_converged_round_resets_stall() -> None:
    """Reaching an empty current set resets the stall streak (and
    ``should_continue`` reports ``converged``, which outranks
    ``no_progress``)."""
    budget = IterativeBudget(max_iterations=10, max_stall_rounds=2)
    state = ConvergenceState(budget=budget)
    record_iteration(state, ("a", "b"))  # seed
    record_iteration(state, ("c", "d"))  # stall=1
    assert state.stall_rounds == 1
    record_iteration(state, ())  # converged -> reset
    assert state.stall_rounds == 0
    cont, reason = should_continue(state, now_fn=lambda: 0.0)
    assert cont is False
    assert reason == "converged"


def test_first_iteration_with_open_findings_continues() -> None:
    state = _state(iteration=0, current=("a", "b"))
    cont, reason = should_continue(state, now_fn=lambda: 0.0)
    assert cont is True
    assert reason == "continue"


def test_deadline_debounced_by_record_iteration() -> None:
    """A long iteration that ends with record_iteration shouldn't trip
    the deadline at the top of the next round, because record_iteration
    refreshes last_activity_at."""
    # iteration=0, previous=current=()  → first iteration with brand-new
    # findings, neither converged nor marginal nor at max_iterations.
    state = _state(
        iteration=0, current=(), started_at=0.0, last_activity_at=0.0
    )
    record_iteration(state, ("a", "b", "c"))  # bumps last_activity_at
    # last_activity_at is now ~time.monotonic(), not 0.
    assert state.last_activity_at > 0.0
    # 1 s later: well within the default 300s budget.
    cont, reason = should_continue(
        state, now_fn=lambda: state.last_activity_at + 1.0
    )
    assert cont is True
    assert reason == "continue"


def test_touch_refreshes_last_activity_at() -> None:
    """``touch`` resets the debounce timer so the deadline doesn't fire
    when callers actively report progress between iterations."""
    state = _state(
        iteration=1, current=("a",), started_at=0.0, last_activity_at=0.0
    )
    # 1000s elapsed since last_activity_at → would normally fire.
    # Caller touches state to report progress.
    touch(state, now_fn=lambda: 1000.0)
    assert state.last_activity_at == 1000.0
    # Next should_continue check 50s later → still within budget.
    cont, reason = should_continue(state, now_fn=lambda: 1050.0)
    assert cont is True
    assert reason == "continue"


def test_no_blocking_findings_stops_after_first_iteration() -> None:
    """When current_finding_ids is non-empty but every finding is
    nit/info, the loop should stop with reason="no_blocking_findings"
    rather than churning on advisory findings."""
    state = _state(iteration=1, current=("nit-1", "info-2"))
    state.has_blocking_findings = False
    cont, reason = should_continue(state, now_fn=lambda: 0.0)
    assert cont is False
    assert reason == "no_blocking_findings"


def test_blocking_findings_keep_loop_running() -> None:
    """When has_blocking_findings is True, the loop continues
    regardless of severity content (the flag is the only gate the
    convergence module knows about — severity classification is the
    caller's responsibility)."""
    state = _state(
        iteration=1, previous=("a",), current=("b",)
    )
    state.has_blocking_findings = True
    cont, reason = should_continue(state, now_fn=lambda: 0.0)
    assert cont is True
    assert reason == "continue"


def test_no_blocking_findings_skipped_on_first_iteration() -> None:
    """On iteration 0, has_blocking_findings=False does NOT exit
    early — a round-0 plan with only advisory findings still gets
    one apply pass."""
    state = _state(iteration=0, current=("nit-1",))
    state.has_blocking_findings = False
    cont, reason = should_continue(state, now_fn=lambda: 0.0)
    assert cont is True
    assert reason == "continue"


def test_deadline_still_fires_when_idle_since_last_activity() -> None:
    """If no record_iteration / touch happens for budget_seconds, the
    deadline still fires. The debounce only resets on explicit
    activity signals."""
    state = _state(
        iteration=1, current=("a",), started_at=0.0, last_activity_at=100.0
    )
    # 1s past the default no-progress budget, measured from
    # last_activity_at (not started_at) -> fires.
    cont, reason = should_continue(
        state, now_fn=lambda: 100.0 + DEFAULT_ITERATION_BUDGET_SECONDS + 1.0
    )
    assert cont is False
    assert reason == "deadline_exceeded"


# ---------- record_iteration ----------

def test_record_advances_iteration_counter() -> None:
    state = _state(iteration=0)
    record_iteration(state, ("a",))
    assert state.iteration == 1


def test_record_rolls_current_into_previous() -> None:
    state = _state(current=("a", "b"))
    record_iteration(state, ("c",))
    assert state.previous_finding_ids == frozenset({"a", "b"})
    assert state.current_finding_ids == frozenset({"c"})


# ---------- is_blocking_finding ----------


class TestIsBlockingFindingBare:
    def test_bare_medium_plan_correctness_blocks(self) -> None:
        rec = _conceptual_recommendation(
            source="plan-correctness", severity="medium"
        )
        assert is_blocking_finding(rec, stage=STAGE_BARE) is True

    def test_bare_medium_plan_completeness_non_blocking(self) -> None:
        rec = _conceptual_recommendation(
            source="plan-completeness", severity="medium"
        )
        assert is_blocking_finding(rec, stage=STAGE_BARE) is False

    @pytest.mark.parametrize("severity", ["high", "critical"])
    def test_bare_high_or_critical_completeness_blocks(self, severity: str) -> None:
        rec = _conceptual_recommendation(
            source="plan-completeness", severity=severity
        )
        assert is_blocking_finding(rec, stage=STAGE_BARE) is True

    def test_bare_low_correctness_non_blocking(self) -> None:
        # Parser folds LOW to medium in production; "low" is the lowest
        # non-blocking severity the schema still allows for this pin.
        rec = _conceptual_recommendation(
            source="plan-correctness", severity="low"
        )
        assert is_blocking_finding(rec, stage=STAGE_BARE) is False

    @pytest.mark.parametrize(
        ("source", "severity"),
        [
            ("plan-correctness", "nit"),
            ("plan-correctness", "info"),
            ("plan-completeness", "nit"),
            ("plan-completeness", "info"),
        ],
    )
    def test_bare_nit_info_conceptual_never_block(
        self, source: str, severity: str
    ) -> None:
        rec = _conceptual_recommendation(source=source, severity=severity)
        assert is_blocking_finding(rec, stage=STAGE_BARE) is False

    def test_bare_non_conceptual_uses_severity_only(self) -> None:
        rec = Recommendation(
            id="data-contract-1",
            source="data-contract",
            severity="medium",
            step_id=None,
            title="Contract drift",
            body="Missing anchor.",
        )
        assert is_blocking_finding(rec, stage=STAGE_BARE) is True

    def test_bare_plan_completeness_never_invokes_classify_domain(self) -> None:
        rec = _conceptual_recommendation(
            source="plan-completeness", severity="medium"
        )

        def _raise(_: Recommendation) -> str:
            raise AssertionError(
                "classify_domain must not run for bare-stage plan-completeness"
            )

        assert (
            is_blocking_finding(
                rec,
                stage=STAGE_BARE,
                classify_domain=_raise,
            )
            is False
        )

    def test_bare_medium_docs_domain_non_blocking(self) -> None:
        rec = _conceptual_recommendation(
            source="plan-correctness", severity="medium"
        )
        assert (
            is_blocking_finding(
                rec, stage=STAGE_BARE, classify_domain=lambda _: "docs"
            )
            is False
        )

    @pytest.mark.parametrize("domain", ["code-logic", "unit-test", "unknown"])
    def test_bare_medium_non_docs_domain_blocks(self, domain: str) -> None:
        rec = _conceptual_recommendation(
            source="plan-correctness", severity="medium"
        )
        assert (
            is_blocking_finding(
                rec, stage=STAGE_BARE, classify_domain=lambda _: domain
            )
            is True
        )


def test_is_blocking_finding_rejects_invalid_stage() -> None:
    rec = _conceptual_recommendation(source="plan-correctness", severity="medium")
    with pytest.raises(ValueError, match="invalid stage"):
        is_blocking_finding(rec, stage="bogus")


class TestIsBlockingFindingDetail:
    @pytest.mark.parametrize(
        ("source", "severity"),
        [
            ("plan-correctness", "high"),
            ("plan-correctness", "critical"),
            ("plan-completeness", "high"),
            ("plan-completeness", "critical"),
        ],
    )
    def test_detail_high_critical_conceptual_always_blocks(
        self, source: str, severity: str
    ) -> None:
        rec = _conceptual_recommendation(source=source, severity=severity)
        assert is_blocking_finding(rec, stage=STAGE_DETAIL) is True

    @pytest.mark.parametrize(
        ("source", "severity"),
        [
            ("plan-correctness", "nit"),
            ("plan-correctness", "info"),
            ("plan-completeness", "nit"),
            ("plan-completeness", "info"),
        ],
    )
    def test_detail_nit_info_conceptual_never_blocks(
        self, source: str, severity: str
    ) -> None:
        rec = _conceptual_recommendation(source=source, severity=severity)
        assert is_blocking_finding(rec, stage=STAGE_DETAIL) is False

    def test_detail_low_never_blocks_even_when_domain_would(self) -> None:
        # "low" is below the general medium+ floor and must not fall through
        # to the domain check the way "medium" does.
        rec = _conceptual_recommendation(
            source="plan-correctness", severity="low"
        )
        assert (
            is_blocking_finding(
                rec,
                stage=STAGE_DETAIL,
                classify_domain=lambda _: "code-logic",
            )
            is False
        )

    def test_detail_medium_code_logic_blocks(self) -> None:
        rec = _conceptual_recommendation(
            source="plan-correctness", severity="medium"
        )
        assert (
            is_blocking_finding(
                rec,
                stage=STAGE_DETAIL,
                classify_domain=lambda _: "code-logic",
            )
            is True
        )

    def test_detail_medium_docs_advisory(self) -> None:
        rec = _conceptual_recommendation(
            source="plan-completeness", severity="medium"
        )
        assert (
            is_blocking_finding(
                rec,
                stage=STAGE_DETAIL,
                classify_domain=lambda _: "docs",
            )
            is False
        )

    def test_detail_medium_unit_test_blocks(self) -> None:
        # unit-test is application logic, not supporting information --
        # only "docs" demotes.
        rec = _conceptual_recommendation(
            source="plan-completeness", severity="medium"
        )
        assert (
            is_blocking_finding(
                rec,
                stage=STAGE_DETAIL,
                classify_domain=lambda _: "unit-test",
            )
            is True
        )

    def test_detail_medium_unknown_blocks(self) -> None:
        rec = _conceptual_recommendation(
            source="plan-correctness", severity="medium"
        )
        assert (
            is_blocking_finding(
                rec,
                stage=STAGE_DETAIL,
                classify_domain=lambda _: "unknown",
            )
            is True
        )

    def test_detail_missing_callback_treats_medium_as_unknown(self) -> None:
        rec = _conceptual_recommendation(
            source="plan-completeness", severity="medium"
        )
        assert is_blocking_finding(rec, stage=STAGE_DETAIL) is True

    def test_detail_non_conceptual_skips_domain(self) -> None:
        rec = Recommendation(
            id="data-contract-1",
            source="data-contract",
            severity="medium",
            step_id=None,
            title="Contract drift",
            body="Missing anchor.",
        )

        def _raise(_: Recommendation) -> str:
            raise AssertionError("classify_domain must not run for non-conceptual")

        assert (
            is_blocking_finding(
                rec,
                stage=STAGE_DETAIL,
                classify_domain=_raise,
            )
            is True
        )

    def test_detail_docs_fixture_demoted_with_classify_finding_domain(self) -> None:
        rec = docs_detail_body_fixture()
        assert (
            is_blocking_finding(
                rec,
                stage=STAGE_DETAIL,
                classify_domain=classify_finding_domain,
            )
            is False
        )

    def test_detail_code_logic_fixture_blocks_with_classify_finding_domain(
        self,
    ) -> None:
        rec = merge_bridge_reauthor_context_fixture()
        assert (
            is_blocking_finding(
                rec,
                stage=STAGE_DETAIL,
                classify_domain=classify_finding_domain,
            )
            is True
        )


_BARE_BAR_FIXTURE = (
    Path(__file__).resolve().parent
    / "fixtures"
    / "convergence"
    / "bare-bar-four-round-sample.json"
)


def _expand_bare_bar_round(round_data: dict) -> list[Recommendation]:
    recs: list[Recommendation] = []
    for source, severity_counts in round_data["counts"].items():
        for severity, count in severity_counts.items():
            for index in range(count):
                recs.append(
                    _conceptual_recommendation(
                        source=source,
                        severity=severity,
                        rec_id=f"r{round_data['round']}-{source}-{severity}-{index}",
                    )
                )
    return recs


class TestBareBarFourRoundSample:
    @pytest.fixture(scope="class")
    def fixture_data(self) -> dict:
        return json.loads(_BARE_BAR_FIXTURE.read_text(encoding="utf-8"))

    def test_bare_bar_four_round_sample_is_blocking_tallies(
        self, fixture_data: dict
    ) -> None:
        for round_data in fixture_data["rounds"]:
            recs = _expand_bare_bar_round(round_data)
            assert len(recs) == round_data["totals"]["findings"]
            legacy_blocking = sum(1 for rec in recs if is_blocking(rec.severity))
            assert legacy_blocking == round_data["legacy_is_blocking_count"]

    def test_bare_bar_four_round_sample_stays_blocking_all_rounds(
        self, fixture_data: dict
    ) -> None:
        for round_data in fixture_data["rounds"]:
            recs = _expand_bare_bar_round(round_data)
            assert any(
                is_blocking_finding(rec, stage=STAGE_BARE) for rec in recs
            ), f"round {round_data['round']} would allow no_blocking_findings"


def test_convergence_has_no_runtime_review_import() -> None:
    source = (
        Path(__file__).resolve().parents[1] / "plan_tool" / "convergence.py"
    ).read_text(encoding="utf-8")
    assert re.search(r"(?m)^(from|import) plan_tool", source) is None
    assert "from plan_tool.review import Recommendation" in source
    assert "if TYPE_CHECKING:" in source


# ---------- compute_conceptual_bar_blocking_ids / qualifying sample ----------


class TestComputeConceptualBarBlockingIds:
    def test_compute_conceptual_bar_blocking_ids_bare_medium_correctness_blocks(
        self,
    ) -> None:
        from plan_tool.cli.completeness_cmd import compute_conceptual_bar_blocking_ids

        rec = _conceptual_recommendation(
            source="plan-correctness", severity="medium", rec_id="corr-medium"
        )
        assert compute_conceptual_bar_blocking_ids(
            [rec], audit_stage=STAGE_BARE
        ) == ("corr-medium",)

    def test_compute_conceptual_bar_blocking_ids_bare_medium_completeness_advisory(
        self,
    ) -> None:
        from plan_tool.cli.completeness_cmd import compute_conceptual_bar_blocking_ids

        rec = _conceptual_recommendation(
            source="plan-completeness", severity="medium", rec_id="comp-medium"
        )
        assert compute_conceptual_bar_blocking_ids(
            [rec], audit_stage=STAGE_BARE
        ) == ()

    def test_compute_conceptual_bar_blocking_ids_detail_docs_medium_demoted(
        self,
    ) -> None:
        from plan_tool.cli.completeness_cmd import compute_conceptual_bar_blocking_ids

        rec = docs_detail_body_fixture()
        assert compute_conceptual_bar_blocking_ids(
            [rec],
            audit_stage=STAGE_DETAIL,
            classify_domain=classify_finding_domain,
        ) == ()

    def test_compute_conceptual_bar_blocking_ids_detail_unknown_medium_blocks(
        self,
    ) -> None:
        from plan_tool.cli.completeness_cmd import compute_conceptual_bar_blocking_ids

        rec = _conceptual_recommendation(
            source="plan-correctness",
            severity="medium",
            rec_id="unknown-medium",
        )
        assert compute_conceptual_bar_blocking_ids(
            [rec],
            audit_stage=STAGE_DETAIL,
            classify_domain=classify_finding_domain,
        ) == ("unknown-medium",)


@pytest.mark.parametrize(
    ("conforming", "failed", "expected"),
    [
        (1, 0, True),
        (2, 0, True),
        (0, 0, False),
        (1, 1, False),
        (0, 1, False),
    ],
)
def test_audit_coverage_qualifies_sample_requires_conforming_and_no_failures(
    conforming: int, failed: int, expected: bool
) -> None:
    from plan_tool.review_persistence import audit_coverage_qualifies_sample

    total = max(1, conforming + failed)
    if total == 1:
        confirmation_kind = "confirmed-dry" if conforming and not failed else None
        budget_limited = False
    else:
        confirmation_kind = "confirmed-dry" if conforming and not failed else None
        budget_limited = confirmation_kind is None
    coverage = {
        "budget_limited": budget_limited,
        "passes_used": total,
        "cap": total,
        "recommendation_kind": None,
        "recommended_passes": None,
        "recommendation_advice": None,
        "confirmation_kind": confirmation_kind,
        "conforming_pass_count": conforming,
        "failed_or_malformed_pass_count": failed,
    }
    assert audit_coverage_qualifies_sample(coverage) is expected
    assert audit_coverage_qualifies_sample(None) is False


def test_audit_coverage_qualifies_sample_rejects_plan_quota_stop() -> None:
    from plan_tool.review_persistence import audit_coverage_qualifies_sample

    coverage = {
        "budget_limited": False,
        "passes_used": 2,
        "cap": 3,
        "recommendation_kind": None,
        "recommended_passes": None,
        "recommendation_advice": None,
        "confirmation_kind": None,
        "conforming_pass_count": 1,
        "failed_or_malformed_pass_count": 1,
        "early_stop_reason": "plan-quota",
    }

    assert audit_coverage_qualifies_sample(coverage) is False


class TestLoopResumeCommand:
    """A printed resume command must change the run: parse it with the real parser."""

    @staticmethod
    def _budget_of(command: str):
        import shlex

        from plan_tool.cli.app import build_parser
        from plan_tool.cli.context import _resolve_iterative_budget

        argv = shlex.split(command)[1:]
        return _resolve_iterative_budget(build_parser().parse_args(argv))

    # Commands whose --iterate defaults off need it printed; ``detail`` also needs --force
    # because a written step body is skipped without it. ``create`` defaults --iterate on.
    @pytest.mark.parametrize(
        ("base", "loop_flags"),
        [
            ("plan-tool detail demo --step 1", "--iterate --force"),
            ("plan-tool completeness-audit demo", "--iterate"),
            ("plan-tool create demo", ""),
        ],
        ids=["detail", "completeness-audit", "create"],
    )
    @pytest.mark.parametrize(
        "reason",
        ["deadline_exceeded", "max_iterations", "no_progress", "time_budget_exceeded"],
    )
    def test_the_printed_command_enables_the_loop(
        self, base: str, loop_flags: str, reason: str
    ) -> None:
        budget = IterativeBudget(enabled=True, max_iterations=7, budget_seconds=3000)
        command = loop_resume_command(base, reason, budget, loop_flags=loop_flags)
        built = self._budget_of(command)
        assert built.enabled is True
        if reason == "deadline_exceeded":
            assert built.budget_seconds > budget.budget_seconds
        if reason == "max_iterations":
            assert built.max_iterations > budget.max_iterations
        if reason == "no_progress":
            assert built.max_stall_rounds == 0
            assert built.max_iterations > DEFAULT_MAX_ITERATIONS
            assert "--max-iterations" in command.split()

    def test_uncapped_resume_guidance_formats_without_a_round_cap(self, tmp_path) -> None:
        budget = IterativeBudget(max_iterations=None, budget_seconds=3000)
        base = "plan-tool detail demo --step 2"
        flags = "--iterate --force"
        prefix = f"{base} {flags}"
        stall = loop_resume_command(base, "no_progress", budget, loop_flags=flags)
        assert stall == f"{prefix} --max-stall-rounds 0 --max-iterations {DEFAULT_MAX_ITERATIONS + 1}"
        built = self._budget_of(stall)
        assert built.max_stall_rounds == 0
        assert built.max_iterations > DEFAULT_MAX_ITERATIONS
        assert loop_resume_command(
            base, "deadline_exceeded", budget, loop_flags=flags,
        ) == f"{prefix} --iteration-budget 6000"
        assert loop_resume_command(
            base, "time_budget_exceeded", budget, loop_flags=flags,
        ) == prefix
        assert stop_continuation(
            tmp_path / "demo.md", tmp_path, "step 2", budget, safe_base=base, loop_flags=flags,
        ) == prefix

    def test_max_iterations_hint_exceeds_a_cap_already_at_or_above_the_old_literal(self) -> None:
        """A run that used 5 or more rounds was told ``--max-iterations 5``, which is no larger."""
        assert larger_max_iterations(5) > 5

    @pytest.mark.parametrize("cap", [1, 2, 3, 7])
    def test_hinted_cap_exceeds_the_exhausted_cap(self, cap: int) -> None:
        budget = IterativeBudget(enabled=True, max_iterations=cap)
        built = self._budget_of(
            loop_resume_command(
                "plan-tool detail demo --step 1", "max_iterations", budget,
                loop_flags="--iterate --force",
            )
        )
        assert built.max_iterations > cap


def test_a_latched_request_replaced_by_an_invalid_entry_is_still_honored_once(tmp_path):
    # The boundary latched a real regular file and the work already stopped, so
    # the command reports the stop even though the entry became a directory
    # before consumption. Support is disabled for any later boundary.
    path = tmp_path / ".plan-tool" / "stop"
    stop = StopRequest.start(tmp_path, eligible=True)
    path.touch()
    assert stop.observe()
    path.unlink()
    path.mkdir()
    assert stop.consume() == "stop_requested"
    assert stop.consumed
    assert path.is_dir()  # the replacement entry is never touched


@pytest.mark.parametrize(
    ("command", "description", "expected"),
    [
        ("plan-tool detail p --step 2", "resume body 2", "- `plan-tool detail p --step 2` — resume body 2."),
        ("plan-tool detail p --step 2", "resume body 2.", "- `plan-tool detail p --step 2` — resume body 2."),
        (
            "Resume manually in /repo for plan /repo/p.md.",
            "Verify plan selection.",
            "- Resume manually in /repo for plan /repo/p.md — Verify plan selection.",
        ),
    ],
)
def test_manual_resume_guidance_is_plain_text_and_never_double_punctuated(
    command, description, expected,
):
    # A manual line is guidance, not something to paste, so it is not backticked;
    # a description that already ends in a period is not given a second one.
    from plan_tool.convergence import stop_next_step_bullet

    assert stop_next_step_bullet(command, description) == expected


def test_a_stop_stays_honored_when_deleting_the_request_file_fails(tmp_path, monkeypatch):
    # Observed at a boundary, the stop is real work already done: failing to
    # delete the file disables further stop support but must not un-honor it,
    # or the parent reports an ordinary finish while the audit says it stopped.
    path = tmp_path / ".plan-tool" / "stop"
    stop = StopRequest.start(tmp_path, eligible=True)
    path.touch()
    assert stop.observe()

    def denied(self):
        raise PermissionError("read-only")

    monkeypatch.setattr(type(path), "unlink", denied)
    assert stop.consume() == "stop_requested"
    assert stop.consumed


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        # Selectors go before the subcommand, loop flags after it.
        (
            "plan-tool detail demo --step 1 --iterate",
            "plan-tool --backend codex --model m1 detail demo --step 1 --iterate "
            "--no-triage --max-iterations 5",
        ),
        # A flag the command already sets wins over the invocation's.
        (
            "plan-tool --backend claude completeness-audit demo --max-iterations 9",
            "plan-tool --model m1 --backend claude completeness-audit demo "
            "--max-iterations 9 --no-triage",
        ),
        # A subcommand without the loop flags gets selectors only.
        (
            "plan-tool reconcile-plan demo",
            "plan-tool --backend codex --model m1 reconcile-plan demo",
        ),
        ("Resume manually in /repo for plan p.md.", "Resume manually in /repo for plan p.md."),
    ],
)
def test_printed_commands_keep_the_settings_the_operator_started_with(command, expected):
    from plan_tool.convergence import invocation_flags, with_invocation_flags

    selectors = [("--backend", "codex"), ("--model", "m1")]
    loop = [("--no-triage",), ("--max-iterations", "5")]
    with invocation_flags(selectors, loop):
        assert with_invocation_flags(command) == expected
    assert with_invocation_flags(command) == command  # nothing leaks past the run


def test_the_cli_records_only_the_flags_that_were_passed(tmp_path, monkeypatch):
    # Defaults must not be echoed: a resume should read like what was typed.
    from plan_tool.cli import app, build_parser

    parser = build_parser()
    plain = parser.parse_args(["detail", "demo"])
    assert app._printed_command_flags(plain) == ([], [])

    chosen = parser.parse_args([
        "--backend", "codex", "--model", "m1", "--repo-root", str(tmp_path),
        "detail", "demo", "-y", "--include-info", "--no-triage", "--max-iterations", "4",
        "--iteration-budget", "60",
    ])
    selectors, loop = app._printed_command_flags(chosen)
    assert selectors == [
        ("--repo-root", str(tmp_path.resolve())), ("--backend", "codex"), ("--model", "m1"),
    ]
    assert loop == [
        ("--yes",), ("--include-info",), ("--no-triage",),
        ("--max-iterations", "4"), ("--iteration-budget", "60"),
    ]


@pytest.mark.parametrize("variant", ["marginal", "stage_failure"])
def test_every_command_in_creates_open_findings_banner_parses(variant):
    # The banner once told the operator to run `plan-tool completeness`, which
    # does not exist; parse each printed command with the real parser.
    import shlex

    from plan_tool.cli import build_parser
    from plan_tool.convergence import invocation_flags
    from plan_tool.create import _open_findings_hints

    with invocation_flags([("--model", "m1")], [("--no-triage",)]):
        lines = _open_findings_hints("demo", 2, variant=variant)
    assert lines
    for line in lines:
        command = line.split("#", 1)[0].strip()
        parsed = build_parser().parse_args(shlex.split(command)[1:])
        assert parsed.model == "m1", command


@pytest.mark.parametrize(("chosen", "expected"), [(None, 4), (20, 20)])
def test_a_stall_retry_keeps_the_round_cap_the_operator_chose(chosen, expected):
    from plan_tool.convergence import IterativeBudget, loop_resume_command

    command = loop_resume_command(
        "plan-tool detail demo", "no_progress", IterativeBudget(max_iterations=chosen),
    )
    assert command.endswith(f"--max-stall-rounds 0 --max-iterations {expected}")


def test_a_create_rerun_never_carries_yes_and_an_odd_name_is_left_alone():
    from plan_tool.convergence import invocation_flags, with_invocation_flags

    with invocation_flags([("--model", "m1")], [("--yes",), ("--no-triage",)]):
        # --yes would answer the replace prompt with "no" and refuse the re-run.
        assert with_invocation_flags("plan-tool create demo") == (
            "plan-tool --model m1 create demo --no-triage"
        )
        assert with_invocation_flags("plan-tool detail bob's-plan") == "plan-tool detail bob's-plan"


def test_create_does_not_record_a_plans_dir_it_never_reads(tmp_path):
    from plan_tool.cli import app, build_parser

    parser = build_parser()
    for command, recorded in (("create", False), ("detail", True)):
        args = parser.parse_args(["--plans-dir", str(tmp_path), command, "demo"])
        flags = [group[0] for group in app._printed_command_flags(args)[0]]
        assert ("--plans-dir" in flags) is recorded


def test_a_plain_retry_line_does_not_carry_the_limit_that_just_ran_out():
    # Copying it would stop at the same cap; the reason-specific line below it
    # carries the enlarged value instead.
    from plan_tool.convergence import LIMIT_FLAGS, invocation_flags, with_invocation_flags

    loop = [("--max-iterations", "3"), ("--iteration-budget", "60"), ("--no-triage",)]
    with invocation_flags([], loop):
        assert with_invocation_flags("plan-tool detail demo --iterate", skip=LIMIT_FLAGS) == (
            "plan-tool detail demo --iterate --no-triage"
        )
