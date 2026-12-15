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
  intent: Fix the false refusal of a same-batch self-referencing add-row so that tree/parent-pointer
    entity shapes are accepted.
  files:
  - plan_tool/roadmap_candidate.py
  - tests/test_roadmap_candidate.py
  complexity: low
  change_type: feature
  detail: docs/implementation-plans/plan-details/self-reference/01-plan-tool-roadmap-candidate-py-same.md
  status: current
  description: In `plan_tool/roadmap_candidate.py:_same_batch_added_endpoint_identity`,
    relax the owner-exclusion condition (lines 2558–2559) so that when `relation.owner_id
    == relation.endpoint_id` (a self-reference) the owning operation is allowed to
    match as the endpoint supplier — the exclusion currently removes the sole valid
    match for self-referencing add-rows, causing an `unauthorized-addition` refusal.
    The condition `(operation.artifact_key, operation.row.id) != (relation.owner_artifact_key,
    relation.owner_id)` becomes true (allowing the match) when the relation is a self-reference.
    No other code location duplicates this exclusion; both callers (`_validate_relation_authority`
    at line 2297 and `_refuse_unanchored_additions` at line 2377) are fixed by this
    single change. No destructive operations are introduced or retired. Add a regression
    test in `tests/test_roadmap_candidate.py` that constructs a batch add-row with
    a REFERENCE field pointing at its own id (the tree/parent-pointer shape), runs
    it through `parse_candidate_delta` and `materialize_candidate`, and asserts `result.refusal
    is None`. Follow the existing same-batch test pattern (e.g. `test_batch_candidate_added_owner_can_relate_to_exact_same_batch_added_endpoint`)
    using `_resolved()`, `_batch_capsule()`, `_green_gates`, and `monkeypatch.setattr(roadmap_candidate,
    'check_complete_roadmap_gates', _green_gates)`. Also add a negative case confirming
    that a reference to a *missing* or unauthorized endpoint (not self, not in the
    batch) is still refused with `unauthorized-addition`, to guard the safety boundary
    the plan's acceptance criteria require.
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
