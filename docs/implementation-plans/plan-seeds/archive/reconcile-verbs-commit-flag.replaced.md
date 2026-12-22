> **Replaced**: this file has been superseded by `docs/implementation-plans/2-reconcile-verbs-commit-flag.md`.
> Preserved here for history; do not edit.

# `--commit` for `reconcile-plan` and `reconcile-code`

Source: `BACKLOG.md` #89. The plan updates that entry when the work ships: remove it once both verbs accept the flag.

## Outcome

`plan-tool reconcile-plan` and `plan-tool reconcile-code` accept `--commit` and end on a clean working tree, with the
reconcile edits and the saved audit report in one commit.

## Architecture

- `--commit` on these verbs has the meaning it has on `detail`: one authoring-edit commit for the verb's run. It does not
  have `run`'s meaning of a commit per green step. The help text states the difference.
- Each verb commits only its own footprint, using the existing scoped-commit helper, so unrelated working-tree changes
  stay out of the commit.
- The flag is an explicit opt-in. Without it, behavior is unchanged, including the clean-tree precondition.

## In scope

The `--commit` flag on the two verbs, the help text that separates the two meanings, and tests.

## Out of scope / Non-goals

- `create`, `split`, `merge`, `scope-out` and `annotate`: no orphaned-file gap has been observed on them, and each needs
  its own decision about what one commit contains.
- Any change to `run`'s per-step commits.

## Allowed behavior changes

Two verbs gain an opt-in flag. No default changes.

## Allowed reorganization

None.

## Testing

A reconcile run with `--commit` leaves no untracked report and no dirty edit, and the commit holds the edits and the
report. Without the flag, behavior is unchanged.

## Stop / defer

If one verb cannot name its footprint without new bookkeeping, ship the other and file the rest in `BACKLOG.md`.

## Risks

- A commit that picks up unrelated working-tree changes would break the bounded-commits rule, so each verb commits only
  its own footprint.
- A verb that cannot enumerate its footprint without new bookkeeping would need a larger change than this effort allows.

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
