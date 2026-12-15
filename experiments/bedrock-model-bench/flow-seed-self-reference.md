# Seed: a same-batch add-row may reference itself

## Outcome
A batch add-row whose own declared relation targets itself is accepted instead of refused as `unauthorized-addition`.

## Overview
In `plan_tool/roadmap_candidate.py:_same_batch_added_endpoint_identity`, an exclusion comparing the operation's `(artifact_key, row.id)` with the relation's owner stops a relation's owning operation from authorizing itself. For a true self-reference the owner operation is also the only one that could supply the endpoint, so the exclusion removes the sole valid match. Distinguish that case, likely by allowing the match when `relation.owner_id == relation.endpoint_id`.

## Problem statement
Confirmed through the real `parse_candidate_delta` and `materialize_candidate` pipeline: an added entity with a `REFERENCE` field pointing at its own id (a tree or parent-pointer shape) is refused with `reason='unauthorized-addition'`.

## Architecture
The change stays in the existing endpoint-identity check in `plan_tool/roadmap_candidate.py`. No new module or dependency.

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

## Scope guardrails
- Change `plan_tool/roadmap_candidate.py` and `tests/test_roadmap_candidate.py` only.

## Audit guardrails
- Do not report gaps about ordering, relation kinds or the identity table; all are out of scope.

## Expected placement
- The fix goes in `plan_tool/roadmap_candidate.py`, the test in `tests/test_roadmap_candidate.py`.

## References
- `plan_tool/roadmap_candidate.py:_same_batch_added_endpoint_identity` and `_validate_relation_authority`.
- `tests/test_roadmap_candidate.py`, the existing same-batch tests.
