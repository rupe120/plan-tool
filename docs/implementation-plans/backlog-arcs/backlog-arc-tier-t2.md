# Tier T2 — convergence & structural-remedy machinery (P1/P3) backlog arc

## File intent

This file is the baseline priority router for tier T2: convergence and
structural-remedy machinery, spanning `MISSION.md`'s P1 (converge/correctness)
and P3 (keep-true-to-live-code). It is one of five tier-baseline docs
(`backlog-arc-tier-t1` … `t5`) that catalog `BACKLOG.md`'s own curated
`Priority (mission-grounded)` tier membership as standalone routing guides.

## Choose this arc when

Tier T1 is clear (`backlog-arc-tier-t1.md`'s exit condition holds)
and no active feature-breakout arc or `BACKLOG.md` Now/Next/Blocked/Parked
board item is your session's constraint. Membership below matches
`BACKLOG.md` § "Priority bands" as of 2026-12-18.

## Delivery cadence

Commit each resolved backlog item before starting the next one. Plan-tool
work uses committed green-step checkpoints; direct changes include their
regression coverage and backlog retirement in one bounded commit. Do not
push automatically; push only when the user explicitly requests it.

## Ordered route

Read each item's full `BACKLOG.md` entry before acting; this file does not
restate the work.

1. **#180** — `plan`, `evidence-gated`. Rewrite the prose step references that
   `split` / `merge` / `scope-out` report.
2. **#190** — `direct`, `decision-needed`. The refusal of a `done` step or a
   finished plan is shipped; protecting `done` steps in a partly done plan is
   open.
3. **#490** — `plan`, `evidence-gated`. Record a decision on an audit finding
   so the next audit does not re-raise it. The saved-audit pre-check found
   conceptual finding ID drift across invocations.
4. **#540** — `decision-needed`. Completeness audit honoring the plan's
   `risk_profile`. Resolve its conflict with the `risk-profile-3` seed's
   audit fence first.
5. **#71** — parked. Unpark when a `detail --reconcile` apply is seen
   narrowing scope or softening a criterion despite the prompt.

**#488** is P1 and `ready` but routed by `backlog-arc-roadmap.md`.

## Exit and handoff

This tier is clear — proceed to
[tier T3](backlog-arc-tier-t3.md); #190 is deferred
until its decision lands. #180, #490 and #540 stay
until their gates clear; #71 stays until its `Unpark when:` line fires. A
gated or parked item does not by itself hold the tier open.

## Out of scope

This file does not carry the investigation content or decision criteria of
the items above — read each full `BACKLOG.md` entry before acting. It does
not widen to cover unrelated convergence/structural-remedy work that has not
been tier-tagged T2 in `BACKLOG.md`.
