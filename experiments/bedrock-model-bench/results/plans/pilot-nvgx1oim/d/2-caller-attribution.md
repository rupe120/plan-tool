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
  intent: Makes the unsinked-call warning identify the code that actually asked for
    the call, not the retry/transport infrastructure, so an operator can locate the
    unsinked call site.
  files:
  - plan_tool/shell.py
  - tests/test_shell.py
  complexity: low
  change_type: feature
  detail: docs/implementation-plans/plan-details/caller-attribution/01-update-caller-outside-shell-skip-rate.md
  status: current
  description: Update `_caller_outside_shell` to skip `rate_limit_loop.py` frames
    (and any other retry/transport frame between `shell.py` and the actual caller)
    when walking the stack. Currently the function (line 956) compares each frame's
    filename only against `shell.py`'s own `__file__`; change the comparison to also
    skip frames whose filename ends with `rate_limit_loop.py`. Update the function's
    docstring to say it skips known transport frames. No destructive operations are
    present in this function — the stack walk is read-only and the `warn()` call in
    `_warn_unsinked_call` is preserved unchanged. Add a test in `TestUnsinkedCallWarning`
    that calls `_caller_outside_shell` through a synthetic call chain that includes
    a `rate_limit_loop.py` frame and asserts the returned string names the actual
    caller (not `rate_limit_loop.py`). Also add a test that a direct call (not routed
    through the loop) still names its caller, confirming the existing behavior is
    preserved. The existing `test_caller_lookup_returns_a_non_shell_frame` test already
    covers the direct-call case; the new test covers the retry-loop case. No new dependencies
    or env vars are needed.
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
