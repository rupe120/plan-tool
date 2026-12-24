# Measurements behind the 2026-12-24 backlog decisions

The criteria, per-case verdicts and scripts for the numbers recorded in
[`docs/history/backlog-decisions.md`](../../history/backlog-decisions.md) and in
the backlog entries dated 2026-12-24. One reader made every judgment. The
scripts are kept as run, not maintained.

**What cannot be recomputed from this repository.** The run logs and stream logs
behind the audit-yield and cache-token figures are local and gitignored. The
roadmap candidates belong to the Integration application.

## Claim-vs-delivery false positives (#110)

- [Definition](claim-vs-delivery-definition.md), written before judging.
- [Verdict and cause for each of the 112 findings](claim-vs-delivery-adjudication.tsv).
- Run from the root of a checkout of commit `03c662f5b`, which still has the
  detector, passing an output directory to each script:
  `claim_vs_delivery_replay.py`, `_replay_ext.py`, `_sample.py`, `_verdicts.py`.
  The verdicts script keys on finding positions, so a changed tree needs a new
  judgment pass.

## Own-removal ids (#438) and uncorrected paragraphs (#440)

Set `ROADMAP_VERSIONS` to the roadmap's `.roadmap-versions/` directory and run
`roadmap_438.py`, then `roadmap_440.py` and `roadmap_440_followup.py`.

Criteria, written before reading the candidates:

- #438: a false positive is flagged text that does not present the removed row
  as current. The entry gave no limit; at most 20% of new items, with at least
  one true positive, was proposed and later accepted by the owner.
- #440: a paragraph is accurate when every statement is still true against the
  candidate's rows. Most accurate (over 50%) means drop.

Paragraphs are named by the first 8 hex digits of the SHA-256 of their text, and
candidates by the first 8 of the version id.

| #438 paragraph | Candidates | Verdict |
|---|---|---|
| `c2507c3b`, `f84559f4` | `1b226aff`, `507f2037`, `8a802c3c`, `94e4a0cb`, `f5af08b5` | true positive |
| `b65d61d5`, `4e3f3186` | `88a09d68` | true positive |
| `54769180` | `d063e01d` | true positive |

| #440 paragraph on `8a802c3c` | Verdict |
|---|---|
| `4a7b7a56`, `c2507c3b`, `352da90f`, `f84559f4` | stale |
| `67752cbe` | stale, and already false in the predecessor |
| `bace4667`, `950ca074`, `332773fd`, `1e3e7c32`, `9cb94408` | accurate (`1e3e7c32` borderline) |

The count is 5 of 10 accurate. The entry's decision rests on leaving `67752cbe`
out of the stale set, a reading made after seeing the data.

## Audit-pass yield and cache-read totals

`audit_pass_yield.py` and `audit_pass_tokens.py` read every run log under
`~/temp`, `~/bitbucket` and `~/github`. `cache_read_totals.py` reads the stream
logs there.

## `modelUsage` against `usage` and the per-message sum

`model_usage_totals.py` reads the same stream logs. Of 1,533 result envelopes,
1,259 carry `modelUsage`. Among those it was never more than 1% below `usage` or
the per-message sum in any of input, cache-read or cache-write tokens, and the
sum of its `costUSD` equalled `total_cost_usd` in all 1,259.

## Batch re-entry probe (#430)

`probe_430.py` ran from a scratch directory with `tests/` on the import path. It
targets the branch before its removal.
