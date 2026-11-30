> **Auto-archived**: this plan was swept on 2026-11-30 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 6 — Remove the shipped #548 entry from `BACKLOG.md`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`BACKLOG.md` loses the `**#548 — Keep standing questions…**` entry, because the work has shipped. No promotion stub is left, since the entry was never promoted. #540 and #545 stay as they are. The rest of `BACKLOG.md` is checked for references to #548 and for prose on the rejected bullet-on-entry storage option. At HEAD both are found only inside the #548 entry, so the removal also clears them. The step reads and edits `BACKLOG.md` as a document only. The `questions` command still never reads it.

## Table of Contents

- [Why](#why) — what an entry left in place would claim
- [Input](#input) — what the sweep found at HEAD
- [Files (creates vs edits)](#files-creates-vs-edits) — the one file touched
- [Implementation](#implementation) — the removal, the sweep, and the cases left alone
- [Verification (non-code step)](#verification-non-code-step) — checks a reviewer can run
- [Acceptance criteria](#acceptance-criteria) — checkable outcomes
- [References](#references) — docs to read
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — work this step leaves out

## Why

`BACKLOG.md` must stay current: a shipped feature's entry is removed, not kept as history (see `BACKLOG.md` § "How to use it", the "Remove a feature's entry when it ships" bullet). With steps 1 to 5 landed, the #548 entry would still read as pending work. It would also keep describing the rejected bullet-on-entry storage option, which the plan's "Out of scope" section refuses.

## Input

- **Entry location:** the `**#548 — …**` heading sits under `## Public onboarding and release candidates`, directly before `**#515 — Verify public onboarding…**`. The entry runs from that heading to the end of its `- **Seed:**` bullet, plus the blank line after it.
- **Promotion stub:** none exists at HEAD. `grep -n "#548" BACKLOG.md` returns only the entry's own heading. The stub form in `docs/TRACKING.md` § "Promotion stubs" does not apply, so no replacement line is written.
- **Prose on the rejected storage option:** `grep -n -i "bullets on backlog\|shape A" BACKLOG.md` matches only inside the #548 entry's "Shape" bullet. Other `BACKLOG.md` hits for "bullet" or "standing question" are unrelated.
- **Entries that stay:** #540 and #545 own their own decisions, and Q1 and Q2 in `QUESTIONS.md` point at them (step 5). The #548 entry's "Look-alikes not merged" text is not copied anywhere else.
- **Limit on verification:** these greps cover `BACKLOG.md` only. They do not prove other documents are free of #548 mentions. See Deferred.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `BACKLOG.md`: delete the #548 entry and its trailing blank line. Make no other edit, unless the re-run sweep below finds a reference the removal invalidates.

## Implementation

**Required (not free to vary):**

- **Remove the whole entry.** Delete from the `**#548 — …**` heading through the `- **Seed:**` bullet, plus one blank line, so exactly one blank line separates the previous section content from `**#515 — …**`. Do not keep a title-only line or any promotion stub.
- **Leave #540 and #545 untouched.** Do not edit their text, labels or `Gate:`/`Unpark when:` lines. Q1 and Q2 point at them.
- **Sweep before closing.** After the deletion, run both searches over the remaining `BACKLOG.md` and write down what they return:
  - **By identifier:** `#548`, `plan-seeds/standing-questions`, `Reverses the 2026-11-29`.
  - **By vocabulary:** `bullets on backlog entries`, `bullet-on-entry`, `shape A`, `standing question`, `QUESTIONS.md`, `Revisit:`.
- **Act on each hit.** Delete or correct any remaining text the removal invalidates. If a hit stays, state why. A hit that is a legitimate use of the word (for example a "bullet" in another entry's formatting rule) stays.
- **Edit `BACKLOG.md` only as a document.** The `questions` command must not gain a read of it, and this step adds no check, hook or script that touches it.

**Rejected alternative:** replacing the entry with a promotion stub. The stub form exists to keep `BACKLOG #N` citations and anchors resolving for promoted work still in progress. This work is fully shipped and was never promoted, so no stub applies.

## Verification (non-code step)

This is a **non-code** step. The test-authoring gate keys on `change_type` and fires only for `feature` and `refactor`, so no test file is needed. Run these checks instead:

- `grep -n "#548" BACKLOG.md` returns nothing.
- `grep -n -i "bullets on backlog entries\|bullet-on-entry\|shape A" BACKLOG.md` returns nothing, or every hit is justified in the handoff.
- `grep -n "#540\|#545" BACKLOG.md` still returns both entries' headings.
- `git diff --stat` shows `BACKLOG.md` as the only changed file.
- `git diff BACKLOG.md` shows only deleted lines, with no added line, apart from any correction the sweep required.
- The heading `**#515 — Verify public onboarding in a fresh consuming repository**` follows its previous section content with exactly one blank line between.
- Links that point into `BACKLOG.md` and `docs/TRACKING.md` still resolve. Run `rg -n "BACKLOG.md#" docs README.md` and confirm no anchor pointed at the removed entry.
- `plan-tool validate` reports no new finding. In particular, `plan_tool/capability_catalog.py` must still find every capability's cited surface.

## Acceptance criteria

- `BACKLOG.md` contains no `#548` entry and no promotion stub for it.
- #540 and #545 are present and unchanged.
- No remaining `BACKLOG.md` text describes bullets on backlog entries as a storage option, or cites #548 as pending.
- `BACKLOG.md` is the only file in the step's diff.
- No code in `plan_tool/` gains a read of `BACKLOG.md`. `rg -n "BACKLOG" plan_tool/questions.py plan_tool/cli/questions_cmd.py` returns nothing.
- The sweep's identifier and vocabulary results are written down in the handoff, with a reason for each hit that stays.

## References

- `BACKLOG.md` § "How to use it", the "Remove a feature's entry when it ships" bullet — the rule this step applies.
- `docs/TRACKING.md` § "Promotion stubs" — why no stub is written for an unpromoted entry.
- `docs/TRACKING.md` § "Scope contract and anti-creep" — the contract the removed entry carried.
- `QUESTIONS.md` — header and Q1 and Q2, which keep pointing at #540 and #545.

## Applicable guardrails

- **The plan's "Out of scope", second-store item:** the bullet-on-entry option stays rejected. This step deletes its description from `BACKLOG.md` and must not replace it with a new note or entry.
- **The plan's "Scope guardrails" and the `questions` command contract:** the command never reads `BACKLOG.md`. This step edits the file as text and adds no reader.
- **The plan's "Audit guardrails":** a finding that proposes a second store, a gate or an event trigger is invalid. This step must not add a `BACKLOG.md` entry for one.
- **The plan's step intent:** the step only closes out the entry the plan came from. It must not widen into editing other backlog entries or other documents.

## Deferred

- **Planned-test count checks and event triggers** — refused or deferred by the seed, so this step adds no entry for them.
- **Other documents that name #548** — for example `handoffs/design-recommendations.md`, `docs/how-to/listenable-retelling-example.md` and the `Origin:` line in `BUG_BACKLOG.md`. They are dated provenance, outside this step's one-file scope, and none of them depends on the entry staying in `BACKLOG.md`.
- **Any new check that `BACKLOG.md` and `QUESTIONS.md` agree** — an agreement check between two prose files is a refused semantic check under the plan's "Out of scope".

## Tests

_(stub: model omitted this section — fill in manually)_

