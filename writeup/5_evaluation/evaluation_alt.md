# Evaluation

*Alternative Level 1 draft · 30 November 2026*

In The Ninth Express, one agent’s output can become evidence for every other player. A day summary records who accused whom. Players use it to interpret later claims, decide whom to trust and cast their votes. When I change the summariser, I might want to know whether it preserves an accusation more faithfully, whether a player makes better use of that information, or whether the town wins more often. Each question calls for a different experiment.

I use four questions to design those experiments. **Scope** determines how much of the game has to run for the effect to appear. **Scoring** defines what I will count or judge. **Validation** asks what evidence I have that the score measures the behaviour I care about. **Experimental controls** determine what I need to hold fixed, record or repeat to interpret a difference between versions. These choices apply across the project, from checking one player’s private instructions to evaluating a memory system whose advice could affect an entire game.

## 1. Choosing how much of the game to run

I start by identifying the last event I need to observe. To evaluate a summary’s accuracy, I can give two summarisers the same discussion and compare each output with the transcript. To evaluate how a particular player uses that summary, I also need the player’s role, private information and preceding discussion. A frozen-turn replay reconstructs those inputs from a saved game state and generates a fresh decision. Holding the history fixed lets me try different versions on the same situation.

```mermaid
flowchart TD
    A["Recorded discussion"] --> B["Generate a day summary"]
    B --> C["Regenerate one player's vote"]
    B --> D["Let players discuss the revised account"]
    D --> E["Collect votes and continue the game"]
```

*Illustrative scopes for a summary change. Stop at the summary to assess its account of the discussion. The left branch isolates one voter’s response. The right branch allows players to influence one another before the vote.*

The distinction mattered when an Investigator accused an innocent player of being a wolf it had checked. The private record contained the real result, but described the target as having been “revealed” as the Healer. On the recorded turn, all 20 replies generated with the original wording invented a check. When the record named the night and explicitly said whom the Investigator had investigated, all 20 replies reported the real result. That was enough to support a wording change for this failure. Each reply still came from the same situation, and the replay ended before another player spoke.

For a question such as whether retrieved advice helps a faction win, the other players’ reactions are part of the effect I want to measure. I use whole games so that a changed accusation can elicit a defence, influence a vote and alter who survives to act the following night. Running those turns costs more and introduces more variation, which is why I reserve that scope for questions that depend on what happens later. [Choosing between turn replays and whole games](replays_and_games/replays_and_games.md)

## 2. Deciding what counts as a good result

The engine knows every player’s hidden role. If I want to know whether a town vote targeted an opponent, code can look up the target’s faction and give a verdict for every recorded vote. The same approach works for supporting components wherever the game supplies the answer. For example, code can compare the recipients of a private night result with the seat entitled to receive it. Each failure identifies a particular decision or prompt I can inspect. [Checking agent outputs with code](code_checks/code_checks.md)

A day summary presents a different problem. A player who questions someone else’s Investigator claim and a player who claims to be the Investigator may use much the same words. Checking whether the summary preserved that distinction takes a reader who can interpret the exchange. I use human review and LLM judges for questions like this. Early judges awarded several competing summaries similarly high quality scores, which gave me little basis for choosing between versions. I moved towards narrower judgements that give the judge the original discussion and a specific requirement, such as preserving which player made an accusation. [Designing and validating LLM judges](llm_judges/llm_judges.md)

For gameplay, the choice is often what to count. Each game yields one winning faction but many votes, eliminations and night actions. When a change is intended to improve targeting, I can score the targets directly, even in a game the town eventually loses. I aggregate decisions within each game because votes cast by players who heard the same arguments share a history. Whether a higher score also indicates better chances of winning is a separate question I can test against outcomes. [Measuring play quality beyond win rate](play_metrics/play_metrics.md)

## 3. Checking whether the measurements deserve trust

**For a code check, I want to see a known fault reach the checker and trigger a failure.** An audit found that the evaluation runner had omitted required inputs for three checks on private information. Games could pass through the runner without those checks examining anything. I changed the runner to extract the inputs from the final game state. The incident made testing the runner’s handling of a faulty record as important as testing the checking function itself.

**For a judgement about meaning, I need examples with reviewed answers.** While building training labels for memory deduplication, I asked three models whether each observation added enough information to keep. I planned to review disagreements and accept unanimous answers. After finding questionable discard decisions among the disagreements, I extended my review to the unanimous discards. With model assistance, I changed 80 of those 373 labels to “keep”. Those cases would all have bypassed review under the original plan.

That finding gives me a reason to sample agreements when building reference labels for a judge. The review itself had limits: I was the sole human reviewer, and 246 unanimous keeps went unchecked. The current ten-player game’s judges still need calibration against human-labelled examples, so I use their verdicts as leads for investigation. [Building reference labels for evaluation](reference_labels/reference_labels.md)

**For a gameplay metric, I check its relationship with winning.** In the nine-player game, a higher Healer save rate was associated with town victories. When I repeated the check across 78 games with the expanded ten-player cast, the association was no longer clear. I could still use the rate to evaluate how often the Healer protected an ally successfully. A claim that the town’s overall play had improved would need further evidence.

## 4. Comparing versions under comparable conditions

The starting role assignment affects how a game unfolds, and repeated model calls can produce different decisions from the same position. For replay comparisons, I give both versions the same recorded situations. For whole games, I match the starting role assignments across conditions and allow the histories to diverge once play begins.

The timing of the comparison also matters. In an early memory experiment, I considered reusing games previously played with memory off as the baseline. A fresh baseline produced fewer town wins despite unchanged prompts and game logic. On the 20 starting deals played in both periods, the town won 12 times in the earlier period and seven in the later one. The paired comparison was inconclusive (exact McNemar test, p = 0.18). I couldn’t establish what caused the difference. I reran the baseline alongside the memory games so that attributing an outcome to memory would require fewer assumptions about the hosted model across those periods.

I also check what actually ran and how much an unchanged version varies. In one integration trial, a model returned usable moves with zero recorded reasoning tokens even though thinking had been requested. In a separate quality evaluation, the same model setting and judges were run twice on the same 14 saved turns. The judges flagged factual errors in 10% of 70 replies in one run and 16% of 70 in the other. A small lead over another candidate on a single run would be difficult to interpret against that observed variation. [Designing fair comparisons](fair_comparisons/fair_comparisons.md)

## 5. Applying the framework

**Investigating a factual error.** In a social deduction game, a wolf can deliberately lie and a town player can reasonably guess wrong. Before treating a statement as a failure, I identify what the speaker knew and what in its account contradicted that information. I preserve the turn, write down what an accurate response should respect, and compare proposed fixes on that state. The Investigator turn became a regression case because it preserves a specific misunderstanding that later prompt changes could reintroduce. Estimating how common that misunderstanding is would require sampling across games. [Finding and fixing factual errors](factual_errors/factual_errors.md)

**Evaluating a candidate model.** Here the decision is whether a model can participate reliably at an acceptable cost and pace. I begin with short integration probes, exercise the passing modes on saved gameplay turns, then use whole games to see how the candidate behaves with other players and how long the live discussion waits for replies. In the nine-player game, one candidate passed all 27 short probes across three calling modes. With tool use optional, it returned prose instead of a usable move on three of six realistic calls, drawn from two saved turns presented three ways. I kept tool use compulsory for that model. The short probes had established compatibility. The replay supplied the evidence I needed to choose how the game should call it. [Evaluating models before switching](model_admission/model_admission.md)
