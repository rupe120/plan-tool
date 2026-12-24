# False-positive definition for claim-vs-delivery (written before judging; not revised)
Unit: one finding (plan, token).
TRUE POSITIVE (TP): the plan's acceptance criteria require X to be created, changed or removed
as a deliverable of this plan, and no step's declared files (files:/creates:) is where that work
would land (nor is X itself covered by a declared path). Author would need to add a file/step or drop the claim.
FALSE POSITIVE (FP): anything else. One cause each, first match wins:
  A context   - X is pre-existing code/artifact the criterion only refers to (uses, reuses, preserves,
                reads, compares against, must not change). No delivery needed.
  E negated   - criterion says X is absent / not created / not added / not written.
  C non-artifact - X is a literal value, enum/status string, key value, command or flag spelled as input,
                external/library name, placeholder or example; not something a step ships as a unit.
  G runtime   - X is a file/dir/record produced when the software runs, not authored by a step.
  B in-declared-file - X is a symbol/field/flag/section to be created or changed, and it lives (or would
                naturally live) in a file some step declares; footprint only matches names derived from paths.
  D name-form - X itself is declared but under another spelling/path form (basename, dir, glob, module stem).
UNVERIFIABLE (U): cannot decide whether a declared file is where X's work would land, because
plan-time state is unavailable and today's tree does not settle it.
Each finding also records plan-time state: known (plan and code at authoring visible in git) or not.
Rate = FP/(TP+FP); U reported separately (both bounds).
