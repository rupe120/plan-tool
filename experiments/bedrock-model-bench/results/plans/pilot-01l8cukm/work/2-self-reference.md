---
format_version: 1
title: Self Reference
intent: A batch add-row whose own declared relation targets itself is accepted instead
  of refused as `unauthorized-addition`.
status: planning
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/self-reference.md
steps:
- id: 1
  intent: Accept a same-batch add-row that declares a relation targeting itself, fixing
    the unauthorized-addition false refusal for tree/parent-pointer shapes.
  files:
  - plan_tool/roadmap_candidate.py
  - tests/test_roadmap_candidate.py
  complexity: low
  change_type: feature
  detail: docs/implementation-plans/plan-details/self-reference/01-same-batch-added-endpoint-identity.md
  status: current
  description: 'In `_same_batch_added_endpoint_identity`, relax the owner-exclusion
    so a self-referencing add-row can authorize its own endpoint. The current guard
    at line ~2557 unconditionally excludes `(operation.artifact_key, operation.row.id)
    != (relation.owner_artifact_key, relation.owner_id)`, which removes the sole valid
    match when `relation.owner_id == relation.endpoint_id`. Allow the match when the
    relation''s owner and endpoint ids are equal (a self-reference). No destructive
    operations exist in this function or its callers. The two call sites — the `_validate_relation_authority`
    endpoint-resolution block (line ~2297) and the `_refuse_unanchored_additions`
    added-endpoint helper (line ~2377) — both delegate to `_same_batch_added_endpoint_identity`
    unchanged, so the fix propagates to both without further edits. Add a regression
    test in `tests/test_roadmap_candidate.py` for the self-reference case: an added
    entity whose `fields` list contains a `reference` field pointing at its own id,
    driven through the real `parse_candidate_delta` and `materialize_candidate` pipeline
    with `_green_gates` monkeypatched, asserting `result.refusal is None`. Add a second
    test confirming that a non-self cross-operation reference to a missing or unauthorized
    endpoint is still refused (`result.refusal.reason == ''unauthorized-addition''`),
    following the existing test pattern (e.g. `test_batch_candidate_added_owner_can_relate_to_exact_same_batch_added_endpoint`).
    No new dependencies are needed.'
---
# Self Reference

## Overview

In `plan_tool/roadmap_candidate.py:_same_batch_added_endpoint_identity`, an exclusion comparing the operation's `(artifact_key, row.id)` with the relation's owner stops a relation's owning operation from authorizing itself. For a true self-reference the owner operation is also the only one that could supply the endpoint, so the exclusion removes the sole valid match. Distinguish that case, likely by allowing the match when `relation.owner_id == relation.endpoint_id`.

## Problem statement

Confirmed through the real `parse_candidate_delta` and `materialize_candidate` pipeline: an added entity with a `REFERENCE` field pointing at its own id (a tree or parent-pointer shape) is refused with `reason='unauthorized-addition'`.

## Architecture

The change stays in the existing endpoint-identity check in `plan_tool/roadmap_candidate.py`. No new module or dependency.

## Scope guardrails

- Change `plan_tool/roadmap_candidate.py` and `tests/test_roadmap_candidate.py` only.

## Audit guardrails

- Do not report gaps about ordering, relation kinds or the identity table; all are out of scope.

## Expected placement

- The fix goes in `plan_tool/roadmap_candidate.py`, the test in `tests/test_roadmap_candidate.py`.

## References

- `plan_tool/roadmap_candidate.py:_same_batch_added_endpoint_identity` and `_validate_relation_authority`.
- `tests/test_roadmap_candidate.py`, the existing same-batch tests.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- Redesigning operation ordering or relation kinds, and the lower-severity items about removed atoms and the identity table.

## Risks

- Endpoint type checks and refusal of missing or unauthorized endpoints must keep working.

## Testing

- Add a regression test for the self-reference case through the parse and materialize pipeline, in `tests/test_roadmap_candidate.py`.

## Acceptance criteria

- A valid added entity that references itself is accepted.
- A reference to a missing or unauthorized endpoint is still refused.
- The existing tests still pass.

## Deferred

*(empty)*
