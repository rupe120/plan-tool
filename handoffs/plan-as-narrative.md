# Plan as narrative

| Section | Opened |
| --- | --- |
| [Listenable retelling of a seed (#549)](#listenable-retelling-of-a-seed-549) | 2026-11-29 |

## Listenable retelling of a seed (#549)

*Opened 2026-11-29.*

| Field | Value |
| --- | --- |
| Outcome | A reader who reviews by ear can turn a seed or plan into a retelling written to be listened to, with a key back to the source and a few questions to check what came through. |
| Backlog | #549 (Route `direct`, Readiness `evidence-gated`). |
| State | One trial built; listening result not yet recorded. |
| Next | The owner listens to the trial and answers its questions. Record the result below, then either write the how-to page and example or close #549 with no action. |

### Settled boundary — do not reopen here

- **#188 stays retired.** `docs/history/backlog-decisions.md` § "#188" refuses
  a narrative-audit command, prompt, sidecar kind, finding source, or gates
  around a model retelling. It also keeps narrative review as an optional
  human technique. This workstream stays inside that allowance.
- **Purpose is access, not judgment.** The retelling helps a reader take in
  the text. It does not assess the plan's coherence, and nothing it shows is a
  finding or verdict.
- **A generating command is a product surface.** It needs new evidence that
  reopens #188's record, and its own backlog entry. #549 does not widen to
  cover it.

### The trial (2026-11-29)

The source is the #548 standing-questions seed
(`docs/implementation-plans/plan-seeds/standing-questions.md`, on branch
`docs/548-shape-decision`). The retelling lives in a private doc,
"Standing questions, told as a story"
(https://claude.ai/artifact/KKBmv7DekkARMxV3Y2vRTL), with five parts:

1. **How the experiment works:** what a listening check can and cannot
   validate. It covers intent, boundaries and refusals. It does not cover code
   claims.
2. **Version A, a different world:** a beekeeper keeps one ledger, ties a
   date tag and an instrument tag to each question page, and an apprentice
   reads the tags under strict habits.
3. **Version B, said plainly:** the seed's real concepts in spoken sentences,
   with no syntax or file names.
4. **The key:** 28 rows mapping each story element to the seed concept and
   section it stands for.
5. **After you listen:** nine questions answered from memory, plus two notes
   for the listener to make. One is any rule that sounded new, which means
   the story added it. The other is any expected rule that never came up,
   which means the story or the seed dropped it.

**Choices made in the trial, and why:**

- **Two versions, not one.** A metaphor is easier to follow by ear, but it can
  add or drop a rule without anyone noticing. The plain version is the
  control.
- **The key runs both ways.** #188's own trial left out a stage the whole plan
  depended on. A key that only maps story elements to the plan cannot see a
  part the story never depicts.
- **Deliberately not carried:** the bullet syntax, file and function names,
  and the Testing case list. None of them hold up in speech, and each is
  better checked by reading.
- **Known weak spot:** in Version A, "the gate" and "the oracle" stand for
  "no gate" and "no model call", and they stretch the metaphor.

### Revision after first listen (2026-11-29)

The owner's first listen found the story readable but hard to judge: nothing
said what the options and choices were to be measured against. The trial now
opens with a grounding intent. It states the seed's purpose in one sentence and
four named tests (it comes back, counts only, decides nothing, one place), and
both versions repeat the intent at their start. At each choice the story names
the test it serves. The after-listening questions now ask the listener to state
the intent and to place each remembered choice under a test.

A second listen found the story still incomplete: the intent sat in a section
beside the story, not inside it. Version A now opens with a scene that shows
the problem (a question written down and never seen again, and what that cost)
and states what the character wants and refuses. It closes with a scene where
the aim is met. Version B ends with the same payoff in plain words. The scenes
add no rule; the key says so.

Carry this into the how-to: the grounding belongs inside the story, as an
opening problem and a closing payoff, not only as a preface.

Carry this into the how-to also: a retelling that lacks a grounding intent and
named tests fails the reader, however clear its prose.

### Listening result

*(empty — pending the owner's listen)*

Record, per version: which questions were answered correctly from memory,
any rule that sounded added, any rule that seemed missing, and whether the
version was easy to follow. Record also whether the listen surfaced a seed
problem the page review missed. That last point matters to #188's reopen
condition, though it does not by itself reopen it.

### Open questions

- If both versions work, should the how-to page recommend the different-world
  form, the plain form, or both?
- What counts as "helped": correct answers alone, or a seed problem found?
  Settle this before the result is recorded, so the gate is not judged after
  the fact.
