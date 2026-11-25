> **Replaced**: this file has been superseded by `docs/implementation-plans/2-deferred-findings-sampler.md`.
> Preserved here for history; do not edit.

## Overview

Exclude explicitly deferred LOW or INFO findings from the novelty count that controls conceptual completeness audit continuation and confirmation. Keep those findings visible in saved reports and preserve the existing rules for other findings, stage-level blocking, and exit codes.

## Problem statement

An audit pass that adds only explicitly deferred findings can still count as growth toward the two-pass low-yield floor. Those findings can also help a mixed pass clear its novelty threshold. BACKLOG.md #156 tracks this gap between the deferred-finding contract in plan_tool/prompts/plan-audit.md and the sampler's novelty accounting.

## Architecture

Extend the existing sampler decision in plan_tool/review.py in place. Exclude a finding from the novelty threshold and dry-streak decisions only when it has the required leading topic anchor, the literal trailing `[out-of-scope-deferred]` marker, and LOW or INFO severity. Keep the underlying finding in the saved result and apply the existing impact and severity rules to other findings.

Document the stop behavior in docs/how-to/pipeline/audit.md. Mark BACKLOG.md #156 as plan-authored while execution is pending and reconcile the entry when the work ships.

## Out of scope

Prompt rewrites, finding schemas, report suppression, stage-level blocking,
exit codes, impact calibration, reconcile loops, and new pass recommendations.
The sampler's existing compatibility fields for pass recommendations stay
empty.

None. Extend the existing sampler decision in place.

## Risks

A loose marker match could exclude an ordinary finding whose prose quotes
the marker. Match the declared marker position and severity, and retain
normal treatment for other findings.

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

## Deferred

File adjacent sampler refactors separately. Keep #156 open if matching the
existing marker cannot be done safely within the sampler boundary.

## Input

The prompt requires a leading topic anchor and a literal trailing
`[out-of-scope-deferred]` marker on LOW or INFO findings. Those findings

- plan_tool/prompts/plan-audit.md defines the deferred marker and severities.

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
