# Observability: what a game leaves behind

*As of server image `3c2430d7`, on which no game has yet been played. Source reviewed through `3c2430d7`. Production counts come from one read-only database query and one trace-store check, both made two deployments earlier and dated in the record table at the end. Last reviewed 2026-11-20. The full detail is in [reference.md](reference.md).*

## Overview

The Werewolf engine runs games in which AI seats, and sometimes people, discuss, vote and act at night over several rounds. It runs in two settings: **batch experiments**, used to evaluate behaviour, and **hosted games**, streamed to browsers. To explain one suspicious decision, an investigator may need the game event, the inputs prepared for the AI seat, the model call, the saved engine state, and the code and settings in force at the time. No single record holds all of these.

**Current approach:** The design separates two jobs. *Tracing* shows how a run progressed: Langfuse records graph steps and model calls, and for hosted games PostgreSQL holds events, checkpoints, prompt captures and usage, while Sentry receives exceptions. *Repeatable evaluation* does not depend on traces: a batch run builds a self-contained evaluation case at each decision, saves it to a local file, and later evaluations read those files.

**Key boundary:** The two paths do not record the same things. A batch run keeps its evaluation cases on disk and stamps its results with a fingerprint of the code and settings. A hosted game keeps replayable events and checkpoints in PostgreSQL. The current image also saves there a fingerprint for each run, the game's evaluation cases, and a record of the turns its own model did not decide. No game has been played on that image, so none of the three has been seen on a real game. In the event log itself, a move made by a rescue model or chosen at random by the engine still looks the same as a move the intended model chose.

### At a glance

| Question | Records that answer it | Limit |
|---|---|---|
| What did an AI seat see and do? | Prompt capture, evaluation case, event log, trace | A capture holds the inputs to the prompt template, not the rendered text. The human seat's prompt and the memory lookup's query are not captured. |
| Which steps and model calls ran? | Langfuse spans | A trace can be missing or cut short. A cached turn leaves no span. |
| Can a past turn be tested under today's prompt? | Evaluation case, checkpoint or prompt capture | The situation is rebuilt; the original model call is not reproduced. |
| Which code and settings produced the result? | Batch fingerprint and experiment config; for hosted games, the run record on the game's row (4.6) | Hosted games played before the current image store no fingerprint, and their trace release read `unknown`; for them only the deploy log's dates remain. |
| What failed, and what did it cost? | Sentry, event log, usage ledger, price table | A failure the engine recovers from produces a log line and an entry on the game's row (4.4), not an error report or an event. |

## 1. The records and where they come from

A **trace** is Langfuse's record of one run: a tree of **spans**, each a step with its input, output and timing. A Langfuse **session** groups related traces. An **evaluation case** is one gradable unit, such as a seat's decision with everything the seat could see, in a form that can be read without the game. A **checkpoint** is the engine's saved state, which LangGraph uses to resume a game.

```mermaid
flowchart TD
    E["Game engine (LangGraph)"]
    E --> B["Batch runner"]
    E --> H["Hosted game session"]
    B --> F["Local files: game records,<br/>evaluation cases, config"]
    B --> T["Langfuse traces"]
    H --> P[("PostgreSQL: events, checkpoints,<br/>prompt captures, usage")]
    H --> T
    H --> S["Sentry: exceptions"]
    F --> V["Frozen evaluation sets"]
    P --> R["Replay and investigation"]
    T --> R
```

*A map of where records go, not a deployment diagram.*

| Record | Batch runs | Hosted games |
|---|---|---|
| Langfuse traces | One trace per game | One trace per run of the game's task, grouped in a session named by the game id |
| Evaluation cases | A local file per game; also attached to spans | Attached to spans, and saved compressed in PostgreSQL when the game completes |
| Prompt inputs and private reads | Held in memory for the leak checks; one capture runner saves them | Saved compressed when the game completes |
| Game history | A game record: roles, transcript, outcomes, metrics, errors | Ordered events in PostgreSQL, read by replay and by reconnecting browsers |
| Checkpoints | In memory | PostgreSQL, used for restart and for paused human turns |
| Build identity | Fingerprint and experiment config | A fingerprint per run on the game's row; for games before the current image, the deploy log's dates |
| Usage and cost | Per-call log and totals, in capture runs | Counts per model and hour on the game row; cost computed when read |
| Errors | Tracebacks in error records | Sentry, from server and browser |

## 2. One failure followed across the records

In a hosted game, an AI seat passed on its first chance to speak. Each record was read in turn.

1. **The event log** showed the pass and its reason:

   ```json
   {"day": 1, "seq": 32, "type": "pass_marker", "player": "player_9",
    "pass_reason": "generation_failed"}
   ```

   This is how the engine classified the turn. It does not show that a model call failed on this turn.
2. **The prompt capture** held opening prompt inputs for eight of the nine AI seats. The missing one was `player_9`.
3. **The usage ledger** counted 142 model calls in the game and no failures.

Taken separately the three disagree: a failed generation, no prompt prepared, and no failed call. The explanation was outside all three. Some AI turns are cached in memory so that a step repeated after a human answer does not call the models again. The cache key did not include the game, and a game played nine minutes earlier with the same lineup had stored a failed opening turn for that seat. The later game reused it, so it never built a prompt or called a model. The key now includes the game. [Orchestration report, decision 12](../gameplay/orchestration/report.md#decision-12)

**Finding:** the event describes the visible action, the capture shows which prompts were prepared, the ledger counts provider calls, and a trace shows the path taken if it was kept. The diagnosis came from comparing them.

**Not recorded:** a cache hit. The code that records a prompt and a model call sits inside the path that a cache hit skips, and nothing else records the hit.

## 3. The batch path: evaluation cases

### 3.1 Cases are built when the decision is made

At each gradable step the engine builds a case and passes it to one function, which stamps it with the trace and span ids, writes it into the span and appends the same representation to a per-game list. The batch runner saves that list as one file per game. Three kinds are captured: a seat's turn (its visible and private context, its decision, the lessons retrieved and the candidate pool before reranking), a day summary with the discussion it summarises, and the input for the offline job that extracts lessons after a game. One recorded ten-seat game produced 134 cases: 129 turns, four day summaries and one extraction input.

**Why not derive cases from the trace later?** Some values exist only at decision time, such as the wide candidate pool before reranking and the seat's context as assembled. Reading large traces afterwards also proved unreliable (3.2). The cost is that the case's fields are fixed when it is recorded: a field left out of the case and out of every other record cannot be recovered. [Reference, decision 2](reference.md#decision-2)

### 3.2 Local files are the primary source

Evaluation first read its cases from Langfuse, with no local copy. A builder of evaluation sets fetched every span of every trace, hundreds or thousands per game, and filtered them locally. On longer games the Langfuse server's query-cost guard refused the request with HTTP 422: in one five-game session, three traces were read and two were refused. This was an expensive way of reading, not a tracing failure.

Two changes followed. The batch runner began saving cases locally, and evaluation reads those files. The Langfuse reader was rewritten to list spans cheaply and fetch only the named span it needs; it remains for older runs. Afterwards all 20 games of the next batch built without a refusal. The local and Langfuse copies use one representation, so the same converters read either, and a test round-trips cases through all four converters.

The local copy was later tested by an accident of operations. The host's disk filled five times over four months, and once the trace store itself, at 43 GB, was the cause. Its data was deleted. Every evaluation record survived in the local files. [Reference, the 422 incident](reference.md#the-422-collapse-2026-06-11) · [decision 3](reference.md#decision-3)

### 3.3 Build identity travels with the result

Each batch result carries a **runtime fingerprint**: the source commit, a hash of the prompt files, the selected models and the settings its schema covers. Each turn case separately carries the identity of the lesson store it retrieved from, because a case is copied out of its trace and must still say what data it used. The motive was two 30-game memory batches that could not be compared: the village won 29 and 22, but the store version and its partitioning had both changed between them, and the records could not separate the two.

A fingerprint identifies the fields it covers. It omits the rescue model and per-model catalogue settings, and results stamped before a recent correction mislabel the provider and hash only 14 of 41 prompt files. [Fingerprinting report](fingerprinting/report.md)

## 4. The hosted path

### 4.1 Events and checkpoints

The server translates each engine step into typed events and appends them to PostgreSQL in sequence. Replay and reconnecting browsers read this log, and the game's winner and length are derived from it at the end. Checkpoints are saved per game and serve restart and paused human turns; evaluation tools also read an earlier checkpoint to recover the state just before a decision. The events table has no time column, so it gives order and not timing. [Serving and restart report](../production/serving_and_restart/report.md)

### 4.2 Prompt capture and the leak audit

Every AI seat decision records the named inputs to its prompt template and the private information the seat read. The lists belong to one game; an earlier shared list was never cleared between hosted games and let their prompts mix, and a test now runs two games at once to check the separation. When a hosted game completes, the server compresses the lists with the final-state fields the leak checks need and saves them in their own table.

A separate job is written to run the batch runner's nine leak checks over saved captures. It runs from a checkout on the host because the checks live with the tests, which the server image leaves out.

**Not established:** that hosted prompts are audited. At the database check, 11 games had captures and none had been audited; the job had not been installed. A game that does not complete has no capture, and a restart loses the part before it. [Agent boundaries report](../agent_boundaries/report.md) · [Reference, decision 10](reference.md#decision-10)

### 4.3 The usage ledger

A meter counts calls, tokens by category, failures and elapsed time per model and per hour, and the session writes the totals to the game's row as the engine produces output, at most every 30 seconds, and at the end. The cost is not stored. It is computed from a dated price table when a replay is read.

**Why store counts and not money?** Provider prices change by date and, for one provider, by hour. Stored counts can be repriced when the table is corrected. The costs: a model with no price row shows no cost, which happened to one group of archived games and now logs a warning; and a crash loses the counts since the last write. The ledger cannot say which turn a failure belonged to. [Reference, decision 11](reference.md#decision-11)

### 4.4 Error reports

A game task that dies, or a server request that fails, is reported to Sentry with the game id, the model, whether the player paid, and whether the game had ended. The browser reports rendering crashes with the game id and the number of the event on screen.

**Why not the SDK's defaults?** A request to create a game can carry a player's API key, and local variables in a stack frame can hold credentials. The defaults would also report provider refusals the game expects and recovers from. Collection of request bodies, headers, cookies, stack variables and model inputs is switched off, the provider integrations are disabled, and a scrubber removes named secret fields at any depth. Tests cover the scrubbing and the tags. [Keys and input report](../production/keys_and_input/report.md) · [Reference, decision 12](reference.md#decision-12)

Problems the engine handles are not reported as errors:

| Situation | What the game does | What is recorded |
|---|---|---|
| The game task crashes | The game ends | A Sentry report |
| A provider rejects a player's key | The browser asks for another key | Nothing in Sentry: the player can correct it |
| The primary model stalls and the rescue model answers | The turn continues | A log line with the game's id, and an entry in the game's record of turns (below) |
| The engine supplies a random legal target | The move is played | The move in the events, with no marker; a log line, and an entry in the game's record of turns |

So a valid move in the event log does not show that the intended model made it. The game's row does.

**The game's row records the turns its own model did not decide.** The turn code notes a turn at the point it leaves the ordinary path, in a record kept for the game, and the session saves that record on the game's row on the same schedule as the usage counts.

| Recorded | What it holds |
|---|---|
| Rescued turns | The rescue model decided the turn, after a stall or failure of the game's model or while that model was being skipped |
| Failed passes | A discussion turn recorded as a pass because every attempt failed |
| Random defaults | A vote or night action the engine chose among the legal targets |
| No-action defaults | A night role given its no-action choice by the engine |
| Cached steps | Engine steps replayed from the turn cache, which build no prompt and call no model |

Each of the first four is a count and a list of the turns (seat, day, kind of turn). The event itself carries no marker, so a viewer of a replay cannot see which move was a default. The engine's log lines also carry the game's id, so a rescue line can be tied to its game. [Reference: the alternatives set aside](reference.md#alternatives-2026-11-20)

### 4.5 Traces: one per run of the game's task

Hosted games are traced. Each run of the game's task starts an ordinary trace, and all of a game's traces share a session named by the game id. A game resumed after a restart therefore has several traces to read. Two earlier designs tried to keep one trace per game and failed. [Reference, decision 9](reference.md#decision-9)

The hosted session builds the same evaluation cases as a batch run and attaches them to spans. Games played before the current image have their cases only in Langfuse.

**A completed hosted game saves its cases.** The purpose is a periodic check of hosted play that does not depend on the trace store. The list is written once, when the game completes, as compressed JSON lines in its own table, `game_eval_cases`, one row per game, in the form a batch run writes to its case files. A command exports stored games into the batch file layout, so the evaluation code's existing reader works on hosted games unchanged.

| Question | Answer | Evidence |
|---|---|---|
| How large is a game's row? | About 0.4 MB compressed, from 3.4 MB of text (median; largest 0.7 MB) | Measured on the case files of 24 ten-seat batch games |
| What stops the table growing? | The server's sweeper deletes rows older than a shelf life, set to 183 days | Configuration; a test on a real database |
| What is not saved? | A game that does not complete saves nothing. A game resumed after a restart saves only the cases built since, and its row is marked partial | The same limits as the prompt capture |

### 4.6 Which build served a game

A hosted game's row stores its model, whether the player paid, the memory switch, the seats and the human players. Games played before the current image have no fingerprint, and the release on their traces reads `unknown`. For them the build is found from the deploy log, which gives dates and not times, so a game played on a deploy day is ambiguous. [Reference, decision 8](reference.md#decision-8)

**Each run is recorded.** Each run of a hosted game's task adds an entry to the game's row with the trace id, the start time, whether it follows a restart, and the runtime fingerprint. The fingerprint is the one a command-line game stamps, with the model this game was started on, its rescue model, and the commit the image was built from; it also rides on every span of the trace. A game resumed by a new build therefore shows both builds. Each event row also records when it was written.

**Not established:** that a new hosted trace carries the commit, or that a real game's row carries its run record. No game has been played on the current image; a check inside the image before the swap read the release as `3c2430d7`.

## 5. Rebuilding a past turn

A turn that went wrong weeks ago can be tested under today's prompt. The situation is rebuilt from a batch turn case, from a hosted checkpoint just before the turn, or from a prompt capture matched against the final transcript, and the engine's current builders render the current template. On one set of test turns the rebuild reproduced all 41 captured seat blocks exactly.

This is reconstruction, not a replay of the original call: the rendered prompt of the time is not archived, the provider's behaviour may differ, and the rest of the game is held fixed. The shared ten-seat bench rebuilds discussion and vote turns, not night turns. [Turn-replay report](../evaluation/evaluation_scopes/turn/report.md)

## 6. What was checked, and what is open

| Evidence | What it establishes | What it does not establish |
|---|---|---|
| Unit tests of the case list, the converters and the local reader | Local and Langfuse copies of a case read the same | That a hosted trace was received and kept |
| A test running two games at once | Prompt captures do not mix between games | — |
| Tests of the capture round trip and of planted leaks | The audit job detects a planted leak in a saved capture | That any real hosted capture has been audited |
| Tests of the usage meter | Counting, failed calls, resume, pricing rules | The loss window in a crash; how an SDK's internal retry is counted |
| Tests of the trace structure and the error scrubber, with a fake client | One named root per run, one session per game; named keys removed | That every error payload is free of sensitive text |
| One database query | 68 hosted games, 51 completed; 11 with captures, 37 with usage, 49 with checkpoint threads | Anything about the current deployment |
| One trace-store check | Hosted games are traced; their release read `unknown` | The contents of the spans; the release after the fix |

Most of these tests were written by coding agents and have not been reviewed one by one.

| Gap | Consequence |
|---|---|
| No game has been played on the current image | The run record, the record of rescued and defaulted turns, the saved cases, the cache count and the logged send time are covered by tests and have not been seen on a real game |
| The trace store has no size limit and no automatic deletion | It holds 16 GB, 15 GB of it raw copies of received spans in its object store, and it has filled the disk before. Nothing is built; the options are in the improvements list |
| Capture saved only at completion | No capture for a dropped game; a restart loses the earlier part |
| A rescued or defaulted move carries no marker on its event | The game's row records the turn (4.4); a viewer of a replay cannot see which move was a default |
| Span names can repeat within a day | The trace id on the run record and the written-at time on each event row narrow a turn to one run and one time, not to one span |
| No watchdog for a game that stops without failing | A hung game goes unnoticed |
| The leak audit job was not installed at the last check | Saved captures exist and none has a verdict |

Three mattered most, by my judgment and not by measurement: the missing build identity on hosted games, for reproducing a result; the missing durable copy of hosted cases, for evaluating hosted play; and the missing rescue record, for judging how well the AI seats play. All three are built and deployed, and apply to games played from the current image on. [Reference, full list of gaps](reference.md#what-is-not-recorded-and-what-is-not-read)

## 7. Decisions, incidents and code in the reference

The sections above cover five decisions in full. The reference holds all thirteen:

| Decision | Covered here | Reference |
|---|---|---|
| Self-hosted Langfuse over LangSmith and Arize Phoenix: no per-trace charge, data on the project's host, named spans that hold cases. A judgment of fit, not a benchmark; the cost is running and storing it | This row | [1](reference.md#decision-1) |
| Cases built at decision time | 3.1 | [2](reference.md#decision-2) |
| Local files primary, tracer secondary | 3.2 | [3](reference.md#decision-3) |
| One case representation; span names in one module; per-game accumulators | 3.2, 4.2 | [4](reference.md#decision-4), [5](reference.md#decision-5), [6](reference.md#decision-6) |
| Code identity in the fingerprint, data identity on the case; release joined to fingerprint by commit | 3.3 | [7](reference.md#decision-7), [8](reference.md#decision-8) |
| One trace per task run | 4.5 | [9](reference.md#decision-9) |
| Captures saved at completion and audited offline | 4.2 | [10](reference.md#decision-10) |
| Usage as counts, cost on read | 4.3 | [11](reference.md#decision-11) |
| Error reports with collection limits | 4.4 | [12](reference.md#decision-12) |
| Superseded designs | — | [13](reference.md#decision-13) |

The reference also holds the [five incidents](reference.md#incidents) in full, an example of each record as actual data, the [checks](reference.md#how-it-was-checked) and the [code index](reference.md#code-and-data).

## 8. Incident and deployment record

| Date | Observation or change |
|---|---|
| 2026-06 | Self-hosted Langfuse chosen. Evaluation reads cases from Langfuse. |
| 2026-06-11 | HTTP 422 on full-trace reads. Cases saved locally; the reader lists then fetches; span names moved to one module. |
| 2026-07-09 | Traces cut short: the trace store's disk threshold was reached and spans were dropped without failing the game. |
| 2026-07-21 | Trace data, at 43 GB, deleted. Local evaluation files unaffected. |
| 2026-08-24 | A game that looked stalled was a human seat whose controls had not appeared; the empty trace showed only that no model was called. |
| 2026-09-09 to 2026-09-15 | Two failed designs for hosted traces (`0bf9efec`), then one trace per task run (`74a0baaa`). |
| 2026-10-04 | Usage ledger stores counts; cost computed on read. Missing-price warning added 2026-10-12 (`09ba025f`). |
| 2026-10-15 | Per-game prompt capture (`b2a1c347`); completed hosted games save a capture. |
| 2026-10-17 | Sentry with collection limits (`22bc79cf`); browser error reports (`ac7acec7`). Game `51226f24` shows the cross-game cache reuse. |
| 2026-10-23 | The leak audit job found not installed. |
| 2026-10-26 | Cache key includes the game (`fd07c0f8`). Database query: 68 hosted games. |
| 2026-11-16 | Trace-store check: 14 hosted traces, release `unknown`. Fixes committed: client built by a call (`9a22bfd6`), image passes its commit (`68845870`), fingerprint hashes the prompt folder and reads the provider from the game model (`26959b87`). |
| 2026-11-19 | Server image `087812dd` deployed with those fixes. No game played on it; no hosted trace read since. |
| 2026-11-20 | The trace send at a game's end measured with the store unreachable (2.7 to 14.8 s) and moved to a worker thread. A completed hosted game saves its evaluation cases to `game_eval_cases`, with a 183-day shelf life and an export command (migration `0016`). Trace store measured at 16 GB. Hosted games record each run with its fingerprint and trace id, the turns decided by a rescue or a default, and cached steps; events record when they were written (migration `0017`); log lines carry the game id; the health check tests the database. Committed as `0a1f18f6`, `4ce96946` and `3c2430d7`. |
| 2026-11-20 | Server image `3c2430d7` deployed with those changes (migrations `0016` and `0017`, after a database dump). The health route answers `database: ok`. No game played on it. |

Related: [reference and full record](reference.md) · [observability note](../_study/engineering_notes/08_llm_observability.md) · [fingerprinting report](fingerprinting/report.md) · [deploy log](../../frontend/docs/deploy_log.md)
