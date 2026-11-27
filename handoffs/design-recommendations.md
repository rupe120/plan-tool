# Design recommendations

Review of the externally authored design recommendations for `plan-tool`, the owner decisions they leave open, and the scope-creep governance work that came out of it. Each section below is one change or route in this workstream, ordered by the date it was opened; new work in the workstream appends a section here instead of creating a file (`README.md` § "Naming").

| Section | Opened |
| --- | --- |
| [Design recommendations review — handoff](#design-recommendations-review--handoff) | 2026-11-25 |
| [Overengineering question in the model-invoking prompts — review ledger](#overengineering-question-in-the-model-invoking-prompts--review-ledger) | 2026-11-25 |

## Design recommendations review — handoff

*Opened 2026-11-25.*

| Field | Value |
| --- | --- |
| Opened | 2026-11-25 |
| Outcome | Decide which of the recommendations enter the backlog, using verified code facts and the settled decisions they touch. |
| Inputs | Two document sets in sibling directories beside this clone: `plan-tool-design-recommendations` (seven files, `00-design-overview.md` to `06-implementation-roadmap.md`) and `agent-development-paradigm-designs` (seven files, `00-paradigm-design-overview.md` to `06-adoption-and-reference-architecture.md`). Neither is tracked here. |
| Review | Two passes, first against the recommendations alone, then with the paradigm documents. The full 1,056-line write-up is `.tmp/design-recommendations.review.md` in this checkout: gitignored scratch, so this section carries the conclusions. |
| Evidence status | The verdicts below are reviewer findings. They are **not** owner decisions and were not independently re-verified, except where a row says so. |
| Disposition | Open. No recommendation is adopted. #540 is folded into the `risk-profile-3` seed (owner decision, 2026-11-25), and the #376 history record is committed (`c98fb558b`) with its reopen condition marked proposed, pending decision 10. |

### What the paradigm documents contribute

Reasoning, not evidence. They state that they "do not claim empirical validation, certify any tool, or report a repository audit" and that "the paradigm is upstream of any tool". They moved one verdict (recommendation 05) and left the rest.

### Reviewer verdicts (after the second pass)

| Rec | Verdict | Reason |
| --- | --- | --- |
| 00 Overview | Adopt the principles; reject the shared record and identifier family | The principles restate shipped rules. The nine identifier namespaces have no shown consumer. |
| 01 Audit convergence | Adopt with changes, narrowed to #490, #156 and #540 | Most of it ships. Only those entries have a backlog owner. |
| 02 Bounded remediation | Reject | `audit-fix` re-creates `completeness-apply`, retired 2026-11-05 (`CHANGELOG.md:153`, verified). The paradigm documents' own rules (no self-certified acceptance, a second model opinion is not independent evidence, delegation after enforcement and evidence) cut against it. |
| 03 Roadmap refinement | Reject as a new artifact and lifecycle | The premise of whole-roadmap plan generation is false: seeds materialize per row and plans are created one at a time against current code. Residuals have owners (#488, #272). |
| 04 Application architecture | Reject as plan-tool work | The paradigm documents place capability contracts in the application's own repository, CI and runtime. |
| 05 Authorization and evidence | Adopt with changes, narrowed to #202, #539 and #198; defer the authorization object, the evidence-bundle record and CI gating | Moved from defer: the claim-to-evidence mapping matches recorded incidents #202 and #539. |
| 06 Implementation roadmap | Adopt the method; reject the slice order | "Narrow slice, inspect first" matches practice. Slices A to F have dependency gaps, and the paradigm adoption order contradicts them. |

### Settled decisions (hand to the next reviewer)

- **Prompt-level route (owner, 2026-11-25).** Scope-creep governance goes into the prompts the tool invokes, not into new tool machinery. The recording-answers-in-the-handoff option and the observe-first option were not chosen. Do not propose recommendations 01–04's record types as the vehicle.
- **Review effort.** `high` is the default for this review work; `xhigh` only when a `high` pass looks shallow on a specific point (owner, 2026-11-25).
- **#540 is folded into the `risk-profile-3` decision (owner, 2026-11-25).** The seed `plan-seeds/risk-profile-3-advisory-effectiveness.md` now carries "does the completeness audit need to see the declared tier?" as its question 3, and its isolation guardrails yield to an outcome that selects audit-visible tier context. #540 is marked folded in `BACKLOG.md`. Do not reopen the seed's isolation fence separately.
- **Not reopened without new evidence:** the `completeness-apply` retirement (#376), the refusals recorded under #231 and #303, and the three-exits rule with #506.

### Owner decisions still open

1. Reopen the #376 retirement? A reversal would have to meet the three paradigm conditions that recommendation 02 fails. No reopen condition is recorded anywhere in the repository (decision 7). The reviewer proposed #518's open re-measurement as the natural test; that is an inference from #518's subject, not a repo record, and #518 itself never mentions #376.
2. Which layer holds a round counter when the driver is unattended: this tool or the orchestration layer above it (`docs/reference/contracts/aidlc-seam.md`, #489, #506)? Any answer that adds a fourth exit needs architect-tier review of `CLAUDE.md`.
3. Is #490 the vehicle for durable dispositions? Its dependency on stable finding identity may conflict with why #303 is parked. #490 keys staleness on the cited text staying unchanged, which may avoid that; whether identity carries across separate audit invocations is untraced. The pre-check is under "Recommended order".
4. Does any consumer rely on this tool's records as approval evidence? That decides whether #489 unparks.
5. Will a consuming repository pilot the paradigm's first experiment? It can start with shipped features.
6. Do roadmap rows carry delivery status or readiness? None today, by design (#504, #385 parked).
7. Write a `docs/history` record for #376 with its reopen condition, and remove the stale "Completeness apply" rows (see Gaps). The record is committed (`c98fb558b`) in `docs/history/backlog-decisions.md` § "Shipped records" with a matching row in `docs/history/README.md`; its reopen condition is marked proposed (decision 10). The stale rows are untouched.
8. Does the paradigm land as a revision of `docs/reference/ai-assisted-development-policy.md`? They conflict on one point: the policy draft says "a named person approves every merge" (`:60`); the paradigm allows automatic acceptance for a calibrated class.
9. File an evidence-gated entry for gap G1?
10. Confirm or replace the proposed #376 reopen condition in the draft record: new, independently measured evidence that session-directed hand application fails in a way a tool-run apply would fix, plus an owner decision that names the record. #518's re-measurement is offered only as a candidate source. The draft states that the owner confirms it before the record merges.
11. Supply the two consumer facts the #540 fold needs, from the integration consumer's `local-execution-mode` plan (2026-11-17): whether its scope calibration also removed planned tests from the detail bundle or only added prose to the plan body, and which `risk_profile` and rationale the plan declared while the rounds ran, or that it declared none. Neither is recorded in this repository.

### Recommended order for convergence work (a recommendation, not an owner decision)

Ranked against the goal of limiting scope creep and over-engineering, which reorders the reviewer's list.

1. **#540's decision, now inside `risk-profile-3` question 3.** Closest match to the goal: an integration consumer's plan took thirteen detail-grounded audit rounds and reached 91 planned tests before the owner asked whether it was over-engineered; a hand-written scope calibration cut the tests to 43 and the rounds converged. The audit never reads `risk_profile` (`plan_tool/` references it only in `cli/authoring.py`, `create.py`, `detail.py`, `fingerprint.py`, `schema.py`; `2-risk-profile-2` fenced the audit out on purpose).
2. **#156.** `ready`; makes the audit sampler honor the `[out-of-scope-deferred]` tag so out-of-scope findings cannot extend the loop. Only the entry's opening was read; its claim that the sampler ignores the tag is unverified.
3. **#490, after a pre-check with no model calls:** compare finding identities across repeated saved audits of the same unchanged plan (archived plans keep saved reports under `plan-details/*/reports/`). If identity holds, author #490 as a plan shipping `declined`, `accepted-risk` and `reopened` without `departure`; if not, file that and stop, per the entry's own stop rule. #490 reduces re-argument; it does not address findings raised fresh, which is what #540 describes.
4. **Gap G1**, only after replaying past green-step commits against declared files.
5. **#202, #539, #198** stay where they are: they address verification gaps, exit checks and git provenance, not creep.

### The #540 options (scratch memo conclusions)

The memo is `.tmp/backlog-540.decision-memo.md`, gitignored scratch; its conclusions are here. Three options were weighed: **A**, close #540 with the evidence; **B**, demote robustness findings above the declared tier to advisory (the entry's proposal), which rests on a model-judged finding class and changes what blocks convergence, against the repo's rule on semantic properties; **C**, show the audit the tier and rationale as context only, with severity logic unchanged. The recommendation is not to build B yet. After the two consumer facts (decision 11), C is the likely smallest experiment: if the consumer's calibration cut the bundle, the lever is the bundle and not the audit. Not checked: whether the audit's input snapshot or reuse cache would need the tier in its key if the conceptual audit started reading it.

### Gaps found (reported, none changed)

- **G1.** A `run` step's edits outside its declared files are not reported; scope is stated in the prompt and not checked. Reviewer finding by symbol search, not a full trace. Replay green-step commits against declared files before building anything: the false-positive rate decides it.
- `docs/reference/contracts/process.md:11-12` still describes "Completeness apply" as a live process.
- `docs/reference/ai-assisted-development-policy.md:79` says `run` flags out-of-scope changes through the scope guard, which the code does not do for `run`.
- The #376 retirement has no record in `docs/history/backlog-decisions.md` or the history README.

### Observations on whether the checkpoints work

Measured 2026-11-25 on this checkout. Each is a limit on what can be concluded, not a failure.

- **Git cannot show plan shrinkage.** Across all 224 plan files (live and archived), each file has exactly one step count in its history: plans are committed once, at final shape. #545's staged replay therefore cannot be built from git history alone.
- **Few plans have run under the checkpoints.** The checkpoints landed 2026-11-12 and "smallest proof first" 2026-11-10. Seven plans were created after that, with final step counts 4, 6, 7, 3, 4, 3 and 2. Two have retained logs, and their counts stayed at 3 and 4 through three bare audits.
- **No recorded checkpoint answer.** In 161 retained session transcripts, no turn since 2026-11-12 gives the required answer (outcome, simpler alternative, ruling-out requirement) at a transition. The word appears only in discussion of the checkpoints. No plan body, seed, commit message or handoff for the seven plans records one. Limits: one project folder, visible text only, phrasing matched by pattern.
- **Where proportionality is visible.** The detail files written by the model-invoking prompts carry "Smallest proof" bullets and rejected alternatives (for example `required-guardrail-headings`, 3 of 7 detail files). Keyword counts only; not reviewed for substance.

### Next

1. The review ledger below is closed (low-yield convergence); reopen it only for a new pass over the branch.
2. Record the owner's answers to the open decisions above; each answer moves into `BACKLOG.md` or `docs/history/` and leaves this section.
3. Run the #490 identity pre-check, and obtain the two #540 consumer facts (decision 11), before choosing between options A, B and C.
4. Watch the next two or three plans end to end. Check whether detail files and plan bodies show the explicit question's effect, and compare with the counts above.
5. Not verified: consumer-repository state, the conversation both document sets summarize, executor environment scrubbing, and whether the host's pull-request pipeline tests the merge result.

### Owner direction and evidence checks — 2026-11-25

- Keep `completeness-apply` retired. The process contract now directs the
  driving session to review the saved findings, apply judged edits and
  re-audit. The proposed reopening condition still awaits confirmation, and
  the #376 record carries none until the owner confirms one. Proposal: new,
  independently measured evidence that session-directed hand application fails
  in a way a tool-run apply would fix, plus an owner decision that names the
  record. A candidate source is the re-measurement open in #518, if it shows the
  installed-router checklist does not stop a driving session from skipping the
  apply-loop rules. A design that only wraps the same blind apply in a new
  command, or asks a model to approve its own edit, is the retired shape and
  does not meet it.
- Close the shared record and identifier proposal, the separate roadmap
  refinement lifecycle, and application capability contracts inside
  plan-tool. Track roadmap residuals in #488 and #272. Keep #202, #539 and
  #198 in their existing routes. A consumer's reliance on plan-tool approval
  evidence is the prerequisite for advancing #489 or revisiting merge policy.
- #490 is evidence-gated. Matching saved snapshots show the same conceptual
  correctness gap under different anchors and IDs. The backlog records the
  counterexample.
- The Loom plan declared `standard` throughout, and its scope calibration
  changed five detail files. The `risk-profile-3` seed records both facts.
  Watch the next two or three plans under the overengineering prompt. If
  material robustness findings persist after bundle calibration, test
  audit-visible tier context with severity and blocking rules fixed.
- #156 is the first engineering candidate. Valid tagged LOW/INFO findings
  already count as advisory and cannot reset a low-yield streak on their
  own. They still enter the raw novelty count, which can change the stop
  behavior through the two-pass low-yield floor. This sampler no longer
  emits pass-count recommendations. Keep #156 focused on stop behavior and
  preserve the findings in saved reports.

### #156 plan pickup — 2026-11-25

The owner approves conceptual-audit-only parsing for explicit INFO bullets
and fenced finding boundaries. The two-step
[plan](../docs/implementation-plans/2-deferred-findings-sampler.md) keeps
the correction with the sampler and uses the normal completeness command
to prove saved Markdown and sidecar retention. Later reviews can use those
records to see which adjacent concerns recur and whether they enter the
plan or detail bundle.

`completeness-audit deferred-findings-sampler --iterate --commit --audit-passes 1`
clears the [bare plan](../docs/implementation-plans/plan-details/deferred-findings-sampler/reports/20261125-185425-completeness.md)
with 0 of 2 details, then clears the
[run-grade bundle](../docs/implementation-plans/plan-details/deferred-findings-sampler/reports/20261125-185945-completeness.md)
with 2 of 2 details after tightening the retention proof. Both results are
clean, current and coverage-confirmed. Implementation is pending.

### #156 implementation review — 2026-11-25

The implementation branch `fix/deferred-findings-sampler` is based on the
merged plan at `f687bcc39`. Both steps pass their test gates. The latest full
suite at `508dd5821` passes 15,503 tests with 66 skips. Three plan-to-code
sweeps leave saved reports in the plan's report directory.

The final report-only review of `f687bcc39..508dd5821` reproduces four open
findings. Variations in bullet indentation can drop real findings. A nested
example or misplaced audit-step tag can lend its marker to ordinary prose.
An anchored list item in a Fix annotation can split off from its finding.
A malformed pass can still supply the last dry round. The review log and
verdict are in `/tmp/plan-tool-156-review-verdict.log` and
`/tmp/plan-tool-156-review-verdict.txt` on the implementation machine.

The boundary findings recur with different symptoms across the three
sweeps. Stop adding bullet heuristics and settle a single boundary contract
for conceptual audit replies before another correction round. Preserve
findings and annotations when the layout is ambiguous and require explicit
evidence before granting deferred stop treatment. The implementation
branch remains local.

The owner approves the boundary rule. Commits `2c1085a02`, `26c7d10e7`, and
`aa8688173` close the review counterexamples and the follow-up checkpoint
and material-peer findings. Ambiguous markers use ordinary accounting,
malformed replies supply no dry credit, and resuming requires the updated
counting rule. This stays in the existing parser and sampler. The final
focused re-review of `aa8688173` reports no actionable findings. The full
suite on that commit passes 15,511 tests with 66 skips. Final review verdict
and test output are in `/tmp/plan-tool-156-verified-review.txt` and
`/tmp/plan-tool-156-verified-pytest.log` on the implementation machine.

## Overengineering question in the model-invoking prompts — review ledger

*Opened 2026-11-25.*

| Field | Value |
| --- | --- |
| Opened | 2026-11-25 |
| Change | The "Are we overengineering this?" question is added inside the existing smallest-proof block of the five prompts that carry that directive: the `create` step proposal (`plan_tool/create.py`), `synthesize-body.md`, `detail.md`, `plan-audit.md` and `run.md`. No response field, section or artifact is added. |
| Branch | `prompts/overengineering-question`, from `origin/main` at `b1e79c1bd` |
| Review range | `origin/main..HEAD` |
| Commits | `bf640ac1d` prompts, tests and changelog fragment; `474509b75` note in `integrations/shared/DIRECTIVES.md` § "Explicit overengineering checkpoints"; `7a45618f2` pass-1 fixes; `e1148a4a9` pass-2 fixes |
| Last code commit | `e1148a4a9`; the commit that adds this file follows it |
| Checks run | Full suite `uv run pytest tests/ -q -n auto` at `bf640ac1d`, `7a45618f2` and `e1148a4a9`: 15464 passed, 66 skipped, 0 failed each time. All five contract tests were confirmed red with their source change reverted. |
| Reviewer | `/code-review high`, headless, report-only |
| Disposition | Closed as low-yield convergence, 2026-11-25: pass 1 had four nits and pass 2 eight, no finding above nit, so two consecutive passes added only advisory findings. The counts rose, and several pass-2 findings concern text added in the pass-1 fixes or in this file. The pass-2 fixes (`e1148a4a9`) had not been re-reviewed. Reopened 2026-11-25 for pass 3, which returned two `important` findings. Closed again 2026-11-26 as converged (low-yield): passes 4 and 5 added only nits. See § "Closure — 2026-11-26". |

### Settled decisions (hand to the next reviewer)

- **Five prompts, by sweep.** A search of `plan_tool/` for the smallest-proof directive finds it in exactly these five. Every one carries the question.
- **Deliberately not changed, with the reason.** `apply-finding.md`, `detail-reconcile.md`, `run-reconcile.md` and the roadmap prompts do not carry the smallest-proof directive today. Adding the question there would add a new directive, not extend an existing one. The apply pass is the "before each correction batch" checkpoint, so it is the first candidate if the owner wants the set widened.
- **`docs/evidence/overengineering-checkpoints-test.md` is not edited.** Its statement that these prompts lack the question is a dated 2026-11-12 record.
- **Constraint to preserve.** The question must stay a sentence inside the smallest-proof block. A new field, section, artifact, or check would hit the "no proof ledger" line in `integrations/shared/DIRECTIVES.md` § "Smallest proof first".

### Findings

| Finding | Disposition |
| --- | --- |
| Pass 1, nit: `tests/test_renderer.py` — the new `run` test was inserted inside `test_run_prompt_requires_a_concrete_need_for_new_machinery`, stranding that test's last assertion at the end of the new test. | `fixed 7a45618f2`: the assertion returns to the original test; the original test again fails if the "separate proof framework" clause is removed. Confirmed by reading the file. |
| Pass 1, nit: `tests/test_review.py` — the same split inside `test_plan_audit_prompt_mentions_concept_phrase_consistency`, stranding its last assertion. | `fixed 7a45618f2`: the assertion returns to the original test. Confirmed by reading the file; the `test_create.py` and `test_detail.py` insertions were checked and are intact. |
| Pass 1, nit: `plan_tool/create.py` — "Cut or merge any step…" could merge distinct concerns, against the prompt's single-concern and consumer-work rules. | `fixed 7a45618f2`: the sentence says "Cut"; merging stays governed by the existing rules. |
| Pass 1, nit: `plan_tool/prompts/run.md` — "Remove what no current requirement needs" could read as deleting existing code outside the step. | `fixed 7a45618f2`: now "Remove machinery you added that no current requirement needs". |
| Pass 2, nit: summary tables carry no `Opened` row, though `handoffs/README.md` § "Review ledgers" requires one. | `fixed` in the commit that adds this file: both tables carry the row. |
| Pass 2, nit: the ledger's head row named `7a45618f2`, not the head under review. | `fixed` in the commit that adds this file: the row is "Last code commit", and states that the file's own commit follows it, since a commit cannot name its own hash. |
| Pass 2, nit: the prompt-route decision and the verdicts have no home outside this handoff. | `declined`, not yet applicable: the handoff is not being retired, and the prompt-route decision's durable home is the shipped change (the five prompts, the `DIRECTIVES.md` paragraph, the changelog fragment). "Next" item 2 moves the verdicts before retirement. |
| Pass 2, nit: the handoff cites repo facts by line number. | `declined`: handoffs are temporary records and existing ones cite lines (`run-and-completeness.md` has twelve). |
| Pass 2, nit: `plan-audit.md` — the opening question reads as a mandate to report "could be smaller" without evidence. | `fixed e1148a4a9`: the question is raised as a finding only under the section's existing evidence rule. |
| Pass 2, nit: `plan_tool/create.py` — "Cut any step no current requirement needs" could cut owner-required steps such as backlog bookkeeping. | `fixed e1148a4a9`: cuts only steps no stated outcome, acceptance property or owner choice requires. |
| Pass 2, nit: `run.md` — an 85-column line, and unclear whether required tests and docs are machinery. | `fixed e1148a4a9`: re-wrapped, and required tests and docs are stated not to be machinery. |
| Pass 2, nit: `DIRECTIVES.md` — "This is an explicit session judgment" read as describing the five prompts. | `fixed e1148a4a9`: the prompt-coverage text is its own paragraph after that sentence, and says a contract test pins each prompt. |

### Pass 3 — `/code-review high` findings (2026-11-25)

Scope `origin/main..HEAD` (35 commits; code and tests change only for the overengineering question) at head `49e996cd5`. Method: headless, report-only, run by `claude -p` invoking `/code-review high`; no permission denial. Full report: `.tmp/overengineering-question.code-review-3.md`, stream log beside it. The tool gave no CONFIRMED/PLAUSIBLE verdicts and the findings were not independently re-verified, so each is PLAUSIBLE. The docs half of the focus (the #156 plan and details, BACKLOG.md, this handoff) produced no finding; that is a low-yield result, not proof of absence.

| Finding | Disposition |
| --- | --- |
| 1, important, `plan_tool/create.py:2987`: "Cut any step no stated outcome, acceptance property or owner choice requires" can delete steps the same prompt requires (test-coverage step per item 4, assigned production and consumer-integration steps). Fix: add the carve-out `run.md` has and name those step kinds as staying. PLAUSIBLE. | `fixed 53c08a048`: the sentence now carves out test-coverage and assigned production, update and consumer-integration steps. A new test pins the carve-out and is red with the source reverted. |
| 2, important, `plan_tool/create.py:2988`: the "Cut" imperative drops steps silently, while `synthesize-body.md` and the preceding `create.py` sentence surface an owner-fixed or oversized step list for review. Fix: "flag, or propose cutting"; keep seed-supplied step lists on the surface route. PLAUSIBLE. | `fixed 53c08a048`: "Flag, or propose cutting"; seed-supplied and owner-fixed step lists are surfaced for review, never silently cut. Same test. |
| 3, nit, `plan_tool/prompts/detail.md:308`: "Simplify what no current requirement needs" has no carve-out for required sections, tests and plan guardrails. PLAUSIBLE. | `fixed 53c08a048`: "required sections, tests and plan guardrails are not machinery"; the detail contract test asserts it and is red with the source reverted. |
| 4, nit, `plan_tool/prompts/roadmap-seed.md`, `roadmap-smallest-proof-boundary-header.md`: both carry a smallest-proof block; the changelog and `DIRECTIVES.md` do not say the roadmap prompts were deliberately left out. PLAUSIBLE. | `fixed 53c08a048`: `DIRECTIVES.md` and the changelog fragment name the roadmap, apply-finding and reconcile prompts as deliberately excluded, with the reason. |
| 5, nit, `plan_tool/create.py:2989`: over-long prompt string literal. PLAUSIBLE. | `fixed 53c08a048`: the literal is re-wrapped as part of the finding 1–2 rewrite. |
| 6, nit, `docs/reference/contracts/process.md:11`: the retired "Completeness apply" row change rides this branch but is not in the changelog fragment or a commit of its own. PLAUSIBLE. | `refuted`: the `process.md` change is already its own commit, `411cc105e` "Remove retired completeness apply from process contracts", and edits a contract doc, not `plan_tool/` behavior, so no changelog fragment applies. Confirmed with `git log -- docs/reference/contracts/process.md`. |
| 7, nit, `docs/history/backlog-decisions.md:570`: record #376 holds a "proposed" reopen condition the owner has not confirmed, inside a settled record. PLAUSIBLE. | `fixed c2907caf5`: the #376 record now states that no reopen condition is recorded; the proposal moves to the "Owner direction and evidence checks" section of this file until the owner confirms or replaces it. The owner still has to decide it. |

Settled-decision note for the next reviewer: findings 1 and 2 touch the "Cut" sentence added in `7a45618f2` and reworded in `e1148a4a9`, so they may be self-seeded by pass 1 and 2 fixes. That is a hypothesis; trace it with `git log -S` before choosing between "continue" and "non-converging".

Loop state: all seven rows carry a disposition. Full suite at `53c08a048`: 15465 passed, 66 skipped. Findings 1 and 2 touched the "Cut" sentence from the pass-1 and pass-2 fixes, so they were self-seeded by those edits; both are closed in one rewrite. Pass 4 is next, scoped to `49e996cd5..HEAD`, and must be clean or low-yield.

### Pass 4 — `/code-review high` findings (2026-11-25)

Scope `origin/main..HEAD`, weighted to `49e996cd5..HEAD`; headless and report-only, as in pass 3. Report: `.tmp/overengineering-question.code-review-4.md`. The sandbox denied pytest, so the review ran no tests and did not mutation-check the prompt tests. Result: no correctness bugs, no `important` finding, four nits. This is the first low-yield pass after pass 3's two `important` findings, so one more clean or nit-only pass closes the loop.

| Finding | Disposition |
| --- | --- |
| 1, nit, `plan_tool/create.py:2987`: "Flag, or propose cutting" names no place for the flag. CONFIRMED. | `fixed 1a6a3d348`: the sentence says to name the step in that step's description, which is the existing channel; the test asserts it. Self-seeded by the pass-3 fix. |
| 2, nit, `plan_tool/prompts/detail.md:309`: the pass-3 edit left an unwrapped long line. CONFIRMED. | `fixed 1a6a3d348`: re-wrapped. Self-seeded by the pass-3 fix. |
| 3, nit, `plan_tool/prompts/plan-audit.md:23`: "the evidence rule below" has no stated location. PLAUSIBLE. | `fixed 1a6a3d348`: "in the next paragraph". |
| 4, nit, branch scope: the branch carries the whole #156 sampler plan, its reports, and backlog and history edits beyond its one-concern changelog fragment. CONFIRMED as a fact; the split is an owner decision. | `declined` split, 2026-11-26: the owner asked for one PR from this branch. The PR description names the extra scope (the #156 sampler plan and its reports, backlog and history edits, the `risk-profile-3` seed change, and the `process.md` retirement edit). |

Full suite at `1a6a3d348`: no failures (`.tmp/overengineering-question.pass4-fixes.pytest.log`). Three of four pass-4 nits were seeded by the pass-3 fixes, which is the exit-2 pattern in small; the count is falling and no `important` finding recurs.

### Pass 5 — `/code-review high` findings (2026-11-26)

Scope `origin/main..HEAD`, weighted to `208c0a274..HEAD`; headless and report-only. Report: `.tmp/overengineering-question.code-review-5.md`. No permission denial. Result: four nits, no correctness bug, no `important` finding. The report does not say how far the docs sweep got, so its silence there is not evidence of a clean sweep. Findings were not independently re-verified (PLAUSIBLE).

| Finding | Disposition |
| --- | --- |
| 1, nit, `plan_tool/create.py:2985`: the cut flag is unmarked prose in the step description and ships downstream. Fix proposed: a fixed `Scope question:` phrase. | `declined`: the settled constraint is a sentence inside the existing block with no new convention, and a fixed marker would be a new one that every consumer must then learn. Self-seeded by the pass-4 wording. |
| 2, nit, `plan_tool/prompts/run.md:32`: the "remove machinery" carve-out omits mechanisms the approved detail specifies. | `refuted`: the sentence removes only "machinery you added that no current requirement needs", and a mechanism the approved detail specifies is a current requirement. Confirmed by reading `run.md`. |
| 3, nit, `plan_tool/prompts/plan-audit.md:23`: "the next paragraph" is a positional reference. | `declined`: the reference is correct at this head and a contract test pins the paragraph order; the reorder risk is hypothetical. Self-seeded by the pass-4 wording. |
| 4, nit, `tests/test_create.py:22858`: the `"Cut any step" not in text` assertion cannot fail, and the flag-not-delete property is not pinned. | `refuted` in part: the phrase was the pass-2 wording, so the assertion guards against its return; the property is pinned by the "Flag, or propose cutting", "Test-coverage steps and assigned production" and "never silently cut" assertions, which the mutation check turned red. Left as is. |

### Closure — 2026-11-26

Closed as **converged (low-yield)**: pass 4 and pass 5 each added only nits and no correctness finding, after pass 3's two `important` findings. Two of pass 5's four nits were seeded by the pass-4 wording, so the loop was auditing its own edits. No code changed in response to pass 5, so the head that shipped is the head that was reviewed. Open owner item: confirm or replace the #376 reopen condition (proposal in "Owner direction and evidence checks").

### Tooling note

On this machine `claude` is a wrapper that prints a usage message and exits 0; headless review uses `claude-personal`, which is an alias and so does not expand in a non-interactive shell. Put the prompt before `--allowedTools`, which otherwise consumes it as a value. A piped run reports the last stage's exit status, so read the log before trusting a clean exit.
