# Cost and latency

A single game of The Ninth Express can involve hundreds of model calls across player discussions, voting, night actions and supporting components. Each call reads thousands of tokens and may involve substantial reasoning beyond the final visible output.

The goal was to keep each game inexpensive and responsive for the human player without degrading agent behaviour. Balancing cost, latency and decision quality shaped model selection, reasoning effort, prompt design and which operations need to complete during live gameplay.

This page examines the breakdown of inference costs across the game's components and the strategies used to manage cost and latency. It covers model selection, reasoning effort, prompt caching, context compression and offline batch processing to manage inference costs, as well as parallel execution and overlapping inference with event presentation to reduce player waiting time.

## Cost breakdown

In a sample of 16 games using Haiku 5.5 with memory disabled (the default setting), each game required between 104 and 254 model calls, with a median of 183. The number of calls varies with the length of the game and the number of decisions made by each player.

Each call is billed for the tokens the model processes (input) and the tokens it generates (output, including reasoning). Input accounts for approximately 90% of the tokens processed but only around half of the inference cost after accounting for prompt caching.

**Breakdown by input and output tokens**

| Token category | Tokens per game | Share of tokens | Cost per game |
|---|---:|---:|---:|
| Input, uncached | ~680,000 | 42% | ~$0.07 |
| Input, read from cache | ~760,000 | 48% | <$0.01 |
| Output, response | ~85,000 | 5% | ~$0.04 |
| Output, reasoning | ~75,000 | 5% | ~$0.04 |
| **Total** | **~1,600,000** | **100%** | **~$0.16** |

The different components of the game vary in how frequently they invoke a model and how many tokens each call processes. The following table shows the inference workload of two ten-agent Haiku 5.5 games with memory enabled, supplemented with estimated post-game memory extraction requirements.

**Breakdown by call type**

| Component | Calls per game | Input tokens per call | Output tokens per call | Share of input tokens | Share of output tokens |
|---|---:|---:|---:|---:|---:|
| Agent turn (discussion, vote or night action) | 140–160 | 9,700–10,000 | 1,100–1,250 | ~60% | 58–62% |
| Memory lookup | 34–51 | 9,200–10,000 | ~1,000 | 14–19% | 13–16% |
| Day summary | 4–5 | ~8,500 | 3,800–5,400 | ~2% | 5–9% |
| Dialogue repetition check | 10–16 | 1,300–1,700 | 160–180 | ~1% | ~1% |
| Post-game memory extraction | 30 | ~16,200 | ~1,700 | 18–22% | 17–18% |

*The two live games made 197 and 228 model calls respectively. Post-game extraction figures are estimated from separate games using a different model and are included in the token-share calculations.*

Agent turns account for the largest share of the inference workload. Of the 140–160 agent turns in each game, 87–88 are discussion turns. Optimising discussion calls therefore offers a substantial opportunity to reduce inference costs during gameplay.

Most live model calls are input-heavy, with the day summariser generating considerably more output per call than other components. However, summarisation runs only once per game day, limiting its contribution to the overall workload.

When memory is enabled, each memory lookup processes approximately as many tokens as an agent turn. The memory system is still experimental and does not perform retrieval on every turn.

Post-game memory extraction has the largest input requirement per call because it processes the completed game's state and dialogue history. Experiments have also indicated a need for more capable models to extract observations that generalise to subsequent games. Unlike live components, however, extraction does not need to complete during gameplay.

## Managing user-perceived latency

A smooth gameplay experience requires that players do not have to wait excessively for agents to respond. However, the duration of a model call does not necessarily correspond to how long a player waits. Two strategies are used to reduce user-perceived latency: overlapping inference with event presentation and executing independent model calls in parallel.

### Overlapping inference with event presentation

The browser only needs to present events at a pace that allows players to read and follow the game. While the browser presents an event, the engine can continue generating subsequent events. If these are generated faster than the browser presents them, they accumulate in a queue.

This provides a buffer for subsequent operations that may take longer, such as tasks involving substantial information extraction or model calls that require retries. The player only experiences inference-related waiting when the browser catches up with the events the server has generated.

| Remaining presentation time | Time until the next event is ready | Visible wait |
|---|---:|---:|
| 8 seconds | 5 seconds | None |
| 4 seconds | 6 seconds | 2 seconds |

### Parallelising independent model calls

Where decisions do not depend on one another, model calls can be executed concurrently rather than sequentially. For example, AI players can cast their votes in parallel because each makes its decision based on the same completed discussion.

Other parts of the game impose sequential dependencies. During an open discussion, a player responding to an accusation needs to receive the accusation before generating a reply. The wolf pack's night discussion similarly involves a sequence of dependent decisions. These dependencies limit how far inference can be parallelised.

### Measuring visible waiting time

I reconstructed the stage's waiting time from game events and model traces. Across seven hosted Haiku games played during development, inference-related waiting was estimated to occupy **roughly 3–5% of stage playing time**, excluding time spent waiting for human decisions.

The range reflects two assumptions about how much previously generated content remained queued for presentation, rather than variation between the fastest and slowest games. No formal user study was conducted to establish what constitutes an acceptable waiting time.

Passes exposed the difference between generation and presentation time particularly clearly. A pass was displayed for four seconds, while a discussion call took a median of 5.4 seconds. Several consecutive passes could therefore exhaust the queued events and leave the player waiting.

Although extending the presentation time of each pass could conceal some of this latency, it would also unnecessarily lengthen the game. The objective is to maintain responsive gameplay, rather than simply minimise visible waiting time.

## Model selection and reasoning effort

### Model selection

The different components of the game have different requirements for model capability, cost and inference speed.

Agent turns account for most of the live inference workload, making the cost and latency of the model particularly important. A model that is marginally more expensive per call can substantially increase the cost of a completed game when invoked hundreds of times.

Other components run less frequently but have a greater influence on downstream decisions. The day summariser, for example, runs once per game day, but inaccuracies or omissions in its output can affect every agent's subsequent decisions. This makes it a candidate for a more capable model or additional reasoning effort without incurring the cost of upgrading every agent turn.

Post-game memory extraction has different requirements again. Its purpose is to identify observations from a completed game that can improve agent behaviour in future games. Some cheaper models struggled to produce observations that generalised beyond the original game, retaining references to specific player IDs that would have no equivalent meaning in subsequent games. Since extraction runs offline, more capable models can be used without affecting the responsiveness of live gameplay.

Model selection is therefore based on performance on the specific tasks within the game. Public benchmarks are useful for shortlisting candidates, but they do not establish whether a model can interpret the game's rules, produce valid actions, reason effectively with the available evidence or respond within a reasonable time.

The evaluation process is described in [Model admission](../5_evaluation/model_admission/model_admission.md).

For reference, the following are observed average inference costs per completed game for several models offered on the website.

| Model | Average inference cost per game |
|---|---:|
| DeepSeek V4.1 Flash | $0.10 |
| GPT-6 Luna | $0.11 |
| GLM 5.3 Flash | $0.09 |
| Haiku 5.5 | $0.15 |

These figures provide an indication of the cost of playing with each model rather than a controlled comparison. Game length and settings vary between games, affecting the number of calls and tokens processed. Hosting costs are excluded.

### Configuring reasoning effort

Increasing a model's reasoning effort can improve its ability to make decisions, but also increases the number of billed output tokens and can increase inference latency. The benefit of additional reasoning was investigated separately for voting and discussion turns.

In one experiment, 16 selected voting situations were replayed using Haiku at low and medium reasoning effort. Each situation was replayed multiple times using the output mode employed during live gameplay.

| Reasoning effort | Votes targeting an actual threat | Average output tokens per vote |
|---|---:|---:|
| Low | 62% | ~1,440 |
| Medium | 77% | ~2,120 |

Medium reasoning effort improved the proportion of votes targeting an actual threat among valid responses, at the expense of approximately 47% more output tokens per vote.

The same benefit was not observed in an earlier experiment involving discussion turns. Additional reasoning effort produced little improvement in factual errors, while turn duration increased from 6.7 to 11.2 seconds. This experiment used an enforced structured-output format, so its results are specific to that configuration.

These experiments provide a reason to evaluate reasoning effort independently for each task rather than apply a higher setting across the entire game. Voting may benefit from more extensive reasoning about the available evidence, whereas additional reasoning during discussion may increase cost and latency without a comparable improvement in behaviour.

The voting experiment was conducted on selected situations rather than complete games. Whether the observed improvement translates into better overall gameplay, and whether medium reasoning effort should be adopted for voting, remain open questions.

## Reducing repeated input costs through prompt caching

### Prompt structure and cache reuse

A large proportion of the information provided to agents is shared across players and turns. Every player needs to understand the game rules, read summaries of previous days and follow the current day's public discussion. Only information such as the player's role, private observations and strategy differs between seats.

Without caching, the provider charges for processing this shared information each time it appears in a model call.

Prompt caching allows providers to reuse previously processed input when successive prompts share an identical prefix, reducing the cost of those input tokens. The model still generates a new response for each call; generated output is not discounted by prompt caching.

The original prompt layout placed the player's role card before the public conversation history. Although much of the subsequent content was identical across players, their prompts diverged early because of their different roles, limiting cache reuse.

The prompt was reorganised to place shared content before seat-specific information.

**Previous prompt layout**

```text
Game rules
────────────────── shared prefix ends
Player's role card
Previous days' summaries
Current day's public transcript
Other seat-specific information
```

**Revised prompt layout**

```text
Game rules
Previous days' summaries
Current day's public transcript
────────────────── shared prefix ends
Board details, role card and task instructions
Private results, strategy notes and retrieved lessons
```

This allows a larger portion of the prompt to be reused across different players and task types. As the public transcript grows throughout the day, cache boundaries also need to account for the additional dialogue.

### Provider-specific caching behaviour

Providers differ in how prompt caching is implemented, including whether caching occurs automatically or requires explicit configuration.

For example, automatic caching in the tested Gemini configurations on Vertex AI produced no recorded cache reads, whereas explicitly configured caches were successfully used during offline extraction.

Cache effectiveness therefore needs to be verified against actual token usage and billing records. The presence of repeated content in a prompt does not establish that the provider has cached it. Where providers charge for writing caches, insufficient reuse can also make caching more expensive than processing the input normally.

### Effect on inference costs and agent behaviour

Reorganising the prompt also changes the order in which the model encounters information and instructions. The revised layout was therefore evaluated for its effect on both inference cost and agent behaviour.

In a small comparison using the same two starting deals per version, the revised layout reduced Luna's cost per call by **28%**.

Haiku did not achieve a comparable reduction. Under the revised layout with the unenforced output schema, it generated more reasoning tokens, largely offsetting the savings from cached input.

The change also increased Haiku's participation in discussion. With more players choosing to speak rather than pass, the games generated more discussion turns and became more expensive overall.

The additional participation was retained, although an improvement in overall play quality was not established.

This illustrates why the effectiveness of a prompt optimisation needs to be assessed at both the individual-call and application levels. A layout that reduces the cost of processing input can also change agent behaviour, the number of calls made and the amount of output generated over a complete game.

*Explore: Making prompt caching work across providers →*

## Managing context size and call frequency

While prompt caching reduces the cost of processing repeated input, the design of the game also determines how much information needs to be processed and how many model calls are made.

### Compressing historical context

Retaining the complete dialogue history in every agent's prompt would cause input tokens to accumulate throughout the game. Discussions in later days would become increasingly expensive because each player would need to process the dialogue from all previous days.

The day summariser reduces this growth by replacing previous days' transcripts with structured summaries of the discussions. The summaries need to retain information that remains relevant to subsequent decisions, particularly accusations, defences, role claims and reported night actions.

Summarisation introduces an additional model call and creates a risk of losing or distorting evidence. Its effectiveness therefore depends not only on the reduction in input tokens, but also on whether the compressed representation preserves the information agents need.

The design and evaluation of the day summariser are discussed in the context engineering and evaluation chapters.

### Controlling discussion length

Longer discussions increase inference costs in two ways. They require additional model calls to generate player responses, and each new contribution becomes part of the context processed by subsequent players.

The discussion scheduler limits the number of turns in each discussion while allowing outstanding replies to finish. This provides an upper bound on the amount of discussion without immediately cutting off an unresolved exchange when the limit is reached.

The game also uses a separate dialogue checker to identify repetitive contributions before they enter the public transcript. Because the check takes place after a response has been generated, it does not avoid the cost of generating that response and introduces an additional model call. Its potential inference savings come from preventing repetitive dialogue from increasing the input processed by subsequent players.

Both mechanisms were primarily introduced to improve the gameplay experience. Their effectiveness cannot be assessed solely by the number of calls or tokens they eliminate, since restricting discussion too aggressively can prevent players from sharing evidence or responding to accusations.

The speaking rules and their calibration are described in the [conversation orchestration chapter](../1_game_design_orchestration/conversation/conversation.md).

## Offline processing and batch inference

### Separating offline and live workloads

Not every component of the game needs to produce a result immediately.

Post-game memory extraction reviews completed games to identify useful observations, while synthesis consolidates those observations into reusable advice. Neither operation is required to continue the game that produced the information.

Moving these operations outside live gameplay allows more extensive analysis and the use of more capable models without increasing the time players spend waiting.

It also makes these workloads suitable for batch inference APIs, which offer discounted pricing in exchange for asynchronous processing.

### Combining batching with prompt caching

Unlike prompt caching, which discounts repeated input, batch inference can reduce the cost of both input and output tokens.

This is particularly useful for extraction and synthesis because these components use relatively capable models and generate substantial amounts of analysis. Even when most of their input is cached, the cost of generated output remains significant.

Where supported by the provider, prompt caching and batch pricing can be combined to reduce different parts of the inference bill.

### Accounting for retries and cache misses

The actual cost of batch processing can differ considerably from estimates based on successful requests alone.

In one Sonnet extraction run, 21 games were processed across 630 batch calls. **The total cost was 19.99, compared with an initial estimate of approximately 9.50. 



The investigation identified two contributing factors. Validation retries were writing new caches rather than reusing the shared input, and some requests within the original batch also incurred cache-write charges instead of cache-read charges.

The retry mechanism was subsequently revised and error logging improved to make these additional costs easier to identify. The savings from these changes have not yet been measured in a comparable full run.

Cost estimates for offline processing therefore need to account for cache writes, cache misses and validation retries in addition to the expected input and output tokens of successful requests.

## Further optimisation explored

Some supporting components perform relatively narrow tasks, such as ranking retrieved memories or checking whether a new lesson duplicates one already stored. These may not require a general-purpose LLM if a smaller specialised model can achieve sufficient accuracy.

I explored training smaller models to replace API-based memory ranking and duplicate checking. Although these models were trained and benchmarked, they have not been integrated into the deployed game.

Their results are documented in the [fine-tuning investigation](../../evidence/fine_tuning/report.md). They do not contribute to the inference costs or performance measurements presented in this chapter.

<!--
Sources and editorial scope, 2026-10-30:
- Owner revision: removed arbitrary $0.30 budget; goal is inexpensive games with useful behaviour
  and responsive play. Self-contained L1, optional L3s. No cross-provider price forecast.
- Frontend averages supplied by owner in conversation: DeepSeek $0.10, Luna $0.11, GLM $0.09,
  Haiku $0.15. Rounded snapshot, not independently fetched. Before publication record sample
  counts, snapshot date and memory setting. server/routes/system.py and schemas/requests.py
  confirm separate completed-game means and counts for memory on/off, not these specific values.
- content_plan.md historical claims inventory: memory-on Haiku games $0.2146/197 calls and
  $0.2550/228 calls, re-derived from batch_results/cache_ab_2026_10_13/haiku_after.jsonl.
  No reanalysis performed in this edit. These are gameplay costs, not offline extraction.
- evidence/caching/experiment_log.md section 17: sixteen-game aggregate, roughly 90% input
  tokens but about half the bill output. Uses the existing analysis, not a fresh numerical audit.
- Input and output table, 2026-12-01: from the same section 17 (calls 104-254, mean 172; input
  mean 1,442,000, 53% read from cache; output mean 160,000, about 75,000 reasoning; $0.07 plain
  input, under a cent cached, $0.08 output, $0.16 mean). Newly derived from those: the cached
  and uncached token counts (1,442,000 x 0.53 and x 0.47), the 1,600,000 total and the three
  token shares, and the split of the 160,000 output into about 75,000 reasoning (recorded) and
  about 85,000 reply (the remainder), each about $0.04 because both are billed at the output
  rate ($0.08 in all). The discussion figure ($0.110 of $0.215, one memory-on game, 2026-10-13) is from
  the former content plan's by-call-type exhibit; superseded by the table below.
- Kinds-of-call table, 2026-12-01: game_cache_share.py rerun (read-only, from Langfuse traces) on
  batch_results/cache_ab_2026_10_13/haiku_after.jsonl, two games, $0.2146/197 calls and
  $0.2550/228 calls. Per-call tokens = each type's input or output divided by its calls; shares =
  its input or output over the game's Haiku input (1,754,420 and 2,178,339) or output (231,845
  and 259,281), plus lesson extraction's 30 calls (484,677 input, 51,632 output) added to each
  game's totals at the owner's request, 2026-12-01; all newly derived. Extraction's tokens are
  from other games and a different model, so its shares are an estimate. "Agent's turn" merges the script's
  discussion, night and vote rows (owner, 2026-12-01): 140 calls, 1,357,900 input and 174,800
  output in game 1; 160 calls, 1,598,900 and 179,400 in game 2; discussion alone is 87 and 88
  of those calls. "Repetition check" is the script's
  "gate/filter" row (echo gate and opening filter). Its "other" row (2-3 calls, about 1%) is
  left out, as is one rescue call on another model in game 2.
- Lesson extraction row: batch_results/extraction_runs/sonnet_rest_2026-10-12/summary.json, the
  "(batch)" usage row over 630 calls: input 1,766,331 + 6,907,440 cache reads + 1,504,445 cache
  writes = 10,178,216 (16,156 a call); output 1,084,275 (1,721 a call). The about 91 direct
  retries and the Haiku de-halo batch are not in the row. Extraction inside a live game was
  removed on 2026-10-12 (evidence/extraction/post_game/report.md).
- evidence/extraction/post_game/report.md section 4: seat IDs in extracted observations helped
  rule out cheaper models. Summary rationale describes where to test additional effort; does
  not claim a stronger summariser proved better.
- Former quiet-game reference retained in evidence/gameplay/data/persona_voice_games/README.md:
  16 games, $0.08–0.26, memory off. Removed from main copy to avoid competing cost samples.
- evidence/caching/report.md sections 1, 3.2, 4.1–4.6, 5: shared layout, provider observations,
  paired game comparison, participation, retry costs, accounting corrections.
- frontend/docs/stage_fit/README.md: seven Haiku games, reconstruction assumptions,
  2.7–5.1%, pass and discussion timings, parallel votes and sequential wolf night chain.
  Simplified timing table is explanatory arithmetic, not two measured events.
- evidence/gameplay/deduction/experiment_log.md sections 2 and 9: separate output modes,
  selected vote samples (valid-only rates), output tokens, discussion latency, pending decision.
  Section 9 read from owner's current working tree, including recent revisions.
- writeup/1_game_design_orchestration/conversation/conversation.md: cap drains obligations;
  after-generation echo gate. These mechanisms are not claimed as measured net cost savings.
- evidence/extraction/day_summary/report.md and context-engineering chapter: historical
  context compression and fidelity trade-off; no claimed comparison proving net savings.
- evidence/fine_tuning/report.md: trained/benchmarked, not deployed; no claimed production saving.
- Optional L3 destinations are recorded in content_plan.md. No links to nonexistent pages.
- Public tag: LLM inference optimisation.
-->
