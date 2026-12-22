> **Replaced**: this file has been superseded by `docs/implementation-plans/2-structural-renumber-detail-h1s.md`.
> Preserved here for history; do not edit.

## Overview

After `plan-tool split`, `merge`, or `scope-out`, renamed detail files still carry stale `# Step N — …` headings that name the old step number. This plan rewrites each renamed detail file's heading to match its new step id and adds a read-only reference report to each command's summary listing every surviving `step N` or `steps A–B` reference to a moved or carved id. The heading rewrite reuses the old-to-new id map the renumber path already computes; the reference scan is a small shared helper used by all three verbs. No prose is edited — references are reported, never rewritten.

## Problem statement

When `split`, `merge`, or `scope-out` renumbers steps and renames detail files, the `# Step N — …` heading inside each renamed file still names the old step number. Operators reading a detail file after a structural change see a heading that disagrees with the file's actual step id, and surviving `step N` cross-references in detail prose and the plan body silently point at moved or wrong steps — especially after `scope-out`, where a carved step's id is inherited by a different step. There is no warning or report today; the operator must find and assess every stale reference by hand.

## Architecture

The shared renumber path (`apply_narrow` in `plan_tool/scope_out.py` and the split executor's migrate-and-renumber) already computes an old-to-new step id map and repairs `depends_on`. This plan reuses that map for two additions:

1. **Heading rewrite** — deterministic: each renamed detail file gets the heading line rewritten to its new step id. No other content in the file changes.

2. **Reference scan** — a small shared helper, used by `split`, `merge`, and `scope-out`, that scans surviving detail files and the plan body for `step N` / `steps A–B` references to moved or carved ids. For a carved step whose id is now inherited by a different step, the report flags the reference as pointing at the carved step rather than attempting to renumber it. The scan is deterministic text matching — no model calls.

Both additions plug into the existing renumber path and surface their results in each command's summary output.

## Out of scope

- Rewriting prose references, execution-order strings, or Deferred and Input ownership bullets. The ambiguity policy
  (a reference may mean either half of a split step) is undecided, and the report may show rewriting is unnecessary.
- References by step title, archived plans, and test or code symbols that embed a step number.
- Any change to `depends_on` repair, which works.

## Risks

- After a `scope-out`, the carved step's id is inherited by a different step, so a surviving `step N` reference points at
  a real but wrong step. This misleads silently, which is why the report flags such references and does not renumber them.
- A reference to a split step may mean either half of it, so a prose rewrite needs an ambiguity policy that does not exist
  yet.

## Testing

A test splits a fixture plan whose detail files carry headings and cross-references, and asserts that every heading
matches its step id, every surviving reference to a moved id is reported, and the files' prose is byte-unchanged. A
second case carves a step and asserts that references to the carved id are reported.

## Acceptance criteria

- After a `split`, `merge` or `scope-out`, every renamed detail file's heading matches its new step id.
- Every surviving `step N` or `steps A–B` reference to a moved or carved id is listed in the command's output, and the
  files' prose is byte-unchanged.

## Deferred

- A prose rewriter for `step N` references and its ambiguity policy, until the report shows how often operators still
  hand-rewrite the listed references.

## Scope guardrails

- No prose rewriting in this slice: no change to `step N` references, execution-order strings, or Deferred and Input
  ownership bullets in any file.
- No change to `depends_on` repair, archived plans, or references by step title.
- Surviving references are reported, never edited; the files' prose stays byte-unchanged apart from the renamed files'
  headings.

## Audit guardrails

- A prose rewriter and its ambiguity policy are out of scope; the report decides later whether one is needed.
- Stop if a reference cannot be classified without a model call: this is deterministic text scanning.

## Expected placement

- The shared renumber path (`apply_narrow` in `plan_tool/scope_out.py` and the split executor's migrate-and-renumber).
- A small shared helper for the reference scan, and tests using a fixture plan.

## References

- `BACKLOG.md` #180 — the entry this seed implements, narrowed to the heading rewrite and the read-only report.
- `plan_tool/scope_out.py` (`apply_narrow`) — the renumber path that already builds the old-to-new id map.
