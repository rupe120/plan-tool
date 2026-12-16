# Step 1 — Relax owner-exclusion in `_same_batch_added_endpoint_identity` to allow self-referencing add-rows

<!-- plan-tool:detail-format-version: 1 -->

## Summary

This step removes a false `unauthorized-addition` refusal that occurs when a batch add-row's declared relation points at itself (the tree/parent-pointer entity shape). The fix is a single condition change inside `plan_tool/roadmap_candidate.py:_same_batch_added_endpoint_identity`: the owner-exclusion filter that prevents an operation from matching as its own endpoint supplier must be relaxed when the relation is a self-reference (`relation.owner_id == relation.endpoint_id`). Both callers — `_validate_relation_authority` and `_refuse_unanchored_additions` — go through this one function, so no other site needs changing. The test suite gains a positive case confirming acceptance and a negative case confirming the safety boundary (unauthorized endpoint) is still enforced.

## Table of Contents

- [Summary](#summary) — What the step does and which files it touches.
- [Why](#why) — The bug and why it must be fixed here.
- [Input](#input) — Contracts this step reads from the existing code.
- [Files (creates vs edits)](#files-creates-vs-edits) — Exact edits per file.
- [Implementation](#implementation) — What must be true when done and a recommended approach.
- [Tests](#tests) — Test cases this step adds.
- [Acceptance criteria](#acceptance-criteria) — Observable outcomes a reviewer can check.
- [Applicable guardrails](#applicable-guardrails) — Scope and audit constraints that apply.
- [Deferred](#deferred) — Out-of-scope items.

## Why

`plan_tool/roadmap_candidate.py:_same_batch_added_endpoint_identity` checks whether a relation's endpoint is supplied by another operation in the same batch. It filters out the owning operation to prevent an operation from counting as the endpoint of its own relation. That filter reads:

```
(operation.artifact_key, operation.row.id) != (relation.owner_artifact_key, relation.owner_id)
```

When a row declares a REFERENCE field pointing at its own id — a self-reference used for tree/parent-pointer entity shapes — `relation.endpoint_id == relation.owner_id`. The owning operation is the only operation that adds the row that `endpoint_id` names. The filter removes it from `exact_additions`, leaving zero matches, so the function returns `None`. Both callers then fail to find a valid same-batch endpoint and refuse the delta with `unauthorized-addition`. No other code duplicates this exclusion; this is the sole location to fix.

## Input

The fix reads two fields of `plan_tool/roadmap_relations.py:RoadmapRelation`: `owner_id` and `endpoint_id`. When they are equal the relation is a self-reference. The fix does not touch `RoadmapRelation`'s definition or any other consumer.

The function signature of `_same_batch_added_endpoint_identity` is:

```python
def _same_batch_added_endpoint_identity(
    relation: RoadmapRelation,
    *,
    operations: tuple[CandidateDeltaOperation, ...],
    candidate_rows: Mapping[str, tuple[tuple[str, str, str], ...]],
) -> tuple[str, str, str] | None:
```

No signature change is needed; the fix is inside the function body.

**Reachability constraint (from the completeness audit):** The `_same_batch_added_endpoint_identity` fix only resolves the endpoint-identity check in `_validate_relation_authority` and `_refuse_unanchored_additions`'s endpoint-identity lookup. A purely self-referencing entity — one with no other relations — still fails `_refuse_unanchored_additions`'s reachability check. The while-loop in `_refuse_unanchored_additions` reaches an added row by finding either:
- a relation from that row that `grounded_in_predecessor` returns `True` for, or
- a relation from that row whose `added_endpoint` is already in `reached_added`.

For a self-reference, `grounded_in_predecessor` returns `False` (the row is new, not in `predecessor_rows`) and the self-endpoint can never enter `reached_added` before the row itself does — a cycle. The row can never become `reached_added` on its own. The positive test must therefore include a second relation that grounds the row in a predecessor row (e.g., a field referencing an existing entity, or an existing reached row citing the new entity via `_order_owned_by`).

## Files (creates vs edits)

**New files:** none.

**Existing files (edits only):**
- `plan_tool/roadmap_candidate.py` — Relax the owner-exclusion condition inside `_same_batch_added_endpoint_identity`. The inner generator that builds `exact_additions` currently excludes an operation when `(operation.artifact_key, operation.row.id) == (relation.owner_artifact_key, relation.owner_id)`. The relaxed condition must permit the match when `relation.owner_id == relation.endpoint_id` (self-reference). One way: change the exclusion to only apply when the owner and endpoint ids differ:
  ```python
  and (
      relation.owner_id == relation.endpoint_id
      or (operation.artifact_key, operation.row.id)
      != (relation.owner_artifact_key, relation.owner_id)
  )
  ```
  This short-circuits the exclusion for self-references while leaving all non-self-reference behavior identical.

- `tests/test_roadmap_candidate.py` — Add two test functions described in the Tests section.

## Implementation

**What must be true when done:**

- `_same_batch_added_endpoint_identity` returns a valid identity (not `None`) when the relation is a self-reference and the owning operation is a `CandidateAddRow` that adds the row in question.
- For every other (non-self-reference) case, the function's behavior is unchanged: an operation is still excluded from matching its own relation's endpoint when `owner_id != endpoint_id`.

**Recommended approach:**

The condition to change lives in the generator expression inside `exact_additions` within `plan_tool/roadmap_candidate.py:_same_batch_added_endpoint_identity`. Locate the sub-condition that rejects an operation when `(operation.artifact_key, operation.row.id) == (relation.owner_artifact_key, relation.owner_id)`. Negate it only when `relation.owner_id == relation.endpoint_id`. The logic stays local: no changes to callers, no changes to `RoadmapRelation`, no changes to `_validate_relation_authority` or `_refuse_unanchored_additions`.

**Key invariant to preserve:** The purpose of the original exclusion is to prevent circular self-authorization for non-self-reference relations (where an operation adds a row and also claims to supply the endpoint that authorizes the row). That invariant must hold for all relations where `owner_id != endpoint_id`. Only the case where `owner_id == endpoint_id` is relaxed; the exclusion remains fully in force for every other relation shape.

**Where latitude exists:** The exact expression form (expanded `or`, renamed sub-expression, extracted helper variable) is up to the implementer. The semantics — allow the match iff `owner_id == endpoint_id` — are fixed.

## Tests

### Tests for this step

Add both tests in `tests/test_roadmap_candidate.py`, following the same module-level function pattern as `test_batch_candidate_added_owner_can_relate_to_exact_same_batch_added_endpoint`. Both tests use the existing `_resolved()`, `_batch_capsule()`, `_green_gates`, `parse_candidate_delta`, `materialize_candidate`, and `monkeypatch.setattr(roadmap_candidate, 'check_complete_roadmap_gates', _green_gates)`.

**Positive case — self-reference is accepted when also grounded in a predecessor row:**

`test_batch_candidate_self_referencing_added_entity_is_accepted` — Adds an entity whose first field is a REFERENCE to itself (same `entity_id` as the row's own `id`) and whose second field is a REFERENCE to an existing predecessor entity (`entity-order`), so the row is grounded. Asserts `result.refusal is None` and `result.batch_candidate is not None`.

The grounding relation to `entity-order` is essential. Without it, `_refuse_unanchored_additions` refuses the row regardless of the fix (see Input section). One approach: use the `_add_entity` helper with a `fields` list that includes both `{"name": "parent", "type": "reference", "entity_id": "<new-row-id>"}` (the self-reference) and `{"name": "root", "type": "reference", "entity_id": "entity-order"}` (the predecessor grounding). Alternatively, use `_order_owned_by` to create an incoming relation from the reached `entity-order` row, as the existing `test_batch_candidate_reached_existing_owner_anchors_an_added_value_only_entity` does.

**Negative case — unauthorized endpoint is still refused:**

`test_batch_candidate_self_referencing_entity_with_missing_endpoint_is_refused` — Adds an entity whose only REFERENCE field points to an id that is neither in the predecessor nor added in the same batch (a missing/unknown endpoint). Asserts `result.refusal is not None` and `result.refusal.reason == "unauthorized-addition"`. This confirms the safety boundary: the relaxation applies only when the row actually adds the endpoint, not when the endpoint is absent.

All tests in this step must be green before the step is considered finished.

## Acceptance criteria

- `plan_tool/roadmap_candidate.py:_same_batch_added_endpoint_identity` returns a valid non-`None` identity when called with a `RoadmapRelation` where `owner_id == endpoint_id` and the operations tuple contains a `CandidateAddRow` that adds that row.
- `test_batch_candidate_self_referencing_added_entity_is_accepted` passes: `result.refusal is None`.
- `test_batch_candidate_self_referencing_entity_with_missing_endpoint_is_refused` passes: `result.refusal.reason == "unauthorized-addition"`.
- All pre-existing tests in `tests/test_roadmap_candidate.py` remain green (no regression on the non-self-reference exclusion path).
- The change touches exactly the two declared files (`plan_tool/roadmap_candidate.py`, `tests/test_roadmap_candidate.py`).

## Applicable guardrails

- **Plan "## Scope guardrails" — change only the two declared files.** This step must not touch any other module. In particular, `_validate_relation_authority` and `_refuse_unanchored_additions` are fixed for free through the single change to `_same_batch_added_endpoint_identity`; do not edit them directly.
- **Plan "## Out of scope" — no changes to operation ordering, relation kinds, or the identity table.** `_RELATION_ENDPOINT_IDENTITIES` must not be modified. The fix is a predicate relaxation inside a generator, not a schema or vocabulary change.
- **Plan "## Audit guardrails" — no gap reports about ordering, relation kinds, or the identity table.** The fix's narrowness is the guarantee: only the owner-exclusion condition changes.

## Deferred

- Purely self-referencing entity with no other predecessor-grounding relation — the reachability check in `_refuse_unanchored_additions` would still refuse such a row (see Input section). Supporting a row that is reachable only by its own self-reference would require a separate change to `_refuse_unanchored_additions`'s cycle-breaking logic, which is out of scope for this plan. The positive test must include a predecessor-grounding relation to avoid hitting this limit.
