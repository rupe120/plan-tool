# Plan as narrative

| Section | Opened |
| --- | --- |
| [Listenable retelling of a seed (#549)](#listenable-retelling-of-a-seed-549) | 2026-11-29 |

## Listenable retelling of a seed (#549)

*Opened 2026-11-29.*

| Field | Value |
| --- | --- |
| Opened | 2026-11-29 |
| Outcome | A reader who reviews by ear can turn a seed or plan into a retelling written to be listened to, with a key back to the source and a few questions to check what came through. |
| Backlog | #549 (Route `direct`, Readiness `evidence-gated`). |
| State | Three versions built and listened to. The owner found Version C the most helpful (2026-11-29). Per-question results are not recorded. |
| Next | Decide whether the owner's verdict satisfies #549's gate (see Open questions). Then write the how-to page around the Version C style, or close #549 with no action. |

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
(https://claude.ai/artifact/KKBmv7DekkARMxV3Y2vRTL), with five parts. Version C, a third version, is described in its own section below:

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

### Version C: a human story that borrows only the seed's skeleton (2026-11-29)

Versions A and B stayed close to the seed's mechanics, and listening to them
kept failing in the same way. First the goal was missing, then what was
counted was unclear, and then abstract sentences remained, such as a slip
reading "one high problem, two medium, three low", where nothing a listener
could picture was being counted. The owner's diagnosis: the retelling was tied
too closely to the plan's mechanics and findings.

Version C (a restaurant owner, Dana, and a nephew who reads the scale log)
takes only the seed's skeleton: the goal, the problems that shaped it, and
the questions to answer. It uses no number from the project. Its counted
things are kilos in a waste bin and dishes on a menu, which need no
explanation. Each rule is attached to the earlier failure that caused it (a
sticky note that fell behind the fridge, a whiteboard that disagreed with the
order book, a mood rating that read three every night). A short key paragraph
maps the story back to the seed's four tests. It has its own set of nine
after-listening questions.

### Listening result (2026-11-29)

- **Most helpful:** Version C, in the owner's judgment.
- **Not recorded:** which after-listening questions were answered correctly
  from memory, any rule that sounded added, any rule that seemed missing, and
  whether a listen surfaced a seed problem the page review missed. That last
  point matters to #188's reopen condition, though it does not by itself
  reopen it.

Carry this into the how-to: write the retelling about a person with a
concrete aim and things anyone can picture counting. Open with the question.
Take from the seed only its goal, its problems and its questions, never its
labels, findings or record formats. Give each rule the failure that caused it.
Keep it short, and make the key do the mapping to the seed, not the story.

### Open questions

- The how-to page should lead with the Version C style. Should it keep the
  beekeeper form (a different world close to the mechanics) and the plain form
  as alternatives, or drop them? The listening result favours C and does not
  evaluate the others.
- What counts as "helped" for #549's gate: the owner's verdict alone, or also
  correct answers from memory and a seed problem found? The owner's verdict
  is recorded above. The gate was meant to be settled before the result, and it
  was not, so the owner decides whether the verdict is enough.
