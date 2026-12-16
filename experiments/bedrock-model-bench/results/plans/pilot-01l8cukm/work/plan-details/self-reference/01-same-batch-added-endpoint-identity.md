# Step 1 — Relax the owner-exclusion in `_same_batch_added_endpoint_identity` to allow self-references

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step fixes a false `unauthorized-addition` refusal for a batch `add-row` operation whose declared relation targets its own row id (a self-reference, as in a tree/parent-pointer field). The fix is a one-line change in `plan_tool/roadmap_candidate.py:_same_batch_added_endpoint_identity`: the owner-exclusion guard currently blocks a match unconditionally, but it must let the match stand when the relation's owner id equals its endpoint id. Both call sites — `_validate_relation_authority` and `_refuse_unanchored_additions` — delegate to this function without wrapping it, so the fix reaches both. Two new tests in `tests/test_roadmap_candidate.py` cover the self-reference acceptance case and confirm that cross-operation unauthorized references are still refused.

## Table of Contents

- [Why](#why) — What breaks today and why the fix is safe
- [Input](#input) — The data shape this step reads
- [Files (creates vs edits)](#files-creates-vs-edits) — What changes
- [Implementation](#implementation) — What to change and how
- [Tests](#tests) — The two new test cases
- [Acceptance criteria](#acceptance-criteria) — Observable outcomes
- [Applicable guardrails](#applicable-guardrails) — Scope limits
- [Deferred](#deferred) — Out-of-scope items

## Why

An entity that holds a "parent" or "self" pointer — the classic tree shape — adds itself in a batch `add-row` and declares a `reference` field whose `entity_id` matches the row's own `id`. When `_same_batch_added_endpoint_identity` looks for the endpoint among the batch's additions, it filters out any operation whose `(artifact_key, row.id)` equals `(relation.owner_artifact_key, relation.owner_id)`. That filter was added to stop an owner operation from authorizing its own endpoint when the owner and endpoint are *different* rows. For a self-reference the owner and endpoint are the same row, so the filter removes the only valid match and the system refuses the candidate as `unauthorized-addition`.

## Input

`_same_batch_added_endpoint_identity` receives a `RoadmapRelation` (from `plan_tool/roadmap_relations.py:RoadmapRelation`), which carries:

- `owner_artifact_key` and `owner_id` — identify the owning row
- `endpoint_id` — the row the relation points at

The function also receives `operations` (the batch's `CandidateDeltaOperation` tuple) and `candidate_rows` (the post-candidate row identity index). The fix reads only `relation.owner_id` and `relation.endpoint_id` from the relation, so no upstream schema change is needed.

## Files (creates vs edits)

- **New files:** none
- **Existing files (edits only):**
  - `plan_tool/roadmap_candidate.py` — relax the owner-exclusion condition in `_same_batch_added_endpoint_identity`
  - `tests/test_roadmap_candidate.py` — add two regression tests

## Implementation

The current exclusion inside `_same_batch_added_endpoint_identity`'s inner generator reads:

```
and (operation.artifact_key, operation.row.id)
    != (relation.owner_artifact_key, relation.owner_id)
```

This check removes the operation from consideration whenever the operation is the owner. For a self-reference — `relation.owner_id == relation.endpoint_id` — this check removes the only operation that could match. The fix is to allow the operation through when it **is** the owner **and** the owner and endpoint ids are equal.

One way to express this: change the exclusion from an unconditional `!=` to `OR` the self-reference exception:

```python
and (
    (operation.artifact_key, operation.row.id)
    != (relation.owner_artifact_key, relation.owner_id)
    or relation.owner_id == relation.endpoint_id
)
```

This keeps the original semantics — the owner operation is excluded when owner and endpoint are different rows — and adds only the exception for the self-reference case.

**Constraints:**

- Change only the exclusion predicate inside `_same_batch_added_endpoint_identity`. No other logic in this function or its two call sites (`_validate_relation_authority` and `_refuse_unanchored_additions`) needs to change.
- The candidate_rows tail check (`identity in candidate_rows.get(relation.endpoint_id, ())`) must remain. It enforces that the matched identity is actually tracked in the post-candidate index; the self-reference case satisfies it because the add-row operation lands the row in `candidate_rows` before the check runs.
- The fix must not change what happens when `relation.owner_id != relation.endpoint_id`. All existing same-batch tests must remain green.
- Neither call site wraps the function, so no changes there.

## Tests

Add both tests in `tests/test_roadmap_candidate.py`, following the pattern of `test_batch_candidate_added_owner_can_relate_to_exact_same_batch_added_endpoint`. Both use `_resolved()`, `_batch_capsule()`, `parse_candidate_delta`, `materialize_candidate`, and the `_green_gates` monkeypatch.

### Tests for this step

- `test_batch_candidate_added_entity_can_self_reference_its_own_id` — adds a single entity whose `fields` list contains a `reference` field pointing at the entity's own `id`; asserts `result.refusal is None` and `result.batch_candidate is not None`. This is the regression test for the fix.
- `test_batch_candidate_cross_operation_unauthorized_endpoint_is_refused` — adds an entity whose `reference` field points at a row id that does not exist in the predecessor and is not added in the same batch; asserts `result.refusal is not None` and `result.refusal.reason == "unauthorized-addition"`. This confirms that the fix does not loosen cross-operation or missing-endpoint checks.

Both tests must be green before this step is considered done.

## Acceptance criteria

- `_same_batch_added_endpoint_identity` returns a non-`None` identity when called with a `RoadmapRelation` where `owner_id == endpoint_id` and the owner's operation appears in the batch.
- `materialize_candidate` on a delta containing a single `add-row` whose `reference` field targets its own id returns `result.refusal is None`.
- `materialize_candidate` on a delta containing an `add-row` whose `reference` field targets an id not in the predecessor and not added in the same batch still returns `result.refusal.reason == "unauthorized-addition"`.
- All existing tests in `tests/test_roadmap_candidate.py` remain green after the change.
- The two new tests are green.

## Applicable guardrails

The plan's scope guardrail limits all changes to `plan_tool/roadmap_candidate.py` and `tests/test_roadmap_candidate.py`. The implementation above touches only those two files. The plan's out-of-scope list excludes redesigning operation ordering, relation kinds, and the identity table; the fix is a predicate change inside one function and touches none of those.

## Deferred

- Generalizing or consolidating the two call sites (`_validate_relation_authority`, `_refuse_unanchored_additions`) — both already delegate correctly and need no change; a future consolidation is a separate refactor.
- Extending self-reference support to relation kinds beyond `ENTITY_FIELD` (e.g. decision anchors, constraint anchors) — out of scope per the plan's fence; this step addresses only the predicate that currently blocks all self-references.
