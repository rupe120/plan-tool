> **Replaced**: this file has been superseded by `docs/implementation-plans/2-deferred-findings-sampler.md`.
> Preserved here for history; do not edit.

# Exclude deferred findings from conceptual audit continuation

## Outcome

Keep explicitly deferred conceptual findings visible in saved reports while
excluding them from the novelty count that controls audit continuation.

## Problem

BACKLOG.md #156 covers a gap between the scope contract and the sampler.
The prompt requires a leading topic anchor and a literal trailing
`[out-of-scope-deferred]` marker on LOW or INFO findings. Those findings
already count as advisory, but raw novelty can still trigger the two-pass
low-yield floor or influence whether a mixed pass clears its threshold.

## In scope

The conceptual completeness sampler's existing continuation and confirmation
logic, focused regression coverage, and documentation of the stop behavior.
Mark BACKLOG.md #156 as plan-authored while execution is pending and reconcile
the entry when the work ships.

## Out of scope

Prompt rewrites, finding schemas, report suppression, stage-level blocking,
exit codes, impact calibration, reconcile loops, and new pass recommendations.
The sampler's existing compatibility fields for pass recommendations stay
empty.

## Allowed behavior changes

Treat an explicitly marked LOW or INFO finding as absent for the sampler's
novelty threshold and dry-streak decisions. Preserve the underlying finding
and its report visibility. An ordinary advisory or a higher-severity finding
continues to follow the existing rules.

## Allowed reorganization

None. Extend the existing sampler decision in place.

## Testing

Use synthetic sampler histories to cover deferred-only growth, mixed growth
at the novelty threshold, and a genuine in-scope finding resetting the dry
streak. Check that deferred findings remain in the saved result.

## Acceptance criteria

- A pass with only new, valid deferred findings qualifies as dry under the
  existing dry-round requirements.
- Deferred findings cannot help a mixed pass clear the novelty threshold.
- The exact marker and LOW or INFO severity are both required. An ordinary
  finding follows the existing impact and severity rules.
- Saved reports retain deferred findings.

## Stop / defer

File adjacent sampler refactors separately. Keep #156 open if matching the
existing marker cannot be done safely within the sampler boundary.

## Scope guardrails

Confine behavior changes to novelty accounting in conceptual completeness.
Keep persisted findings, blocking, and exit behavior intact.

## Audit guardrails

Judge whether valid deferred findings are neutral to continuation and
whether existing rules still govern other findings.

## Expected placement

Use the existing sampler in plan_tool/review.py and its mirrored tests.

## References

- BACKLOG.md #156 defines the scope.
- docs/how-to/pipeline/audit.md defines dry and low-yield confirmation.
- plan_tool/prompts/plan-audit.md defines the deferred marker and severities.

## Risks

A loose marker match could exclude an ordinary finding whose prose quotes
the marker. Match the declared marker position and severity, and retain
normal treatment for other findings.
