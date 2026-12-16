# Step 1 — Widen `_caller_outside_shell` to skip `rate_limit_loop.py` frames

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`plan_tool/shell.py:_caller_outside_shell` currently skips only frames from `shell.py` itself. When `claude_invoke` is called through `rate_limit_loop.run_with_rate_limit_recovery`, the first non-`shell.py` frame the walker finds is in `rate_limit_loop.py`, so the unsinked-call warning names that file instead of the actual caller. The fix extends the skip set to include `rate_limit_loop.py`. A new test in `tests/test_shell.py` inside `TestUnsinkedCallWarning` drives `_caller_outside_shell` from a call stack that passes through a synthetic `rate_limit_loop.py` frame and verifies the result starts with `test_shell.py:`, not `rate_limit_loop.py:`. The function's best-effort / never-raises contract is unchanged.

## Table of Contents

- [Why](#why) — What the warning names today and why that's wrong
- [Files (creates vs edits)](#files-creates-vs-edits) — Exact edits per file
- [Implementation](#implementation) — How to widen the skip set and test it
- [Tests](#tests) — New and existing tests
- [Acceptance criteria](#acceptance-criteria) — Observable outcomes a reviewer can check
- [References](#references) — Relevant symbols and plan-level pointers
- [Applicable guardrails](#applicable-guardrails) — Scope fences that bind this step

## Why

`_caller_outside_shell` walks the call stack from innermost outward and returns the first frame whose `filename` is not `shell.py`'s own `__file__`. Before `rate_limit_loop.py` existed, `claude_invoke` sat at the top of the call chain and the first non-shell frame was the real caller. After the extraction of BACKLOG #101, `claude_invoke` calls `run_with_rate_limit_recovery`, which calls the injected `run_once` seam back inside `shell.py`. The `_emit_call_end` → `_warn_unsinked_call` → `_caller_outside_shell` chain therefore finds a `rate_limit_loop.py` frame before it reaches the original caller. The warning prints `claude call at rate_limit_loop.py:<line>` — a frame the developer has no way to act on — rather than the module that actually initiated the call.

## Files (creates vs edits)

**New files:** none.

**Existing files (edits only):**

- `plan_tool/shell.py` — Widen the filename skip set in `_caller_outside_shell` to include `rate_limit_loop.py` in addition to `shell.py`'s `__file__`. The docstring's current description ("nearest frame outside this module") becomes slightly inaccurate; update it to say "nearest frame outside the invoke stack" or similar.
- `tests/test_shell.py` — Add one new test method in `TestUnsinkedCallWarning` that exercises the routed path.

## Implementation

### What must be true when done

`_caller_outside_shell` returns a string starting with `test_shell.py:` (or whichever module initiated the call) even when the call stack contains one or more `rate_limit_loop.py` frames between the initiating module and `shell.py`.

### Recommended approach

**The skip set.** The current check `frame.filename != here` accepts the first non-`shell.py` filename it encounters. Replace this with a check against a small frozen set of filenames to skip. The set must include:

- `here` — the current `shell.py` `__file__` (already there)
- the absolute path of `rate_limit_loop.py`

One way to build that path: resolve it at function call time using `Path(__file__).parent / "rate_limit_loop.py"` and compare using `Path(frame.filename).resolve()` against the resolved skip set. Another way (simpler, matches the existing pattern): compare basenames — `Path(frame.filename).name` — against a fixed set of basename strings like `{"shell.py", "rate_limit_loop.py"}`. The plan description says "add `rate_limit_loop.py` to the set of skipped filenames," so either approach is valid; basename comparison matches what the return value already does (it returns `Path(frame.filename).name`).

**Constraint:** basename comparison is simpler but could theoretically match a third-party file named `rate_limit_loop.py`. That risk is acceptable here: the function is a best-effort diagnostic that never raises and whose result is an advisory human-readable string. The plan explicitly scopes to basename comparison. If you prefer full-path comparison, resolve both sides and ensure the comparison still works for `.pyc` paths that `traceback.extract_stack` may emit (Python caches produce `.pyc` frames with the original `.py` path, so this is usually fine, but test it).

**The docstring.** Update the one-line summary to reflect that it skips both `shell.py` and retry/transport intermediaries, not just "this module". Keep it short.

**Hard requirements:**

- The `except Exception` swallow must remain intact. Do not add any code path that could raise outside it.
- The fallback return value `"unknown"` must remain.
- The function signature and return type are unchanged.
- No new imports at module level. `traceback` is already imported lazily inside the function; `Path` is already imported at module level in `shell.py`.

### Test approach

The new test needs a stack that visibly contains a `rate_limit_loop.py` frame. The cleanest way is to define a helper function whose `__code__.co_filename` is artificially set — but that is fragile. The more reliable approach used in the existing test suite: define a plain function that calls `_caller_outside_shell`, then call it from a wrapper function that patches its own filename. However, the simplest approach that works without bytecode manipulation is:

- Define a helper inside the test that invokes `_caller_outside_shell` and return the result.
- Then call that helper via a chain that includes a function whose `__code__.co_filename` is spoofed to look like `rate_limit_loop.py`. Python's `traceback.extract_stack` reads `frame.f_code.co_filename`, which cannot be changed at runtime for a live frame.

Since direct filename spoofing is impractical, the practical approach is to **dynamically compile** a small function whose source filename is recorded as `rate_limit_loop.py`. Use `compile(..., filename="rate_limit_loop.py", ...)` with `exec` to produce a callable whose frames appear as `rate_limit_loop.py` to `traceback.extract_stack`. That callable, when it calls `_caller_outside_shell`, puts a `rate_limit_loop.py` frame on the stack between itself and the test method.

One concrete shape (don't prescribe exact code, but this is the pattern):

```python
code = compile(
    "def _via_loop(fn): return fn()",
    "rate_limit_loop.py",
    "exec",
)
ns: dict = {}
exec(code, ns)
result = ns["_via_loop"](shell._caller_outside_shell)
```

Calling `shell._caller_outside_shell` through `ns["_via_loop"]` places a frame whose filename is `"rate_limit_loop.py"` on the stack. The function then asserts `result.startswith("test_shell.py:")`.

This is the same idiom a developer would reach for to test a stack-walking function without spawning subprocesses; it is hermetic and needs no monkeypatching.

## Tests

### Tests for this step

All tests live in `tests/test_shell.py` inside `TestUnsinkedCallWarning`. The class's `_reset_guard` autouse fixture already resets `_warned_no_sink` before each test, so no extra setup is needed.

- `test_caller_lookup_skips_rate_limit_loop_frame` — calls `_caller_outside_shell` through a dynamically compiled function whose recorded filename is `"rate_limit_loop.py"` and asserts the result starts with `"test_shell.py:"`, not `"rate_limit_loop.py:"`.

The existing test `test_caller_lookup_returns_a_non_shell_frame` already covers the direct (not-routed) path and must stay green. It is not modified by this step.

All other tests in `TestUnsinkedCallWarning` are non-modified and must stay green.

**Green-before-done gate:** `test_caller_lookup_skips_rate_limit_loop_frame` must pass, plus every previously-passing test in `TestUnsinkedCallWarning`.

## Acceptance criteria

- `shell._caller_outside_shell()` called directly from `tests/test_shell.py` returns a string starting with `"test_shell.py:"` (covered by existing `test_caller_lookup_returns_a_non_shell_frame`).
- `shell._caller_outside_shell()` called through a function whose stack frame has filename `"rate_limit_loop.py"` returns a string starting with `"test_shell.py:"`, not `"rate_limit_loop.py:"` (covered by `test_caller_lookup_skips_rate_limit_loop_frame`).
- All existing tests in `TestUnsinkedCallWarning` pass unchanged.
- The full `tests/test_shell.py` suite passes.
- `plan_tool/shell.py` has no new module-level imports introduced by this change.
- `_caller_outside_shell` still returns `"unknown"` when `traceback.extract_stack` raises (the `except Exception` block is intact).

## References

- `plan_tool/shell.py:_caller_outside_shell` and its caller `plan_tool/shell.py:_warn_unsinked_call` — the two symbols this step modifies.
- `plan_tool/rate_limit_loop.py:run_with_rate_limit_recovery` — the frame that currently intercepts the stack walk.
- `tests/test_shell.py:TestUnsinkedCallWarning` — the test class the new test joins; `test_caller_lookup_returns_a_non_shell_frame` is the existing direct-path sibling.

## Applicable guardrails

- **The plan's "## Scope guardrails"** restricts edits to `plan_tool/shell.py` and `tests/test_shell.py` only. No other file is touched.
- **The plan's "## Out of scope"** fence prohibits adding sinks to previously-unsinked calls or changing warning phase names. This step changes only the frame-skip logic; the warning text and phase handling are unchanged.
- **The plan's "## Audit guardrails"** says not to report gaps about adding sinks or renaming phases. The only observable behavioral change is which filename appears in the existing warning message.
