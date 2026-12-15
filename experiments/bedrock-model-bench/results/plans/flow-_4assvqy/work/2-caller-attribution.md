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
  intent: Make the unsinked-call warning actionable by naming the code that asked
    for the call, not an internal retry frame.
  files:
  - plan_tool/shell.py
  - tests/test_shell.py
  complexity: low
  change_type: feature
  detail: docs/implementation-plans/plan-details/caller-attribution/01-widen-caller-outside-shell-plan-tool.md
  status: current
  description: Widen `_caller_outside_shell` in `plan_tool/shell.py` to skip `rate_limit_loop.py`
    frames (and any other retry/transport frame between `shell.py` and the caller)
    when walking the stack, so the unsinked-call warning names the first frame owned
    by the code that asked for the call. Today the function (line 956) checks only
    `frame.filename != here` where `here` is `shell.py`'s own `__file__`; a call routed
    through `rate_limit_loop.run_with_rate_limit_recovery` therefore returns `rate_limit_loop.py:<line>`,
    which does not identify the call. The fix adds `rate_limit_loop.py` to the set
    of skipped filenames. `backend_runner.py` does not appear in the `_emit_call_end`
    → `_warn_unsinked_call` stack (it runs inside `_run_once_seam` which is a `shell.py`
    closure, and the emit happens after the runner returns), so it is not added unless
    a test proves otherwise. No destructive operations are modified; the function's
    best-effort/never-raises contract is preserved. Add a companion test in `tests/test_shell.py`
    inside the existing `TestUnsinkedCallWarning` class that calls `_caller_outside_shell`
    from within a function whose stack includes a `rate_limit_loop.py` frame and asserts
    the result starts with `test_shell.py:`, not `rate_limit_loop.py:`. Also add a
    test that verifies a direct call (not routed through the loop) still reports its
    caller — the existing `test_caller_lookup_returns_a_non_shell_frame` already covers
    this, so the new test focuses on the routed path. The plan's acceptance criteria
    require both paths to be correct and existing tests to keep passing.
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
