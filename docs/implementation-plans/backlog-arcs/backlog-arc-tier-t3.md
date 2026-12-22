# Tier T3 — deterministic verifiability & grounding (P2), larger backlog arc

## File intent

This file is the baseline priority router for tier T3: `MISSION.md`'s P2
(deterministic verifiability), larger-scoped items. It is one of five
tier-baseline docs (`backlog-arc-tier-t1` … `t5`) that catalog `BACKLOG.md`'s
own curated `Priority (mission-grounded)` tier membership as standalone
routing guides.

## Choose this arc when

Tier T2 is clear (`backlog-arc-tier-t2.md`'s exit
condition holds) and no active feature-breakout arc or `BACKLOG.md`
Now/Next/Blocked/Parked board item is your session's constraint. #327 is
complete; its [seed-ingestion arc](backlog-arc-seed-ingestion.md) records the
delivered route and is not a current T3 pick. Membership below matches
`BACKLOG.md` § "Priority bands" as of 2026-12-18.

## Delivery cadence

Commit each resolved backlog item before starting the next one. Plan-tool
work uses committed green-step checkpoints; direct changes include their
regression coverage and backlog retirement in one bounded commit. Do not
push automatically; push only when the user explicitly requests it.

## Ordered route

Read each item's full `BACKLOG.md` entry before acting; this file does not
restate the work.

1. **#66** — contract-trace audit mode. The readiness lens records a
   spike-gated front: validate contract extraction from plan prose before
   the build.
2. **#202** — each acceptance criterion names its test, checked to exist.
3. **#312** — `detail` grounds on the reference text `create` already fetched.
4. **#332** — `parked`. A run-log sink for `create`'s developer-doc research call.
5. **#539** — `decision-needed`. Exit checks reported as unverified; setting
   `test_command` is the interim workaround.

**#385** is P2 and `evidence-gated` (it waits on a connector consumer that
needs it) and routed by `backlog-arc-roadmap.md`.

## Exit and handoff

This tier is clear — proceed to the remaining idle plans (see `BACKLOG.md`'s
Now/Next/Blocked/Parked board, "Next (idle plans)" row, for the current list
— it is a working, frequently-refreshed list and is not duplicated here to
avoid drift), then to
[tier T4](backlog-arc-tier-t4.md) once #66, #202, #312, and #332 are each
resolved or explicitly deferred with a stated reason in `BACKLOG.md`. #539
stays until its decision lands.

## Out of scope

This file does not carry the implementation content of the items above —
read each full `BACKLOG.md` entry before acting. It does not widen to cover
unrelated verifiability/grounding work that has not been tier-tagged T3 in
`BACKLOG.md`.
