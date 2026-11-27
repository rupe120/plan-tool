# Forward seed — establish whether advisory risk context needs an authority or escalation guardrail

## Starting point

Run-grade detail authoring, quality review, and detail-loop rewrites receive
an explicitly declared risk profile and rationale as advisory context. The
context preserves ordinary grounding, test, and safety duties; completeness
audit remains independent of that authoring context.

The dated design reference
[`risk-profile-escalation-options.20260826.md`](archive/risk-profile-escalation-options.20260826.md)
records candidate properties from a separate unexecuted exploration. It is
input, not a predecessor plan or an implementation commitment.

## Decision needed

Determine whether the advisory boundary preserves proportional detail while
keeping a risk declaration under the right authority. The decision must answer
both questions separately:

1. Does advisory context leave a material proportionate-detail or safety
   failure in observed detail runs?
2. May an automated detail rewrite change `risk_profile` or its rationale, or
   must it leave an anchored explanation for a human decision?
3. Does the completeness audit need to see the declared tier (BACKLOG #540,
   folded in 2026-11-25 by owner decision)? An integration consumer's audit
   raised a narrower robustness gap each round for thirteen rounds; a
   hand-written scope calibration cut planned tests from 91 to 43, after which
   the rounds converged. If the audit should see the tier, decide whether as
   context only or as a severity demotion.

## Required evidence

Before proposing enforcement, inspect a bounded set of explicit-declaration
detail runs and any accepted detail-loop declaration edits. For each relevant
case, record the declared tier and rationale, the concrete procedure or change
at issue, its grounding and test/safety obligations, the final review outcome,
and source locations. Classify the result as:

- advisory context preserved the required property;
- ordinary review corrected a mismatch; or
- a specific invariant remained unprotected.

The review must compare the normal authoring route, quality review, and
detail-loop rewrite where each has evidence. It must also verify that audit
output and purity-cache reuse remain uninfluenced by authoring-only context.
Absence of an observed failure is a valid result and closes the item without a
new policy.

The integration consumer's `local-execution-mode` plan declares `standard`
throughout the rounds. Its rationale says that `--yes` does not accept model
risk proposals (Loom commit `c0ae1f5d`). The 2026-11-17 scope calibration
changes the plan body and five detail files, removing or combining planned
tests (Loom commit `633cd88f`, which records 91 → 43). The case therefore
shows calibration of the detail bundle under an unchanged tier. In the
plan-body-only comparison, adding a proportionality paragraph after `detail`
moved findings from 18 to 17 and raised HIGH from 3 to 5
(`docs/implementation-plans/archive/2-risk-profile-1.md`). Neither case
measures an audit that receives the declared tier.

## Constraints

- Keep named files, symbols, tests, compatibility work, and concrete safety
  requirements independent of the declared risk tier.
- Do not introduce a ceremony taxonomy, audit suppression, a custom finding
  grammar, or a cross-pipeline policy engine without evidence that a smaller
  boundary cannot preserve the identified invariant.
- Do not let a model silently change the declaration merely because it can
  explain a mismatch; authority and explanation are separate decisions.
- Keep authoring context isolated from completeness-audit behavior and cache
  reuse, unless question 3's outcome selects audit-visible tier context.
- Preserve byte-identical behavior for plans without an explicit declaration
  and for non-detail `apply_finding` callers.

## Possible outcomes

- Retain advisory context unchanged and close this seed with its evidence.
- Create one narrowly scoped plan for a human-confirmation boundary on
  declaration mutation.
- Create one narrowly scoped plan for an anchored escalation question backed
  by concrete contradictory evidence.
- Create one narrowly scoped plan that shows the audit the declared tier and
  rationale as context only, leaving severity logic unchanged. Demoting
  findings by tier needs separate evidence that context alone fails.

Any implementation plan must state the failed property, select one outcome,
and include a common-route test that proves the selected mechanic preserves
that property. It must not revive the reference document wholesale.

## Scope guardrails

- Named files, symbols, tests, compatibility work and concrete safety
  requirements stay independent of the declared risk tier.
- No ceremony taxonomy, audit suppression, custom finding grammar or
  cross-pipeline policy engine without evidence that a smaller boundary cannot
  preserve the invariant.
- A model never silently changes the declaration; authority and explanation
  stay separate decisions.

## Audit guardrails

- Authoring context stays isolated from completeness-audit behavior and cache
  reuse, unless question 3's outcome selects audit-visible tier context.
- Behavior stays byte-identical for plans without an explicit declaration and
  for non-detail `apply_finding` callers.
- Concerns outside declaration authority, targeted escalation or
  authoring/audit isolation go to their own backlog item.

## Expected placement

None.

## Stop / defer

Do not author implementation details until the evidence identifies a concrete
failure and the user selects an outcome. Concerns outside declaration
authority, targeted escalation, or authoring/audit isolation go to their own
backlog item.

## References

- #314 (discarded; see `docs/history/backlog-decisions.md`) — evidence-gathering scope and stop condition for this
  advisory-effectiveness decision.
- `plan-seeds/archive/risk-profile-escalation-options.20260826.md` — dated
  design reference that supplies candidate properties without committing one.
- `plan_tool/detail.py` — run-grade detail authoring surface that receives the
  advisory risk context under review.
- BACKLOG #540 — the audit-side question folded in as question 3.
