# Step 1 — Narrow the owner-exclusion guard in `_same_batch_added_endpoint_identity` to allow self-references

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step fixes a bug where a batch add-row whose declared REFERENCE field points at its own row id is wrongly refused as `unauthorized-addition`. The root cause is a single comparison inside `plan_tool/roadmap_candidate.py:_same_batch_added_endpoint_identity` that unconditionally excludes the owning operation from supplying the endpoint identity — which is correct for two distinct rows but wrong when `relation.owner_id == relation.endpoint_id` (a true self-reference). The fix narrows that guard so it still excludes the owner in every non-self-referencing case, and two regression tests are added to `tests/test_roadmap_candidate.py` to prove the happy path is accepted and that the guard is not over-widened.

## Table of Contents

- [Why](#why) — What breaks today and why the fix is scoped to one predicate guard
- [Files (creates vs edits)](#files-creates-vs-edits) — What changes and what stays the same
- [Implementation](#implementation) — What to change and how to approach it
- [Tests](#tests) — The two regression tests and what each one asserts
- [Acceptance criteria](#acceptance-criteria) — Observable checklist a reviewer can verify
- [Applicable guardrails](#applicable-guardrails) — Scope fences from the plan that bind this step
- [Deferred](#deferred) — Explicitly out-of-scope items

## Why

`_same_batch_added_endpoint_identity` checks whether any add-row operation in the batch supplies the endpoint a relation needs. The inner any-loop contains the guard:

```
(operation.artifact_key, operation.row.id) != (relation.owner_artifact_key, relation.owner_id)
```

This guard exists so that an add-row operation cannot pretend to supply an endpoint for its own relation (which would trivially authorize every relation a new row declares). For two *different* rows that is exactly right. But when `relation.owner_id == relation.endpoint_id` — a row that references itself — the owning operation is simultaneously the *only* valid supplier of that endpoint. The guard unconditionally removes it, so the search finds zero matches, `_validate_relation_authority` treats the endpoint as unresolved, and the row is refused as `unauthorized-addition`.

## Files (creates vs edits)

**New files:** none.

**Existing files (edits only):**
- `plan_tool/roadmap_candidate.py` — narrow one comparison inside `_same_batch_added_endpoint_identity`; no other function, branch, or return value changes.
- `tests/test_roadmap_candidate.py` — add two regression tests in the existing same-batch test region.

## Implementation

### The required change

Inside `_same_batch_added_endpoint_identity`, the inner generator that builds `exact_additions` currently excludes an operation whenever its `(artifact_key, row.id)` matches the relation's owner. Change that exclusion so it only applies when the relation is **not** a self-reference. A self-reference means `relation.owner_id == relation.endpoint_id`.

The key design decision: change only this one `!=` guard, and only in `_same_batch_added_endpoint_identity`. Nothing else in the function changes — not the outer structure, the `identities` tuple, the `len(exact_additions) != 1` gate, or the final membership check against `candidate_rows`. Both call sites (`_validate_relation_authority` and `_refuse_unanchored_additions`) call this function unchanged.

The updated condition should read: exclude the owner operation **unless** this relation is a self-reference (`relation.owner_id == relation.endpoint_id`). One way to express this:

```
and (
    (operation.artifact_key, operation.row.id)
    != (relation.owner_artifact_key, relation.owner_id)
    or relation.owner_id == relation.endpoint_id
)
```

This keeps the guard active for the normal case (two distinct rows) and lifts it only when owner and endpoint are the same id.

### What must not change

- The function signature — `_same_batch_added_endpoint_identity` takes `(relation, *, operations, candidate_rows)` and returns `tuple[str, str, str] | None`. Both call sites depend on this.
- The `len(exact_additions) != 1` gate — a self-referencing add-row produces exactly one identity in the tuple, so the gate still fires correctly.
- The final `identity in candidate_rows.get(relation.endpoint_id, ())` membership check — this remains the last line of defense. For a self-referencing add-row the endpoint id equals the owner id, so `candidate_rows.get(relation.endpoint_id, ())` returns the same set as the owner's candidates, and the identity must appear there.
- `_validate_relation_authority` and `_refuse_unanchored_additions` — no changes to these callers.

### Where the change lives

The exact location is the inner generator expression inside `exact_additions`'s comprehension in `plan_tool/roadmap_candidate.py:_same_batch_added_endpoint_identity`. The guard is the `and (operation.artifact_key, operation.row.id) != (relation.owner_artifact_key, relation.owner_id)` clause.

## Tests

### Tests for this step

Place both tests in `tests/test_roadmap_candidate.py` in the existing same-batch test region (near `test_batch_candidate_added_owner_can_relate_to_exact_same_batch_added_endpoint` and its neighbors). Follow the established pattern: `_batch_capsule(_resolved())`, `parse_candidate_delta`, monkeypatch `check_complete_roadmap_gates` to `_green_gates`, call `materialize_candidate`, assert on `result.refusal`.

`test_batch_candidate_self_referencing_add_row_is_accepted` — adds one `add-row` for a new entity `entity-self` whose `fields` list contains a single REFERENCE field pointing at `entity-self` itself (i.e. `entity_id: "entity-self"`), includes a valid `responses` entry, monkeypatches gates, calls `materialize_candidate`, and asserts `result.refusal is None`.

`test_batch_candidate_self_referencing_add_row_still_refuses_missing_endpoint` — adds one `add-row` for entity `entity-self` whose REFERENCE field points at `entity-nowhere` (a row id that does not exist in the predecessor and is not added in this batch), and asserts `result.refusal is not None` with `result.refusal.reason == "unauthorized-addition"`. This guards against the fix accidentally widening the owner exemption to cover any relation whose endpoint is absent.

All tests for this step must be green before the step is considered finished.

## Acceptance criteria

- `_same_batch_added_endpoint_identity` returns a non-None identity when called with a `RoadmapRelation` where `owner_id == endpoint_id` and the operations tuple contains a matching `CandidateAddRow`.
- `_same_batch_added_endpoint_identity` still returns `None` when `owner_id != endpoint_id` and the only matching operation is the owner's own row (the original guard remains in force for non-self-referencing cases).
- `test_batch_candidate_self_referencing_add_row_is_accepted` passes: `result.refusal is None` for a self-referencing add-row.
- `test_batch_candidate_self_referencing_add_row_still_refuses_missing_endpoint` passes: `result.refusal.reason == "unauthorized-addition"` when the endpoint id names no row in the batch or predecessor.
- All pre-existing tests in `tests/test_roadmap_candidate.py` continue to pass (the change must not widen authorization for the existing cases).

## Applicable guardrails

- **Plan's "## Scope guardrails", files-only restriction** — only `plan_tool/roadmap_candidate.py` and `tests/test_roadmap_candidate.py` may change. No other file is in scope, even if a related function appears elsewhere.
- **Plan's "## Out of scope"** — changes to operation ordering, relation kind handling, the identity table (`_RELATION_ENDPOINT_IDENTITIES`), and the lower-severity items noted in BUG_BACKLOG.md are all out of scope; the fix is confined to the one `!=` guard.

## Deferred

- Redesigning `_RELATION_ENDPOINT_IDENTITIES` or how `DECISION_ANCHOR` falls back to any-row resolution — out of scope per the plan's fence; route to reconcile or a separate plan if ever needed.
- Consolidating the three generate-parse-retry loops in `plan_tool/detail.py`, `plan_tool/create.py`, and the roadmap orchestrator — not related to this step; noted in accumulated project lessons for a future reconcile decision.
