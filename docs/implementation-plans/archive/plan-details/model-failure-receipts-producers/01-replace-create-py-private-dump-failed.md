> **Auto-archived**: this plan was swept on 2026-12-01 after reaching `status: completed` with all steps marked `done`.
> Preserved here for history; do not edit.

# Step 1 — Route create's rejected-response dump through the shared sidecar owner

<!-- plan-tool:detail-format-version: 1 -->

## Summary

`plan_tool/create.py` stops writing rejected model responses itself. `_dump_failed_response` is deleted, and its three call sites call `plan_tool/model_response_sidecar.py:store_model_response_sidecar` directly. The plan slug stays the `producer_slug`. A create-owned `receipt_identity` made of phase, iteration, attempt and a microsecond UTC timestamp keeps two failing runs for one slug in two files. The `parse_failure` run-log row and its fields do not change. `tests/test_create.py::TestDumpFailedResponse` is rewritten against the shared leaf. The key design decision is that the call sites read the path from the sidecar result and treat any non-`WRITTEN` outcome as "no dump", which is what a `None` return meant before.

## Table of Contents

- [Summary](#summary) — outcome, files and key decision
- [Table of Contents](#table-of-contents) — this list
- [Why](#why) — what the private dump costs today
- [Input](#input) — the sidecar contract this step reads
- [Files (creates vs edits)](#files-creates-vs-edits) — the two files touched
- [Implementation](#implementation) — requirements, approach and gotchas
- [Tests](#tests) — rewritten and new cases
- [Acceptance criteria](#acceptance-criteria) — checkable end state
- [References](#references) — contract and sibling producers to follow
- [Applicable guardrails](#applicable-guardrails) — plan fences that bind this step
- [Deferred](#deferred) — work this step leaves alone

## Why

`create.py` has its own plain-file dump, separate from the shared owner that `plan_tool/roadmap.py`, `plan_tool/launcher.py` and `plan_tool/detail.py:_log_parse_failure` already use. Later steps in this plan build the `model_failure_receipt` on the owner's result (`outcome`, `digest`, `response_bytes`). Create cannot do that while it holds a private write that reports only a path. Moving create onto the owner first keeps each later change small. It also makes the on-disk shape (`<receipt_identity>.txt` under `.plan-tool/parse-failures/<slug>/`) the same for every producer.

## Input

- **Sidecar contract:** `store_model_response_sidecar(*, repo_root, producer_slug, receipt_identity, raw_response, retain_response=True)` returns a `ModelResponseSidecarResult` with `outcome`, `path`, `digest` and `response_bytes`.
- **Outcomes:** `ModelResponseSidecarOutcome` has `WRITTEN`, `NO_RESPONSE`, `NOT_RETAINED` and `WRITE_FAILED`. `path` is set only for `WRITTEN`. A write `OSError` comes back as `WRITE_FAILED`; it is never raised.
- **File name:** the leaf writes `<repo_root>/.plan-tool/parse-failures/<producer_slug>/<receipt_identity>.txt` and does not add a suffix or timestamp.
- **Identity ownership:** the leaf requires the producer to make `receipt_identity` unique per retained reply.
- **Verifying it:** read `plan_tool/model_response_sidecar.py` at HEAD. If it disagrees with this list, HEAD wins.

## Files (creates vs edits)

- **New files:** none.
- **Existing files (edits only):**
  - `plan_tool/create.py`:
    - delete `_dump_failed_response`
    - import `store_model_response_sidecar` and `ModelResponseSidecarOutcome` from `plan_tool.model_response_sidecar`
    - update the three call sites (`_note_discarded_repair`, the `steps is None` branch in `propose_steps_from_claude`, and the unparseable branch in the references proposer)
    - add the create-owned identity builder
  - `tests/test_create.py`: drop the `_dump_failed_response` import and rewrite `TestDumpFailedResponse`.

## Implementation

**Hard requirements**

- **Producer slug stays the plan slug.** The directory `.plan-tool/parse-failures/<slug>/` is unchanged, so a debugging pass looks in the same place.
- **Identity shape.** Build `receipt_identity` from phase, iteration, attempt and a microsecond UTC timestamp (`%Y%m%dT%H%M%S%fZ`, the form `plan_tool/detail.py:_log_parse_failure` uses). One way: `f"{phase}-iter{iteration}-attempt{attempt}-{ts}"`. The exact order is yours to choose. All four parts must be present.
- **Never replace an earlier file.** The old name used second-resolution timestamps, so two runs in the same second could collide. The microsecond timestamp plus attempt closes that. Do not reuse a fixed name per slug.
- **Same guard as before.** When `repo_root` or `slug` is `None` (the test-only callers without checkpoint context), do not call the leaf and treat the result as "no dump". Keep that guard at the call sites, since the leaf requires a real `repo_root` and `producer_slug`.
- **Path and disposition come from the result.** Read the path only when `outcome is ModelResponseSidecarOutcome.WRITTEN`. For any other outcome, show no "raw response saved" hint and emit no `parse_failure` row. This is what `dump is None` did before.
- **Diagnostic-only on failure.** `WRITE_FAILED` must not change the return value, exit code, retry count or `handle.fail` message other than dropping the hint. The leaf already catches `OSError`; do not add a second `try`/`except` around it.
- **`parse_failure` row unchanged.** Keep `phase`, `attempt`, `failure_path` (repo-relative string) and the `reason`/`iteration`/`detail`/`discarded` extras exactly as emitted today at all three sites.
- **Retire, don't wrap.** Do not keep `_dump_failed_response` as a forwarding function. `rg "_dump_failed_response" plan_tool tests` must return only the docstring mention in `plan_tool/crash.py` (see Deferred).

**Suggested approach**

- Add one small private function that builds the identity string from phase, iteration and attempt. Without it, three sites each format a timestamp. It builds a string and writes nothing, so it is not a wrapper around the dump.
- Take `attempt` from each site's own value: `_note_discarded_repair` and the references branch emit `attempt=2`; the steps branch has its `attempt` variable. Reuse the number the `parse_failure` row already carries.
- Keep the repo-relative path computation (`path.relative_to(repo_root)`) where it is today, now applied to `result.path`.
- Rejected alternative: keeping `_dump_failed_response` as a one-line adapter returning `Optional[Path]`. It would hide the `outcome`, `digest` and `response_bytes` that the next steps' receipts need.

**Shared-logic sweep**

- `plan_tool/detail.py:_log_parse_failure` already uses the leaf and its own identity. It is not touched here.
- `plan_tool/crash.py` only mentions `create._dump_failed_response` in its docstring. It is outside this step's file set; see Deferred.

## Tests

All in `tests/test_create.py`, class `TestDumpFailedResponse` (rewritten against `store_model_response_sidecar`, driven through the create-owned identity builder or a failing create path):

- `test_no_write_without_repo_root_or_slug` — with `slug=None`, no `.plan-tool/parse-failures` directory is created and the leaf is not called.
- `test_writes_raw_body_under_parse_failures_slug_dir` — written file content equals the raw response and its parent is `.plan-tool/parse-failures/<slug>/`.
- `test_file_name_follows_shared_receipt_identity_txt_shape` — the file name equals `<receipt_identity>.txt`, and the identity contains the phase, `iter<N>`, `attempt<N>` and a 20-character microsecond UTC timestamp. It guards against the leaf's naming and create's identity drifting apart.
- `test_two_failing_runs_for_same_slug_leave_two_files` — two failures for one slug with the same phase, iteration and attempt (clock not frozen) leave two files, and the earlier file's content is unchanged. This pins "a later run never replaces the file an earlier receipt names".
- `test_sidecar_write_failure_is_diagnostic_only` — with the leaf returning `WRITE_FAILED` (for example, a regular file where the slug directory must go), `propose_steps_from_claude` returns the same `None` as before, with no hint and no `parse_failure` row.
- `test_parse_failure_row_fields_unchanged_after_sidecar_migration` — the recorded row still carries `phase`, `attempt`, repo-relative `failure_path` and `reason`, and `failure_path` points at the file the leaf wrote.
- Existing create failure-path tests that assert the hint or row must stay green, with updated expectations only for the file name shape.

### Tests for this step

The rewritten and new cases above are the roster. Every one must be green before the step is finished, along with the existing `tests/test_create.py` failure-path cases. Verify the two new naming and collision tests by mutation: change the identity to omit the timestamp and watch `test_two_failing_runs_for_same_slug_leave_two_files` go red. Do not add tests beyond the behavior this step changes.

## Acceptance criteria

- `rg "def _dump_failed_response" plan_tool` returns nothing, and `rg "_dump_failed_response" plan_tool tests` returns only the `plan_tool/crash.py` docstring line.
- A failed `propose_steps` writes exactly one file named `<receipt_identity>.txt` under `.plan-tool/parse-failures/<slug>/`, and the `parse_failure` row's `failure_path` equals its repo-relative path.
- Two failing runs for the same slug, phase, iteration and attempt leave two files.
- When the sidecar write fails, the command's return value, exit code, retries and run-log events other than the `parse_failure` row are the same as for a successful write.
- The `parse_failure` event keeps its current field set at all three create sites.
- No raw response text appears in the run-log JSONL.
- `uv run pytest tests/test_create.py -q` and `uv run pytest tests/test_duplication.py -q` pass.

## References

- `DATA_CONTRACT.md` § `ModelFailureReceipt` — the receipt and disposition contract the later steps build on this step's result.
- `plan_tool/model_response_sidecar.py:store_model_response_sidecar` — the shared owner create now calls.
- `plan_tool/detail.py:_log_parse_failure` — the in-repo precedent for the microsecond identity and the `WRITTEN`-only path read.
- `plan_tool/roadmap.py:record_model_failure_receipt` — a migrated producer to follow.

## Applicable guardrails

- The plan's "## Scope guardrails": no raw response, prompt or validation prose goes into the run-log JSONL. This step only changes where the raw text is stored.
- The plan's "## Scope guardrails", `parse_failure` rule: the event and its fields stay as they are for create.
- The plan's "## Scope guardrails", no new store: use the existing `.plan-tool/parse-failures/` directory. Do not add a reader or cleanup.
- The plan's "## Scope guardrails", outcome rule: a failed or skipped sidecar write never replaces the command's real result, and no retry or exit-code change is allowed.
- The plan's "## Scope guardrails", vocabulary rule: do not add a fifth sidecar disposition or a new reason value.
- The plan's "## Out of scope": `propose_references` gets no new run-log sink here. It writes through the leaf and emits its row only where a `run_logger` already exists.

## Deferred

- Emitting the `model_failure_receipt` from create's call sites — later steps of this plan build on the sidecar result this step makes available.
- Editing the `plan_tool/crash.py` docstring that names `create._dump_failed_response` — outside this step's file set; update it when that file is next touched, or note it for the docs sweep.
- Installing a `create` run-log sink for developer-doc research — plan "## Out of scope" (`BACKLOG.md` #332).
- Consolidating the identity builders across `create.py`, `detail.py` and `roadmap.py` — each producer owns its own identity by the plan's placement rule; a merge belongs in the backlog.
- Sidecar reader, retention cleanup and the registered-plan directory collision — plan "## Out of scope".
