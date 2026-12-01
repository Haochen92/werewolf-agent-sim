# Evaluation: assessing the agents and the systems around them

*Level 1 page copy · hybrid draft, 30 November 2026 · awaiting owner review. Organised as: what is
evaluated, establishing that a component works, showing that a change helped, two components followed
all the way through, and what was accepted. The previous draft of the same day (four questions) is in
[`_authoring/evaluation.four-questions-draft.2026-11-30.md`](_authoring/evaluation.four-questions-draft.2026-11-30.md);
the October draft is beside it. Sources are in the comment at the end. The skill's fresh-reader
reviews have not been run on this draft.*

---

In The Ninth Express, one agent's output can become evidence for every other player. A day summary
records who accused whom. Players use it to interpret later claims, decide whom to trust and cast their
votes. When I change the summariser, I might want to know whether it preserves an accusation more
faithfully, whether a player makes better use of that information, or whether the town wins more often.
Each question calls for a different experiment.

None of these can be answered by reading the prompt. I supply instructions and information, and the
model decides how to use them, so the only way to learn what a component does is to run it and examine
what comes out. A wrong output also raises no error: it is as fluent and well-formed as a correct one.

This page first sets out what is evaluated and what a good output means for each part. It then follows
the order in which I design an evaluation: establishing that a component works, and then showing that a
change to it helped. Two components are followed from their objective to their open questions, and the
page ends with the trade-offs I accepted.

## What is evaluated, and what good means

Model calls in the game do different kinds of work, and the kind of output decides how it can be
checked. A summary can be compared with the discussion it summarises. A vote can be compared with the
hidden roles. A label can be compared with a label a person reviewed.

| Kind of output | Components | What a good output is | How it can be checked |
|---|---|---|---|
| **An account of a source** | The day summariser; memory extraction, which turns a finished game into stored lessons. | Faithful to the source: nothing invented, nothing important lost. | Compare with the source, by code where the output is structured and by a reader where it is prose. |
| **A label or a keep-or-discard choice** | Two discussion filters that hold back lines adding nothing; memory deduplication. | It agrees with a label that a person has reviewed. | A set of labelled examples, counting both kinds of mistake: holding a line worth hearing, and letting a repeat through. |
| **A decision against hidden information** | A player's vote or night action. | A good move by the rules of the game, given the true roles. | Code, because the game engine knows every role. |
| **A statement about the game** | What a player says and writes in its private note. | It does not contradict the game record. Deliberate lies and wrong guesses about hidden roles are part of the game, not errors. | Code flags candidates against the record; a reader decides what the statement means. |
| **A ranking** | The memory search that finds lessons for a turn. | Lessons that fit the situation come first. | Relevance labels and a ranking score. |
| **A computed conclusion** | The deduction engine, which tells a player what follows with certainty from what it can see; the code that builds each prompt and decides what each player may see. | Never false, and never revealing another player's private information. | Separate reference code, and deliberately planted faults. |

The last row is ordinary code, not a model call. It is evaluated alongside the model calls because its
output goes into every prompt.

## Part 1: Establishing that a component works

### Starting from the objective

"Does it work" has no answer until working is defined. For the day summariser, I wanted three things:
keep what a player needs on later days, invent nothing, and stay short enough that prompts do not grow
with every day played.

These pull against each other. A summary that says nothing invents nothing and is as short as possible.
So I never judge a change on one of them alone: when a redesign made summaries 55% shorter, the result
that mattered was that players' factual errors on a fixed set of recorded moments stayed where they
were (31% of replies against 32%).

I also separate objectives from constraints. An objective is a quality I want more of. A constraint is
pass or fail on every output: the reply parses, fills the field the game acts on and names a real
player. Constraints are cheap to check and depend on the model and the input, so I check them on
realistic inputs. One candidate model passed all 27 short format probes and then returned prose instead
of a usable move on three of six realistic calls.

The hardest part of an objective is usually one word. For the summariser it is "what a player needs".
I defined it as categories (accusations with their reasoning and defence, role claims, retractions and
stated plans) and refined the list from summaries that had gone wrong in real games. I did not derive
it from what players actually cite when they vote, which would be the stronger basis.

### Choosing how much of the game to run

Next I identify the last event I need to observe. To evaluate a summary's accuracy, I can give two
summarisers the same discussion and compare each output with the transcript. That tests the component
alone, on its own unit of work: one day's summary, one candidate line for a filter, one finished game
for extraction.

To evaluate how a player uses that summary, I also need the player's role, private information and
preceding discussion. A frozen-turn replay reconstructs those inputs from a saved game state and
generates a fresh decision. Holding the history fixed lets me try different versions on the same
situation.

| Scope | What it establishes | What it leaves out |
|---|---|---|
| **One component alone** | Whether the component does its own task better on fixed inputs. | Whether players then decide better. |
| **Frozen turn** | How a change affects one player's decision in a recorded situation. | How other players react to that decision. |
| **Whole game** | How a change affects interacting players and the outcome of the game. | It costs more model calls and varies more between runs. |

The frozen turn is where I tested most changes, because it is cheap and isolates one decision. It has
two limits. Twenty replies to one turn show how the model varies in that situation, not how it behaves
in twenty situations. And the replay ends before another player speaks.

For a question such as whether retrieved advice helps a faction win, the other players' reactions are
part of the effect I want to measure. I use whole games so that a changed accusation can draw a
defence, influence a vote and alter who survives to act the following night. Those games cost more and
vary more, so I reserve that scope for questions that depend on what happens later. An intermediate
scope, replaying one day from a recorded starting state, is designed but not built.

[Explore turn replays and whole games →](replays_and_games/replays_and_games.md)

### Choosing the instrument

**Code, where the game record supplies the answer.** The engine knows every player's hidden role. If I
want to know whether a town vote targeted an opponent, code can look up the target's faction and give a
verdict for every recorded vote. Code can also compare the recipients of a private night result with
the player entitled to receive it. Each failure identifies a particular decision or prompt I can
inspect.

The deduction engine is checked the same way, against a second implementation. Separate test code
enumerates every role assignment compatible with what a player can see, and a conclusion the engine
calls certain must hold in all of them. Across more than 8,000 player views in the recorded runs, no
false conclusion was found. This supports the conclusions the engine does state; evidence about useful
conclusions it misses comes from only four real cases.

[Explore code-based checks →](code_checks/code_checks.md)

**A reader, where the question is one of meaning.** A player who questions someone else's Investigator
claim and a player who claims to be the Investigator may use much the same words. Checking whether a
summary preserved that distinction takes a reader who can interpret the exchange. I use human review
and LLM judges, models that assess another model's output against written criteria.

A judge does not remove subjectivity; the written criteria do, and the judge supplies the labour.
Early judges scored summaries from 1 to 5 on broad qualities, and their scores bunched between 4.4 and
5.0. They caught gross failures, such as a dropped accuser, but could not tell two prompt versions
apart. I moved towards narrow questions that give the judge the original discussion and one specific
requirement, such as whether the summary kept which player made an accusation.

[Explore LLM judge design →](llm_judges/llm_judges.md)

**Decision-level scores, where a win is too coarse.** Each game yields one winning faction but many
votes, eliminations and night actions. When a change is intended to improve targeting, I can score the
targets directly, even in a game the town eventually loses. I aggregate decisions within each game
because votes cast by players who heard the same arguments share a history.

[Explore play metrics →](play_metrics/play_metrics.md)

### Checking the instrument

A score is only useful if the thing producing it is right. There are two separate questions: whether
the instrument is accurate, and whether its score reflects the objective.

| Instrument | How I check it |
|---|---|
| Code checks | Give the checker a known fault and confirm that it fails, including through the runner that feeds it. |
| LLM judges and model-made labels | Compare them with examples whose answers a person has reviewed. |
| Decision-level scores | Test whether the score is associated with winning. |

**A code check can pass without checking anything.** An audit found that the evaluation runner had
omitted required inputs for three checks on private information. Games could pass through the runner
without those checks examining anything. I changed the runner the same day to extract the inputs from
the final game state. Since then I treat the runner's handling of a faulty record as something to test,
as well as the checking function.

**Models agreeing with each other is not the same as being right.** While building training labels for
memory deduplication, I asked three models whether each observation added enough information to keep.
I planned to review disagreements and accept unanimous answers. After finding questionable discard
decisions among the disagreements, I extended my review to the unanimous discards. With model
assistance, I changed 80 of those 373 labels to "keep". Those cases would all have bypassed review
under the original plan. Later panels mixed models from different providers, which did not remove the
need for review.

[Explore reference labels and model-assisted labelling →](reference_labels/reference_labels.md)

**A score can be counted correctly and still stop reflecting the goal.** In the nine-player game, a
higher Healer save rate was associated with town victories. When I repeated the check across 75 games
with the expanded ten-player cast, the association was no longer clear. I could still use the rate to
evaluate how often the Healer protected an ally successfully. A claim that the town's overall play had
improved would need further evidence.

## Part 2: Showing that a change helped

Every change to a prompt, the context or the model is a guess about how the model will respond. On the
first night, unguided actions fell mostly on the lowest-numbered player. Shuffling the player list
looked like the fix. A replay of 32 recorded nine-player boards showed that it changed nothing: the
target stayed on the lowest-numbered other player in 95 of 96 calls, because the model followed the
number and not the position in the list. The guess was wrong, and only the measurement showed it.

A measured difference between two versions has two possible explanations besides the change itself:
something else differed between the runs, or the model's own variation produced it.

### Holding everything else fixed

The starting role assignment affects how a game unfolds. For replay comparisons, I give both versions
the same recorded situations. For whole games, I match the starting role assignments across conditions
and allow the histories to diverge once play begins. Each run records its model, settings, prompts and
code revision, so that an unintended difference can be found afterwards.

The timing of the comparison also matters. In an early memory experiment, I considered reusing games
previously played with memory off as the baseline. A fresh baseline produced fewer town wins despite
unchanged prompts and game logic. On the 20 starting deals played in both periods, the town won 12
times in the earlier period and seven in the later one. The paired comparison was inconclusive (exact
McNemar test, p = 0.18), and I couldn't establish what caused the difference. I reran the baseline
alongside the memory games so that attributing an outcome to memory would require fewer assumptions
about the hosted model across those periods. The memory-experiment runner and the turn-replay tool now
enforce same-window comparisons in code; other whole-game comparisons still depend on scheduling the
runs together.

I also check that a setting did what its name says. In one integration trial, a model returned usable
moves with zero recorded reasoning tokens even though thinking had been requested.

### Measuring the variation of an unchanged version

In one quality evaluation, the same model setting and judges were run twice on the same 14 saved turns.
The judges flagged factual errors in 10% of 70 replies in one run and 16% of 70 in the other. A small
lead over another candidate on a single run would be difficult to interpret against that variation, so
I read a difference against how much an unchanged version moves.

[Explore experimental controls and fair comparisons →](fair_comparisons/fair_comparisons.md)

### Choosing a model

Here the decision is whether a model can take part reliably at an acceptable cost and pace. I begin
with short integration probes, exercise the passing modes on saved gameplay turns, then use whole games
to see how the candidate behaves with other players and how long the live discussion waits for replies.
The candidate that passed all 27 short probes and then returned prose on three of six realistic calls
did so only when tool use was optional, so I kept tool use compulsory for that model. The short probes
had established compatibility. The replay supplied the evidence I needed to choose how the game should
call it.

[Explore model evaluation and admission →](model_admission/model_admission.md)

## Two components, from objective to open questions

### The day summariser

**The objective.** Players never see an earlier day's discussion again; they see it only through the
summary. A mistake in the summary is therefore a mistake every player reads for the rest of the game.

**What the checks found.** In one ten-player game, the Investigator said "I was roleblocked last
night". The summary recorded this as the Investigator claiming to be the wolf that blocks other
players. The next day a town player opened on that claim, the Investigator accepted the false account
of its own past, and it was voted out 7 to 1.

A second finding concerned the summariser's own judgement. An earlier design asked it to check each
claim against the game record. When a stronger model reviewed 66 summaries, the summariser had written
such a check 27 times, and all 27 were judged wrong.

**The decision.** The summariser now only transcribes what was said, into fixed fields. Checking a
claim against the record moved into code, which compares it with what the engine has made public. A
rule in code catches an error however the model phrases it; an instruction to the model only lowers
the chance of it. The roleblock case is now blocked by such a rule, because the instruction alone
could not be shown to prevent a rare failure: it did not recur in 10 replays before or after the fix.

**How each fix was checked.** Each summary that went wrong was frozen as a case and replayed before and
after its fix, five samples a case, with code reading the structured fields. For example, a spoken
denial ("I didn't visit anyone last night") had no field to go in and was lost in 30 of 30 samples;
after a field was added, one model lost none and another lost 7 of 30. These are checks that known
failures stay fixed, not error rates.

**A trade-off.** I tested whether a stronger model would write better summaries: on 6 recorded days,
five samples each, both models had flaws in 18 of 30 summaries. The summariser stayed on the game's own
model.

**What is still open.** No comparison has given players the full earlier discussion in place of the
summary, so I cannot claim that players decide as well with it. There is no error rate for the current
prompt on the current model. Completeness is not measured for the current design, because the judge
that scored it was written for sections the summary no longer contains.

### A player's statements

**The objective.** A player may lie on purpose and may guess wrong about a hidden role. What it should
not do is state something the game record contradicts, or reason from something false, such as "we
have to find the last wolf" after both wolves have died.

**Finding errors.** I screened a sample of games in stages: code flags statements that match known
error patterns, a model reads the flagged candidates, a stronger model rechecks them, and I read the
result. In the nine-player game this gave the only rate I have: 68 of 2,292 public messages, about 3 in
100. I read 90 of the screen's flags myself, and about 8 in 10 were real errors. No rate has been
measured on the ten-player game.

**Diagnosing one.** In a live game an Investigator announced an investigation it had never performed,
and the town voted out an innocent player. The Investigator's private record held its real result, but
in the wording the game uses for publicly revealed roles: "player_5 was revealed as healer", with no
mention that the Investigator had made the check. On the recorded turn, all 20 replies generated with
the original wording invented a check. When the record named the night and said whom the Investigator
had investigated, all 20 replies reported the real result. That supported a wording change for this
failure. The rewording changed two things at once, so the replay does not show which of them mattered.

**Keeping the case.** The turn became a regression case, because it preserves a specific
misunderstanding that a later prompt change could reintroduce. I preserve each such turn with a written
statement of what an accurate reply should respect.

**The largest effect found.** On a fixed set of recorded nine-player moments, letting the model reason
before answering cut flagged replies from 82 to 27 of 267, a larger change than any rewording of the
prompt before it.

**What is still open.** A regression case shows whether one known failure returns in one situation.
Estimating how common errors are in the current game would need a fresh sample across games, and the
judge now used for these checks has not been compared with my own labels.

[Explore the factual error workflow →](factual_errors/factual_errors.md)

## What I accepted, and what is still open

**Frozen turns over whole games for most changes.** A replay costs a small fraction of a game and
isolates one decision. I accepted that it stops before the consequences and covers only the recorded
situations.

**Judges used before they were calibrated.** The current ten-player game's LLM judges have not yet been
compared with human-labelled examples, and they run on the same model as the players, which could give
them shared errors. I use their verdicts as leads for investigation and not as measurements of quality.
The label review described above also had limits: I was the sole human reviewer, and 246 unanimous
keeps went unchecked.

**Quality does not yet decide which models are offered.** A candidate is excluded for integration, cost
or pace. Quality findings are measured and recorded, but two runs of one model already differ by
several points, so the measure cannot rank close candidates.

**Scores validated on the earlier game.** The decision-level scores were checked against winning on the
nine-player game. On the ten-player game the town's voting scores still go with winning; the Healer's
save rate does not, and the combined grades have not been tested.

**Whole-game evidence is limited by cost.** At the batch sizes I could afford, only large effects on
winning are visible.

<!-- Sources for the hybrid draft (2026-11-30).
Structure agreed with the owner in chat, 2026-11-30: what is evaluated (grouped by kind of output);
establishing that a component works (objective, scope, instrument, checking the instrument); showing
that a change helped (controls, variation, model choice); two components followed through; trade-offs.
Tools are introduced where a problem needs them, not in a section of their own.
Base text for the retained passages: evaluation_alt.md and the four-questions draft of the same day
(_authoring/evaluation.four-questions-draft.2026-11-30.md), whose sources comment still applies to
the shared claims. The earlier authoring-source comment (2026-10-25) is in
_authoring/evaluation.three-questions-draft.2026-10-25.md.
New or changed in this draft, with where each was taken from. None was re-verified against logs or
raw data in this pass:
- Opening premise ("cannot be answered by reading the prompt", a wrong output raises no error): the
  section "Why evaluate at all" added to evidence/evaluation/report.md on 2026-11-30.
- Grouping table: components and their checks from evidence/evaluation/report.md ("The system being
  checked") and evidence/evaluation/component_coverage.md. The grouping by kind of output is this
  draft's own arrangement. Left off the page: the addressing classifier and drafting helpers for human
  players, the outcome-bias rewrite, the decision tagger, strategy synthesis and the reranker.
- Summariser objectives and the 55% / 31% against 32% result; categories; "not derived from what
  players cite": evidence/extraction/day_summary/report.md §1, §2, §6. The three objectives as a list
  are the owner's framing from chat, 2026-11-30.
- 27 probes, three of six calls: evaluation_alt.md.
- "Refined the list from summaries that had gone wrong": day_summary/report.md §4, §6 (two observed
  failures; frozen failure cases). Owner to confirm this describes how the categories were refined.
- Rubric scores bunched 4.4–5.0; caught dropped accusers; could not rank versions:
  evidence/evaluation/llm_judge/day_summary.md, L2 points 2–3.
- Deduction engine: more than 8,000 player views (code_checks/code_checks.md); four real failure cases
  for missed conclusions (code_checks.md; evidence/gameplay/deduction/report.md).
- Night-one shuffle: 32 nine-seat boards, 95 of 96 calls, one model
  (evidence/evaluation/evaluation_scopes/turn/experiment_log.md, "Night-1 target check").
- Summariser case study: the roleblock case, 7 to 1 vote, fix in code, 10 replays with no recurrence
  (day_summary/report.md §7); 27 checks all judged wrong across 66 summaries, judged by a stronger
  model (§4, §6); denial lost 30 of 30, then none and 7 of 30 (§6); 18 of 30 on both models (§6); open
  items (§8). Model names left off the page.
- Player's statements: 68 of 2,292, about 3%, nine-seat (factual_errors/report.md); owner read 90
  flags, precision about 0.8 (component_coverage.md, from factual_errors and llm_judge case 1);
  82 → 27 of 267 with a higher thinking budget (factual_errors/report.md, step 4 row; day_summary
  report §6 gives the same result as 31% → 10%). "A larger change than any rewording before it":
  day_summary/report.md §6. Investigator wording: factual_errors/factual_errors.md.
- Healer: 75 games (play_metrics/metric_transfer.md). Town voting scores go with winning on both games
  (evidence/evaluation/report.md, "Play metrics").
- Judges on the same model as the players: evidence/evaluation/report.md, "LLM judges".
- Judge calibration: the owner's echo-gate check finished 2026-11-28 and is not yet in the labelling
  report; the page keeps the general statement until that is written up.
Not run: the skill's editorial and claims reviews.
-->
