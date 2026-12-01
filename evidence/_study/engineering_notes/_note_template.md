# U<N>. <Subject>: the concepts, and a review of my system

<!-- Writing rules for every note: docs/writing/core_rules.md (the "Study notes" column of its table). Read it before drafting, and have a fresh reader check the draft (rule 12). -->

**Reading time:** <an honest figure for a first read of the core path; the summary's time beside it> · **Builds on:** <notes or nothing> · **Feeds write-up chapter:** <7 / 8>

**The question these notes answer:** <the guiding question from the README, in the first person: a
problem, broad enough that the whole note is the answer.>

**First answer, before reading on:** two or three sentences, with an example that is not from this
project.

<One line, from U1 on: what the previous note left open that this one takes up.>

## What these notes cover

<Three to five items, each a thing set out below, not a term. The last one is the review of my
system, ending with a claim the code supports.>

**Core and detail.** <Name the three or four core things in one sentence. Then: sections and
paragraphs marked **Detail** go further into how it is built and can wait for a second read.>

**Covered in other notes:** <one list, with note numbers. Said here once, not at each mention.>

<!-- VOICE. These are my own working notes: the general concept in my terms, then a review of my
system. First person for the project ("my server", "I found this on ..."). The concept part is
impersonal or uses the example's own actors ("the shop", "the customer"), never "you", "your
project", "let's", "imagine you are", "you will learn". Nothing addresses a reader as a student. -->

---

# Part 1 — <The concept>

<Start with the whole in a few lines: the question this concept answers and its parts, so each
section has a place to go.>

## 1.x <One idea per section>

<A note has two layers. The CORE path is the three or four ideas named in the header: it gets
the example, the checks and the room. Anything about how a thing is built, or that belongs to
another note, is DETAIL: keep it short, mark it "**Detail.**" (a paragraph) or "Detail: ..." (a
heading), and point to the note that owns it. A first read follows the core path only.>

<Problem first, term second. One example from outside this project, carried through the whole part.
Show the situation going wrong, then name the thing that fixes it, in bold on first use. Say what
the term does not mean where a misreading is likely. Connected paragraphs, with the "because" and
"so" kept in.>

### Check

<After every one or two ideas, one question on the distinction just made, with the answer in a
`<details>` block under the summary "Answer". Never more than about four new terms without one.>

## 1.last <One case, start to finish>

<A single worked timeline that runs through every part of the concept in order: the normal path, and
one failure or disagreement that shows why the concept exists.>

---

# Part 2 — <The choices>

<Tables grouped by the DECISION being made. Things that work together are not alternatives; only
options for the same decision share a table. Columns: Design · What it buys · What it costs · Fits
when · In my system. The last column says where my system uses that row, or "Not used"; a system
can use several rows of one table in different places, so no single row is marked as the choice.
Close with one paragraph: no row is "the better design".>

---

# Part 3 — My Werewolf system

<Open with a situation from the project (an incident or a what-if) that needs the concept. Then walk
the system through the same parts, in the same order, as Part 1.

The rule for this part: every sentence states a specific fact about the system, read from the code
or a dated record for this note. No sentence that could describe any project. Exact symbols, test
names and links go in Appendix B; the numbers and behaviour stay here. Gaps are stated plainly, as
facts.>

### Check

<At least one check on this part.>

---

# Part 4 — What would change at a larger scale?

<What the current design leaves out or would outgrow, and the questions a bigger design has to
answer. Short.>

---

# Part 5 — Worked problems

Each is answered from memory first; my answers are in Appendix A.

## Problem A: The same concepts in another system
<An unfamiliar scenario answered from the concept.>

## Problem B: My system, without Part 3 open
<Three prompts, answered in plain words.>

## Problem C: A claim, checked against the code
<A draft sentence for the write-up that claims slightly too much. What is supported, what isn't, and
the accurate wording.>

## Problem D: <The sharp question>
<The topic's sharp question from the README, unless a check in Part 1 already asked it.>

---

# Part 6 — Summary

<The three or four core things from the header, numbered. Each is one short paragraph in plain
words, followed by a line starting "*My system:*" with my system's answer. This is the page for
a later read, so it must stand without the rest of the note. No rule written for a designer, no
new term.>

### My system in one paragraph

<First person: what the system does, with its numbers, what the choice buys and what it costs.>

<One line: what the next note takes up.>

---

# Appendix A — Answers to the problems

<Answers that state their assumptions.>

---

# Appendix B — Implementation and evidence reference

*Each claim carries its support: **code** (the file and symbol were read), **test** (named; not run
unless stated), **incident** (a dated record), **none** (asserted somewhere, nothing found behind
it). Read against the code on <date>.*

**<Claims, grouped as in Part 3, each ending with its label and `../../../` links.>**

**Incidents on record** — <dated entries, with links.>

**Not established** — <what no record supports.>

**Framework specifics, pointed to** — <where framework-level detail lives; not written up here.>

**Reading** — <path or URL, the named section, and what to take from it.>
