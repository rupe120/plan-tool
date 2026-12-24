> **Auto-archived**: this plan was swept on 2026-12-24 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 5 — Update BACKLOG.md and document `renumber_refs.py`'s cycle-free contract

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step marks BACKLOG.md entry #180 as plan-authored, and adds `plan_tool/renumber_refs.py`'s stdlib-only constraint to CLAUDE.md's cycle-free import list (not the reference-docs section, which lists `.md` files only). Both changes keep project docs honest: the backlog shows that an execution plan now exists for #180, and future sessions working on structural commands know that `renumber_refs.py` must stay a stdlib-only leaf. The key design question is where in CLAUDE.md the module belongs — the answer is the "Cycle-free import constraints" list under `## Architecture`, not `## Reference docs`.

## Table of Contents

- [Summary](#summary) — what this step delivers
- [Why](#why) — why the update matters now
- [Files (creates vs edits)](#files-creates-vs-edits) — edits only
- [Implementation](#implementation) — the two changes and how to make them
- [Verification (non-code step)](#verification-non-code-step) — doc accuracy checks
- [Acceptance criteria](#acceptance-criteria) — observable checks
- [References](#references) — docs to read
- [Applicable guardrails](#applicable-guardrails) — scope constraints

## Why

BACKLOG.md's convention says unpromoted entries must be marked plan-authored while execution is pending, and removed when the work ships. Without this update, #180 still reads as unstarted work, which misleads anyone triaging the backlog about how much structural-rename work is already in flight.

The CLAUDE.md cycle-free list records which modules are stdlib-only leaves. `renumber_refs.py` is shared by `detail.py` and `scope_out.py`, and future structural commands (`split`, `merge`) will call it too. If a later change adds a first-party import to it — say, pulling in `schema.py` to format a hit — it creates a cycle with `detail.py`. The cycle-free list is where that constraint lives so the prohibition is in one discoverable place, not buried in a detail file.

## Files (creates vs edits)

**New files:** none.

**Existing files (edits only):**

- `BACKLOG.md` — add a `- **Status:** plan-authored: ...` bullet to entry #180.
- `CLAUDE.md` — add one bullet to the "Cycle-free import constraints" list under `## Architecture` for `renumber_refs.py`. (This file is not in the step's declared `files:` list; add it there before making the edit.)

## Implementation

### BACKLOG.md — mark #180 as plan-authored

Locate the `**#180 — Structural renumbering: …**` heading (around line 5246). Add a status bullet immediately after the `- **Labels:** …` line:

```
- **Status:** plan-authored: `docs/implementation-plans/structural-renumber-detail-h1s.md`
```

The existing example at line 6250 (`- **Status:** plan-authored: \`docs/implementation-plans/2-arm-clustering-cross-round-consensus.md\``) is the in-repo model — match that format exactly. Do not change any other field on the entry; the plan-authored bullet is additive.

### CLAUDE.md — add `renumber_refs.py` to the cycle-free list

The "Cycle-free import constraints" list under `## Architecture` (starting around line 583) describes every stdlib-only leaf. `renumber_refs.py` is a new one: it may import stdlib only, and both `detail.py` and `scope_out.py` import it, so any first-party import added to it would immediately create a cycle.

Add one bullet immediately after the `audit_shapes.py` line (the last non-roadmap leaf listed):

```
- `renumber_refs.py` — a **stdlib-only leaf** below `detail.py` and `scope_out.py`; no first-party imports. It owns the detail-file heading rewrite (`rewrite_detail_h1`) and the step-reference scanner (`scan_step_refs`) that the split, merge, and scope-out verbs share. Any first-party import here creates a cycle with `detail.py`.
```

Keep it brief — a line or two matching the existing list's style. The `## Reference docs` section lists `.md` documentation files only; `renumber_refs.py` as a module belongs in the cycle-free list, not there.

**Whether to add it at all:** `renumber_refs.py`'s contract IS load-bearing for future structural commands. The module is explicitly designed as a shared leaf (step 1 says "must be a cycle-free leaf: it may import stdlib only"), and all three structural verbs will call it. Add the CLAUDE.md bullet.

## Verification (non-code step)

This step changes no production code. Verify the following before marking it done:

- **BACKLOG.md**: grep for `#180` and confirm the status bullet immediately follows the Labels line, matches the `- **Status:** plan-authored: \`...\`` format, and names the correct plan path (`docs/implementation-plans/structural-renumber-detail-h1s.md`).
- **CLAUDE.md cycle-free list**: grep for `renumber_refs` in CLAUDE.md and confirm the bullet appears in the "Cycle-free import constraints" block, not in `## Reference docs`.
- **CLAUDE.md reference-docs section**: grep for `renumber_refs` in the reference-docs block and confirm it is NOT there (the section lists `.md` files; a module entry there would be a misclassification).
- **Plan path exists**: confirm `docs/implementation-plans/structural-renumber-detail-h1s.md` is a real file on disk at HEAD before citing it in the status bullet.

## Acceptance criteria

- `grep -n "plan-authored" BACKLOG.md` returns a line under `#180`'s heading with the path `docs/implementation-plans/structural-renumber-detail-h1s.md`.
- `grep -n "renumber_refs" CLAUDE.md` returns exactly one hit, inside the "Cycle-free import constraints" block.
- `grep -n "renumber_refs" CLAUDE.md` returns no hit inside the `## Reference docs` section.
- The entry for `#180` in `BACKLOG.md` has no other fields changed — only the status bullet is added.
- `plan-tool validate` exits 0 (the plan file still passes format checks after any doc updates).

## References

- [BACKLOG.md #180 — the entry this step updates](BACKLOG.md) — read the Labels line format before editing.
- [CLAUDE.md § "Cycle-free import constraints"](CLAUDE.md) — the section this step adds to; read the existing bullets for the right length and style before writing the new one.
- [`docs/TRACKING.md` § "Unpromoted items keep the entry rule"](docs/TRACKING.md) — the marking convention for plan-authored entries.

## Applicable guardrails

- The plan's "## Scope guardrails" forbids prose rewriting and any change to `depends_on` repair, archived plans, or reference editing. This step edits two doc files only; no code or plan prose changes.
- The plan's "## Out of scope" explicitly excludes changes to execution-order strings and Deferred/Input ownership bullets. The BACKLOG.md edit is a status bullet addition only.

## Tests

_(stub: model omitted this section — fill in manually)_

