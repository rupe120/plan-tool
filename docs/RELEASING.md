# Releasing

*Part of the plan-tool developer docs. Start at [Contributing](../CONTRIBUTING.md).*

This page says how plan-tool versions are chosen, how a change reaches the
changelog, and how a release is cut. A **release** here is a tagged commit on
`main` plus a changelog entry. plan-tool is installed by `git clone` and an
editable `uv tool install`, so there is no package-index publication. An install
that follows `main` sees every change as it lands. A team that wants a stable build
checks out a tag.

## Choose the version

The version lives in `pyproject.toml` (`[project].version`). The script derives
its next value from the pending fragment categories, with the strongest bump
winning:

| Categories present | At 1.0 and later | Before 1.0 |
| --- | --- | --- |
| **Breaking** | major (`1.2.3` → `2.0.0`) | minor (`0.2.3` → `0.3.0`) |
| otherwise any **Added**, **Changed**, **Deprecated**, **Removed** | minor (`1.2.3` → `1.3.0`) | minor (`0.2.3` → `0.3.0`) |
| only **Fixed** and **Security** | patch (`1.2.3` → `1.2.4`) | patch (`0.2.3` → `0.2.4`) |

At 1.0 and later, compatible features use a minor release and compatible fixes
use a patch. An incompatible public CLI or persisted-contract change must have
an explicit `### Breaking` section explaining the incompatibility and the
user's upgrade action. This section is collected into release notes. Other
categories alone never declare a breaking change: a public removal belongs
under **Breaking** even if it also has a **Removed** entry. The script checks
categories; the author and reviewer judge compatibility. Use `--patch` to
explicitly select a patch for compatible changes even when their categories
would select minor. It refuses any **Breaking** fragment, including before 1.0,
and cannot be combined with `--minor`. Notes keep their original categories.
Do not use `--patch` for a format bump or incompatible public change.

Before 1.0, breaking changes still use a minor bump and retain their **Breaking**
notes. The script does not promote a 0.x release to 1.0 automatically; the first
stable release uses the manual procedure.

**Formats keep their own versions.** Plan, detail and run-log formats have
separate version constants and evolution rules
([`DATA_CONTRACT.md`](../DATA_CONTRACT.md#version-evolution-policy)). A format
version bump requires at least a minor package release; use **Breaking** when
it breaks the supported compatibility contract. The script does not infer a
format bump from prose. Use an appropriate category or `--minor` to raise a
fix-only release to minor. `--minor` never lowers a major bump.

`uv run scripts/release.py --dry-run` prints the current tag, proposed version,
bump and contributing categories/fragments. It explains the pre-1.0 breaking
exception when applicable, without collecting notes, changing files or
committing. A major bump resets both minor and patch; a minor bump resets patch.

## Record each change

A change a user of the tool would notice adds one fragment to `changelog.d/`
in the same branch. The format, the naming rule, and the cases that need no
fragment are in [`changelog.d/README.md`](../changelog.d/README.md).

Jira carries the same fact from the other side. A ticket that ships a
user-visible change has a fragment named for its key. A ticket that needs no
fragment, or that closed without shipping a change, carries the `no-changelog`
label.

## Cut a release

1. Confirm `main` is green, and that every ticket resolved since the previous
   release has either a fragment or the `no-changelog` label. Two checks cover
   the two facts:
   - **Missing fragments.** List the tickets resolved since the previous
     release without the label:
     `project = IPPT AND statusCategory = Done AND resolved >= <previous release date> AND (labels is EMPTY OR labels != no-changelog)`.
     Take the date from the previous tag (`git log -1 --format=%cs vX.Y.Z`); for
     the first release, use the date the board started. Each listed key needs a
     fragment in `changelog.d/`.
   - **Stale fragments.** A fragment whose key is not in that list is stale or
     mistyped, ignoring a suffix such as `-2`. Check by eye any fragment named
     for a slug instead of a key.
2. On a release branch off `main`, run `uv run scripts/release.py --dry-run` to
   see the derived version and the fragments that force it, then run
   `uv run scripts/release.py`. The dry run makes the tree, branch, tag, and
   fragment checks the real run makes and skips the steps that write, so a
   preview that passes can still fail in `uv` or scriv. For an explicit patch,
   run `uv run scripts/release.py --patch --dry-run`, then
   `uv run scripts/release.py --patch`. Bump flags apply only to preparation;
   `--publish` rejects both `--minor` and `--patch`.

   The real run sets `[project].version`, runs `uv lock` and
   `uvx scriv collect --no-edit --no-add` (so a `scriv.collect.*` git setting
   cannot open an editor or stage files), checks that scriv collected exactly
   the categories it derived the bump from, and commits `pyproject.toml`,
   `uv.lock`, `CHANGELOG.md`, and the deleted fragments as `Release X.Y.Z`. A
   failure before the commit restores those paths to HEAD.
3. Push the branch and open a pull request.
   [Check the candidate](#check-the-candidate) before it merges. After it merges, update local
   `main` to the merge commit (or squash commit). With the maintainer's go-ahead,
   run `uv run scripts/release.py --publish --dry-run`, then
   `uv run scripts/release.py --publish`. This explicit publication command
   creates an annotated `vX.Y.Z` when absent, pushes only that tag, and verifies
   the remote target. Existing matching tags, including lightweight tags, are
   preserved as they are. Preparation never publishes a tag.

   For a GitHub destination (a `github.com` push URL), publication then
   creates the tag's GitHub release with `gh`, titled `vX.Y.Z`, with that
   version's `CHANGELOG.md` section as its notes. An existing release is left
   as it is. If the tag is pushed but the release step fails (for example, `gh`
   is missing or not signed in to the repository's owner), the tag stays
   published and re-running `--publish` creates only the missing release; the
   error also names the manual `gh release create` command. Other destinations
   get no release step.

   Publication requires a clean `main` matching the destination's remote main,
   matching package/lock/changelog versions, and no pending fragments. Existing
   tags at another commit are refused; matching published tags are an idempotent
   success. A failed push retains the local tag so the same command can retry.
   Use `--remote NAME` to select a configured remote (default `origin`). One
   push destination is required; publish and verify each host separately.
   Run `git fetch NAME main` first on a newly added GitHub remote: the pre-push
   hook skips history its tracking refs show as published, and without them it
   rescans all of it and blocks on old test fixtures.
   The target is current main: run publication immediately after the release
   merge, before subsequent changes. The script does not identify the release
   PR from Git history. This verifies repository artifacts, not Jira coverage
   or release approval.

Release preparation refuses, with a message, in these cases:

| It refuses when | Do this |
| --- | --- |
| The tree has uncommitted changes, `HEAD` is detached, or the branch is `main` | Commit or stash; check out a release branch off `main`. |
| No tag `v<current version>` exists | The current version is unreleased. [Cut it by hand](#cut-a-release-by-hand). |
| That tag is not an ancestor of `HEAD` | Branch from a commit that contains the tag, such as `main` after the last release merged. |
| The tag for the new version already exists | `v<current version>` is not the latest release; check the tags before releasing. |
| The version is not `X.Y.Z` | [Cut it by hand](#cut-a-release-by-hand); prerelease and build suffixes are outside this script. |
| A pull request merged since the last tag changed `plan_tool/` and added no fragment | Add its fragment on a branch and merge it first. When the change has no user-visible effect, pass `--no-fragment-ok N` for that pull request number (repeatable). |
| `changelog.d/` holds no fragment | Nothing to release. |
| A fragment is not Markdown, has an unknown category, no category, or text before its first category heading | Fix the fragment; the categories are the seven in the table above and `changelog.d/README.md`. |
| `[tool.scriv].categories` in `pyproject.toml` is not the script's seven categories | Map the new category to a bump in `scripts/release.py`, or restore the seven. |
| scriv's output disagrees with the derived categories, or leaves a fragment behind | The script restores the release paths. Read scriv's parse of the fragments before trusting any bump. |
| `git`, `uv lock`, or `uvx scriv collect` is missing or fails; `uv lock` changes more than plan-tool's own version line in `uv.lock`; `pyproject.toml` is unreadable or has no `[project].version` line | Fix the cause and run again; the script restores the release paths first. For a drifted lock, commit the lock update on its own first. |

**The fragment-coverage check.** Both checks cover changes under `plan_tool/`
and changes to the installed skill files. That includes the Claude Code,
Codex, and Cursor `SKILL.md` routers under `integrations/` and
`integrations/shared/DIRECTIVES.md`.

- **Pull requests.** The Bitbucket pipeline and GitHub workflow run
  `scripts/release.py --check-fragment <destination branch>`.
- **Release preparation.** The release command and `--dry-run` check each pull
  request merged on `main` since the last tag whose subject reads
  `Merged in … (pull request #N)`.

Both checks use paths in the pull request diff. For a covered change, add or
amend a file in `changelog.d/`. For a change with no user-visible effect, use a
commit message line `No-changelog: <reason>` with a non-empty reason.
At release time, `--no-fragment-ok N` can acknowledge a deliberate omission by
pull request number. Ordinary docs and tests are outside the path check. The
Jira check in step 1 remains manual.

If the script cannot restore the release paths after a failure, it prints the
`git restore` command to run before retrying.

### Check the candidate

The test suite stubs every model backend, and the release pull request shows
only the version bump and notes. These checks cover what neither can see. They
apply to a release cut by the script or by hand.

1. **Review the whole range** from the previous tag to the candidate
   (`git diff vX.Y.Z..HEAD`), for example with `/code-review high`. Look for
   problems between changes that were reviewed separately, and for breaks
   against the previous release. Fix each finding before the release, or file
   it in the backlog.
2. **Smoke test with a real backend** in a throwaway repository, running the
   candidate build (`uv run --project <clone> plan-tool`):

   | Run | Check after it |
   | --- | --- |
   | `create`, `detail`, `split`, `merge`, `scope-out --apply` | The plan parses, step ids run 1..N, each `detail:` path exists, and each `# Step N` heading matches its step. |
   | `validate` on the repository's existing plans | Plans written by the previous release still load. |
   | Each changelog entry that changes how a backend is called | The new behavior, exercised against the real CLI. |

3. **Record the result** in the release pull request: the commit checked, what
   ran, what passed and what was not exercised.

If `main` gains commits after the check and before publication, check the new
commits too, because publication tags the current `main`.

### Cut a release by hand

The first release, and any release the script refuses, follow the same steps
without it:

1. Pick the version from the first table and set `[project].version` in
   `pyproject.toml`.
2. Run `uv lock`. It rewrites one line of `uv.lock`, plan-tool's own version.
3. Run `uvx scriv collect`. It merges every fragment into `CHANGELOG.md` under
   the new version heading, reading the version from `pyproject.toml`, and
   deletes the fragments it consumed. `changelog.d/README.md` stays.
4. Commit `pyproject.toml`, `uv.lock`, `CHANGELOG.md`, and the deleted
   fragments as `Release X.Y.Z`.
5. Merge the release through a PR, then use `--publish` on updated `main`
   with the same go-ahead rule for pushing the tag.

`plan-tool --version` prints a build's version. In a clone it reads
`[project].version` from `pyproject.toml`, so a bump shows without reinstalling
an editable install; `git describe --tags` in the clone adds the exact commit
between releases once a tag exists. The first release has no earlier tag for the
script to start from, so it is cut by hand, and the maintainer chooses its
version: `v0.1.0` or a later one.

## Deliberately not decided

| Not decided | Why |
| --- | --- |
| Publishing to PyPI or an internal index | Installation stays clone-based; a published package needs its own decisions on naming, credentials, and support. |
| Running release publication from a pipeline | The explicit `--publish` command needs the maintainer's go-ahead. Automated approval and credentials remain separate work. |
| A Fix Version and a `next` release in Jira | The release check above uses resolution dates and `changelog.d/`. Add a Fix Version when someone must ask, after the fact, which release shipped a ticket ([`docs/TRACKING.md`](TRACKING.md#deliberately-not-configured)). |
| Backport branches for old tags | Not needed until a team stays on an old tag; decide when one does. |

## Keep Bitbucket and GitHub synchronized

GitHub is the public home; Bitbucket is the internal review host where `main` is protected. This procedure keeps the two `main` branches identical.

Use one designated integration clone to synchronize `main` on both hosts.
Working clones can push review branches to the review host. Fetch both hosts
before integrating changes so reviewed work from either host joins the same
history. The designated clone has two `origin` push URLs; other working clones
can retain a single push destination.

For each synchronization:

1. Require a clean integration clone. Fetch each host's `main` separately and
   compare the resulting commit IDs and ancestry.
2. Fast-forward when one tip contains the other. If the tips diverge, review and
   merge locally, then test the resulting commit. Different roots require the
   deliberate snapshot procedure below, rather than an unrelated-history merge.
3. Run the required checks on the exact local commit to publish. Bitbucket
   `main` is protected, so that commit reaches it through a pull request from
   the integration branch, never a direct push. Bitbucket may record the merge
   as a new commit; fetch the merged `main`, confirm its tree equals the tested
   tree (retest if it does not), then push that commit to GitHub `main` with an
   ordinary fast-forward push.
4. Read both remote heads back and confirm they equal the commit that passed the
   checks. Two publications are separate operations: if one fails, fetch and
   compare again before retrying. Preserve concurrent remote work; never force
   a routine sync.

### First synchronization after a gap

A push to a host's `main` publishes every commit between its old tip and the new
one. After a long gap, list that range before pushing:
`git log --oneline <github-main>..<bitbucket-main>`. Confirm each commit is
cleared for GitHub. While GitHub is private the push is reversible only by the
deliberate non-fast-forward replacement described under
[Prepare the shared sanitized root](#prepare-the-shared-sanitized-root); once
GitHub is public it is not.

### Accounts and the GitHub repository

The GitHub repository belongs to the `rupe120` account. Run
`gh auth status` before any `gh pr` or `gh repo` command and
`gh auth switch -u rupe120` when another account is active: a command from a
different account fails with "Could not resolve to a Repository" while the
repository is private.

### Integrate a GitHub pull request

A contribution that arrives as a GitHub pull request is merged here, tested, and
published to both hosts. GitHub is never merged into directly.

1. Fetch the pull request head into the integration clone:
   `git fetch <github-url> refs/pull/<N>/head:refs/remotes/github-pr/<N>`.
2. Branch from current Bitbucket `main` and merge the head with `--no-ff`. A
   conflict is resolved here, with the contributor's change reviewed in the
   same step.
3. Run the required checks on the merge commit.
4. Open a Bitbucket pull request for the integration branch and publish as in
   step 3 above. A GitHub `main` that is behind Bitbucket `main` falls under
   [First synchronization after a gap](#first-synchronization-after-a-gap).
5. Close the GitHub pull request with a comment naming the commit that shipped
   it. GitHub does not mark it merged unless the pushed commit contains the
   head, which it does here because the merge commit has the head as a parent.

Rehearsed 2026-11-05 with a throwaway pull request against a GitHub `main` that
was 231 commits behind: the fetch and `--no-ff` merge onto Bitbucket `main` were
clean and the full suite passed on the merge commit (14,726 passed, 67 skipped).
Steps 4 and 5 were not run, because publishing would have pushed the 231
commits; the protected-branch and account rules above were written from that
run, not exercised by a publication.

A developer may keep an ignored local helper for comparison, testing and pushing.
Its location and commands belong in that machine's local reminder, rather than a
tracked installation requirement. Release tags need their own explicit pushes
and verification on both hosts; pushing `main` does not publish a tag.

### Prepare the shared sanitized root

The owner-selected release base is one independently verified sanitized root
for both hosts. Maintain shared ancestry after that base so changes from either
host can be merged locally and pushed back to both.

1. Freeze the selected source commit and exact path inventory from the
   [content selection record](evidence/public-release-content-snapshot.md).
   Include reviewed release guidance in a new selection; preserve modes and
   symlink targets. Export into an independent repository with one parentless
   commit, no shared object storage and no source remotes.
2. Inspect the selected files for credentials and client material; retain the
   owner-approved content and rights decisions. Record the scan scope and any
   unresolved findings. Verify exact exported blobs/modes, repository integrity,
   a clean installation and the required tests. Record source commit, selected
   inventory, root ID and results outside the frozen candidate.
3. Before replacing either host's `main`, obtain owner authorization for the
   concrete root and both destination branches. Record current remote heads,
   preserve a recoverable backup, and coordinate a pause in writes. Replacing
   existing branch history requires a deliberate non-fast-forward operation;
   dual push URLs alone do not perform it. Visibility and organization transfer
   are separate owner-authorized actions. If one host's replacement succeeds
   and the other fails, report the partial state and keep both results; do not
   roll back either result without a reviewed decision.
4. After authorized replacement, verify both `main` tips and their reachable
   history against the approved root. Inventory other branches and tags before
   public visibility; changing `main` alone does not remove other published refs.
   Re-clone working copies from the shared base and rebind the installed CLI and
   skills as described in [Install and update](how-to/install-and-update.md).
5. Resume ordinary synchronization on the shared base. Bring any outstanding
   work across as reviewed changes against that base; merging a pre-snapshot
   branch would reintroduce its ancestry. Keep subsequent commits eligible for
   both hosts.

Candidate preparation and verification are local. Replace remote branches
or change repository visibility only after the owner's separate approval.
The [public synchronization record](implementation-plans/backlog-arcs/backlog-arc-public-release.md#destination-verification)
records the completed #514 verification.
