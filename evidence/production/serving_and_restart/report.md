# Serving the game engine and recovering after a restart

**System snapshot:** server image `087812dd`, deployed 2026-11-19. No game had yet been played
on this image when the report was reviewed on 2026-11-20. All deployment and test claims below
refer to that snapshot.

*Status update 2026-11-22: the server has run image `3c2430d7` since 2026-11-20. Its three changes are to what a hosted game records and are described in the [observability report](../../tracing/report.md); this report has not been re-reviewed against that image, and no game has been played on it either.*

## Purpose and scope

Werewolf is a hidden-role game in which players discuss suspects, vote, and take role-specific
actions. AI players can fill every seat, or a human can take one. The engine enforces turn
order, legal actions, and what each seat is allowed to know. It was originally built to run
complete games from the command line, without a live audience.

This report explains how that engine is hosted for live browser sessions, how its work is
scheduled, what is persisted, and how running games are recovered after the server process
restarts. It covers serving, concurrency, event persistence, and restart recovery, not the
complete game rules or the details of human-turn orchestration.

## 1. System overview

### 1.1 The architecture in one view

All active games run within one web-server process. Each started game has a `GameSession` in
memory and a game row in Postgres. The session runs the LangGraph engine in a background task,
translates engine output into events, and delivers those events to connected browsers.
LangGraph executes blocking engine steps on worker threads so the web server's event loop can
continue serving requests.

```mermaid
flowchart TB
    B[Browser: viewer or player]
    subgraph P[Single web-server process]
        S[GameSession per active game]
        G[LangGraph game engine]
        Q[In-memory event history and per-viewer queues]
        S --> G
        S --> Q
    end
    B <-->|Streamed events and player actions| S
    G -->|Blocking steps on worker threads| T[Thread pools]
    S -->|Append unsaved events| E[(Postgres: event rows)]
    G -->|Background checkpoint writes| C[(Postgres: checkpoints)]
```

*Conceptual diagram: event rows and checkpoints are separate durable records, not a single
atomic write. The thread pools execute engine work; they are not separate game-server
processes.*

| Component or record | Responsibility |
|---|---|
| `GameSession` | Owns one live game's task, in-memory event history, event delivery, and event persistence. |
| LangGraph engine | Advances game steps, pauses for human input, and resumes from saved execution state. |
| Event rows in Postgres | Preserve the event history used to reconstruct a session and replay a game. |
| LangGraph checkpoints in Postgres | Preserve execution state, including private role information and other state that is not part of the viewer-facing event log. |
| Per-game saver and lesson store | Handle checkpoint operations and, when memory is enabled, retrieval of lessons from earlier games. Instances are isolated by game, though database connection pools are shared. |

A game can be house-funded, with the project paying for model calls, or player-funded, with a
player supplying an API key. The distinction matters during recovery: player-provided keys
exist only in memory and are lost on restart.

### 1.2 Follow one AI speech

Consider an AI player speaking on day 1:

1. LangGraph reaches the step that requests the speech. The blocking model call runs on a
   worker thread while the server's event loop remains available to browsers.
2. The engine emits a chunk containing the response. `GameSession` passes it to a translator,
   which creates a speech event.
3. The session appends the event to its in-memory history and places it on each connected
   viewer's outgoing queue. Each browser stream filters events according to what that viewer
   may see.
4. Before reading the next engine chunk, the session attempts to write all events not yet
   committed to Postgres. A successful write makes them available for reconstruction after a
   restart.
5. Independently, LangGraph saves an execution checkpoint in the background.

The ordering matters: a browser may receive a speech before its event row is committed, and
the event row may be committed before the corresponding checkpoint. Event delivery, event
persistence, and checkpoint persistence are not one atomic operation. Sections 3 and 4 explain
the resulting recovery behavior.

### 1.3 What survives different interruptions?

| Interruption | Current behavior |
|---|---|
| A browser disconnects and reconnects | The browser requests events after its last received event. The live session replays eligible events from its in-memory history; the engine continues running. |
| One game's engine raises an error | That game records the error and ends; other games continue. |
| Server restarts during a house-funded game | Startup reconstructs the session from saved events and resumes the engine from its latest checkpoint. A pending human question can be shown again. |
| Server restarts during a player-funded game | The session is reconstructed, but the engine waits until a seat holder supplies an API key again. |
| Server restarts while a room is waiting for players | The waiting room is lost; only started games have a database row. |
| A game completes | Its game row is marked completed; the existing event rows serve as its replay. |

### 1.4 What is shared across games?

Games have separate sessions, engine-graph copies, checkpoint saver instances, and (when used)
lesson-store instances. Top-level engine work draws on a shared main pool of 64 worker
threads. Nested graphs can use their own thread pools. Saver and store instances use shared
database connection pools, which remain a possible source of contention. There is currently no
admission limit on concurrent games.

## 2. Execution and concurrency decisions

### 2.1 Why keep games in one server process?

The design considered a broker, such as Redis Streams, and separate game-worker processes that
would publish events for the web server to deliver. Both would introduce coordination between
producers and consumers in different processes.

At demo scale, the engine and browser-facing delivery code already run in the same process. A
per-game in-memory event history plus one outgoing queue per viewer provides the required
transport without a broker. This was an architectural judgment, not a measured comparison with
a broker-based design.

The trade-off is that there is no isolation between games at the process level: restarting
the server interrupts every running game, and anything held only in memory disappears.
[Transport design, §2](../../../frontend/docs/server_client_transport.md)

### 2.2 Why keep the engine synchronous but stream it asynchronously?

The original engine uses blocking calls. Three ways to host it were considered:

| Approach | Assessment |
|---|---|
| Dedicated thread per game, with custom handoff to the event loop | Rejected: LangGraph's asynchronous streaming API already places blocking steps on threads. Custom handoff code would duplicate that mechanism. |
| Rewrite engine steps as async code | Rejected: the estimate was about 89 functions to change and 23 blocking calls to replace. An async-only engine would also break its existing synchronous entry points used by the CLI, batch runs, evaluations, and tests. |
| Keep synchronous engine steps; consume `graph.astream()` from the server | Chosen: retain the existing engine interfaces while letting LangGraph schedule blocking work outside the web event loop. |

A partial async conversion was especially risky: one remaining blocking call on the event loop
could freeze other browser connections without raising an error.

Before adopting the asynchronous stream, a local test replaced model calls with sleeps. The
event loop remained responsive during a one-second sleeping step, and eight parallel
half-second steps completed in 0.51 seconds. This supported the execution model, not a
production throughput claim.

The accepted costs are thread-pool management and limited cancellation: an in-progress model
call running on a worker thread cannot simply be stopped mid-call.
[Server design notes, §5](../../../frontend/docs/server_design_notes.md)

### 2.3 A late wolf prompt exposed a nested-graph delay

In one hosted game, a human playing a wolf received the first night question roughly three
seconds late. A night step can make approximately ten model calls for one game. The main worker
pool was then at Python's default of eight threads on the four-processor host, so it was
increased to 64 that day. The record does not establish why 64 was chosen, and it does not
show that the original pool was saturated.

A follow-up investigation identified a more specific delay. Two wolf roles perform night
actions as parallel tasks inside a nested LangGraph graph. When a nested task pauses for human
input, LangGraph does not report the pause until the other parallel tasks in that step have
finished. The human's prompt therefore waited for another wolf's model call. By contrast, a
pause in the top-level graph was reported immediately.

The engine now emits the human turn notice before those parallel tasks execute, matching the
approach already used for voting and discussion. The thread pool might also have contributed,
but that contribution was not measured or established. The nested-step behavior was the
measured explanation for the delayed notice.
[Concurrency investigation, §3.1](../../_study/engineering_notes/02_concurrency_models.md)

### 2.4 Nested graphs need separate concurrency sizing

The day phase is also a nested graph. Each run receives its own thread pool, separate from the
main pool of 64, and its prior default was eight threads. With ten living seats, two speech
tasks waited for earlier ones to finish.

Replacing each model turn with a half-second sleep produced the following local result:

| Nested day-phase pool | Time for ten half-second tasks |
|---|---|
| 8 threads | 1.00 s |
| 10 threads | 0.51 s |

The nested pool is now sized to the number of seats (`4a3095cb`). This change is deployed in
image `087812dd`, but had not yet been exercised by a hosted game at review time.
[Measurement scripts](../../_study/engineering_notes/measurements/README.md)

### 2.5 Isolating checkpoint and lesson-store operations by game

An earlier design gave all games one checkpoint saver and one lesson store. Each object held a
lock throughout an operation, serializing requests across games. The lesson store also held
its lock while calling the embedding service.

Local tests substituted fixed delays for external dependencies:

| Contended operation | Earlier shared-object result | Comparison |
|---|---|---|
| Eight saves, each taking 0.2 s, across eight games | 1.61 s | Approximately the time of eight serial saves |
| Four lookups, each with a 1 s embedding call | 4.00 s | 1.00 s with the relevant lock removed |

These measurements show what happens when requests overlap. They do not establish how often
such overlap occurred on the hosted workload.

The current design creates a saver, lesson store, and copy of the compiled graph for each
game, while retaining shared database connection pools. A local comparison put graph copying
at 0.1 ms and about 4 KiB, versus 40 ms and about 72 KiB to construct a new graph. Inspection
of the library's code confirmed that the relevant locks belong to the saver/store instances
and that the connection pools can be shared.

The lesson lookup also obtains its embedding before taking the store lock, preventing seats
within one game from waiting on one another's embedding calls. Per-game instances remove the
earlier cross-game object-level lock contention, but do not remove contention for shared
database connections.

The change (`2c41646b`) is deployed. A regression test with two games deliberately delays the
first game's saves: it failed with the shared saver and passes with the isolated savers.
Concurrent hosted games had not yet exercised this design when reviewed.
[Concurrency investigation, §3.7](../../_study/engineering_notes/02_concurrency_models.md)

## 3. Persistence during normal operation

### 3.1 Why events and checkpoints are separate

Two records serve different recovery needs:

- **Event rows** describe the history presented to participants. They rebuild the session's
  in-memory log and support browser replay.
- **LangGraph checkpoints** preserve the engine's execution state, including hidden information
  such as roles, night targets, and remaining role abilities.

Full event sourcing was considered: the event log would become the authoritative engine state,
and recovery would reconstruct the game from events alone. It was rejected because LangGraph
already provides state recovery through checkpoints, and a single viewer-facing event log
would require secrets to be stored behind correct visibility filtering. Moreover, some internal
engine state is never emitted as viewer events, so the existing log is insufficient to resume
execution.

The trade-off is two durable records of the same game with independent write timing. They can
represent slightly different points in execution.
[Transport design, §4](../../../frontend/docs/server_client_transport.md)

### 3.2 How event writes work, and what they do not guarantee

After processing an engine chunk, `GameSession` attempts to persist the unsaved tail of its
in-memory event history. It tracks how far Postgres has committed:

- If earlier writes succeeded, only events from the latest uncommitted chunk are at risk.
- If a write fails, the game continues. The next attempt includes the previously unsaved events
  as well as new ones.
- If writes continue failing, the uncommitted tail grows. A process crash loses that entire
  tail, even if browsers already received it.

Events are queued for viewers before the database write is attempted; the original design
record does not explain why that order was chosen. Separately, LangGraph's default checkpoint
writes run in the background. Code inspection found a possible one-step gap in which persisted
events are ahead of the saved checkpoint. The available records contain no observed occurrence
of that gap in a hosted game.

The resulting guarantee is limited: successful event writes make those events durable, but the
system does not atomically commit the visible event history and engine state together.
[Session persistence implementation](../../../server/game/game_session.py) ·
[Server challenges, §8](../../../frontend/docs/server_encountered_challenges.md)

### 3.3 Completed games reuse the same event log

The first replay design copied a finished game's events into a separate replay record.
Completion then depended on two writes that could fail independently. The current design uses
the existing event rows for replay and marks the game row completed instead of copying history.

This removes the separate replay-copy step. The remaining cost is retention: old events and
checkpoints are not yet deleted by a cleanup policy.
[Server design notes, §8](../../../frontend/docs/server_design_notes.md)

## 4. Restart recovery and repeated work

### 4.1 How a started game is reconstructed

At server startup, recovery finds game rows marked running and processes each game:

1. Create a fresh session and load its persisted events. This rebuilds the in-memory history,
   the last event number, and the event identities used to detect duplicates.
2. Read the latest LangGraph checkpoint to determine where engine execution should continue,
   or which human question is still pending.
3. If execution is complete, finalize the game from its saved history. Otherwise, resume a
   house-funded game or leave a player-funded game waiting for an API key.
4. If one game's recovery fails, mark that game dropped with the reason and continue
   recovering other games.

Not everything returns. A submitted human answer that was not yet saved, the count of stalled
model calls, and the last seconds of usage accounting can be lost. A human seat's 120-second
turn timer also starts over.
[State and persistence notes, §§3.2, 3.5](../../_study/engineering_notes/03_state_persistence.md)

### 4.2 Player-funded games and waiting rooms have different recovery policies

**Player-funded games.** The server deliberately does not persist a player's API key, even
encrypted. It therefore cannot automatically restart model calls after a process restart. The
implementation evolved from dropping these games, to a proposed creator-only rekey flow (not
built), to the current behavior: any seat holder may supply the key again and allow the
recovered game to continue. This preserves the promise that the key is not stored.
[Server design notes, §13](../../../frontend/docs/server_design_notes.md)

**Waiting rooms.** Earlier versions recreated waiting rooms at startup. That was removed
because a recreated room can hold seats for people who have left, whereas recreating a room is
cheap. A running game, in contrast, may represent hours of play and paid model calls. The
accepted consequence is that a restart or release discards rooms that have not yet started a
game. [Server design notes, §12](../../../frontend/docs/server_design_notes.md)

### 4.3 When the event log is ahead of the checkpoint

Suppose a day-1 AI speech was committed to Postgres, but the checkpoint was saved before that
speech. Recovery loads the existing speech into the session's event history, then resumes the
engine from the earlier checkpoint. The engine may execute that AI turn again and generate
different words.

To prevent a duplicate from appearing to viewers, the translator recognizes the speech by day
and position in that day's conversation. The recovered session knows that position is occupied
and suppresses the newly emitted speech event.

That protects the visible history from a duplicate if the original speech was persisted. It
does not ensure that the engine's continued internal execution agrees with the original
speech: viewers may retain the first line while the engine advances using a newly generated
line. If the first speech reached only a browser and was never saved, recovery has no recorded
speech at that position to preserve. This divergence was identified through code inspection
and has not been reproduced.

Other event types require distinct identities:

| Event | Identity used to recognize a repeated event |
|---|---|
| Speech | Day and position within that day's conversation |
| Wolf night message | Day, round, and wolf |
| Private read by a seat | Seat, day, round, and phase |

A universal identity based only on content or day and player would suppress legitimate
repeated actions. An event sequence number is insufficient because a repeated emission could be
assigned a new number.
[Event delivery and idempotency, §3.2](../../_study/engineering_notes/04_delivery_and_idempotency.md)

### 4.4 Recovery can repeat paid model work

Suppressing duplicate events is not the same as preventing duplicate model calls.

When a human responds to a paused step, LangGraph can restart that step from its beginning,
including work by AI seats. An in-memory cache of completed AI turns avoids reissuing those
calls during ordinary human-turn resumption. However, the cache is lost when the process
restarts.

The amount of repeated work depends on graph structure. In a small stand-in graph using an
in-memory checkpoint saver, a top-level parallel step repeated only unfinished tasks, whereas a
nested parallel step repeated every task. The effect has not been measured against the real
server. Restart recovery can therefore cause additional model charges; the report does not
establish their typical size.
[State and persistence notes, §3.6](../../_study/engineering_notes/03_state_persistence.md)

## 5. Verification, operations, and remaining risks

### 5.1 What is demonstrated, and what remains unverified?

| Area | Evidence available | Boundary of the evidence |
|---|---|---|
| Recover a game paused for human input | Manual process-kill test against Postgres; automated integration test against real Postgres | Does not cover a crash during an event or checkpoint write |
| Keep event numbering continuous through tested recovery | Automated integration test completes a recovered game without duplicate or missing stored sequence numbers | Recovery test stops at a human pause |
| Eliminate cross-game saver lock contention | Local timing tests and a two-game regression test | Concurrent hosted games have not yet exercised the change |
| Increase nested day-phase parallelism | Local sleep-based timing comparison | Not yet exercised in a hosted game on the current image |
| Understand event/checkpoint disagreement | Library/code inspection and stand-in recovery experiments | The possible divergent-speech case has not been reproduced in a hosted game |
| Establish a safe concurrent-game limit | No relevant load test or memory-per-game measurement | Capacity is unknown |

### 5.2 Restart tests

The original manual test used a solo game backed by real Postgres. The server process was
killed while waiting for the human seat at event 56. A new process restored the pending
question, accepted the human turn, and continued to event 77.

The automated integration test (`1f263a3d`) runs a real game with scripted models and real
Postgres. It shuts down the server's objects while waiting for human input, recreates them
against the same database, checks the restored question, finishes the game, and verifies a
continuous stored event sequence with no duplicates. This is a controlled
shutdown/reconstruction at a human pause, not a simulated process kill mid-write. Earlier tests
also exercised recovery logic using database stand-ins.

No record establishes that a live website game has been recovered after a restart since the
earlier manual test. This is consistent with the release procedure, which avoids swapping the
server while a game is running.
[Restart integration test](../../../tests/server/integration/test_restart.py) ·
[Build plan, "Session durability"](../../../frontend/docs/build_plan.md)

### 5.3 Deployment currently avoids active games

Releases follow a manual runbook:

1. Confirm that automated tests passed for the target commit.
2. Build an image from a clean copy of that commit and retain the current image for rollback.
3. Apply any required database migration first.
4. Swap images only when there is no waiting room and no game in progress.

This avoids discarding waiting rooms, suspending player-funded games for a new API key, and
repeating work in house-funded games. It is feasible because traffic is low. Nothing
automatically enforces the runbook, including the test-status check.
[Operations notes, §3.1](../../_study/engineering_notes/14_operations.md)

### 5.4 Capacity is still an open question

There is no concurrent-game admission limit and no memory limit on the server container. No
load test has established safe capacity, and memory consumption per game has not been
measured. If demand exceeds available resources, a saturated worker pool can queue additional
work without an error or timeout, while shared database connection pools may also delay
operations.

A defensible capacity limit requires measurement; selecting one now would be a guess. The
missing limit was not an explicit architectural choice; it simply has not been implemented.
[Capacity notes](../../_study/engineering_notes/working/u15_seed_notes.md)

## 6. Code map

Paths are relative to the repository root at commit `087812dd`.

| Responsibility | Implementation |
|---|---|
| Application startup/shutdown and shared 64-thread pool | `server/app.py::lifespan` |
| Game lifecycle: start, run, end, suspend | `server/game/game_session.py::GameSession` (`start`, `_run`, `_end`, `suspend`) |
| Consume engine stream and handle chunks | `GameSession._drive_graph` (`graph.astream()`), `GameSession._on_chunk` |
| Translate chunks into viewer events | `server/game/translate.py::Translator` |
| Persist unsaved event history | `GameSession._persist_tail` → `server/storage/game_repository.py::GameRepository.record_events` |
| Checkpoint infrastructure and compiled graph | `server/graph_runtime.py::GraphRuntime.startup` |
| Per-game saver, store, and graph copy | `GraphRuntime.graph_for_game`; `Agents/memory/persistence/postgres.py::LessonStore` |
| Startup recovery | `server/housekeeping/recovery.py::recover_registry` → `server/game/live_game_registry.py::LiveGameRegistry.revive` |
| Reload event history and resume engine | `GameSession.reload_history`, `GameSession.resume_game` |
| Restore identities and suppress duplicate events | `Translator.hydrate`, `server/game/translate.py::_first_time` |
| Detect gaps in the stored event sequence | `server/storage/game_repository.py::event_log_shortfall` |
| Size nested-graph thread pools | `Agents/config/langgraph.py::subgraph_max_concurrency` |
| Resupply player API key after restart | `server/routes/games.py::fund_game`, `LiveGameRegistry.resume_with_key` |

## 7. Decision and deployment history

| Date | Change or evidence |
|---|---|
| 2026-07-28 | Transport design rejects a broker and full event sourcing for this implementation. |
| 2026-08-08 | Three engine-hosting approaches compared; engine moved to LangGraph's asynchronous stream. |
| 2026-08-20 | Per-chunk event saves and startup recovery built (`da5b79ed`, `5d63349a`); manual kill-and-restart test recorded. |
| 2026-08-22 | Completed-game replay changed to reuse existing event rows. |
| 2026-09-12 | Waiting-room recovery removed; rekeying allowed for any seat holder; event/checkpoint timing gap identified and event-specific duplicate identities retained. |
| 2026-10-17 | Late wolf prompt observed in game `51226f24`; main pool increased from 8 to 64 (`3b9a7326`); nested prompt-delay behavior investigated and fixed (`2814776d`). |
| 2026-11-12 | Local tests of shared locks, replay after restart, and nested phase concurrency; nested pool change committed (`4a3095cb`). |
| 2026-11-18 | Automated real-Postgres recovery test committed (`1f263a3d`); per-game saver and store isolation committed (`2c41646b`). |
| 2026-11-19 | Image `087812dd` deployed with all changes above. No game had yet been played on the image. |

The [deployment log](../../../frontend/docs/deploy_log.md) records releases. The
[report plan](report_plan.md) indexes decision evidence, alternatives, deployment state, and
unresolved questions. Human-turn pause and resumption semantics are covered separately in
[Durable execution and the human turn](../../_study/engineering_notes/05_durable_execution_and_human_in_the_loop.md).
