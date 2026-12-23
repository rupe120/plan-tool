# Bug backlog drain: standing pickup

Use this handoff to drain `BUG_BACKLOG.md` one entry at a time. It records the
procedure and its fence, not a queue override: `BUG_BACKLOG.md` owns the
entries and [`docs/TRACKING.md`](../docs/TRACKING.md) owns the labels and
promotion rules. Delete this file when the drain route is retired; per
[`README.md`](README.md) § Retention, anything durable moves to its canonical
home first.

## Queue order

1. `BUG`, then `RISK`, then `MINOR`, top to bottom within a section.
2. Skip an entry that carries only `- **Promoted:** <key>`: its Jira ticket
   holds the brief.
3. Skip the `## ROADMAP` section: it is owner-tracked and not part of the
   drain.
4. This handoff drains `BUG_BACKLOG.md` only. Ordering across files, and
   Jira promotion, are the lead's call (`docs/TRACKING.md`).
5. Take an entry only when its Route is `direct` and its Readiness is `ready`
   (labels: `docs/TRACKING.md` § "Labels every entry carries"). Surface every
   other entry to the user instead of picking it up: `Route: plan` (use
   `plan-tool`) and any other Readiness (`decision-needed`, `evidence-gated`,
   `blocked-on #N`, `parked`).
6. An entry with no Route or Readiness label: read it, map an older
   `Approach:` tag per TRACKING, label it, and take it only if the result is
   `direct` + `ready`.

## Per-entry procedure

1. **Confirm the claim against tests before editing.** Read the test module
   covering the target code (`plan_tool/X.py` → `tests/test_X.py`). A passing
   test that pins the current behavior outranks a plausible static diagnosis.
   If the claim is refuted, report that with the evidence and do not fix.
2. **Name the defect class in one sentence, then enumerate sites** by
   identifier and by vocabulary before editing any of them. Apply at every
   site, or say per site why it stays.
3. **State the property the fix must produce**, then trace the mechanic
   against the common input, not only the edge case. Make the smallest change
   that makes the entry true.
4. **Add regression coverage that fails under the prior behavior** and name
   the test for the invariant it pins. Verify by mutation: break the fix and
   watch the test go red.
5. **Run focused tests, then the full suite**
   (`uv run pytest tests/ -q -n auto`, in the background with a named log under
   `.tmp/`, prefixed `set -o pipefail &&` when piped). A red sibling test
   during a class-wide fix is expected; read each one to decide carve-out or
   missed site.
6. **Review the complete diff** for sibling call sites, docs, and error
   outcomes the fix implies. Run `/code-review` after committing, at the depth
   in [Review depth](#review-depth).
7. **Remove only the fulfilled entry** (or its promotion stub) and any obsolete
   references. Do not describe a retired risk as fixed; a retirement is
   recorded in
   [`docs/history/backlog-decisions.md`](../docs/history/backlog-decisions.md)
   with its re-open condition.
8. **Commit one bounded concern per commit**: the fix and its tests in one,
   the backlog removal in another when they are independent. Pushing or opening
   a PR needs a separate go-ahead.

## Review depth

| Change | Review |
| --- | --- |
| One site, Tier `beginner` or `junior`, and a test that fails without the fix | One `medium` pass. Run another only after a pass that finds an important bug, once it is fixed. |
| Anything else, and any change to rollback, commit, or retry behavior | `high` passes until two in a row are low-yield (`handoffs/README.md` § Retention defines converged). |

A single clean or low-yield `medium` pass is the low-yield exit of `CLAUDE.md` §
"Severity-aware conceptual-audit stopping rule" for the first row. That rule's
other two exits apply to both rows. Related entries that share files may share
one review; each still gets its own commit and its own removal.

## Stop conditions

- One area keeps producing defects: before the third fix in the same mechanism,
  including open entries about it, ask the user whether to keep, simplify, or
  remove the mechanism.
- The same finding resurfaces across review rounds, or a fix needs structural
  rework that cannot land inline: stop and surface it to the user, or file it
  in `BUG_BACKLOG.md` / `BACKLOG.md`.
- A fix would touch an unrelated concern: file a backlog entry instead of
  folding it in.
- A scope or design decision appears: surface it to the user rather than
  self-adjudicating.

## Session log

Record each drained entry as one dated line: entry heading, disposition
(`fixed <commit>`, `refuted <evidence>`, `declined <reason>`,
`tracked <backlog id>`, or `pending`), and the commit that removed the entry.
A change that goes through a review loop keeps its pass-by-pass record in its
own ledger (`handoffs/README.md` § "Review ledgers"); the line here points to it.
Drop a `fixed` line once its change has merged to `main`, and a `refuted`,
`declined`, or `tracked` line once its evidence lives in `BUG_BACKLOG.md`,
`BACKLOG.md`, or `docs/history/backlog-decisions.md`; keep `pending` lines until
they resolve.

- 2026-11-13 — `create --from-existing` records `source_seed` as the seed it
  then archives (`BUG_BACKLOG.md`, BUG section): `pending`, narrowed to the
  roadmap-published case and `evidence-gated`. A one-step throwaway run at
  plan-tool 1.3.1 did not reproduce the HIGH for a plain `plan-seeds/` seed
  (`source_seed` stayed `plan-seeds/greeter.md` after the move to
  `plan-seeds/archive/`; the audit still read the seed and raised no finding
  about the path). The roadmap-published case (`plan-seed-drafts/`) is
  **untested**. Existing test
  `test_source_seed_survives_the_cli_archiving_its_own_seed` pins the recorded
  pre-archival path. The same run filed a second entry (the audit emitted a
  "no gap here" confirmation as a blocking medium finding), `evidence-gated`.
- 2026-11-13 — `create --from-existing` crashes with "concept scope contains
  duplicate IDs" (`BUG_BACKLOG.md`, BUG section): `pending`, narrowed to
  `evidence-gated`. Not reproduced at 1.3.1 with the entry's nine-heading seed
  and a stubbed distill; the original distill response is not retained. No
  code or test change: the scratch test was discarded because it could not be
  shown to fail under the old behavior. A repeated non-canonical heading in a
  direct-ready seed did crash with the same message; `create` now refuses it
  with the headings named (PR #199, merged 2026-11-13).
- 2026-11-15 — out-of-tree detail archive writes: `pending`, narrowed to
  `detail --split` renames and `evidence-gated` (`detail --force` never writes
  outside `plan-details/<slug>/`; none of 1,033 declared pointers is out of
  tree).
- 2026-12-20 — A failed `run` gate's `status_note` drops the end of the gate
  output (`BUG_BACKLOG.md`, after ROADMAP): `fixed 1827b6b97`. Review
  converged on passes 2–3 against `4634e3731..aae359dda`. Ledger:
  `handoffs/run-and-completeness.md` § "Gate `status_note` keeps the tail
  end".
- 2026-12-22 — drain on branch `fix/gate-interrupt-test`, not yet pushed; each
  removed by its fixing commit: gate interrupt test `fixed 71eba4699`; scope-out
  interrupt rollback `fixed 7ecc8e16a..b378e5eb9`; escalated split over gapped
  ids `fixed 1ea14db64`; `reconcile-code` subject `fixed 11894d177`; double
  `run_end` `fixed c03ebf19f`; gate child pid race `fixed f441196ca` (the
  timeout test keeps its 1s window: it cannot wait before its own kill);
  `split`/`merge` archive journal `fixed f5f9a7316`, which also removed the pid
  race entry.
- 2026-12-23 — `split`/`merge` overwrite on a failed collision archive
  `fixed 69d988bd9`; the step-reference report was simplified (owner decision) in
  `26e4c18a9`; stale heading on a kept file name and after a rollback `fixed
  9846ffbfa`. Review converged after two low-yield passes each.
- 2026-12-23 — report lists extra lines: `declined` (owner decision;
  `docs/history/backlog-decisions.md`). Escalated split prints no report:
  `tracked`, `evidence-gated` in `BUG_BACKLOG.md`. `detail --force` overwrite:
  fixed on this branch.

## Deliberately not in this handoff

- A snapshot of the current queue: it goes stale on the next drain, so read
  `BUG_BACKLOG.md` at the start of each session.
- Roadmap-owned entries and Jira promotion: the lead owns both.
- New concurrency or parallel fan-out to speed the drain: the tool is serial by
  design.
