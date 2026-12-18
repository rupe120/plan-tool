# Tier T5 — export leg / UX / hygiene / cosmetic backlog arc

## File intent

This file is the baseline priority router for tier T5: export-leg work, UX
polish, process/hygiene refactors, and cosmetic/churn items — the lowest of
the five tiers. It is one of five tier-baseline docs (`backlog-arc-tier-t1`
… `t5`) that catalog `BACKLOG.md`'s own curated `Priority (mission-grounded)`
tier membership as standalone routing guides.

## Choose this arc when

Tier T4 is clear (`backlog-arc-tier-t4.md`'s exit
condition holds) and no active feature-breakout arc or `BACKLOG.md`
Now/Next/Blocked/Parked board item is your session's constraint. **Read the
gate below before picking an item from this tier** — several T5 candidates
are deliberately parked behind a concrete demonstrated need, not ready by
default just because they are tier-listed. Membership below matches
`BACKLOG.md` § "Priority bands" as of 2026-12-18.

## Delivery cadence

Commit each resolved backlog item before starting the next one. Plan-tool
work uses committed green-step checkpoints; direct changes include their
regression coverage and backlog retirement in one bounded commit. Do not
push automatically; push only when the user explicitly requests it.

## Decision gates

- [The operator-workflow arc](backlog-arc-operator-workflow.md) selection
  step 4 parks T5 documentation/export/cosmetic candidates "behind a concrete user
  workflow" — a surface is ready when it has a named reader, a named action,
  and a way to tell the action improved. Do not treat tier membership alone
  as readiness.
- **#79 carries a warning**: four of its five original "duplicated helper"
  claims were wrong in the direction that breaks things once machine-checked
  (see `CLAUDE.md` § "A consolidation entry must carry machine-verified
  evidence"). Re-verify every claim in #79–#81 before any merge; do not act
  on the original list's wording.

## Ordered route

Read each item's full `BACKLOG.md` entry before acting; this file does not
restate the work.

1. **#120** — `direct`, `ready`. Close the partial-mutation retry guard's
   baseline-instant fail-open.
2. **#230** — `plan`, `ready`. Extend the shipped `--time-budget` stop to
   durable batch boundaries.
3. **#89** — `plan`, `ready`. Extend `--commit` to `reconcile-code` /
   `reconcile-plan`. The entry's Dependencies line records none outstanding
   after `commit-scoped-to-verb-footprint`. The remaining `BUG_BACKLOG.md`
   entry on `run --commit` committing a concurrent write still says it lands
   before any widening of `--commit` to more verbs.
4. **#149** — `plan`. Compact `detail` schema. The plan
   `detail-verbosity-compact-summary` is on the board's Blocked lane pending
   a run-grade re-baseline; the entry's Readiness label still reads `ready`.
5. **#56** — add a linter (ruff) and pre-commit gate.
6. **#79**–**#80** — the Bucket D consolidation pair. See the decision gate
   above before touching #79's claims.

**#107** and **#81** are parked. **#102** is promoted (IPPT-11). **#308**
shipped 2026-11-03.

## Exit and handoff

This is the last tier. There is no next tier to hand off to — once T5 is
clear, return to `BACKLOG.md`'s Now/Next/Blocked/Parked board for the
current session pick, or `backlog-arc-tier-t1.md` to re-check
whether new T1 work has surfaced since the last full pass.

## Out of scope

This file does not carry any of its items' implementation content — read
each one's full `BACKLOG.md` entry before acting. It does not relax the
decision gate above merely because an item is tier-listed.
