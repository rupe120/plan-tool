# Documentation and onboarding

| Section | Opened |
| --- | --- |
| [Two-tier documentation rollout](#two-tier-documentation-rollout) | 2026-11-18 |
| [Scraper output in the onboarding lead](#scraper-output-in-the-onboarding-lead) | 2026-11-19 |

## Two-tier documentation rollout

*Opened 2026-11-18.*

| Field | Value |
| --- | --- |
| Outcome | Give readers a short example they can act on, then link directly to the guide that owns exact behavior, exceptions, or recovery. |
| Shipped | [PR #271](https://bitbucket.org/protagona/plan-tool/pull-requests/271) covers the README slice of #510. [PR #273](https://bitbucket.org/protagona/plan-tool/pull-requests/273) preserves `#start-here` and lands the #377 plan. [PR #275](https://bitbucket.org/protagona/plan-tool/pull-requests/275) ships the installed seed guidance and the corrected due-dates demo. [PR #276](https://bitbucket.org/protagona/plan-tool/pull-requests/276) closes #377. [PR #277](https://bitbucket.org/protagona/plan-tool/pull-requests/277) closes #510 at `b2081217a`. |
| Shipped follow-up | #508, #509, #511, and #512 are on `main`. The release and independent fresh-reader evidence remain tracked separately. |
| Next | Run #515's independent fresh-reader verification. Use its observations to select the next documentation slice under #530. |

### What to carry forward

- **First tier.** Show a representative input, what the reader gets back,
  and the decision they make next. The README opens its first-plan section
  with the owner's demo prompt, “use the plan tool skill to create a website
  scraper cli,” and shows a possible answer to a clarifying question. The
  `due-dates` example follows with linked artifacts and the due-today
  decision. The owner reports the short scraper prompt worked end to end
  after a clarification. The prepared `due-dates` audit transcripts are
  authored examples. [First plan](../README.md#your-first-plan) ·
  [Prepared demo](../docs/demos/getting-started/README.md)
- **Second tier.** Keep exact rules with their existing owners. The same page
  can open with an example and link down to the detailed sections. Keep
  action-changing conditions beside the action, such as confirmed exit before
  recovery and approval before implementation. Use the live README as the
  exemplar for first use and the pilot for the proposed audit and recovery
  openings. [Pilot proposal](../docs/design-plans/example-first-documentation.md) ·
  [Documentation style](../docs/reference/documentation-style.md)

### Local verification

On 2026-11-18, a local source clone on macOS arm64 (macOS 27.2.1, uv
0.9.9, Python 3.13.9) supplied an isolated editable install and a wheel,
both reporting plan-tool 1.6.0. For each install, project-local
`plan-tool install-skill --integration <assistant>` and the same command
with `--copy` passed for Claude Code, Codex, and Cursor in fresh Git
repositories. All 12 installations placed a readable router and sibling
reference in the expected directory. Assistant discovery remains part of
the live walkthrough.

The prepared seed now passes file-backed preflight and selects preparation.
The three guardrail bodies agree across the seed and every prepared plan
checkpoint. The wheel's `plan-tool validate due-dates` passes on each
prepared plan branch. The reading walk stops on `demo/5-detail-audit`;
the audit transcripts are authored and no live backend result is recorded.
A local link check preserves 79 README anchors from the merged pilot and
resolves 80 local links across the README, install guide, and reference
index. The focused create, installer, router, and start-screen suite passes
1,200 tests after the fixture fix.

The [prepared review path](../docs/demos/getting-started/README.md#first-plan-review)
now names both transcripts and the stop at step 5. The local reading walk
confirms that `step.sh live` starts from the previous prepared checkpoint
and that `git show` displays the authored transcript while preserving the
live branch and its HEAD. The [presenter runbook](../docs/demos/getting-started/RUNBOOK.md#when-something-goes-wrong)
uses that read-only route while a command is quiet and requires confirmed
exit before returning to the prepared branches.

### Verification and next pickup

1. **#510 walkthrough verified.** The isolated editable install, project-local
   Codex seed review, and live due-dates continuation reach detail review.
   The live report covers 4 of 4 details with confirmed, current evidence.
   Its `awaiting-human-action` result leaves the sample's stored-date
   validation decision open. The rehearsal uses the reviewed prepared seed
   for `create` and tests the independently drafted seed through intake.
   [Walkthrough evidence](../docs/demos/getting-started/RUNBOOK.md#live-first-plan-walkthrough)

   The [#377 plan](../docs/implementation-plans/archive/2-installed-seed-authoring.md)
   takes the direct route from its [archived seed](../docs/implementation-plans/plan-seeds/archive/installed-seed-authoring.replaced.md).
   The owner authorizes Codex `gpt-6.2-sol` to author and audit the plan.
   The plan reuses the existing shared reference and installer.
   Both bare audits use
   `completeness-audit installed-seed-authoring --iterate --commit --audit-passes 1`
   with that backend and model. The [first report](../docs/implementation-plans/plan-details/installed-seed-authoring/reports/20261118-184624-completeness.md)
   covers 0 of 3 details, confirms current evidence, and reports four
   findings, two of them blocking. Commit `1011f63fa` clarifies canonical-shape
   routing, carried guardrails, the isolated wheel check, and approval before
   commit and create. The [re-audit](../docs/implementation-plans/plan-details/installed-seed-authoring/reports/20261118-184910-completeness.md)
   has the same detail coverage and a fresh conceptual call. It reports
   confirmed, current `advisory-only` evidence with no blockers and no
   budget limit. Detail authoring owns the remaining preparation example
   check for source-backed evidence sections, including Risks.
   The owner authorizes `detail --commit` and the grounded audit.
   `detail installed-seed-authoring --commit -y` writes and commits all
   three details before its automatic audit. The subsequent grounded checks
   use `completeness-audit installed-seed-authoring --iterate --commit --audit-passes 1`.
   All five reports cover 3 of 3 run-grade details and have confirmed,
   current evidence for their respective snapshots.

   | Grounded report | Material changes |
   | --- | --- |
   | [Automatic audit](../docs/implementation-plans/plan-details/installed-seed-authoring/reports/20261118-192500-completeness.md) | Four findings. Clarify fenced-only canonical bodies, strict-step authority, preparation evidence, and active backlog references. |
   | [First re-audit](../docs/implementation-plans/plan-details/installed-seed-authoring/reports/20261118-192922-completeness.md) | Three findings. Specify direct outcomes and refusal recovery, and consolidate the shortcut test. |
   | [Second re-audit](../docs/implementation-plans/plan-details/installed-seed-authoring/reports/20261118-193225-completeness.md) | Two findings. Specify continuation for registered normalized plans and the pending backlog status. |
   | [Third re-audit](../docs/implementation-plans/plan-details/installed-seed-authoring/reports/20261118-193515-completeness.md) | One finding. Extend the approved-seed handoff to the large-document shortcut. |
   | [Last re-audit](../docs/implementation-plans/plan-details/installed-seed-authoring/reports/20261118-193820-completeness.md) | Two findings. Apply the handoff to all authoring entries, prove the CLI selects the approved seed body, and consolidate example intake checks in step 2. |

   The last two rounds audit the prior corrections, so the loop stops under
   the repo's own-edits exit. Commit `ea494bf6d` applies the last two remedies.
   All details parse and a local replay verifies the standalone and legacy
   provenance selection paths. The audit has no clean verdict for the final
   commit. The tool's step 3 authoring fingerprint remains advisory and
   reflects the plan footprint before the tracking paths were added. Step 3's
   detail covers those paths. PR #273 merged the plan and all three details
   to `main` at `f968d7386`.

   `run installed-seed-authoring --step 1 --commit -y` and the equivalent
   step 2 command pass with Codex `gpt-6.2-sol`. The installed Authoring row
   and big-document shortcut lead to the same shared walkthrough. Source
   tests cover all three assistants in default and explicit `--copy` modes,
   and removing either required link from a test-owned copy makes those
   checks fail. The final isolated wheel (plan-tool 1.6.0, Python 3.14.7,
   macOS 27.2.1 arm64) passes the same six install cases outside the source
   checkout. Model-free intake confirms direct readiness for the request
   seed and preparation for the backlog seed.

   A report-only Codex review of `c4f0afd07..b25dfc03a` identifies four
   corrections. `326a1947f` requires renewed seed approval on correction,
   searches the whole approved seed for preparation evidence, verifies the
   CSV preservation limits in the request guardrail, and records the
   verified test command before any live demo implementation approval. The
   focused suite passes 1,194 tests, the wheel repeats all six install
   cases, and removing the CSV preservation limits fails the targeted test.
   The follow-up review of `b25dfc03a..326a1947f` confirms all four remedies
   with no new material issues. The final full suite reports 15,372 passed
   and 66 skipped.
   PR #275 merges the tested guidance and example checks without changes.
   `run installed-seed-authoring --step 3 --commit -y` passes the full test
   gate and marks the plan completed at `5811ce4d1`. PR #276 removes #377
   from the backlog and updates its three active arcs.
   `reconcile-code installed-seed-authoring --all -y` finds zero eligible
   steps because the plan covers guidance, tests, and tracking.
   Review of `f6e6a6f7e..5811ce4d1` finds two stale references. This handoff
   records shipment, and the completed plan and details now point to the
   pre-closure backlog for the original scope.

   A wheel-backed live `create` rehearsal in a disposable consuming repo
   initially refused preparation because the demo seed lacked Risks evidence.
   Commit `b25dfc03a` adds source-backed risks, acceptance criteria, and
   deferrals. The retry publishes and registers a normalized plan, and
   `plan-tool validate due-dates` passes. The prepared reading walkthrough
   reaches detail review with both authored audit transcripts. The [presenter
   runbook](../docs/demos/getting-started/RUNBOOK.md#rehearsal-notes) owns the
   live outcome and recovery steps.
2. **Run #515.** Ask a fresh reader to install and discover the skill, follow
   a short prompt, review the seed and both audits, and stop at detail review.
   Capture the environment, assistant, backend, model, commands and artifact
   paths. Record where the reader guesses or backtracks. The pilot's local
   checks cover 71 legacy README anchors, 76 local links, six skill commands,
   the two prepared audit checkpoints, and CLI validation of the demo plan.
   #515 owns independent fresh-reader evidence. #514's public distribution
   verification is complete.
   [Install guide](../docs/how-to/install-and-update.md) · [Backlog](../BACKLOG.md)
3. **Use #530 for observed stumbles.** If reading the final audit result is
   the friction, start the audit guide with the pilot's paired bare and
   grounded examples and link directly to the qualification rules. If
   recovery is the friction, start with the observed symptom and the next
   command or decision. Check affected links and contract facts in each
   edit. Keep the general link guard under #529. [Pilot examples](../docs/design-plans/example-first-documentation.md#draft-audit-and-recovery-openings) ·
   [Audit result contract](../docs/how-to/pipeline/audit.md#reading-the-final-qualified-result)

### Portable guidance and public installation

[PR #277](https://bitbucket.org/protagona/plan-tool/pull-requests/277) passed
[pipeline #24](https://bitbucket.org/protagona/plan-tool/pipelines/results/24)
at `585ca01d8` and merged at `b2081217a`. The portable guidance, host
selection, install and refresh, and model guidance now ship on `main`.

| Item | Shipped change or verification evidence |
| --- | --- |
| #508 | The installed guide uses the consuming repo's workflow. `CONTRIBUTING.md` retains this repo's protected branch, Bitbucket, approval, and tracking rules. An unrelated `trunk` checkout contains a matching installed Codex pair. |
| #509 | All routers select the tool from the named remote, including SSH hosts. The shared GitHub commands pin the verified repository, and custom targets require confirmation. |
| #511 | Successful installs report refresh and reload steps. Copy refreshes pin the resolved project path. Tests cover all six assistant/mode cases and a conflicting environment root with a path containing spaces. |
| #512 | The shared guide distinguishes driver, backend, model, and effort. It links provider billing pages and preserves runtime selection and defaults. |
| #514 | The public Git URL, pinned tag, editable clone, shared ancestry, and redacted history checks have current evidence. [Destination verification](../docs/implementation-plans/backlog-arcs/backlog-arc-public-release.md#destination-verification) |

The public v1.6.0 tool installs both skill files in all six assistant/mode
cases. Codex reports a usable local login. Claude reports no active login,
and Cursor's read-only discovery attempt stops at its authentication prompt.
Claude and Cursor live discovery remain open. The independent #515 reader
starts from the [README](../README.md) and records the executable,
installation revision, assistant, backend, model, checkpoints, and where
they guess or backtrack. Record the reader's observations before choosing
any #530 edit.

The #529 read-only inventory checked 1,003 relative targets outside archived
bundles, reports, fixtures, and the installed-router sibling exception. Its
two matches are inline code examples. The decision on an ongoing link guard
remains open.

Use the backlog for readiness and scope decisions. Retire this section once
the live pickup and evidence are recorded in their owning documents.

## Scraper output in the onboarding lead

*Opened 2026-11-19.*

| Field | Value |
| --- | --- |
| Scope | Keep the skill-first onboarding order; restore concrete audited-plan positioning and show the scraper plan and code-review output briefly. |
| Review base | `e02cdeffa` on `docs/portable-onboarding-followups`. |
| Evidence | Consuming `test-demo` checkout, application revision `8c3e420`, review checkpoint `8e4926f`, and its committed implementation-review record. |
| Checks | Source/fact review, reading-order and scope review, preserved README anchors, local link checks, and `git diff --check`. |
| Disposition | Two manual documentation passes find no unresolved correctness or completeness issue. No runtime behavior changes; no changelog fragment needed. |

The plan steps and review explanation are condensed excerpts. The 98-test result
and two clean code reviews describe this run after implementation approval,
not a guaranteed result for every invocation. The consumer's tracked
`docs/implementation-plans/plan-details/website-scraper-cli/reports/implementation-review.md`
records the fixes and validation. The original prompt remains verbatim.

Are we overengineering this? The two small snippets are sufficient. Preserve
the existing install, backend, portable guidance and worked-plan sections;
installer behavior stays within the branch's existing scope. Local review
closes as converged. The owner authorizes pushing this branch update.

### Public scraper example

On 2026-11-19 the owner authorizes the public `rupe120/plan-tool-scraper-example`
repository. The complete application, plan, audit reports, tests and review record
are published on its `main` branch. The README lead links directly to this
example so readers can inspect the artifacts behind the condensed snippets.
Local review verifies the destination and preserves existing onboarding anchors;
this is a documentation-only link addition. The owner's earlier request to
merge PR #279 remains pending its CI result.

## README: Update an existing project

*Opened 2026-12-21.*

| Field | Value |
| --- | --- |
| Scope | README only: the first-plan example-run wording and link, a new "Update an existing project" section between "Your first plan" and "Install the skill", a back-link from "Follow a worked plan", and fenced code blocks for prompt examples. |
| Review range | `main..docs/readme-update-existing-project`: the README commit `e6796a960` plus this ledger's own commits. |
| Checks | Full suite with backend binaries stripped from PATH: 16655 passed, 65 skipped. |
| Reviewer | Headless `/code-review` at `high`, findings in `.tmp/readme-update-existing-project-code-review-N.md`. |
| Disposition | Converged after two passes: pass 1 three nits (two fixed, one declined), pass 2 clean. |

### Settled decisions

- Prompt examples are fenced code blocks; the scraper step list stays a blockquote. Owner decision, 2026-12-21.
- "Update an existing project" points at the existing due-dates worked plan, and "Follow a worked plan" links back to it. Owner decision, 2026-12-21; no separate bug-fix example.
- The README lead keeps the skill-first order and links the public scraper example (section "Scraper output in the onboarding lead" above).
- Documentation is forward-looking, and developer docs follow `docs/reference/documentation-style.md` (`CLAUDE.md`).
- The due-dates fixtures and audit transcripts are authored examples, not captured runs (`docs/demos/getting-started/README.md`).

### Review pass 1: `/code-review` high findings (2026-12-21)

Scope: `main..HEAD`, two commits (`e6796a960` README, `b69d838ec` this ledger). Method: headless report-only pass; anchors, fixture paths, step count and the due-today audit finding were checked against the repo. One Bash call (a process-substitution anchor diff) was permission-denied; the pass compared the anchor lists another way. Zero blocking or correctness findings.

1. **Ledger review range says one commit** (nit, CONFIRMED). `main..HEAD` has two commits because the ledger commit is in range. Suggested fix: state both commits. Disposition: fixed in the next commit; the Review range row now names the README commit plus the ledger's own commits, so it stays true as ledger commits are added.
2. **"shows this request end to end" overstates the match** (nit, PLAUSIBLE). The worked prompt adds review checkpoints and stops after detail review; the Update prompt is a bare request. Suggested fix: reword to "shows this change taken through seed, plan and detail review". Disposition: fixed in the next commit; the README sentence now says the worked plan takes this change through seed, plan and detail review.
3. **Prompt fences have no info string** (nit, PLAUSIBLE). The existing finding block uses `text`; the new prompt blocks are bare. No fence lint exists today. Suggested fix: use `text` for non-code fences. Disposition: declined (owner, 2026-12-21): the owner chose bare fences for prompt examples, and no fence lint exists.

### Review pass 2: `/code-review` high findings (2026-12-21)

Scope: `main..HEAD`, four commits at review time. Method: headless report-only pass; verified both pass-1 fixes against the fixtures, re-checked anchors, links and style, and did not re-raise the declined finding. One Bash call was permission-denied; the pass read the same files with other tools. **Zero findings.**

### Convergence status

Converged: two consecutive low-yield passes (pass 1 nits only, pass 2 clean) under the review-ledger rule in `handoffs/README.md`. The change is README prose plus this ledger, so no code or changelog fragment is involved. Findings: 3 nits total; 2 fixed, 1 declined (bare prompt fences, owner choice), none tracked, none pending. The branch is pushed once, after convergence.
