# Plan: report A, "Serving the engine and surviving a restart"

*Written 2026-11-18 from the notes and records listed below. Awaiting the owner's review. Nothing
here is page copy. The format is the one in [../README.md](../README.md), "The format of a plan
file".*

The report would describe the server as deployed on 2026-10-26 (server image `2ecec0cc`), and say
separately what has been committed since and not deployed.

Sources read: the notes [U0](../../_study/engineering_notes/00_system_architecture.md),
[U2](../../_study/engineering_notes/02_concurrency_models.md),
[U3](../../_study/engineering_notes/03_state_persistence.md),
[U4](../../_study/engineering_notes/04_delivery_and_idempotency.md) (its dota2pred section 3.6 left
out), [U14](../../_study/engineering_notes/14_operations.md) sections 3.1, 3.2 and Part 4,
[the U15 seed notes](../../_study/engineering_notes/working/u15_seed_notes.md) and
[improvements.md](../../_study/engineering_notes/improvements.md); the records
[server_design_notes.md](../../../frontend/docs/server_design_notes.md),
[server_client_transport.md](../../../frontend/docs/server_client_transport.md),
[server_encountered_challenges.md](../../../frontend/docs/server_encountered_challenges.md),
[deploy_log.md](../../../frontend/docs/deploy_log.md),
[agentic_ai_encountered_issues.md](../../../docs/agentic_ai_encountered_issues.md) and
[the measurement scripts](../../_study/engineering_notes/measurements/README.md); the commit
messages of `da5b79ed`, `5d63349a`, `3b9a7326`, `2814776d` and `4a3095cb`; and the comments in
`server/app.py::lifespan`, `server/game/game_session.py::_drive_graph`,
`server/game/live_game_registry.py::shutdown` and `docker-compose.yml`.

---

# Part 1: the gathered material

## 1.1 The requirements

Each requirement below is stated in a source. The decisions in 1.2 serve them.

- **R1. One game must not freeze another game's pages or streams.** A model call blocks for
  seconds, and the web server answers every viewer from one event loop
  ([server_design_notes.md §5](../../../frontend/docs/server_design_notes.md), "The problem").
- **R2. An error in one game must stay in that game.** The game records the error and ends; other
  games carry on ([U2 §3.8](../../_study/engineering_notes/02_concurrency_models.md)).
- **R3. A running game must survive a restart of the server process.** A crash gives no notice,
  so the game is saved as it runs, not at the moment of the crash
  ([server_design_notes.md §5c](../../../frontend/docs/server_design_notes.md), mode 3).
- **R4. A viewer who reconnects must be shown everything they were entitled to, and nothing
  twice.** ([U3 §3.8](../../_study/engineering_notes/03_state_persistence.md), "What a restart
  keeps".)
- **R5. A player's own key must never be stored.** So a game paid for with that key cannot simply
  resume after a restart ([server_design_notes.md §6, §13](../../../frontend/docs/server_design_notes.md)).
- **R6. A release must not interrupt a game in progress.** This is met by when a release is done,
  not by the server ([U14 §3.1](../../_study/engineering_notes/14_operations.md), step 5).

Capacity is not a requirement in any source. No source states how many games the server must
carry at once (U15 seed notes, "The claim this supports").

## 1.2 The decisions

Fifteen decisions, grouped as the report would group them.

### Hosting the engine

#### D1. The game engine runs inside the web-server process

| Field | Content |
|---|---|
| Decision | One server process holds every game. Each running game is one `GameSession` with one asyncio task that drives the engine and sends its output to the viewers. There is no queue and no separate worker process. |
| Chosen over | **Considered at the time.** A message broker such as Redis Streams between the game and the viewers (transport record, ruled 2026-07-28). Game workers that publish events into a broker, with the web tier fanning them out (design notes §5b, 2026-08-12), recorded as a later step "neither needed at demo scale". |
| Reason | "A broker earns its complexity when producers and consumers live in different processes." Here the game loop and the viewers' streams share one event loop, so a list per game and a queue per viewer do the same job (transport §2). At demo scale neither durability nor distribution across processes was needed yet (§5b). |
| Cost | A restart stops every running game at once, and games share the machine with web requests (U0 §3.1). Everything that lives in the process's memory is lost on a restart (U3 §3.2). The guards against a double start or a double answer hold only inside one process (U2 Part 4). |
| Rests on | Judgment. |
| Origin | 2026-07-28, [server_client_transport.md §2](../../../frontend/docs/server_client_transport.md), "Why no message broker". Restated 2026-08-12, [server_design_notes.md §5b](../../../frontend/docs/server_design_notes.md). |
| Stage | Deployed since the first deploy, 2026-08-21. The `EventBus` class that §2 planned as "insurance" was never built (dated note in §2). |
| Where it is written | [U0 Part 2, §3.1, Part 4](../../_study/engineering_notes/00_system_architecture.md); [U2 Part 2](../../_study/engineering_notes/02_concurrency_models.md), first table; [server_client_transport.md §2](../../../frontend/docs/server_client_transport.md); [server_design_notes.md §5b](../../../frontend/docs/server_design_notes.md) |

#### D2. The blocking engine runs under LangGraph's async stream, and LangGraph puts its steps on threads

| Field | Content |
|---|---|
| Decision | The engine stays ordinary blocking code, so one engine serves batch runs, the command line, the tests and the server. The game's task reads the graph's `astream()`. LangGraph runs each blocking step on the event loop's default thread pool. |
| Chosen over | **Considered at the time** (2026-08-08). (a) A dedicated thread per game running the blocking `stream()`, bridged to the loop by hand with `call_soon_threadsafe`. (c) Rewriting the engine as async code, every step `async def`. |
| Reason | Against (a): "The framework already owns the threads either way, so (a)'s explicitness duplicates machinery LangGraph provides", and (b) gives one idiom with no cross-thread bugs in application code and task cancellability. Against (c): the rewrite would touch about 89 functions and 23 `.invoke` call sites, and a graph with async steps can no longer be run by the blocking calls that the command line, `run_batch`, the eval runners and the tests use. A partial rewrite is worse than none: one blocking call left behind freezes the loop with no error. (c) was also called "an engine-wide rewrite for zero user-visible change". |
| Cost | The boundary between blocking and async code is implicit, inside LangGraph's executor (the "named trade-off accepted"). A model call cannot be cancelled: a thread runs its step to the end. Thread pools have to be sized (D3, D4), and shared objects need thread locks (six in the engine, U2 §3.6). |
| Rests on | Judgment, with a measurement that closed the risk before the switch: a check with no model calls re-verified four stream behaviours on `astream`, and a `time.sleep(1)` step left the loop running. 8 parallel 0.5 s steps finished in 0.51 s on both APIs. Migration the same day, 851 tests passing. |
| Origin | 2026-08-08, [server_design_notes.md §5](../../../frontend/docs/server_design_notes.md). |
| Stage | Deployed. Reconsidered on 2026-11-12 and not decided: the U15 seed notes say the first reason has weakened and the second is a contained change; improvements row 14 lists the async rewrite as "Large". |
| Where it is written | [U2 §3.3](../../_study/engineering_notes/02_concurrency_models.md) "Why threads, and not async code", Appendix B "The three options weighed, on 2026-08-08"; [server_design_notes.md §5](../../../frontend/docs/server_design_notes.md); [U15 seed notes](../../_study/engineering_notes/working/u15_seed_notes.md), "An async engine, reconsidered" |

#### D3. The main thread pool is 64 threads

| Field | Content |
|---|---|
| Decision | At start-up the server sets the event loop's default thread pool to 64 threads. Every game's top-level steps and the routes' small blocking jobs share it. Before this it was Python's default, 8 on the 4-processor host. |
| Chosen over | Python's default of 8, which nobody had chosen. No other size or remedy is recorded as weighed on the day. **Listed in the note:** sizing from a load test (U2 Part 2), and deriving the size from a cap on running games (U15 seed notes). |
| Reason | Commit `3b9a7326`: "A night step is ~10 model-bound nodes per game on a 4-CPU host's 8-thread default executor; the checkpointer's thread work queued behind them, and a human wolf's first prompt of the night surfaced ~3 s late (game 51226f24). Mostly network waits, so the threads are cheap." Why 64 and not another number is not recorded. |
| Cost | Nobody knows where the new limit is (U2 Part 2). No record shows the pool was ever full: the size was worked out from ten calls against eight threads. A full pool queues work with no error and no time limit (U2 §3.4). A night step in seven games at once would ask for 63 of the 64 threads; that is arithmetic, not a measurement. |
| Rests on | Incident, one. The pool is "a likely contributor, not an established cause": the same day's commit `2814776d` measured the real cause (a prompt inside the pack's nested step surfaced only when the step ended), and the pool accounts for about 3 seconds at most (U2 §3.1). |
| Origin | 2026-10-17, commit `3b9a7326`; the comment in `server/app.py::lifespan`; deploy log 2026-10-17 at `ac7acec7`. |
| Stage | Deployed 2026-10-17. |
| Where it is written | [U2 §3.1, §3.4, §3.7 gap 2](../../_study/engineering_notes/02_concurrency_models.md); [deploy_log.md 2026-10-17](../../../frontend/docs/deploy_log.md); [content_plan.md §6](../../../writeup/7_running_in_production/content_plan.md) claim 11 |

#### D4. The thread pool inside the day phase and the pack phase has one thread per seat

| Field | Content |
|---|---|
| Decision | The day phase and the wolf pack's phase are graphs run by a blocking call from inside one step. LangGraph builds a thread pool for each such run. Its size, `max_concurrency`, is now set to the number of seats, never below Python's default, so ten seats start together. |
| Chosen over | Python's default of 8, which "nobody chose" (U2 §3.7 gap 5). **Considered at the time** (2026-11-12, measured): setting the value on the main graph instead, rejected because there it limits the whole step (on a test graph a value of 3 made nine parallel parts take 1.5 s instead of 0.5 s). |
| Reason | With ten seats alive, two waited for the first speakers to finish, which added one model call's time to a round. The extra threads are not taken from the main pool of 64. |
| Cost | Every call inside a seat's turn inherits an upper limit of 10 on its own parallel work. Not checked: the pack phase's timing, a batch run's night step (improvements row 17), and the live server under real model calls. |
| Rests on | Measurement: the real day phase with each model turn replaced by a 0.5 s sleep took 1.00 s on 8 threads before, 0.51 s on 10 threads after (`measurements/u2_real_day.py`, local). |
| Origin | 2026-11-12, commit `4a3095cb` ("perf(graph): size a phase's thread pool to the game's seats"). |
| Stage | Committed, not deployed: the last server deploy is 2026-10-26. (Sources disagree; see hole 13.) |
| Where it is written | [U2 §3.3, §3.7 gap 5](../../_study/engineering_notes/02_concurrency_models.md); [improvements.md](../../_study/engineering_notes/improvements.md) Done table |

#### D5. One checkpoint saver and one lesson store are shared by every game; a per-game saver and store are chosen and not built

| Field | Content |
|---|---|
| Decision | As built, one `AsyncPostgresSaver` and one Postgres lesson store are created at start-up and serve every game, each with a pool of four connections. Each holds a lock of its own for a whole operation, so the four connections work as one; the store's lock is held across the call to the embedding service. Chosen on 2026-11-12: a saver and a store per game, all sharing the two existing pools, carried by a per-game copy of the compiled graph; and for the store, the embedding fetched before the lock is taken. |
| Chosen over | The original setup is described as "the ordinary way to set up both libraries"; no record shows it was weighed. For the fix, **considered at the time** (2026-11-12, U2 §3.7 gap 1.2): compiling a graph per game (40 ms and about 72 KiB each, "400 times the copy for the same result"), and handing each run its own saver through an internal LangGraph setting (rests on a setting the library does not document). For the store: limiting how many lookups may wait (stops a pile-up, makes nothing faster). |
| Reason | For the fix: the lock belongs to the object, not to the connection pool, so one object per game removes the queue between games with no new connections. A copy of the graph costs 0.1 ms and about 4 KiB per game. A store per game alone is not enough, because the ten seats of one game look up lessons in the same step. For the original sharing: not recorded. |
| Cost | Today: saving a checkpoint and looking up lessons each run one at a time across every game. With one game this costs little; with several it is the real limit, "well below 64 threads" (U2 §3.7 gap 1). The fix: every place that reads a game's state must use that game's copy of the graph; `_turn_payload` reads the graph's saver directly and would change. |
| Rests on | Measurement, local, with the database and the embedder replaced by fixed delays: eight 0.2 s saves for eight games took 1.61 s; four lookups with a 1 s embedder took 4.00 s, and 1.00 s with the lock removed (`measurements/u2_saver_lock.py`, `u2_store_lock_overlap.py`). That the locks are per object and the pools can be shared is read in the library code, not run. Found by measuring, not by an incident. |
| Origin | The shared saver: 2026-08-20 (commit `da5b79ed`). The shared Postgres store: 2026-10-14 (deploy log, the store swap after the outage). The fix: chosen 2026-11-12 (improvements rows 4 and 5). |
| Stage | Shared saver and store: deployed. Fix: chosen, not built. |
| Where it is written | [U2 §3.5, §3.7 gap 1](../../_study/engineering_notes/02_concurrency_models.md); [U3 §3.7, Appendix B "The saver"](../../_study/engineering_notes/03_state_persistence.md); [improvements.md](../../_study/engineering_notes/improvements.md) rows 4, 5 and "The two library locks" |

### What is saved and when

#### D6. The checkpoint is the engine's authority; the event log is what viewers see, not the engine's source

| Field | Content |
|---|---|
| Decision | A game writes three records to Postgres: LangGraph checkpoints (the engine's whole state, kept as a chain), the `events` table (an append-only log of what was sent, each event tagged with its audience), and the game's row (identity, status, seats). The engine resumes from the checkpoint. The events rebuild the server's own view of a game, the browser's state and a finished game's replay. The engine is never fed the log. |
| Chosen over | **Considered at the time** (2026-07-28): "pure" event sourcing, where the log is the engine's memory and a game could restart from events alone. |
| Reason | Three, in the transport record: it would re-implement what LangGraph's checkpoints already do; the main benefit of event sourcing, rebuilding state from the log, is already given by checkpoints; and it would put every secret (roles, night targets, scheduler internals) into the one log that the server reads to feed clients, "protected only by filtering code being correct forever". U3 §3.3 adds that some engine state is never shown (uses left, a streak counter, the exact input of a paused human turn), so the log cannot restart the engine. |
| Cost | Two durable records of one game that can disagree (D8, D12). Checkpoint storage grows faster than the number of steps; the record estimates "a few MB per game", not measured, and the deletion rule planned for finished games was never built (U3 §3.8 gap 4). |
| Rests on | Judgment. |
| Origin | 2026-07-28, [server_client_transport.md §4](../../../frontend/docs/server_client_transport.md), "Why pure event sourcing was dropped". |
| Stage | Deployed. |
| Where it is written | [U3 §3.1, §3.3, Part 2](../../_study/engineering_notes/03_state_persistence.md); [U0 §3.2](../../_study/engineering_notes/00_system_architecture.md); [server_client_transport.md §4](../../../frontend/docs/server_client_transport.md) |

#### D7. A finished game's replay is its rows in the events table; nothing is copied

| Field | Content |
|---|---|
| Decision | `GameRow.game_id` is the one game identity, with status `waiting`, `running`, `completed` or `dropped`. `EventRow(game_id, seq)` is its child. The live log becomes the permanent replay without a copy; completion is one update of the parent row. |
| Chosen over | **Considered at the time**: the first durability cut (built 2026-08-20), a `sessions` table plus a `replays.events` blob copied at a clean finish. |
| Reason | Completion meant coordinating two lifecycle rows and two copies of the same record. An archive write could succeed while the session update failed, or the other way round. |
| Cost | Retention was "deliberately not automatic yet": nothing deletes a finished game's events or checkpoints (U3 §3.8 gap 4; improvements row 12). |
| Rests on | Judgment. The migration was exercised against an isolated Postgres with live, completed, replay-only, overlapping and orphaned fixtures. |
| Origin | 2026-08-22, [server_design_notes.md §8](../../../frontend/docs/server_design_notes.md). |
| Stage | Deployed. |
| Where it is written | [server_design_notes.md §8](../../../frontend/docs/server_design_notes.md); [U3 §3.3](../../_study/engineering_notes/03_state_persistence.md) |

#### D8. Events are written and waited for after every chunk; checkpoints are saved in the background

| Field | Content |
|---|---|
| Decision | After each chunk of engine output, the game's task translates it into events, puts them on the viewers' queues, then writes them to the table and waits for the write before reading the next chunk. A repeated event number is ignored, and a failed write is retried with the next chunk. LangGraph saves each step's checkpoint, and each task's result, in the background, in its default "async" mode, which the project never changed. |
| Chosen over | For events, **considered at the time**: saving on a crash, rejected because "a crash grants no notice" (§5c, 2026-08-17). For checkpoints: none; the mode is the library default. **Listed in the note**: waiting for checkpoints and publishing only after they complete (U3 §3.8 gap 2); writing a chunk's events before sending them (U3 gap 7). |
| Reason | For events: the comment in `_drive_graph`, "Synchronous per chunk: a crash loses at most this chunk's events" (also commit `da5b79ed`, 2026-08-20). For checkpoints in the background: none; default. For the order "send, then write": not recorded. |
| Cost | The events table can run up to one step ahead of the checkpoint (found 2026-09-12). A viewer can see an event that a crash then loses, because it was sent before it was saved (U3 gap 7, read in the code, not reproduced). |
| Rests on | Judgment for the events; default for the checkpoints. The one-step lead was read in LangGraph's loop, not observed. |
| Origin | Plan 2026-08-12 ([§5b](../../../frontend/docs/server_design_notes.md), "Durability of the record"); built 2026-08-20, commit `da5b79ed`. One-step lead recorded 2026-09-12 ([challenges §8](../../../frontend/docs/server_encountered_challenges.md)). |
| Stage | Deployed. |
| Where it is written | [U3 §3.4, Part 2 "When does a save happen?"](../../_study/engineering_notes/03_state_persistence.md); [U4 §3.5](../../_study/engineering_notes/04_delivery_and_idempotency.md); [server_encountered_challenges.md §8](../../../frontend/docs/server_encountered_challenges.md) |

### What a restart does

#### D9. On start-up, every running game is rebuilt from its three records and the engine resumes from its checkpoint

| Field | Content |
|---|---|
| Decision | At start-up the server loads every row whose status is "running". The events are replayed into a fresh translator, which restores the event counter and the send-once guards. The latest checkpoint is read: if nothing is left to run, the row was stale and is completed; otherwise every open question is asked again and the engine starts from that point. A game on a player's own key is rebuilt without a task and waits for any seat holder to send the key again. A game that fails to recover is marked failed and the rest carry on. |
| Chosen over | **Considered at the time.** For key-funded games: marking them dropped (built 2026-08-20), then a packet letting only the original host restore the key (2026-08-22, not built), then any seat holder (2026-09-12). Rejected on 2026-09-12: host only ("the host key is no longer stored, and nobody but the typist pays") and storing keys encrypted ("breaks the 'sent once, never stored' promise"). For the general mechanism, no alternative is recorded beyond D6. |
| Reason | Continuous saving lets "a running graph resume from its last committed superstep while reconnecting browsers refold their entitled event suffix" (§5c). Each record is authoritative for one thing (commit `5d63349a`). For key-funded games: "funding is a favour, not a privilege" (§13). |
| Cost | A restart loses everything held only in memory: a submitted answer not yet saved, the turn cache, the breaker's count, the seat clocks (restarted with a full 120 s), up to 30 s of usage counts, the prompt capture (marked partial). A planned shutdown writes nothing extra. Completion done by recovery carries the recovery's finish time and loses the extraction input (improvements row 24). |
| Rests on | Judgment; tests against stand-ins (`tests/server/test_durability.py`, whose header says the real path "is exercised by the manual restart smoke, not here"); one manual run on real Postgres. Commit `5d63349a` (2026-08-20) records it: a solo game parked at seq 56, the server killed with `kill -9`, a fresh process re-parked the seat, a turn was accepted, and the game went on to seq 77. No automated test kills and restarts a real game (improvements row 9). |
| Origin | 2026-08-17 fault model ([§5c](../../../frontend/docs/server_design_notes.md), mode 3); built 2026-08-20 (commits `da5b79ed`, `5d63349a`); running rows only since 2026-09-12 (§12); key resubmission 2026-09-12 (§13). |
| Stage | Deployed. |
| Where it is written | [U3 §3.2, §3.5, §3.8](../../_study/engineering_notes/03_state_persistence.md); [U4 §3.5](../../_study/engineering_notes/04_delivery_and_idempotency.md); [U0 Appendix B](../../_study/engineering_notes/00_system_architecture.md); [server_design_notes.md §5c, §6, §13](../../../frontend/docs/server_design_notes.md) |

#### D10. A waiting room is not saved and does not survive a restart

| Field | Content |
|---|---|
| Decision | A room is not yet a game. `open_room`, `join`, `lock` and a lobby drop write nothing; the game's row is written at start. Recovery rebuilds running rows only. |
| Chosen over | **Considered at the time** (2026-09-12): reviving waiting rooms after a restart, as the code did until then. |
| Reason | A lobby's substance is presence, and a revived room "is a ghost with seats reserved for people who may have left". Rooms are cheap to recreate, while running games hold hours of engine state and paid model calls. The owner compared it with matchmaking in Garena, Steam and Discord, where the lobby closes when the server goes. |
| Cost | Accepted at the time: "a deploy closes rooms being filled at that moment (seconds to recreate)", and there is no record of rooms that never started. |
| Rests on | Judgment. |
| Origin | 2026-09-12, [server_design_notes.md §12](../../../frontend/docs/server_design_notes.md). |
| Stage | Deployed. |
| Where it is written | [server_design_notes.md §12](../../../frontend/docs/server_design_notes.md); [U3 §3.2](../../_study/engineering_notes/03_state_persistence.md) |

### What runs twice

#### D11. AI turns in parallel steps are cached in memory; human turns go through uncached twins

This decision belongs mainly to report S2 (treatment map row 16). Report A uses only what it means
for a restart.

| Field | Content |
|---|---|
| Decision | When a human answers, LangGraph re-runs the paused step of a nested phase from its start, AI seats included. The AI turn steps (`round_turn`, `vote`, `CARRIER_KILL`, `PACK_SKILL`) carry LangGraph's in-memory node cache, keyed by the canonical JSON of the turn's input plus the game id, with a lifetime of six hours. Each has an uncached twin for human seats. A result taken from the cache comes back labelled "cached", and the translator makes no event from it. |
| Chosen over | **Considered at the time** (2026-08-19): attaching the day and wolf phases as framework-managed subgraph nodes, so that a resume continues the paused step instead of re-running it. "We chose a cheaper route instead." Correction, 2027-01-01: on 1.1.10 that arrangement re-runs the step too. |
| Reason | The engine calls each phase like a function because the hand-built input is the privacy boundary (the wolf phase receives only what wolves may know); changing that would mean redesigning how the boundary is enforced. Human turns are never cached because "a human's answer is determined by the human", and on the pinned LangGraph version a cache on a step that can pause crashes the game on resume. Six hours "must outlive a slow human's thinking time" and also bounds the cache's memory. |
| Cost | The cache is in memory, so it is empty after a restart (D13). The rescue model is not in the key. |
| Rests on | Incidents: 2026-08-19, every human vote re-billed about 8 AI vote calls; the first cache hit nothing because the key was built from objects; after the fix, a verification game replayed 20 ballots from cache. 2026-10-26: two games shared a cached opening because the key lacked the game id (game `51226f24` replayed `14926d10`'s failed opening). |
| Origin | 2026-08-19, commit `d06d7179` ([challenges §3–5](../../../frontend/docs/server_encountered_challenges.md)); game id in the key 2026-10-26 (deploy log). |
| Stage | Deployed; the game-id fix deployed 2026-10-26, "nothing observed since" (treatment row 16). |
| Where it is written | [U4 §3.2](../../_study/engineering_notes/04_delivery_and_idempotency.md); [U3 §3.6](../../_study/engineering_notes/03_state_persistence.md); [server_encountered_challenges.md §3–5](../../../frontend/docs/server_encountered_challenges.md); [deploy_log.md 2026-10-26](../../../frontend/docs/deploy_log.md) |

#### D12. Send-once guards, keyed per event type and rebuilt from the log, stop a re-run step being shown twice; no blanket deduplication

| Field | Content |
|---|---|
| Decision | The translator remembers each thing it has sent by its identity in the game: a speech by its day and position in the day's conversation; a wolf's night message by day, round and wolf; reads and memory lookups by seat, day, round and phase; a strategy note by seat and text. A restart rebuilds these guards from the saved events. Ballots need no guard because they are held back until the vote is collected. |
| Chosen over | **Considered at the time** (2026-09-12): one deduplication key on an event's content, or on day and player. |
| Reason | A blanket key would also drop real events, because `turn_started` and `input_request` legitimately repeat within a day with identical fields. The event number cannot catch a repeat: it is a counter, so a second report gets a new number (U4 §3.2). |
| Cost | A re-run turn may produce a different line. The guard keeps the line viewers saw, and the engine holds the new one, so the log and the engine disagree about that line for the rest of the game (U3 gap 2; read in the code, not reproduced). A crash just after ballots are published and before the vote's checkpoint is saved could publish a second set (read in the code; whether the library leaves that window open is not verified). |
| Rests on | Judgment, and a test for the "cached" label only: `test_every_real_chunk_re_delivered_as_cached_sends_nothing`. The ordering window has no test and rests on a reading of LangGraph's loop (treatment map, corrections). |
| Origin | 2026-09-12, recorded in the translator 2026-09-13 (commit `889a1371`), written up 2026-10-26 ([challenges §8](../../../frontend/docs/server_encountered_challenges.md)). |
| Stage | Deployed. |
| Where it is written | [U4 §3.2](../../_study/engineering_notes/04_delivery_and_idempotency.md); [U3 §3.6](../../_study/engineering_notes/03_state_persistence.md); [server_encountered_challenges.md §8](../../../frontend/docs/server_encountered_challenges.md) |

#### D13. A restart re-runs the step in flight, and its model calls are paid for again

| Field | Content |
|---|---|
| Decision | Nothing prevents repeated model calls after a restart. The AI seats of the step in flight call the model again, are billed again, and may answer differently. |
| Chosen over | **Listed in the note:** saving turn results where a restart can find them (U3 gap 2, third row; improvements row 11, "Large"). |
| Reason | Not recorded as a decision. The note's "Fits when" column for "accept the repeat" says "repeats are rare and cheap", which describes the option, not a ruling. |
| Cost | One step's AI calls billed again per running game per restart. What is redone depends on where the step sits: in a parallel step of the main graph only unfinished tasks; in a parallel step inside a phase, every task of that step; in a one-at-a-time step, that turn. |
| Rests on | Measurement on a stand-in graph with an in-memory saver and the blocking stream, not Postgres and the async stream (`measurements/u3_kill_resume_toy.py`, 2026-11-12). Not reproduced on the real server. |
| Origin | Not recorded. First described in the notes on 2026-11-12 (U3 §3.6). |
| Stage | Deployed behaviour. No fix chosen ("Not a story until one is reproduced and fixed", improvements, "What a restart costs"). |
| Where it is written | [U3 §3.6, §3.8 gap 3](../../_study/engineering_notes/03_state_persistence.md); [U4 §3.1](../../_study/engineering_notes/04_delivery_and_idempotency.md); [improvements.md](../../_study/engineering_notes/improvements.md) row 11 |

### Releasing

#### D14. Releases are done by hand from a written-down routine, and the swap waits until no game is in progress

| Field | Content |
|---|---|
| Decision | Build the image from a clean detached worktree at the commit; keep the running image as `:prev`; apply any migration first, from a temporary container of the new image on the Docker network; run a start-up check inside the new image with production's settings; swap only when no room is waiting and no game is running; smoke-test; write a log entry. On shutdown the server cancels each game's task and writes nothing extra. The game database runs in its own container, outside Docker Compose. |
| Chosen over | **Listed in the note:** a pipeline that runs on every merge (U14 Part 4); several hosts behind a load balancer for releases without interruption (U14 Part 4). No record shows either was weighed. A graceful drain of running games at shutdown is not mentioned anywhere. |
| Reason | Clean worktree: "so uncommitted work stays out" (deploy log, from 2026-09-17). Migration from the new image: the host cannot resolve the database's name `ww-postgres`, and the old image lacks the migration file (2026-09-17). Migration before the swap: the new code expects the new column (U14 §3.1). Swap when idle: avoids ending rooms, stranding key-funded games and resuming house games; "possible only because the site has little traffic" (U14 §3.1). Shutdown writes nothing extra because "what each one had reached is already written down" (`LiveGameRegistry.shutdown` docstring). Database outside Compose: it "holds live data ... and must never be recreated by a compose up" (`docker-compose.yml` comment, commit `b306f12d`, 2026-08-21). Why by hand rather than a pipeline: not recorded. |
| Cost | Nothing enforces the steps and nothing runs the tests before a release (U14 gap 1). No backup before a migration or on a schedule (gap 2). The server does not check the database's version at start-up (gap 3). The rollback command is not written down. Each release is a restart, so it waits for traffic to stop. |
| Rests on | Incidents and practice: 76 entries in the deploy log's table. The 2026-09-17 entry records why the migration runs from the new image. One deploy was held while a human game was running (2026-10-17). |
| Origin | Built up across entries from 2026-08-21; clean worktree and migration order from 2026-09-17; "swap only with no room waiting and no game live" stated from 2026-10-16 ([deploy_log.md](../../../frontend/docs/deploy_log.md), header). |
| Stage | In use. The running server is older than the repository (U14 gap 7). |
| Where it is written | [U14 §3.1, §3.2, §3.5, Part 4](../../_study/engineering_notes/14_operations.md); [deploy_log.md](../../../frontend/docs/deploy_log.md); [U3 §3.2](../../_study/engineering_notes/03_state_persistence.md) |

### Capacity

#### D15. Nothing limits how many games run at once

| Field | Content |
|---|---|
| Decision | The live-game registry holds any number of games. No route refuses a game because too many are running, and the server container has no memory limit. |
| Chosen over | **Listed in the note:** a limit on running games together with a container memory limit, "first in line when load grows" (U2 §3.8); a few worker processes, and one process per game (U2 §3.8). |
| Reason | No decision at build time is recorded; the registry was never given a limit. The note's later judgment (2026-11-12): "Not at today's load." The cap cannot be chosen until memory per game is measured (U15 seed notes). |
| Cost | Under heavy use the server would slow down for everyone and turn nobody away (U2 §3.7 gap 4). How many games one process can hold is unknown; no load test has been run. A slow or heavy game is not kept from affecting the others (U2 §3.8). |
| Rests on | Default. One measurement on 2026-11-12: the server container at about 256 MB with no game known to be running; the host at 23 GB in total with about 12 GB available. Memory per game: not measured. |
| Origin | Not recorded. |
| Stage | No limit, deployed. A cap is "Decision" in improvements row 8, not chosen. |
| Where it is written | [U2 §3.4, §3.7 gap 4, §3.8, Part 4](../../_study/engineering_notes/02_concurrency_models.md); [U15 seed notes](../../_study/engineering_notes/working/u15_seed_notes.md); [improvements.md](../../_study/engineering_notes/improvements.md) row 8 |

## 1.3 Incidents and measurements

| Date | What | Record | Supports |
|---|---|---|---|
| 2026-07-28 | Checkpoint storage growth read in LangGraph's source: each append channel saves its full value every step it changes; a game estimated at a few MB, not measured | [transport §4](../../../frontend/docs/server_client_transport.md), "Caveat" | D6 |
| 2026-08-08 | Check with no model calls: four stream behaviours identical on `astream`; a sleeping step leaves the loop running; 8 parallel 0.5 s steps in 0.51 s on both APIs; 851 tests passing after the switch | [design notes §5](../../../frontend/docs/server_design_notes.md) | D2 |
| 2026-08-19 | A human vote re-billed about 8 AI vote calls; the cache hit nothing (key built from objects); after the fix, 20 ballots replayed from cache in a verification game | [challenges §3–5](../../../frontend/docs/server_encountered_challenges.md) | D11 |
| 2026-08-19 | `DiscussionPassReason` missing from the checkpoint allow-list, seen on the resume path; one-line fix (`e382d5b2`) | [challenges §6](../../../frontend/docs/server_encountered_challenges.md) | D9 (a checkpoint must be readable back) |
| 2026-08-20 | Restart check on real Postgres: game parked at seq 56, server killed with `kill -9`, seat re-parked, game went on to seq 77 | commit `5d63349a`; [build_plan.md](../../../frontend/docs/build_plan.md) "Session durability" | D9 |
| 2026-09-12 | The events table can run one step ahead of the checkpoint, read in LangGraph's loop | [challenges §8](../../../frontend/docs/server_encountered_challenges.md) | D8, D12 |
| 2026-09-17 | First migration run from inside the new image; the reason recorded | [deploy_log.md](../../../frontend/docs/deploy_log.md) | D14 |
| 2026-10-04 | `NightActionRecord` missing from the allow-list: a human turn after a night resumed it as a plain dict and game `6ad64e96` died; hotfix `ae64e8ed` with a test over every state model | [deploy_log.md](../../../frontend/docs/deploy_log.md) | D9 |
| 2026-10-14 | Every `POST /games` failed with a 500 after a deploy; the file store was replaced by LangGraph's Postgres store, shared by every game | [deploy_log.md](../../../frontend/docs/deploy_log.md) | D5 (origin of the shared store) |
| 2026-10-17 | A human wolf's first night prompt arrived about 3 s late (game `51226f24`); pool 8 to 64 (`3b9a7326`); real cause the nested step (`2814776d`) | [U2 §3.1](../../_study/engineering_notes/02_concurrency_models.md); [deploy_log.md](../../../frontend/docs/deploy_log.md) | D3 |
| 2026-10-17 | A release held while a human game was running | [deploy_log.md](../../../frontend/docs/deploy_log.md) | D14 |
| 2026-10-17 | A draw game (`f2e944a3`) dropped by a post-game crash was restored by hand from its 525 stored events | [deploy_log.md](../../../frontend/docs/deploy_log.md) | D7 |
| 2026-10-26 | Two games shared a cached opening answer across models; game id added to the key | [deploy_log.md](../../../frontend/docs/deploy_log.md) | D11 |
| 2026-11-11 | Saver lock: eight 0.2 s saves in 1.61 s. Store lock: four lookups 4.00 s, 1.00 s with the lock removed. Local stand-ins | `measurements/u2_saver_lock.py`, `u2_store_lock_overlap.py` | D5 |
| 2026-11-12 | Per-phase pool: 1.00 s on 8 threads, 0.51 s on 10. On the main graph a value of 3 made 0.5 s into 1.5 s | `measurements/u2_real_day.py`, `u2_toy.py` | D4 |
| 2026-11-12 | A graph per game: compile 40 ms and 72 KiB; copy with another saver 0.1 ms and 4 KiB | `measurements/u2_compile_cost.py` | D5 |
| 2026-11-12 | What runs again after a kill and after a pause, on a stand-in graph with an in-memory saver | `measurements/u3_kill_resume_toy.py`, `u3_kill_rerun.out` | D13 |
| 2026-11-12 | Memory: server container about 256 MB idle; host 23 GB, about 12 GB available (one reading) | [U2 Appendix B](../../_study/engineering_notes/02_concurrency_models.md) | D15 |

## 1.4 Holes

Questions for the owner. The first group is missing reasons and dates; the second is claims with
thin support; the third is sources that disagree.

**Missing reasons or dates**

1. D3: why 64 threads and not another number? Was any other remedy weighed on 2026-10-17, or was
   64 the first value tried?
2. D8: were events sent to viewers before they are written on purpose, or did the order fall out
   of the code? No record gives a reason.
3. D8: was LangGraph's checkpoint mode ("async", the default) ever considered against waiting for
   each checkpoint, before the notes raised it on 2026-11-12?
4. D13: was re-billing the step in flight after a restart ever a known and accepted cost before
   2026-11-12, or was it first noticed by the note? If it was accepted earlier, where is that
   written?
5. D15: was a limit on running games ever weighed before 2026-11-12? If not, the report says the
   number was never chosen.
6. D5: was sharing one saver and one store across games a choice, or the libraries' usual setup
   taken as it came? The comment on `open_store` says the pool lets several seats search at once,
   which the measurement contradicts; who wrote that comment, and on what belief?
7. D14: was a release pipeline, or a graceful drain of games at shutdown, ever weighed? The
   records give the reasons for each manual step but none for doing them by hand.
8. Ownership: which of D1, D2, D6, D7, D10, D11 and D12 were the owner's rulings and which the
   builder's? The design notes name the owner for some (§4, §10 to §13); §5 (D2) does not say who
   decided, though U2 §3.3 says "I chose". The treatment map asks for this before drafting
   ("Decision ownership to confirm").

**Thin support**

9. D9: since releases wait until no game is live (D14), has the recovery of a running game on the
   real server been exercised since the 2026-08-20 check? The report should not imply that each
   deploy tests recovery unless a record shows one did.
10. D9 and the content plan: the page's planned sentence "a server restart resumes every running
    game from its last saved step" needs two qualifications from the notes: a key-funded game waits
    for its key, and the real path has one manual check (2026-08-20) and tests against stand-ins.
    Agree the wording?
11. D5: are games with memory on being served now? The store's lock matters only for those
    (U2 Appendix B, "Not established").
12. The trace flush at the end of each game blocks the event loop for every viewer (improvements
    row 7, "do first"). Its duration is not measured. Should the report state it as a known gap or
    wait until it is fixed?

**Sources that disagree**

13. D4: the Done table in improvements.md says the per-phase pool change is "Changed in the working
    tree; none of it is committed or deployed as of 2026-11-12". Git shows it committed the same
    day, `4a3095cb`. The report would say "committed, not deployed". Correct the Done table's
    header?
14. D8 and D12: [challenges §8](../../../frontend/docs/server_encountered_challenges.md) says the
    events of a re-run one-at-a-time turn "would be sent twice"; U3 §3.6 says the send-once guards
    drop them for speech, wolf chat, memory and reads. U3 is later and read in the code. Correct
    §8 with a dated note?
15. D8: [U0 §3.2](../../_study/engineering_notes/00_system_architecture.md) and challenges §8 say a
    checkpoint is saved only when the whole step has finished; U3 §3.4 found that each task's
    result is also saved as it finishes.
16. D9: [build_plan.md](../../../frontend/docs/build_plan.md) "Session durability" still says
    key-funded games are dropped at restart, and design notes §8 says recovery covers waiting and
    running games. The code recovers running games only and waits for the key.
17. D14: the deploy log's header counts "70 of 72 entries" and the treatment map's row 20 says
    72; the table has 76 (U14 §3.5; improvements row 52). The frontend release of 2026-10-22
    (`db9c89e5`) has no entry.
18. The L2 page's title differs between sources: the content plan calls it "A. Hosting live games
    in the web server"; the treatment map and README call the report "Serving the engine and
    surviving a restart". Which name does the page use?

---

# Part 2: the proposed narrative

## What the report exists to establish

A live game runs inside the one web-server process: LangGraph keeps the blocking engine off the
event loop on thread pools, and each game is written to Postgres as it runs, so a restart resumes a
running game from its last saved step. What a restart costs is the step in flight, run again and
paid for again, and how many games one process can carry is not known.

## Sections in order

1. **The current design, as of server `2ecec0cc`.** One process, one event loop, one task per
   game, three records in Postgres; what is committed and not deployed. Uses D1, and names D4 as
   committed.
2. **The requirements.** R1 to R6 from 1.1, and the note that no capacity is required. A short
   summary of the concept with a pointer to U2 and U3, per the owner's ruling of 2026-11-14.
3. **Keeping the event loop free.** The three hosting options of 2026-08-08 and why the second won;
   where each kind of work runs; the 64-thread pool and the late prompt, told with the real cause
   beside it. Uses D2 in full, D3 in full, D4 in one paragraph.
4. **What games share.** The two library locks, measured, with the chosen fix marked as not built;
   the trace flush on the loop. Uses D5.
5. **What is saved, and when.** Why the engine resumes from the checkpoint and not the log; one
   identity and one event log; the two save schedules and the one-step lead. Uses D6 in full, D7 in
   one paragraph, D8 in full.
6. **What a restart does.** The start-up sequence, the key-funded case, rooms, and what is lost from
   memory; how it has been checked (one manual kill, tests on stand-ins). Uses D9 in full, D10 in
   one paragraph.
7. **What runs twice.** Three claims kept apart, each with its own support, as the treatment map
   asks: the cache and the "cached" label (tested); the send-once guards and why there is no
   blanket key (judgment, one test for the label only); the re-run and re-billing after a restart
   (stand-in measurement, no fix). Uses D11 in one paragraph pointing at S2, D12 and D13 in full.
8. **Releasing.** The procedure, why each step is in that order, why the swap waits for an idle
   site, and what is missing. Uses D14; the deploy log is the record.
9. **Limitations.** Capacity first (D15), then the real restart path untested, the two
   disagreement windows, and the stated holes that remain after the owner's answers.
10. **Links to the detailed records.**

## Told in full, and in one line

- **In full:** D2, D3, D6, D8, D9, D12, D13. These are the decisions a reader of the page will ask
  "why" about: why threads, why 64, why not event sourcing, why the log can lead, what a restart
  really does, and what it repeats. Each has a dated alternative or a measurement, except D13,
  which is told in full because it is the honest cost of the design.
- **One paragraph:** D4, D5, D7, D10, D14. D4 and D5 are not deployed or not built, so they are
  stated as found and chosen. D7 and D10 are settled and need no argument. D14 is procedure.
- **One line, pointing elsewhere:** D11 (report S2 owns the cache and the human pause), and the
  human-turn clocks and the pause of a solo game by not reading the stream (S2).
- **In the limitations section only:** D15. Nothing was decided, so it is a limitation, not a
  decision.

## What the report adds beyond the notes

Some, not much on mechanism. The notes already explain how the loop, the pools, the saves, the
restart and the repeats work, and Appendix B of each note gives the evidence. A report written from
them alone would mostly restate them.

What the report adds is the decision history that the notes compress into one sentence each.
U2 §3.3 gives the 2026-08-08 hosting choice in one paragraph; the design notes §5 hold the full
weighing. The rejected broker and workers (2026-07-28, 2026-08-12), the rejected event sourcing
(2026-07-28), the rejected subgraph rewiring (2026-08-19), the rejected blanket deduplication
(2026-09-12), the unsaved rooms (2026-09-12) and the key-funded recovery that was reversed twice
(2026-08-20, 2026-08-22, 2026-09-12) are in the dated records and only pointed at, or absent, in
the notes. The 2026-08-20 restart check with its numbers is only in a commit message. The report
also puts the restart story in one place: it is spread over U0, U3, U4, U14 and the design notes.

For four decisions the report adds nothing, because no record holds more than the note: why 64
(D3), why events are sent before they are saved (D8), why re-billing is accepted (D13), and why
nothing caps the games (D15). There the report can only state the gap, unless the owner's answers
to holes 1 to 5 supply a reason.