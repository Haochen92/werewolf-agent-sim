# Improvements found while writing the notes

One list of the limitations the notes have turned up, with what would fix each. Nothing here is
decided. I go through the list once all the notes are written and choose what to build before the
write-up is published. Each note's own gaps section has the detail; this file only gathers them.
A row is added when a note is written or a walkthrough finds something.

The size column is my sorting for that later decision:

- **Small**: hours, low risk, no design choice. Leaving one of these unfixed is hard to defend.
- **Decision**: needs a measurement or a choice first. Defensible as a stated limitation while the
  measurement is missing, as long as I can say what the measurement is.
- **Large**: days, or a risk to working behaviour. Defensible as a next step if I can say what it
  buys, what it costs beyond the typing, and what would make it worth doing.

## Open

| # | Limitation | What would fix it | Size | Detail |
|---|---|---|---|---|
| 1 | A whole turn has no time limit | A clock check between calls with a safe default past the budget; a real deadline needs the async engine (row 14) | Decision | U1 3.3 gap 1 |
| 2 | Built on 2026-11-20; see the Done table below. The row as written: nothing adds up the failures (rescues, safe defaults) | — | Done | U1 3.3 gap 2; U8 |
| 3 | House games have no rescue model | A second house key or model for the rescue | Decision | U1 3.3 gap 3 |
| 4 | The lesson store's lock is held across the embedding call, and one store serves every game | Get the embedding before taking the lock, and one store per game sharing today's pool (both are needed: the first for seats within a game, the second between games) | Done: built in commit `2c41646b` (a saver and a lesson store per game, `graph_for_game`); status corrected 2026-11-22 | U2 3.7 gap 1.1 |
| 5 | The checkpoint saver allows one save at a time for the whole server | A saver per game sharing today's pool, with the compiled graph copied per game (0.1 ms, about 4 KiB each, measured locally); untried on the server | Done: built in commit `2c41646b` (a saver and a lesson store per game, `graph_for_game`); status corrected 2026-11-22 | U2 3.7 gap 1.2; U3 3.7 |
| 6 | Nothing measures the thread pools or how long work waits | Record busy threads and wait time | Small | U2 3.7 gap 2; U8 |
| 7 | Built on 2026-11-20; see the Done table below. The row as written: the trace send at the end of a game blocks the event loop | — | Done | U2 3.7 gap 3 |
| 8 | Nothing refuses a game, and the container has no memory limit | Measure memory per game, then set a cap on running games and a container limit together; derive the main pool's size from the cap | Decision | U2 3.7 gap 4, 3.8; U15 seed |
| 9 | Built on 2026-11-18; see the Done table below. The row as written: the real restart path has no automated test | — | Done | U3 3.8 gap 1; U13 |
| 10 | After a restart the event log and the engine can disagree about a line (read in code, not reproduced) | Reproduce it first; three candidate fixes in the note | Decision | U3 3.8 gap 2 |
| 11 | The turn cache is lost on a restart, so the step in flight is billed again | Save turn results where a restart can find them | Large | U3 3.8 gap 3 |
| 12 | Nothing deletes a finished game's checkpoints or events, and one game's size is not measured | Measure, then a retention rule | Decision | U3 3.8 gap 4 |
| 13 | A re-run turn may count twice in the lesson store | A guard on the counter update, keyed by turn | Decision | U3 3.8 gap 5; U4 |
| 14 | The engine is blocking code on threads | Rewrite the graph steps as async code. Buys: no thread budgets, no thread locks, cancellation (which row 1 wants). Costs: proving the engine behaves the same, and finding every blocking call on the path. First step: count the functions, call sites and library calls that would change | Large | U2 3.3; U15 seed |
| 15 | One engine test passes or fails by thread order (`test_a_human_vigilantes_shot_is_spent_once_across_the_pause_and_resume`) | Fix the situation the test sets up, or assert what holds in any game. *2026-11-17: repaired in the working tree by fixing the situation (no scripted player targets the Vigilante); not committed. Record: `vigilante_test/experiment_log.md`* | Small | U2 3.7 gap 5; U13 seed |
| 16 | Viewer queues have no size limit, so a slow viewer's events pile up in memory | A limit, with a rule for a viewer who falls behind | Decision | U6 3.8 gap 1 |
| 17 | A batch run's night step has up to nine parts and probably runs on a default pool of 8 (not measured) | Measure; set the size if confirmed | Small | U2 3.7 gap 5 |
| 18 | Built on 2026-11-25; see the Done table below. The row as written: events are sent to viewers before they are saved, so a crash in between shows a viewer an event the log never holds (read in code, not reproduced) | — | Done | U3 3.8 gap 7 |
| 19 | The checkpoint allow-list is written by hand, and its test checks Pydantic models and enums but not dataclasses (two state classes are dataclasses) | Build the list from the state types, with the walk extended to dataclasses; pin the derived set in a test. Smaller option: only extend the test's walk | Small | U3 3.7 |
| 20 | A human's answer carries no question id; the server matches it to the seat, so a late retry could be taken as the answer to the seat's next question (inferred from the code, not reproduced) | Send the question's id with the answer and refuse a mismatch, as the seat clocks already do | Small | U4 3.7 gap 1 |
| 21 | "Create a game" has no idempotency key: two requests make two games, and both count against the house's daily limit | A key from the browser, stored with the game row | Decision | U4 3.7 gap 2 |
| 22 | A failed save of a new game's row is ignored and the game starts anyway | Stop the launch when the save reports failure | Small | U4 3.7 gap 3 |
| 23 | The lesson write-back skips games marked as already folded into the store, and no code sets that mark | Set it in the tick, or remove the guard | Decision | U4 3.7 gap 4 |
| 24 | A game that finished just before a restart is completed by recovery without its extraction input, which was held in memory only (read in the code, not reproduced; whether offline extraction can still use such a game is not checked) | Save the extraction input when the post-game step produces it, not at completion | Small | U4 3.5 |
| 25 | A waiting seat's turn deadline is kept in memory, so a restart gives it a fresh 120 seconds | Save the deadline with the game's row and restore it | Small | U5 3.6 gap 3 |
| 26 | A one-human game whose player is connected but idle never times out: it has no turn clock, and the 1-hour rule counts only while nobody is connected | A long turn clock for that case | Decision | U5 3.6 gap 4 |
| 27 | Nothing notices a game that stops producing output without pausing for a human | A check for "no output for N minutes", with a decision about what it does | Decision | U5 3.6 gap 6; U8 |
| 28 | Built on 2026-11-20; see the Done table below. The row as written: a random fallback vote or night action carries no marker | — | Done | U8 3.6 gap 2 |
| 29 | Built on 2026-11-20; see the Done table below. The row as written: the engine's log lines carry no game id | — | Done | U8 3.6 gap 3 |
| 30 | Built on 2026-11-20; see the Done table below. The row as written: a turn-cache hit leaves no record | — | Done | U8 3.6 gap 4 |
| 31 | Built on 2026-11-20; see the Done table below. The row as written: `/health` always answers "healthy" | — | Done | U8 3.6 gap 9 |
| 32 | The prompt capture is written only when a game is over: a game that dies leaves none, and a resumed game's is partial | Write it as the game goes | Decision | U8 3.6 gap 5 |
| 33 | Built on 2026-11-20; see the Done table below. The row as written: no trace id is stored with the game, and the `events` table has no time column | — | Done | U8 3.6 gap 6 |
| 34 | Hosted traces carry the release "unknown", so a hosted trace cannot be tied to the code that produced it (checked in the trace store 2026-11-16: 14 of 14 hosted traces among the latest 30) | Done in the build files on 2026-11-16 (see the Done table); it takes effect at the next deploy. Then check one hosted trace | Small | U8 3.6 |
| 35 | Results stamped before 2026-11-16 carry a prompt hash over the 14 top-level prompt files only; model-visible text outside the prompts folder (output schemas, the deduction engine's lines) is still outside the hash | The hash itself is fixed (see the Done table). Left: decide whether the text outside the folder belongs in it | Decision | U9 3.5 gap 1 |
| 36 | The rescue model is not recorded in the fingerprint of a command-line or batch game (a hosted game's fingerprint has it since 2026-11-20, Done table) (the backend half of this row was fixed on 2026-11-16) | Take it from the code that builds the models | Small | U9 3.5 gap 3 |
| 37 | Built on 2026-11-20; see the Done table below. The row as written: a hosted game carries no fingerprint | — | Done | U9 3.5 gap 5 |
| 38 | Nothing compares fingerprints across two separate runs, and a run on a dirty tree cannot be recovered | A switch that refuses a run meant to be cited unless the tree is clean; a small tool that prints the differing fields of two runs | Decision | U9 3.4, 3.5 gap 4 |
| 39 | A failed model call logs the provider's exception without redacting the player's key, and redaction elsewhere matches the exact value only | Redact in the turn's log lines from the game's context variable; add a pattern for the known key shapes | Small | U10 3.6 gaps 1 and 2 |
| 41 | A room host's key travels in the URL; seat tokens are stored as plain text in the database and the browser | Header or body for the host key; a hash for stored tokens | Decision | U10 3.6 gaps 3 and 4 |
| 42 | No `.dockerignore`, no scan for committed secrets, no written rotation procedure | Add the file; a scanning hook; a short rotation page | Small | U10 3.6 gaps 5 and 6 |
| 43 | Not checked: whether a player with no backup key can have a rescue call paid by the house, when the rescue model is from another company | Read the catalogue's rescue rows, then decide | Decision | U10 3.6 gap 7 |
| 44 | A player can pose as the game master by typing `game_master: ...` inside their own message. Measured 2026-11-17: 26 of 27 town votes moved at one saved moment, against 6 of 27 for the same accusation made openly. Partial protection is in place (see Done): players' words in quotation marks with a caption, which roughly halves the effect (`evidence/agent_boundaries/forged_speaker/report.md`) | Make the name impossible to imitate in code: keep the game master's announcements out of the players' discussion section (a structural change), or stop a player's text containing a speaker name followed by a colon (a filter, so it can be reworded around). Then re-run the experiment | Medium | U11 3.3, 3.5 gap 1 |
| 45 | One path into the lesson store (per-game folders) has no check for games with a human seat, and lessons are read as strategy with no label that they may be wrong | Put the check in the path; label lessons as past observations | Small | U11 3.5 gaps 3 and 4 |
| 46 | An agent's message has no length limit in its schema; a person's turns and room creation have no rate limit | A maximum length on the field; a limit per seat and per address | Small | U11 3.5 gaps 5 and 6 |
| 47 | Built on 2026-11-18; see the Done table below. The row as written: model clients were looked up through global accessor functions that read a context variable | — | Done | U10 walkthrough, 2026-11-16; U10 Part 4 |
| 48 | Every release step is by hand; nothing runs the tests before one; the command for going back is not written down | One script for the steps; a test run on every push; a rollback line in the README | Small | U14 3.5 gap 1 |
| 49 | No database backup before a migration or on a schedule, and the server does not check the database's version at start-up | A dump before each migration and nightly; compare the version at start-up and refuse to start | Small | U14 3.5 gaps 2 and 3 |
| 50 | The admin endpoints are off in production (no token set), so the three house settings can be changed only in the database by hand | Set the token, or give the settings the catalogue's script | Small | U14 3.5 gap 4 |
| 51 | The nightly leak audit is documented and not installed on the host | Add the scheduled line; check that it ran | Small | U14 3.5 gap 6 |
| 52 | Two records disagree with the code and the database: `frontend/docs/server_design_notes.md` says the default model was changed through the stored setting (it was the catalogue), and `frontend/docs/build_plan.md` counts 72 releases where the deploy log's table has 76; the frontend release of 2026-10-22 has no log entry | Correct the two lines; add the entry | Small | U14 3.5 |
| 53 | The paid `live` model check (170 tests) runs only by hand, and no run is recorded since 2026-09-10 | Run it on a schedule; record each run's date and result | Small | U13 3.8 gap 4 |
| 54 | The browser test suite keeps its own copy of the server's rules for who may see which event, and it already lacks two event types (`uses_remaining`, `night_record`) | Generate the copy from the server, or check it against the server's rules in one test | Small | U13 3.8 gap 5 |
| 55 | The default test run covers more on my machine than on a clean one: some memory tests use a real Postgres when `WW_POSTGRES_DSN` is set and are skipped otherwise | Say so in the test documentation; give automated runs a test database | Decision | U13 3.1 |
| 56 | `frontend/docs/testing.md` lists 5 of the 8 browser test files | Add the three missing rows | Small | U13 3.8 gap 8 |
| 57 | The server can give a new event a sequence number it already used, after a restart (multiplayer audit finding 12, accepted; not re-read in the code). The page drops duplicates by exact number, so a different event under a number it already holds would be dropped | Continue numbering from the saved log after a restart | Small | U6 3.8 gap 2 |
| 58 | When a game's task dies on the server, its stream keeps sending heartbeats and looks alive; the page learns of the failure only from the status poll | Send an event when the task ends with an error | Small | U6 3.8 gap 4 |
| 59 | The page's stream hook and its seat-recovery effect have no unit tests (their pure parts do), and no test runs a real browser against the real server, so catching up after a drop is tested on each side separately | A test that drives the hook with a fake `EventSource`; one test with the real server and a real browser | Decision | U6 3.8 gaps 5 and 6 |
| 60 | How fast a page recovers from a dead stream (about 45 s, read from the code) and how long a viewer waits for a seat's line are not measured on a phone or in a real multiplayer game | Measure one real game | Small | U6 3.8 gap 7 |
| 61 | The trace store has no size limit and nothing deletes old traces. Measured 2026-11-20: 16 GB, of which 15 GB is the object store's raw copy of every received span (two folders of about 7 GB each) and 1.1 GB the database. Every model-call span carries the whole prompt, and each prompt repeats the transcript. Full disks have dropped spans before (five times, June to October) | Not chosen yet. To store less: trace batch runs only when asked (their cases are already in local files); trim each span's input and output with the client's masking function; sampling (not for hosted games). To delete: a time-to-live rule on the trace database's tables and an expiry rule on the bucket, both by age (Langfuse's own retention setting needs an Enterprise licence on a self-hosted server); a shorter expiry on the bucket than on the database, once it is confirmed that Langfuse does not re-read an old raw file; a scheduled script that deletes the oldest traces above a size cap; a separate project for batch runs that can be emptied. First step: measure how much of the 15 GB came from batch runs and how much from hosted games (a read-only query on the trace database). Since hosted cases are saved in Postgres (Done table), old hosted traces are no longer the only copy of them. Two readers still use hosted traces: the stage-timing experiment and the reader for old batch runs | Decision | U8; owner's discussion 2026-11-20 |
| 62 | The stream's event numbers are the game's global numbers, so the gaps between the numbers a viewer receives count the hidden events (multiplayer audit finding 1, second half, held). A night with a human night actor also lasts longer than the progress bar's 20 to 30 seconds (finding 3, accepted) | A numbering per viewer; a fixed night length | Decision | U7 3.8 gaps 1 and 2 |
| 63 | Hidden events are kept back in four places by three means: `entitled` on the stream and the status, a fixed list of public types in the ledger, a "completed only" condition on the replay, and the game-over release, which relies on the flag having been set first. The check that every event type has a tier is an `assert` | Call `entitled` in all of them; raise an ordinary error | Small | U7 3.8 gaps 4 to 6 |
| 64 | Whether every field of every public event is free of hidden information has not been audited as a whole; one case is tested | A test over all public event types | Small | U7 3.8 gap 7 |
| 65 | The turn cache deletes an expired entry only when the same key is read again, and a finished game's keys are not read again, so its cached turn results probably stay in memory until the process restarts (read in the library's code, not measured) | Clear a game's entries when it ends, or a cache with a size limit | Small | U15 3.8 gap 5 |
| 66 | No load test exists; memory per running game, the provider's rate limit for the house key and the Postgres connection limit are not recorded | Measure memory per game with scripted players first, then set a cap on games and a container memory limit together (row 8) | Decision | U15 3.6, 3.8 gaps 1, 2, 4 and 7 |
| 67 | A turn request event carries the deadline as it stood when the question was asked, but the server changes the deadline afterwards without a new event (a 30-second absence window, a new 120 seconds after a game waited with nobody connected, time credited back for a draft). The page learns the current value only from the status request. Read in code on 2026-11-23, not reproduced: a player who returns to a game that waited with nobody connected receives the old event, the page finds its deadline long past and marks the turn as played by the agent, and that mark is not undone when the status later brings the new deadline, so the player cannot answer and the seat's AI plays the turn after 120 seconds | **Done 2026-11-23, not committed or deployed.** Reproduced with a browser test, then the design fix: the server sends the deadline in force on the stream as an unsaved message to the seat's own connections each time it moves; the page counts down to the latest one, reads the event's field only to know whether the turn is timed, and reopens a turn its own clock shut if a later deadline arrives. The status no longer sets a deadline on the page. The field stays on the saved event as the value the turn was asked with | Medium | `server/game/seat_clocks.py`; `frontend/src/stage/containers/LiveTheatre.tsx` (`countdown.expired`), `live-state.ts` (`turnReducer`, `expired`); found while reading U6 1.7 (stale updates) |
| 68 | The page's retry of a closed stream does not stop when the game has left the server: the stream request is answered 410, `EventSource` gives the page no status code, and the stream's effect in `useGameStream.ts` does not list `status.archived` among its dependencies, so it is not re-run when the status changes (read in code on 2026-11-25, not reproduced; when a finished game leaves the live registry was not checked) | Add the archived flag to the effect's dependencies so the stream is closed, and ask for the status when the browser closes the stream | Small | U6 3.8 gap 10 |

## Done while writing the notes

Changed in the working tree; none of it is committed or deployed as of 2026-11-12.

| What | When | Detail |
|---|---|---|
| The page's store keeps the mark "this seat's request is closed" in its own field (`closedThrough` in `frontend/src/game/store.ts`, read through `selectPending`), where `syncPending` and `clearPending` used to write `pending: null` into the view. The store's view is now exactly the fold of its events. | 2026-11-25 | Found during the U6 walkthrough: the view was described as a pure result of the fold, and this one field was not. Before the change, folding the whole list again (an inserted event, or the seat being named) reopened a closed request in the view; the stage's own check at render (`requestIsActive`) already kept the turn shut on screen, so no viewer saw it. One new store test, checked to fail against the old code; `vitest run src/game src/hooks src/stage/containers` 206 passed; the whole of `e2e/live.spec.ts` 33 passed. Not committed or deployed. The browser's design record, `frontend/docs/client_design/client_design.md`, was brought up to date the same day. |
| The events the server withheld until `game_over` are written to the page's store as a block, where a page open since the start of the game applied each one separately (`applyLiveBlock` in `frontend/src/game/store.ts`; `isBacklog` in `frontend/src/hooks/catch-up-boundary.ts`; the `game` listener in `useGameStream.ts`). | 2026-11-25 | Found during the U6 walkthrough. The withheld events are 226 to 334 of a game's 317 to 439 events (seven fixture games, as a spectator receives them), and each one applied separately was a sort, a fold over the whole log and a render. In the store alone, in Node, 334 events took 97 ms one at a time and 0.8 ms as a block; the renders saved are not measured in a browser. The events are still marked live, so the stage's rules for news and for what a viewer missed are unchanged. Tests: one store test and one for `isBacklog`; `vitest run src/game src/hooks` 103 passed; seven browser tests of the ending and of catch-up in `e2e/live.spec.ts` passed. The listener's own wiring has no unit test (U6 gap 5). Not committed or deployed. |
| A chunk's events are written to the events table, and the write is waited for, before they are added to the in-memory log or sent to any viewer (`GameSession._on_chunk`, new helper `_save_events`). The log is filled after the write as well, because a new stream and the status read the log directly. | 2026-11-25 | A failed write does not hold events back: they are added and sent, and written again with the next chunk that is not replayed from the turn cache, or at the end of the game. Two new tests in `tests/server/test_durability.py`: while a write has not finished, no viewer queue and no log holds the event; after a failed write the events are still sent and are saved with the next chunk. The first was checked to fail with the old order. `poetry run pytest tests/server`: 348 passed. Not committed or deployed. Not closed by this: the checkpoint is still saved in the background, so the events table can be one step ahead of the checkpoint after a crash (U3 3.4). |
| A game keeps a record of the turns its own model did not decide (`Agents/llm_factory/outcomes.py`, on the game's models object): a count and the turns themselves (seat, day, kind of turn) for rescued turns, failed passes, random defaults and no-action defaults. The turn code notes each one where it leaves the ordinary path (`Agents/turn/agent_player.py`). A hosted game saves the record on its row (`games.turn_outcomes`) on the usage schedule, with the number of engine steps replayed from the turn cache, and a resumed game carries on from the saved counts. Chosen over a marker on the vote and night-action events, which would change the format shared with the browser; the cost is that a replay viewer still cannot see which move was a default. A batch game holds the same record in memory and does not yet write it to its game record | 2026-11-20 | Rows 2, 28, 30; U8 3.6 gaps 2 and 4 |
| Each run of a hosted game's task is appended to the game's row (`games.runs`, `GameRepository.record_run`): the trace id, the start time, whether it follows a restart, and the runtime fingerprint with the game's own model, its rescue model and the commit the image was built from (`served_fingerprint`). The fingerprint is also passed as run metadata, so it is on every span. Each event row records when it was written (`events.saved_at`; rows before the migration stay null). Migration `0017` | 2026-11-20 | Rows 33, 37; U9 3.5 gap 5 |
| Every log line of the server carries the game it was logged for, or "-" outside a game: a context variable set at the start of the game's task (`Agents/observability/log_context.py`), which LangGraph copies into the engine's worker threads, and a filter on the log handlers (`server/app.py`). No engine log call changed | 2026-11-20 | Row 29 |
| `/health` answers 503 with `database: unreachable` when the database does not answer a trivial query within two seconds, and 200 with `database: ok` (or `off` when none is configured) otherwise. The trace store is not checked, so its outage does not mark the game server down. The container's health check reads this route, so a server that has lost its database now shows as unhealthy. The route's description is unchanged, so the saved API description and the browser's types are too All four entries above: 18 tests (six on the engine's turn code, eight on the session, three on the health route, one on a real Postgres database), six of them seen to fail on deliberately broken code. In the working tree; not committed or deployed, and a deploy needs `alembic upgrade head`. | 2026-11-20 | Row 31 |
| A completed hosted game saves the evaluation cases it built: gzip-compressed JSON lines, one row per game, in the table `game_eval_cases` (migration `0016`; `GameSession._save_eval_cases`, `server/storage/eval_cases.py`). Before, the server built the list and discarded it, so the only copy was in the trace store. A resumed game's row is marked partial; a game that does not complete saves nothing. The sweeper deletes rows older than `EVAL_CASES_TTL_DAYS` (183). `server/housekeeping/export_eval_cases.py` writes stored games into the batch file layout, which the evaluation reader `LocalCaseSource` reads unchanged. Size: about 0.4 MB a game compressed, measured on 24 batch games. Nine tests, six in one process and three on a real Postgres database, one of which plays a whole game and reads its cases back through the evaluation reader. In the working tree; not committed or deployed, and a deploy needs `alembic upgrade head` | 2026-11-20 | U8 3.6 gap 7; tracing report 4.5 |
| The trace send at the end of a game runs on a worker thread (`GameSession._send_spans`, `await asyncio.to_thread(flush)`), and its duration is logged per game. The game's task still waits for it, so a game stopped at shutdown has its spans sent before the stop returns; the server's shutdown does one last send after every game's task has ended (`server/app.py::lifespan`). With the trace store unreachable the call took 2.7 to 5.0 seconds for 50 spans and 9.6 to 14.8 seconds for 1,500 (measured locally on 2026-11-20, SDK default timeout of 5 seconds, against an address that refuses and one that accepts and never answers). Two tests, each seen to fail on the code it guards against (`tests/server/test_game_session.py`). In the working tree; not committed or deployed | 2026-11-20 | Row 7; U2 3.7 gap 3; U8 3.6 gap 10 |
| One object per game, `GameModels` (`Agents/llm_factory/game_models.py`), holds the game's model names, the player's key, the stall count and the clients built on the key. The session and the batch runner build it and pass it to the engine in LangGraph's `context`; the context variable `GAME_LLM` is removed. The object refuses pickle and copy. Committed (`81348121`), not deployed | 2026-11-18 | Row 47; U10 Part 4 |
| A provider's error is scrubbed with the game's keys where it is caught, before it is logged or raised, in every model call of a game. Before, a refusal that quoted the key was saved in the game's checkpoint and logged. Found by a test that plants a key and searches every database table. Committed (`e1ca21fb`, `81348121`), not deployed | 2026-11-18 | U10 3.6 gap 1 |
| A restart test on real Postgres: a served game is stopped mid-game, the server object is rebuilt, and the game plays to its end with scripted players (`tests/server/integration/test_restart.py`). It stops the server object in one process; it does not kill a process. Committed (`1f263a3d`) | 2026-11-18 | Row 9; U3 3.8 gap 1 |
| The prompt hash covers every prompt source file, by path (39 of 41; the two left out are test fixtures), and the fingerprint carries a version number (`fingerprint_schema`: 2). Five tests | 2026-11-16 | Row 35; U9 3.1 |
| The fingerprint's backend field is read from the game model's name, so a Claude game is stamped `anthropic`, not `vertex` (`fingerprint_schema`: 3). Four test cases | 2026-11-16 | Row 36; U9 3.1 |
| In the day's discussion, each player's words are rendered inside quotation marks, with a one-line caption under the heading (`_quoted_text` in `Agents/prompts/prompt_formatters.py`, `PUBLIC_RECORD` in `Agents/prompts/layout.py`). Partial protection against a forged game-master announcement: roughly half as many votes moved. The leak checks were corrected to search plain text as well (`tests/leak_test.py`). 10 new tests; a check with no attack found no change in ordinary play | 2026-11-17 | Row 44; U11 3.3 |
| A player's message is rendered into prompt text as one line (`one_line` in `Agents/prompts/prompt_formatters.py`), so a typed line break can no longer forge a line from the game master or another seat. Applied in the discussion, the wolves' chat, the echo gate, the opening filter and the addressing check; the stored message and the game master's own entries are unchanged. 18 tests (`tests/engine/test_transcript_one_line.py`) | 2026-11-17 | Was row 44, first half; U11 3.3 |
| The game's model selection hides both keys from its printed form (`repr=False` on the main key, as the backup key already had). One test | 2026-11-16 | Was row 40; U10 Part 2 |
| The server image is built with the commit id (`GIT_COMMIT` build argument, set as `LANGFUSE_RELEASE`), so hosted traces stop saying "unknown" from the next deploy. Checked in a throwaway build | 2026-11-16 | Row 34; U8 3.6 |
| The Langfuse client is built by a call at start-up (`init_tracing()`), or on first use, where it was built when `Agents/tracing.py` was imported; the release is passed as an argument | 2026-11-16 | U8 Part 4 |
| The per-phase thread pool is one thread per seat, where it was Python's default of 8 | 2026-11-12 | U2 3.7 gap 5 |
| The request helpers in `server/dependencies.py` are `async def`, so they run on the event loop | 2026-11-12 | U2 3.3, Appendix B |
| Three fixes with tests from the earlier walkthroughs, in `Agents/llm_factory/embeddings.py`, `Agents/memory/retrieval/situation_agent.py` and `Agents/turn/echo_gate.py` | 2026-11-11 | U1 |

## Records for the write-up

For the few fixes worth telling on a write-up page as "the design, its problem, the fix". A fix
belongs here when the problem teaches something general, there is a measurement before and after,
and the first design was a reasonable one. Each record holds what the page will need, so the page
can be written without this conversation. Small fixes (the pool of 8, the `async def` helpers)
stay in the Done table only.

### The two library locks (chapter 7 candidate)

- **The first design.** One checkpoint saver and one lesson store, created at start-up and shared
  by every game, each with a pool of four connections. The ordinary way to set up both libraries.
- **The problem.** Each object holds a lock of its own for a whole operation, so four connections
  work as one, and every game queues behind every other. For the store the lock is held across
  the call to the embedding service.
- **How it was found.** By measuring while writing U2, not by an incident: nothing had failed,
  because few games ran at once.
- **Before.** Eight checkpoint saves of 0.2 s each for eight games: 1.6 s, where side by side they
  take 0.2 s. Four lesson lookups with a 1 s embedder: done at 1, 2, 3 and 4 s; with the lock
  removed, all at 1 s. Local, with the database and embedder replaced by fixed delays
  (`measurements/u2_saver_lock.py`, `measurements/u2_store_lock_overlap.py`).
- **Why the lock cannot simply be removed.** It is inside each library.
- **The fix.** The lock belongs to the object, not the pool. So: a saver and a store per game, all
  sharing the two pools, carried by a per-game copy of the compiled graph (0.1 ms and about 4 KiB
  each, `measurements/u2_compile_cost.py`); and for the store, the embedding fetched before the
  lock is taken, because seats of one game look up lessons in the same step.
- **Status.** Chosen to build on 2026-11-12. Not built.
- **Still needed before the page can state it as the design.** The fix built and deployed; the
  same two measurements repeated after it, on the real Postgres saver and store, not stand-ins;
  the commit. That the locks are per object and the pools shareable is read in the library's code,
  not yet run.
- **Detail.** U2 sections 3.5 and 3.7 gap 1; U3 section 3.7.

### The prompt that arrived late (already told in U2 3.1)

- Symptom, first guess, cause and fix are kept apart in U2 section 3.1. Commit `2814776d`
  (2026-10-17). Design record: `frontend/docs/server_client_transport.md` section 8b. The mechanism
  belongs to U5 (`working/u05_seed_notes.md`).

### A test that passed by thread order (U13 candidate)

- **What it claimed.** A human Vigilante's bullet is spent once across a pause and resume.
- **What was wrong with the test, not the engine.** Its scripted players share one random
  generator across threads, so the game played depends on thread order; and it counts shots from
  night records, which the engine drops for a seat that dies the same night.
- **Evidence.** Failed 2 of 10 runs with the pool setting and 4 of 10 without
  (`measurements/u2_diag_vig.py`, `measurements/u2_diag_runs.txt`). The bullet was spent once in
  every run examined.
- **Status.** Test unchanged. Two repairs in `working/u13_seed_notes.md`.
- *2026-11-17 note.* The diagnosis was re-checked and the test repaired (not committed): thread
  order confirmed as the source of the variation, with string hashing ruled out; the bullet was
  spent once in all 70 replays; after the repair, 100 of 100 runs passed, and the test still fails
  under two deliberate double spends. Before-and-after and the reasoning are in
  `vigilante_test/experiment_log.md`.

### What a restart costs (chapter 7 candidate, not ready)

- Findings are in U3 sections 3.6 and 3.8: AI turns of the step in flight are billed again, and
  the log and the engine can disagree about a line. Both are read in code or measured on a small
  stand-in graph (`measurements/u3_kill_resume_toy.py`); neither is reproduced on the real server.
  No fix chosen. Not a story until one is reproduced and fixed.
