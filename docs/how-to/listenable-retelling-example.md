# Worked example: Dana's kitchen

*Part of [Listen to a seed or plan](listenable-retelling.md).*

A retelling of the #548 standing-questions seed, written to be listened to. The
seed describes a file of questions with a revisit date and a named count, and
a read-only command that shows the ones that are due. Read the story aloud or
have it read to you, then answer the questions at the end without looking back.

## The story

Dana runs a forty-seat restaurant, and the question on her mind is this: when
her cooks started a new prep list on Tuesdays, did the kitchen really throw
away less food, or was it just a slow winter?

She asked it in November and never found out. She wrote it on a sticky note,
the note fell behind the fridge, and by spring she had stopped wondering. That
is what she wants to fix, before the waste itself: the forgetting. She wants a
question like this to find her again on a date she chose, with a real number
beside it, so she can decide from what happened and not from a feeling.

She knows what a real number is, because she has been fooled before. For a
month she rated the mood of the kitchen each night, one to five. Every night
came out a three. A number that reads the same whether the answer is yes or no
tells her nothing. Since then she trusts only what she can weigh or count:
kilos in the waste bin, dishes on the menu.

So she makes rules, and each one answers something that went wrong.

The question stays in her one order book, on the page where she first wrote it.
Last summer she kept a whiteboard beside the book, and by August they disagreed
about what was on the menu. Nothing gets a second home.

At the bottom of the page she writes a date, 1 March, and what to count: kilos
binned each night, starting 1 December. Her sous-chef suggests "look again
after three big parties." She says no. Someone would have to decide what makes a
party big, and the arguing would replace the looking. A date nobody can argue
with.

Her nephew Teo, who keeps the books, does the looking. On the date he reads the
page and the scale log, and tells her the numbers. He does not reorder stock,
cross out the question, or say what it means. Once she asked him whether the
food tasted better. He said he cannot weigh that, and she agreed it was not his
job. The deciding is hers, because only she knows what the kitchen is for.

What would count as evidence either way? If kilos fall on busy nights as well
as quiet ones after 1 December, the list is doing something. If they fall
only on quiet nights, it was the season. Neither tells her why a plate was binned.
It tells her where to look.

She starts with two questions: the Tuesday list, and her worry that the menu
grows every season until the kitchen cannot keep up, counted as dishes on the
menu in December and again in March. If she cannot find something to count for
either of those two, she will stop and say so, because a book of questions with nothing to
count is the pile of sticky notes she began with.

On 1 March, Teo reads the page. The numbers here are invented. Quiet nights went
from nine kilos to six. Busy Saturdays went from twenty-two to twenty-one. The
menu went from thirty-one dishes to forty-four.

Dana decides. The list is probably not the lever; the slow season was. She
waits one more month and looks again. The menu she takes to the chef, to ask
what the extra thirteen dishes are for. The questions came back on their dates,
with real numbers, from one book, and nobody decided for her. That was the aim.

## The key

This key is a snapshot of the seed as of 2026-11-30, and its section names
may change after the work ships. The story keeps only the seed's skeleton: its aim, the problems that shaped
it, and the questions to answer. Everything in it is invented, and it uses no
number from the project.

| Story element | Seed concept | Seed section |
| --- | --- | --- |
| The forgotten sticky note | A question left in prose that nothing brings back | Problem statement, Overview |
| "Find her again on a date, with a real number" | The command lists due questions with a check's count | Outcome |
| The mood rating that read three every night | A count that reads the same either way says nothing; the #303 finding-comparison scorer is the real case (it scored a known same-gap pair the same as 99.3% of distinct pairs) | Problem statement |
| The one order book | One question file, `QUESTIONS.md`, and no second store | Architecture, Out of scope |
| The whiteboard that disagreed | The refused second list | Out of scope, Audit guardrails |
| The date and what to count | A `Revisit:` date and a `Check:` name with a start date | Architecture |
| "After three big parties" refused | An event trigger is refused; the date is the only trigger | Architecture, Scope guardrails |
| Teo reads and reports | The read-only `plan-tool questions` command | Outcome, Architecture |
| Teo decides nothing | The command writes nothing, makes no model call, gates nothing | Out of scope, Scope guardrails |
| "He cannot weigh the taste" | No check of a semantic property | Out of scope, Audit guardrails |
| Kilos binned, dishes on the menu | The closed set of checks over saved reports | Architecture |
| Evidence either way, and what counts cannot say | The counts are context and carry no verdict | In scope |
| The first two questions, and the promise to stop | #540 and #545 first; stop if either lacks a countable check | In scope, Audit guardrails |
| The extra dishes taken to the chef | The owner decides from the numbers | Outcome |

**Tests the story is weighed against:** it comes back (the date and the number),
counts only (kilos, dishes), decides nothing (Teo), one place (the book).

**Invented:** every person, number and place. The mood rating stands for the #303
finding-comparison scorer, a real case closed with no action.

**Deliberately omitted, with the reason:**

| Seed section | Reason |
| --- | --- |
| Out of scope (in part) | The refusals the story shows are carried; the full list is better checked by reading |
| In scope (file names, section syntax) | Syntax and file names do not survive speech |
| Expected placement, References | File and module paths, checked by reading |
| Risks | Heading and fence collisions are about text formats |
| Testing, Acceptance criteria | The case list is better checked by reading. This includes one carve-out: a "no plans yet" result meets the criterion and does not trigger the stop rule |
| Deferred | Further checks and event triggers wait for a named question |

## After you listen

Answer these from memory. The expected answer follows each question.

First, two prompts. Say the aim in one sentence. For each choice you remember,
name the test it served: it comes back, counts only, decides nothing, or one
place.

1. **What is Dana trying to find out, and what is she really trying to fix?**
   Whether the Tuesday list cut waste or it was a slow winter. What she is
   fixing is the forgetting: the question should come back on its date with a real
   number.
2. **Why does she trust kilos and dishes but not the mood rating?** The mood read
   three every night, yes or no. A count earns its place only if it would read
   differently when the answer differs.
3. **Why one order book, and no whiteboard beside it?** Two lists drift apart.
   They disagreed by August.
4. **Why did she refuse "look again after three big parties"?** Someone would
   have to judge what a big party is. A date nobody can argue with.
5. **What does Teo do, and what does he not do?** He reads the page and the scale
   log and reports the numbers. He does not reorder stock, cross out the
   question, or say what it means. Dana decides.
6. **Kilos fall only on quiet nights. What does that suggest, and what can it
   not say?** It suggests the season, not the list. It cannot say why a plate was
   binned.
7. **The menu grew from thirty-one dishes to forty-four. What does the count
   show, and what can it not say?** That it grew. It cannot say the menu is too
   big; Dana asks the chef what the extra dishes are for.
8. **What would make her stop early?** If she cannot find something to count for
   either of her first two questions.
9. **Which of the four tests does each of these serve: the date, the kilos, Teo,
   the one book?** It comes back, counts only, decides nothing, one place.

While listening, also note anything that sounded like a rule the seed never
states, which means the story added it, and any rule you expected that never
came up, which means the seed or the story dropped it.
