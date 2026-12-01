# Evaluation: assessing the agents and the systems around them

*Level 1 page copy · merged draft, 30 November 2026 · awaiting owner review. It combines
[`evaluation_alt.md`](evaluation_alt.md) with the four-part structure and tables of the owner's pasted
draft. The previous three-question draft is kept in
[`_authoring/evaluation.three-questions-draft.2026-10-25.md`](_authoring/evaluation.three-questions-draft.2026-10-25.md),
with its diagram spec. Sources are in the comment at the end.*

---

In The Ninth Express, one agent's output can become evidence for every other player. A day summary
records who accused whom. Players use it to interpret later claims, decide whom to trust and cast their
votes. When I change the summariser, I might want to know whether it preserves an accusation more
faithfully, whether a player makes better use of that information, or whether the town wins more often.
Each question calls for a different experiment.

I use four questions to design those experiments:

- **Scope:** how much of the game has to run for the effect to appear.
- **Scoring:** what I will count or judge.
- **Validation:** what evidence I have that the score measures the behaviour I care about.
- **Experimental controls:** what I need to hold fixed, record or repeat to interpret a difference
  between versions.

These choices apply across the project, from checking one player's private instructions to evaluating a
memory system whose advice could affect an entire game.

## 1. Choosing how much of the game to run

I start by identifying the last event I need to observe. To evaluate a summary's accuracy, I can give
two summarisers the same discussion and compare each output with the transcript. To evaluate how a
particular player uses that summary, I also need the player's role, private information and preceding
discussion. A frozen-turn replay reconstructs those inputs from a saved game state and generates a
fresh decision. Holding the history fixed lets me try different versions on the same situation.

| Scope | What it establishes | What it leaves out |
|---|---|---|
| **One component** | Whether a component, such as the summariser, does its own task better on fixed inputs. | Whether players then decide better. |
| **Frozen turn** | How a change affects one player's decision in a recorded situation. | How other players react to that decision. |
| **Whole game** | How a change affects interacting players and the outcome of the game. | It costs more model calls and varies more between runs. |

The distinction mattered when an Investigator announced an investigation it had never performed, and
the town voted out an innocent player. The Investigator's private record held its real result, but in
the wording the game uses for publicly revealed roles: "player_5 was revealed as healer", with no
mention that the Investigator had made the check. On the recorded turn, all 20 replies generated with
the original wording invented a check. When the record named the night and said whom the Investigator
had investigated, all 20 replies reported the real result. That was enough to support a wording change
for this failure. Each reply still came from the same situation, and the replay ended before another
player spoke.

For a question such as whether retrieved advice helps a faction win, the other players' reactions are
part of the effect I want to measure. I use whole games so that a changed accusation can draw a
defence, influence a vote and alter who survives to act the following night. Those games cost more and
vary more, so I reserve that scope for questions that depend on what happens later. An intermediate
scope, replaying one day from a recorded starting state, is designed but not built.

[Explore turn replays and whole games →](replays_and_games/replays_and_games.md)

## 2. Deciding what counts as a good result

### Answers the game record supplies

The engine knows every player's hidden role. If I want to know whether a town vote targeted an
opponent, code can look up the target's faction and give a verdict for every recorded vote. The same
approach works for supporting components wherever the game supplies the answer. For example, code can
compare the recipients of a private night result with the seat entitled to receive it. Each failure
identifies a particular decision or prompt I can inspect.

The deduction engine, which tells a player what follows with certainty from the information it can
see, is checked the same way. Separate test code enumerates every role assignment compatible with that
information, and a conclusion the engine calls certain must hold in all of them. Across more than
8,000 player views in the recorded runs, no false conclusion was found.

[Explore code-based checks →](code_checks/code_checks.md)

### Questions of meaning

A day summary presents a different problem. A player who questions someone else's Investigator claim
and a player who claims to be the Investigator may use much the same words. Checking whether the
summary preserved that distinction takes a reader who can interpret the exchange. I use human review
and LLM judges, models that assess another model's output against stated criteria, for questions like
this.

Early judges awarded several competing summaries similarly high quality scores, which gave me little
basis for choosing between versions. I moved towards narrower judgements that give the judge the
original discussion and a specific requirement, such as preserving which player made an accusation.

[Explore LLM judge design →](llm_judges/llm_judges.md)

### Play quality beyond win rate

For gameplay, the choice is often what to count. Each game yields one winning faction but many votes,
eliminations and night actions. When a change is intended to improve targeting, I can score the targets
directly, even in a game the town eventually loses. I aggregate decisions within each game because
votes cast by players who heard the same arguments share a history. Whether a higher score also
indicates better chances of winning is a separate question, which section 3 returns to.

[Explore play metrics →](play_metrics/play_metrics.md)

## 3. Checking whether the measurements deserve trust

Each kind of score needs a different check.

| Scoring method | How I check it |
|---|---|
| Code checks | Give the checker a known fault and confirm that it fails. |
| LLM judges | Compare verdicts with examples whose answers have been reviewed. |
| Play metrics | Test whether the score is associated with winning. |

**For a code check, I want to see a known fault reach the checker and trigger a failure.** An audit
found that the evaluation runner had omitted required inputs for three checks on private information.
Games could pass through the runner without those checks examining anything. I changed the runner the
same day to extract the inputs from the final game state. The incident made testing the runner's
handling of a faulty record as important as testing the checking function itself.

**For a judgement about meaning, I need examples with reviewed answers.** While building training
labels for memory deduplication, I asked three models whether each observation added enough information
to keep. I planned to review disagreements and accept unanimous answers. After finding questionable
discard decisions among the disagreements, I extended my review to the unanimous discards. With model
assistance, I changed 80 of those 373 labels to "keep". Those cases would all have bypassed review
under the original plan.

That finding gives me a reason to sample agreements when building reference labels for a judge. Later
panels mixed models from different providers, which did not remove the need for review. The review
itself had limits: I was the sole human reviewer, and 246 unanimous keeps went unchecked. The current
ten-player game's judges still need calibration against human-labelled examples, so I use their
verdicts as leads for investigation.

[Explore reference labels and model-assisted labelling →](reference_labels/reference_labels.md)

**For a play metric, I check its relationship with winning.** In the nine-player game, a higher Healer
save rate was associated with town victories. When I repeated the check across 75 games with the
expanded ten-player cast, the association was no longer clear. I could still use the rate to evaluate
how often the Healer protected an ally successfully. A claim that the town's overall play had improved
would need further evidence.

## 4. Comparing versions under comparable conditions

The starting role assignment affects how a game unfolds, and repeated model calls can produce different
decisions from the same position. For replay comparisons, I give both versions the same recorded
situations. For whole games, I match the starting role assignments across conditions and allow the
histories to diverge once play begins.

The timing of the comparison also matters. In an early memory experiment, I considered reusing games
previously played with memory off as the baseline. A fresh baseline produced fewer town wins despite
unchanged prompts and game logic. On the 20 starting deals played in both periods, the town won 12
times in the earlier period and seven in the later one. The paired comparison was inconclusive (exact
McNemar test, p = 0.18), and I couldn't establish what caused the difference. I reran the baseline
alongside the memory games so that attributing an outcome to memory would require fewer assumptions
about the hosted model across those periods. The memory-experiment runner and the turn-replay tool now
enforce same-window comparisons in code; other whole-game comparisons still depend on scheduling the
runs together.

I also check what actually ran and how much an unchanged version varies. In one integration trial, a
model returned usable moves with zero recorded reasoning tokens even though thinking had been
requested. In a separate quality evaluation, the same model setting and judges were run twice on the
same 14 saved turns. The judges flagged factual errors in 10% of 70 replies in one run and 16% of 70 in
the other. A small lead over another candidate on a single run would be difficult to interpret against
that observed variation.

[Explore experimental controls and fair comparisons →](fair_comparisons/fair_comparisons.md)

## 5. Applying the four questions

**Investigating a factual error.** In a social deduction game, a wolf can deliberately lie and a town
player can reasonably guess wrong. Before treating a statement as a failure, I identify what the
speaker knew and what in its account contradicted that information. I preserve the turn, write down
what an accurate response should respect, and compare proposed fixes on that state. The Investigator
turn became a regression case because it preserves a specific misunderstanding that later prompt
changes could reintroduce. Estimating how common that misunderstanding is would require sampling across
games.

[Explore the factual error workflow →](factual_errors/factual_errors.md)

**Evaluating a candidate model.** Here the decision is whether a model can participate reliably at an
acceptable cost and pace. I begin with short integration probes, exercise the passing modes on saved
gameplay turns, then use whole games to see how the candidate behaves with other players and how long
the live discussion waits for replies. In the nine-player game, one candidate passed all 27 short
probes across three calling modes. With tool use optional, it returned prose instead of a usable move
on three of six realistic calls, drawn from two saved turns presented three ways. I kept tool use
compulsory for that model. The short probes had established compatibility. The replay supplied the
evidence I needed to choose how the game should call it.

[Explore model evaluation and admission →](model_admission/model_admission.md)

## Limitations

The strength of the evidence differs between the methods. A code check is reliable for the conditions
it covers and the inputs it receives. A frozen-turn replay supports a conclusion about the recorded
situations, not a rate across ordinary games. Whole-game comparisons are limited by the number of games
the budget allows. The current game's LLM judges have not yet been calibrated against human labels, the
label review described above had one human reviewer, and the play metrics validated on the nine-player
game need rechecking on the ten-player one.

<!-- Sources for the merged draft (2026-11-30).
Base text: evaluation_alt.md (owner's alternative draft, 30 November 2026). Structure, the scope table
and the validation table: the owner's pasted draft of the same day. The Level 2 pages named in each
link hold the detail. The full authoring-source comment of the earlier draft (2026-10-25) is in
_authoring/evaluation.three-questions-draft.2026-10-25.md and still applies to the shared claims.
Changes made in the merge, each checked against a Level 2 or Level 3 page, not against raw evidence:
- Investigator example: wording "player_5 was revealed as healer" against "Night 3 (last night): you
  investigated player_5, who is the healer" (factual_errors/factual_errors.md, the as-played / reworded
  table). The rewording changed two things at once (the verb and the dating by night); the page credits
  neither alone (map.md, "Claim only what the record establishes").
- Day replay "designed but not built": replays_and_games; evaluation_scopes/report.md.
- Deduction engine: enumeration over more than 8,000 player views, no false conclusion in the recorded
  runs (code_checks/code_checks.md). Supports soundness in tested cases; completeness has narrower
  coverage and is not claimed here.
- Three boundary checks fed no input, fixed the same day (code_checks/code_checks.md sources comment).
- 80 of 373 unanimous discards changed, 246 unanimous keeps unchecked: from evaluation_alt.md, not
  re-verified in this pass. Mixed-provider panels still needing review: earlier draft.
- Healer save rate: 75 games (metric_transfer.md, table row "Healer's saves of townspeople per
  protection night (75 games)", −0.03, interval −0.26 to +0.20). evaluation_alt.md said 78, which is
  the size of the whole ten-player pool; changed to 75 here. Owner to confirm.
- Baseline: 12 → 7 on 20 shared deals, exact McNemar p = 0.18, cause unresolved (paired_baseline.md).
  Same-window enforcement in the memory-experiment driver and the turn-replay tool only (map.md).
- Zero reasoning tokens "in one integration trial", 10% and 16% of 70 on 14 saved turns, 27 probes and
  three of six calls: from evaluation_alt.md, not re-verified in this pass.
- Judge calibration: the owner's echo-gate check finished 2026-11-28 and is not yet in the labelling
  report; the page keeps the general "not yet calibrated" statement until that is written up.
Not run: the skill's editorial and claims reviews.
-->
