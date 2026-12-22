> **Replaced**: this file has been superseded by `docs/implementation-plans/2-structural-renumber-detail-h1s.md`.
> Preserved here for history; do not edit.

# Structural renumbering: detail-file headings and surviving step references

Source: `BACKLOG.md` #180. The plan updates that entry when the work ships: remove it once the first slice is complete.

## Outcome

After `plan-tool split`, `merge` or `scope-out`, no renamed detail file's `# Step N — …` heading names a stale step
number, and every surviving prose reference of the form `step N` or `steps A–B` to a moved or carved step id is listed in
the command's output.

## Architecture

- The renumber already computes an old-to-new step id map and repairs `depends_on`. This effort reuses that map.
- The heading rewrite is deterministic: each renamed detail file gets the heading for its new id.
- The reference report is read-only. It scans the surviving detail files and the plan body for references to moved or
  carved ids and prints each with its file and line. For a carved step, the id now belongs to a different step, so the
  report flags the reference as pointing at the carved step; it does not renumber it.
- The scan is a small helper shared by the three verbs.

## In scope

The shared renumber path used by `split`, `merge` and `scope-out`; the detail-file heading rewrite; the read-only
reference report in each command's summary.

## Out of scope / Non-goals

- Rewriting prose references, execution-order strings, or Deferred and Input ownership bullets. The ambiguity policy
  (a reference may mean either half of a split step) is undecided, and the report may show rewriting is unnecessary.
- References by step title, archived plans, and test or code symbols that embed a step number.
- Any change to `depends_on` repair, which works.

## Allowed behavior changes

The heading of each renamed detail file changes, and each command's summary gains a list of surviving references. No
sibling file or plan-body prose is edited.

## Allowed reorganization

Extracting the reference scan into a small shared helper.

## Testing

A test splits a fixture plan whose detail files carry headings and cross-references, and asserts that every heading
matches its step id, every surviving reference to a moved id is reported, and the files' prose is byte-unchanged. A
second case carves a step and asserts that references to the carved id are reported.

## Stop / defer

If a reference cannot be classified without a model call, stop: this is deterministic text scanning. File out-of-scope
findings in `BACKLOG.md` or `BUG_BACKLOG.md`.

## Risks

- After a `scope-out`, the carved step's id is inherited by a different step, so a surviving `step N` reference points at
  a real but wrong step. This misleads silently, which is why the report flags such references and does not renumber them.
- A reference to a split step may mean either half of it, so a prose rewrite needs an ambiguity policy that does not exist
  yet.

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
