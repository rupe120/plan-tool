# Design recommendations

Review of the externally authored design recommendations for `plan-tool`, the owner decisions they leave open, and the scope-creep governance work that came out of it. Each section below is one change or route in this workstream, ordered by the date it was opened; new work in the workstream appends a section here instead of creating a file (`README.md` § "Naming").

| Section | Opened |
| --- | --- |
| [Design recommendations review — handoff](#design-recommendations-review--handoff) | 2026-11-25 |
| [Overengineering question in the model-invoking prompts — review ledger](#overengineering-question-in-the-model-invoking-prompts--review-ledger) | 2026-11-25 |
| [Audit round number (#547) — review ledger](#audit-round-number-547--review-ledger) | 2026-11-28 |

## Design recommendations review — handoff

*Opened 2026-11-25.*

| Field | Value |
| --- | --- |
| Opened | 2026-11-25 |
| Outcome | Decide which of the recommendations enter the backlog, using verified code facts and the settled decisions they touch. |
| Inputs | Two document sets in sibling directories beside this clone: `plan-tool-design-recommendations` (seven files, `00-design-overview.md` to `06-implementation-roadmap.md`) and `agent-development-paradigm-designs` (seven files, `00-paradigm-design-overview.md` to `06-adoption-and-reference-architecture.md`). Neither is tracked here. |
| Review | Two passes, first against the recommendations alone, then with the paradigm documents. The full 1,056-line write-up is `.tmp/design-recommendations.review.md` in this checkout: gitignored scratch, so this section carries the conclusions. |
| Evidence status | The verdicts below are reviewer findings. They are **not** owner decisions and were not independently re-verified, except where a row says so. |
| Disposition | Open. No recommendation is adopted. #540 is folded into the `risk-profile-3` seed (owner decision, 2026-11-25). The #376 history record carries the owner's reopen condition (2026-11-28). #156 shipped 2026-11-26 (PR #312) and the overengineering prompts shipped 2026-11-27 (PR #311); see their sections below. |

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
- **Not reopened without new evidence:** the `completeness-apply` retirement (#376), the refusals recorded under #231 and the #303 closure (2026-11-28), and the three-exits rule with #506.

### Owner decisions still open

1. *(Decided 2026-11-28.)* The #376 retirement can be reopened under the condition recorded in `docs/history/backlog-decisions.md` § "#376". The condition is the owner's best assumption from today's evidence and is revisable.
2. *(Decided 2026-11-28.)* This tool owns the round counter and shows the round number in audit output. **No round limit**: the tool enforces none, so no fourth exit is added and the three-exits rule in `CLAUDE.md` is unchanged. The orchestration layer above it holds no decision logic specific to a tool. The counter display shipped as #547 (`docs/reference/contracts/aidlc-seam.md`, #489, #506).
3. Is #490 the vehicle for durable dispositions? *(Pre-check run 2026-11-28.)* Identity holds for verbatim carry-over (73 of 108 findings in 19 independent same-input re-audits) and breaks for rewording (35 lost their ID; 1 kept its anchor), so #490's stop condition stands and it stays evidence-gated. Whether to author it anyway for the verbatim case is open.
4. *(Decided 2026-11-28.)* No consumer uses this tool's records as approval evidence, so #489 stays parked.
5. *(Decided 2026-11-28, default.)* No consuming repository pilots the paradigm's first experiment now.
6. *(Decided 2026-11-28, default.)* Roadmap rows carry no delivery status or readiness (#504, #385 stay parked).
7. *(Done 2026-11-25.)* The #376 record is committed in `docs/history/backlog-decisions.md` § "Shipped records", and the stale "Completeness apply" row is removed from `docs/reference/contracts/process.md` (`411cc105e`). The reopen condition was added 2026-11-28 (decision 1).
8. *(Decided 2026-11-28, default.)* `docs/reference/ai-assisted-development-policy.md` is unchanged; "a named person approves every merge" stands.
9. *(Decided 2026-11-28, default.)* No evidence-gated entry for gap G1 yet; replay past green-step commits against declared files first.
10. *(Done 2026-11-28.)* The owner confirmed the reopen condition as a best assumption; it is recorded under #376.
11. *(Answered 2026-11-28, from the consumer repository's git history.)* The integration consumer is the Loom repository and the plan is `2-local-execution-mode`. Its scope calibration (Loom commit `633cd88f`, 2026-11-17, "Planned tests 91 -> 43") changed the plan body and five detail files (steps 2 to 6), so it cut the detail bundle and did not only add prose. The plan declared `risk_profile: standard` from its creation commit (`c0ae1f5d`, 2026-11-16) onward. The audit never read that field. Effect on #540: the lever that worked was the bundle, which supports option A, or C as the smallest experiment. The "Owner direction" section's watch-the-next-plans rule stands. The owner asked for a standing-questions mechanism so questions like this are tracked and revisited: #548.

### Recommended order for convergence work (a recommendation, not an owner decision)

Ranked against the goal of limiting scope creep and over-engineering, which reorders the reviewer's list.

1. **#540's decision, now inside `risk-profile-3` question 3.** Closest match to the goal: an integration consumer's plan took thirteen detail-grounded audit rounds and reached 91 planned tests before the owner asked whether it was over-engineered; a hand-written scope calibration cut the tests to 43 and the rounds converged. The audit never reads `risk_profile` (`plan_tool/` references it only in `cli/authoring.py`, `create.py`, `detail.py`, `fingerprint.py`, `schema.py`; `2-risk-profile-2` fenced the audit out on purpose).
2. **#156.** *(Shipped 2026-11-26, PR #312.)* The sampler honors `[out-of-scope-deferred]`; see § "#156 — shipped".
3. **#490** *(pre-check run 2026-11-28: identity breaks on rewording, so it stays evidence-gated)*; the pre-check was: compare finding identities across repeated saved audits of the same unchanged plan (archived plans keep saved reports under `plan-details/*/reports/`). If identity holds, author #490 as a plan shipping `declined`, `accepted-risk` and `reopened` without `departure`; if not, file that and stop, per the entry's own stop rule. #490 reduces re-argument; it does not address findings raised fresh, which is what #540 describes.
4. **Gap G1**, only after replaying past green-step commits against declared files.
5. **#202, #539, #198** stay where they are: they address verification gaps, exit checks and git provenance, not creep.

### The #540 options (scratch memo conclusions)

The memo is `.tmp/backlog-540.decision-memo.md`, gitignored scratch; its conclusions are here. Three options were weighed: **A**, close #540 with the evidence; **B**, demote robustness findings above the declared tier to advisory (the entry's proposal), which rests on a model-judged finding class and changes what blocks convergence, against the repo's rule on semantic properties; **C**, show the audit the tier and rationale as context only, with severity logic unchanged. The recommendation is not to build B yet. After the two consumer facts (decision 11), C is the likely smallest experiment: if the consumer's calibration cut the bundle, the lever is the bundle and not the audit. Not checked: whether the audit's input snapshot or reuse cache would need the tier in its key if the conceptual audit started reading it.

### Gaps found (reported, none changed)

- **G1.** A `run` step's edits outside its declared files are not reported; scope is stated in the prompt and not checked. Reviewer finding by symbol search, not a full trace. Replay green-step commits against declared files before building anything: the false-positive rate decides it.
- `docs/reference/ai-assisted-development-policy.md:79` says `run` flags out-of-scope changes through the scope guard, which the code does not do for `run`.

### Observations on whether the checkpoints work

Measured 2026-11-25 on this checkout. Each is a limit on what can be concluded, not a failure.

- **Git cannot show plan shrinkage.** Across all 224 plan files (live and archived), each file has exactly one step count in its history: plans are committed once, at final shape. #545's staged replay therefore cannot be built from git history alone.
- **Few plans have run under the checkpoints.** The checkpoints landed 2026-11-12 and "smallest proof first" 2026-11-10. Seven plans were created after that, with final step counts 4, 6, 7, 3, 4, 3 and 2. Two have retained logs, and their counts stayed at 3 and 4 through three bare audits.
- **No recorded checkpoint answer.** In 161 retained session transcripts, no turn since 2026-11-12 gives the required answer (outcome, simpler alternative, ruling-out requirement) at a transition. The word appears only in discussion of the checkpoints. No plan body, seed, commit message or handoff for the seven plans records one. Limits: one project folder, visible text only, phrasing matched by pattern.
- **Where proportionality is visible.** The detail files written by the model-invoking prompts carry "Smallest proof" bullets and rejected alternatives (for example `required-guardrail-headings`, 3 of 7 detail files). Keyword counts only; not reviewed for substance.

### Next

1. The overengineering review ledger below is closed (converged, low-yield) and its change is merged; reopen it only for a new pass over new prompt changes.
2. Record the owner's answers to the open decisions above; each answer moves into `BACKLOG.md` or `docs/history/` and leaves this section.
3. *(#490 pre-check and decision 11 done 2026-11-28.)* Choose between #540 options A, B and C using the consumer facts above, or defer to the watch-the-next-plans rule.
4. Watch the next two or three plans end to end. Check whether detail files and plan bodies show the explicit question's effect, and compare with the counts above.
5. Not verified: consumer-repository state, the conversation both document sets summarize, executor environment scrubbing, and whether the host's pull-request pipeline tests the merge result.

### Owner direction and evidence checks — 2026-11-25

- Keep `completeness-apply` retired. The process contract now directs the
  driving session to review the saved findings, apply judged edits and
  re-audit. The owner confirmed the reopening condition on 2026-11-28 and it
  is recorded under #376: independently measured evidence that hand application
  fails in a way a tool-run apply would fix, after the installed-router
  checklist (#518's re-measurement) is in place. A design that only wraps the
  same blind apply in a new command, or asks a model to approve its own edit,
  is the retired shape and does not meet it.
- Close the shared record and identifier proposal, the separate roadmap
  refinement lifecycle, and application capability contracts inside
  plan-tool. Track roadmap residuals in #488 and #272. Keep #202, #539 and
  #198 in their existing routes. A consumer's reliance on plan-tool approval
  evidence is the prerequisite for advancing #489 or revisiting merge policy.
- #303 was reopened 2026-11-28 as a confidence scorer, tested the same day and
  closed with no action: the known reworded pair scored 1 of 3, the same as
  99.3% of 26,180 distinct-finding pairs. Record:
  `docs/history/backlog-decisions.md` § "#303". The #490 pre-check is done and
  its result is in the #490 entry.
- #490 is evidence-gated. Matching saved snapshots show the same conceptual
  correctness gap under different anchors and IDs. The backlog records the
  counterexample.
- The Loom plan declared `standard` throughout, and its scope calibration
  changed five detail files. The `risk-profile-3` seed records both facts.
  Watch the next two or three plans under the overengineering prompt. If
  material robustness findings persist after bundle calibration, test
  audit-visible tier context with severity and blocking rules fixed.

### #156 — shipped 2026-11-26

PR #312 (plan: PR #310) makes the conceptual completeness audit's sampler honor `[out-of-scope-deferred]`. Tagged advisory findings stay in the saved Markdown and sidecar reports and do not count toward novelty or reset a low-yield streak. The sampler does not emit pass-count recommendations. The owner approved conceptual-audit-only parsing of explicit INFO bullets and fenced finding boundaries.

**Don't-repeat (2026-11-25):** boundary findings recurred with different symptoms across three plan-to-code sweeps because each fix added another bullet heuristic. The owner then approved one boundary rule, and it ships: ambiguous markers use ordinary accounting, malformed replies supply no dry-pass credit, a fix annotation does not split a finding from its list item, and checkpoints scored before the malformed-reply protection are invalidated so a resumed audit recounts. Do not add layout heuristics to the parser; extend that rule instead. The contract is in `docs/how-to/pipeline/audit.md` and the changelog fragment `changelog.d/deferred-findings-sampler.md`.

Evidence: full suite 15,511 passed, 66 skipped at `aa8688173`; final focused review of `aa8688173` reported no actionable findings. The plan's saved reports are under `docs/implementation-plans/plan-details/deferred-findings-sampler/reports/`. The `/tmp/plan-tool-156-*` review logs were machine-local and are not a record.

## Overengineering question in the model-invoking prompts — review ledger

*Opened 2026-11-25.*

| Field | Value |
| --- | --- |
| Opened | 2026-11-25 |
| Change | The "Are we overengineering this?" question is added inside the existing smallest-proof block of the five prompts that carry that directive: the `create` step proposal (`plan_tool/create.py`), `synthesize-body.md`, `detail.md`, `plan-audit.md` and `run.md`. No response field, section or artifact is added. |
| Branch | `prompts/overengineering-question`, from `origin/main` at `b1e79c1bd` |
| Review range | `origin/main..HEAD` |
| Commits | `bf640ac1d` prompts, tests and changelog fragment; `474509b75` note in `integrations/shared/DIRECTIVES.md` § "Explicit overengineering checkpoints"; `7a45618f2` pass-1 fixes; `e1148a4a9` pass-2 fixes |
| Last code commit | `1a6a3d348` (pass-4 fixes); merged to `main` as PR #311 on 2026-11-27 (`07dc963cc`) |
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

Headless, report-only, head `49e996cd5`. Two `important` findings reopened the ledger; all seven are dispositioned. Report was `.tmp/overengineering-question.code-review-3.md` (scratch).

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

Headless, report-only. Four nits, no `important`. The sandbox denied pytest, so that pass ran no tests.

| Finding | Disposition |
| --- | --- |
| 1, nit, `plan_tool/create.py:2987`: "Flag, or propose cutting" names no place for the flag. CONFIRMED. | `fixed 1a6a3d348`: the sentence says to name the step in that step's description, which is the existing channel; the test asserts it. Self-seeded by the pass-3 fix. |
| 2, nit, `plan_tool/prompts/detail.md:309`: the pass-3 edit left an unwrapped long line. CONFIRMED. | `fixed 1a6a3d348`: re-wrapped. Self-seeded by the pass-3 fix. |
| 3, nit, `plan_tool/prompts/plan-audit.md:23`: "the evidence rule below" has no stated location. PLAUSIBLE. | `fixed 1a6a3d348`: "in the next paragraph". |
| 4, nit, branch scope: the branch carries the whole #156 sampler plan, its reports, and backlog and history edits beyond its one-concern changelog fragment. CONFIRMED as a fact; the split is an owner decision. | `declined` split, 2026-11-26: the owner asked for one PR from this branch. The PR description names the extra scope (the #156 sampler plan and its reports, backlog and history edits, the `risk-profile-3` seed change, and the `process.md` retirement edit). |

Full suite at `1a6a3d348`: no failures (`.tmp/overengineering-question.pass4-fixes.pytest.log`). Three of four pass-4 nits were seeded by the pass-3 fixes, which is the exit-2 pattern in small; the count is falling and no `important` finding recurs.

### Pass 5 — `/code-review high` findings (2026-11-26)

Headless, report-only. Four nits, no `important`; the report does not say how far its docs sweep got, so its silence there is not evidence of a clean sweep.

| Finding | Disposition |
| --- | --- |
| 1, nit, `plan_tool/create.py:2985`: the cut flag is unmarked prose in the step description and ships downstream. Fix proposed: a fixed `Scope question:` phrase. | `declined`: the settled constraint is a sentence inside the existing block with no new convention, and a fixed marker would be a new one that every consumer must then learn. Self-seeded by the pass-4 wording. |
| 2, nit, `plan_tool/prompts/run.md:32`: the "remove machinery" carve-out omits mechanisms the approved detail specifies. | `refuted`: the sentence removes only "machinery you added that no current requirement needs", and a mechanism the approved detail specifies is a current requirement. Confirmed by reading `run.md`. |
| 3, nit, `plan_tool/prompts/plan-audit.md:23`: "the next paragraph" is a positional reference. | `declined`: the reference is correct at this head and a contract test pins the paragraph order; the reorder risk is hypothetical. Self-seeded by the pass-4 wording. |
| 4, nit, `tests/test_create.py:22858`: the `"Cut any step" not in text` assertion cannot fail, and the flag-not-delete property is not pinned. | `refuted` in part: the phrase was the pass-2 wording, so the assertion guards against its return; the property is pinned by the "Flag, or propose cutting", "Test-coverage steps and assigned production" and "never silently cut" assertions, which the mutation check turned red. Left as is. |

### Closure — 2026-11-26

Closed as **converged (low-yield)**: pass 4 and pass 5 each added only nits and no correctness finding, after pass 3's two `important` findings. Two of pass 5's four nits were seeded by the pass-4 wording, so the loop was auditing its own edits. No code changed in response to pass 5, so the head that shipped is the head that was reviewed. The #376 reopen condition was confirmed 2026-11-28.

### Tooling note

On this machine `claude` is a wrapper that prints a usage message and exits 0; headless review uses `claude-personal`, which is an alias and so does not expand in a non-interactive shell. Put the prompt before `--allowedTools`, which otherwise consumes it as a value. A piped run reports the last stage's exit status, so read the log before trusting a clean exit.

## Audit round number (#547) — review ledger

*Opened 2026-11-28.*

| Field | Value |
| --- | --- |
| Opened | 2026-11-28 |
| Change | `completeness-audit` states `round N` in its `--iterate` summary and saved report header; a round is one audit of a distinct plan and detail revision. Display only. |
| Branch | `direct/audit-round-number`, from `main` at `ba8b4027d` |
| Commits | `3227bad83` feature, tests, changelog fragment, audit guide; `02691d446` backlog and history record; the pass-1 fixes follow in the commit that adds this section |
| Checks run | Full suite at `3227bad83`: 15,524 passed, 66 skipped. Each rule's test was confirmed red with its code reverted, as were both call-site wiring tests and the stderr-note test. |
| Reviewer | `/code-review high`, report-only |
| Disposition | Closed 2026-11-28 as converged (low-yield): pass 5 returned five nits and no `important` finding, after passes 2 to 4 each returned one or more. Pass 5 was run on the pass-4 head, and its findings are dispositioned below. See § "Closure" under pass 5. |

### Pass 1 — findings (2026-11-28)

| Finding | Disposition |
| --- | --- |
| 1, nit, `completeness_phases.py`: a reused audit prints no round line, though the docs say reuse does not raise the number. | `fixed` in part, `refuted` in part: with `--iterate` the sidecar write is never skipped, so reuse still prints the line (the end-to-end test sees `round 1` on an unchanged re-run). The real gap is an audit-only run that reuses a saved audit, which writes no report and prints no summary. The audit guide, changelog fragment and history record now say so. |
| 2, nit, `completeness_phases.py`: a bare `except Exception` makes a failed round computation look like an absent one. | `fixed`: the failure prints `audit round number unavailable (<ErrorName>)` on stderr and the audit continues. A new test pins the note, an unchanged exit code and the absent line, and is red with the note removed. |
| 3, nit, `completeness_report.py`: the plan fingerprint is captured at report time and the detail fingerprint at audit start, so the pair could disagree. | `declined`, then **reversed in pass 2**: the reasoning ("the same capture runs every time, so an unchanged re-run stays one round") only checked the inflation direction. An iterate run that applies fixes saves the post-apply plan fingerprint, so the re-audit of that edited plan matched it and stayed on round 1. Pass 2 finding 1 is this finding with its failure scenario, and it is fixed. |
| 4, nit, `completeness_report.py`: the filename suffix check overlaps the `kind` check, and every saved report is loaded on each audit. | `declined`: the suffix check is a pre-filter that avoids loading other report kinds, and `first_saved_plan_mass` uses the same one; sharing one scan between the two would add coupling for an unmeasured cost. |

### Pass 2 — findings (2026-11-28)

| Finding | Disposition |
| --- | --- |
| 1, important, `completeness_report.py`: the round did not advance on the re-audit that follows an `--iterate` run that applied fixes, because the key used the plan fingerprint read after the apply loop. Verified against `_persist_and_present_report`, which stores that fingerprint as legacy metadata. | `fixed`: the key is the audited revision's plan and detail-bundle digests, captured once at audit start (the identity `resolve_reusable_audit` uses); a report with no audited revision falls back to its saved fingerprints. A new test reproduces the scenario and is red with the revision key disabled. This is the same finding as pass 1 finding 3 with a concrete scenario; that disposition was wrong. |
| 2, nit: a revert to an earlier revision is undercounted by a set of distinct revisions. | `declined` as a defect, `fixed` as a statement: a round is a count of distinct revisions audited, so a revert counts once. The audit guide says so and a test named for the deliberate behavior pins it. |
| 3, nit: every saved report is parsed on each audit. | `declined`, as pass 1 finding 4: the suffix pre-filter skips other report kinds, no cost has been measured, and one shared scan would couple this to `first_saved_plan_mass`. |
| 4, nit: the docstring is seven lines against the one-or-two-line rule. | `fixed`: two lines, citing the audit guide section. |
| 5, nit: audit-only and quiet runs show the round only in the saved report. | `fixed`: the audit guide lists where it shows, including "nowhere else", and the changelog fragment says audit-only and quiet runs show it only in the saved report. |

### Pass 3 — findings (2026-11-28)

The same site (the round key) drew a different symptom in passes 1, 2 and 3: a pair read at two times, the post-apply fingerprint, then two key kinds that never compare equal. Per `CLAUDE.md`, a finding recurring at one site with a new symptom each round means the previous fix had the wrong shape. Pass 2 patched the newest cell. Pass 3 enumerated the case matrix (the current run has or lacks an audited revision, crossed with a saved report that has or lacks one) and replaced the key with a single key space.

| Finding | Disposition |
| --- | --- |
| 1, important: a saved report with no audited revision (a not-sampled run) is keyed by fingerprint and the current run by revision, so an unchanged re-run is counted twice. | `fixed`: one key space. Every report is keyed only on the audited revision's plan and detail-bundle digests, and a report without one is not counted. The plan and detail fingerprints no longer take part in the key. A test pins the mixed case and is red when such reports are counted. |
| 2, important: legacy fingerprint-keyed history inflates the count by one against revision-keyed runs. | `fixed`: same change. Legacy reports are skipped, a deliberate undercount stated in the audit guide ("Deliberately not counted"). |
| 3, nit: the number is derived from surviving final sidecars, so a terminal-quota run's report can repeat a number and archiving can lower it. | `fixed` as a statement: the audit guide says the number is not a monotonic counter and says why. |
| 4, nit: a second function-local alias import of `slug_from_filename`. | `fixed`: one import before the plan-mass block serves both uses. |
| 5, nit: every saved sidecar is parsed on each audit. | `declined`, third time (pass 1 finding 4, pass 2 finding 3): no cost has been measured. The owner can ask for a measurement; no code change without one. |

Mutation record: each of the four failure shapes (counting fingerprint-only reports, keying on the post-apply fingerprint, no guard for a missing revision, dropping the detail digest) is red in its own test.

### Pass 4 — findings (2026-11-28)

| Finding | Disposition |
| --- | --- |
| 1, important: a not-sampled run falls back to the snapshot revision and prints a round, though the guide says it shows the unavailable note and a later run does not count its report; two revisions can show the same number. Verified against `_persist_and_present_report`. | `fixed`: no snapshot fallback. A round is shown only when the run saved an audited revision, so a displayed number is always one that later runs count. The lookup is a small function, `_audited_revision`, tested on a not-sampled result; the test is red when the function invents a revision. An end-to-end not-sampled run was tried and abandoned: the failing-backend trigger still yields a result with an audited revision, and a real not-sampled run needs a halted iterate loop. |
| 2, nit: the key leaves out the seed, project-context and sibling-path digests, which make a saved audit stale for reuse. | `declined` as a defect, `fixed` as a statement: those inputs are not a revision of the plan or its detail. The audit guide says they are deliberately not in the key, and a test names the carve-out and is red when the seed digest joins the key. |
| 3, nit: the #548 entry cites #547, whose backlog entry this change deleted. | `fixed`: it now says "shipped" and points at the history record. |
| 4, nit: the changelog says the header carries the round on every saved report. | `fixed`: "whenever the round can be computed". |
| 5, nit: the not-sampled case is routed through the `ValueError` path and prints `(ValueError)`. | `fixed`: the call site checks for a missing audited revision first and prints `audit round number unavailable (no audited revision)`; the broad catch stays for real faults. |

Provenance: the snapshot fallback in finding 1 was added by the pass-2 fix, so passes 3 and 4 were largely seeded by that edit. It is the exit-2 pattern in § "Driving the convergence loops". The key and the displayed number now share one rule: a number is shown if and only if later runs will count that report.

### Pass 5 — findings (2026-11-28)

Five nits, no `important`. Finding 1 was reproduced before it was fixed.

| Finding | Disposition |
| --- | --- |
| 1, nit: every pre-apply checkpoint save printed `audit round number unavailable (no audited revision)` on stderr, contradicting the final report's round. | `fixed`: reproduced first (an assertion added to `test_iterate_writes_report_and_concise_summary` failed on the note). A checkpoint is crash-recovery evidence and now carries no round and says nothing. The test is red with the guard removed. It was a regression from the pass-4 note fix. |
| 2, nit: a checkpoint with an audited revision got a `round N` header that no later run counts, and an `OSError` on the sidecar write could leave a report claiming a round. | `fixed` in part, `refuted` in part: with finding 1's change checkpoints carry no round, so the "shown if and only if counted" rule holds, and the audit guide says so. The `OSError` half is refuted: the report text is written by that same call, so a failed write leaves no report. |
| 3, nit: `_audited_revision` repeats the `as_dict()`-or-mapping normalisation at two other sites in the module. | `fixed` for the copy this change added: a public `audited_revision_of` in `completeness_report.py` reuses the existing `_qualified_result_payload`, and the inline copy is gone. `declined` for the two older copies (out of scope for #547; a consolidation noticed in passing). Not filed: filing needs machine-verified evidence per `CLAUDE.md`, which has not been gathered. |
| 4, nit: every saved sidecar is parsed on each audit (raised in passes 1, 2, 3 and 5). | `declined` on a measurement: the busiest plan in this repository has 50 saved completeness sidecars and parsing all of them takes 7 ms (best of 3), against model calls that take seconds. Earlier "hundreds of reports" wording came from a figure that was across all plans. |
| 5, nit: a module-level import sits mid-file with `# noqa: E402`. | `declined`: that is this file's convention for per-feature blocks (five existing `# noqa: E402` imports, including the plan-mass block this one is modelled on). |

### Closure

Closed as converged (low-yield) on pass 5: five nits and no correctness finding. Pass 5 itself was seeded in part by the pass-4 edit (finding 1 was a regression from it), which is the exit-2 pattern, so the loop stops here instead of running a sixth pass over its own edits. The head that ships is the pass-5 fix head, which has had the mutation checks and a full suite but no further review pass; that is a stated gap, not a clean bill. Totals: one design replacement at the round key (pass 3), no round limit, no gate, no exit-code change.
