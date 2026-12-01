# Evaluation: Assessing agents and their supporting systems

*Level 1 page copy · the owner's version of 30 November 2026, adopted as pasted · awaiting the owner's
final read. Earlier drafts are in `_authoring/` (removed 2026-12-01; in git history). Sources are in the comment at the end.
The skill's fresh-reader reviews have not been run on this version.*

---

The Ninth Express aims to create a coherent social deduction experience resembling a game played with humans. In such a game, agents draw reasonable deductions from the information available to them, respond meaningfully to one another, and make decisions consistent with their objectives. A further question explored during development was whether agents could improve their play through experience accumulated across games.

Evaluating these objectives is not straightforward. What constitutes a coherent gameplay experience is partly subjective, while measures of strategic performance, such as voting accuracy and win rate, are subject to considerable variation between games.

Attributing these outcomes to individual components is equally difficult. The game consists of multiple interconnected LLM components, each shaped by its prompt, the context provided to it, the underlying model, and the surrounding application logic. The output of one component can influence the behaviour of multiple agents and, consequently, the trajectory of the game. For example, the day summariser compresses each day's discussion into a representation that agents rely on in later days. An omission or distortion in the summary can affect how agents interpret earlier events, reason about other players, and make decisions.

My approach is therefore to evaluate components against their individual responsibilities, examine how their outputs affect downstream behaviour, and assess whether improvements at the component level translate into better outcomes at the game level.

Evaluation forms an integral part of development, addressing two fundamental questions: whether the components and the application behave as intended, and whether proposed changes improve that behaviour. This page examines these questions using three examples from the project: the day summariser, an individual player's turn, and the memory system.

## What is evaluated

LLMs perform several distinct functions within the application. The evaluation objectives and methods depend on the responsibilities of each component and the nature of its outputs.

| Type of output | Components | Evaluation objectives | Evaluation methods |
|---|---|---|---|
| Representation of source information | Day summariser, memory extraction | Faithfulness to the source, preservation of important information and compression where required | Source comparison, deterministic checks, semantic evaluation |
| Classification | Dialogue filters, memory deduplication | Correctly identify meaningful contributions, redundant statements or duplicate observations | Classification metrics against reference labels |
| Strategic decision | Player votes, night actions | Make decisions that advance the faction's objectives | Decision-level metrics derived from game records |
| Natural-language reasoning | Player dialogue, private notes | Reason consistently with available information without introducing unintended factual errors | Deterministic screening and semantic evaluation |
| Retrieval and ranking | Memory retrieval | Prioritise lessons applicable to the current gameplay situation | Relevance labels and ranking metrics |
| Deterministic deductions and context construction | Deduction engine, player-specific context construction | Produce valid conclusions and respect information boundaries | Independent reference implementations and rule-based checks |

The deduction engine and context construction are conventional software components, but their correctness directly affects the information supplied to agents.

### The three examples

**The day summariser** is a model call that runs at the end of each day's discussion. It compresses that day's dialogue into a concise record, which becomes the only representation of the discussion available to players on subsequent days. It therefore needs to preserve information required for later decisions, correctly attribute statements to the players who made them, avoid introducing information that was not present in the discussion, and limit the amount of context accumulated across days.

**A player's turn** is a single model call. The player receives public information, including the current discussion and records of earlier days, together with private information such as its role, the results of its night actions and a private note maintained between turns. It returns a statement, a vote or a night action, along with an updated note and its assessment of the other players' roles. A turn therefore needs to reason consistently with the available information and produce a decision that advances the player's faction. Deliberate deception and incorrect guesses about hidden roles are legitimate parts of the game; unintentionally misrepresenting known information is not.

**The memory system** allows players to draw on experience from earlier games. After a game has finished, model calls extract lessons from its record, describing what a role did in a particular situation and what resulted. Duplicate lessons are removed and the remainder are stored. In subsequent games, the player's current situation is described and used to retrieve relevant lessons, which are added to its prompt before it makes a decision. For this mechanism to improve gameplay, the stored lessons must accurately represent past experience, retrieval must identify lessons applicable to the current situation, and players must make effective use of the retrieved advice.

## Part 1: Establishing whether the system works as intended

### Defining objectives and evaluation criteria

Some evaluation objectives are directly measurable, while others require more precise criteria before they can be assessed.

For the day summariser, the reduction in context length can be measured directly. Evaluating information preservation, however, first requires establishing what information is important for subsequent gameplay.

I identified several categories of information that a summary should retain: role claims, accusations and their supporting arguments, defences, retractions and stated plans. These requirements were informed by the game mechanics, my own experience of playing social deduction games and my examination of game transcripts, and were refined through investigating failures in generated summaries.

Evaluation objectives also need to be considered together, as improving one can come at the expense of another. A shorter summary, for example, may omit information that agents need for subsequent decisions.

When a redesign reduced the length of stored summaries by 55%, I therefore examined its effect on downstream agent behaviour. Across a fixed set of recorded situations, drawn primarily from instances where agents had previously made factual errors, the proportion of responses flagged for factual errors remained similar, at 31% and 32% for the two designs. The shorter representation was adopted on this basis.

### Choosing the evaluation scope

The scope of an evaluation depends on whether the question concerns the output of an individual component, its effect on an agent's decision, or the behaviour of the interacting system.

| Scope | Approach | What it establishes | Example |
|---|---|---|---|
| **Component-level** | Execute an individual component against fixed inputs. | Whether the component fulfils its intended function. | Comparing a day summary with the discussion it summarises. |
| **Frozen turn** | Reconstruct an agent's turn from a recorded gameplay situation. | How an intervention affects an individual decision. | Regenerating a player's statement or vote with revised context. |
| **Whole game** | Execute complete games under the configurations being evaluated. | Effects that accumulate across interacting agents and multiple turns. | Comparing games played with and without memory. |

**Frozen-turn evaluation.** Investigating undesirable agent behaviour through complete games is difficult because changing an earlier decision alters the information available to subsequent agents. The situation in which a failure originally occurred may never arise again.

The game saves its state before every turn, allowing the inputs a player received at a recorded moment to be reconstructed. The turn can then be regenerated with changes to its prompt, context or model configuration, while the preceding gameplay history remains fixed.

In one game, an Investigator announced an investigation it had never performed, and the Town eliminated an innocent player. The Investigator's private record contained the actual investigation result, but expressed it using the wording normally associated with publicly revealed roles, without stating that the Investigator had performed the check.

Replaying the recorded turn reproduced the error in all 20 generations. After I revised the wording to explicitly describe the investigation, none of the subsequent 20 generations exhibited the error.

The recorded situation was retained as a regression case against future prompt changes. The result established that the revised wording addressed this particular failure, rather than demonstrating a general reduction in factual errors.

Frozen-turn evaluation isolates the decision being investigated but ends before other agents respond to it.

**Whole-game evaluation.** Whole-game evaluations capture these downstream consequences, but require substantially more model calls and introduce greater variability.

The memory system illustrates why evaluation at multiple scopes is necessary. Its extraction, deduplication and retrieval components can each be evaluated independently. Frozen-turn evaluations can examine how retrieved lessons influence individual decisions. However, determining whether those decisions translate into better faction performance requires observing their consequences across complete games.

I therefore evaluate changes at the smallest scope sufficient to answer the question, extending the evaluation to downstream components and complete games where necessary.

[Explore turn replays and whole-game evaluations →](replays_and_games/replays_and_games.md)

[Explore factual error investigation and regression evaluation →](factual_errors/factual_errors.md)

### Designing metrics and choosing evaluation methods

Some outputs can be evaluated directly against the game record, while others require interpretation. Strategic performance presents a further challenge: choosing measurements that are sufficiently sensitive to the behaviour an intervention is intended to improve.

**Deterministic checks**

The game engine maintains authoritative records of player roles, votes, night actions and other events. These provide a reference against which structured outputs, decisions and factual claims can be evaluated.

Whether a Town player's vote targeted a member of the opposing faction, for example, can be determined for every recorded vote without involving a model.

Deterministic checks are also used to verify numerical fields generated by models, test the conclusions produced by the deduction engine, and detect violations of information boundaries covered by the checks. Where correctness can be established programmatically, these checks provide consistent measurements without additional inference costs.

[Explore code-based checks →](code_checks/code_checks.md)

**Human review and LLM judges**

Other evaluations require interpreting natural-language outputs. A player questioning someone else's Investigator claim, for example, may use similar wording to a player claiming that role. Determining whether a summary preserves this distinction requires interpreting the original exchange rather than simply matching words against the game record.

I use human review and LLM judges for such evaluations, assigning categorical labels, scoring outputs against defined criteria or comparing alternative outputs depending on the task.

The design of the evaluation criteria affects how informative these judgements are. Early summary judges used broad quality ratings whose scores clustered between 4.4 and 5.0. Although they identified obvious failures, the scores provided little ability to distinguish alternative implementations.

Later judges focused on narrower questions, such as whether a particular accusation was preserved and correctly attributed, with the relevant source information supplied alongside the output being evaluated.

Deterministic and semantic evaluation can also be combined. In factual error investigations, code first screens player dialogue for potential contradictions with the game record. A model or human reviewer then determines whether the flagged statements actually express the suspected errors.

[Explore LLM judge design →](llm_judges/llm_judges.md)

**Measuring strategic performance**

Although winning is a faction's ultimate objective, win rate provides a relatively coarse measure of strategic performance. Each game produces a single outcome influenced by its starting role assignment and the interactions between numerous agent decisions. Detecting the effect of an individual intervention through win rates alone therefore requires a substantial number of games.

To obtain more granular measurements, I introduced decision-level metrics for specific behaviours, including voting accuracy, correct eliminations, successful protective actions and the accuracy of agents' role assessments.

These metrics allow an intervention to be evaluated against the behaviour it is intended to improve. A change intended to help agents identify opponents, for example, can be assessed through voting accuracy even when the faction eventually loses.

Decisions within a game share a common history and are therefore not independent observations. This needs to be accounted for when aggregating and comparing results.

Decision-level metrics complement rather than replace overall game outcomes. Their usefulness as indicators of broader strategic performance also needs to be established.

[Explore gameplay metrics →](play_metrics/play_metrics.md)

### Validating measurements and evaluators

An evaluation can produce misleading results even when the component being evaluated behaves correctly. Two distinct questions need to be addressed: whether the evaluation method produces accurate measurements, and whether those measurements represent the objective of interest.

| What is validated | Validation approach |
|---|---|
| Deterministic checks | Test known valid and invalid cases, verify that checks receive their required inputs, and independently compute expected results where possible. |
| LLM judges and model-generated labels | Compare verdicts against reviewed reference labels and examine disagreement and error patterns. |
| Proxy metrics | Investigate whether the measured behaviour is associated with the broader objective it represents. |

**Validating deterministic checks**

During an audit, three information-boundary checks were found to be passing because the evaluation runner had not supplied their required inputs. The checking functions themselves were not sufficient to establish correctness: the infrastructure responsible for supplying their inputs also needed to be tested.

I corrected the runner and treated the execution of checks through the evaluation pipeline as part of their validation.

For more complex deterministic components, expected results can also be established through independent implementations.

The deduction engine derives conclusions that follow with certainty from the information available to a player. To verify these conclusions, separate test code enumerates the role assignments compatible with the same information. Every conclusion presented as certain must hold across all compatible assignments.

No false conclusion was found across more than 8,000 recorded player views, although the evaluation provides considerably less evidence about useful deductions that the engine fails to identify.

**Validating semantic evaluations**

LLM judges reduce the cost of evaluating large numbers of outputs, but their reliability needs to be established against reviewed reference examples. Constructing those reference datasets introduces an evaluation problem of its own.

In an earlier memory deduplication experiment, three models independently labelled observations as redundant or worth retaining. The initial approach was to review disagreements between the models and accept their unanimous decisions.

After identifying questionable discard decisions, I extended the review to observations that all three models had agreed to discard. Subsequent review, with model assistance, overturned 80 of the 373 unanimous discard decisions.

Reviewing only disagreements would therefore have missed a substantial number of shared errors. Later labelling panels incorporated models from different providers to introduce greater diversity, while retaining the need for review. I was the only human reviewer, which remains a limitation of these reference labels.

[Explore reference labels and model-assisted labelling →](reference_labels/reference_labels.md)

**Validating proxy metrics**

A metric can accurately measure a particular behaviour without being a reliable indicator of overall performance.

In the earlier nine-player game, the Healer's successful protection rate was positively associated with Town victories. When reassessed across 75 games with the expanded ten-player cast, this association was no longer clear. The metric remained useful for measuring successful protections, but its value as an indicator of overall strategic performance needed to be reconsidered.

The risk becomes more consequential when evaluation metrics are used to guide the behaviour of the system itself.

An earlier memory design graded stored lessons according to the decisions made by agents after receiving them. Lessons whose scores fell below a threshold were removed from the memory store.

The grading rules treated a Town player abstaining from a vote as neutral. Consequently, a lesson advising players to abstain when uncertain could remain in the store without being penalised for the consequences of repeated abstentions.

In the broader experiment, the Town performed worse with memory on 19 of 30 matched starting assignments, although the comparison did not establish a statistically conclusive effect or isolate the contribution of this particular lesson.

I subsequently revised the grading rule so that abstaining on a day when nobody was eliminated counted against the lesson.

This illustrates a form of Goodhart's law: when a measurement is used to guide optimisation, shortcomings in that measurement can influence what the system learns to favour. Proxy metrics therefore need to be assessed against the objectives they represent and reconsidered as the game evolves.

## Part 2: Establishing whether a change improves the system

The expected effect of a change to an LLM component does not necessarily correspond to its observed behaviour.

On the first night, when little information distinguishes the players, agents' actions fell predominantly on the lowest-numbered player. Shuffling the order in which players appeared in the prompt seemed like a reasonable intervention.

A frozen-turn evaluation showed that the change had little effect: the target remained the lowest-numbered other player in 95 of 96 calls, suggesting that the model was responding to the player identifier rather than its position in the list.

When an intervention does produce a measured difference, the challenge is establishing whether that difference reflects the intervention itself, unintended differences between experimental conditions, or variation in model responses.

### Controlling experimental variables

To isolate the effect of an intervention, I use the following experimental controls:

- **Matched inputs.** Component and frozen-turn evaluations use equivalent recorded inputs. Whole-game evaluations use matched starting role assignments, allowing gameplay histories to diverge after play begins.
- **Consistent configuration and scoring.** Model settings, prompts, code revisions and evaluation criteria are recorded and kept consistent where they are not the subject of the experiment.
- **Execution verification.** Returned outputs and usage information are inspected where experiments depend on specific model capabilities or settings. In one trial, a model returned usable moves with no recorded reasoning tokens despite reasoning having been requested.
- **Contemporaneous baselines.** Baseline and candidate implementations are evaluated within the same time window to reduce the influence of potential changes in hosted model services.

The last requirement emerged during an earlier memory experiment, when I had intended to reuse games previously played without memory as the baseline.

Regenerating that baseline produced fewer Town victories despite identical prompts and unchanged game logic. Across 20 matched starting role assignments, the Town won 12 games in the earlier period and seven in the later one.

The difference was statistically inconclusive, and its cause remained unresolved. Nevertheless, it exposed the uncertainty introduced by comparing implementations evaluated in different periods.

I subsequently adopted same-window comparisons, which are now enforced by some evaluation runners. Other comparisons still depend on scheduling the runs together.

### Accounting for variability and interpreting results

Even under equivalent experimental conditions, stochastic model behaviour can produce different results.

Repeated sampling and evaluation across multiple situations address two separate sources of uncertainty. Generating multiple responses to the same input characterises variation within a particular situation. Evaluating across different recorded situations establishes whether an observed effect extends beyond that individual case.

Repeating an unchanged implementation also provides a reference for interpreting differences between candidates.

In one model evaluation, two runs using the same model settings, judges and 14 recorded turns produced proportions of responses flagged for factual errors of 10% and 16%, based on 70 responses per run. A small difference between candidate models would be difficult to interpret against the variation observed without an intervention.

The evaluator can introduce additional variability. I examined this separately by judging the same saved outputs again, distinguishing variation in the evaluated responses from variation in the judgements themselves.

Where applicable, paired comparisons are used to assess differences between implementations on matched cases.

[Explore experimental controls and fair comparisons →](fair_comparisons/fair_comparisons.md)

### Using evaluation findings to redesign the day summariser

The evolution of the day summariser illustrates how evaluation informs both the design of a component and the assessment of subsequent changes.

In one game, the Investigator stated that it had been roleblocked the previous night. The summary incorrectly recorded this as the Investigator claiming to be the wolf that blocks other players. The following day, a Town player raised the supposed claim, the Investigator accepted the incorrect account of its own earlier statement, and it was eliminated by seven votes to one.

The failure demonstrated how an inaccurate representation of an earlier discussion could propagate into subsequent reasoning and decisions.

A separate finding concerned the responsibilities assigned to the summariser itself. An earlier design asked the model not only to summarise players' statements but also to verify their claims against the game record. In a review of 66 summaries by a stronger model, all 27 instances in which the summariser had attempted such verification were judged incorrect.

Rather than continuing to address these failures solely through prompt instructions, I revised the division of responsibility between the model and the surrounding application logic. The summariser became responsible for representing what players said in structured fields, while verification against authoritative public game information was moved into code.

Recorded failures were retained as regression cases and replayed before and after their respective corrections.

For example, the earlier summary structure provided no field for recording a player's denial of having performed a night action. Across 30 generations of the recorded cases, the denials were omitted in every summary. After introducing a field to represent these statements, one evaluated model retained all of them, while another omitted seven of 30.

The roleblock misinterpretation presented a different evaluation problem. The failure did not recur in ten replays either before or after the prompt correction, so those replays could not establish that the revised instruction prevented it. A deterministic rule was introduced to address the specific misinterpretation instead.

These evaluations provide evidence about particular failure modes and informed changes to the component's design. They do not establish that the current summariser preserves all information required for gameplay, or that players reason as effectively from summaries as they would from the full earlier discussion. The latter comparison has not been performed.

### Applying the approach to model selection

Selecting a model for the live game requires evaluating both its behavioural quality and its operational suitability.

Candidate models first undergo short integration probes to establish API compatibility and support for the required generation modes. Passing candidates are evaluated on recorded gameplay turns to examine structured output reliability and behavioural quality under realistic conditions. Complete games then provide measurements of inference cost, response latency and behaviour within the interacting system.

One candidate passed all 27 short integration probes but returned prose instead of a usable move on three of six realistic gameplay calls when tool use was optional.

Although the initial probes established that the model supported the required interface, they did not establish that it would use that interface reliably during gameplay. Based on the recorded-turn evaluation, I made tool use compulsory for that model.

The current experimental admission policy excludes models based on integration reliability, inference cost and response latency. Behavioural quality findings inform the assessment of candidates but do not automatically determine admission, particularly given the variability and incomplete calibration of the current quality evaluations.

[Explore model evaluation and admission →](model_admission/model_admission.md)

## Practical trade-offs and remaining limitations

The evaluation approach balances the strength of evidence required for engineering decisions against the available inference budget and time for manual review.

Most targeted changes are assessed through component-level evaluations and frozen-turn replays. Whole-game comparisons are reserved for questions that depend on interactions across agents, although the affordable batch sizes limit the ability to distinguish smaller effects from sampling variability.

Several limitations remain in the current evaluation framework.

Human calibration of the ten-player game's LLM judges is incomplete, and the judges use the same underlying model as the players, introducing the possibility of shared errors. Their assessments are therefore used primarily to guide investigation rather than as independently validated measurements of quality.

Evaluation coverage is also concentrated on recorded gameplay situations, including known failures. Although these provide useful regression cases, estimating how frequently particular errors occur in ordinary gameplay requires broader sampling.

The current memory system has not undergone a complete whole-game comparison with and without memory. Its individual components have been evaluated, but whether the current implementation improves overall gameplay remains an open question.

Further work would focus on expanding evaluation coverage, calibrating semantic evaluators, reassessing gameplay metrics as the game evolves, and extending the automation of regression evaluations and experimental controls.

Throughout development, evaluation has informed not only changes to the agents and their supporting components, but also changes to the mechanisms used to assess them. Establishing confidence in those mechanisms is itself an important part of engineering a reliable LLM-powered application.

<!-- Sources for the adopted version (2026-11-30).
The page copy above is the owner's own version, pasted in chat on 2026-11-30 and adopted unchanged.
It was read against the records the same day; no factual error was found. Its claims are those of the
previous draft of the same day, whose full sources comment is preserved at the end of
_authoring/evaluation.working-copy-before-adopted.2026-11-30.md and still applies. Earlier drafts:
_authoring/evaluation.hybrid-draft.2026-11-30.md, _authoring/evaluation.four-questions-draft.2026-11-30.md,
_authoring/evaluation.three-questions-draft.2026-10-25.md.
Where each case on the page comes from (none re-verified against logs or raw data in this pass):
- Summariser: introduction, categories, 55% shorter with 31% and 32%, the roleblock case and the
  seven-to-one vote, 27 verifications judged incorrect across 66 summaries, denials omitted in 30 of 30
  and then none and seven of 30, ten replays with no recurrence, no comparison with the full
  discussion: evidence/extraction/day_summary/report.md §1, §2, §4, §6, §7, §8.
- Criteria "informed by ... my own experience of playing social deduction games and my examination of
  game transcripts": the owner's statement in chat, 2026-11-30; not in any record.
- Early summary judges, scores between 4.4 and 5.0: evidence/evaluation/llm_judge/day_summary.md.
- Investigator turn, 20 and 20 generations, record worded as a public reveal:
  factual_errors/factual_errors.md. The rewording changed two things at once (map.md); the page credits
  neither alone.
- Three boundary checks given no input, runner corrected (the same day): code_checks/code_checks.md.
- Deduction engine, more than 8,000 player views; limited evidence on missed conclusions:
  code_checks/code_checks.md; evidence/gameplay/deduction/report.md.
- 80 of 373 unanimous discards overturned, one human reviewer: reference_labels/reference_labels.md;
  evidence/evaluation/labeling/report.md.
- Healer save rate, 75 ten-player games: play_metrics/metric_transfer.md.
- Goodhart case: abstain graded neutral, worse with memory on 19 of 30 paired assignments, not
  statistically conclusive (p ≈ .06), corrected grading rule: evidence/credit/report.md. This is the
  earlier memory design.
- Night-one shuffle, 95 of 96 calls (32 nine-seat boards, one model):
  evidence/evaluation/evaluation_scopes/turn/experiment_log.md, "Night-1 target check".
- Baseline, 12 and seven of 20 matched assignments, inconclusive (exact McNemar p = 0.18, kept off the
  page): fair_comparisons/paired_baseline.md. Same-window enforcement in the memory-experiment driver
  and the turn-replay tool only (map.md).
- 10% and 16% of 70 responses on 14 recorded turns; no reasoning tokens in one trial; 27 probes and
  three of six calls: evaluation_alt.md and model_admission/model_admission.md.
- Re-judging the same saved outputs: nine-seat, totals moved by 1 to 2 of 267
  (evidence/evaluation/component_coverage.md).
- Judges on the same model as the players: evidence/evaluation/report.md, "LLM judges". The owner's
  echo-gate check finished 2026-11-28 and is not yet in the labelling report.
- Current memory design not compared with and without memory in complete games:
  evidence/evaluation/component_coverage.md.
Not run: the skill's editorial and claims reviews.
-->
