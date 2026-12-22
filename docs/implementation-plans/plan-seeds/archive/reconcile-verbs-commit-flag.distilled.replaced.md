> **Replaced**: this file has been superseded by `docs/implementation-plans/2-reconcile-verbs-commit-flag.md`.
> Preserved here for history; do not edit.

## Overview

`reconcile-plan` and `reconcile-code` gain an opt-in `--commit` flag that commits the verb's reconcile edits and saved audit report in a single scoped commit, leaving a clean working tree. Without the flag, behavior is unchanged. Each verb commits only its own footprint via the existing `commit_all` helper, so unrelated working-tree changes stay out of the commit. The help text distinguishes this per-verb meaning (one authoring-edit commit) from `run`'s per-green-step meaning.

## Problem statement

After a `reconcile-plan` or `reconcile-code` run, the reconcile edits and saved report sit in the working tree uncommitted. The operator must commit them manually or risk orphaned dirty state before the next `plan-tool` invocation, which requires a clean tree. The other authoring verb that already supports `--commit` (`detail`) solves this same problem; the two reconcile verbs lack the flag.

## Architecture

- Each verb's command handler adds a `--commit` argument (explicit opt-in; default off) with help text that states the single-commit-per-verb meaning and contrasts it with `run`'s per-step meaning.
- On completion, each verb collects its own footprint — the files it edited plus the saved report path — and passes that list to the existing scoped-commit helper (`commit_all`), which commits only those paths.
- Without `--commit`, the clean-tree precondition and all other behavior are unchanged.
- If a verb cannot enumerate its footprint without introducing new bookkeeping, that verb is deferred and the other ships alone (see Stop / defer).

## Out of scope

- `create`, `split`, `merge`, `scope-out` and `annotate`: no orphaned-file gap has been observed on them, and each needs
  its own decision about what one commit contains.
- Any change to `run`'s per-step commits.

## Risks

- A commit that picks up unrelated working-tree changes would break the bounded-commits rule, so each verb commits only
  its own footprint.
- A verb that cannot enumerate its footprint without new bookkeeping would need a larger change than this effort allows.

## Testing

A reconcile run with `--commit` leaves no untracked report and no dirty edit, and the commit holds the edits and the
report. Without the flag, behavior is unchanged.

## Acceptance criteria

- A reconcile run with `--commit` ends on a clean tree, with the edits and the saved report in one commit.
- Without the flag, behavior is unchanged.

## Deferred

- `--commit` on `create`, `split`, `merge`, `scope-out` and `annotate`, each needing its own commit-unit decision, until
  one is observed orphaning files.

## Scope guardrails

- Only `reconcile-plan` and `reconcile-code` gain the flag; no other verb changes.
- No change to `run`'s per-step commits, to the clean-tree precondition, or to any default.

## Audit guardrails

- A commit-unit decision for `create`, `split`, `merge`, `scope-out` or `annotate` is out of scope until someone observes
  one orphaning files.
- Stop if a verb cannot name its footprint without new bookkeeping: ship the other verb and file the rest.

## Expected placement

- The two reconcile verbs' command handlers and their help text.
- The existing scoped-commit helper (`commit_all`), which commits only the footprint a verb passes it.
- Tests for each verb, with and without the flag.

## References

- `BACKLOG.md` #89 — the entry this seed implements, narrowed to the two reconcile verbs.
- `docs/TRACKING.md` — the rule that a commit is made only when the user opts in.
