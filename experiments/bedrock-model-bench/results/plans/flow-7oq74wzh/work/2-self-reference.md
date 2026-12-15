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
  intent: Fix the bug where a same-batch add-row whose relation targets itself is
    wrongly refused as unauthorized-addition.
  files:
  - plan_tool/roadmap_candidate.py
  - tests/test_roadmap_candidate.py
  complexity: low
  change_type: feature
  detail: docs/implementation-plans/plan-details/self-reference/01-same-batch-added-endpoint-identity.md
  status: current
  description: 'In `_same_batch_added_endpoint_identity`, narrow the owner-exclusion
    predicate so it allows the owning operation to match when the relation is a true
    self-reference (`relation.owner_id == relation.endpoint_id`). The current condition
    on line ~2558 unconditionally excludes the owner operation from supplying the
    endpoint, which removes the sole valid match for a self-referencing add-row and
    causes `_validate_relation_authority` (line 2297) and `_refuse_unanchored_additions`
    (line 2377) to both refuse the row as `unauthorized-addition`. The fix changes
    the `!=` guard to also check whether this is a self-reference before excluding;
    no other condition, branch, or return value in the function changes. Add a regression
    test `test_batch_candidate_self_referencing_add_row_is_accepted` in the existing
    same-batch test region of `tests/test_roadmap_candidate.py`, using the established
    pattern: construct a batch capsule via `_batch_capsule(_resolved())`, parse a
    delta containing one add-row whose declared REFERENCE field points at its own
    id, monkeypatch `check_complete_roadmap_gates` to `_green_gates`, call `materialize_candidate`,
    and assert `result.refusal is None`. Add a companion test `test_batch_candidate_self_referencing_add_row_still_refuses_missing_endpoint`
    that confirms a self-referencing relation whose endpoint id does NOT match the
    owner''s row id is still refused as `unauthorized-addition` — this guards against
    the fix over-widening. No destructive operations (delete, overwrite, truncate)
    are present in `_same_batch_added_endpoint_identity`; the function is a pure predicate
    returning a tuple or None. No new runtime dependency is needed.'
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
