---
format_version: 1
title: Caller Attribution
intent: The unsinked-call warning names the first frame owned by the code that asked
  for the call, not a retry or transport frame.
status: planning
priority: medium
risk_profile: standard
risk_profile_rationale: Risk declaration uses standard because --yes does not accept
  model risk proposals.
test_command: uv run pytest tests/ -q -n auto
enforce_step_tests: true
source_seed: docs/implementation-plans/plan-seeds/caller-attribution.md
steps:
- id: 1
  intent: Make the unsinked-call warning name the code that asked for the call, not
    the retry/transport frame, so the warning is actionable.
  files:
  - plan_tool/shell.py
  - tests/test_shell.py
  complexity: low
  change_type: feature
  detail: docs/implementation-plans/plan-details/caller-attribution/01-widen-skip-set-caller-outside-shell-so.md
  status: current
  description: Widen the skip set in `_caller_outside_shell` so the stack walk skips
    `rate_limit_loop.py` frames (in addition to `shell.py` frames) when looking for
    the caller. Currently the function compares each frame's filename against `__file__`
    (shell.py) only; change it to also skip frames from `plan_tool/rate_limit_loop.py`.
    The comparison uses `Path(frame.filename).name` already, so the skip set is a
    set of basenames. No destructive operations exist in this function — it reads
    the stack and returns a string. Add a test in the existing `TestUnsinkedCallWarning`
    class that exercises the warning through a path routed via the rate-limit loop
    (using the existing `run_with_rate_limit_recovery` import and a fake `run_once`
    that calls `_emit_call_end` with no sink) and asserts the warning names the test
    file, not `rate_limit_loop.py`. Also add a test that a direct call (not through
    the loop) still names the caller, to pin the existing behavior alongside the new
    one. The existing `test_caller_lookup_returns_a_non_shell_frame` already covers
    the direct-call case at the `_caller_outside_shell` level; the new test covers
    it at the `_warn_unsinked_call` / warning-output level through the loop.
---
# Caller Attribution

## Overview

`plan_tool/shell.py:_caller_outside_shell` returns the nearest frame outside `shell.py`. A call routed through the rate-limit retry loop therefore reports `rate_limit_loop.py`, which does not identify the call. Skip `rate_limit_loop.py` frames, and any other retry or transport frame that sits between `shell.py` and the caller, when walking the stack.

## Problem statement

The warning promises to name "the actual call site" (the docstring of `_caller_outside_shell`). For a call routed through the retry loop it prints `claude call at rate_limit_loop.py:145 (phase='claude_invoke')`, so the unsinked call cannot be located from the warning.

## Architecture

The change stays in the existing stack walk in `plan_tool/shell.py`. No new module, store or dependency.

## Scope guardrails

- Change `plan_tool/shell.py` and `tests/test_shell.py` only.

## Audit guardrails

- Do not report gaps about adding sinks or renaming phases; both are out of scope.

## Expected placement

- The fix goes in `plan_tool/shell.py`, the test in `tests/test_shell.py`.

## References

- `plan_tool/shell.py:_caller_outside_shell` and its caller `_warn_unsinked_call`.
- `plan_tool/rate_limit_loop.py`, the frame the warning names today.
- `tests/test_shell.py`, the existing `_caller_outside_shell` test.

## Steps

See the `steps:` block in the frontmatter.

## Out of scope

- Adding sinks to unsinked calls, and changing the warning's phase names.

## Risks

- The warning must keep naming direct callers correctly.

## Testing

- Add a test that a call routed through the retry loop names its caller, beside the existing `_caller_outside_shell` test in `tests/test_shell.py`.

## Acceptance criteria

- A call routed through the rate-limit retry loop is attributed to the code that asked for it.
- A direct call is still attributed to its caller.
- The existing tests still pass.

## Deferred

*(empty)*
