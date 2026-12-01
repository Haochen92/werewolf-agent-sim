# Memory chapter (draft)

Level 1 page copy, revised 2026-10-27 against the Evaluation and Game design and orchestration
references. Claims are bounded by [`memory_presented_set.md`](memory_presented_set.md).
Each section ends with a link to its Level 2 page.
The sources note at the end ties each claim to its record.

---

## Level 1: the chapter page

### Experienced-based Agent Memory

Unlike human players who can reflect on their mistakes and apply what they have learnt in subsequent games, LLM agents begin each game with a fresh context. I wanted to explore whether agents could benefit from accumulated gameplay experience as well. 



I considered reinforcement learning, but generating sufficient training experience through repeated games would be costly, while using win or loss as a reward makes it difficult to attribute the outcome to individual decisions. More
importantly for this project, changes to the rules or player model would require further training
and validation. Stored lessons can instead be reseeded without retraining the underlying model.

I built an external memory system that extracts lessons from completed games and retrieves relevant
advice during future decisions. The stored advice is inspectable, editable and removable without
changing the player's model weights. The challenge is determining what deserves remembering, when a
lesson applies and whether following it improves play.


Experiments with successive iterations of the system informed the design of its extraction, retrieval, deduplication and curation mechanisms, which are explored in the following sections.
#### The memory pipeline: extraction, synthesis and retrieval

After a game, an offline pipeline analyses the complete game record, including hidden roles and private actions. It extracts *observations* describing individual players' situations, decisions and their consequences. These *observations* are reviewed and synthesised into reusable, role-specific *strategic lessons.*

The resulting lessons are stored externally and retrieved during subsequent games to inform agents' decisions. 

![Offline learning writes lessons into a store, gameplay retrieves them for the player's current situation, and offline curation removes weak lessons](exhibits/memory_pipeline.svg)

*Offline processing produces and curates lessons; gameplay retrieves them.*

[**Extracting and synthesising lessons**](extraction_synthesis/extraction_synthesis.md): extraction, outcome review and synthesis.

#### Retrieving situational advice with RAG

I replaced the growing strategy document with a retrieval-augmented generation (RAG) approach, retrieving a small number of lessons from past situations that are semantically similar to the agent's current situation. Lessons are organised by role and decision phase (discussion, voting or night action), so agents only retrieve advice relevant to their role and the type of decision they are making.

To enable meaningful comparisons, both stored lessons and live retrieval queries describe gameplay situations using the same set of fields. Although the offline lesson extraction process has access to the full game state, the situation descriptions are restricted to information the player would have known at the time.


However, situations that are close in the embedding space may differ in critical details that determine whether a particular strategy is appropriate. I experimented with additional metadata filtering and reranking to address this limitation, but neither demonstrated consistent improvements. The current system relies on semantic retrieval and the agent's own assessment of each retrieved lesson's applicability.

[**Matching advice to the current situation**](matching_situations/matching_situations.md): situation representation, query generation and retrieval.

#### Deduplicating the memory store


As more games are played, redundant memories accumulate and compete for limited retrieval slots, reducing the diversity of advice available to agents.
However, semantic similarity alone is insufficient for identifying duplicates. Two observations may describe similar situations but differ in critical details, actions or outcomes — distinctions that are valuable when synthesising strategic lessons.

I introduced a multi-stage deduplication pipeline that first applies structured metadata filtering, then uses embedding similarity to retrieve potential duplicates from the remaining entries, followed by a full-text similarity comparison. Ambiguous cases are passed to an LLM judge to determine whether the observation contributes distinct information.

![A new observation passes through metadata filtering, candidate retrieval and a full-text comparison, and is then retained, discarded, or sent to an LLM judge](exhibits/observation_dedup.svg)

Per game deduplication compares each new observation against a limited number of existing entries. It can also miss duplicates extracted from games processed independently in parallel. A subsequent batch deduplication pass groups similar entries into clusters for collective assessment.

Earlier versions supported three operations: retain, discard or merge. However, model-generated merges sometimes introduced unsupported information or altered the meaning of the original observations. I therefore adopted a conservative keep-or-discard approach, preserving the original content while aggregating the occurrence counts of duplicates.


[**Removing duplicates**](store_upkeep/store_upkeep.md): conservative deduplication, incremental and batch processing, provenance and growth controls.

#### Curating the lessons

The first memory stores were static. Once a lesson entered the store, it remained available even
if following it repeatedly produced poor decisions. I added decision-level credit assignment to
help determine which lessons to retain.

Agents report whether they followed, overrode or found each retrieved lesson irrelevant. For
decisions where a lesson was followed, rule-based checks evaluate the action using information
revealed after the game. A lesson's average decision grade is compared against memory-off decisions
made by the same role in the same phase. This gives a reference beyond whether its team won.
Lessons with enough uses and scores below a threshold can be pruned; repeatedly overridden lessons
can also be removed, while fresh observations supply material for synthesis.

![The player reports whether each lesson was followed; followed decisions are graded by rules and compared with decisions made without memory; the lesson is then kept, pruned or evicted](exhibits/lesson_credit_overview.svg)

An abstention lesson exposed a scoring gap. It advised the Vigilante to sit out the day vote.
Abstentions were graded neutral, and a missing memory-off baseline was treated as zero, so the
lesson never crossed the pruning threshold. I revised the rules and re-scored the recorded games,
which removed the lesson. The corrected loop was not played again.

These scores supports lesson retention mechanics as working, but whether the retained lessons actually improve agent decision-making remains to be established.


[**Curating the lessons**](curating_lessons/curating_lessons.md): adoption records, decision credit, synthesis and pruning.

#### Evaluating memory effectiveness


To evaluate the effectiveness of the memory system, I conducted experiments comparing games played with and without access to retrieved memories. I encountered two major challenges when conducting these experiments.

The first was determining how to measure the effectiveness of memory. Win rate alone is a noisy measure of strategic performance. A faction may win despite making poor decisions because its opponents played worse, while good individual decisions do not necessarily translate into victory. I therefore supplemented game-level outcomes with decision-level proxy metrics, such as whether a Healer successfully protected the attacked player or whether the Town voted to eliminate an opposing faction member.

The second was ensuring comparability between experimental groups. Through successive iterations, I refined the experimental setup to use matched starting deals, fixed memory stores and baselines generated within the same time period. Even with these controls, the stochastic nature of LLM-generated decisions introduces considerable variation between games, making sample size and statistical power important considerations.

Experiments with earlier iterations yielded mixed results. An initial comparison showed promising improvements in selected Town decisions, but these improvements were not consistently reproduced in subsequent experiments.

Investigating these results informed the development of the memory system itself. Reviews of strategic lessons revealed that some reinforced poor strategies observed in previous games, motivating the introduction of lesson scoring and pruning. Subsequent experiments exposed limitations in the decision-scoring criteria, leading to further refinements.

Further refinement and experimental validation are needed to establish whether retrieved lessons improve agent decision-making and whether successive learning cycles reliably improve the quality of the memory store.


[**Evaluating memory and learning effectiveness**](testing_memory/testing_memory.md): the pivotal comparisons, experimental limits and current validation gap.

<!-- Sources, for checking each claim against the claims boundary (writeup/4_memory/memory_presented_set.md).
Shortened L1 revision (2026-10-27): adopted the supplied concise narrative, restored the RL
rule/model-change rationale, and placed the evidence-boundary statement before the results table.
Longer explanations, including proposed human-curated lessons, retained in l2_drafting_material.md.
Revision history: first draft and editorial revisions (2026-10-27) that moved investigation detail to
L2/L3, removed unconfirmed examples, and corrected three overstatements (merging cannot make stored text
error-free; batch pricing is not the measured cost; zero reported reasoning tokens is not "no reasoning").
Language pass: restored reinforcement learning and decision-level credit assignment as explicit terms;
expanded the representation and baseline mechanisms without adding experimental campaigns. Retained
the current draft's human-player opening, outcome-bias figures, town-day policy and results table.
Situation-field composition and separate action field: extraction/situation_dimensions/report.md §§1–3.
Credit baseline, track records and retention: credit/report.md §3. Endpoint treatment included tells:
memory_system/v7/report.md and effectiveness/report.md. No code or statistical verification rerun.
Human-curated lesson workflow: proposed by the owner in this conversation, 2026-10-27; not built.
Inspectability describes visibility into stored advice, not complete model interpretability.
Opening observation: the owner's own transcript reading (map Organisation, ruling 2026-10-22). No example
mistakes are given; real ones from transcripts may be added by the owner.
Self-play alternative: evidence/fine_tuning/memory_selection_bandit/experiment_log.md (2026-06-12:
thousands of episodes at ~160 calls a game; a policy tied to rules, opponents and model) and
fine_tuning/agent_dialogue/experiment_log.md (end-to-end RL: cost, forgetting, sparse shared reward).
Recorded after memory existed, so presented as reasoning, not as the first step.
Hidden roles at extraction: Agents/memory/extraction/inputs.py::format_extraction_inputs.
Outcome bias: extraction/observation_quality/report.md (1,472 observations, 40 games: 23% vs 83%); the
second pass: Agents/memory/extraction/dehalo.py (verdicts only; detail for L2/L3).
Whole-role document: memory_system/experiment_log.md, Era 1 Phase 0 (228 items; recent games dominated;
contradictions; advice applied where it did not hold).
Retrieval: Agents/memory/retrieval/pipeline.py, accessors.py (the situation sentence searched by meaning
within the role-and-phase shelf; index field "situation"); shared conventions: extraction/
situation_summary and situation_dimensions reports. Field matching (stage filter) and reranking off in
served games: retrieval/report.md.
Merges, 3 of 9: dedup/report.md. Keep or discard only: batch_deduplication/operations.py.
Content gap; filtering and reranking studies: retrieval/report.md; memory_system/report.md.
Fixed-store comparisons: memory_system/effectiveness/report.md (June, 30 paired boards, selected town
measures, multiplicity and low-baseline caveats; v6, no clear benefit).
Credit: credit/report.md (grading against the roles, memory-off comparison, prune and evict).
Abstention case: credit/report.md §6 (the Vigilante lesson quoted; abstain graded neutral; missing
comparison treated as zero; the fix; re-scoring pruned the lesson; never replayed).
Endpoint: v7/report.md (30 paired boards, worse on 19, paired t p = 0.065; final memory against none).
Today: v8 decisions §11 (offline batch), §14 (credit apart from learning), §16; TicketOffice.tsx (off by
default); no ten-seat learning tick recorded (tick_runs empty).
Next test: owner ruling 2026-10-26 (new labelling and runs needed). -->
