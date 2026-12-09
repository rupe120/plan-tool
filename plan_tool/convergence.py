"""Iteration-budget bookkeeping, convergence checks, and graceful stop requests.

Provides the primitives that steps 2--4 (cmd_create, cmd_detail, cmd_run)
each wrap around their own claude-invocation loop: an ``IterativeBudget``
configuration, a mutable ``ConvergenceState`` carrying finding-set history,
the ``finding_set_delta`` set-algebra helper, the ``is_marginal`` plateau
detector, and the ``should_continue`` stop predicate.

This module is intentionally narrow:

- no claude shell-out (orchestrator-level concern; lives in callers),
- no CLI surface (``--iterate`` / ``--max-iterations`` flags land in step 5),
- no first-party ``plan_tool.*`` imports (keeps the dependency graph a tree
  and lets callers in steps 2/3/4 wire in parallel without load-order cycles),
- no third-party dependencies (stdlib-only).
"""

from __future__ import annotations

import contextlib
import shlex
import stat
import sys
import time
from collections import Counter
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable


if TYPE_CHECKING:
    from plan_tool.review import Recommendation


# Round ceiling for the reconcile loops and for direct ``IterativeBudget``
# construction; also the floor ``larger_max_iterations`` raises a hint above.
# ``create``, ``detail``, ``completeness-audit``, ``split`` and ``merge`` have no
# default round cap: the stall rule ends them, and ``--max-iterations N`` adds an
# opt-in cap.
DEFAULT_MAX_ITERATIONS = 3

DEFAULT_ITERATION_BUDGET_SECONDS = 1800


def larger_iteration_budget_seconds(budget_seconds: int) -> int:
    """A ``--iteration-budget`` value above ``budget_seconds`` for resume hints.

    Doubles the effective deadline; the default is the floor so a deadline set
    below it never hints at a value lower than the default.
    """
    return max(2 * budget_seconds, DEFAULT_ITERATION_BUDGET_SECONDS)


def larger_max_iterations(max_iterations: int) -> int:
    """A ``--max-iterations`` value above ``max_iterations`` for resume hints.

    Doubles the exhausted cap, with a floor of one round above the default.
    """
    return max(2 * max_iterations, DEFAULT_MAX_ITERATIONS + 1)


_SELECTOR_FLAGS = frozenset({"--repo-root", "--manifest", "--plans-dir", "--backend", "--model"})
# Subcommands that accept the shared loop flags.
_LOOP_COMMANDS = frozenset({"create", "detail", "completeness-audit", "split", "merge"})
_invocation: ContextVar[tuple[tuple[tuple[str, ...], ...], tuple[tuple[str, ...], ...]]] = (
    ContextVar("plan_tool_invocation_flags", default=((), ()))
)


# For a plain retry line: carrying the limit that just ran out would stop it again.
LIMIT_FLAGS = frozenset({"--max-iterations", "--iteration-budget", "--time-budget"})


@contextlib.contextmanager
def invocation_flags(
    selectors: Iterable[tuple[str, ...]], loop: Iterable[tuple[str, ...]]
):
    """Record the flags this invocation passed, for the resume commands it prints."""
    token = _invocation.set((tuple(selectors), tuple(loop)))
    try:
        yield
    finally:
        _invocation.reset(token)


def with_invocation_flags(
    command: str, *, loop_flags: bool = True, skip: frozenset[str] = frozenset()
) -> str:
    """Give a printed ``plan-tool`` command the settings the operator started with.

    Backend, model and selector flags go before the subcommand; loop flags go
    after it, only for subcommands that accept them. A flag the command already
    sets wins, and anything that is not a ``plan-tool`` command is returned as is,
    as is one that does not parse (a quote in a hand-registered plan name).
    ``skip`` names flags the caller decides for itself.
    """
    selectors, loop = _invocation.get()
    if not (selectors or loop) or not command.startswith("plan-tool "):
        return command
    try:
        tokens = shlex.split(command)[1:]
    except ValueError:
        return command
    present = set(tokens)
    head = [
        part for group in selectors
        if group[0] not in present and group[0] not in skip for part in group
    ]
    index = 0
    while index < len(tokens) and tokens[index] in _SELECTOR_FLAGS:
        index += 2
    tail: list[str] = []
    if loop_flags and index < len(tokens) and tokens[index] in _LOOP_COMMANDS:
        # A ``create`` re-run with --yes answers "replace?" with no and refuses.
        if "-y" in present or tokens[index] == "create":
            present.add("--yes")
        tail = [
            part for group in loop
            if group[0] not in present and group[0] not in skip for part in group
        ]
    if not (head or tail):
        return command
    return shlex.join(["plan-tool", *head, *tokens, *tail])


def loop_resume_command(
    base: str, reason: str, budget: "IterativeBudget", *, loop_flags: str = ""
) -> str:
    """The command that resumes a loop stopped for ``reason``, built from its budget.

    ``base`` is the command up to its target (``plan-tool detail demo --step 1``);
    ``loop_flags`` are the flags a command needs for its loop to run at all
    (``--iterate`` where ``--iterate`` defaults off, plus ``--force`` where a
    written body is skipped without it). Deadline and round-cap hints enlarge
    the exhausted limit. A stall retry sets an explicit round cap.
    """
    stop_flag = ""
    if reason == "deadline_exceeded":
        stop_flag = (
            f"--iteration-budget {larger_iteration_budget_seconds(budget.budget_seconds)}"
        )
    elif reason == "max_iterations" and budget.max_iterations is not None:
        stop_flag = f"--max-iterations {larger_max_iterations(budget.max_iterations)}"
    elif reason == "no_progress":
        # Keep a cap the operator chose; otherwise pair the lifted stall limit with one.
        cap = budget.max_iterations or DEFAULT_MAX_ITERATIONS + 1
        stop_flag = f"--max-stall-rounds 0 --max-iterations {cap}"
    return with_invocation_flags(
        " ".join(part for part in (base, loop_flags, stop_flag) if part)
    )


STOP_REQUESTED = "stop_requested"


@dataclass
class StopRequest:
    """Share one state through nested work while holding the root's mutation lock."""

    path: Path
    _enabled: bool = True
    _requested: bool = False
    _consumed: bool = False
    _announced_path: Path | None = field(default=None, init=False, repr=False, compare=False)

    @classmethod
    def start(cls, root: Path, *, eligible: bool) -> StopRequest:
        """Clear a stale request after the caller establishes Git eligibility."""
        state = cls(root / ".plan-tool" / "stop")
        if not eligible:
            state._disable("the request path is tracked or staged")
            return state
        try:
            state.path.parent.mkdir(exist_ok=True)
        except OSError as exc:
            state._disable(str(exc))
            return state
        state._remove_request()
        if state._enabled:
            print(f"Graceful stop request path: {state.path}", file=sys.stderr, flush=True)
            state._announced_path = state.path
        return state

    @property
    def announced_path(self) -> Path | None:
        """Return the announced path while stop support remains active."""
        if self._enabled and not self._consumed:
            return self._announced_path
        return None

    @property
    def consumed(self) -> bool:
        """True once the owner honored and removed the request."""
        return self._consumed

    def observe(self) -> bool:
        """Latch a stop at a successful inner boundary without consuming it."""
        if self._consumed:
            return True
        if not self._enabled:
            return False
        if not self._requested:
            self._requested = self._regular_request_exists()
        return self._requested

    def consume(self) -> str | None:
        """Report the stop after the owner finishes its required bookkeeping."""
        if self._consumed:
            return STOP_REQUESTED
        requested = self._requested
        removed = self._remove_request()
        # A stop latched at a boundary is honored whatever then happens to the
        # file (it may not delete, or may be replaced, which disables further
        # support): the work already stopped. Without a latch only a stale
        # request this call removed counts.
        self._consumed = requested or (self._enabled and removed)
        return STOP_REQUESTED if self._consumed else None

    def _regular_request_exists(self) -> bool:
        if not self._enabled:
            return False
        try:
            mode = self.path.lstat().st_mode
        except FileNotFoundError:
            return False
        except OSError as exc:
            self._disable(str(exc))
            return False
        if not stat.S_ISREG(mode):
            self._disable("the request entry must be a regular file")
            return False
        return True

    def _remove_request(self) -> bool:
        if not self._regular_request_exists():
            return False
        try:
            self.path.unlink()
        except FileNotFoundError:
            return False
        except OSError as exc:
            self._disable(str(exc))
            return False
        return True

    def _disable(self, reason: str) -> None:
        self._enabled = False
        self._requested = False
        print(
            f"Warning: graceful stop disabled for {self.path}: {reason}",
            file=sys.stderr,
            flush=True,
        )


def stop_continuation(
    plan_path: Path,
    checkout: Path,
    pending_work: str,
    budget: IterativeBudget,
    *,
    safe_base: str | None = None,
    loop_flags: str = "",
) -> str:
    """Format a caller-approved continuation or identify work to resume manually."""
    if safe_base:
        return loop_resume_command(safe_base, STOP_REQUESTED, budget, loop_flags=loop_flags)
    return f"Resume manually in {checkout} for plan {plan_path}. Pending work: {pending_work}"


MANUAL_RESUME_PREFIX = "Resume manually"


def stop_next_step_bullet(command: str, description: str) -> str:
    """One report bullet for a stop continuation; manual guidance is not a command."""
    note = description.rstrip(".")
    if command.startswith(MANUAL_RESUME_PREFIX):
        return f"- {command.rstrip('.')} — {note}."
    return f"- `{command}` — {note}."


MARGINAL_OVERLAP_THRESHOLD = 0.5

# Default number of consecutive no-net-progress rounds tolerated before
# ``should_continue`` fires ``"no_progress"``. See ``IterativeBudget``.
DEFAULT_MAX_STALL_ROUNDS = 2


BLOCKING_SEVERITIES: frozenset[str] = frozenset({"medium", "high", "critical"})

STAGE_BARE = "bare"
STAGE_DETAIL = "detail"

CONCEPTUAL_SOURCES: frozenset[str] = frozenset(
    {"plan-correctness", "plan-completeness"}
)
_VALID_STAGES: frozenset[str] = frozenset({STAGE_BARE, STAGE_DETAIL})


def is_blocking(severity: str) -> bool:
    """Return True for severities that should block iteration exit.

    "Blocking" means at least ``medium``. ``nit`` and ``info``
    findings are advisory and shouldn't keep the loop running on
    their own. Used by iteration loops to set
    ``ConvergenceState.has_blocking_findings`` so ``should_continue``
    can fire the ``"no_blocking_findings"`` early-exit.
    """
    return severity.lower() in BLOCKING_SEVERITIES


def _is_blocking_impact_baseline(rec: Recommendation) -> bool:
    """Return the baseline severity-or-high-impact blocking decision.

    High-impact advisory recommendations block iteration exit, while every
    existing severity-based block remains blocking regardless of impact.
    """
    return rec.impact == "high" or is_blocking(rec.severity)


def _medium_conceptual_docs_domain(
    rec: Recommendation,
    classify_domain: Callable[[Recommendation], str] | None,
) -> bool:
    """True for a medium-severity conceptual finding classified ``"docs"``.

    Shared by :func:`is_blocking_impact` and :func:`is_blocking_finding` so
    the docs exemption can't drift between them. ``False`` (never exempt)
    when ``classify_domain`` is omitted -- fail-safe, matches both callers'
    conservative default. See docs/how-to/pipeline/audit.md's "Conceptual bar set" and
    "Calibrated impact-aware convergence" for the rationale.
    """
    if classify_domain is None:
        return False
    if rec.source not in CONCEPTUAL_SOURCES:
        return False
    if rec.severity.lower() != "medium":
        return False
    return classify_domain(rec) == "docs"


def is_blocking_impact(
    rec: Recommendation,
    *,
    demote_low_impact_medium: Callable[[Recommendation], bool] | None = None,
    classify_domain: Callable[[Recommendation], str] | None = None,
) -> bool:
    """Return True when a recommendation blocks convergence.

    ``demote_low_impact_medium`` may opt out only an explicit low-impact,
    medium-severity baseline block. High-impact and high/critical-severity
    findings always block; advisory findings never consult either callback.
    ``classify_domain`` applies :func:`_medium_conceptual_docs_domain`'s
    exemption; reconcile-loop callers omit it deliberately (see
    docs/how-to/pipeline/audit.md).
    """
    if rec.impact == "high":
        return True
    if rec.severity in {"high", "critical"}:
        return True
    if _medium_conceptual_docs_domain(rec, classify_domain):
        return False
    if (
        rec.impact == "low"
        and rec.severity == "medium"
        and demote_low_impact_medium is not None
    ):
        return not demote_low_impact_medium(rec)
    return _is_blocking_impact_baseline(rec)


def is_blocking_finding(
    rec: Recommendation,
    *,
    stage: str,
    classify_domain: Callable[[Recommendation], str] | None = None,
) -> bool:
    """Return True when a conceptual finding blocks under the audit-stage bar.

    Non-conceptual findings use ``is_blocking(severity)`` only. ``nit``/
    ``info`` never block; ``high``/``critical`` always block. Bare-stage
    ``plan-completeness`` medium never blocks, independent of domain
    (detail-level completeness is judged once the detail bundle exists).
    Every other medium finding blocks unless
    :func:`_medium_conceptual_docs_domain` exempts it -- same rule at both
    stages; see docs/how-to/pipeline/audit.md's "Conceptual bar set" for why bare stage
    doesn't get a separate ``"unknown"`` carve-out.
    """
    if stage not in _VALID_STAGES:
        raise ValueError(f"invalid stage: {stage!r}")

    if rec.source not in CONCEPTUAL_SOURCES:
        return is_blocking(rec.severity)

    severity = rec.severity.lower()
    if severity in {"nit", "info"}:
        return False

    if severity in {"high", "critical"}:
        return True

    if severity != "medium":
        return False

    if stage == STAGE_BARE and rec.source == "plan-completeness":
        return False

    return not _medium_conceptual_docs_domain(rec, classify_domain)


@dataclass(frozen=True)
class IterativeBudget:
    """Configuration for one iteration loop.

    ``max_iterations`` caps the number of claude-invocation rounds, or is
    ``None`` for an uncapped loop.
    ``budget_seconds`` is a *debounced no-progress deadline*, not a cap
    on total loop wall-clock: it fires only once ``budget_seconds``
    have elapsed since the last recorded unit of forward progress
    (``record_iteration`` / ``touch``), checked between rounds -- an
    in-flight claude call, even a 15-20+ minute ``apply_finding``, is
    always allowed to finish, and its completion resets the timer. A
    steadily-progressing loop can run far longer than ``budget_seconds``
    in total; see ``ConvergenceState.last_activity_at`` for the debounce
    mechanics and ``hard_budget_seconds`` below for the non-debounced
    total-elapsed cap this is deliberately distinct from.
    ``enabled`` is the kill-switch for ``--no-iterate``: when False,
    callers should perform exactly one claude pass and skip the
    convergence loop entirely.

    ``hard_budget_seconds`` is the **cooperative wall-clock cap** (BACKLOG
    #123): a *non-debounced* total-elapsed deadline (measured from
    ``op_started_at``) that stops the loop at the next round boundary even
    while still making progress, so the op lands cleanly before an external
    ceiling instead of being SIGKILL'd mid-call. Distinct from the debounced
    ``budget_seconds`` stall deadline. ``0`` (default) disables it — no clock
    consulted, behavior unchanged. See ``docs/how-to/recovery/README.md`` for the full
    contrast and the granularity floor, an accepted limit (#124, discarded).

    ``max_stall_rounds`` is the net-progress safety valve. Convergence
    is detected by comparing finding-*ID* sets across rounds, but a
    subjective claude audit (plan-audit, reconcile) re-phrases the same
    concept each round, minting a fresh content-hash id every time --
    so the ID-overlap checks (``is_marginal`` / ``"converged"``) never
    fire and the loop burns to ``max_iterations``. This counts rounds
    where the open-finding *count* did not strictly shrink and stops
    once that streak hits the threshold, regardless of whether the IDs
    line up. ``0`` disables the check; the default ``2`` means "two
    consecutive rounds with no net progress -> stop". By default a round
    makes progress only when the count falls below the previous round's;
    ``track_lowest_open_count`` (the uncapped loops) requires a new lowest
    count since the initial scan, which also guarantees termination.
    """

    max_iterations: int | None = DEFAULT_MAX_ITERATIONS
    budget_seconds: int = DEFAULT_ITERATION_BUDGET_SECONDS
    enabled: bool = True
    max_stall_rounds: int = DEFAULT_MAX_STALL_ROUNDS
    hard_budget_seconds: int = 0
    # Runtime anchor (NOT user config) for the hard cap: a ``time.monotonic()``
    # reading stamped once at op entry (`_resolve_iterative_budget`) so the cap
    # measures TOTAL op wall-clock across detail steps. ``None`` falls back
    # to per-loop ``started_at``.
    op_started_at: float | None = None
    track_lowest_open_count: bool = False

    def __post_init__(self) -> None:
        if self.max_iterations is not None and self.max_iterations < 0:
            raise ValueError(
                f"max_iterations must be >= 0, got {self.max_iterations}"
            )
        if self.budget_seconds < 0:
            raise ValueError(
                f"budget_seconds must be >= 0, got {self.budget_seconds}"
            )
        if self.max_stall_rounds < 0:
            raise ValueError(
                f"max_stall_rounds must be >= 0, got {self.max_stall_rounds}"
            )
        if self.hard_budget_seconds < 0:
            raise ValueError(
                f"hard_budget_seconds must be >= 0, got {self.hard_budget_seconds}"
            )


@dataclass
class ConvergenceState:
    """Mutable bookkeeping for one in-flight iteration loop.

    ``iteration`` is the 1-indexed round counter (round 1 is the first
    post-initial-pass loop iteration -- the initial claude call that
    produces the artifact is round 0 by convention and isn't counted
    against ``max_iterations``).

    ``previous_finding_ids`` holds the set of finding IDs surfaced by
    the prior iteration's review pass; ``current_finding_ids`` holds
    the latest. ``record_iteration`` advances both atomically and
    refreshes ``last_activity_at`` so the budget timer debounces on
    forward progress.

    ``started_at`` is captured at construction (for total-elapsed
    logging) and never moves. ``last_activity_at`` is the *debounced*
    timestamp used by ``should_continue`` -- it resets every time
    ``record_iteration`` or ``touch`` is called, so a single
    long-running ``apply_finding`` (10-15 min is normal) won't
    spuriously trip the deadline as long as the loop is making
    progress. Tests inject ``now_fn`` to make the check deterministic.

    NOTE: ``last_activity_at`` is stamped at construction. A caller that
    does minutes-long round-0 work (an up-front claude audit/scan)
    *between* constructing the state and its first ``should_continue``
    must ``touch(state)`` after that work, or the deadline can fire at
    iteration 0 before the loop applies anything. Round-0 work is
    excluded from ``max_iterations``; the budget timer must match.
    """

    budget: IterativeBudget
    iteration: int = 0
    previous_finding_ids: frozenset[str] = field(default_factory=frozenset)
    current_finding_ids: frozenset[str] = field(default_factory=frozenset)
    started_at: float = field(default_factory=time.monotonic)
    last_activity_at: float = field(default_factory=time.monotonic)
    # When True, the current iteration's findings include at least one
    # medium+ severity. When False (and iteration > 0), should_continue
    # fires "no_blocking_findings" so the loop doesn't churn on
    # advisory nit/info-only rounds. Defaults True so callers that
    # don't update this field keep the pre-existing behavior.
    has_blocking_findings: bool = True
    # Consecutive rounds without a strict reduction against the selected baseline.
    stall_rounds: int = 0
    lowest_open_count: int | None = None


def finding_set_delta(
    previous: Iterable[str], current: Iterable[str]
) -> tuple[frozenset[str], frozenset[str], frozenset[str]]:
    """Return ``(introduced, resolved, persisted)`` ID-set deltas.

    Mirrors the set algebra in ``launcher._compute_findings_delta`` but
    on raw ID strings rather than ``Recommendation`` tuples, so the same
    primitive serves both apply-finding's regression check and the
    iteration loop's progress check.
    """
    prev_set = frozenset(previous)
    curr_set = frozenset(current)
    introduced = curr_set - prev_set
    resolved = prev_set - curr_set
    persisted = curr_set & prev_set
    return introduced, resolved, persisted


def render_round_summary(
    round_number: int | str | None,
    *,
    round_label: str = "Repair round",
    open_severities: Iterable[str] | None = None,
    resolved: int | None = None,
    new: int | None = None,
    carried_over: int | None = None,
    elapsed_seconds: float | None = None,
    stall_rounds: int | None = None,
    max_stall_rounds: int | None = None,
    stop_path: Path | None = None,
    include_stop: bool = True,
) -> str:
    """Format caller-supplied round facts, using counts from a comparable delta."""
    unavailable = "unavailable"
    open_findings = unavailable
    if open_severities is not None:
        counts = Counter(open_severities)
        severity_order = ("critical", "high", "medium", "nit", "info")
        ordered = [severity for severity in severity_order if severity in counts]
        ordered.extend(sorted(counts.keys() - set(severity_order)))
        open_findings = ", ".join(f"{counts[severity]} {severity}" for severity in ordered) or "0"

    stall = unavailable
    if max_stall_rounds == 0:
        stall = "disabled"
    elif max_stall_rounds is not None and stall_rounds is not None:
        stall = f"{stall_rounds}/{max_stall_rounds} rounds"

    facts = [
        (round_label, round_number),
        ("Open findings", open_findings),
        ("Resolved", resolved),
        ("New", new),
        ("Carried over", carried_over),
        ("Elapsed", f"{elapsed_seconds:.1f}s" if elapsed_seconds is not None else None),
        ("Stall progress", stall),
    ]
    if include_stop:
        stop = unavailable
        if stop_path is not None:
            stop = (
                f"touch -- {shlex.quote(str(stop_path))}\n"
                "The request takes effect at the next safe point. "
                "A late request, or one made after an error, may not be honored."
            )
        facts.append(("Graceful stop", stop))
    return "\n".join(
        f"{label}: {value if value is not None else unavailable}" for label, value in facts
    )


def is_marginal(
    state: ConvergenceState,
    *,
    threshold: float = MARGINAL_OVERLAP_THRESHOLD,
) -> bool:
    """True when the current iteration's findings overlap the previous
    iteration's by at least ``threshold`` (fraction of *current* set).

    Decision rule:
      - empty current set -> not marginal (converged; the caller's
        convergence check on "current_finding_ids is empty" wins
        before this is consulted).
      - empty previous set with non-empty current -> not marginal
        (the first post-pass iteration has nothing to compare against).
      - otherwise: |current intersect previous| / |current| >= threshold.
    """
    if not state.current_finding_ids:
        return False
    if not state.previous_finding_ids:
        return False
    overlap = state.current_finding_ids & state.previous_finding_ids
    return (len(overlap) / len(state.current_finding_ids)) >= threshold


def should_continue(
    state: ConvergenceState,
    *,
    now_fn: Callable[[], float] = time.monotonic,
) -> tuple[bool, str]:
    """Decide whether to run another iteration.

    Returns ``(continue?, reason)`` so callers can log a one-line
    "stopped because deadline_exceeded" / "stopped because converged"
    line without re-deriving the predicate. Reason codes are stable
    strings the test suite asserts against:

      - ``"disabled"`` -- budget.enabled is False (--no-iterate)
      - ``"max_iterations"`` -- the configured round cap is reached and
        the latest scan still has open findings
      - ``"deadline_exceeded"`` -- wall-clock past
        ``last_activity_at + budget_seconds`` (debounced -- the timer
        resets on every ``record_iteration``/``touch`` call, so the
        deadline really means "no forward progress for this long")
      - ``"converged"`` -- current_finding_ids is empty
      - ``"no_blocking_findings"`` -- only advisory (nit/info) findings
        remain. Set by callers via
        ``state.has_blocking_findings = any(is_blocking(r.severity)
        for r in current_findings)`` before each ``should_continue``
        check. Fires only after the first iteration so a round-0 plan
        with only advisory findings still gets one apply pass.
      - ``"marginal"`` -- is_marginal(state) is True
      - ``"no_progress"`` -- the open-finding count made no progress (it
        failed to fall below the previous round's, or below its lowest since
        the initial scan when ``track_lowest_open_count`` is set) for
        ``budget.max_stall_rounds`` consecutive rounds
        (``record_iteration`` maintains ``state.stall_rounds``). This is
        the ID-agnostic backstop for the case ``is_marginal`` /
        ``"converged"`` can't catch: a subjective claude audit that
        re-phrases the same findings every round, minting fresh
        content-hash ids so the set-overlap checks never trip. Disabled
        when ``max_stall_rounds`` is 0.
      - ``"time_budget_exceeded"`` -- the cooperative wall-clock cap
        (``budget.hard_budget_seconds``, BACKLOG #123): elapsed past the hard
        budget, measured from ``budget.op_started_at`` when set (the op-level
        total-elapsed anchor) else the per-loop ``started_at``. Checked
        **last**, so a loop that would otherwise stop for a natural reason
        (converged / marginal / max_iterations / …) reports that reason
        instead; this fires only to preempt a round that *would continue*.
        Non-debounced (its anchor never moves), so it stops even a
        steadily-progressing loop. Disabled when ``hard_budget_seconds`` is 0.
      - ``"continue"`` -- none of the above; caller runs another round
    """
    if not state.budget.enabled:
        return False, "disabled"
    if state.iteration > 0 and not state.current_finding_ids:
        return False, "converged"
    max_iterations = state.budget.max_iterations
    if max_iterations is not None and state.iteration >= max_iterations:
        return False, "max_iterations"
    if (now_fn() - state.last_activity_at) >= state.budget.budget_seconds:
        return False, "deadline_exceeded"
    if state.iteration > 0 and not state.has_blocking_findings:
        return False, "no_blocking_findings"
    if state.iteration > 0 and is_marginal(state):
        return False, "marginal"
    if (
        state.budget.max_stall_rounds
        and state.iteration > 0
        and state.stall_rounds >= state.budget.max_stall_rounds
    ):
        return False, "no_progress"
    # Cooperative hard wall-clock cap (#123), checked LAST so natural stops
    # keep their reason. Anchored on the op-level ``op_started_at`` when set
    # (so a multi-step op measures TOTAL elapsed, not per-step), else the
    # per-loop ``started_at``; both never move, so this is a true elapsed cap,
    # not the debounced no-progress deadline above. Preempts only a round that
    # would otherwise continue.
    if state.budget.hard_budget_seconds:
        anchor = (
            state.budget.op_started_at
            if state.budget.op_started_at is not None
            else state.started_at
        )
        if (now_fn() - anchor) >= state.budget.hard_budget_seconds:
            return False, "time_budget_exceeded"
    return True, "continue"


def touch(
    state: ConvergenceState,
    *,
    now_fn: Callable[[], float] = time.monotonic,
) -> None:
    """Refresh ``state.last_activity_at`` to debounce the deadline timer.

    Call after any significant unit of work (a completed
    ``apply_finding``, a long claude subprocess return, etc.) so the
    budget_seconds deadline behaves as "no progress for this long"
    rather than "total wall clock from loop start". ``record_iteration``
    calls this automatically.
    """
    state.last_activity_at = now_fn()


def record_iteration(
    state: ConvergenceState, finding_ids: Iterable[str]
) -> None:
    """Atomically advance the iteration counter and roll the finding
    sets forward. Refreshes ``last_activity_at`` so the deadline
    debounces on iteration completion. Callers invoke this *after*
    completing one claude round and re-running the deterministic
    review primitives.

    Also maintains ``stall_rounds`` for the ``"no_progress"`` stop:
    a round counts as a stall when the new open-finding set is
    non-empty and did not strictly shrink versus the selected baseline.
    A seed roll without a baseline and a clean round reset the streak.
    """
    prev = state.current_finding_ids
    curr = frozenset(finding_ids)
    state.previous_finding_ids = prev
    state.current_finding_ids = curr
    state.iteration += 1
    open_count = len(curr)
    baseline = len(prev) if prev else None
    if state.budget.track_lowest_open_count:
        if state.lowest_open_count is not None:
            baseline = state.lowest_open_count
        state.lowest_open_count = open_count if baseline is None else min(baseline, open_count)
    if curr and baseline is not None and open_count >= baseline:
        state.stall_rounds += 1
    else:
        state.stall_rounds = 0
    state.last_activity_at = time.monotonic()
