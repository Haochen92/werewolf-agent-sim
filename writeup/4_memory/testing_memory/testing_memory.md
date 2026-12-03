# Evaluating memory and learning effectiveness (Level 2, draft)

Drafted 2026-10-27, rewritten 2026-10-28. Restructured 2026-11-29 on the owner's rewrite: the two
questions, the metrics, the three iterations of the memory system in order, the scoring limitation,
then findings and the experiments still needed. Claim scope is recorded in
[`../memory_presented_set.md`](../memory_presented_set.md) (the Effectiveness row).

---

## Evaluating memory and learning effectiveness

The objective of the memory system is not merely to extract plausible strategic lessons and retrieve them in relevant situations, but to improve the decisions made by agents during gameplay.

There are two distinct questions in evaluating the effectiveness of such a system:

- **Memory effectiveness:** Does providing agents with access to memories from previous games improve their strategic performance?
- **Learning effectiveness:** Can the quality of the memory store be improved over successive cycles of experience accumulation, lesson synthesis and curation?

Throughout the development of the memory system, I conducted experiments to investigate these questions. The experiments below were all run on the earlier nine-seat version of the game.

### Defining evaluation metrics

Win rate is the most direct measure of overall gameplay performance. However, it is a noisy measure of strategic decision-making. A faction may win despite making poor decisions because its opponents played worse, while good individual decisions do not necessarily translate into victory.

I therefore supplemented win rates with decision-level proxy metrics, evaluating selected actions against the complete game record, including the hidden roles and private actions revealed after the game.

Examples of metrics used to evaluate the Town include:

| Metric | Definition |
|---|---|
| Vote accuracy | Proportion of Town votes targeting an opposing faction member |
| Correct elimination rate | Proportion of eliminations that removed an opposing faction member |
| Healer protection accuracy | Proportion of occasions on which the Healer protected the actual target of a night attack |

These metrics provide more granular measures of strategic performance and help identify which aspects of gameplay are affected by memory.

On 50 earlier games, I examined the relationship between these metrics and Town victories. Vote accuracy and correct elimination rate were moderately to strongly correlated with winning, while Healer protection accuracy showed a weaker positive relationship.

However, not every measurable change in behaviour represents an improvement. For example, a Vigilante using its ability more frequently may eliminate more enemies but also more allies. Behavioural metrics must therefore be distinguished from metrics intended to measure decision quality.

For later experiments involving the iterative learning system, selected individual decisions were graded as beneficial (+1), neutral (0) or detrimental (−1) using rule-based criteria. These grades were averaged to obtain an overall decision-quality score for each game, giving a common measure across different roles and types of decisions.

### Designing comparable experiments

To isolate the effect of memory, agents playing with access to memory must be compared against agents playing under otherwise comparable conditions.

Several methodological issues emerged during earlier experiments:

- **Starting conditions.** Differences in the initial distribution of roles can affect the difficulty of a game independently of the agents' capabilities.
- **Changing memory stores.** Allowing newly extracted memories to enter the store during evaluation means that different games are effectively testing different collections of advice.
- **Historical baselines.** Performance in games played without memory was observed to vary between experimental periods, making comparisons against previously recorded baselines unreliable.
- **Memory allocation.** Providing memory to opposing factions simultaneously makes it difficult to isolate its effect on the performance of a particular faction.

These findings led to an experimental setup using matched starting deals, fixed memory stores and fresh baseline games conducted within the same time period. The factions receiving memory were also explicitly controlled.

![The same starting deals are played twice in the same period, once with memory off and once with a fixed memory store given to the chosen faction, and the two sets are compared deal by deal on one main measure](../exhibits/paired_comparison.svg)

Matching starting conditions reduces variation attributable to the initial role distribution, but does not eliminate variation arising from model-generated dialogue and decisions. Two games from the same deal still diverge, so a comparison needs enough games to tell a real difference from that variation.

The development of these experimental controls and the challenges encountered are discussed in greater detail in [Designing fair comparisons](../../5_evaluation/fair_comparisons/fair_comparisons.md).

### Evaluating successive iterations of the memory system

#### Retrieving observations from previous games

The first major controlled evaluation investigated whether retrieving observations of past gameplay could improve strategic performance.

Observations were extracted from 20 completed games and stored in a fixed memory store. Each experimental condition played the same 30 starting deals, with different factions receiving access to memory.

The comparison involving Town players using plain semantic retrieval produced promising results across several measures:

| Metric | Memory off | Memory on |
|---|---:|---:|
| Healer protection accuracy | 37.0% | 59.8% |
| Correct elimination rate | 47.0% | 63.8% |
| Vote accuracy | 56.0% | 71.0% |
| Town win rate | 27% | 43% |

The improvement in Healer protection accuracy was particularly encouraging (p = 0.005), while the increase in Town win rate was statistically inconclusive.

However, the experiment examined multiple metrics and experimental conditions without a single predefined primary metric. None of the selected improvements stayed significant once all 24 comparisons were taken into account. Subsequent baseline games also performed considerably better than the original baseline.

These results provided an initial indication that memory could improve selected decisions, but did not establish a reliable overall benefit. They also motivated the selection of a primary evaluation metric in advance of subsequent experiments.

#### Retrieving synthesised strategic lessons

As the memory system evolved, I introduced a synthesis stage to transform observations of individual decisions into reusable strategic lessons. Rather than presenting agents with accounts of previous gameplay, the objective was to provide more generalised advice applicable to their current situations.

A subsequent experiment evaluated different forms of memory using 30 matched starting deals per condition. These included observations, synthesised lessons and, for the Serial Killer, a combination of both.

| Faction | Memory type | Change in win rate |
|---|---|---:|
| Town | Observations | +6 percentage points |
| Town | Strategic lessons | −7 percentage points |
| Serial Killer | Observations | 0 percentage points |
| Serial Killer | Strategic lessons | −17 percentage points |
| Serial Killer | Both | +7 percentage points |

None of these differences was statistically significant. Town vote accuracy and correct elimination rate also showed a declining trend when strategic lessons were supplied.

To investigate these results, I reviewed the strategic content of the retrieved lessons. Some lessons appeared to reinforce undesirable behaviours observed in previous games, such as encouraging Investigators to delay revealing their findings or encouraging Town players to vote with the existing consensus.

This exposed a limitation of the static memory system. Synthesising lessons from previous gameplay does not necessarily produce effective strategies, particularly when the games used for extraction contain recurring instances of poor decision-making. Once a lesson was introduced into the store, there was no mechanism for determining whether it should remain available.

These findings motivated the introduction of decision-level credit assignment and lesson pruning, allowing the system to incorporate feedback from subsequent gameplay when maintaining the memory store.

#### Evaluating the iterative learning system

The next iteration introduced a learning cycle in which games were played over successive generations. After each generation, new observations were incorporated into the store, strategic lessons were synthesised, and existing lessons were evaluated and pruned based on their performance in subsequent games.

![One generation of the learning cycle: games are played with the current store, observations are extracted, lessons are synthesised, followed decisions are graded, weak lessons are pruned, and the updated store is used for the next generation](../exhibits/learning_cycle.svg)

The initial objective was to evaluate whether average decision quality improved across successive generations.

However, earlier learning runs exhibited considerable variation in decision scores between games. Before paying for another run, I simulated the planned test on recorded decision scores from games played without memory. I added a known improvement of 0.15 in average decision score from the first to the final generation, repeated the test 2,000 times, and counted how often it detected the improvement. At 24 games, the size of the previous run, the test detected the improvement about 1 time in 9. At 200 games, it detected it about half the time.

Even a much longer run would therefore have been likely to miss an improvement of that size.

I therefore changed the evaluation objective to testing the final memory store produced by the learning process against a no-memory baseline. While this does not measure improvement between individual generations, it evaluates whether the resulting memory store provides a benefit at all.

The learning system was run for four generations, producing a store of 168 strategic lessons. The resulting memory was evaluated on 30 matched starting deals, with the Town receiving strategic lessons and all factions in the memory-enabled condition receiving additional behavioural hints.

| Primary evaluation measure | Result |
|---|---:|
| Difference in average Town decision score (memory on − memory off) | −0.147 |
| Starting deals on which memory performed worse | 19 of 30 |
| Paired t-test | p = 0.065 |

The experiment did not establish an improvement, with the observed difference instead suggesting a potential decline in decision quality. As the treatment included both strategic lessons and behavioural hints, their individual contributions could not be isolated.

### Investigating limitations in the learning mechanism

Following the experiment, I investigated the lessons that had been retained throughout the learning cycles and identified limitations in the criteria used to evaluate decisions.

For example, a lesson advised the Vigilante to abstain from voting when the available evidence was speculative. The lesson survived repeated pruning cycles because the scoring rules classified abstentions as neutral, regardless of their consequences.

However, abstaining can be detrimental when it contributes to a voting round ending without an elimination, particularly because eliminating opposing faction members is central to the Town's victory conditions.

The decision-scoring rules were revised to account for this outcome. Re-evaluating the lesson's performance using the recorded games resulted in the lesson being pruned.

This illustrates an important dependency in the learning system: the ability to identify and remove ineffective strategies depends on the quality of the criteria used to evaluate the decisions they influence.

The revised scoring and pruning mechanism was verified against recorded games, although the complete learning experiment was not repeated following this change.

[**The lesson that pruning failed to remove (Level 3)**](../curating_lessons/abstention_credit.md): the abstention lesson, why it survived, and the re-scoring that removed it.

### Findings and remaining challenges

Experiments with successive iterations of the memory system yielded mixed results. Although the initial controlled evaluation showed promising improvements in selected decisions, subsequent experiments did not establish a consistent benefit.

The experiments nevertheless informed several aspects of the current system, including the transition from static memory stores to iterative learning, the introduction of decision-level credit assignment and pruning, and refinements to the evaluation methodology.

The effectiveness of experience-based learning depends on several interconnected factors:

- Whether extracted observations contain useful strategic information.
- Whether synthesis produces effective and appropriately conditional advice.
- Whether retrieval identifies lessons applicable to the agent's situation.
- Whether agents correctly interpret and apply the retrieved advice.
- Whether decision-scoring criteria provide meaningful feedback for lesson retention and pruning.

Improving individual components does not necessarily translate into improved gameplay. Establishing the effectiveness of the complete system therefore requires evaluation at both the component and gameplay levels.

The current ten-seat implementation incorporates refinements developed through these investigations, and it has not yet been compared with memory off. Two experiments are still needed, one for each question:

- **Does today's store help?** Freeze the current ten-seat store and play matched starting deals with memory on and off.
- **Does learning improve the store?** Keep the stores produced by successive learning generations and evaluate them under the same conditions. This also depends on credit assignment, whose thresholds were set on the nine-seat game.

Memory consequently remains an optional gameplay feature, disabled by default.

### Further reading

- [Designing fair comparisons](../../5_evaluation/fair_comparisons/fair_comparisons.md): experimental controls, baseline variation, how many games a comparison needs, and evaluation methodology.
- [Curating the lessons](../curating_lessons/curating_lessons.md): decision-level credit assignment, performance scoring and lesson pruning.

<!-- Sources and verification, 2026-10-28:
Early batches and pilot: effectiveness/report.md §1 (v3_deduped 29/30 vs 21/30, Fisher p .012, best of
six; v4 74.2% -> 73.3%; v5_1 grew during testing, older baseline, -32pp); detailed_results.md "The v5_1
pilot".
June A/B: effectiveness/report.md §2; detailed_results.md "The June A/B on the v5_0 store" (37.0 -> 59.8
p .005; 47.0 -> 63.8 reported p .028; raw arms before the written pre-registration, 24 tests, none clears
0.002), "Side-findings that shaped later work" (wolf 33 -> 30% p 1.000, SK 40 -> 20% p .146; "a win can
hide bad play ... so v7's credit graded lessons by decision quality"), "The discarded historical
baseline" (Fisher p .0028; never pair against a baseline from another epoch). Low-baseline caveat not
repeated here: the page claims no June benefit; Evaluation's fair-comparisons page carries it.
Rebuilt store: v6_sp_ab/experiment_log.md (town obs +6 p .77; town lessons -7 p .75, town_vote_accuracy
-0.086 and correct_elimination_rate -0.103, p about .19-.25; mechanism 4: town lesson content, quoted
"do not reveal your findings", "vote with the consensus"; caveat: content analyses lexical/qualitative,
judge-confirmation pending). NOT used: mechanism 1's "77% vs 32% abstain" (withdrawn 2026-10-28,
credit/day_matched_baseline/README.md: day-2-heavy follows against an all-day rate) and mechanism 3's
"followed 63-66% vs 69%" (same follows-against-all-days comparison, not re-checked by day). v6's
retrieval-mismatch finding omitted: its fix (field-matching tilt) showed no benefit and is off
(retrieval/report.md).
First learning runs and power: v7/report.md (distorted credit baseline; driver defaulted to all
factions; simulation 11% at 24 games for +0.15).
Endpoint: v7/report.md; 168 lessons; -0.147, 19/30, t .065, Wilcoxon .105; treatment = lessons + tells.
Abstention fix: curating_lessons/abstention_credit.md (Vigilante day-vote lesson, 19 follows, 0.00 as
run; pruned under the no-lynch-day rule at -0.64 all days / -0.38 same days); credit/report.md §2, §6.
Earlier draft planning table (removed from public prose, retained here for provenance; not a ten-seat
sample-size recommendation): evidence/memory_system/v7/execution_plan/data/v7_endpoint_ab/paired_boards.json, per-board
gap mean -0.1464, SD 0.4181 (n 30); margin 1.96*SD/sqrt(n); 80% power n = ((1.96+0.8416)*SD/d)^2 -> 61 for
d 0.15, 138 for d 0.10. Normal approximation.
Cost: gameplay/data/persona_voice_games/README.md, 16 ten-seat games on Haiku 5.5 at low thinking,
memory off, $2.48 total, $0.08-0.26 a game; memory-on cost not measured separately. Public illustration:
100 games x $0.08 and $0.26 = $8-26; no detection power or complete budget is claimed for 100 games.
Editorial follow-up, 2026-10-28: added sampling variation, diagnostic versus causal scope, and fixed-store
versus repeatable learning claims. Removed precise prospective power/margin table from page copy;
its normal-approximation calculations remain above as historical planning notes. Restored lessons-plus-tells
treatment scope and changed no-benefit wording to no benefit detected. Cost reference checked against
gameplay/data/persona_voice_games/README.md; no new games or effectiveness analyses run.
Current state: v8/report.md; memory opt-in (memory_presented_set.md §4). Next tests are proposals.
Restructure 2026-11-29 (owner's rewrite, adopted): two questions first, metrics before results, the three
iterations in order, then the scoring limitation, findings and the two open experiments. Added from the
records: the metric-against-winning check (evidence/metrics/proxy_win_monotonicity.md, 50 games, 20 of them
played with memory: town_vote_accuracy +0.62, correct_elimination_rate +0.65, healer_town_save_rate +0.36);
June store from 20 memory-off games (effectiveness/report.md); vote accuracy 56.0 -> 71.0 and town wins
26.7 -> 43.3% (McNemar p .267) (effectiveness/report.md, detailed_results.md); Serial Killer arms 0 / -17 /
+7 points (v6_sp_ab/experiment_log.md, p 1.00 / .33 / .75); the simulation's 2,000 repetitions and +0.15
(v7/report.md). The simulation is described in plain words, without the term "power" (owner ruling
2026-10-28); the replacement 30-deal design was never simulated (v7/report.md), which the page does not
claim. Wilcoxon p .105 left off the table. Figures: exhibits/paired_comparison.svg, exhibits/learning_cycle.svg. -->
