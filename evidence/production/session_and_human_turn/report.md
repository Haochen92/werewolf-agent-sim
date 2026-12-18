# Human-turn orchestration: interrupts, timeouts and recovery

*As of server image `087812dd`, on which no game has yet been played. Last reviewed 2026-11-20. Dates and commits are in the record table at the end.* *Status update 2026-11-22: the server has run image `3c2430d7` since 2026-11-20. Its three changes are to what a hosted game records and are described in the [observability report](../../tracing/report.md); this report has not been re-reviewed against that image, and no game has been played on it either.*

## Overview

Werewolf supports games in which AI agents occupy every seat or share the table with human players. The game engine determines turn order, permitted actions, and what each seat is allowed to know. An AI decision usually arrives quickly; a human may take longer, disconnect, or never return. Human-turn orchestration must accommodate that difference without unnecessarily delaying AI work, changing game rules, or spending model tokens on an abandoned table.

**Current approach:** A game session coordinates human input and connection state in one server process. LangGraph interrupts preserve a human decision point in the engine's database checkpoint. The engine announces human questions early, while AI tasks in the same step are still running. Once the required human answers are available, the session resumes the graph; cached AI decisions avoid repeat model calls during ordinary replay. Multiplayer timeouts can hand an unanswered turn to the seat's AI, while a table with no connected players can be parked. Solo games instead wait for their player to return.

**Key boundary:** A checkpoint can preserve a pending question, but it does not make every accepted answer durable. An early answer is first stored only in session memory. The browser can receive confirmation before the engine has saved the resulting move; a server failure in that interval can require the player to answer again.

This report describes the implementation as of the image above, the observed failures and alternatives that shaped it, and the guarantees that have, and have not, been tested. It focuses on human turns rather than whole-game restart behavior.

## 1. Architecture and ownership

The human-turn path spans four components:

| Component | Responsibility | Important boundary |
|---|---|---|
| Player browser | Holds the cookie that identifies the human's seat, receives game events over a streaming connection, and submits answers. | Connection status affects turn policy; a spectator does not count as a present player. |
| Game session (server memory) | Drives one running game; tracks connected seats, open questions, per-seat answer slots, deadlines, and when to resume the engine. | A waiting session and its answer slots belong to one server process and are not shared with another process. |
| LangGraph game engine | Executes game steps and parallel seat tasks, applies legal decisions, and raises interrupts at human decision points. | A resumed step may execute again; intermediate results from its earlier execution are provisional. |
| Postgres checkpoint | Persists graph execution state, including pending LangGraph interrupts, for recovery. | It does not automatically persist an answer merely because the session acknowledged it. |

A human seat follows the same game-level decision path as an AI seat: construct the seat's input, obtain a decision, validate it, and apply it. At the decision point, an AI seat calls its model; a human seat uses a LangGraph interrupt and receives input from the session. This keeps human actions within the same permission and rule checks as AI actions.

**Why use saved interrupts?** LangGraph already checkpoints engine state, so an interrupt gives the engine a recoverable place to wait without a separate human-only turn engine. A later alternative, blocking inside the human task until an answer arrives, without an interrupt, was rejected because it would not preserve that pending question across restart. The trade-off is LangGraph's replay behavior, discussed in section 3. The historical record does not establish what alternatives were considered when interrupts were first introduced. [Orchestration report, decision 11](../../gameplay/orchestration/report.md#decision-11)

**Why keep sessions in one process?** The existing design was considered sufficient for a demo. Distributing running games across workers with a message broker would also require cross-process event delivery and human-turn resumption. No concurrency threshold demonstrating when this design becomes insufficient has been measured. A second server process cannot take over the in-memory answer slot of a waiting game. [Server design notes, section 5b](../../../frontend/docs/server_design_notes.md)

## 2. The lifecycle of a human vote

Consider a vote with ten seats: one human and nine AI agents. LangGraph executes the ten seat tasks as one parallel step. The human must be able to act while the AI agents work, even though LangGraph reports the completed parallel step's interrupt later.

1. **Announce the question immediately.** As voting starts, the engine emits an early notice containing the human seat and its legal targets. The session opens that seat's answer slot, sends the prompt to the browser, and starts the relevant clock. Meanwhile, the nine AI tasks proceed.
2. **Validate the submitted answer.** The server identifies the seat using the browser's cookie and validates the answer against that seat's currently open question. An invalid target is rejected without closing the question. The first valid answer fills the seat's in-memory slot and marks that seat as no longer awaiting input. A second answer is refused while the seat owes nothing.
3. **Receive the saved interrupt.** At the human task's decision point, LangGraph interrupts execution and saves the pending question with its checkpoint. The session receives the interrupt when the parallel step reports its outcome and associates it with the question announced earlier. It does not show a second prompt.
4. **Wait for all required human answers.** An answer submitted before the interrupt was reported remains ready in its slot. If multiple human seats are asked in the same step, each has its own slot. The session waits until all required answers are available, whether supplied by people or by timeout fallback.
5. **Resume the engine once.** The session resumes LangGraph with the collected answers. On an ordinary resume, cached AI decisions are reused and the human task applies its validated answer. The game can then advance.

This arrangement overlaps human thinking time with AI model latency. It also separates accepting an answer from committing the resulting move in the graph. The first can happen before the second; acknowledgment is not a durability guarantee.

A single queue for one human seat existed initially. It was replaced after the first two-human game revealed that parallel steps can request several human decisions simultaneously. Each seat now has one answer slot, while the session performs one resume after collecting all answers. A completed answer therefore remains in memory if another person in the same step is still deciding. The record does not document the reasoning for choosing one collective resume over separate resumes.

## 3. Interrupt reporting, replay and caching

### 3.1 Nested graphs can report the same interrupt more than once

The first game with two human players stopped at voting. The day's discussion and voting steps ran in nested graphs invoked from the main graph. LangGraph reported a pause at multiple nesting levels, so the server initially processed what was logically one human question two or three times.

**Resolution:** The session processes the top-level interrupt reports only. A top-level report exists for both main-graph and nested-graph interrupts; relying only on nested reports would miss an interrupt originating in the main graph. This prevents duplicate handling without excluding valid questions.

### 3.2 A resumed step can replace work already reported

The same multiplayer game exposed a second issue. The session's displayed vote count showed a player eliminated, while the engine's final vote result showed nobody eliminated.

On resume, the paused step executed again. Before caching existed, the AI seats were called again and could cast different votes. The engine used the ballots from the later execution, but the session's tally had retained ballots from the earlier one. A first fix retained each voter's first ballot; the next test failed in the opposite direction. The recorded game and engine summary established that the latest ballot per voter matches the engine's final result.

**Rule for interpreting events:** Results reported before a paused step completes are provisional. Re-execution may replace them. This matters for vote displays and for any other session-side projection built from events emitted within a replayable step. [Server challenges, sections 1 and 2](../../../frontend/docs/server_encountered_challenges.md)

### 3.3 Cache AI decisions instead of paying for replay

Before caching, a human vote could trigger roughly eight additional AI vote calls when LangGraph reran the step. One alternative was to refactor the nested phases so LangGraph managed them as native subgraphs and could resume closer to the interrupted turn. That would require redesigning the manually constructed inputs that enforce what each seat is allowed to know. The smaller change was to cache AI task results and reuse them on replay.

Three subsequent failures refined that cache:

| Problem observed | Change | Evidence or consequence |
|---|---|---|
| The library's default cache key missed after checkpoint recovery because equivalent inputs had a different byte representation. | Derive the key from the values in the turn input. | A verification game retrieved 20 ballots from the cache. |
| Applying caching to a human task that interrupts caused a crash on resume in the library version used. | Execute human tasks without caching. | Human decisions are also not determined by task input, so caching them would be semantically incorrect. |
| Different games could produce identical inputs for an opening speech. One game reused another game's "generation failed" pass, originally produced on a different model. | Include game identity in the cache key. | In an offline comparison of 12 dealt games, 7 of 66 game pairs shared an opening-speech key before the fix. |

The cache is in memory, with a six-hour entry lifetime chosen to exceed a slow player's expected thinking time. It avoids duplicate model calls on an ordinary resume, not under every recovery condition. AI tasks can be called again after a process restart (when the cache is empty) or when the entry has expired.

One known, unobserved limitation remains: the key does not include the model actually selected after a model fallback. If a step is replayed after switching models, the cache can return an answer generated using the earlier model. [Server challenges, sections 3 to 5](../../../frontend/docs/server_encountered_challenges.md) · [Orchestration report, decision 12](../../gameplay/orchestration/report.md#decision-12)

## 4. Why the human question is announced early

**Latency problem:** In a parallel step inside a nested graph, LangGraph reports the interrupt only after the other tasks have finished. If the browser first learns about the human turn from that report, the player waits for the AI agents, and the AI agents' completed work then waits for the player.

Two alternatives were evaluated:

- **Run human tasks first, then AI tasks.** This was implemented and reverted the same day. It serialized the two sources of latency, making total step time approximately human thinking time plus AI processing time.
- **Block the human task until an answer arrives, without a saved interrupt.** This would allow the server to ask earlier but would lose the checkpointed human decision point needed for restart recovery.

**Chosen design:** The engine announces each human question at the start of the relevant parallel work. The session opens the answer slot and starts the clock immediately. The later LangGraph interrupt is attached to that existing question and remains the point at which the engine consumes the answer. No duplicate browser prompt is sent.

Early announcements initially covered votes and night actions, then discussion rounds. A separate parallel step for two wolf abilities was overlooked: in a later hosted game, a human wolf's question appeared about three seconds late. A library measurement confirmed the delayed reporting, and early announcement was extended to that step as well.

This improves responsiveness but adds two explicit constraints:

1. **The legal-target list is constructed twice:** once for the early notice and again inside the engine task. Both derive from the game state, but no automated test compares the resulting lists.
2. **The early notice exists before the interrupt identifier:** an answer cannot use the later interrupt's identifier to identify its question. This contributes to the stale-answer problem in section 6.

[Server–client transport record, section 8b](../../../frontend/docs/server_client_transport.md)

## 5. Presence, deadlines and AI fallback

The policy depends on whether the game has one human seat or several, whether a seat is connected, and whether anyone remains connected to the table. Presence means a connected seated player; spectators do not count.

### 5.1 Multiplayer: give players time without blocking the table indefinitely

| Condition | Current behavior |
|---|---|
| A human seat is connected and has an unanswered question. | Allow up to 120 seconds for the turn. A connected but silent player receives this allowance again on each subsequent turn. |
| The seat disconnects with a question open. | Shorten the deadline to 30 seconds, or the remaining portion of its original 120-second deadline if smaller. Absence does not extend the original deadline. |
| The seat reconnects before that question expires. | Restore the original 120-second deadline for that question, rather than granting extra time beyond it. |
| A deadline expires while at least one human seat at the table is connected. | The unanswered turn is played by that seat's own AI agent, using the seat's permitted information. The substitution is not announced to other players. |
| A deadline expires and nobody is connected. | Park the game: leave the question open, do not hand the turn to an AI, and do not start new model work. |
| A timer expires after its seat has been asked a new question. | Nothing happens. A deadline belongs to the question it was started for, so a late timer cannot take time from the new question. |
| A disconnected seat's AI has taken two consecutive turns. | Treat the seat as having left; its later turns go directly to its AI until the person reconnects. |

The AI fallback was chosen over scripted defaults such as passing, abstaining, or selecting a random target. Some actions, notably wolf night discussion, cannot legally be passed, and a default script would either have to invent dialogue or relax game rules. Using the seat's AI preserves the regular action rules and model retry/fallback path. The rationale for the 120-second value was not recorded.

**Why 30 seconds?** Measurements through the site's proxies detected an abruptly killed streaming client after 1.0 seconds in one trial and 10.1 seconds in two trials. Thirty seconds allows for delayed disconnect detection, retry, or a phone changing networks without making the rest of the table wait two minutes for each absent turn. Pausing a disconnected player's clock was rejected because it would extend their time at the expense of connected players.

**Why park an empty table?** Earlier behavior let all unanswered turns fall back to AI, so a table everyone had abandoned could keep playing and consuming server-funded tokens. Parking reuses the existing waiting state rather than introducing another engine status. Alternatives considered and rejected included finishing an entire round before parking, switching to AI immediately upon disconnection, giving the game creator special treatment, and adding a separate "paused" status.

**When someone returns:** Suppose Alice and Ben both have open questions in a parked game. If Alice reconnects, she receives a fresh 120-second window. Ben remains disconnected and is subject to at most a 30-second window, or immediate expiry if his seat has already been treated as abandoned. The game does not have to wait indefinitely for Ben.

The two-consecutive-fallback threshold addresses a later finding: a permanently absent player would otherwise impose another 30-second delay on every turn. The historical record does not state why the threshold was set at two. [Seat continuity record, sections 3 to 8](../../../frontend/docs/seat_continuity.md) · [Multiplayer audit, finding 5](../../../frontend/docs/multiplayer-audit-2026-10-15.md)

### 5.2 Solo: preserve the player's opportunity to return

A solo game has no other human waiting, so its living human seat has no turn deadline. When the player disconnects after being dealt a seat, the session stops advancing between whole engine steps, although work already in flight may finish. Once that human character has been eliminated, the AI agents may finish the game without waiting for the player.

This policy followed live testing in which a player's character was killed while their phone was asleep for about two minutes. The earlier behavior let AI turns advance between the person's turns even though no human was watching.

**Granularity limit:** The session can hold back whole steps, not arbitrary events within a step. A discussion segment running up to the player's next turn is one step, so AI speeches already in that segment can still finish while the player is disconnected. They remain in the event log and are delivered when the browser reconnects.

### 5.3 Expiring abandoned games

A background sweeper checks once a minute. A parked game can be marked dropped after one hour for solo or 24 hours for multiplayer, but only if nobody is connected when the sweeper checks. Dropped games are not recovered at the next restart. A solo player who remains connected but idle is therefore not dropped under this rule.

The sweeper was introduced after eleven abandoned games accumulated during the first three weeks. An earlier proposed expiration rule based on how long a game had been running without a person was rejected: because most games complete in roughly ten minutes, it would not capture the waiting period that actually needs a limit. The current rule measures time spent parked. The record does not explain the choice of one- and 24-hour thresholds.

## 6. Recovery, validation and unresolved limits

### 6.1 What recovery restores

When a server restarts with a human question pending, recovery can reopen the interrupt saved in the Postgres checkpoint. An early announcement by itself is not durable: if the process stops before the corresponding interrupt is checkpointed, that notice can be lost.

The process-local session, answer slots, and AI cache do not survive a restart. As a result:

- A valid answer acknowledged in memory but not yet reflected in saved engine progress can be lost. The player may be asked to answer the pending question again.
- A recovered solo human question has no turn deadline.
- A recovered multiplayer question starts with a new 120-second thinking window, subject to the usual shortening while the player is disconnected. The previous remaining deadline is not preserved.
- A player-funded game cannot resume until a seat holder provides the required key again.

These are the current semantics, not exactly-once delivery or execution guarantees.

### 6.2 What has been checked

| Evidence | What it establishes | What it does not establish |
|---|---|---|
| Restart integration test using a real game, real Postgres, and scripted models | A pending human question survives controlled shutdown of the server objects, is reopened by the real recovery path, and the game can run to completion. | Safety if the process crashes in the middle of a database write. |
| Small LangGraph replay test | In the tested configuration, a completed turn ran once across a main-graph pause but twice inside a nested graph. | That every possible task or future library version has identical replay behavior. |
| Vote/cache verification game | Confirmed reuse of 20 cached ballots following the value-derived key change. | Cache survival across process restart or entry expiry. |
| Proxy disconnection measurements | Observed 1.0-second and 10.1-second disconnect-detection delays in the measured trials. | A universal upper bound on disconnect-detection time. |

[Restart integration test](../../../tests/server/integration/test_restart.py)

### 6.3 Known limitations and possible improvements

| Limitation | Present consequence | Recorded direction |
|---|---|---|
| Answers are correlated to a seat, not a specific question. | A retry for an old question, arriving after a new question opens for the same seat, may be accepted if its answer also passes the new question's validation. This was identified by code review; no reproduction was recorded. | Have the client echo the event number of the "your turn" prompt. The later interrupt identifier is unavailable at early-announcement time. Not built. |
| Accepted answers are not durably stored before acknowledgment. | A restart can lose a confirmed answer and cause the question to be asked again. | Persist the answer before replying. Not built: the multiplayer review accepted re-answering as the current trade-off. |
| Turn deadlines are not saved. | Recovery grants multiplayer seats a new thinking window instead of preserving elapsed time. | Persist the deadline with game state. Not built. |
| The early notice and engine task compute legal targets separately. | A divergence between the two lists is possible in principle; there is no comparison test. | None recorded. |
| Model fallback is absent from the AI cache key. | Replayed work can reuse a result from the original model even after a fallback model is selected. Known but unobserved. | None recorded. |
| A connected, idle solo player has no expiry. | Such a game can wait indefinitely with the browser open. | The improvement list records this as a limitation with a proposed fix; the seat-continuity record describes it as intended. |
| Cross-process waiting-session takeover is unsupported. | Another process cannot resume a waiting game's in-memory answer slots. | A distributed design would need cross-process delivery and resume coordination; no measured scaling threshold currently justifies that work. |

For stale-answer handling, see the [delivery and idempotency note, section 3.7](../../_study/engineering_notes/04_delivery_and_idempotency.md). For the solo-idle limitation, see the [improvements list](../../_study/engineering_notes/improvements.md).

## 7. Incident and deployment record

These records explain how the current design evolved. They do not replace the current-behavior sections above.

| Date | Observation or change | Commit / reference |
|---|---|---|
| 2026-08-19 | First two-human game stopped at voting. Process top-level interrupt reports and retain the latest ballot per voter. Replace the single answer queue with per-seat slots. Introduce AI task caching with value-derived keys. | `e4fbcfd1`, `30f8a9ac`, `d06d7179` |
| 2026-08-20 | Introduce 120-second multiplayer fallback to the seat's AI. | `80fa0e2d` |
| 2026-09-09 | Document disconnection measurements; introduce 30-second absence handling, parking, and the background sweeper. | `5584f799`, `c8a9b336` |
| 2026-10-06 | Announce human questions early. A human-first/AI-second implementation was built and reverted on the same day. | `84328b79`; reverted approach: `72ba5b2b`, `965b6715` |
| 2026-10-11 | Stop advancing a solo game while its living human player is disconnected, subject to step boundaries. | `9f4c21a7` |
| 2026-10-15 | Multiplayer review introduces immediate AI handling after two consecutive disconnected fallback turns. | `ff1368f5` |
| 2026-10-17 | Wolf ability prompt arrived about three seconds late in game `51226f24`; extend early announcement to that parallel step. | `2814776d` |
| 2026-10-26 | Include game identity in AI cache keys after the cross-game collision; deployed that day. | `fd07c0f8` |
| 2026-11-18 | Commit real-Postgres restart integration test. | `1f263a3d` |
| 2026-11-19 | Deploy server image `087812dd` with the changes above. No game had been played on it as of this report's review. | `087812dd` |

## Related evidence

- [Report plan and decision evidence index](report_plan.md): alternatives, deployment status, and unresolved questions for each decision.
- [Durable execution and human-in-the-loop notes](../../_study/engineering_notes/05_durable_execution_and_human_in_the_loop.md): underlying concepts and more detailed mechanics.
- [Serving and restart report](../serving_and_restart/report.md): whole-game serving and recovery behavior beyond human turns.
- [Drafting a line for a human player](../human_draft/report.md): how a person asks their seat's agent to write their line, steers it, and edits it before sending.
- [Orchestration report](../../gameplay/orchestration/report.md): graph decisions and related architecture.
