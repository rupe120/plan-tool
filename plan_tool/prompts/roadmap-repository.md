## The current repository

**Inspect the current repository before you write.** Read only; change nothing.
A roadmap either starts a project from scratch or applies a large change to an
existing one. Find out which this is.

- **No application code yet:** work from the brief and the supplied artifacts,
  and name nothing as existing.
- **Existing code:** the brief states the change to make. The repository states
  what exists now and what the change has to fit. Reuse the names, ownership,
  and stores the code already has. Include what the change forces on existing
  behavior, such as migration or compatibility. Say in the narrative which parts
  exist and which are new or changed.

Only implemented code counts as existing. A plan, seed, or backlog entry from
outside this roadmap is not a fact, a requirement, or a prerequisite, whatever
its status says. If the brief names such a plan to build on, carry it as a stated
assumption, not as existing code.

The repository does not add requirements. Leave out existing areas the change
does not touch, and do not propose cleanup the brief does not ask for. Where the
brief and the code disagree, record a `pending` decision that says how.
