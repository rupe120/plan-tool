# Run and completeness

`run` gates and receipts, completeness next steps and verdicts, loop behavior, hints and maintenance fixes. Each section below is one change or route in this workstream, ordered by the date it was opened; new work in the workstream appends a section here instead of creating a file (`README.md` § "Naming").

| Section | Opened |
| --- | --- |
| [Completeness next-step verdict finish — review ledger and session handoff](#completeness-next-step-verdict-finish--review-ledger-and-session-handoff) | 2026-10-10 |
| [Completeness next steps from one blocking verdict — review ledger and session handoff](#completeness-next-steps-from-one-blocking-verdict--review-ledger-and-session-handoff) | 2026-10-10 |
| [`run` no-edits-applied block and failure receipts — review ledger](#run-no-edits-applied-block-and-failure-receipts--review-ledger) | 2026-10-13 |
| [Completeness apply retirement implementation](#completeness-apply-retirement-implementation) | 2026-11-04 |
| [Local-iteration backlog findings #539–#542 — review ledger and priority handoff](#local-iteration-backlog-findings-539542--review-ledger-and-priority-handoff) | 2026-11-17 |
| [Roadmap seed version-store citations — review ledger](#roadmap-seed-version-store-citations--review-ledger) | 2026-11-17 |
| [Audit sibling-plan created paths — review ledger](#audit-sibling-plan-created-paths--review-ledger) | 2026-11-17 |
| [Plans-relative source_seed resolution — review ledger](#plans-relative-source_seed-resolution--review-ledger) | 2026-11-18 |
| [Versioned-format examples — review ledger](#versioned-format-examples--review-ledger) | 2026-11-18 |
| [Annotate and lessons-consolidate Ctrl-C `run_end` — review ledger](#annotate-and-lessons-consolidate-ctrl-c-run_end--review-ledger) | 2026-12-20 |
| [Suggest-gates and completeness-audit Ctrl-C `run_end` — review ledger](#suggest-gates-and-completeness-audit-ctrl-c-run_end--review-ledger) | 2026-12-20 |
| [Gate-child zombie liveness — review ledger](#gate-child-zombie-liveness--review-ledger) | 2026-12-20 |
| [Gate `status_note` keeps the tail end — review ledger](#gate-status_note-keeps-the-tail-end--review-ledger) | 2026-12-20 |
| [Stale step references after a renumber — review ledger](#stale-step-references-after-a-renumber--review-ledger) | 2026-12-21 |
| [Split and merge intent bugs — review ledger](#split-and-merge-intent-bugs--review-ledger) | 2026-12-24 |
| [Apply-all on a refused finding — review ledger](#apply-all-on-a-refused-finding--review-ledger) | 2026-12-24 |
| [`reconcile-plan` refusal of implemented work — review ledger](#reconcile-plan-refusal-of-implemented-work--review-ledger) | 2026-12-24 |
| [Walk `applied` mark on a `reconcile-code` finding — review ledger](#walk-applied-mark-on-a-reconcile-code-finding--review-ledger) | 2026-12-24 |
| [Long prompts to `cursor` on stdin — review ledger](#long-prompts-to-cursor-on-stdin--review-ledger) | 2026-12-24 |
| [`agy` long prompts and size refusal — review ledger](#agy-long-prompts-and-size-refusal--review-ledger) | 2026-12-24 |

## Completeness next-step verdict finish — review ledger and session handoff

*Opened 2026-10-10.*

| Field | Value |
| --- | --- |
| Change | BACKLOG #480: every untrusted completeness verdict names the gaps the audit established and prescribes the action that changes the result — `transient` / `persistent` / `stale-revision` cause values with a stated precedence, an incomplete audit keeping its blocking ids in the verdict, and the seven residual reader seams |
| Plan | `docs/implementation-plans/archive/2-completeness-next-step-verdict-finish.md` (plan PR #74); seed archived under `plan-seeds/archive/` |
| Branch | `feat/completeness-next-step-verdict-finish` |
| Review range | `e8ca455fc..HEAD` |
| Reviewer | `/code-review high` in-session (forked), report-only |

### Settled decisions (hand to the next reviewer)

- The finalize gate's external contract is unchanged: `--json` `has_blocking_findings`, `--fail-on-findings`, exit codes. The gate pair `_conceptual_bar_from_audit_recs` still returns `(), True` for an incomplete audit; only the verdict receives the stage bar's ids, computed separately.
- Three cause values only: `transient`, `persistent`, `stale-revision`. Precedence (first match wins): stale revision, incomplete / unqualified, non-empty blocking set (trusted), transient stop, hand-apply stop, `persistent` catch-all.
- A budget-limited audit that stopped on `max_iterations` is `persistent` (hand triage, ids named, no stage), not `transient`. **Decided in the plan's Architecture precedence rule (2); do not re-open.** The review's finding 5 disputes this and is declined for that reason.
- A `stale-revision` verdict's conceptual ids may describe other text: they are advisory and are not counted as gaps to close; deterministic blockers still close and still count. A synthetic deterministic-arm finding is a failing check, reported beside the gap count and never inside it.
- Legacy-unknown coverage (`QualifiedAuditResult.coverage == "unknown-legacy"`) on a current revision is `stale-revision`; budget-limited / unconfirmed coverage stays `persistent`.

### Execution record

- Bare-plan audit (Gate 1): three rounds, 0/5 detailed; 4 → 4 → 3 findings; rounds 2–3 were a self-seeded majority, so the loop stopped (exit 2).
- Detail-grounded audit (Gate 2): three rounds, 5/5 detailed; 5 → 6 → 0, ending `advisory-only` with coverage confirmed.
- `run --all --commit`: step 1 green under the tool; steps 2 and 3 hand-recovered (a test of the step's own asserted the wrong rc; two tests passed an incomplete `qualified_result` dict); steps 4–5 green under the tool.
- `reconcile-code --all`: 0 findings on steps 1–4 (step 5 is non-code).
- Hand-recovery incident: a `sed -i` status-note cleanup did not apply on macOS and left the plan frontmatter unparsable; the next `run` refused it before doing any work. Fixed with a checked Python edit (`29123a207`). BACKLOG #463 already covers marking a hand-fixed step done through the tool.
- Mutation note: restoring the removed fresh-audit splice did not turn any test red, because the splice was unreachable (the checkpoint site passes no verdict; an unqualified result with a gate verdict never takes that branch). The step-3 tests pin the surrounding behavior, not the removal.

### Findings (round 1)

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | Legacy or unobserved coverage on a current revision is `persistent`, not `stale-revision`; the how-to and the removed #480 entry both list "legacy coverage" | **Fixed.** `_verdict_untrusted_cause` takes `coverage_status`; `unknown-legacy` coverage is `stale-revision`; unconfirmed coverage pinned as `persistent` |
| 2 | A `stale-revision` verdict's re-audit reason and console line count ids as "N blocking gap(s)" while `next_step_gaps` demotes them | **Fixed.** `BlockingVerdict.blocking_count` excludes ids under `stale-revision`; the console names an incomplete verdict as such instead of "0 gap(s)" or "verdict unavailable"; the test that pinned "1 blocking gap(s) open" beside "has since changed" was rewritten |
| 3 | A `transient` / `persistent` tail verdict whose artifacts later changed keeps its original wording | **Deferred, filed as BACKLOG #481.** Valid but narrow: the verdict carries no bit that says its artifacts moved, and "not current" also arises from an unqualified headline, so an unconditional rewrite would print a false "text has since changed" |
| 4 | `bare_plan` label dropped for non-absent verdicts in `_fresh_completeness_audit_follow_up` | **Fixed.** The follow-up names `(bare-plan audit)` for every verdict state; pinned by a test |
| 5 | An incomplete audit stopped on `max_iterations` is `persistent`, though a re-audit would continue | **Declined.** Settled in the plan's precedence rule (2) and pinned by tests; see Settled decisions |
| 6 | The wiring test asserts literal substrings of `inspect.getsource(finalize_completeness_run)` | **Declined.** The existing test already used this form before the change (it pinned a different literal); the property is covered by behavioral tests. Replacing the style is its own change |
| 7 | Finalize recomputes the stage bar over `audit_recs` on an incomplete audit | **Declined.** The shape step 2's detail settled ("only the verdict's copy of the ids changes"); the cost is one pass on the incomplete path. A helper that returns both would change the gate pair's contract |

### Findings (round 2)

Round 2 found that the branch had closed fewer than the seven seams it claimed: step 4's enumeration marked the grouped report "already on the verdict" and `reconcile-code --all` reported 0 findings, but a probe render showed the auto-apply routing and the double re-audit still present. Four seams were reproduced open at HEAD before any fix.

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | Grouped report sends a blocking correctness gap on a detailed plan to the auto-apply / reconcile-walk bullet and names the re-audit twice | **Fixed.** A conceptual-correctness gap is no longer "structural" (no apply verb targets it, #85); the structural bullet does not repeat the re-audit command the closing line names. Pinned by `test_blocking_correctness_gap_on_a_detailed_plan_is_not_auto_apply` |
| 2 | #480 deleted while four seams were unshipped | **Resolved by fixing the seams** (findings 1, 3 and the two below); the entry stays removed |
| 3 | Console `blocking N` counts synthetic arms; `blocking_count` has two meanings | **Fixed.** `blocking_count` counts real gaps; failing checks are named separately (`BlockingVerdict.blocking_arm_count`, `SYNTHETIC_ARM_ID_PREFIX`); a lone arm never reads as a cleared set. Pinned by mutation |
| — | `_authoring_guidance` re-scans the bundle (seam) | **Fixed.** The audit hands its bundle status back through `_bundle_status_sink`; the stage row reads it |
| — | Finalize passes both raw arms and the collected tuple (seam) | **Fixed.** Finalize passes only the collected tuple |
| 4 | `no_progress` is classified `transient` | **Declined.** BACKLOG #480 and the plan name it as transient by decision |
| 5 | A not-current `set` verdict is called stale when the result was missing or capture failed | **Folded into BACKLOG #481** (same helper, same missing bit) |
| 6 | `not-sampled` reads "text has since changed" | **Fixed.** One neutral reason, "no current audit evidence for this text", for stale, legacy and never-sampled |
| 7 | Status strings re-declared in a second module | **Fixed.** The stale set derives from `review_persistence`'s status vocabulary minus `current` |
| 8 | `audit.md` `incomplete` row contradicts the stale-revision row | **Fixed** |
| 9 | Over-long `_verdict_untrusted_cause` docstring | **Fixed** (pointer to the how-to) |

Mutation record: restoring the removed fresh-audit splice did not turn a step-3 test red because that splice was unreachable; the synthetic-arm test goes red when the arm predicate is disabled.

Convergence note: round 2 found new unshipped work rather than a new class at the same seam; only findings 4 to 7 were design disputes about this branch's own choices. One more review round was agreed; if it finds anything beyond nits, stop and file it rather than run a fourth.

### Findings (round 3 — the last agreed round)

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | `halted: …` stops read as `transient` | **Fixed.** Confirmed by calling the classifier. A halt is `persistent` (`HALTED_STOP_PREFIX`); cut-short budget stops (`time_budget_exceeded`, `marginal`, plan-quota) stay `transient` because a trusted cause on an unclean stop would offer a stage the finalize gate refuses. Pinned by `test_halted_stop_is_persistent_not_a_retry` |
| 2 | A synthetic arm is identified by an id prefix | **Fixed.** Marked by type (`DeterministicArmFinding`); a look-alike id stays a counted gap, asserted |
| 3 | The gate function's arm parameters became optional | **Fixed.** Omitting them is a `TypeError`, never "nothing blocks" |
| 4 | A rewritten not-current tail verdict keeps deterministic blockers computed on changed text | **Folded into BACKLOG #481** |
| 5 | Advisory line says "outside the blocking set" for stale-demoted ids | **Fixed.** Reads "not verified against the current text" (`NextStepGaps.demoted_stale`) |
| 6 | A private constant imported under an alias | **Fixed.** Public `STALE_REVISION_STATUSES` beside the vocabulary |
| 7 | The console prints enum names | **Fixed.** Plain reasons; a test asserts the enum names stay out |

Closure: three review rounds were run as agreed. Round 3 found one regression introduced by this branch (finding 1) and otherwise wording and structural-marking nits. Nothing was left unresolved except #481, which now carries findings 3 (round 1), 5 (round 2) and 4 (round 3) of the same helper.

### Findings (delta review of the round-3 fix commit)

A delta-only `/code-review high` of `82126b9f2` ran before the push, to honor the rule that every code change is reviewed.

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | Drift halts are not reproduced by a re-audit; classing all halts `persistent` was wrong | **Fixed, and the round-3 premise was wrong.** Verified: each run takes a fresh drift baseline (`iteration_session`). Drift halts are `transient`; parse, reverted-edit and unmatched-fence halts are `persistent`. Pinned by `test_halt_cause_follows_whether_a_reaudit_reproduces_it`, which goes red under mutation |
| 5 | Halt detection parsed the free-text stop reason | **Fixed.** The cause reads the outcome's `halt_reason`; drift reasons are the named `HALT_DRIFT_REASONS` |
| 2 | The omitted-arm guard covered 6 of 9 arms | **Fixed.** All nine raw arms. Six callers in two test files that relied on silent defaults now pass the arms explicitly (the first sweep covered one file; the second covered the tree) |
| 3 | No tests for the guard or the stale-demotion wording | **Fixed.** The guard test first passed for the wrong reason (a different `TypeError` from iterating the sentinel); it now matches the guard's message and goes red when the guard is disabled |
| 4 | `audit.md` did not describe the halt classification | **Fixed** |
| 6 | Dead import, orphaned comment | **Fixed** |
| 7 | Duplicated phrases, string-literal keys | **Partly fixed.** Phrase table keyed by the `UNTRUSTED_*` constants; the two advisory-scope literals stay duplicated (wording only) |
| 8 | Stale wording keyed on whether ids survived | **Fixed.** Keyed on the cause alone |

Process note: the two `# sweep` misses in this review loop (a one-file caller sweep, then a one-tree sweep) are the same defect class the repo's class-sweep rule names; enumerate callers across `tests/` before the first edit.

### Session handoff (2026-10-10)

Next: *(none)*. The items listed here shipped (checked 2026-12-24).

Process notes:

- Every code change gets `/code-review high` before push; this ledger is the single review doc for the branch — update it in place for later rounds.
- A claim that something is fixed is checked against the code before it is reported.
- Do not edit a plan's YAML with `sed -i` on macOS; use a checked scripted edit and validate the frontmatter before the next `run`.

## Completeness next steps from one blocking verdict — review ledger and session handoff

*Opened 2026-10-10.*

| Field | Value |
| --- | --- |
| Change | BACKLOG #479: every completeness next-step reader (report prose, console list and summary, grouped report) and the `detail` / `split` / `merge` parents derive what to close and the one next command from the finalize gate's blocking verdict, so no surface says "no plan-level gaps remain" or offers a stage while a gate-blocking gap is open |
| Plan | `docs/implementation-plans/archive/2-completeness-next-steps-blocking-set.md` (plan PR #70); seed archived under `plan-seeds/archive/` |
| Branch | `feat/completeness-next-steps-blocking-set`, merged as PR #71 (`1d6476e1a`) |
| Review range | `97ce3a261..23743e90e` |
| Checks run | Full suite `uv run pytest tests/ -q -n auto` after every fix batch; last: 14,330 passed, 67 skipped (`c1680dcde`); `reconcile-code --all`: 0 findings on steps 1–4 |
| Reviewer | `/code-review high` in-session (forked), report-only, four passes |
| Disposition | pass 1: 10 fixed; pass 2: 10 fixed by the centralization (`14499ac46`); pass 3: 3 design gaps fixed by amendment (`a9be29987`, `c1680dcde`) + 7 fixed; pass 4: 10 tracked as BACKLOG #480. Closed **non-converging by agreement**: each pass found a new class at the reader/verdict seam, so pass 4 was filed instead of a fifth pass |

### Settled decisions (hand to the #480 reviewer)

- The finalize gate's external contract is unchanged: `--json` `has_blocking_findings`, `--fail-on-findings`, exit codes. The gate's deterministic arms are collected once (`_blocking_deterministic_findings`) and read by both the gate's bool and the verdict.
- `BlockingVerdict` has three states (`set`, `incomplete`, `absent`). Only a completed empty `set` offers a stage. `incomplete` keeps every blocking id the audit established (amended 2026-10-10 after pass 3; before that it closed nothing by id and hid HIGH gaps as advisory). `absent` is the default for a caller that passes no verdict.
- Trust follows the gate (amended after pass 3): a non-empty set names its gaps whatever the stop, hand-apply included; an empty set offers a stage only when finalize is clean. `awaiting-human-action` with an empty set is untrusted (`persistent`) — accepted by the session as amendment 3's intent; a one-line change if the narrower reading is wanted.
- A `persistent` untrusted cause prescribes hand triage of the saved report, edit, commit, then re-audit the changed snapshot; a `transient` cause keeps the plain `--iterate` re-audit. (Pass 4 found `transient` unreachable — see #480.)
- Two shared functions decide everything: `next_step_gaps` (close vs advisory, from the verdict alone) and `next_stage_command` (the one next command; re-audit carries `--grade jira` at jira grade, `--iterate` at run grade). Readers and parents only format their output.
- The `detail` / `split` / `merge` parents offer a stage only for a completed empty set whose tail result still matches the current files; a bare bundle names `detail`.
- The absent default landed in two phases (step 1 kept legacy output for an unset verdict; step 2 flipped it once callers were wired) so each `run` step stayed green under the full-suite gate (resequenced `bce3a1319` after the first run failed six step-2 tests).

### Execution record

- Bare-plan audit (Gate 1): four rounds, 0/5 detailed, coverage confirmed each round, completeness apply withheld; 5 → 6 → 3 → 3 unique findings. Round 3 caught a false seed claim (the conceptual blocking ids include no deterministic findings); round 4 described only prior edits.
- Detail-grounded audit (Gate 2): three rounds, 5/5 detailed; round 1 `no-qualified-current-evidence`, rounds 2–3 confirmed; 4 → 3 → 2; last round applied without re-audit (low-yield).
- `run --all --commit`: steps 1, 3, 5 green under the tool. Step 2 hand-recovered per `DIRECTIVES.md`: 5 failures from a step-1 defect (`suggested_next_steps`' own fallback called `next_stage_command` without the verdict) plus a stray `# ` description prefix; fixed in `843f441d0`, suite green, status flipped in `8fadcca88`. Step 4 hand-recovered: one table row asserted the word "No gaps" absent while the correct absent-verdict text contains it; assertion narrowed to keys in `f151e42e8`, status flipped in `3b63f8069`.
- `reconcile-code` missed the jira-grade re-audit lacking `--grade jira`; fixed by hand in `50e08225d` (47 sibling tests pinned the grade-less form and were moved to prefix checks; the exact form is pinned once).

### Findings (one line each)

Pass 1:
- Readers disagree on an advisory-only clear verdict — fixed `da40b889b`
- Console summary counts advisory correctness as "fix these first" — fixed `da40b889b`
- Parents offer `run` next to an unqualified tail — fixed `0dfab4669` (verdict untrusted on unqualified result)
- Unqualified early return drops the jira grade — fixed `da40b889b`
- Incomplete deterministic blockers unreachable behind the unqualified return — fixed `da40b889b`
- Verdict ignores the stop reason — fixed `0dfab4669`
- Duplicate re-audit rows — fixed `14499ac46`
- Two "Close N" counts in prose — fixed `da40b889b`
- Deterministic collection computed twice — fixed `0dfab4669`
- Grouped report duck-types the verdict — fixed `da40b889b`

Pass 2 (all fixed by centralizing in `14499ac46`): stale-tail parents offer `run`; `awaiting-human-action` reads clear; disagreeing re-audit rows; console omits the stage beside another row; run-grade re-audit lacks `--iterate`; parents hard-code `run`/`jira`; double "Close N" counts; "close … re-audit" next to "advisory"; incomplete with nothing listed says "close"; wrapper and repeated imports.

Pass 3:
- Incomplete verdict hides HIGH gaps as advisory — fixed `c1680dcde` (design amendment 1)
- Hand-apply exemption offers a stage on an empty recomputed set — fixed `c1680dcde` (amendment 2)
- Persistent untrusted cause loops on re-audit — fixed `c1680dcde` (amendment 3)
- "Advisory" wording after required steps; deterministic blockers listed twice; jira double bullet; authoring re-audit lacks `--iterate`; contradictory bare-plan "informational" wording; after-the-fact re-audit dedupe; parents re-hash the bundle — fixed `c1680dcde`

Pass 4 (all `tracked #480`):
- `transient` cause unreachable: the classifier marks every cut-short stop `awaiting-human-action`
- Budget-limited audit carries no ids (`_conceptual_bar_from_audit_recs` returns `()` when incomplete), so HIGH gaps read advisory
- Stale-revision `no-qualified-current-evidence` labelled persistent ("unchanged text reproduces this")
- Grouped report routes blocking correctness on a detailed plan to the auto-apply bullet
- Prose can name the re-audit twice
- `docs/how-to/pipeline/audit.md` cites the deleted `_actionable_conceptual_gaps`
- `_authoring_guidance` re-derives the stage from a second bundle scan
- Console `blocking N` counts synthetic arms; says "verdict unavailable" for `incomplete`
- Dead deterministic splice in the fresh-audit early return
- Finalize passes both the raw arms and the collected tuple

### Session handoff (2026-10-10)

Shipped this session besides #479:

| PR | What |
| --- | --- |
| #61 | Filed #473 and two Integration seed bugs |
| #62 | Landed prompt-budget review passes 5–7 that #60 missed; corrected #472; removed #470 |
| #63, #65 | Filed and fixed the test git-environment leak (conftest scrub at import) |
| #64 | Filed Integration audit gaps (#474, four bugs) and tracking gaps (#475–#478) |
| #66 | Roadmap seeds require a sourced `## Risks`; refusal names its remedy |
| #67 | `roadmap --apply` skips published seeds; stale published drafts warn |
| #68 | Post-merge review fixes for #65 and #66 |
| #69 | Parked the direct "no plan-level gaps" fix; filed #479 and its seed |
| #72 | TRACKING.md recipe runs the bare-plan audit before `detail` (#475) |

Next: *(none)*. #480, #474 and the listed bugs shipped (checked 2026-12-24).

Decisions waiting on the owner:

- Whether roadmap seed drafts must carry `## Risks` — **decided 2026-10-10: they must.** The gate (`missing-draft-seed-risks`, presence only) shipped with `fix/roadmap-seed-risks-required`; the `BUG_BACKLOG.md` entry is removed. Existing drafts without `Risks` classify `malformed` until refreshed or hand-edited and accepted.
- Whether TRACKING.md phase 2's "skip the detail-grounded audit when the source was already canonical" clause still stands.

Process notes for the next session:

- Every code change gets `/code-review high` before push (three code PRs went out unreviewed until the owner flagged it; #68 reviewed #65 and #66 after merge).
- Long commands run in the background; full-suite runs were twice started in the foreground this session.
- A claim that something is fixed is checked against the code before it is reported (a pass-1 "dedupe landed" claim was false).

## `run` no-edits-applied block and failure receipts — review ledger

*Opened 2026-10-13.*

| Field | Value |
| --- | --- |
| Change | A mutating `run` step whose declared files all stayed unchanged is not advanced and reports "no edits applied"; every failed mutating step stores its final reply in a sidecar and logs a `model_failure_receipt` |
| Branch | `feat/456-no-edits-applied` |
| Reviewer | `/code-review high`, headless, report-only |

### Settled decisions

- The block applies whether or not test enforcement is on (owner decision, 2026-10-13).
- A step that declares no files is exempt: with no declared set there is nothing to compare.
- The run log carries no reply text; the reply lives in the sidecar and the receipt carries its digest and path.

### Findings (round 1)

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | The "no edits applied" message advertises `--accept`, which refuses when the plan has no `test_command` and the step has no `gate`; a docs-only step with no gate has no way forward (medium, CONFIRMED) | **Fixed.** The failure names `--accept` only when a `test_command` or `gate` exists; otherwise it says what closes the step. Mirrored in run.md and RUNBOOK; mutation-checked | |
| 2 | A non-file `files:` entry stamps as `(mtime, size, None)`, so work inside it reads as "no edits applied", now a hard failure (low, PLAUSIBLE) | **Fixed, fail-open.** `PLAN_FORMAT.md` defines `files:` as existing files, but the parser does not enforce it; an entry with no content digest now counts as modified; mutation-checked |
| 3 | The sidecar identity hard-codes `attempt1`, so a second failure of one step under one logger would overwrite the first sidecar (low, PLAUSIBLE) | **Fixed.** The identity carries `time.time_ns()`. Not reachable today (`run --all` halts on the first failure), so this is cheap hardening, not a live defect; mutation-checked |
| 4 | Only the `no-edits-applied` receipt is tested; the other four reasons `DATA_CONTRACT.md` lists have no test (low, CONFIRMED) | **Fixed.** One parametrized test over `invoke`, `test-authoring-gate`, `test-gate`, `gate`; each emit site mutation-checked |

Checked, no finding: block ordering, plan write-back, content-hash comparison, receipt contents.

### Findings (round 2)

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | The comparison included mtime, so an identical-bytes rewrite read as modified and the step advanced; the "content-compared" docs overstated it (medium, CONFIRMED) | **Fixed.** Size and digest decide; mtime is ignored. Mutation-checked |
| 2 | A path missing before and after counts as unchanged, so a step whose entries never resolve (a glob) is blocked (medium, PLAUSIBLE) | **Declined, carve-out asserted.** A `creates:` path nothing wrote is the exact case this change exists to catch; the block needs *every* declared entry unchanged, so a step with any real edit advances. `PLAN_FORMAT.md` defines `files:` as existing files, not globs. A test pins it; mutation-checked |
| 3 | `GATES.md`, `run.md` (advisory list) and `common-workflows.md` still called the check a warning (low, CONFIRMED) | **Fixed.** All three swept |
| 4 | The IPPT-16 seed and `BUG_BACKLOG.md` stub still scope the gate to `non-code` steps only (low, PLAUSIBLE) | **Fixed by owner decision, 2026-10-13.** This change ships the gate for every step type, which the IPPT-16 seed listed as out of scope. The seed is deleted (git keeps it), the `BUG_BACKLOG.md` promotion stub is removed, and the arc ledger row is marked superseded. The Jira ticket itself is the owner's to close or re-scope |
| 5 | `DATA_CONTRACT.md` said "every failed mutating step" but exception and no-logger paths emit nothing (low, PLAUSIBLE) | **Fixed.** The contract names the covered paths and the uncovered ones |
| 6 | `_record_step_failure_receipt` repeats the sidecar-then-receipt sequence in `roadmap.py` (low, CONFIRMED) | **Declined.** Not an exact duplicate (`tests/test_duplication.py` is green); the shared helper lives in `roadmap.py`, above `launcher.py` in the layering, so calling it would add an upward edge. A consolidation would be its own change with an AST-checked entry |
| 7 | `read_bytes()` loaded each declared file twice per step (low, PLAUSIBLE) | **Fixed.** Chunked `hashlib.file_digest`, and no second hash when the size already differs |

### Findings (round 3)

Zero findings. Checked and clean: every `_files_unchanged_since` branch, non-mutating modes unreachable by the block, write-back contract, receipt emission on a failed sidecar write, empty reply, invoke-failure reply source.

| # | Observation (below threshold) | Disposition |
| --- | --- | --- |
| 1 | A re-run after a failed gate, where the files already hold the fix, is blocked as "no edits applied" | **Documented, not reversed.** The block applies to every step (owner decision, 2026-10-13); the failure names `--accept` as the route, and RUNBOOK says so |
| 2 | A named pipe declared as a file would block on open for hashing | **Not reachable.** `PLAN_FORMAT.md` defines `files:` as existing regular files |

### Findings (round 4, tests-and-docs lens)

No code-level defect in `launcher.py`. Ten tests-and-docs findings, all applied after sweeping the class by vocabulary (the warning wording, the roadmap-only receipt description, the shipped item's identifiers) rather than only the cited lines.

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | `README.md` still said a no-files-modified step only warns (medium, CONFIRMED) | **Fixed.** Rewritten to match `GATES.md` |
| 2 | The no-edits hint omitted that `--accept` needs the hand fix committed first (medium, CONFIRMED) | **Fixed.** Message, `run.md`, and RUNBOOK say commit first |
| 3 | RUNBOOK sent the operator to update `files:`, which re-trips the same block, and named the wrong gate (medium, PLAUSIBLE) | **Fixed.** Says a re-run that edits nothing is blocked again, then commit and `--accept` |
| 4 | `run.md`'s accept section blamed the test-authoring gate for the re-run block (low, CONFIRMED) | **Fixed.** Names the no-edits block first |
| 5 | `README.md` and `OPERATIONS.md` called `model_failure_receipt` roadmap-only (medium, CONFIRMED) | **Fixed.** Both list the `run` reasons and sidecar location |
| 6 | Post-flight tests asserted the absence of a string no code emits; no test distinguished `final_text` from the raw stream (medium, PLAUSIBLE) | **Fixed.** Positive assertions on exit and `done`; a new test pins `final_text`; mutation-checked |
| 7 | The run-gates arc and the Integration arc still listed #456 as pending (low, CONFIRMED) | **Fixed.** Arc header, details, and ordering updated; the Integration row points at the shipped outcome |
| 8 | The sidecar directory was keyed by file stem while the contract said slug (low, PLAUSIBLE) | **Fixed.** Keyed by the run log's own slug, as documented |
| 9 | The unfiltered-reply caveat disappeared with the deleted entry (medium, PLAUSIBLE) | **Fixed.** Carried into `DATA_CONTRACT.md` |
| 10 | `_FileStamp` carried an mtime nothing read (low, cleanup) | **Fixed.** Stamp is `(size, sha256)` |

### Findings (round 5)

Zero correctness findings in `launcher.py`. The round 4 fixes were re-verified by grep (no remaining statement that the check warns, no roadmap-only receipt description, no pending reference to the shipped item or the retired seed, and the `--accept` claims match the code). Three low docs findings:

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | `RUNBOOK.md:812` and `:950` link to `docs/RUN_FLOW.md`, which does not exist (low, CONFIRMED) | **Declined, out of scope.** The dangling link predates this branch; the repoint to `docs/how-to/pipeline/run.md` is unrelated to the change. Left for a separate docs fix |
| 2 | #87's open question still read as if a no-edit retry reaches the test-authoring gate (low, PLAUSIBLE) | **Fixed.** A dated line narrows the question to steps that declare no files |
| 3 | The `producer_slug` collision entry omitted the new `_run/<slug>` producer (low, PLAUSIBLE) | **Fixed.** `launcher.py:_record_step_failure_receipt` added to the entry's Files list |

### Findings (round 6)

Zero findings. Interactions checked clean: `--all` sweeps and halts, single-step `--commit` (gated on `done`), plan status and `status_note` write-back, `--accept` against the note the block writes, every non-`run` caller of `run_step`, `bench.py`'s caller (a no-edit run now reads as a failure, the correct direction), the lessons log, receipt emission once per failure.

| # | Observation (below threshold) | Disposition |
| --- | --- | --- |
| 1 | A sweep halt's lesson text reads "run failed (exit code 1)", as for every gate refusal | **Not changed.** Matches the sibling gates; the specific reason is in the `status_note` and receipt |
| 2 | An untracked sidecar could make `--accept` refuse a dirty tree in a repo that does not ignore `.plan-tool/parse-failures/` | **Not a new defect.** The path is in this repo's `.gitignore` and the README's documented ignore list, and `detail` already writes there |

### Convergence status

**Converged after 6 rounds** under the project's low-yield rule: round 5 added only low findings (two applied, one declined as pre-existing) and round 6 was clean. Rounds 1, 2 and 4 carried the material findings (a message advertising an unusable route, an mtime comparison that missed identical rewrites, stale wording across eleven docs, a missing pin on `final_text`); every one is fixed and mutation-checked. Round 3 was clean in between.

Open outside this change: the IPPT-16 Jira ticket still describes work that has shipped; `RUNBOOK.md` links to a `docs/RUN_FLOW.md` that no longer exists.

## Completeness apply retirement implementation

*Opened 2026-11-04.*

All six steps are shipped on `origin/main` at `cf303fe29`. Plan PR #162,
implementation PR #163, and plan-status PR #164 are verified merged on
2026-11-04; the code and plan snapshots match their fetched remote paths.
This closed review ledger retains implementation and validation provenance.
Independent completed fixes retain their dispositions in the
maintenance review ledger (retired 2026-11-13; its tracked items live in `BUG_BACKLOG.md`);
remaining work belongs to `BACKLOG.md` and `BUG_BACKLOG.md`.

### Delivered scope

The CLI rejects `completeness-apply`, `direct-run`, and `direct-jira`. Their
exclusive handlers, serial/parallel apply machinery, direct pipelines, generated
references, help, and capability entries are removed. Live guidance directs
conceptual findings to judged edits. Create/detail deterministic repair,
generic review/reconcile authority, benchmark fixtures, persisted schemas,
legacy readers, blocking policy, and exit codes retain their contracts.

BACKLOG #376 and removed-command-only requests are removed; mixed requests keep
surviving work. #519 owns the unreachable structural opt-in disposition. PR #286
shipped the stale-lesson cleanup (#520) on 2026-11-20. A machine comparison with `origin/main` confirms
the complete #369 block is byte-for-byte unchanged. The changelog fragment
`changelog.d/completeness-apply-retirement.md` marks the CLI removal as breaking
and gives the replacement workflow.

### Pre-execution audit provenance

Historical evidence, 2026-11-04. The archived bundle is
`docs/implementation-plans/archive/plan-details/completeness-apply-retirement/`.
`reconcile-plan --all --no-walk -y` saved `reports/20261104-130427.json`; its
semantic review found obsolete step-5 paths, wrong #367 ownership, and removed
Jira-grade wording. Its already-built suggestions were token matches
contradicted by that review, so no step status changes follow. The correction
also aligned seed, backlog, and documentation paths and added Cursor guidance
and the glossary. The bounded correction keeps retirement from widening into
unrelated application authority: generic application and deterministic repair
authority stay, and #369's scope stays independent. The seed remains archived
and inert, not a competing scope owner.

Both audit gates use `completeness-audit completeness-apply-retirement
--iterate --commit --audit-passes 1 -y` with backend Codex, model `gpt-6.1-sol`,
and closed stdin.

- Bare report `reports/20261104-130709-completeness.md`: 0/6 details, zero
  conceptual findings, confirmed coverage, current revision, fresh conceptual
  call. The sole heuristic `plan-claim-vs-delivery-caca4275` names deliberately
  preserved `apply_finding` and does not justify plan expansion.
- One-shot `detail --commit -y` authored all six details; its tail saved
  `reports/20261104-132734-completeness.md` with zero findings.
- Detail-grounded gate (adds `--reuse-audit`) saved
  `reports/20261104-140106-completeness.md`: 6/6 details, zero open findings,
  confirmed coverage, current revision, explicit conceptual-call reuse,
  advisory-only. No conceptual correction loop ran, so no three-snapshot
  trajectory applies.

These records certify the authored bundle, not implementation delivery. Do not
rerun pre-execution plan-mutating audits on executed work.

### Execution and recovery

Commands use `uv run plan-tool --backend codex --model gpt-6.1-sol` with closed
stdin and `-y`. `run completeness-apply-retirement --all --commit` advanced
steps 1 and 2 through green full-suite gates, then stopped step 3 at its test
gate. The implementation subprocess committed at `b25c6f5dc`; eight tests in
`tests/test_review_walk.py::TestCliCompletenessApplySubcommand` still invoked the
removed command or monkeypatched its deleted walk seam (focused reproduction
confirmed all eight). The class and its two exclusively used fixtures are
removed at `1d3aa6401`; shared walk coverage remains. Full suite: 14,705 passed,
67 skipped. `run completeness-apply-retirement --step 3 --accept --commit` reran
acceptance and advanced the step without a backend call; the resumed
`run --all --commit` finished steps 4-6 with green full-suite gates. No status
was edited by hand.

### Reconciliation and code review

Both sweeps used `uv run plan-tool --backend codex --model gpt-6.1-sol
reconcile-code completeness-apply-retirement --all --no-walk -y < /dev/null`,
covering the three code steps and skipping the three explicit non-code steps.
Reports are retained under the plan's `reports/` directory.

| Evidence | Result and disposition |
| --- | --- |
| `20261104-144231-run-reconcile.json`, step 1 | One nit: stale command/automatic-conceptual-repair explanations, confirmed by identifier and vocabulary searches across report, tail, split, merge, and invoker docstrings. Fixed `bf5ead546` (documentation class only, no runtime change). |
| `20261104-144415-run-reconcile.json` (step 2), `20261104-144608-run-reconcile.json` (step 3) | Zero findings. |
| Confirmation reports `20261104-144955`, `20261104-145334`, `20261104-145531` | Zero findings across all three code steps after the correction. |
| `codex review -c 'model="gpt-6.1-sol"' --base origin/main`, head `bf5ead546` | No actionable regressions across correctness, completeness, command wiring, surviving audit paths and compatibility; 1,337 focused tests reported passing. Conclusion: "No actionable regressions were identified in the command retirements or remaining audit paths." Transcript `.tmp/completeness-apply-retirement.review-1.log` (transient). |

### Final validation

- `uv run pytest tests/ -q -n auto` passes independently: 14,705 passed, 67
  skipped in 61.74 seconds (`.tmp/completeness-apply-retirement.isolated-tests.log`).
- A concurrent validation attempt recorded two worker crashes in unchanged
  data-contract path-reference tests, and the reviewer recorded a
  filesystem-traversal timeout. Neither is an established regression; the
  standalone green rerun is the evidence, and no timeout, worker-policy or
  data-contract change follows.
- `git diff --check` passes; the #369 exact comparison passes. No
  post-execution plan-mutating reconciliation or design audit runs.

### Publication

[Implementation PR #163](https://bitbucket.org/protagona/plan-tool/pull-requests/163)
and [plan-status PR #164](https://bitbucket.org/protagona/plan-tool/pull-requests/164)
are verified merged, in that order. `git fetch origin main` resolves to
`cf303fe29`; path-scoped diffs against `BACKLOG-376-code` and `BACKLOG-376-plan`
are empty. The item has no promoted Jira key; BACKLOG #376 is the source record.
No publication is pending.

Claude review uses the `claude-personal` alias; the ordinary CLI's expired login
prevented two review starts, which establish no review evidence. The five
completed rounds below establish the convergence result.

### Review ledger

Reviewer provenance: `/code-review` at `high`, report-only, local-diff form,
`claude-personal` (pass 1 by the driving session). Reviewers made no edits and
none claimed a clean sweep beyond the coverage they state.

#### Pass 1 (2026-11-04, `a5ac60bca71e9609ffe624322cfb4cb3839ad3f2`, 73 files)

The reviewer ran `uv run pytest tests/ -q -n auto -m "not integration"` (13841
passed, 66 skipped; integration not run). Its pyflakes claims were re-checked by
`uvx pyflakes` and grep; its line numbers were off, so cited lines are verified
ones. No correctness bugs and no regressions to create/detail repair,
review/reconcile routes, persisted schemas, legacy readers, blocking policy or
exit codes; seven low/nit findings, all dead code or stale prose.

1. Nit, unused imports left by the deletions (`DetailFormatError`, `GRANULARITY_SPLIT_SOURCE`, `UnsupportedPlanFormatVersionError`, `success` in `plan_tool/cli/completeness_phases.py`; `warn` in `completeness_cmd.py`). Disposition: fixed `3a200d72b` (five imports removed; function-local imports and the documented re-exports `_finding_progress_label`/`_fmt_finding_counts` at `completeness_cmd.py:55-56`, identical on `origin/main`, stay).
2. Nit, stale "direct pipelines" comment at `plan_tool/create.py:10571`. Disposition: fixed `3a200d72b` (names the surviving `cli/authoring.py` consumer; `iteration_stage_failure` call sites unchanged).
3. Nit, stale apply-walk rationale on `open_findings` in `completeness_phases.py` (~3876-3884) for a value always `[]`. Disposition: fixed `3a200d72b` (one-line note; report input and runtime behavior unchanged).
4. Low/nit, apply-walk wording in `convergence_diagnosis.py` (~1544). Disposition: fixed `3a200d72b`; the cited text is in `_open_medium_plus`, not `_latest_blocking_findings`, and now describes legacy sidecar annotations. `test_saved_apply_annotations_keep_their_history_meaning` pins the preserved behavior.
- A1, medium `granularity-split` replay persisted with no consumer (`mixed_split_recs`, `split_escalation_target`, `halt_on_applied`, `guard_saved_directive`, `extra_apply_sources` in `completeness_phases.py` ~3896-3911). Disposition: tracked #519, the unreachable structural opt-in; its "replayable" comment wording is updated there, not here.
- A2, CLAUDE.md rule edits require `architect`-tier review. Disposition: pending (process requirement, kept open): route CLAUDE changes to Architect review in the code PR; no session approval or merge is authorized.
- A3, `docs/evidence/public-release-final-selection-verification-20261021.json` (and the distribution-verification JSON) list now-deleted files (`docs/cli/completeness-apply.md`, `docs/cli/direct-run.md`, `docs/how-to/pipeline/direct-pipeline.md`). Disposition: declined; dated historical evidence stays unchanged under the plan's no-migration boundary and no active consumer exists.

Application: defect class is deletion leftovers (unused dependencies and explanations describing retired consumers as live); identifier and vocabulary searches covered the five imports, `stage_failure`, `open_findings`, direct pipelines, fruitless iteration, apply walks and applied/declined annotations. All sites corrected at `3a200d72b`. Full suite 14,705 passed, 67 skipped (`.tmp/completeness-apply-retirement.pass-1-fixes-tests.log`); no runtime predicate, annotation handling or schema changed.

#### Pass 2 (2026-11-04, `e6e1f32af`)

Eight findings, none above low/medium; no functional regression, exit-code, schema or legacy-reader break.

- F1, low, bare-plan audit output said "apply is withheld until a detail bundle exists" (`completeness_phases.py:3720`; `completeness_report.py:855`, ~2146, ~2300). Disposition: fixed `139283de5` (output distinguishes plan-level edits now from detail-only remedies later; stage predicates and exit codes unchanged; three tests pinning old prose updated, and restoring the pre-fix report and grouped renderer makes both targeted assertions fail, `.tmp/completeness-apply-retirement.pass-2-mutation.log`).
- F2, low, `docs/how-to/pipeline/audit.md:710, 822, 825` cited deleted `cmd_completeness_apply()`, `completeness_apply_parallel.py`/`run_parallel_apply` and a module-map row. Disposition: fixed `139283de5` (references and row removed; data-contract reader contract kept).
- F3, medium if consumed, `.claude/skills/plan-tool/DIRECTIVES.md` and `SKILL.md` (tracked copies, 13 and 3 matches) still documented the retired commands. Disposition: fixed `139283de5`; `cli/skill_cmd.py:cmd_install_skill` shows the canonical owners are `integrations/claude/SKILL.md` and `integrations/shared/DIRECTIVES.md`, and the copies were refreshed from them (bytes match).
- F4, low, `mixed_split_recs` persisted "for saved readers" with a "replayable" comment (`completeness_phases.py:3881`). Disposition: tracked #519 (see A1).
- F5, low, unreachable `granularity-split` dispatch comments in `cli/review_actions.py`. Disposition: refuted; no `completeness-apply` or deleted-lane comment remains there and the comments describe preserved dispatch semantics. Route disposition stays #519.
- F6, nit, `_APPLY_AS_FINDING_SOURCES` comment (`review_walk.py:~290`) dropped why `plan-correctness` is excluded. Disposition: declined; the detail-gate command it would cite is retired. The comment correctly requires caller opt-in, and existing dispatch tests pin the exclusion and the explicit-opt-in carve-out.
- F7, nit, `suggested_next_step_commands` comment (`completeness_report.py:~1409`) said BLOCKED findings need a manual edit because "`apply` can't add or restructure steps". Disposition: fixed `139283de5` (BLOCKED command descriptions also drop the retired rationale; `by_source` is live in detail-coverage guidance and stays).
- G1, governance, `CLAUDE.md` changed (22 additions, 42 deletions). Disposition: pending (same item as A2).

Application: defect class is live guidance naming removed application authority; searches covered retired commands/modules/handler, `CORRECTNESS_INTRO_BARE`, `by_source`, tracked `.claude` copies, and "apply withheld/verb/walk" across production, integrations, local skills and live audit docs. Post-fix no retired reference remains in production, integrations, `.claude` or the live audit guide. Full suite 14,705 passed, 67 skipped (`.tmp/completeness-apply-retirement.pass-2-tests.log`); generic reconcile/data-contract walks, #519's route and historical evidence excluded.

#### Pass 3 (2026-11-04, `7d0d7c0ce`, 76 files)

Three low/nit findings; no functional regression. The reviewer read this ledger first and repeated no earlier disposition.

- H1, low, dead opt-in hook `_create_result_sink` in `cmd_create` (`plan_tool/cli/authoring.py:959-966`) whose only setters (`direct_cmd.py:331`, `:527`) are gone; `TestCmdCreateResultSink` (`tests/test_create.py:13508`) and `tests/cli/test_authoring_cmds.py:1165` still pinned it. Disposition: fixed `2c4a3f518` (block and four command-hook tests removed; no-sink test retargeted to ordinary create with its backend assertions kept).
- H2, low, removed test `TestCarriedFindingsWiring::test_high_impact_advisory_audit_finding_is_reported_but_not_in_completeness_open_set` covered surviving #85 behavior (no conceptual finding reaches `apply_finding`, both axes persist unapplied to the `-completeness.json` sidecar, `impact="high"` survives). Disposition: fixed `8aa3a5319` (restored as `TestConceptualAuditReportPersistence::test_iterate_keeps_conceptual_axes_unapplied_and_preserves_high_impact`; removing conceptual-completeness persistence makes it fail, `.tmp/completeness-apply-retirement.pass-3-mutation.log`).
- H3, nit, test names/docstrings in `tests/test_review_walk.py`, `tests/test_review.py:9096`, `tests/test_launcher.py:4935` describing a live `completeness-apply` walker or lane. Disposition: fixed `e261e7356` (wording only, assertions unchanged; structural-route commentary stays #519's).
- Out of scope: #519 comment rewording (`review_walk.py:367`, `test_review_walk.py:4029`); #369 and #520 untouched; launcher restoration-safety plumbing (`launcher.py:~3152`) may now serve only `detail --jobs` and the review walk, untraced, backlog only if the owner wants it recorded; pre-existing pyflakes warnings (`completeness_report.py:58`, `authoring.py:32`) identical on `origin/main`. Advisory `DATA_CONTRACT.md` blank lines: declined as non-actionable at this pass (normalized after pass 5).

Application: invariant is that removing dedicated command authority leaves no exclusive handoff hook while keeping regression coverage of surviving audit behavior; no result-sink symbol remains. Full suite 14,702 passed, 67 skipped (`.tmp/completeness-apply-retirement.pass-3-tests.log`); four exclusive hook tests retired and one regression restored account for the three-test reduction.

#### Pass 4 (2026-11-04, `aad6f78d2`, 81 files)

No material defects or functional regressions; one nit.

- J1, nit, unused `import argparse` at `tests/test_create.py:9`, left by pass 3's removal of `TestCmdCreateResultSink` (same class as pass 1 finding 1; `uvx pyflakes` confirms). Disposition: fixed `9236fea4e` (sole import removed after verifying no other reference). Full suite 14,702 passed, 67 skipped (`.tmp/completeness-apply-retirement.pass-4-tests.log`).
- Advisory, none actioned: #519 and #369 fences hold; `experiments/minimize-claude/LESSONS.md:367` is #520 territory; `docs/history/backlog-decisions.md:363` is dated history; `MISSION.md:36` and `docs/ARCHITECTURE.md:205` read as generic or historical and were untraced; over-long comment lines from rewording are style only; G1 stays pending.

#### Pass 5 (2026-11-04, merge-base `465e493fc` to `d7f33ecbb`, 30 commits, 81 files)

**No actionable findings; verdict Approve.** Coverage limits: the roughly 6,000-line `tests/cli/test_completeness_cmd.py` rewrite and the deleted modules were not read line by line; the rest of the diff was read, searched by identifier and vocabulary, and checked with ruff `F` against `origin/main` (no new unused or undefined names).

- Suggestion 1, `BACKLOG.md` #256 still named the retired verb in its render target and acceptance criterion (g). Disposition: fixed (documentation-only follow-through: #256 now names the surviving finding anchors, saved readers and `apply_finding` caller context, with no new application authority or scope).
- Suggestion 2, blank lines left in `DATA_CONTRACT.md` (~1766-1785) after the parallel-replay paragraphs and a missing blank line before `#### Escalate-to-split outcome`. Disposition: fixed (spacing normalized).
- Out of scope for this pass: the project lesson store carried retired parallel-apply examples, which #520 tracked. The live `_correctness_apply` gated bare-plan wording and kept its name. The pass declined launcher restoration-safety consolidation pending verified evidence.
- Verified clean: retired-surface searches over `plan_tool/`, `prompts/`, `integrations/`, `.claude/`, `RUNBOOK.md`, `README.md`, `CAPABILITIES.md`, `docs/cli`, `docs/how-to`, `docs/reference`; parser tests assert exit 2 and `invalid choice` for the three retired commands; `--commit` is accepted on exactly `run`, `detail`, `completeness-audit` and `manifest`; `apply_finding(record_verdict=False, verdict_observer=...)` at `review_actions.py:594` is unchanged; `test_files_coherence_findings_do_not_promote_allowed_mentions` pins the one deliberate behavior change; `test_saved_apply_annotations_remain_readable_without_apply_command` covers legacy annotations.

### Convergence status

**Low-yield convergence, 2026-11-04.** Five completed Claude skill reviews are retained above. Pass 4 has one nit and no material defects (its unused import is fixed at `9236fea4e`). Pass 5 independently reviews the full updated diff at `d7f33ecbb` and reports **no actionable findings**. These are two consecutive low-yield rounds after the substantive pass-3 corrections. All findings have explicit dispositions. The loop stops under the repository's severity-aware policy; this is low-yield convergence, not a claim that every round is clean or every diff line is independently re-read.

Final regression evidence after optional documentation follow-through: 14,702 passed, 67 skipped in 64.61 seconds (`.tmp/completeness-apply-retirement.final-claude-tests.log`). No runtime source changes follow pass 5. The restored persistence test is mutation-verified; tracked skill copies match their canonical sources. Prepared local code and plan-status branches are refreshed from the final committed work through the repository split script; pre-Claude snapshots are retained under suffixed branch names. Publication is verified in the Publication section above.

Open items: #519 (unreachable structural opt-in and its comment wording), #369 (untouched, independent), and the pending Architect-tier review of the `CLAUDE.md` rule edits (A2/G1).

## Local-iteration backlog findings #539–#542 — review ledger and priority handoff

*Opened 2026-11-17.*

| Field | Value |
| --- | --- |
| Change | `BACKLOG.md` entries #539–#542 and new #490 evidence, from an integration consumer's local-execution plan |
| Branch | `docs/backlog-local-iteration-findings` (pushed; PR #252) |
| Range | `69b609b00` (entries added) through `9ddc8f583` |
| Checks | `tests/test_backlog_ids.py`, `tests/test_backlog_readability.py` green on each commit |
| Reviewer | session review of each entry's claims against the code |
| Disposition | entries corrected; priority pending owner decision |

### Settled decisions

- #540 does not pre-select which `risk_profile` tiers demote findings; that is its readiness decision (owner, 2026-11-17).
- #540 extends the shipped `risk_profile` tier rather than adding a second plan-wide rigor field.
- Correctness findings and contract contradictions never demote under any tier.

### Findings

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | #540 proposed a new assurance-level field beside the shipped `risk_profile` (#181/#182) and omitted both as look-alikes | **Fixed `535f47b6b`.** Reframed as the audit reading the existing tier; #181/#182 listed |
| 2 | #540 omitted `2-risk-profile-1.md`'s measurement that a retrofitted plan-body proportionality paragraph raised HIGH 3 → 5 | **Fixed `535f47b6b`.** Recorded as counter-evidence to reconcile before design |
| 3 | #540's rewrite limited demotion to `low` only, pre-answering its own decision | **Fixed `c4c84ab6b`.** Allowed behavior changes and Verification defer to the readiness decision |
| 4 | #540 conflicts with the unjudged `risk-profile-3-advisory-effectiveness` seed, which keeps the audit isolated from risk context and rules out audit suppression | **Fixed `9ddc8f583`.** Named as a conflict to resolve first; resolution is `pending` (item 1 below) |
| 5 | #539 missed the existing workaround (`prompts/run.md` defers to a declared `test_command`) and left that prompt out of scope | **Fixed `535f47b6b`.** Workaround stated; `run.md` in scope, Outcome and Verification |
| 6 | #539's "deferred checks" collided with the step `deferred` status | **Fixed `535f47b6b`.** Renamed exit checks, reported "unverified at exit" |
| 7 | #541 lacked the `finding_churn` / `edit_drift` look-alikes; #490's evidence lacked a #111 cross-reference | **Fixed `535f47b6b`.** |
| 8 | #541's evidence is a placeholder path in the consumer repo, so the replay its readiness waits on cannot run here | `pending` — copy the per-round planned-test and finding counts into the entry |

On 2026-11-17 the review confirmed ID uniqueness, the absence of a plan-name argument to `sweep` (#542), the decomposition-only outcomes accepted by `decide` (#490), and the `run`/`--accept` gate behavior (#539).

### Priority (recommendation; the owner decides)

The three open entries remain off the Now board, which lists `direct` + `ready` P1/P2 entries.

1. **#540 — highest value, decision first.** P1 with a measured cost (thirteen rounds, 91 → 43 planned tests). Next action is an owner call: reopen the risk-profile-3 seed's audit fence with #540's evidence, or fold #540 into that seed's decision. Placed in T2 with #490 (`BACKLOG.md` § "Priority bands", refreshed 2026-11-17); the decision itself stays `pending`.
2. **#539 — not urgent.** The consumer can set `test_command` to its unit baseline today. The `DIRECTIVES.md` hand-fix wording (step 3 names this repo's own full pytest run) could be split out as a small `direct` entry if it misleads before #539 is decided. `pending`.
3. **#541 — not pickable** until item 8 above lands; then a small advisory.
PR #286 shipped the named `sweep` route (#542) on 2026-11-20.

## Roadmap seed version-store citations — review ledger

*Opened 2026-11-17. Closed 2026-11-17 by owner decision after round 6; shipped as PR #254 (plan PR #253).*

| Field | Value |
| --- | --- |
| Opened | 2026-11-17 |
| Change | Plan `roadmap-seed-accepted-version-citations`: draft seeds cite roadmap files by repo-relative version-store path; both draft-seed gates require it and require it to resolve; `create` refuses a bare or unresolved citation even under `-y` |
| Range | `origin/main` at #253 through the #254 merge (`3026f213b`) |
| Checks | full suite green (15,298 passed); `reconcile-code --all` no drift (one declined nit); real-model `--materialize` on a fixture roadmap and on a copy of Loom's `loom-aidlc-mvp` |
| Reviewer | `/code-review high`, six forked report-only rounds |
| Disposition | **Closed by owner decision** after round 6: findings 10 → 10 → 7 → 10 → 8 → 10, each round's material findings in mechanisms the previous round added; neither converged nor stopped at exit 2 |

### Settled decisions

Each lives in its canonical home (`ROADMAP_FORMAT.md` § "Draft seeds under the roadmap slug" and § "Draft-seed manifest states", `DATA_CONTRACT.md` pre-slug refusals, and the archived plan).

- `create` refuses a bare-named tracked seed even under `-y` (`roadmap-seed-bare-citation`), because automated sessions always pass `-y`.
- Citations must resolve from the repository root to a stored member file of the roadmap; any stored version passes (`unresolved-roadmap-file-citation`, `create` reason `roadmap-seed-unresolved-citation`). This reversed the plan's form-only gates, whose premise, an existing cited-path check for `.md` prose paths, was false.
- The refusal message states only facts (each file and its bare names) and points at `ROADMAP_FORMAT.md` for state-dependent routes.
- Materialize refuses a plans directory outside the repository rather than citing absolute paths.
- Only the four member filenames count, case-insensitively; plans already created from bare-name seeds are not migrated.

### Real-model check

- Both on the shipping code, Opus, first attempt, 0 bare and 0 unresolved citations, all four members cited: the test suite's fixture roadmap, and a copy of Loom's `loom-aidlc-mvp` version store (24 versions, head `c7743c56`, Loom only read).
- Limit, recorded: neither roadmap mentions a member filename in its own artifact text, so rewriting a carried-over name is not exercised by a real run.

### Findings

| Round | # | Finding | Disposition |
| --- | --- | --- | --- |
| 1 | 1 | `$` in the version-segment check matched before a newline | fixed (fixed-width check) |
| 1 | 2 | Messages suggested a folderless path | fixed (message) |
| 1 | 3 | Stack-origin bare name spent every retry | fixed (pre-check before the loop) |
| 1 | 4 | `create` dropped the Stack route | fixed |
| 1 | 5 | Only a separate provenance source was scanned | fixed (every read file) |
| 1 | 6 | `ROADMAP_FORMAT.md` falsely said `source_artifacts` is read | fixed (doc and detail sources) |
| 1 | 7 | How-to said hand-written seeds are gated | fixed (doc) |
| 1 | 8 | Filenames parsed from message prose | fixed (structured helper) |
| 1 | 9 | Seed state read twice | fixed |
| 1 | 10 | Whole-prefix rescans | fixed (with 1) |
| 2 | 1 | Folderless citation passes | declined then, fixed in round 4 by owner decision |
| 2 | 2 | Out-of-repo plans dir refused | declined (owner-confirmed rule) |
| 2 | 3 | Mentions flagged as well as citations | declined (settled presence rule) |
| 2 | 4 | Doc said "any stored id passes" | fixed |
| 2 | 5 | Mixed Stack and body names got one route | fixed |
| 2 | 6 | Link text with a bare name flagged | fixed (prompt) |
| 2 | 7 | Bare input headings in the prompt | declined (settled) |
| 2 | 8 | Publication truthiness diverged | fixed, later removed |
| 2 | 9 | `seed_texts` defaulted to checking nothing | fixed (required) |
| 2 | 10 | Two occurrence dataclasses | declined (cosmetic) |
| 3 | 1–3 | Repair message wrong for archived, unpublished and per-row cases | fixed (case matrix), later replaced by facts + doc pointer |
| 3 | 4 | Stack pre-check says "exhausted" | declined (closed `failure_kind` set; raised again rounds 5, 6) |
| 3 | 5 | Stack violations unattributed | fixed |
| 3 | 6 | `old.roadmap-versions` counted as cited | fixed (whole segment) |
| 3 | 7 | Prompt suggested a non-resolving link form | fixed (backticked path) |
| 4 | 1–2 | Non-resolving citations pass; the claimed cited-path check does not exist | fixed (owner decision: citations must resolve) |
| 4 | 3–4 | Message missed provenance files and suggested a refusing command | fixed (owner decision: facts + doc pointer) |
| 4 | 5 | No run-log event for the pre-check | declined (no model call) |
| 4 | 6 | Symlinked out-of-repo plans dir refused | declined (owner-confirmed rule) |
| 4 | 7 | Id width hard-coded twice | fixed |
| 4 | 8–9 | Duplicated route text and publication test | no longer applies |
| 4 | 10 | Three layers for one check | declined (cosmetic) |
| 5 | 1–2 | Resolution guessed the citation token: punctuation caused false refusals; absolute and `..` paths passed | fixed (compare the one valid prefix) |
| 5 | 4–5 | `repo_root` optional for `--view` and `create` | fixed (required) |
| 5 | 6 | Constant copies | declined (layering) |
| 5 | 7 | Draft scanned twice | declined (bounded cost) |
| 5 | 8 | Retry gave a template path | fixed (exact paths) |
| 6 | 1 | Handoff file corrupted to 56 MB by an empty-slice replace | fixed (restored; unpushed tip amended) |
| 6 | 2 | Short folderless form still in five docs and the refusal | fixed (sweep) |
| 6 | 3 | Stack pre-check missed unresolvable citations | fixed |
| 6 | 5 | Case variants passed | fixed |
| 6 | 6, 8 | Double `is_file`; duplicated provenance path rule | fixed |
| 6 | 7, 9, 10 | Constant copies; double scan; explicit `None` on the classifier | declined (as before) |

### Open items

- `tracked` BUG_BACKLOG: bare roadmap file names in prose `create`'s model writes during synthesis (the plan's deferred follow-up).
- Consumer action, outside this repository: Integration's roadmap-derived plans predate the fix and are not migrated; run `plan-tool roadmap <slug> --refresh-seeds`, then hand-fix or re-create affected plans.

## Audit sibling-plan created paths — review ledger

*Opened 2026-11-17. Closed 2026-11-17 by owner decision after round 3; shipped as PR #260 (plan PR #256).*

| Field | Value |
| --- | --- |
| Opened | 2026-11-17 |
| Change | Plan `audit-sibling-plan-created-paths`: the conceptual audit is given same-roadmap sibling `creates:` paths, captured in the audit snapshot and pinned by audit revision v4 |
| Range | `origin/main` at #256 through the #260 merge (`1fe4288e6`) |
| Checks | full suite green (15,333 passed); `reconcile-code --all` no drift |
| Reviewer | `/code-review high`, three forked report-only rounds |
| Disposition | **Closed by owner decision** after round 3: findings 9 → 9 → 7, the last with no high findings; round 2's wording findings were resolved by enumerating every case rather than patching one |

### Settled decisions

Each lives in its canonical home (`DATA_CONTRACT.md` qualified-result revision, `integrations/shared/DIRECTIVES.md` § T, and the archived plan).

- Deliver, don't filter: the audit is told the sibling paths; nothing post-processes model findings.
- `audit_revision` v4 with `sibling_paths_digest`; ship between Loom batches.
- Version tolerance lives in `normalize_audit_revision`; all three saved-versus-current comparisons receive a normalized revision, so no comparison code changed.
- `_eligible_planned_paths` is untouched; the helper repeats its uncertain-evidence classes, pinned by a parity test.
- The sibling block never claims completeness or tells the model to soften findings: "none are listed", "could not be determined … so none are listed", or a list that "can be incomplete".
- An undeterminable sibling set changes only the prompt, never the fingerprint or digest, so an unresolvable identity makes nothing stale.

### Findings

| Round | # | Finding | Disposition |
| --- | --- | --- | --- |
| 1 | 1 | Uncertain identity rendered as "none apply" | fixed (distinct prompt statement; record unchanged by owner decision) |
| 1 | 2 | A partial list read as complete | fixed ("can be incomplete") |
| 1 | 3 | § T called a sibling-path finding a real signal | fixed (stays T after a check) |
| 1 | 4 | A sibling edit makes every sibling's saved audit stale | declined (owner-confirmed v4) |
| 1 | 5 | Capture selects siblings on every status check, O(N²) | tracked (BUG_BACKLOG `source_seed` entry; unmeasurable until identities resolve) |
| 1 | 6 | No deterministic finding filter | declined (deliver, don't filter) |
| 1 | 7 | Staleness docs omitted a sibling edit | fixed |
| 1 | 8 | Defensive `getattr` | fixed |
| 1 | 9 | Paths rendered as raw lines | fixed (code-span bullets) |
| 2 | 1–2 | Unreadable manifest or every sibling skipped rendered "none apply" | fixed (neutral wording, case-enumerated; tests) |
| 2 | 3 | Identity resolved twice per capture | declined (accepted in the plan) |
| 2 | 4 | A shared completeness-status core | declined (changes the fenced deterministic check; unneeded with neutral wording) |
| 2 | 5 | The unknown statement told the model to hedge, and every Loom plan takes it | fixed (no instruction) |
| 2 | 6 | Unknown and empty share a fingerprint | declined (owner decision; both statements neutral) |
| 2 | 7 | Parity test injected every class through identity only | fixed (renamed; manifest and sibling cases tested) |
| 2 | 8–9 | Docstring coverage; blank lines and wrap | fixed |
| 3 | 1 | The plan still described § T as dropping the sibling case | fixed |
| 3 | 2 | The unknown statement claimed a roadmap identity | fixed ("could not be determined for this plan") |
| 3 | 3 | Helper docstring overpromised `None` | fixed |
| 3 | 4 | § T pointed at the unsaved prompt | fixed (check the siblings' `creates:`) |
| 3 | 5 | A test did not assert the rendered statement | fixed |
| 3 | 6 | Dead `try/except` | fixed |
| 3 | 7 | A backtick broke a path's code span | fixed (`_code_span`) |

### Open items

- `tracked` BUG_BACKLOG: "Roadmap plans whose `source_seed` is relative to the plans directory never resolve their roadmap identity…". Until it lands, this fix has no effect in Loom, and the capture-cost measurement waits on it.

## Plans-relative source_seed resolution — review ledger

*Opened 2026-11-18.*

| Field | Value |
| --- | --- |
| Opened | 2026-11-18 |
| Change | `_resolve_source_seed_path` falls back to the plan file's own directory for plans written by an older `create`, which recorded `source_seed` relative to the plans directory (Loom, 2026-10) |
| Branch | `fix/source-seed-plans-relative-resolution` (direct route; BUG_BACKLOG entry "Roadmap plans whose `source_seed` is relative to the plans directory…") |
| Checks | full suite green; measured on a read-only copy of Loom's 24 plans |
| Reviewer | `/code-review high`, forked report-only |
| Disposition | rounds 1–2 dispositioned; owner call on PR vs round 3 |

### Evidence

- Today's `create` records repo-relative from every working directory (probed from three). Loom's earliest recorded value, 2026-10-09, was plans-directory-relative; the writer predates this repository's recorded history (a 2026-10-21 snapshot), so the old writer is not recoverable.
- On Loom's 24 plans before the fix, 21 had no resolvable identity. After it: 9 roadmap plans resolve (sibling sets up to 268 paths), 3 non-roadmap plans were already correct, and 12 stay unknown because their archived seed file no longer exists. Capture cost rose from 0.006 s to 0.087 s per call (filed as BACKLOG #544).

### Settled decisions

- Repo-relative lookup (live, then archive) stays first, so anything that resolved before resolves identically; only previously unresolved plans change.
- `plans_dir` is a required argument at every layer, so no caller skips the legacy lookup by omission.
- A repo-relative archive outranks a plans-relative live file, by that invariant.

### Rollout note for Loom (2026-11-18)

After upgrade, Loom's nine roadmap plans resolve their seed for the first time, so their audits start seeing the seed's scope contract (and the sibling `creates:` paths from #260), and their saved audits read stale once. Earlier audit results for those plans were made without that input, so a re-audit can differ from an earlier one with no plan change. Re-audit the nine once and treat that run as the new baseline. The other fifteen plans are unchanged: three were already correct and twelve still have no seed file to resolve.

### Findings (round 1)

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | A legacy seed that now resolves is subject to the unmatched-fence check, which raises `AuditInputError` | **Fixed (test and docs).** The same rule as every repo-relative plan; Loom's 24 captures all succeeded with the fallback; test and a `PLAN_FORMAT.md` sentence pin it |
| 2 | A same-named file under the plans directory is read when the repo-relative seed and archive are both gone | **Fixed (docs).** `create` archives every seed it consumes, so this needs both removed by hand; stated in `PLAN_FORMAT.md` |
| 3 | A stale repo-relative archive outranks a live plans-relative seed | **Declined.** The precedence is the invariant that makes the change stale only previously unresolved plans; a test pins it deliberately |
| 4 | Capture cost grows with plan count | **Declined.** Tracked as BACKLOG #544 with the measurement |
| 5 | `plans_dir` is required, forcing `None` at every old test call | **Declined.** A default would silently disable the legacy lookup for a forgetful caller |
| 6 | `plan_path.parent` is recomputed at four sites | **Fixed (test).** A legacy plan renders the same scope contract with and without a snapshot; red if capture skips the lookup |
| 7 | An absolute value probes the same path twice | **Fixed.** Equal candidates are probed once; test red without the dedupe |

### Findings (round 2)

Three findings repeat round 1 and keep its dispositions (#1 fence refusal, #3 precedence, #5 required argument).

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | The unmatched-fence refusal reaches newly resolved legacy seeds; the operator can only edit an archived seed | **Declined (repeat).** The rule and its error text are unchanged and apply to every plan; Loom's 24 captures all succeeded with the fallback |
| 2 | `capture` resolved the seed twice, so the fence check and fingerprinted bytes could come from different files | **Fixed.** One resolution feeds both; test `test_capture_fingerprints_the_seed_file_it_resolved_and_checked`, red when it resolves twice |
| 3 | A repo-relative archive outranks a live plans-relative seed | **Declined (repeat).** The invariant that keeps previously resolving plans identical |
| 4 | The legacy base is `plan_path.parent`, which differs from the plans root for a nested plan | **Declined.** `create` writes plans into its output directory and the old writer recorded relative to it, which is `plan_path.parent`; existing code already assumes plans sit directly in it (`plan_path.parent / "roadmaps" / slug`) |
| 5 | `plans_dir` is required, so `None` silently turns the lookup off | **Declined (repeat).** A default would hide the omission |
| 6 | Two Loom-layout tests duplicated their fixture | **Fixed.** Both use `legacy_layout` |
| 7 | The `DATA_CONTRACT.md` note used undated upgrade language | **Fixed.** Present-tense contract plus a dated cut note |

## Versioned-format examples — review ledger

*Opened 2026-11-18.*

| Field | Value |
| --- | --- |
| Opened | 2026-11-18 |
| Change | The first #543 slice captured saved-review sidecars written by `v1.6.0` and `main` at `4226931b3`. `tests/test_versioned_examples.py` loads them through the current reader. |
| Branch | `tests/versioned-format-examples` (direct route; tests and docs only, no `plan_tool/` change, so no changelog fragment) |
| Checks | full suite green; mutation checks on each guard |
| Reviewer | `/code-review high`, forked report-only |
| Disposition | The first slice shipped in PR #274 after two review passes. |

On 2026-11-20, PR #285 completed #543. The [fixture inventory](../tests/fixtures/versioned/README.md)
records all capture sources, including the recovered writers for audit
revisions 1 and 2.

### Settled decisions

- An example is captured once from the release that wrote it and never regenerated or edited; a failing example means the reader regressed.
- The coverage guard is bounded by the reader's own `_SUPPORTED_SCHEMA_VERSIONS`, so adding a sidecar version without an example fails.
- Capture used a fixed neutral base directory so no example names a user or a home path.

### Findings (round 1)

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | The guard compared against `_AUDIT_REVISION_SCHEMA_VERSION`, not the current sidecar version | **Fixed.** Bounded by `_SUPPORTED_SCHEMA_VERSIONS`; mutant adding a version 5 is red |
| 2 | The reconcile arm checked `SCHEMA_VERSION` (1), a tautology | **Fixed.** Same guard covers every supported version across kinds |
| 3 | Live writer versions 1, 2 and 3 had no example, and the README called them unretrievable | **Fixed.** Captured legacy, advisory, role-aware checkpoint and `review` sidecars from v1.6.0; README corrected |
| 4 | `loaded == normalize_audit_revision(raw)` compared the reader with itself | **Fixed.** The expected record is written out in the test; a mutant dropping `details` is red |
| 5 | Reconcile examples checked only kind and count | **Fixed in part.** Recommendation ids and severities, `plan_fingerprint`, the checkpoint role and the advisory shape id are asserted for every example; annotations, `step_ids` and `code_fingerprint` are deliberately not asserted (the captures carry none) |
| 6 | The README check was a substring match | **Fixed in part.** Each example needs its own table row, anchored on the file name; the table's version columns are not parsed (the test parses the file name, and the table is descriptive) |
| 7 | The README cited an unreproducible survey of a private project | **Fixed.** The citation is gone; the one remaining claim (every tag back to v0.2.0 writes revision 3) is checkable from git |
| 8 | Fixtures embed capture-time paths and `created_at` | **Declined.** The paths are neutral (`/private/tmp/plan-tool-example/...`, where macOS resolves `/tmp`) and a real old report carries another machine's paths, so a reader that resolves them must cope; stated in the README. Mutation of the checkpoint role (mutant C) is red |

### Findings (round 2)

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | The README called `4226931b3` the first commit writing revision v4; that is `6e873dd59`, and `4226931b3` is a later merge of `main` | **Fixed (wording).** The README states the capture source and names the introducing commit; the file names stay, since they record the true capture source |
| 2 | The README documented `/tmp/plan-tool-example/`; the files hold `/private/tmp/plan-tool-example/` | **Fixed.** README and this ledger name the path macOS resolves to |
| 3 | Two assertions exceed the 100-column limit | **Fixed.** Wrapped. `ruff format` is not enforced anywhere (no pipeline, hook or doc runs it, and the neighbouring test files would also be reformatted), so no repo-wide reformat |
| 4 | An unused `tmp_path` fixture; `_parts` re-run in several guards | **Fixed.** Parsed once into `PARTS` at import |
| 5 | The README guard ignored rows for deleted files and the version columns | **Fixed in part.** The table must list exactly the example files (mutant adding a ghost row is red); the version columns are still not parsed |
| 6 | No guard for an older audit-revision version | **Fixed.** A guard requires an example older than the current version; removing the two v3 examples turns two tests red |
| 7 | `impact`, `step_id` and other recommendation fields unpinned | **Fixed for `impact` and `step_id`.** A first attempt compared `None` to `None` (every capture lacked both), so the four lower-version captures were redone from v1.6.0 with `impact` and `step_id` set; a mutant that drops `impact` on load is red. Recommendation `kind`, text and `sampler_state` remain unasserted |

## Annotate and lessons-consolidate Ctrl-C `run_end` — review ledger

*Opened 2026-12-20.*

| Field | Value |
| --- | --- |
| Change | Direct MINOR: Ctrl-C during `annotate` or `lessons consolidate` records `run_end` as interrupted and exits 130 |
| Branch | `fix/annotate-lessons-interrupt-run-end` (PR #440) |
| Review range | logic `b13439597..f79e775f5`; later accuracy range `f79e775f5..81a929b4c` |
| Checks | focused interrupt tests; mutation of both handlers; full suite 16606 passed, 65 skipped |
| Reviewer | `/code-review high`, Claude Code CLI, report-only |
| Disposition | Converged: two consecutive clean passes on the logic range |

### Settled decisions

- Match `run`: catch `KeyboardInterrupt`, set `rc=130` and `error="interrupted"`, raise `SystemExit(130)`. Leave `SystemExit` uncaught.
- `run_end.outcome` stays `error` when `rc != 0`. Do not mint an `interrupted` outcome token.
- Class fence: handlers that start `rc = 0`, catch only `Exception`, and emit `run_end` from `finally`. `suggest-gates` and `completeness-audit --iterate` start at `rc = 1`, so they are filed separately.

### Overengineering

Required outcome: Ctrl-C on those two commands records the interrupt and exits 130. Simpler alternative: set `rc` in `finally` and re-raise `KeyboardInterrupt`. That still leaves a traceback and exit 1, because `app.py` catches only `Exception`. Matching `run`'s `SystemExit(130)` is the existing contract.

### Findings (pass 1, `b13439597..f79e775f5`)

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | `suggest-gates` records Ctrl-C as `rc=1` with no error | **tracked.** Filed as a MINOR; starts at `rc = 1`, so it is outside this false-success class. Confirmed 2026-12-20: interrupt records `outcome=error`, `rc=1`, `error=None`. |
| 2 | `completeness-audit --iterate` records Ctrl-C as `rc=1` with no error | **tracked.** Filed as a MINOR. Confirmed 2026-12-20: no `KeyboardInterrupt` handler in `completeness_cmd.py`, `completeness_phases.py`, or `app.py`. |
| 3 | New tests do not pin the success path stays `rc=0` | **declined.** Existing receipt tests already cover the success path. Removing either handler fails `pytest.raises(SystemExit)`. |

Pass 2 on the same logic range was clean.

### Accuracy review of later commits

- `4355075ca` removed the fulfilled annotate/lessons entry. Accurate.
- `5cf0a45d9` moved the sibling filings into the MINOR section and added `Approach:` lines. Accurate.
- `62a9adc8b` said `cmd_annotate` returns 130 on Ctrl-C. The handler raises `SystemExit(130)` and does not return 130. **fixed `81a929b4c`:** the docstring now says the handler records `run_end` and exits via `SystemExit`. The completeness sibling entry now records the 2026-12-20 wrapper check.

### Closure

Logic review converged on two consecutive clean passes. The later docstring claim was corrected in `81a929b4c` after the accuracy check. No pull-request comments on #440.

## Suggest-gates and completeness-audit Ctrl-C `run_end` — review ledger

*Opened 2026-12-20.*

| Field | Value |
| --- | --- |
| Change | Direct MINOR: Ctrl-C during `suggest-gates` or standalone `completeness-audit --iterate` records `run_end` as interrupted and exits 130 |
| Branch | `fix/suggest-gates-completeness-interrupt-run-end` |
| Review range | logic `4335bd59b..f61090dff` |
| Checks | focused interrupt tests; mutation of both handlers and the nested re-raise; full suite 16609 passed, 65 skipped |
| Reviewer | `/code-review high`, Claude Code CLI, report-only |
| Disposition | Converged: two consecutive clean passes on the logic range |

### Settled decisions

- Match `run`: catch `KeyboardInterrupt`, set `rc=130` and `error="interrupted"`, raise `SystemExit(130)`. Leave `SystemExit` uncaught.
- `run_end.outcome` stays `error` when `rc != 0`. Do not mint an `interrupted` outcome token.
- Nested completeness tails suppress their own run log. That path re-raises `KeyboardInterrupt` so the parent `detail`/`split` handler records the interrupt.
- Non-iterate `completeness-audit` opens no run log; this change leaves that path's `KeyboardInterrupt` propagating.

### Overengineering

Required outcome: Ctrl-C on those two logged commands records the interrupt and exits 130, and a nested completeness tail still lets the parent record it. Simpler alternative: set `rc` in `finally` and re-raise `KeyboardInterrupt`. That still leaves a traceback and exit 1, because `app.py` catches only `Exception`. Matching `run`'s `SystemExit(130)` is the existing contract. Converting the nested tail as well would skip the parent's `KeyboardInterrupt` handler, so the re-raise when no logger is open is required.

### Findings

Pass 1 on `4335bd59b..f61090dff` was clean. Pass 2 on the same range was clean.

### Accuracy review of later commits

- `d4e00ba18` removed both fulfilled MINOR entries and recorded the drain line. Accurate.
- `4a4191c5d` recorded this ledger. Accurate.

### Closure

Logic review converged on two consecutive clean passes. The later backlog and ledger commits passed the accuracy check.

## Gate-child zombie liveness — review ledger

*Opened 2026-12-20.*

| Field | Value |
| --- | --- |
| Change | Direct CI fix: `_assert_gate_child_is_dead` treats an unreaped zombie as dead |
| Branch | `fix/gate-child-zombie-liveness` |
| Review range | logic `ec94ba2aa..9f392f425` |
| Checks | focused helper and kill tests; mutation of `_pid_is_running` back to `kill(pid, 0)`; Darwin full suite 16611 passed, 65 skipped; Linux CI command 16610 passed, 66 skipped |
| Reviewer | `/code-review high`, Claude Code CLI, report-only |
| Disposition | Converged: two consecutive clean passes on the logic range |

### Settled decisions

- The product kill in `_run_test_gate` is working. CI failed because `os.kill(pid, 0)` succeeds for a zombie.
- Linux Bitbucket CI PID 1 does not reap adopted children.
- The fix belongs in the test helper. Do not change `launcher.py` and do not wrap CI in an init/reaper.
- A zombie counts as dead. A live `sleep` must still fail the assertion.
- Tests-only change: no changelog fragment.

### Overengineering

Required outcome: the three gate-child kill tests pass on Linux CI when the child is a zombie, and still fail if a live child remains. Simpler alternative: wrap CI in a reaper so the old `kill(pid, 0)` check starts passing. That leaves the helper wrong on any non-reaping runner and hides unreaped children. The helper change is the smallest correction of the assertion.

### Findings

Pass 1 on `ec94ba2aa..9f392f425` was clean. Pass 2 on the same range was clean.

### Accuracy review of later commits

- `8ecfad111` recorded this ledger. The range, suite counts, clean-pass verdicts, and tests-only changelog decision match the commits and review files.

### Closure

Logic review converged on two consecutive clean passes. The later ledger commit passed the accuracy check.

## Gate `status_note` keeps the tail end — review ledger

*Opened 2026-12-20.*

| Field | Value |
| --- | --- |
| Change | Direct MINOR: a failed `run` gate `status_note` keeps the end of the gate output |
| Branch | `fix/gate-status-note-keeps-tail-end` |
| Review range | logic `4634e3731..aae359dda` |
| Checks | focused tail-end and timeout pins; mutation of both `[-400:]` sites back to `[:400]`; full suite 16614 passed, 65 skipped |
| Reviewer | `/code-review high`, Claude Code CLI, report-only |
| Disposition | Converged: two consecutive clean passes on the logic range |

### Settled decisions

- `_run_test_gate` already returns the last 500 characters, or a timeout prefix plus the last 400.
- Both `status_note` sites keep the end via `[-400:]`. Do not move the cap into `_run_test_gate`; `--accept` prints the helper's full tail.
- A timeout note may drop the `timeout after Ns:` prefix when the helper tail exceeds 400 characters; `rc=124` carries the timeout. That carve-out is deliberate and pinned.
- Spawn-failure `rc=127` may likewise clip its label; the rc and the exception text's end remain.

### Overengineering

Required outcome: a failed test-command gate and a failed step gate keep the last line of the gate output in `status_note`. Simpler alternative: cap the helper at 400 characters so callers need no slice. That would shrink `--accept`'s printed tail. The two caller slices are the smallest change that closes the invariant.

### Findings (pass 1, `4634e3731..1827b6b97`)

| # | Finding | Disposition |
| --- | --- | --- |
| 1 | Timeout prefix is cut from `status_note` | **accepted.** `rc=124` names the timeout; the note keeps the hang output's end. |
| 2 | No test pins the timeout-prefix carve-out | **fixed `aae359dda`.** The timeout pin asserts `rc=124`, the end marker, and that the note tail does not start with `timeout after`. |

Pass 2 and pass 3 on `4634e3731..aae359dda` were clean.

### Accuracy review of later commits

- `a0338a7be` removed the fulfilled MINOR entry and recorded the drain line. Accurate.
- `2cc664ab3` recorded this ledger. Accurate.

### Closure

Logic review converged on two consecutive clean passes. The later backlog and ledger commits passed the accuracy check.

## Stale step references after a renumber — review ledger

*Opened 2026-12-21.*

| Field | Value |
| --- | --- |
| Change | PR #469: `split`, `merge` and `scope-out` rewrite detail headings and report stale step references |
| Branch | `structural-renumber-detail-h1s` |
| Review range | `origin/main...HEAD` |
| Last logic change | `d10a579a0` |
| Checks | Full suite at `d10a579a0`: 16,809 passed, 65 skipped, without backend binaries |
| Reviewers | Pass 0: `/code-review 469` at `6196f45e2`. Passes 1 onward: independent headless `claude -p` sessions at high effort |
| Disposition | Converged |

Settled: prose references are reported and never rewritten. Bodies of replaced steps
(previewed for archive, or newly authored) are not scanned. Detail files that no
`steps[].detail` names are not scanned.

Pass 0 (`6196f45e2`):

1. Correct text reported as stale (rewritten headings, newly authored bodies): `fixed aeef9d5c7`.
2. Only the first number of a list checked: `fixed aeef9d5c7`.
3. An unreadable detail file failed a published command: `fixed aeef9d5c7`.
4. An interrupted heading write could destroy a detail file: `fixed aeef9d5c7` (atomic replace).
5. No report from the review walk or an escalated split: `fixed aeef9d5c7`.
6. Em dash read as a range: `fixed aeef9d5c7`.
7. Two line numberings for the plan file in `scope-out`: `fixed aeef9d5c7`.
8. Dry runs listed files the real run archives: `fixed aeef9d5c7`.
9. Deferred prose rewriter dropped from the backlog: `fixed aeef9d5c7` (`BACKLOG.md` #180).
10. Unused parameters and a historical docstring: `fixed aeef9d5c7`.

Pass 1 (`aeef9d5c7`):

1. Report lost when re-authoring raises: `fixed bf41bc2af`.
2. Spaced hyphen or en dash read as a range: `fixed bf41bc2af`.
3. A split step reported as moved to its last half: `tracked` in `BUG_BACKLOG.md`.
4. Previews word the renumber as done: `tracked` in `BUG_BACKLOG.md`.
5. A stale heading in an unnumbered detail file was skipped: `fixed bf41bc2af`.
6. Unpointed detail files not scanned: `declined`, `steps[].detail` selects a step's detail file.
7. Id map and hit label each had two owners: `fixed bf41bc2af`.

Pass 2 (`bf41bc2af`), low-yield:

1. A failed `scope-out` keeps rewritten headings: `tracked` in `BUG_BACKLOG.md`.
2. Changelog named a nonexistent `run --allow-split`: `fixed` with this section (now `detail --split`).
3. Wrapped lines, `steps 3/4` and `step 2 to step 5` are partly missed: `declined`, the report
   covers the written forms the changelog names, and matching free prose further would add false hits.

Pass 3 (`4624e19f5`):

1. A heading already stale before a rename was neither rewritten nor reported: `fixed 81bbdef61`. This was the third fix around the heading skip, so the rule moved to the
   rewrite: a renamed file's heading takes its new id whatever number it held.
2. The escalated split reports wrong ids on a plan with gapped ids: `tracked` in `BUG_BACKLOG.md`
   (the missing refusal predates this change).
3. A `scope-out` preview missed details behind a directory symlink: `fixed 81bbdef61`.

Pass 4 (`81bbdef61`):

1. A reference wrapped between `step` and its number is not reported: `fixed` in the pass 4 fix commit (owner chose to match across the
   break between `step` and its first number; lists and ranges stay on one line).
   A search of the plan files (saved reports excluded) found at most 28 wrapped references
   against 18,887 on one line, in 12 of 1,602 files.
2. `heading_rewrites` has no production reader: `fixed` in the pass 4 fix commit (removed).
3. `docs/ARCHITECTURE.md` has no entry for `renumber_refs.py`: `fixed` in the pass 4 fix commit.

Pass 5 (`d7d8b9a82`), low-yield:

1. A numbered list item after a line ending in `step` reads as a reference: `tracked` in
   `BUG_BACKLOG.md`.
2. The report scans frontmatter entries the operation replaces: `tracked` in `BUG_BACKLOG.md`.

Pass 6 (`5ac658e54`), not low-yield:

1. Two escalated splits in one `detail --split` run each report from their own id map, so the
   second names wrong new ids: `fixed` in the pass 6 fix commit by removing the bridge report added for pass 0
   item 5 (owner decision); `tracked` in `BUG_BACKLOG.md`.
2. A moved step whose file needs no rename keeps a stale heading that is not listed: `tracked` in
   `BUG_BACKLOG.md`.
3. A non-breaking space after `step` hides a reference, since the patterns accept only space and
   tab: `fixed` in the pass 6 fix commit.

Pass 7 (`d10a579a0`), low-yield:

1. A "no hits" test asserted a substring no hit line contains: `fixed` in the pass 7 commit (test only).
2. `step-5` is not listed: `declined`, the report covers the forms the changelog names.
3. A heading below a leading blank line is not rewritten: `declined`, the report lists it, so the
   miss is visible.

Pass 8 (`eab329a05`), low-yield:

1. A step folded by a `merge` is reported as carved out: `tracked` in `BUG_BACKLOG.md`.

Closed 2026-12-21: **converged**. Passes 7 and 8 were consecutive low-yield passes on the last
logic change, `d10a579a0`.

## Split and merge intent bugs — review ledger

*Opened 2026-12-24. Converged: passes 3 and 4 were low-yield.*

| Field | Value |
| --- | --- |
| Opened | 2026-12-24 |
| Change | The three `direct` + `ready` split/merge entries; owner decision to keep the intent offer |
| Range | the split and merge commits of PR #504, reviewed to `67d3dae99` |
| Checks | full suite green on `67d3dae99` |
| Reviewer | `/code-review high`, four forked report-only passes |
| Disposition | converged |

| Pass | Finding | Disposition |
| --- | --- | --- |
| 1 | Archive check ignored the folder a body is moved out of | fixed `bfb233a93` |
| 1 | Stop warning unreachable from `split` and `merge` | fixed `bfb233a93` (removed) |
| 1 | Preview listed a rename with no source file | fixed `bfb233a93` |
| 1 | Unreadable member body failed a preview | fixed `a3a05a3b1` |
| 1 | Dry run and confirmation skip the archive check | tracked, `BUG_BACKLOG.md` |
| 2 | Unreadable body drafted an intent, then failed | fixed `a3a05a3b1` |
| 2 | `chmod` tests cannot fail a root test runner | fixed `a3a05a3b1` |
| 2 | Review walk lost the repair command | fixed `a3a05a3b1` |
| 3 | Rename-only moves unchecked; folded body kept silently | tracked, `BUG_BACKLOG.md` |
| 3 | Warning printed before the write; stale docstrings | fixed `051c80a82` |
| 3 | `cmd_merge` checks bodies before the other guards | declined: both refusals are correct |
| 4 | Fold saved but unrecorded; refusal reason lost or a crash | tracked, `BUG_BACKLOG.md` |
| 4 | Apply-all turned on by a refused finding | fixed `57616fc9f` |
| 4 | Second interrupt drops the stop warning | declined: needs two interrupts, and `validate` reports the missing intent |

## Apply-all on a refused finding — review ledger

*Opened 2026-12-24. Converged: both `/code-review high` passes were low-yield. The defect itself
is the pass 4 finding in the split and merge ledger. Shipped in PR #505.*

| Pass | Finding | Disposition |
| --- | --- | --- |
| 1 | Drift-skip path still enabled apply-all; no message when it stays off; `aa` docs, tests, stale ledger row | fixed `d0c29568f` |
| 1 | Quitting a nested reconcile walk counts the outer finding as applied | tracked, `BUG_BACKLOG.md` |
| 2 | `aa` after `r` reports an applied finding as not applied | tracked, `BUG_BACKLOG.md` |
| 2 | No test for a halt after the edit landed; docs equate `aa` with `--yes` | fixed `072d6eab8` |

## `reconcile-plan` refusal of implemented work — review ledger

*Opened 2026-12-24. Converged: the last two `/code-review high` passes on the cut-down change were
low-yield. Shipped in PR #506.*

Settled decisions (owner, 2026-12-24): ship only the refusal; the release note stays under
`### Changed` (1.14.0). The full `done`-step guard was cut after two review rounds; BACKLOG #190
lists what it has to cover. Its code is on the unpushed local branch `wip/190-full-guard`
(`d13bce9ab`), in one clone only.

| Round | Finding | Disposition |
| --- | --- | --- |
| Full guard, 2 passes | Undo-after-apply and in-apply protection gaps | declined: the guard was cut; requirements tracked, BACKLOG #190 |
| Refusal | A parked step, or `--refresh --step`, got a finished plan through | fixed `a53e0103e`, `9906a45de`, `0862bfbe6` |
| Refusal | `--dry-run` previews were refused | fixed `a53e0103e` |
| Refusal | `reconcile-plan-walk` applies a saved review to a finished plan | tracked, BACKLOG #190 |
| Refusal | Drift hints still suggest `reconcile-plan` for a finished plan | declined: the hint is advisory and the refusal explains the next command |
| Refusal | Suggested commands are not shell-quoted and drop `--plans-dir` / `--manifest` | declined: nothing is lost, the operator re-adds the flag |

## Walk `applied` mark on a `reconcile-code` finding — review ledger

*Opened 2026-12-24.*

Settled decision (owner, 2026-12-24): record an unactionable finding as `skip` / `not-applied`;
other sources keep the documented `applied` meaning.

| Pass | Finding | Disposition |
| --- | --- | --- |
| 1 | Redirect finding sent back to the code audit | fixed `cf3289aa6` |
| 1 | Suggested command incomplete and would reuse the save | fixed `cf3289aa6` |
| 1 | "Not applied" silent on an edit the audit may have made | fixed `cf3289aa6` |
| 1 | Apply-all guard untested | fixed `cf3289aa6` |
| 1 | A `detail` command quoted in fix text is dispatched | tracked, `BUG_BACKLOG.md` |
| 1 | Other non-dispatchable sources still record `applied` | declined: the walk help says the operator handles them |
| 2 | `--step` is refused for a step not yet done | fixed, this branch |
| 2 | Suggested audit not said to edit code; two stale docstrings | fixed, this branch |
| 3 | Advised `--all` also audits and edits steps not yet run | fixed, this branch: the walk prints no command (owner decision) |
| 3 | Command text: `--all` wording, dropped invocation flags, `--step` needs a detail file | fixed, this branch: same change |
| 4 | Edit caveat, fresh-audit wording, RUNBOOK item, tests pinning prose (all minor) | fixed, this branch |
| 5 | Redirect test did not pin the absence of the code-audit advice | fixed, this branch |
| 5 | Apply-all prints "auto-applying" before "not applied" | declined: every apply-all finding prints that line first |
| 5 | New backlog entry has no `Approach:` line | refuted: the Route line replaces that tag (`docs/TRACKING.md`) |

Converged: passes 4 and 5 were low-yield.

## Long prompts to `cursor` on stdin — review ledger

*Opened 2026-12-24.*

Settled decision (2026-12-24): `agy` was left out of this change; § "`agy` long prompts and size
refusal" covers it.

| Pass | Finding | Disposition |
| --- | --- | --- |
| 1 | The recorded check could not see a cut in the middle of a prompt | fixed, this branch: four spread code words, contract updated |
| 2 | None | converged: passes 1 and 2 were low-yield |

## `agy` long prompts and size refusal — review ledger

*Opened 2026-12-24.*

Settled decisions (owner, 2026-12-24): refuse over 170,000 bytes without measuring the exact
cut-off; send over 100,000 bytes on stdin.

| Pass | Finding | Disposition |
| --- | --- | --- |
| 1 | The manifest-loaded backend never ran the new transport | fixed `b7b66235f` |
| 1 | A refused call left no `backend_termination` | fixed `b7b66235f` |
| 1 | Contract's opening section contradicted the long-prompt form | fixed `b7b66235f` |
| 2 | A refused batch call prints the reason twice | declined: cosmetic, both lines give the real reason |
| 2 | No stated `agy` version for the stdin form | fixed, this branch |
| 2 | `cursor` ledger pointed at removed backlog items | fixed, this branch |
| 3 | Non-ASCII stdin depended on the locale encoding | fixed for `agy`, this branch; `claude`, `codex` and `cursor` stdin share it, declined: needs a non-UTF-8 locale set deliberately |
| 3 | Refusal also reported as a context-window overflow | fixed, this branch |
| 3 | Two descriptions missed the stdin form | fixed, this branch |
| 4 | `spawn_failure` also means a refusal, undocumented | fixed, this branch |
| 4 | `parser: agy` also selects the long-prompt handling, undocumented | fixed, this branch |
| 4 | `roadmap` retries a refusal | declined: nothing is spawned and no tokens are spent |
| 5 | ASCII stdin line unpinned; contract flag row and field comment stale | fixed, this branch |

Converged: passes 4 and 5 were low-yield.
