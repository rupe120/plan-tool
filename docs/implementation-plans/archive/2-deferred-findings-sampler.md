> **Auto-archived**: this plan was swept on 2026-12-02 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

---
format_version: 1
title: Deferred Findings Sampler
intent: Keep explicitly deferred conceptual findings visible in saved reports while
  excluding them from the novelty count that controls audit continuation.
status: completed
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/deferred-findings-sampler.md
steps:
- id: 1
  intent: A conceptual completeness audit can finish when its only new findings are
    explicitly deferred and still show those findings to the reader.
  files:
  - plan_tool/review.py
  - tests/test_review.py
  complexity: medium
  change_type: feature
  detail: docs/implementation-plans/plan-details/deferred-findings-sampler/01-drive-existing-conceptual-completeness.md
  status: done
  description: Drive the existing conceptual completeness sampler with canned audit
    replies and prove that a pass with only new, properly deferred findings can reach
    confirmed-dry under the configured dry-round rules while those findings still
    appear in the saved report. In audit_plan_until_stable, keep every finding in
    the existing ID-based collection and exclude qualifying deferred findings only
    from the inputs to the novelty threshold, material growth, and dry-streak decisions.
    Require an explicit LOW or INFO severity, a valid leading topic anchor, and the
    exact [out-of-scope-deferred] marker at the end of the finding prose. Recognize
    the prompt's trailing triage tag and headed annotations without letting markers
    inside quotes, code, or annotations qualify. The normalized Recommendation can
    default missing severity to INFO and strip text after the marker, so use the existing
    in-memory sample evidence to carry the classification from the original bullet.
    Use the occurrence retained by ID. Apply the classification only to stop accounting
    and require a checkpoint scored under the same counting rule. In the conceptual
    audit route, recognize explicit INFO headers and use the existing fence scanner
    to establish finding boundaries before extracting marker evidence. Preserve parser
    behavior for other routes. Keep the shared impact predicate, reconcile loops,
    stage blocking, exit codes, saved finding content, and empty pass recommendation
    fields as they are. Preserve the existing sampler checkpoint writes, terminal
    replacement, and deletion only after the terminal transition is published. Add
    unit tests for both allowed severities, deferred-only growth, mixed growth at
    the threshold, an in-scope finding resetting the dry streak, and invalid marker
    placement, anchor, or severity. Use one integration case through the existing
    completeness report path to confirm the deferred finding is saved. No new runtime
    dependencies are needed.
- id: 2
  intent: Operators can interpret the audit's stop verdict and see whether the sampler
    change has shipped.
  files:
  - docs/how-to/pipeline/audit.md
  - CLAUDE.md
  - docs/TRACKING.md
  - BACKLOG.md
  complexity: low
  change_type: non-code
  depends_on:
  - 1
  depends_on_notes:
    1: 'The verified sampler behavior determines what the guide describes and whether
      #156 can be closed.'
  detail: docs/implementation-plans/plan-details/deferred-findings-sampler/02-update-audit-guide-explain-which.md
  status: done
  description: 'Update the audit guide to explain which findings are excluded from
    the novelty count, when the sampler reports confirmed-dry or confirmed-low-yield,
    and where deferred findings remain visible. Update the convention-only references
    in CLAUDE.md and docs/TRACKING.md to match the shipped behavior. Mark BACKLOG.md
    #156 plan-authored while execution is pending. Remove the entry and its active
    rollup references only after the behavior and report-retention checks pass. Keep
    #156 open if the marker cannot be matched safely within the sampler boundary.'
---
# Deferred Findings Sampler

## Overview

Exclude explicitly deferred LOW or INFO findings from the novelty count that controls conceptual completeness audit continuation and confirmation. Keep those findings visible in saved reports and preserve the existing rules for other findings, stage-level blocking, and exit codes.

## Problem statement

An audit pass that adds only explicitly deferred findings can still count as growth toward the two-pass low-yield floor. Those findings can also help a mixed pass clear its novelty threshold. BACKLOG.md #156 tracks this gap between the deferred-finding contract in plan_tool/prompts/plan-audit.md and the sampler's novelty accounting.

## Architecture

Extend the existing sampler decision in plan_tool/review.py in place. Exclude a finding from the novelty threshold and dry-streak decisions only when it has the required leading topic anchor, the literal trailing `[out-of-scope-deferred]` marker, and LOW or INFO severity. Keep the underlying finding in the saved result and apply the existing impact and severity rules to other findings.

Use the deferred evidence from the same occurrence retained by the sampler.
The exclusion affects continuation and confirmation only. Keep the current
materiality of retained findings for telemetry, advisories, and checkpoint
evidence. A resumed streak can supply confirmation credit only if it was
scored under the current counting rule.

Document the stop behavior in docs/how-to/pipeline/audit.md. Mark BACKLOG.md #156 as plan-authored while execution is pending and reconcile the entry when the work ships.

## Input

The conceptual audit reply carries findings under its section headings.
The prompt requires a leading topic anchor and a literal trailing
`[out-of-scope-deferred]` marker on LOW or INFO findings.

## Scope guardrails

Confine behavior changes to conceptual completeness novelty accounting and
the finding boundaries it relies on. Recognize explicit INFO bullets and
exclude fenced citation lines from finding starts. Preserve real findings,
their citations, and existing blocking and exit policies. Preserve parsing
behavior for other routes.

## Audit guardrails

Judge whether valid deferred findings are neutral to continuation and
whether existing rules still govern other findings.

## Expected placement

Use the conceptual audit parser and sampler in plan_tool/review.py and
their mirrored tests. Reuse existing bullet parsing and fence recognition.

## References

- [Built-in Types — Python 3.13](https://docs.python.org/3.13/builtins/stdtypes.html#str.endswith) — Documents literal suffix matching with str.endswith, which checks whether the deferred marker appears at the end of a finding.
- [re — Regular expression operations](https://docs.python.org/3.13/library/re.html) — Documents start-of-string matching and literal bracket escaping for recognizing the required leading topic anchor.
- [How to parametrize fixtures and test functions](https://docs.pytest.org/en/stable/how-to/parametrize.html) — Documents pytest parametrization for testing deferred-only and mixed histories, exact marker placement, and severity eligibility.

- BACKLOG.md #156 defines the scope.
- docs/how-to/pipeline/audit.md defines dry and low-yield confirmation.
- plan_tool/prompts/plan-audit.md defines the deferred marker and severities.

## Steps

See the `steps:` block in the frontmatter.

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
Include a conflicting duplicate anchor and a checkpoint scored under the
prior rule. Exercise LOW and INFO in both orders and a fenced citation
containing a marker-bearing finding-shaped line.

## Acceptance criteria

- A pass with only new, valid deferred findings qualifies as dry under the
  existing dry-round requirements.
- Deferred findings cannot help a mixed pass clear the novelty threshold.
- The exact marker and LOW or INFO severity are both required. An ordinary
  finding follows the existing impact and severity rules.
- Saved reports retain deferred findings.
- A later duplicate cannot alter the retained occurrence's eligibility.
- An older checkpoint cannot supply confirmation credit under the new rule.
- Explicit INFO and LOW bullets retain separate identities in either order.
- Fenced citation lines supply no finding boundaries or deferred eligibility.

## Deferred

File adjacent sampler refactors separately. Keep #156 open if matching the
existing marker cannot be done safely within the sampler boundary.
