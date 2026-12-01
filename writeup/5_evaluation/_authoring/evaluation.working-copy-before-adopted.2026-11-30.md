# Evaluation: Assessing agents and their supporting systems

*Level 1 page copy · draft of 30 November 2026 with three running examples · awaiting owner review.
The frame, tables and register follow the owner's pasted draft of the same day; the three examples
(day summariser, a player's turn, the memory system) carry the explanation. Earlier drafts are in
[`_authoring/`](_authoring/). Sources are in the comment at the end. The skill's fresh-reader reviews
have not been run on this draft.*

---

The Ninth Express aims to create a coherent social deduction experience resembling a game played with
humans. In such a game, agents draw reasonable deductions from the information available to them,
respond meaningfully to one another, and make decisions consistent with their objectives. A further
question explored during development was whether agents could improve their play through experience
accumulated across games.

Evaluating these objectives is not straightforward. What constitutes a coherent gameplay experience is
partly subjective, while measures of strategic performance, such as voting accuracy and win rate, are
subject to considerable variation between games.

Attributing these outcomes to individual components is equally difficult. The game consists of
multiple interconnected LLM components, each shaped by its prompt, the context provided to it, the
underlying model, and the surrounding application logic. The output of one component can influence the
behaviour of multiple agents and, consequently, the trajectory of the game. For example, the day
summariser compresses each day's discussion into a representation that agents rely on in later days. An
omission or distortion in the summary can affect how agents interpret earlier events, reason about
other players, and make decisions.

My approach is therefore to evaluate components against their individual responsibilities, examine how
their outputs affect downstream behaviour, and assess whether improvements at the component level
translate into better outcomes at the game level.

Evaluation forms an integral part of development, addressing two fundamental questions: whether the
components and the application behave as intended, and whether proposed changes improve that behaviour.
This page examines these questions using three examples from the project: the day summariser, an
individual player's turn, and the memory system.

## What is evaluated

LLMs perform several distinct functions within the application. The evaluation objectives and methods
depend on the responsibilities of each component and the nature of its outputs.

| Type of output | Components | Evaluation objectives | Evaluation methods |
|---|---|---|---|
| Representation of source information | Day summariser, memory extraction | Faithfulness to the source, preservation of important information and compression where required | Source comparison, deterministic checks, semantic evaluation |
| Classification | Dialogue filters, memory deduplication | Correctly identify meaningful contributions, redundant statements or duplicate observations | Classification metrics against reference labels |
| Strategic decision | Player votes, night actions | Make decisions that advance the faction's objectives | Decision-level metrics derived from game records |
| Natural-language reasoning | Player dialogue, private notes | Reason consistently with available information without introducing unintended factual errors | Deterministic screening and semantic evaluation |
| Retrieval and ranking | Memory retrieval | Prioritise lessons applicable to the current gameplay situation | Relevance labels and ranking metrics |
| Deterministic deductions | Deduction engine, player-specific context construction | Produce valid conclusions and respect information boundaries | Independent reference implementations and rule-based checks |

The deduction engine and context construction are conventional software components, but their
correctness directly affects the information supplied to agents.

### The three examples

**The day summariser** is a model call that runs at the end of each day's discussion. It compresses
that day's dialogue into a concise record. On subsequent days, this record is the only representation
of the discussion available to players, who do not see the original dialogue again. It therefore needs
to preserve the information required for later decisions, attribute each statement to the player who
made it, avoid introducing information that was not present in the discussion, and remain concise as
the number of days increases.

**A player's turn** is a single model call. The player receives the information visible to everyone,
namely the current day's discussion and the record of earlier days, together with its private
information: its role, the results of its night actions and a private note that it maintains between
turns. It returns a statement, a vote or a night action, along with an updated note and its current
assessment of the other players' roles. A turn therefore needs to use the available information
accurately and produce a decision that advances the player's faction. Deceiving other players is a
legitimate part of the game; misstating the facts it was given is not.

**The memory system** allows players to draw on earlier games. After a game has finished, a model call
reads the complete record and writes lessons, each describing what a role did in a particular situation
and what resulted. Duplicate lessons are removed and the remainder are stored. In a later game, before
a player's turn, another call describes the player's current situation and searches the store, and the
most relevant lessons are added to the prompt. Three conditions must hold for this to be useful: the
stored lessons are accurate, the search retrieves lessons applicable to the situation, and the player
makes better decisions as a result. Only the last is reflected in game outcomes, and only across
complete games.

## Part 1: Establishing whether the system works as intended

### Defining objectives and evaluation criteria

Evaluation begins with defining what constitutes a satisfactory output for each component.

For the day summariser, the objectives are to preserve information needed for subsequent decisions,
avoid introducing inaccurate information and reduce the amount of context supplied to agents.

Some objectives are straightforward to measure, such as the reduction in length. Others require more
precise criteria. Evaluating information preservation, for example, first requires establishing what
constitutes important information. For the summariser, I defined it as role claims, accusations and
their supporting arguments, defences, retractions and stated plans. These requirements were informed by
the game mechanics, my own experience of playing social deduction games and my reading of a selection
of game transcripts, and were refined through examining failures in generated summaries. 


Several objectives also need to be considered together, because improving one can come at the expense
of another. When a redesign made the stored summaries 55% shorter, I therefore checked whether players
reading them made more factual errors. On a fixed set of recorded situations, drawn mostly from moments
where players had previously made such errors, the proportion of flagged replies was effectively
unchanged, at 31% and 32% for the two designs. The shorter design was adopted on that basis.

Alongside these quality objectives are operational requirements, such as producing valid structured
outputs and selecting legal actions. These are checked on realistic inputs, since successful generation
on simple test prompts does not establish reliability under actual gameplay conditions.

This pattern recurs across the project: an objective that begins as an abstract quality is made
progressively more concrete until it can be checked. "Preserves what matters" became a list of
categories, and later a set of fixed fields that code can read. "Plays sensibly" became "does not
contradict the game record" and "voted for a member of the opposing faction".

### Choosing the evaluation scope

The scope of an evaluation depends on whether the objective concerns an individual component, an
agent's decision or the behaviour of the interacting system. The three examples correspond to the three
scopes.

| Scope | Approach | What it establishes | Example |
|---|---|---|---|
| **Component-level** | Execute an individual component against fixed inputs. | Whether the component fulfils its intended function. | Comparing a day summary with the discussion it summarises. |
| **Frozen turn** | Reconstruct an agent's turn from a recorded gameplay situation. | How an intervention affects an individual decision. | Regenerating one player's statement or vote. |
| **Whole game** | Execute complete games under the configurations being evaluated. | Effects that accumulate across interacting agents and multiple turns. | Comparing games played with and without memory. |

**Component-level.** To assess a summary's accuracy, the summariser can be evaluated in isolation: two
versions receive the same recorded discussion, and each output is compared with it.

**Frozen turn.** The game saves its state before every turn. This allows the exact inputs a player
received at a recorded moment to be reconstructed, and the turn to be generated again with a single
element changed. Because everything preceding that moment is held constant, differences in the
responses can be attributed to the change.

Frozen-turn replays are particularly useful for investigating undesirable agent behaviour. In one game,
an Investigator announced an investigation it had never performed, and the Town eliminated an innocent
player. The Investigator's private record contained the actual result, but phrased in the wording the
game uses for publicly revealed roles, without stating that the Investigator had performed the check.
Replaying the recorded turn reproduced the error in all 20 generations. After I reworded the record,
none of the subsequent 20 generations exhibited the error. The recorded situation was retained as a
regression case, to detect whether a later prompt change reintroduces the misunderstanding.

However, repeated generations of one turn measure variation within that situation, not performance
across different situations. A frozen-turn evaluation also ends before other agents respond to the
changed decision.

**Whole game.** Whole-game evaluations capture these downstream consequences but require substantially
more model calls and introduce greater variability. The memory system is the clearest case: its
intended effect exists only across turns, so no smaller scope can measure it directly.

A whole-game question can often be broken down into component-level questions first. Before asking
whether memory improves play, I evaluated its parts: whether extracted lessons are consistent with the
game record, whether deduplication retains distinct lessons, and whether retrieval returns lessons that
fit the situation. Each of these is cheaper and less variable than a whole-game comparison. The
limitation is that satisfactory components do not establish the overall effect, which still requires
complete games.

Most targeted interventions are therefore evaluated at the smallest sufficient scope, with whole-game
comparisons reserved for objectives that depend on subsequent interactions.

[Explore turn replays and whole-game evaluations →](replays_and_games/replays_and_games.md)

[Explore factual error investigation and regression evaluation →](factual_errors/factual_errors.md)

### Designing metrics and choosing evaluation methods

Once the evaluation criteria have been defined, the next consideration is how to measure whether they
are satisfied. Different objectives require different metrics and measurement instruments.

**Deterministic evaluation.** Where correctness can be established programmatically, code is preferred
over model-based evaluation. The game engine maintains authoritative records of player roles, votes,
night actions and other events, providing a reference against which structured outputs and decisions
can be evaluated. Whether a Town player's vote targeted a member of the opposing faction, for example,
can be determined for every recorded vote without a model.

These checks are also used to verify numerical fields generated by models, test deductions and detect
covered violations of information boundaries. They provide consistent measurements without additional
model inference costs.

[Explore code-based checks →](code_checks/code_checks.md)

**Semantic evaluation.** Other objectives require interpretation rather than direct comparison with
structured records. A player questioning someone else's Investigator claim may use similar wording to a
player claiming that role. Evaluating whether a summary preserves this distinction requires
interpreting the original exchange.

Human reviewers and LLM judges are used for such evaluations. Depending on the task, the instruments
assign categorical labels, score outputs against a rubric or compare alternative outputs.

Explicit criteria reduce ambiguity and help make these assessments more consistent. Early summary
judges used broad quality ratings whose scores clustered between 4.4 and 5.0, providing little ability
to distinguish alternative implementations. Later judges focused on narrower questions, such as whether
an accusation was preserved and correctly attributed, with the relevant source information supplied.

Deterministic and semantic evaluation can also be combined. In factual error investigations, code
screens dialogue for potential contradictions before a model or human reviewer determines whether the
statements actually express the suspected errors.

[Explore LLM judge design →](llm_judges/llm_judges.md)

**Decision-level metrics.** A faction's victory is the one fully objective measure of whole-game
performance, but it is a coarse one. Each game yields a single outcome that depends on the starting
role assignment and many interacting decisions, so detecting the effect of a change through win rates
alone requires a substantial number of games. Other whole-game qualities, such as whether a discussion
remains coherent, have no objective signal at all and rest on readers.

To obtain more granular measurements, I introduced metrics for specific behaviours, including voting
accuracy, correct eliminations, successful protective actions and the accuracy of agents' role
assessments. These allow an intervention to be evaluated against the behaviour it is intended to
improve. A change intended to improve voting decisions, for instance, can be assessed through voting
accuracy even when the faction eventually loses.

Decision-level metrics complement rather than replace overall game outcomes. Decisions made within a
game also share a common history, which needs to be accounted for when aggregating and comparing
results.

[Explore gameplay metrics →](play_metrics/play_metrics.md)

### Validating measurements and evaluators

An evaluation result depends on both the accuracy of the measurement instrument and the extent to which
the measured property represents the intended objective. These require different forms of validation.

| What is validated | Validation approach |
|---|---|
| Deterministic checks | Test against known valid and invalid cases, verify that the check receives its inputs, and independently compute expected results. |
| LLM judges and model-generated labels | Compare verdicts against reference labels reviewed by a person, and examine the errors. |
| Proxy metrics | Investigate whether the measured behaviour is associated with the broader objective it represents. |

**Validating deterministic checks.** A deterministic checker can produce consistent but incorrect
results. During an audit, three information-boundary checks were found to be passing because the
evaluation runner had not supplied their required inputs. I corrected the runner the same day.
Validation therefore needs to cover both the checking function and the infrastructure that supplies its
inputs.

Independent implementations provide another means of validation. The deduction engine is conventional
code that derives, before each turn, the conclusions that follow with certainty from the game rules and
the information visible to a player, and adds them to that player's prompt. Separate test code
enumerates the role assignments compatible with the same information, and every conclusion presented as
certain must hold across all of them. No false conclusion was found across more than 8,000 recorded
player views, although evidence concerning useful conclusions the engine misses is considerably more
limited.

**Validating semantic evaluations.** LLM judges reduce the cost of evaluating large numbers of outputs,
but their reliability needs to be established against reviewed reference examples. Constructing those
reference datasets is itself an evaluation challenge.

In an earlier memory deduplication experiment, three models independently labelled observations as
redundant or worth retaining. Subsequent review, with model assistance, overturned 80 of 373 unanimous
discard decisions. Reviewing only disagreements would have missed these shared errors. Model-assisted
labelling therefore needs to account for correlated errors, rather than treating model consensus as
ground truth. Later panels incorporated models from different providers, while retaining the need for
review. I was the only human reviewer, which is a limitation of these labels.

[Explore reference labels and model-assisted labelling →](reference_labels/reference_labels.md)

**Validating proxy metrics.** Accurately measuring a particular behaviour does not establish that it
reflects overall performance. Two cases from the project illustrate the risk.

The Healer's successful protection rate was positively associated with Town victories in the earlier
nine-player game. When reassessed across 75 games with the expanded ten-player cast, this association
was no longer clear. The metric remained useful for measuring successful protections, but its value as
a proxy for overall gameplay quality needed to be reconsidered.

The second case comes from the memory system. An earlier design scored each stored lesson by how the
decisions that followed it were graded, and removed lessons whose score fell too low. The grading rules
treated a Town player abstaining from a vote as neutral, so a lesson advising players to abstain when
uncertain could never lose score. It remained in the store, and on 30 paired starting assignments the
Town performed worse with memory on 19. This is an instance of Goodhart's law: a measure that becomes a
target can stop reflecting what it was meant to measure. The grading rule was corrected so that an
abstention on a day when nobody is eliminated counts against the lesson.

Making an objective concrete enough to measure is what makes improvement possible, and it is also what
makes it possible to improve the measure without improving the behaviour. A proxy therefore needs to be
checked against the outcome it represents, and reassessed when the game changes.

## Part 2: Establishing whether a change improves the system

Once evaluation objectives and measurement methods have been defined, they can be used to compare
alternative prompts, context representations, models and supporting components.

The effect of a change cannot be reliably predicted from its design. On the first night, when nothing
yet distinguishes the players, agents' actions fell mostly on the lowest-numbered player. Shuffling the
order of the player list appeared to be the obvious correction. A frozen-turn evaluation showed that it
had no effect: the target remained the lowest-numbered other player in 95 of 96 calls, because the
model followed the number rather than the position in the list.

A measured difference between two implementations may reflect the intended intervention, unintended
differences between experimental conditions or variation in the models' responses.

### Controlling experimental variables

The experimental controls developed throughout the project aim to isolate the intervention being
evaluated.

- **Matched inputs.** Component and frozen-turn evaluations use equivalent recorded inputs. Whole-game
  evaluations use matched starting role assignments, allowing gameplay histories to diverge after play
  begins.
- **Consistent configuration and scoring.** Model settings, prompts, code revisions and evaluation
  criteria are recorded and kept consistent where they are not the subject of the experiment.
- **Execution verification.** Returned outputs and usage information are inspected where experiments
  depend on specific model capabilities or settings. In one trial, a model returned usable moves with no
  recorded reasoning tokens although reasoning had been requested.
- **Contemporaneous baselines.** Baseline and candidate implementations are evaluated within the same
  time window to reduce the influence of potential changes in hosted model services.

The last requirement emerged during an earlier memory experiment. I had intended to reuse games played
previously without memory as the baseline. Regenerating that baseline produced fewer Town victories
despite identical prompts and game logic: across 20 matched starting role assignments, 12 in the
earlier period and 7 in the later one. The difference was statistically inconclusive, and its cause
remained unresolved.

Nevertheless, the discrepancy exposed the uncertainty introduced by comparing implementations evaluated
in different periods. Same-window comparisons are now enforced by some evaluation runners, while other
comparisons still depend on manual scheduling.

### Accounting for variability and interpreting results

Controlling experimental variables does not eliminate differences arising from stochastic model
behaviour.

Repeated sampling is used to characterise variation in responses to equivalent inputs. Evaluating
across multiple recorded situations addresses a separate requirement: establishing whether an observed
effect generalises beyond an individual case.

Repeating an unchanged implementation also helps establish how much variation can occur without an
intervention. In one model evaluation, two runs using the same model settings, judges and 14 recorded
turns produced factual error rates of 10% and 16%, based on 70 responses per run. A small difference
between candidate models would be difficult to interpret against this variation.

The evaluator can introduce additional variability, which I assessed by judging the same saved outputs
again. Where applicable, paired comparisons are used to assess differences between implementations on
matched cases.

[Explore experimental controls and fair comparisons →](fair_comparisons/fair_comparisons.md)

### How evaluation changed the day summariser

The summariser illustrates both questions together: establishing that a component did not behave as
intended, and deciding what to change.

In one game, the Investigator said that it had been roleblocked the previous night. The summary
recorded this as the Investigator claiming to be the wolf that blocks other players. The following day
a Town player raised that claim, the Investigator accepted the incorrect account of its own past, and
it was eliminated by seven votes to one.

A second finding concerned the summariser's own judgement. An earlier design asked it to verify each
claim against the game record. When a stronger model reviewed 66 summaries, the summariser had written
such a verification 27 times, and all 27 were judged incorrect.

I changed the division of responsibility as a result. The summariser now only transcribes what was said
into fixed fields, and verification of claims is performed by code against the information the game
engine has made public. A rule implemented in code applies regardless of how the model phrases its
output, whereas an instruction to the model only reduces the likelihood of an error. Each summary that
had failed was retained as a recorded case and replayed before and after its correction.

What remains unmeasured is whether players decide as well with the summary as they would with the full
earlier discussion. That comparison has not been run.

### Applying the approach to model selection

Model selection combines evaluation at different scopes with the operational requirements of the
application.

Candidates first undergo short integration probes, followed by evaluations on recorded gameplay turns
and then complete games. These stages assess API compatibility, structured output reliability,
behavioural quality, inference cost and response latency.

One candidate passed all 27 short integration probes but returned prose instead of a usable move on
three of six realistic calls when tool use was optional. Evaluating the model on recorded turns exposed
a limitation that the simpler tests had missed, and I made tool use compulsory for that model.

The current experimental admission policy excludes models based on integration, cost and latency
requirements. Behavioural quality findings are recorded but do not automatically determine admission,
particularly given the limitations of the current quality evaluations.

[Explore model evaluation and admission →](model_admission/model_admission.md)

## Practical trade-offs and remaining limitations

The evaluation approach balances the strength of evidence required for engineering decisions against
the available inference budget and time for manual review.

| Approach adopted | Trade-off |
|---|---|
| Frozen-turn evaluation for most targeted changes | Lower cost and greater experimental isolation, but subsequent interactions are not captured. |
| LLM judges and model-assisted labelling | Greater evaluation coverage at lower human-review cost, but assessments remain subject to evaluator errors. |
| Decision-level proxy metrics | More granular feedback, but improvements do not necessarily translate into better overall gameplay. |
| Recorded failures as regression cases | Targeted coverage of known problems, but limited evidence about their prevalence in ordinary gameplay. |
| Small batches of whole-game evaluations | Practical within the inference budget, but limited ability to distinguish smaller effects from sampling variability. |

Human calibration of the current ten-player game's LLM judges remains incomplete, and the judges run on
the same model as the players, which could give them shared errors. Their assessments are therefore
used primarily to guide investigation rather than as independently validated measurements of quality.

The memory system's current design has not been compared with and without memory in complete games, so
this page describes how it was evaluated and makes no claim about its effect on play.

Other priorities include expanding evaluation coverage across gameplay situations, reassessing proxy
metrics as the game evolves, and automating existing regression checks and experimental controls.

The evaluation work has not only informed changes to the agents and their supporting components, but
also exposed weaknesses in the methods used to assess those changes. Both are necessary considerations
when developing a reliable LLM-powered application.

<!-- Sources for this draft (2026-11-30).
Frame, both tables, headings, the list of controls, the trade-off table and most bridging sentences:
the owner's pasted draft of 2026-11-30 (the third pasted that day). Owner rulings in chat the same day:
three running examples, one per scope (day summariser, a player's turn, the memory system); each
component introduced by what it is, when it runs, who reads its output and what it therefore needs to
do; a formal register; showcase and explain, not prove (statistical detail left to the Level 2
pages); bridging sentences are kept; extraction is described as running after a game has finished.
Earlier drafts and their sources comments: _authoring/evaluation.hybrid-draft.2026-11-30.md,
_authoring/evaluation.four-questions-draft.2026-11-30.md,
_authoring/evaluation.three-questions-draft.2026-10-25.md.
Claims changed from the pasted draft, each for a reason given in chat:
- Boundary checks: "I corrected the runner the same day" restored (map.md, handle with care).
- Validation table: the row on human-generated labels with "independent review and adjudication" was
  removed and "measure agreement" dropped, because the records show one human reviewer and no measured
  agreement between readers; "I was the only human reviewer" added beside the label review.
- "Classification metrics against reviewed reference labels" reads "against reference labels": the
  filters were checked against model readers (evidence/evaluation/component_coverage.md).
- Evaluator variability: stated as done (nine-seat: totals moved by 1 to 2 of 267 on re-judging;
  component_coverage.md), without the number on the page.
- Limitations: judges run on the same model as the players (evidence/evaluation/report.md).
- The exact McNemar test and p-value were taken off the page (owner: not a research report); they are
  on fair_comparisons/paired_baseline.md.
Added, with where each came from. None was re-verified against logs or raw data in this pass:
- The three component introductions: evidence/extraction/day_summary/report.md §1; evidence/evaluation/
  report.md ("The system being checked"); component_coverage.md. Wording agreed in chat.
- "Fixed fields that code can read"; the roleblock case, seven votes to one; 27 verifications all judged
  incorrect across 66 summaries, by a stronger model; transcription with verification in code; failed
  summaries replayed before and after; no comparison with the full discussion:
  evidence/extraction/day_summary/report.md §2, §4, §6, §7, §8.
- Summariser criteria "informed by ... my own experience of playing social deduction games and my
  reading of a selection of game transcripts": the owner's statement in chat, 2026-11-30. The owner did
  this personally and it is not in any record; the systematic, large-scale analysis was not done.
- Investigator record phrased as a public reveal: factual_errors/factual_errors.md.
- Memory broken into component checks: component_coverage.md (extraction, deduplication, query writer).
- Goodhart case: evidence/credit/report.md (abstain graded neutral; worse with memory on 19 of 30
  paired boards; the corrected rule). The credit report adds that the town result leans negative
  without being statistically established (p ≈ .06); the page says only "performed worse on 19".
  Owner to decide whether that limit should be stated on the page. It belongs to the earlier design.
- "The memory system's current design has not been compared with and without memory in complete games":
  component_coverage.md, strategy synthesis H ("never compared on ten seats").
- Night-one shuffle, 95 of 96 calls: evidence/evaluation/evaluation_scopes/turn/experiment_log.md.
- Zero reasoning tokens in one trial; 10% and 16% of 70; 27 probes and three of six calls; 80 of 373;
  75 games; more than 8,000 player views: as in the earlier drafts.
- Judge calibration: the owner's echo-gate check finished 2026-11-28 and is not yet in the labelling
  report; the page keeps the general statement until that is written up.
Not run: the skill's editorial and claims reviews.
-->
