# Seed: the unsinked-call warning names the call that ran

## Outcome
The unsinked-call warning names the first frame owned by the code that asked for the call, not a retry or transport frame.

## Overview
`plan_tool/shell.py:_caller_outside_shell` returns the nearest frame outside `shell.py`. A call routed through the rate-limit retry loop therefore reports `rate_limit_loop.py`, which does not identify the call. Skip `rate_limit_loop.py` frames, and any other retry or transport frame that sits between `shell.py` and the caller, when walking the stack.

## Problem statement
The warning promises to name "the actual call site" (the docstring of `_caller_outside_shell`). For a call routed through the retry loop it prints `claude call at rate_limit_loop.py:145 (phase='claude_invoke')`, so the unsinked call cannot be located from the warning.

## Architecture
The change stays in the existing stack walk in `plan_tool/shell.py`. No new module, store or dependency.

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
