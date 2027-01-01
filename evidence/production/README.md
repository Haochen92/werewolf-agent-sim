# Chapter 7 reports: gathered material and narrative plans

*Started 2026-11-18. Working folder, awaiting the owner's review. Nothing here is page copy.*

## What this folder is for

The engineering notes (`../_study/engineering_notes/`) explain each concept and describe how the
Werewolf system handles it. They state most design decisions, but the reasoning for one decision is
often spread over three places in a note: the choices table in Part 2, the prose in Part 3 and the
evidence in Appendix B. What led to a decision sometimes sits only in another record, such as the
deploy log.

This folder gathers that material per report, without editing the notes. Each report has one plan
file, `<topic>/report_plan.md`, with two parts:

1. **The gathered material.** Every design decision the report would cover, with its reason, the
   alternative, the cost, what the decision rests on, and where each of those is written down.
2. **The proposed narrative.** The order in which the report would tell it, and why that order.

The plans exist so that two questions can be judged before any report is written:

- Do the notes and records hold enough to write the report, or are there holes?
- Does a report add anything a write-up page needs that the note does not already give?

## The plans

| Report | Plan | Built from |
|---|---|---|
| B. When a dependency fails | [dependency_failures/report_plan.md](dependency_failures/report_plan.md) | U1 |
| A. Serving the engine and surviving a restart | [serving_and_restart/report_plan.md](serving_and_restart/report_plan.md) | U0, U2, U3, U4, U14, U15 seed notes |
| C. What a game leaves behind | [records/report_plan.md](records/report_plan.md). No separate report: the report is [`../tracing/report.md`](../tracing/report.md), revised in place on 2026-11-18 | U8, U9, and the existing report `../tracing/report.md` |
| E. A player's key and a player's words | [keys_and_input/report_plan.md](keys_and_input/report_plan.md) | U10, U11, U14 section 3.4 |
| S2. The session and the human turn | [session_and_human_turn/report_plan.md](session_and_human_turn/report_plan.md) | U5, U4 section 3.2 |
| T. What the tests establish | [testing/report_plan.md](testing/report_plan.md) | U13, `docs/testing.md` |

## The format of a plan file

### Part 1: the gathered material

**1.1 The requirements.** What this part of the system must guarantee, as short statements. Each
decision below serves one of them.

**1.2 The decisions.** One block per decision, with these fields. A field with nothing behind it
says "not recorded"; it is never filled in from general knowledge.

| Field | What it holds |
|---|---|
| Decision | What the system does, in one or two sentences |
| Chosen over | The alternatives. Marked **considered at the time** only when a dated record shows it. Otherwise marked **listed in the note**, which means the note names the alternative but no record shows it was weighed when the decision was made |
| Reason | Why this design, as the note or record states it |
| Cost | What the decision gives up or leaves open |
| Rests on | One of: **incident** (a dated failure), **measurement** (a run with numbers), **judgment** (reasoned, nothing measured), **default** (a value nobody chose) |
| Origin | The date and the record where the decision was first made, when one exists |
| Stage | Deployed, committed but not deployed, in the working tree only, or chosen but not built |
| Where it is written | Note sections and records, as relative links |

**1.3 Incidents and measurements.** A dated list, each with its record, and which decision it
supports.

**1.4 Holes.** What a report would need that no note or record holds: a missing reason, a missing
date, a claim with no support, two sources that disagree. Each is written as a question for the
owner.

### Part 2: the proposed narrative

- The one or two sentences the report exists to establish.
- The sections in order, each with one line on what it says and which decisions from Part 1 it
  uses.
- Which decisions are told in full and which get one line, with the reason for the choice.
- What the report adds beyond the note. If the answer is "little", the plan says so.
