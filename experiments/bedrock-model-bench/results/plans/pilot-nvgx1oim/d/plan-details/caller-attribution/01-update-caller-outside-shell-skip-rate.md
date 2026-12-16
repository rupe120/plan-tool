# Step 1 — Skip `rate_limit_loop.py` frames in `_caller_outside_shell`

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`plan_tool/shell.py:_caller_outside_shell` currently skips only frames that belong to `shell.py` itself when searching for the caller to name in the unsinked-call warning. When `claude_invoke` is called through `plan_tool/rate_limit_loop.py:run_with_rate_limit_recovery`, the first non-`shell.py` frame is in `rate_limit_loop.py`, so the warning names that transport file instead of the code that actually initiated the call. This step adds a second skip condition: also skip frames whose filename ends with `rate_limit_loop.py`. The docstring is updated to describe the skip list as "known transport frames." A new test in `tests/test_shell.py:TestUnsinkedCallWarning` verifies the skip works through a synthetic call chain that includes a `rate_limit_loop.py` frame; the existing `test_caller_lookup_returns_a_non_shell_frame` already covers the direct-call case and is left untouched.

## Table of Contents

- [Summary](#summary) — What the step does and why.
- [Why](#why) — Root cause and motivation.
- [Files (creates vs edits)](#files-creates-vs-edits) — Exact edits per file.
- [Implementation](#implementation) — How to make the change.
- [Tests](#tests) — What to add in `TestUnsinkedCallWarning`.
- [Acceptance criteria](#acceptance-criteria) — What must be true when done.
- [Applicable guardrails](#applicable-guardrails) — Scope fences that bind here.
- [Deferred](#deferred) — Items not in this step.

## Why

`_caller_outside_shell` walks the Python stack in reverse and returns the basename and line number of the first frame whose filename is not `shell.py`'s `__file__`. Since the rate-limit retry loop (`plan_tool/rate_limit_loop.py:run_with_rate_limit_recovery`) sits between `shell.py` and the real caller, it is the first frame that passes the current check. The warning then prints something like `claude call at rate_limit_loop.py:145 (phase='claude_invoke') ran with no run-log sink installed`, which tells an operator nothing about where to fix the missing sink. The fix is a one-line addition to the skip predicate.

## Files (creates vs edits)

**New files:** none.

**Existing files (edits only):**

- `plan_tool/shell.py` — widen the skip condition in `_caller_outside_shell` and update its docstring.
- `tests/test_shell.py` — add one new test to `TestUnsinkedCallWarning` that verifies a `rate_limit_loop.py` frame is skipped.

## Implementation

**What must change.**

In `plan_tool/shell.py:_caller_outside_shell`, the loop currently skips a frame when `frame.filename == here` (where `here` is `shell.py`'s `__file__`). Add a second condition: also skip the frame when `frame.filename` ends with `rate_limit_loop.py`. Both conditions must be satisfied before returning the frame; the loop continues as long as either is true.

**Docstring.** The function's docstring currently says it returns the nearest frame outside "this module." Update it to say the function skips known transport frames (`shell.py` and `rate_limit_loop.py`) so the caller can find that list in one place.

**Shape of the predicate.** One way to express the new condition cleanly:

```
_SKIP_FILENAMES = ("shell.py", "rate_limit_loop.py")
# in the loop:
if not any(frame.filename.endswith(s) for s in _SKIP_FILENAMES):
    return ...
```

Alternatively, the implementer can keep the inline form and add an `or frame.filename.endswith("rate_limit_loop.py")` clause. Either approach is fine — the key requirement is that the skip list is easy to extend by name rather than by an ad-hoc string buried in a boolean.

**Constraints.**

- The function must remain best-effort: the outer `try/except Exception` already handles any failure, and nothing here must cause it to raise. No new try blocks are needed.
- The `warn()` call in `_warn_unsinked_call` must not change. The caller is not in scope.
- Do not change the return type (`str`) or the fallback `"unknown"` return.

**Test approach.**

The new test in `TestUnsinkedCallWarning` must call `_caller_outside_shell` from a synthetic call chain that has a `rate_limit_loop.py` frame between the test body and the function. The cleanest way: define a local helper function inside the test whose `__code__.co_filename` is set to a path that ends with `rate_limit_loop.py`, then call `_caller_outside_shell` from within that helper. One concrete approach:

```python
import types

def test_rate_limit_loop_frame_is_skipped(self) -> None:
    # Build a fake intermediate frame whose filename looks like rate_limit_loop.py.
    def via_loop():
        return shell._caller_outside_shell()

    # Rebind the code object's filename to look like rate_limit_loop.py.
    fake_code = via_loop.__code__.replace(co_filename="/path/to/rate_limit_loop.py")
    via_loop.__code__ = fake_code

    result = via_loop()
    assert result.startswith("test_shell.py:")
```

The key assertion is that the returned string names `test_shell.py` (the actual test file), not `rate_limit_loop.py`. The test does not need to exercise the whole `_warn_unsinked_call` path — calling `_caller_outside_shell` directly is enough.

**Note on `co_filename` manipulation.** `code.replace(co_filename=...)` is available from Python 3.8 onward. If the codebase's minimum supported version predates that, an alternative is to build a minimal `traceback.FrameSummary` list directly and patch `traceback.extract_stack`. Check `pyproject.toml` for the Python floor before choosing. The `code.replace` path is simpler when available.

## Tests

### Tests for this step

All tests live in `tests/test_shell.py` inside `TestUnsinkedCallWarning`.

- `test_rate_limit_loop_frame_is_skipped` — calls `_caller_outside_shell` through a helper whose `co_filename` is set to end with `rate_limit_loop.py` and asserts the returned string starts with `test_shell.py:`, not `rate_limit_loop.py`.

The existing test below is preserved unchanged and serves as the regression guard for the direct-call path:

- `test_caller_lookup_returns_a_non_shell_frame` (existing) — calls `_caller_outside_shell` directly and asserts it starts with `test_shell.py:`, confirming the basic skip-shell-frame behavior still works.

Both tests must be green before this step is considered done.

## Acceptance criteria

- `_caller_outside_shell` returns a string starting with `test_shell.py:` when called through a synthetic call chain that includes a frame whose filename ends with `rate_limit_loop.py`.
- `_caller_outside_shell` returns a string starting with `test_shell.py:` when called directly with no transport frames (existing behavior preserved).
- The function's docstring names both `shell.py` and `rate_limit_loop.py` as the files it skips, or names the skip list in some verifiable form.
- `test_rate_limit_loop_frame_is_skipped` passes.
- `test_caller_lookup_returns_a_non_shell_frame` continues to pass unmodified.
- No other test in `tests/test_shell.py` turns red.
- No files outside `plan_tool/shell.py` and `tests/test_shell.py` are changed.

## Applicable guardrails

- **Plan's "## Scope guardrails"** — only `plan_tool/shell.py` and `tests/test_shell.py` may be edited. Any change that touches another file is out of scope.
- **Plan's "## Out of scope"** — adding sinks to unsinked calls and changing warning phase names are not part of this step. The `warn()` call text and `_warn_unsinked_call`'s behavior are off-limits.
- **Plan's "## Audit guardrails"** — do not report or address gaps about adding sinks or renaming phases; those are explicitly excluded.

## Deferred

- Generalizing the skip list to a module-level constant or making it configurable — not needed; two entries in an inline condition or a small tuple satisfies the requirement and can be extended later if more transport frames are added.
- Skipping additional transport frames (e.g. `launcher.py`, `git_state.py`) — no evidence any of those appear between the real caller and `shell.py` in production today; route to BACKLOG if a future plan identifies more.
