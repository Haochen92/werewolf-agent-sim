# S2. The session and the human turn: report plan

*Written 2026-11-18. Gathered material and a proposed narrative, awaiting the owner's review.
Nothing here is page copy. The format is defined in [../README.md](../README.md), "The format of a
plan file".*

**What this plan covers.** How the server pauses the game graph for a human seat and delivers the
human's answer back to it; the game session object that holds a running game in memory; the turn
clocks and what happens when a human goes quiet; the early announcement of a human's turn; what a
restart costs a game that is waiting on a human; and the known limits. Restart recovery of AI-only
work, the thread pools and the deploy procedure belong to report A; this plan names them only where
a decision here depends on them.

**How the material was gathered.** I read the sources named below and checked a few facts against
git and the code on 2026-11-18. Where a fact comes from my own check and not from a record, the
block says so. The stage of a decision is taken from the records; where the deploy log does not
name a commit, the stage says which deployed image first contains it by git ancestry.

---

# Part 1: the gathered material

## 1.1 The requirements

These are my restatement of what U5 Part 3 and `seat_continuity.md` §1 say the design must do. No
record lists them as requirements in this form.

| # | Requirement |
|---|---|
| R1 | A human seat is asked the same questions as an AI seat, and its answer passes the same legality checks. |
| R2 | A question that is waiting for a human is still open after the server restarts. |
| R3 | A human's answer reaches the paused game once, and only as the answer to that seat's open question. |
| R4 | Resuming the paused step must not repeat, change or re-send what the AI seats already did in that step. |
| R5 | A human sees their prompt as soon as the engine has decided to ask them, not when the whole step has ended. |
| R6 | One absent human must not hold the other humans' game for long, and a table with nobody connected must not spend model calls. |
| R7 | A game with one human seat must not play on while that player is away. |
| R8 | Games that everyone has abandoned must not pile up. |

## 1.2 The decisions

Twelve decisions. Each block uses the README's eight fields. "Considered at the time" is used only
where a dated record shows the alternative was weighed when the decision was made; "listed in the
note" means only an engineering note (written in November 2026) names it.

### D1. A human's turn is a LangGraph `interrupt()` inside the same turn pipeline as an AI seat

| Field | Content |
|---|---|
| Decision | A human seat goes through the same pipeline as an AI seat (build the input, obtain a decision, validate it, apply it). Where an AI seat calls a model, a human seat calls `interrupt()`, which saves the pause and its question in the game's checkpoint. The answer is reshaped into the form of a model's decision and validated the same way. |
| Chosen over | **Considered at the time (2026-10-06):** a human node that announces itself and then blocks on the session's answer, with no `interrupt()`. This was weighed when the early announcement was designed (D7), seven weeks after the interrupt was first used, not when the interrupt was first chosen. No record shows what was weighed when the interrupt was first chosen. |
| Reason | Every turn already ends at a node boundary with a checkpoint, so the graph could pause for a human without a redesign; and one resolution path means both kinds of seat face the same legal actions (orchestration report, decision 11). On 2026-10-06 the blocking option was rejected because "the interrupt is what makes a human turn durable" and because the command-line driver and every human-in-the-loop test are written against it (`server_client_transport.md` §8b). |
| Cost | Code before the interrupt runs again on every resume, so it must be safe to repeat (U5 §1.2). A human's free text has no speech-act tags, so a separate model call tags it (orchestration report, decision 11). The interrupt is what makes the AI siblings of a nested step run again (D6). |
| Rests on | Judgment. |
| Origin | Not dated in a repository record. The orchestration report gives decision 11 without a date. The command-line human-in-the-loop driver that first used the interrupt is described only in the assistant's memory notes (built 2026-07-26), not in the repository; see hole H11. |
| Stage | Deployed (the server has served human seats since the first deploy, 2026-08-21, per the deploy log). |
| Where it is written | [U5 §3.2](../../_study/engineering_notes/05_durable_execution_and_human_in_the_loop.md#32-a-human-turn-from-start-to-finish); [orchestration report, decision 11](../../gameplay/orchestration/report.md#decision-11); [`server_client_transport.md` §8b, option 2](../../../frontend/docs/server_client_transport.md) |

### D2. A waiting game is kept as a checkpoint plus a task in the server's memory, in one process

| Field | Content |
|---|---|
| Decision | Each running game has one `GameSession` object in the server process. It drives the engine, sends events to viewers, and holds each human seat's open question and answer slot. While a human thinks, the game's task stays alive in memory, waiting; the pause is also saved in the Postgres checkpoint, which is what survives a restart. This is design A of U5 §1.1 ("persist, and keep the task"). |
| Chosen over | **Considered at the time (2026-08-12):** distributing the games to workers that run the graph loops and publish events through a broker, with "cross-process resume for the human turn" named as one of its new costs (`server_design_notes.md` §5b). **Listed in the note:** releasing the task while the game waits and resuming on any worker from a queue; a managed durable-execution service (U5 Part 4 and Part 5; `u05_seed_notes.md`). |
| Reason | §5b (2026-08-12): neither durability of the record nor distribution of the machines was "needed at demo scale", and the event-log contract would make a later move to workers invisible to the client. U5 Part 4: "For a few games on one server, a checkpoint plus a waiting task is the simplest adequate choice." U5 Part 5: workers are not built because "One server holds the games today, and where that stops being true has not been measured." |
| Cost | The architecture is single-process: a second process cannot take over a wait, because the answer must reach the process whose memory holds the slot. A waiting game holds its task, slots and clocks in memory for up to 24 hours. Answers, clocks and the turn cache are lost on a restart (D12). (U5 §3.3 and §3.6, gap 1.) |
| Rests on | Judgment. The capacity at which this stops being enough is not measured (improvements row 8). |
| Origin | 2026-08-12, `server_design_notes.md` §5b. The session was built 2026-08-18 (commit `42854d75`: "One session per game drives graph.astream on the loop"). The registry that holds only live games was ruled 2026-09-11 (§11). |
| Stage | Deployed. |
| Where it is written | [U5 §3.3, Part 4, Part 5](../../_study/engineering_notes/05_durable_execution_and_human_in_the_loop.md#33-what-is-persisted-and-what-exists-only-in-memory); [`u05_seed_notes.md`](../../_study/engineering_notes/working/u05_seed_notes.md) ("Split GameSession by its three jobs", "The trade, for the interview"); [`server_design_notes.md` §5b, §10, §11](../../../frontend/docs/server_design_notes.md) |

### D3. One write-once Future per waiting seat; the game resumes once, with every answer of the step

| Field | Content |
|---|---|
| Decision | When the engine pauses for a human seat, the session creates a write-once asyncio Future for that seat. The answer route fills it. The game's task waits on all open Futures with `gather` and then resumes the engine with one command: a bare value for a single seat, or a mapping keyed by interrupt id when several seats were asked in the same step. |
| Chosen over | **Considered at the time (2026-08-19):** the first runtime's single queue, `_resume_q`, for one human seat (commit `42854d75`, 2026-08-18; the 2026-08-08 ruling in `server_design_notes.md` §5 also names "asyncio.Queue resume"). It was replaced the next day. **Listed in the note:** an asyncio Event or Condition (the owner's Heptabase card; `u05_seed_notes.md` says neither was ever in the code); resuming the engine once per answer (U5 Part 4). |
| Reason | Per-seat Futures: "a parallel superstep (night fan-out, day votes) can interrupt for several human seats at once" (commit `30f8a9ac`). Why a Future is created by hand at all: the answer arrives as a new request handled by a different task, and only the game's own rules link "a turn for seat 4 of game A" to the waiting task (`u05_seed_notes.md`). Why one resume for the whole step rather than one per answer: **not recorded**. U5 Part 4 gives the benefit as "one resume for the group" but no dated record shows the per-answer option was weighed. |
| Cost | Answers already given sit in memory until the last human of the step answers; a restart in that window loses them and every seat is asked again (U5 §3.5, "Check"; Part 4). |
| Rests on | Judgment. |
| Origin | 2026-08-19, commit `30f8a9ac` ("per-seat interrupt parking + write-once futures batch resume"), the day of the first two-human game. |
| Stage | Deployed (contained in the 2026-08-24 image `8efbc32`, by git ancestry). |
| Where it is written | [U5 §3.2, Part 4](../../_study/engineering_notes/05_durable_execution_and_human_in_the_loop.md#how-does-the-server-find-the-right-answer-slot); [`u05_seed_notes.md`](../../_study/engineering_notes/working/u05_seed_notes.md), "The future a parked seat waits on"; code: `server/game/game_session.py::park`, `::submit_turn`, `::_collect_answers` |

### D4. An answer is matched to its seat, and the seat is crossed off before the answer is handed over

| Field | Content |
|---|---|
| Decision | The answer route proves the seat from its cookie, looks the seat up among the seats that owe an answer, deletes that entry, and then fills the seat's Future. Nothing is awaited between the check and the hand-over, so a second copy of the request finds nothing owed and gets 409. The answer carries no id of the question it answers. |
| Chosen over | **Listed in the note:** the browser sends back the number of the "your turn" event it is answering, and the server refuses an answer that names a different question (U4 §3.7 gap 1; improvements row 20). The 2026-10-15 multiplayer audit recorded the gap ("a submit does not say which request it answers") under "Left", with no reason and no alternative weighed. |
| Reason | Crossing off first: it is the duplicate guard, so a second POST "bounces before it can hit the write-once set_result" (commit `30f8a9ac`). Matching by seat rather than by question: **not recorded**. One later constraint is recorded: since 2026-10-06 the interrupt id cannot serve as the question id, because it does not exist yet when "your turn" is sent (U5 §3.2). |
| Cost | A retry of an earlier answer that arrives after the same seat has been asked something new is accepted as the answer to the new question. Read in the code, not reproduced (U4 §3.7 gap 1). The turn clock, by contrast, checks the question by identity (D8), so the two halves of the same turn use different matching rules. |
| Rests on | Judgment for the duplicate guard. The seat-only match has nothing recorded behind it. |
| Origin | 2026-08-19, commit `30f8a9ac`. |
| Stage | Deployed. The fix is open, sized "Small" (improvements row 20). |
| Where it is written | [U4 §3.3 and §3.7 gap 1](../../_study/engineering_notes/04_delivery_and_idempotency.md#33-a-request-that-arrives-twice); [U5 §3.2](../../_study/engineering_notes/05_durable_execution_and_human_in_the_loop.md#how-does-the-server-find-the-right-answer-slot); [multiplayer audit, "Accepted or left"](../../../frontend/docs/multiplayer-audit-2026-10-15.md#accepted-or-left); [improvements row 20](../../_study/engineering_notes/improvements.md#open) |

### D5. The server reads each interrupt once, at the root, and its vote tally keeps each voter's latest ballot

| Field | Content |
|---|---|
| Decision | The server acts only on the copy of an interrupt that arrives at the root of the stream, and ignores the copies labelled with a subgraph. Its own vote tally is last-write-wins per voter, so when the engine re-runs a vote step the tally ends up with the ballots the engine keeps. |
| Chosen over | **Considered at the time (2026-08-19):** listening to the child copies only, rejected because an interrupt raised in the top-level graph has no child copy (challenges §1). Keeping the first ballot per voter, which was built after a wrong first diagnosis and made the next test game fail in the opposite direction (challenges §2). |
| Reason | Root copy: it "always exists, exactly once, at any depth" (challenges §1). Last-write-wins: a captured tape of a failing game, and the engine's own game-master recap, showed that the engine discards the AI ballots cast before the pause and keeps only the re-run's ballots (challenges §2). |
| Cost | Anything streamed before a human-caused pause in the same step is provisional until the step completes; the server must treat the stream as able to repeat and contradict itself (challenges §2). |
| Rests on | Incident: the first two-human game stopped at a vote on 2026-08-19. |
| Origin | 2026-08-19, commit `e4fbcfd1`. |
| Stage | Deployed (in `8efbc32`, 2026-08-24, by git ancestry). |
| Where it is written | [`server_encountered_challenges.md` §1, §2](../../../frontend/docs/server_encountered_challenges.md); [U5 §3.1](../../_study/engineering_notes/05_durable_execution_and_human_in_the_loop.md#31-why-the-design-matters-a-real-voting-failure) |

### D6. The nested phase wiring stays; AI turns are cached so a resume replays them, and human turns go through an uncached copy

| Field | Content |
|---|---|
| Decision | The day and the wolves' night stay as subgraphs, and LangGraph 1.1.10 re-runs the paused step's AI turns when a pause inside a subgraph is resumed (cause corrected 2027-01-01). Those AI turn nodes carry a result cache, so the re-run returns the recorded answer without a model call. Human seats are routed to an uncached copy of the same node. The cache key is built from the values of the turn's input (canonical JSON), and since 2026-10-26 it includes the game id. Entries last six hours. |
| Chosen over | **Considered at the time (2026-08-19):** making the day and pack phases subgraph nodes that LangGraph manages directly, so a resume continues only the paused turn; its cost was named as "redesigning how the privacy boundary is enforced", and "We chose a cheaper route instead" (challenges §3). **Default:** the cache's own key, a pickle hash of the input, which nobody chose and which never hit (challenges §5). |
| Reason | The wrapper node builds each subgraph's input by hand, and that is where the code controls what each seat may know (challenges §3). A cache on a node that can pause crashed this LangGraph version on resume, and a human's answer is not a function of the input (challenges §4; still so on LangGraph 1.2.14, probed 2026-10-07, orchestration decision 12). Six hours: the cache "must outlive a slow human's thinking time and it doubles as the memory bound" (challenges §4). Values in the key: an input read back from the checkpoint is equal in value but not byte-for-byte equal, so the default key missed exactly when it was needed (challenges §5). Game id: two games with an identical day-1 opening input shared one answer (commit `fd07c0f8`). |
| Cost | The cache is in process memory, so after a restart the AI turns of the paused step are called and billed again (U3 gap 3; improvements row 11). Two nodes for each cached turn kind. Nothing outside the input is in the key, so a game that switches to its rescue model mid-step would be given an answer recorded from the main model (U4 §3.2). |
| Rests on | Incident and measurement. Incident: every human vote had re-billed about 8 AI vote calls (challenges §3); cross-game replay in game `51226f24` on 2026-10-17. Measurements: a lab test showing equal payloads with different default keys; 20 ballots replayed from cache in the verification game (17 day votes, 3 wolf kill votes, 2026-08-19); 7 of 66 pairs among 12 dealt games had colliding opening keys (offline); a toy graph showing a finished turn runs once in the main graph and twice inside a called subgraph (2026-10-26). |
| Origin | 2026-08-19, commit `d06d7179`; game id added 2026-10-26, commit `fd07c0f8`. |
| Stage | Deployed. The game-id fix was deployed 2026-10-26 (image `2ecec0cc`); "Not yet run on this build: a served game" (deploy log). |
| Where it is written | [`server_encountered_challenges.md` §3–§5](../../../frontend/docs/server_encountered_challenges.md); [orchestration report, decision 12 and "The cross-game cache bug"](../../gameplay/orchestration/report.md#decision-12); [U4 §3.2](../../_study/engineering_notes/04_delivery_and_idempotency.md#32-a-step-that-runs-again); [deploy log, 2026-10-26](../../../frontend/docs/deploy_log.md#2026-10-26); the write-up's chapter 1 depth page `writeup/1_game_design_orchestration/human_in_the_loop/cache_key.md` |

### D7. A human's turn is announced at the start of its step; the interrupt that ends the step adopts the question

| Field | Content |
|---|---|
| Decision | The routing edge that fans a parallel step out writes a `human_turn_opened` chunk for each human turn in it, carrying the seat, role, phase, day and the exact legal targets. The session opens the question and starts the clock at once, and the browser is sent "your turn". An answer that arrives early waits in the seat's Future. When the interrupt reaches the server at the end of the step, the session attaches its id to the question already open and sends no second prompt. The interrupt is still the only point where the graph takes the answer. |
| Chosen over | **Considered at the time (2026-10-06):** (1) humans first, then agents, as two steps: built (commit `72ba5b2b`) and reverted the same day (`965b6715`); (2) a blocking human node with no interrupt (see D1). |
| Reason | A LangGraph interrupt in a parallel step nested inside a subgraph reaches the root stream only when that inner step ends, so the human's prompt arrived after every AI seat in the step had finished (§8b; measured in commit `2814776d`). Option 1 rejected: "the agents now wait on the human, so the vote takes human time plus agent time", and a human healer would hold up the pack (§8b). |
| Cost | The question is built twice from the same state, once for the announcement and once inside the step; the design relies on both giving the same legal targets, and no test compares them (U5 §3.2, "read in the code"). A repeated announcement is dropped by the (player, day, phase) key (§8b), as a safeguard (corrected 2027-01-01: a router does not run again on a resume in small graphs on 1.1.10). The interrupt id cannot be the question id sent to the browser (D4). Whether a re-run router can open a question that then gets no pause is not traced (U5 Appendix B, "Not established"). |
| Rests on | Incident and measurement. Incident: on 2026-10-17 a human wolf's skill-turn prompt waited for the other wolf's model call (U2 §3.1). Measurement: commit `2814776d` measured the nesting behaviour on LangGraph 1.1.10 with the server's stream settings. The original 2026-10-06 problem is described in §8b and in commit `72ba5b2b`, but neither names a game or a date on which it was seen (hole H10). |
| Origin | 2026-10-06, commit `84328b79`; design record `server_client_transport.md` §8b. Extended to the day's rounds on 2026-10-07 and to the pack's skill turns on 2026-10-17 (`2814776d`). |
| Stage | Deployed. The 2026-10-17 extension is named in the deploy log (image `ea1c3176`). The 2026-10-06 commit is not named there; it is contained in the 2026-10-11 image `74d8206b`, by git ancestry. |
| Where it is written | [`server_client_transport.md` §8b](../../../frontend/docs/server_client_transport.md); [U5 §3.2, "Detail: why the server announces human turns early"](../../_study/engineering_notes/05_durable_execution_and_human_in_the_loop.md#detail-why-the-server-announces-human-turns-early); [U2 §3.1](../../_study/engineering_notes/02_concurrency_models.md#31-the-prompt-that-arrived-late); [`u05_seed_notes.md`](../../_study/engineering_notes/working/u05_seed_notes.md), "When a nested step's prompt reaches the server"; [improvements, "The prompt that arrived late"](../../_study/engineering_notes/improvements.md#the-prompt-that-arrived-late-already-told-in-u2-31) |

### D8. At a table with two or more humans, a turn left unanswered for 120 seconds is played by the seat's own AI

| Field | Content |
|---|---|
| Decision | When a human seat is asked a question at a table with more than one human seat, a 120-second clock starts. When it runs out, the server submits the answer "delegate" through the same validated route as a real answer, and the seat's own AI agent plays that one turn with what the seat knows. The clock is tied to the exact question it was started for, so a clock that rings after the seat has been asked something new stops quietly. A table with one human seat has no clock. |
| Chosen over | **Considered at the time (2026-08-20):** a table of scripted defaults, one per kind of turn (pass the discussion, abstain from the vote, a random legal target where one is required). It was "discarded first" because wolf night-talk cannot be passed under the game's rules, so the table would have had to weaken that rule or put canned words in an absent wolf's mouth (`server_design_notes.md` §7). |
| Reason | Delegation is legal for every kind of turn and reuses the AI path's retries, backup model, technical pass and billing; "About thirty lines of code" (§7). Tying the clock to the question: otherwise "the new question loses its window" (commit `80fa0e2d`). No clock for a solo game: "nobody is held hostage" (commit `80fa0e2d`); "leave for lunch mid-turn and the game is simply paused for you; nobody minds" (§7). Why 120 seconds: **not recorded**. |
| Cost | Delegated turns cannot be told from AI play by the rest of the table (§7 calls this "by design"). If a future turn type made delegation illegal, the timer design breaks (§7). A connected solo player who stops answering is never timed out (D10, D11). |
| Rests on | Judgment. The value 120 s rests on nothing recorded. |
| Origin | 2026-08-20, `server_design_notes.md` §7; commit `80fa0e2d`. |
| Stage | Deployed (in `8efbc32`, 2026-08-24, by git ancestry). |
| Where it is written | [`server_design_notes.md` §7](../../../frontend/docs/server_design_notes.md); [`seat_continuity.md` §4, §8](../../../frontend/docs/seat_continuity.md); [U5 §3.4](../../_study/engineering_notes/05_durable_execution_and_human_in_the_loop.md#34-what-happens-when-a-player-disappears); code: `server/game/seat_clocks.py` |

### D9. Presence decides: a disconnected seat gets 30 seconds; at expiry the turn is delegated if any human is connected, and the game parks if nobody is

| Field | Content |
|---|---|
| Decision | A waiting seat with no open stream has its deadline cut to 30 seconds from the ask or from the drop, whichever is later; reconnecting restores the original deadline. The deadline is fixed from the ask, and absence never extends it. At expiry the server checks whether any human seat has a stream open: if so, the turn is delegated (D8); if not, the game parks, which means the delegate is not submitted and the question stays open, with no model calls. The first human to reconnect gives every waiting seat a fresh 120 seconds. Since 2026-10-15, a seat whose AI has played two of its turns in a row while it had no connection is taken to have left, and its next questions are delegated at once until it reconnects. |
| Chosen over | **Considered at the time (2026-09-09),** all in `seat_continuity.md` §8: a whole round of delegations before parking; delegating the instant the socket drops; a host with special standing; a `paused` status; pausing the clock during absence. The 2026-10-15 rule has no alternative recorded. |
| Reason | Presence: "an empty table played itself to completion on the server's tokens" (commit `5584f799`). 30 s: long enough for a browser retry, a phone changing networks and the heartbeat lag, short enough that one closed tab does not cost the table two minutes on every turn of that seat (§4). Deadline not paused: it "would favour the one person who is not there over everyone who is" (§4). Parking needs no new machinery because a parked game and a game that survived a restart are the same state (§6). Two turns: a friend who had gone held the table 30 s on every one of their turns (audit finding 5). Why two turns rather than another number: **not recorded**. |
| Cost | Presence is read at the moment of expiry, so a seat that reconnects at 25 s and drops at 29 s counts as absent (§5). A seat taken to have left loses its 30 s until it reconnects. |
| Rests on | Measurement for the 30 s: on 2026-09-09, through Cloudflare and Caddy, a scripted client killed mid-stream was noticed after 1.0 s once and 10.1 s twice (§4). Incident for presence (the empty table; no date or game recorded, hole H9). For the two-turn rule, a finding of the 2026-10-15 audit, which was a code scan (hole H7). |
| Origin | 2026-09-09, owner ruling, `seat_continuity.md` (commit `5584f799`); two-turn rule 2026-10-15 (commit `ff1368f5`). |
| Stage | Deployed. The 2026-09-09 commit is in the 2026-09-15 image `db6628c` by git ancestry; the two-turn rule was deployed 2026-10-17 (`c00ec36c`, audit header). |
| Where it is written | [`seat_continuity.md` §3–§6, §8](../../../frontend/docs/seat_continuity.md); [multiplayer audit, finding 5](../../../frontend/docs/multiplayer-audit-2026-10-15.md#a-friend-who-left-held-every-one-of-their-turns-finding-5); [U5 §3.4](../../_study/engineering_notes/05_durable_execution_and_human_in_the_loop.md#34-what-happens-when-a-player-disappears); code: `server/game/seat_clocks.py` (module docstring and constants) |

A smaller rule belongs with D8 and D9 and needs one line in a report: time a seat spends waiting for
its agent to draft a line is given back to its clock, capped at 20 seconds a draft (since
2026-09-30) and 3 drafts a turn (since 2026-09-17); since 2026-10-15 a draft is counted before the
model is asked (`seat_continuity.md` §4; audit finding 4).

### D10. A game with one human seat stops reading the engine while its player is away

| Field | Content |
|---|---|
| Decision | After each chunk of engine output, a game with one human seat checks whether that player has been dealt, is alive and has no stream open. If so, the game's task stops reading the engine's output and waits until that player's browser connects again. The engine finishes the step it is in and does not start the next. There is no grace period. A dead player is not waited for. A suspended game counts as parked for the sweeper (D11). |
| Chosen over | **Not recorded.** No record names an alternative. |
| Reason | Between the player's turns the agents played on, so a solo player who stepped away came back to whatever the table had done without them (`seat_continuity.md` §5b). No grace period: a short drop costs nothing, because the step in flight runs either way; the 30 s grace of D9 exists because a timer there decides between waiting and delegating, and here nothing is decided (§5b). |
| Cost | The smallest unit that can be held back is one engine step, and a whole day's talk up to the player's next turn is one step, so the day's talk still runs on to that turn (§5b). |
| Rests on | Incident: in live testing a player was killed while their phone slept for two minutes (commit `9f4c21a7`). |
| Origin | 2026-10-11, owner ruling, `seat_continuity.md` §5b; commit `9f4c21a7`. |
| Stage | Deployed. Not in the 2026-10-11 image; first contained in the 2026-10-14 image `d41b1c0c`, by git ancestry. The deploy log does not name it. |
| Where it is written | [`seat_continuity.md` §5b](../../../frontend/docs/seat_continuity.md); [`u05_seed_notes.md`](../../_study/engineering_notes/working/u05_seed_notes.md), "A solo game waits for its absent player"; [U5 §3.4](../../_study/engineering_notes/05_durable_execution_and_human_in_the_loop.md#34-what-happens-when-a-player-disappears); code: `server/game/game_session.py::_wait_for_absent_player` |

### D11. A sweeper drops a parked game once its wait is 1 hour old (one human) or 24 hours old (several), if nobody is connected at that moment

| Field | Content |
|---|---|
| Decision | A background task runs every 60 seconds and marks as `dropped` (an existing status, reused) any game parked on a human question, or suspended (D10), whose wait is older than 1 hour for a solo game or 1 day for a multi-human game, provided no human stream is open at that moment. The age of the wait is restored from the game row's last update across a restart. |
| Chosen over | **Considered at the time (2026-09-09):** a wall-clock idleness rule ("no human for an hour"), rejected because most games last ten minutes and four to five rounds, so it would never fire before the game finished (`seat_continuity.md` §8). |
| Reason | Recovery revives every running row on each boot, so abandoned games accumulated: "eleven did, in the first three weeks" (§7; commit `c8a9b336`). The presence condition: "a solo player sitting on an open tab is never swept out from under them" (§7). Why 1 hour and 24 hours: **not recorded**. |
| Cost | A solo player who is connected but idle is never dropped, and has no turn clock either, so that game can wait indefinitely (U5 §3.6 gap 4; improvements row 26). Deleting dropped rows and their checkpoints is a separate ruling not yet made (§7). |
| Rests on | Incident (the eleven accumulated games). The two values rest on nothing recorded. |
| Origin | 2026-09-09, `seat_continuity.md` §7; commit `c8a9b336`. |
| Stage | Deployed (in the 2026-09-15 image `db6628c`, by git ancestry). |
| Where it is written | [`seat_continuity.md` §7, §8](../../../frontend/docs/seat_continuity.md); [U5 §3.4](../../_study/engineering_notes/05_durable_execution_and_human_in_the_loop.md#34-what-happens-when-a-player-disappears); code: `server/housekeeping/sweeper.py::is_expired`, `server/config.py` |

### D12. After a restart, a waiting game is asked its question again with a fresh 120 seconds; answers given and deadlines are not saved

| Field | Content |
|---|---|
| Decision | Recovery reads the paused questions from the checkpoint and opens each again in memory with a fresh answer slot and a fresh 120-second clock. No new "your turn" event is written; the reconnecting browser is shown the original from the event replay. A human answer accepted before the restart but not yet part of a checkpoint is lost, and the player is asked again. The turn deadline is not saved. |
| Chosen over | **Listed in the note:** saving the answer before replying "accepted" (U5 §3.6 gap 2); saving the deadline with the game's row (gap 3; improvements row 25). No dated record shows either was weighed. |
| Reason | Losing an accepted answer: the 2026-10-15 audit lists "a vote answered just before a restart is asked again" as "Accepted (owner): a question asked again is answered again" (finding 12). Not saving the deadline: **not recorded**. Re-parking needs no separate pause machinery because "a park is restart-shaped" (`seat_continuity.md` §6). |
| Cost | A restart gives a waiting seat 120 seconds again. The AI seats of the paused step are called and billed again, because the turn cache was in memory (D6). A key-funded game is rebuilt without its key and waits for a seat holder to enter it (report A / E). A crash between the "your turn" event save and the checkpoint save could give one question a second event number; read in the code, not reproduced (U5 §3.5). I confirmed in the code on 2026-11-18 that `Translator.hydrate` does not rebuild the set of announced turns, which is the step U5 §3.5 relies on. |
| Rests on | Judgment (the audit's acceptance). The recovery tests use a stand-in graph and an in-memory database; the real path was checked by hand (U5 §3.5, "Evidence limit"). That a pause inside a called subgraph appears in the top-level saved state was measured on a toy graph with LangGraph's in-memory saver on 2026-11-12 (`u3_nested_interrupt_state.py`; U3 Appendix B), not on Postgres with the real engine (U5 gap 5). |
| Origin | Recovery of a parked game built 2026-08-20 (`seat_continuity.md` §1, mode 3). The acceptance of lost answers: 2026-10-15 (audit finding 12). |
| Stage | Deployed. Both listed fixes are not built (improvements row 25 is open, sized "Small"). |
| Where it is written | [U5 §3.5, §3.6](../../_study/engineering_notes/05_durable_execution_and_human_in_the_loop.md#35-restart-recovery-the-actual-sequence); [`seat_continuity.md` §6](../../../frontend/docs/seat_continuity.md); [multiplayer audit, "Accepted or left"](../../../frontend/docs/multiplayer-audit-2026-10-15.md#accepted-or-left); [`u3_nested_interrupt_state.py`](../../_study/engineering_notes/measurements/u3_nested_interrupt_state.py); [improvements rows 9, 11, 25](../../_study/engineering_notes/improvements.md#open) |

### Summary of the twelve

| | Reason recorded | Alternative considered at the time | Origin dated |
|---|---|---|---|
| D1 interrupt | Yes | Yes, but only later (2026-10-06) | No (H11) |
| D2 one process | Yes | Yes (2026-08-12) | Yes |
| D3 Futures, one resume | Partly: the batch resume has none | Yes (the queue it replaced) | Yes |
| D4 match by seat | Partly: the seat match has none | No | Yes |
| D5 root copy, latest ballot | Yes | Yes | Yes |
| D6 cache and twins | Yes | Yes | Yes |
| D7 early announcement | Yes | Yes | Yes |
| D8 delegate after 120 s | Partly: 120 s has none | Yes | Yes |
| D9 presence, 30 s, two turns | Partly: "two" has none | Yes, except the two-turn rule | Yes |
| D10 solo suspension | Yes | No | Yes |
| D11 sweeper | Partly: 1 h and 24 h have none | Yes | Yes |
| D12 restart re-asks | Partly: the deadline has none | No | Yes |

## 1.3 Incidents and measurements

| Date | What happened or was measured | Record | Supports |
|---|---|---|---|
| 2026-08-19 | Every interrupt arrived once per nesting level (twice, or three times two levels deep) | [challenges §1](../../../frontend/docs/server_encountered_challenges.md) | D5 |
| 2026-08-19 | The first two-human game stopped at a vote: the server's tally said player_5 was lynched, the engine said nobody. The first fix (keep the first ballot) failed the next game the other way | [challenges §2](../../../frontend/docs/server_encountered_challenges.md); U5 §3.1 | D5, D6 |
| 2026-08-19 | Every human vote had re-billed about 8 AI vote calls, also in solo games | [challenges §3](../../../frontend/docs/server_encountered_challenges.md) | D6 |
| 2026-08-19 | The cache had zero hits; a lab test showed a checkpoint round-trip changes the default key. After the fix, a verification game replayed 20 ballots from cache (17 day votes, 3 wolf kill votes) | [challenges §5](../../../frontend/docs/server_encountered_challenges.md) | D6 |
| Not dated (before 2026-09-09) | An empty table played itself to completion on the server's tokens | commit `5584f799` | D9 |
| 2026-09-09 | A dropped connection was noticed after 1.0 s once and 10.1 s twice (through Cloudflare and Caddy) | [`seat_continuity.md` §4](../../../frontend/docs/seat_continuity.md); `seat_clocks.py` comment | D9 |
| By 2026-09-09 | Eleven abandoned games accumulated in the first three weeks | [`seat_continuity.md` §7](../../../frontend/docs/seat_continuity.md); commit `c8a9b336` | D11 |
| 2026-10-06 | A human's vote prompt arrived after the agents' ballots; the humans-first step was built and reverted the same day | [`server_client_transport.md` §8b](../../../frontend/docs/server_client_transport.md); commits `72ba5b2b`, `965b6715` | D7 |
| 2026-10-11 | In live testing a solo player was killed while their phone slept for two minutes | commit `9f4c21a7`; [`seat_continuity.md` §5b](../../../frontend/docs/seat_continuity.md) | D10 |
| 2026-10-15 | Multiplayer audit (two read-only code scans): finding 5, a departed friend holds every turn 30 s; finding 12, an answer before a restart is asked again (accepted); a submit does not name its request (left) | [multiplayer audit](../../../frontend/docs/multiplayer-audit-2026-10-15.md) | D9, D12, D4 |
| 2026-10-17 | A human wolf's skill-turn prompt waited for the other wolf's model call; the nesting behaviour was measured on LangGraph 1.1.10 | commit `2814776d`; [U2 §3.1](../../_study/engineering_notes/02_concurrency_models.md#31-the-prompt-that-arrived-late) | D7 |
| 2026-10-17 | Game `51226f24` replayed at `player_9` the failed opening of game `14926d10`, played nine minutes earlier on another model. Offline: 7 of 66 pairs among 12 dealt games had colliding opening keys | [orchestration report, "The cross-game cache bug"](../../gameplay/orchestration/report.md#decision-12); commit `fd07c0f8` | D6 |
| 2026-10-26 | Toy graph, no model: a finished turn ran once across a pause in the main graph and twice inside a called subgraph | [orchestration report, "Human seats"](../../gameplay/orchestration/report.md) | D6 |
| 2026-11-12 | Toy graph with the in-memory saver: a pause inside a called subgraph is visible in the main graph's saved state (re-run, same result, per U3 Appendix B; the script saves no output file) | [`u3_nested_interrupt_state.py`](../../_study/engineering_notes/measurements/u3_nested_interrupt_state.py) | D12 |

## 1.4 Holes: questions for the owner

**Reasons not recorded**

- **H1.** Why 120 seconds for a connected seat? `seat_continuity.md` §4 calls it "unchanged" from
  2026-08-20, and neither §7 of the design notes nor commit `80fa0e2d` gives a reason.
- **H2.** Why 1 hour (solo) and 24 hours (several humans) for the sweeper? Commit `c8a9b336` and
  `seat_continuity.md` §7 give the values without a reason.
- **H3.** Why does a seat count as gone after two missed turns, and not one or three?
- **H4.** Why is an answer matched to its seat and not to its question? Was this a decision in
  August, or an omission found later? The 2026-10-15 audit put it under "Left" with no reason.
  The clock already checks the question by identity (D8), so the same server uses both rules.
- **H5.** Why does the game resume once with every answer of the step, and not once per answer?
  Was resuming per answer considered, or does LangGraph require all interrupts of a step to be
  answered together? Nothing in the records says which.
- **H6.** Was leaving the turn deadline out of the saved state a decision or an omission?

**Sources that disagree**

- **H7.** U5 §3.4 says the two-turn rule came from "a multiplayer test on 2026-10-15, [where] a
  friend who had left held every one of their turns for 30 seconds". The audit's header says it
  was "Two read-only scans" and "Nothing was run on a device or in a real four-human game". So the
  finding appears to be a code-reading finding, not an observed incident. Which is correct? If the
  audit is, U5 §3.4 needs a correction.
- **H8.** Is a connected-but-idle solo game a limitation or the intended behaviour?
  `seat_continuity.md` §7 states it as intended ("a solo player sitting on an open tab is never
  swept out from under them"), and the 2026-08-20 ruling says a solo game "may wait forever". U5
  §3.6 gap 4 and improvements row 26 list it as a limitation with a fix. A report has to say which.

**Dates and events that are not recorded**

- **H9.** When, and in which game, did "an empty table play itself to completion on the server's
  tokens" (commit `5584f799`)? A report would cite it as the incident behind presence-gated parking.
- **H10.** Was the 2026-10-06 problem (a human's vote prompt arriving after the agents' ballots)
  seen in a game, and if so, which and when? §8b states the problem without an observation.

**Origin and ownership**

- **H11.** The first use of `interrupt()` for a human seat was the command-line human-in-the-loop
  driver. The only description I found of it is in the assistant's memory notes (built 2026-07-26,
  with a punch list that already named "timeout → agent fallback" as the intended policy). No
  repository record covers it; `docs/` and `frontend/docs/` contain no punch list. Should the
  report cite that origin, and is there a record to cite?
- **H12.** Which of these rulings were the owner's? The records name the owner for 2026-09-09
  (D9), 2026-10-11 (D10), the 2026-10-17 skill-turn announcement (D7) and the audit's acceptances
  (D4, D12). The 2026-08-19 decisions (D3 to D6), the 2026-08-20 delegate ruling (D8) and the
  2026-10-06 announcement design (D7) do not say who decided. The treatment map asks for this
  before drafting ("Decision ownership to confirm").

**Stage**

- **H13.** The deploy log does not name the 2026-10-06 announcement, the solo suspension or the
  August decisions; their stages above come from git ancestry. Is that acceptable support, or
  should the report say "committed; contained in the image deployed on <date>"?
- **H14.** No test compares the targets in the early announcement with the targets the node
  accepts (U5 §3.2). Is that an accepted risk to state, or a test to add before the report?

---

# Part 2: the proposed narrative

**What the report exists to establish.** A human seat in this server is a LangGraph pause saved in
the game's Postgres checkpoint, plus a task and one answer slot per seat held in one process's
memory. Almost every rule around it (how answers are read and collected, when the prompt is shown,
what happens when a person goes quiet) was added after a dated game or audit showed the previous
version failing; three of the timing values and the seat-only answer match have no recorded reason.

**Version line.** The report would state the server image deployed on 2026-10-26 (`2ecec0cc`) and
the code read on 2026-11-13 (U5 Appendix B), with nothing in `server/game/` changed since.

**Sections, in order**

1. **The design today.** One human vote, start to finish, with three parties (engine, server,
   browser): announce, interrupt, wait, receive, resume, re-execute (U5 §3.2's table). What is in
   Postgres and what is only in memory. Uses D1, D2, D3. A short summary of the concept with a
   pointer to U5 Parts 1 and 2, as the owner ruled on 2026-11-14.
2. **What runs again when a human answers.** The 2026-08-19 sequence as one story: interrupts once
   per level, the tally that disagreed, the cause (on 1.1.10, a paused step inside a subgraph is re-run whole),
   and the response (latest ballot wins, cached AI turns, uncached human copies, a key built from
   values). Uses D5 and D6. The cross-game key fix gets one paragraph and a link.
3. **Showing the prompt at once.** The problem, the humans-first attempt built and reverted the same
   day, the blocking option, and the chosen design with its invariants; then the 2026-10-17
   extension and its measurement. Uses D7, and D1's 2026-10-06 reason.
4. **When the person goes quiet.** In date order: delegate after 120 s instead of scripted defaults
   (2026-08-20); presence, the measured 30 s, park, and the sweeper (2026-09-09); the solo
   suspension after the phone-sleep death (2026-10-11); the two-turn rule (2026-10-15). One table
   for the one-human and several-human policies (U5 §3.4's table). Uses D8, D9, D10, D11. Each
   value is given with its reason or marked as having none.
5. **What a restart costs a waiting game.** The question is asked again, the clock resets, an
   accepted answer is lost (accepted by the owner), the AI seats are billed again. Uses D12, and
   points to report A for recovery itself.
6. **Limits.** The answer matched by seat (D4, with the fix that names the "your turn" event's
   number); the deadline not saved; the connected-but-idle solo game; the untested equality of the
   announced and accepted targets; recovery of a nested pause not checked on real Postgres; no
   watchdog for a game that hangs without a human (improvements row 27). One line each, with the
   improvements row.
7. **Records.** Links to the five design records, the commits and the notes.

**Told in full, or in one line**

- In full: D7 and D9. They have the best record of alternatives weighed at the time and of
  measurements, and they are where the server's design is its own and not LangGraph's.
- In full but short: D5 and D8, because each is one incident or one ruling with one rejected
  alternative.
- One paragraph: D1, D2, D3. The pause itself belongs to chapter 1's page 5 (treatment map row 10),
  and U5 already teaches it; the report needs only the decisions and their dates.
- One paragraph and a link: D6. Its full account is the orchestration report's decision 12 and the
  chapter 1 depth page `cache_key.md`; the treatment map keeps "evidence → page" as the direction.
- One line each in the limits section: D4, D10's cost, D11's cost, D12's open fixes.

**What the report adds beyond the note.** Some, not much new evidence.

- U5 Part 3 already explains every mechanism. `seat_continuity.md` is already a dated design record
  for the clocks, with its own "considered and rejected" list, and `server_client_transport.md`
  §8b is one for the early announcement. The orchestration report already tells the cache decisions
  with their evidence.
- What no single document has: the decisions in date order, each with its alternative and whether
  that alternative was weighed at the time, and the incidents that caused them. Today that chain is
  spread over five design records, about ten commit messages and three notes, and U5 gives few
  dates or alternatives.
- What the gathering found that the note does not say: the reason gaps (H1 to H6), the possible
  error in U5 §3.4 about the source of the two-turn rule (H7), and the conflict between "intended"
  and "limitation" for the idle solo game (H8).
- A write-up page for chapter 8 needs the decision chain and its dates, and would otherwise have to
  rebuild it from the five records. If the owner prefers, a shorter alternative to a full report
  is a dated decision index (the table in 1.2 plus the incident table in 1.3) added to
  `seat_continuity.md`, with U5 as the explanation. The holes have to be answered by the owner
  either way; a report cannot fill them.
