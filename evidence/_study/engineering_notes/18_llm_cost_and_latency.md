# U18. Cost and latency of model calls: what is billed, what is waited for, and the levers

<!-- Writing rules for every note: docs/writing/core_rules.md (the "Study notes" column of its table). -->

**Reading time:** about 20 minutes for Parts 1 to 3 (estimate); Part 4, 3 minutes · **Builds on:** U2 (running calls at the same time), U8 (the usage records) · **Related:** U14 (limiting spend on the live service), U15 (capacity) · **Feeds write-up chapter:** 6

**The question:** an application makes hundreds of model calls for one unit of work. What decides
the bill, what decides how long a person waits, and which settings change either one?

**First answer, before reading on:** which costs more in my game, the tokens the model reads or
the tokens it writes? A rough answer is enough; section 3.1 has the answer.

**Where this note comes from.** Drafted on 2026-12-01 from the write-up's chapter 6 page and the
dated records it cites. The two lever tables in Part 2 are copied from that page so that a copy
stays here if the page drops them, with a column for my system added. Part 3 is taken from those records; I did not read
the code again for this note, and Appendix B says which record supports each fact. This note is
short on purpose.

**Core and detail.** The core is four ideas: the bill is a sum over four kinds of token (1.1),
the time of one call is mostly the time to write its output (1.2), the wait a person feels is not
the time of one call (1.3), and every lever changes one of four things (1.4).

## The whole idea

```text
bill  =  for every call:   new input × input rate
                         + cached input × cached rate        (much lower)
                         + input written to the cache × write rate   (some providers)
                         + output, reasoning included × output rate  (the highest rate)

time of one call  =  time until the first token   (grows with the input, and with reasoning)
                   + output tokens ÷ writing speed

wait a person feels  =  time until the next thing is ready  −  time they are still busy
                        with what is already on the screen
```

| Concept | The question it answers |
|---|---|
| The four kinds of token | Which part of a call is the money going to? |
| The time of one call | Is the call slow to start or slow to finish? |
| The wait a person feels | Does a slow call actually make anyone wait? |
| The four things a lever can change | The price of a token, the number of tokens, the number of calls, or the wait itself |

---

# Part 1 — Fundamentals

The example for this part is a support assistant. It answers a customer's ticket using a long
policy document. The numbers in this part are illustrative, not measured.

## 1.1 What a call is billed for

A provider bills a call by counting tokens in four groups, each at its own rate.

- **New input:** tokens the model reads that the provider has not processed recently. Billed at the
  input rate.
- **Cached input:** tokens at the start of the prompt that are identical to the start of a recent
  prompt. The provider reuses its earlier processing and bills them at a much lower rate.
- **Cache writes:** on some providers, storing a prompt's start so later calls can reuse it is
  billed above the input rate.
- **Output:** tokens the model writes. **Reasoning tokens are billed as output**, even when the
  application never shows them.

The output rate is higher than the input rate, usually several times higher. So the number of
tokens and the share of the bill can point in opposite directions. The support assistant reads a
20,000-token policy and writes a 500-token answer: 98% of the tokens are input. If the policy is
cached and the output rate is five times the input rate, the answer can still be a large part of
the bill.

The first step for any cost question is therefore to split the usage records into these four
groups, per kind of call. A total token count hides which group the money goes to.

## 1.2 What one call's time is made of

A model writes its output one token at a time. The time of a call has two parts:

- **Time to the first token.** The provider reads the input before it writes anything. A long
  prompt delays the first token, mostly when the input is new and not cached. Reasoning also
  happens before the visible answer starts.
- **Time to write the output.** This is the number of output tokens divided by the model's writing
  speed. For an answer of any length it is the larger part.

So the two questions for a slow call are separate. If it is slow to start, look at the input and
the reasoning. If it starts quickly and is slow to finish, look at how much it writes.

### Check

The support assistant's answers take 12 seconds. Cutting the policy document from 20,000 tokens
to 10,000 saves half a second. Why so little?

<details><summary>Answer</summary>
Most of the 12 seconds is spent writing the answer, and the input only affects the time before
the first token. Shortening the answer, or asking for less reasoning, would save more.
</details>

## 1.3 The wait a person feels is not the time of one call

A person waits only when they have nothing to read or do and the next result is not ready. Three
things separate that wait from the time of a call:

- **Streaming.** The answer is shown while it is being written, so the person starts reading after
  the time to the first token, not after the whole call.
- **Running calls at the same time.** Calls that do not depend on each other can run together.
  Three calls of five seconds take five seconds, not fifteen. A call that needs another call's
  result cannot be moved this way.
- **Preparing ahead.** If the application can start the next call while the person is still reading
  the previous result, part or all of the call's time is hidden.

The measure that matters is the time a person spends waiting with nothing to do. A call's own
latency is one input to that measure.

## 1.4 Every lever changes one of four things

| What the lever changes | Levers |
|---|---|
| The price of a token | A cheaper model; prompt caching (input only); batch pricing (work that can wait) |
| The number of tokens in a call | Less reasoning; a shorter answer or fewer output fields; a shorter or summarised context |
| The number of calls | A limit on turns; one call in place of two; application code in place of a model call |
| The wait itself | Streaming; running independent calls together; preparing ahead; moving work out of the path the person waits on |

Most levers on the first three rows also change what the model can do, which is why Part 2 sets
each one against what it gives up.

## 1.5 Prompt caching, the mechanism

A provider can reuse its processing of a prompt's start when a later prompt begins with exactly
the same tokens. Four facts follow from that:

- **Only an identical beginning is reused.** One changed token ends the match, and everything after
  it is new input. So the stable material goes first and the changing material goes last.
- **Only input is discounted.** The model still writes a new answer for every call, at the full
  output rate.
- **Providers differ in how it is switched on.** Some cache automatically, some need the request to
  mark where the reusable part ends, and some need a cache object created in advance.
- **It has to be checked in the usage records.** A repeated prompt is not evidence of a saving. The
  record of each call says how many tokens were read from the cache.

Where a provider charges for cache writes, a prompt start that is written once and never read
again costs more than not caching at all.

## 1.6 Batch pricing, the mechanism

A batch API accepts many requests at once and returns the results later, at a lower price.
Unlike caching, the discount covers output as well as input. The condition is that nothing is
waiting for the answer. Work a person is waiting on cannot move to a batch.

### Check

A task reads a 15,000-token document and writes a 4,000-token analysis, once per document,
overnight. Caching or batch pricing: which helps more, and why?

<details><summary>Answer</summary>
Batch pricing. The work can wait, and a large part of the cost is the 4,000 output tokens, which
caching does not discount. Caching helps only if many calls share the same document.
</details>

---

# Part 2 — The choices

These two tables are copied from the write-up's chapter 6 page as it stood on 2026-12-01. The last
column is added here.

## Settings with a trade-off

Each of these moves cost and speed one way and the model's ability, or the room to play, the other
way.

| Lever | Towards lower cost or shorter waits | Towards more capability or room to play | What determines the choice | In my system |
|---|---|---|---|---|
| **Model tier** | Smaller models are typically cheaper and faster, but may struggle with the task. | More capable models usually cost more; latency needs measuring. | Does the improvement on the real task justify the additional cost and wait? | A low-priced model for every agent's turn; a stronger model for lesson extraction (3.2). |
| **Thinking effort** | Less reasoning usually reduces output cost and response time, but may miss useful deductions. | More reasoning can improve decisions, while adding cost and latency. | Which tasks actually improve with more effort? | Low effort on turns. Medium effort for votes was tested and is undecided (3.3). |
| **Historical context** | More compression reduces repeated input, but risks losing evidence and adds summarisation work. | More original history preserves detail, but increases input and may still be misread. | What information must survive for later decisions? | Each finished day is replaced by a summary (3.5). |
| **Discussion allowance** | Tighter limits bound calls and transcript growth, but can cut useful exchanges short. | More turns allow fuller discussion, but can add repetition, cost and playing time. | Have the participants had enough opportunity to contribute and to answer? | A cap on turns that lets outstanding replies finish (3.5). |

The statement that smaller models are faster is a starting assumption for testing, not a measured
ranking of the models I use. The provider guidance I had linked for it (Appendix B, Reading) says
to choose a model that fits the task and to keep the fastest configuration that still meets the
quality target; it does not say a smaller model is always faster.

## Optimisations with conditions

These two lower the price without changing what the model is asked to do, when their conditions
are met.

| Optimisation | Benefit | Limitation or condition | In my system |
|---|---|---|---|
| **Prompt caching** | Reduces charges for repeated input. | Does not discount output. Requires reusable input and provider support; rearranging prompts can change behaviour. Cache-write charges can outweigh savings when reuse is low. | A prompt layout with the shared material first (3.4). |
| **Offline batching** | Discounts eligible input and output, including expensive generated analysis. | Results arrive later, so only work that live use does not immediately depend on can move here. Retries and cache misses still affect the bill. | Lesson extraction, after the game (3.6). |

No row is the better design. Each one is chosen per kind of call, from the usage records of that
kind of call.

---

# Part 3 — My Werewolf system

Every number here is from a dated record named in Appendix B. Project file and symbol names are
in Appendix B, not in this part.

## 3.1 What a game is billed for

Sixteen games with ten AI seats, played by Haiku 5.5 with memory off (2026-10-18), made between
104 and 254 model calls each, 172 on average. The average game:

| Tokens | Per game | Share of tokens | Cost per game |
|---|---:|---:|---:|
| New input | about 680,000 | 42% | about $0.07 |
| Cached input | about 760,000 | 48% | under $0.01 |
| Output, the reply | about 85,000 | 5% | about $0.04 |
| Output, reasoning | about 75,000 | 5% | about $0.04 |
| **Total** | **about 1,600,000** | | **$0.16** |

Input is nine-tenths of the tokens and output is half of the bill. This is the first answer:
in my game the two cost about the same, although the model reads nine times more than it writes.

Two games with memory on (2026-10-13, 197 and 228 calls) show the kinds of call. The shares are of
the game's tokens with lesson extraction's 30 calls counted in; extraction was measured on other
games and on Sonnet 5.5, so its shares are an estimate.

| Kind of call | Calls per game | Input per call | Output per call | Share of input | Share of output |
|---|---:|---:|---:|---:|---:|
| Agent's turn (discussion, vote or night action) | 140–160 | 9,700–10,000 | 1,100–1,250 | about 60% | 58–62% |
| Memory lookup | 34–51 | 9,200–10,000 | about 1,000 | 14–19% | 13–16% |
| Day summary | 4–5 | about 8,500 | 3,800–5,400 | 2% | 5–9% |
| Repetition check | 10–16 | 1,300–1,700 | 160–180 | about 1% | about 1% |
| Lesson extraction | 30 | about 16,200 | about 1,700 | 18–22% | 17–18% |

Of the 140 to 160 turns, 87 or 88 are discussion turns. The kinds of call are close in size, so
the bill follows how often each one happens. The day summary is the only call that writes heavily
for what it reads, and it runs once per finished day.

## 3.2 Model by kind of call

Every agent's turn runs on a low-priced model, because a turn is repeated 140 to 160 times and
the player is watching. The frontend's averages for completed games (read 2026-10-30) were
about $0.09 to $0.15 a game across the four models offered. Those are different games of
different lengths, not a controlled comparison.

Lesson extraction runs on a stronger model. One reason is recorded: cheaper models left player
ids in the extracted observations, which ties a lesson to a seat that means something different
in the next game.

## 3.3 Thinking effort

Two replays tested more reasoning, on Haiku.

- **Votes.** Sixteen selected vote cases, replayed repeatedly. Medium effort chose an actual threat
  in 77% of valid samples, against 62% at low effort. Output rose from about 1,440 to 2,120 tokens
  per vote. Whether to use medium effort for votes is undecided.
- **Discussion.** An earlier replay with enforced structured output found little change in factual
  errors, while the time of a turn rose from 6.7 to 11.2 seconds.

So effort is tested separately for each kind of call. Neither replay is a comparison of whole
games.

## 3.4 Prompt caching

Most seats read the same rules and the same public conversation. The prompt puts that shared
material first and each seat's private material after it, so a seat's call can reuse what another
seat's call already had processed. Before this layout, each seat's role card came before the
conversation, so the prompts differed early and little was reused.

- **Each provider needed its own handling.** DeepSeek caches automatically. OpenAI caches up to a
  boundary. Claude caches only where the request places a mark. Gemini needs a cache object;
  automatic caching on Vertex returned no cache reads in the configurations I tested.
- **The saving depended on the model.** In a comparison of two games per arm on the same deals, the
  new layout cut Luna's cost per call by 28%. Haiku's cost per call stayed about the same, because
  Haiku wrote more reasoning under the new layout and that used up the input saving.
- **The layout changed behaviour.** Haiku took more discussion turns under the new layout, so its
  games cost more in total. I kept the layout. An improvement in the quality of play was not
  established.

## 3.5 Limiting the number of calls and the size of the input

- **Day summaries.** Each finished day's transcript is replaced by a summary in later prompts. This
  adds one call per day and can drop or distort evidence.
- **The discussion cap.** A limit on discussion turns that lets replies already owed finish.
- **The repetition check.** A small call that holds back a line that repeats what was said. It runs
  after the line is written, so the line is already paid for. The saving is that the repeated line
  is not read in every later prompt. No net saving has been measured for it.

## 3.6 Work moved out of the game

Lesson extraction ran inside the game until 2026-10-12. Nothing in the game needs its result, so
it now runs afterwards as a batch job, from inputs the game saves when it ends.

One run of 21 games (630 calls, Sonnet 5.5, batched) cost $19.99 against an estimate of about
$9.50. The output cost was as expected ($7.39). The difference was cache writes: about 91 replies
failed validation and each retry stored its own copy of the prompt's start ($7.02), and about 92
batch requests stored the start again instead of reading it ($3.01). Retries now go through a
second batch. The saving from that change has not been measured on a full run.

## 3.7 The wait the player feels

The browser shows each event for some seconds, and the server prepares the next events during
that time. The player waits only when the screen has shown everything that is ready.

- **Measured.** For seven hosted Haiku games, I rebuilt the screen's waiting time from the game's
  events and the model traces. It was roughly 3 to 5% of the playing time, not counting time spent
  waiting for the human's own move. The range comes from two assumptions about how much prepared
  content was still queued, not from the fastest and slowest games.
- **Where it shows.** A pass is displayed for four seconds, and a discussion call took a median of
  5.4 seconds. Several passes in a row use up the prepared events.
- **What can run together.** Votes are collected at the same time, because every agent votes from
  the same finished discussion. A discussion turn needs the previous speaker's line, and the wolves'
  night actions follow each other, so those cannot.

## 3.8 Not established

- A measured saving for the day summaries, the discussion cap or the repetition check.
- The cost of switching memory on. The memory-on and memory-off games are different runs.
- Any Sonnet or Opus game in the seats. The figures for those are the same tokens priced at other
  rates.
- The small trained models for memory ranking and duplicate checks were benchmarked and are not
  deployed, so they save nothing in the figures above.

---

# Part 4 — Review

## In 30 seconds

A call is billed for new input, cached input, cache writes and output, and reasoning counts as
output. Output has the highest rate, so the share of tokens and the share of the bill differ. A
call's time is the time to its first token plus the time to write its output, and the writing is
usually the larger part. A person waits only when nothing is ready for them, so streaming, running
calls together and preparing ahead can hide a call's time. A lever changes the price of a token,
the number of tokens, the number of calls, or the wait. Caching discounts repeated input only.
Batch pricing discounts input and output, for work nobody is waiting on.

## My Werewolf system in one paragraph

A ten-agent game on Haiku 5.5 with memory off makes about 172 calls and costs about $0.16. Input
is nine-tenths of the tokens and output, half of it reasoning, is half of the bill. Agents' turns
are about 60% of the calls and of the tokens. Turns run on a low-priced model at low thinking
effort; medium effort helped on selected votes and is undecided. The prompt puts shared material
first so seats reuse each other's input, which cut Luna's cost per call by 28% and left Haiku's
unchanged. Finished days are summarised and discussion is capped. Lesson extraction runs after
the game as a batch job on a stronger model. The player waited for roughly 3 to 5% of the playing
time in seven Haiku games.

## Problems

**Problem A.** A coding assistant sends a 30,000-token repository summary with every request and
writes answers of about 2,000 tokens. Users complain that answers are slow and the bill is high.
Name one lever for each complaint and what to check before using it.

**Problem B.** A draft sentence for the write-up: "Prompt caching cut the cost of a game by 28%."
What is supported, what is not, and what is the accurate wording?

---

# Appendix A — Answers to the problems

**Problem A.** The bill: put the repository summary first and unchanged so it is read from the
cache, then check in the usage records that cache reads are reported. Caching will not reduce the
cost of the 2,000 output tokens. The speed: the answer is slow to finish because of what the model
writes, so ask for a shorter answer or less reasoning and check that answer quality holds, and
stream the answer so the user reads while it is written.

**Problem B.** Supported: in a comparison of two games per arm, the new prompt layout cut Luna's
cost per call by 28%. Not supported: a saving per game, or a saving on every model. Haiku's cost
per call did not change, and its games grew longer. Accurate wording: "On Luna, the shared-first
prompt layout cut the cost per call by 28% in a two-game comparison; on Haiku the cost per call
did not change."

---

# Appendix B — Implementation and evidence reference

*Each claim carries its support: **record** (a dated written record, not re-read in the code),
**derived** (my arithmetic from a record, 2026-12-01). No code was read for this note. Paths are
from the repository root.*

**What a game is billed for (3.1)**

- The sixteen games, their calls, tokens and cost: **record** `evidence/caching/experiment_log.md`
  section 17; the games are in `evidence/gameplay/data/persona_voice_games/`.
- The new and cached token counts, the 1,600,000 total, the token shares, and the split of output
  into reply and reasoning with $0.04 each: **derived** from that section (input 1,442,000, 53%
  cached; output 160,000, about 75,000 of it reasoning; output $0.08).
- The kinds-of-call table: **derived** from `evaluation/experiments/game_cache_share.py` run on
  `batch_results/cache_ab_2026_10_13/haiku_after.jsonl` on 2026-12-01 (reads traces, makes no model
  calls). "Agent's turn" is the script's discussion, night and vote rows added together.
  "Repetition check" is its "gate/filter" row.
- Lesson extraction's tokens per call: **derived** from
  `batch_results/extraction_runs/sonnet_rest_2026-10-12/summary.json`, the batch usage row over 630
  calls. The retries and the clean-up batch on Haiku are not in the figure.

**Model, effort, caching (3.2 to 3.4)**

- The frontend's averages per model: **record** `evidence/caching/experiment_log.md` section 17,
  the table of served games.
- Player ids in extracted observations: **record** `evidence/extraction/post_game/report.md`
  section 4.
- The two effort replays: **record** `evidence/gameplay/deduction/experiment_log.md` sections 2
  and 9.
- The shared-first layout, the 28% on Luna, Haiku's unchanged cost per call and higher
  participation, and the providers' differences: **record** `evidence/caching/report.md` sections
  3 and 4; `evidence/caching/experiment_log.md` sections 13, 14 and 18.

**Calls, offline work, the wait (3.5 to 3.7)**

- Day summaries: **record** `evidence/extraction/day_summary/report.md`. The cap and the
  repetition check: **record** `writeup/1_game_design_orchestration/conversation/conversation.md`.
- Extraction removed from the live game on 2026-10-12: **record**
  `evidence/extraction/post_game/report.md`. The $19.99 run and its breakdown: **record**
  `evidence/memory_system/v8/experiment_log.md` (entry of 2026-10-12) and
  `evidence/caching/report.md` section 4.6.
- The 3 to 5% waiting time, the four-second pass and the 5.4-second median: **record**
  `frontend/docs/stage_fit/README.md`.

**Reading**

- OpenAI, "Latency optimization": <https://developers.openai.com/api/docs/guides/latency-optimization>
  (read 2026-12-01). Seven principles: process tokens faster, generate fewer tokens, use fewer
  input tokens, make fewer requests, parallelize, make your users wait less, don't default to an
  LLM. What to take from it: a long prompt mainly delays the first token, and the amount written
  mainly decides how long the full answer takes. This is the provider guidance the write-up page
  linked next to the lever tables.
- The write-up page these tables came from: `writeup/6_cost_and_latency/cost_and_latency_codex.md`.
