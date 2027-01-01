# The browser's half of the game: a design record

*Brought up to date on 2026-11-25 against the working tree (uncommitted changes included): §0, figure 8
new; §1, §2 trimmed to what §0 does not say; §3, §5, §6, §7, "What is not established", glossary,
figures 1, 2, 7 corrected.*

The game server streams a game to the page as small typed events, decides per event who may receive
it, and lets a client resume from where it left off. That half is [`server_client_transport.md`](../server_client_transport.md).
This record is the other half: what the page does with the events it receives. §0 states the whole
path once; the sections after it follow one game through the page, from the first event to the
reveal at the end, and at each step say what was decided, why, what went wrong on the way, and which
test now holds it.

Status: written 2026-10-26 from the code at HEAD. Rulings are dated in place. Code paths are
relative to `frontend/`; server paths to the repository root. The owner wrote the event schema and
co-wrote the beat sheet; the browser code and its tests were built by AI agents to those specs and
rulings, and [`build_log.md`](../build_log.md) is the builder's own record of the build.

## 0. The path from the stream to the screen

Everything in this record runs in the viewer's browser tab, as the page's JavaScript. The server
(the Python backend) sends the events. The frontend container only serves the page's code to the
browser: the stream is opened inside a React effect (a function React runs after it draws a
component), and effects run only in the browser (read in the code). Two kinds of live game exist: a
**room**, where several people play and each human seat's turn runs on a clock on the server, and a
**solo game**, one person with no clock. Every seat also has an AI **agent**, which answers a turn the
human does not.

**The ordinary path, in order.**

1. **The stream.** The page opens one long-lived request, `GET /games/{id}/events`, with the
   browser's `EventSource`, its built-in client for server-sent events (SSE): a format in which the
   server keeps a response open and writes messages into it. Each message has an `event:` line, its
   **label**, and a `data:` line, its body in JSON.
   - The label (`game`, `pacing`, `deadline` or `ping`) says how the page must handle the message:
     `EventSource` uses it to choose which of the page's listener functions receives it.
   - Inside a `game` message, the JSON is one saved game event, and its `type` field (`speech`,
     `vote_cast`, `input_request`, 33 types in all) says what happened in the game. The fold uses
     `type` to choose its case.
   - Only a `game` message carries a sequence number (**seq**), which numbers the game's saved
     events in order. A viewer receives only the events it may see, so its seqs have gaps. The
     other three kinds are never saved. `pacing` counts a vote or a night in
     progress, for the progress bar; `deadline` gives the time at which the viewer's open turn
     closes; `ping` comes when the stream opens and after every 15 seconds without another
     message, so that silence means a dead connection.
2. **The `game` listener** in `src/hooks/useGameStream.ts` parses the JSON and hands the event to
   the store. It first decides whether the event is history, which arrived as catch-up and is shown
without playing, or news, which arrived live and plays (§3). The ordinary case is news (`applyLive`).
3. **The store** (`src/game/store.ts`, `useGameSession`) is one Zustand store: a JavaScript object
   that React components subscribe to slice by slice. It keeps the **event list**, every game event
   received, sorted by seq, and the **store's view**, the fold of the whole list. The **fold** is a
   pure function: given a list of events, it returns a `GameView` object, the game as those events
   left it (who is seated, who is alive, each day's transcript, whose turn is open). An event past
   the end of the list costs one fold step on the current view, so the store's view is always the
   game as of the newest event: "now".
4. **The stage** (`src/stage/containers/LiveTheatre.tsx` and the modules beside it) reads the
   store's event list and cuts it into **beats**. A beat is one step of what the viewer sees, such
   as "seat 4 rises to speak", shown for a few seconds. Each beat records `end`, the number of
   events of the list it covers. The stage shows one beat at a time at reading pace, so it is
   usually behind the newest event. For the beat on screen it asks the fold cache for
   `folds.at(beat.end)`: the list folded only up to that beat's end, which is the game as it was at
   that moment. That is the **stage's view**.
5. **The screen.** The scene component for the beat draws from the stage's view. React draws a
   component again when an object it reads is replaced by a new one.

**The way back.** A viewer's answer to a turn is sent as `POST /games/{id}/turns`. The page edits
neither view. It marks the request closed in the store, so the controls shut (`clearPending`, §3).
The server's engine turns the answer into new game events, such as the speech or the vote, and
those come back on the stream like any other event and are folded.

![Figure 1: the server's event log reaches the store by stream and the replay by one fetch; the stage folds the log up to the beat on screen and reads the store's view for the present](figures/01-where-the-fold-sits.svg)

| Part | What it is responsible for | What it reads | What it writes | File |
|---|---|---|---|---|
| The stream route (server) | Sending this viewer's events and the unsaved messages, each with its label | The game's log; the viewer's seat | `game`, `pacing`, `deadline` and `ping` messages | `server/routes/games.py::_sse` |
| The stream hook | Opening the status request and the stream; sorting each message by label; deciding history or news | SSE messages; the status (`GET /games/{id}`) | The store, through its functions (`applyLive`, `applyLiveBlock`, `applyCatchUp`, `applyPacing`, `applyDeadline`, `setMySeat`, `syncPending`) | `src/hooks/useGameStream.ts`, `catch-up-boundary.ts` |
| The fold | Turning a list of events into a view | Events; the viewer's seat | Nothing: it returns a new `GameView` | `src/game/foldEvents.ts` |
| The store | Holding the event list, the store's view and what the stream said besides events | What the hook hands it | `events`, `view`, `liveSeqs`, `caughtUpTo`, `liveBefore`, `pacing`, `turnDeadline`, `closedThrough`, `connection` | `src/game/store.ts` |
| The beat cutter | Cutting the event list into beats | Events; the viewer's seat; whether the game is over | Nothing: it returns the beats | `src/stage/beats/beatsFor.ts` |
| The fold cache | The list folded up to a beat's end, kept for reuse | Events | Only its own kept folds | `src/stage/containers/fold-cache.ts` |
| The live cursor | Which beat is on screen, and whether its hold has run out | Beats; how much of the list is history; the open turn | Its own state (`liveReducer`) | `src/stage/containers/live-state.ts` |
| The turn state | The viewer's own turn on the page: text typed, drafts, sent, ran out | What the theatre dispatches | Its own state (`turnReducer`) | `live-state.ts` |
| The live theatre | Wiring the rest: the hold timers, the turn's countdown, the POST | Store fields; beats; the stage's view | The screen; `POST /games/{id}/turns`; `clearPending` | `LiveTheatre.tsx` |
| A scene | Drawing one beat | The stage's view, the beat, the seat, the arrangement, the turn's input | The screen | `src/stage/scenes/` |

**Two views of one list.** The stage cannot draw from the store's view, because that is the game
now, and the beat on screen may be dozens of events earlier: a speech is still being read while the
vote has already been asked. So the stage folds the same list again, only up to the beat on screen.
The store's view is still needed, because some things must follow now and not the stage.

![Figure 8: one event list; the stage's view folds it to the beat on screen, the store's view folds all of it](figures/08-two-views-of-one-list.svg)

What follows the stage's timed playback, from the stage's view or the beat:

- the scene (the seats, who is alive, the speech, the ballots, a death) and the side pane beside it;
- music and sounds, which play only as a beat plays;
- the reveal, which unlocks only once the stage reaches the first ending beat (§4);
- where the turn's controls and its countdown are drawn: on the turn's own beat.

What follows now, from the store:

- whether the viewer's turn is open, and the countdown's value: it counts to the store's
  `turnDeadline` and can run out whatever beat is on screen;
- whether the game is over, the viewer's seat and role (the role card), and whether the seat is alive;
- `view.lastSeq`, the newest seq held: where a reopened stream resumes, and whether an arriving
  event is appended or inserted;
- the "You're back" notice, the connection pill, and the bar's counts (`pacing`).

The turn (the server's `input_request`, called a prompt in §2) is where the two meet. The request is in the store's view as soon as it arrives, and the
page counts the turn open from then. A room's turn is already on the server's clock, so the stage
is moved toward it (§2); a solo game's turn has no clock, so the stage first plays every beat
before it. Either way, the controls appear on the turn's own beat.

**At the end of the game,** the server sends `game_over`, then every event it had withheld from
this viewer during play, with lower seqs. The listener gathers them into blocks, the store inserts
each block by seq and folds the whole list again, and the stage cuts its beats again (§3).

## 1. The fold and the store

The fold has a case for every one of the 33 event types and two rules written at its head. It
never decides what the viewer may see: it renders whatever arrived (§4). And it does not know
whether an event is news or history, which is what lets a replay being scrubbed and a live game
being refreshed run through the same code.

![Figure 2: six events folded one at a time, with the fields each one changes highlighted](figures/02-the-fold-step-by-step.svg)

Because the view is a pure function of the event list, the store can throw it away and fold again.
It does so when an event arrives that belongs earlier in the list (figure 3), and when the page
learns which seat it is, because "my role" and "am I alive" depend on the seat. The seat is always
told to the fold, never inferred: a replay carries every seat's role card, so guessing from the
cards would make the viewer whichever seat was dealt last.

![Figure 3: an arriving event is dropped if held, appended if past the end, or inserted with a full re-fold if it belongs earlier](figures/03-three-ways-an-event-arrives.svg)

Three facts were learned by folding a real 593-event game before any code depended on it, which the
builder did on 2026-08-21 (build_log §2):

- A day's transcript is a list of **slots**, not speeches. One counter is shared by speeches, passes
  and the narrator's lines, and 18 of that game's 149 agent annotations attach to passes. A model
  built on speeches would have dropped every reason an agent gave for staying silent, which is the
  content the reveal exists to show.
- Nights belong to the day before them, and not every day has every phase. Day 1 of that game went
  straight to night; nobody spoke, so there was no vote.
- A seat's own role card is not observer data. The first build filed every card into the reveal's
  role map, so a live seat got a "reveal" holding only its own card.

**Why a store at all.** Every stream event writes the session while dozens of components read it.
A plain React context would re-render all of them on every event; the store re-renders only those
whose slice changed. The planned "one store per open game" became one store, reset per game.

![Figure 4: a vote creates new objects only along its path; the rest of the view is shared with the previous one](figures/04-structural-sharing.svg)

Where it lives: `foldEvents.ts::foldEvents`, `types.ts::GameView`, `FoldOptions.mySeat`;
`store.ts::addDurable` (drop, append or insert), `setMySeat` (the re-fold).

| What went wrong | The fix | What pins it |
|---|---|---|
| Annotations modelled as decorations on speeches | A day is slots; annotations join by slot number | `foldEvents.test.ts`, "annotates PASSES as well as speeches" |
| A seat's own card filed into the reveal's role map | The map comes from observer-tier data only | "a seated wolf sees its own card but no observer role map" |
| The viewer guessed from the role cards | The seat is an input from the status | "never guesses 'me' from role_assigned" |

## 2. What the viewer sees

Each beat is shown for a **hold**, a few seconds set by what it shows. The beats are cut from the
event list by a second pure function. The `end` of each beat never shrinks from one beat to the
next, so seeking forward only ever reveals more. No scene reads the store: it draws only from its
inputs (§0's table), where the arrangement is which pane is open, the speed and the reveal switch.

That is why one renderer serves three surfaces. The replay steps a cursor through a finished log.
The live game grows the log and moves the cursor behind a queue. The landing's preview is the replay
in miniature, looping one stretch. The rules for moving the cursor are two pure reducers with no
timers, one for live and one for replay, so a test can feed a game in one event at a time; the
theatre components run the clock. Folding a prefix for every beat would be wasteful, so each fold is
kept by where it stopped (96 kept) and the next starts from the nearest one before it; for a live
game the cache grows with the log instead of starting over.

![Figure 5: beats cut from the log, and the kept folds a new beat starts from](figures/05-beats-and-the-fold-cache.svg)

The live stage paces itself by rules (owner, 2026-10-01 to 2026-10-15), and they all follow from one
sentence in the timing sheet: the human's turn is the tempo, and where there is no human turn the
stage reads or jumps, never hurries.

- History lands still; news plays at its normal hold, however many beats are queued. The stage
  therefore runs behind the server by design, and catches up whenever the engine waits for a person.
- A solo prompt waits for the stage to reach it. A room's prompt, which has a clock running, cuts
  the beat on stage short once (2026-10-12).
- For the seat's own turn only, when more than 30 seconds of reading is queued before it, the stage
  lands still just before the turn (2026-10-15). The general jump for any long queue is designed and
  not built.

The beat sheet is the truth for what the stage shows: change the table, change the code, regenerate
the golden, in that order. The goldens dump the public and reveal beat lists of two archived games.
The v1 theatre, which had its own cutter and separate live components, was replaced rather than kept
behind a flag; it lives at the tag `theater-v1-baseline`.

The cost of recutting the live beat list on every event is that the stage cannot hold its place by
index. It holds it by which beat it was on, and equal beats keep their old identity so memoised
scenes do not redraw.

| Where it lives | |
|---|---|
| The beats | `src/stage/beats/beatsFor.ts::beatsFor`; goldens in `src/stage/beats/__goldens__/` |
| The cursor | `src/stage/containers/live-state.ts::liveReducer` (its head lists the pacing rules; `TURN_JUMP_MS`, `keepSame`), `replay-state.ts` |
| The folds | `src/stage/containers/fold-cache.ts::createFoldCache`, `grow`; the stage's view is `LiveTheatre.tsx`'s `sceneView` |
| The scene's inputs | [`stage_architecture.md`](../stage_architecture.md) §2; `src/stage/scenes/types.ts::SceneProps` |

| What went wrong | The fix | What pins it |
|---|---|---|
| The ballot opened while the stage still played twenty passes (solo game 403f4dbc, found by the owner, 2026-10-12): the vote was cut where the server's request sat, before its announcement | A prompt goes after its announcement; a solo prompt waits; a run of passes is one beat | `live-state.test.ts`, "the ballot, asked before the vote opens, waits for the day's passes and the opening"; two goldens |
| Every arriving event rebuilt every fold, so nothing memoised held (lesson 35) | The cache grows with the log | `fold-cache.ts` |
| A room's clock ran out while the stage read toward the turn (multiplayer audit, finding 10) | The turn jump | "a stage further behind its turn than TURN_JUMP_MS lands still before it" |

**Dated note.** The plan made the URL the source of truth for the replay's position
(`?day=3&seq=214`, for shareable links). The stage replaced the scrubber on 2026-09-25 and that was
never built; the replay page reads only `from` and `still` from its URL.

## 3. When the page was not watching

The stream sends history through the same connection as the future. An hour-old role deal arrives
exactly as a fresh one would, and "is this new?" cannot be read from the view, because "I have a
role" is also true after a reload. So the page draws a line, and everything up to it is history,
which lands still, and everything past it is news, which plays. Ruled binding on 2026-08-21: beats
fire on live arrival only. The store records which seqs arrived as news in `liveSeqs`.

![Figure 6: events up to the status's last_seq fold silently as history; events after it play as news](figures/06-history-and-news.svg)

**A first visit, or a refresh.** The page asks for the game's status first, then opens the stream.
The status says the newest event this viewer may see, and the line is drawn there. The stream then
delivers the whole filtered log, silently, in blocks: frames that arrive together are gathered for
50 milliseconds and folded as one (`applyCatchUp`). On a 200-event rejoin on a dev build that was 7
renders instead of 100, and 2.5 seconds instead of 6.3. The status is always asked again when the
page mounts and not used until this visit's answer is in, because a status served from the query
cache is a snapshot of an earlier moment, and a viewer who came back within its freshness window
used to see everything since play as news.

**A dropped connection.** From the drop until a fresh status after the reopen, everything is
history. A drop under 20 seconds is treated as a blip and what follows plays as news (2026-10-17),
after the owner saw a one-second drop open the "you were away" notice. Reopening is the page's job,
not the browser's: the browser's own retry backs off, and a phone back from a two-minute sleep sat
waiting on it (2026-10-11). The page reopens at once when it is shown again or comes back online,
and a watch reopens a stream that has been silent for 40 seconds or that the browser closed for
good; the `ping` messages are what make silence mean something. Each tab remembers the newest event
it saw live, so after a reopen it can say what went by while the viewer was away. The words of that
notice were ruled on 2026-10-11, after a seat was killed during a two-minute drop and nothing on the
page said so.

**The reveal at game over.** The server sends the ending first, then every event it had withheld
from this viewer during play, in their original order. Those events carry lower seqs than the
ending but are new to this viewer. This is why the store deduplicates by membership (does the list
already hold this seq?) and not by the highest seq seen: the first build used a high-water mark,
folding the ending raised it, and the whole reveal was dropped as duplicates. Each withheld event
belongs earlier in the list, so each is an insertion, which costs a sort and a fold of the whole
list. The stage does not show the winners' stand, the ending beat that needs every role, until
the roles have arrived among these events.

Since 2026-11-25 the listener gathers these events into blocks. A news frame whose seq is below the
newest one the store holds (`isBacklog`) waits up to 50 milliseconds for the frames behind it, and
the block goes to `applyLiveBlock`: one store write, one sort, one fold. The events are still
marked as arrived live, so any beats they add are news to the stage, and the "You're back" notice
is unchanged.
The withheld events are most of a game: 226 to 334 of 317 to 439 events in seven fixture games
(`src/stage/fixtures/replay-*.json`), counted as a spectator receives them. In the store alone, run
in Node, 334 of them took 97 ms one at a time and 0.8 ms as one block. Renders in a browser were
not measured.

**The open turn.** A turn request (`input_request`) is a saved event, so the fold puts it in
`view.me.pending`, and it sets what the controls offer: the action and the candidates. Two things
that are not events can close it: the status, whose list of seats the server waits on no longer
holds the seat (`syncPending`), and the page's own accepted send (`clearPending`). Since 2026-11-25
both record this in a store field of its own, `closedThrough`, the seq up to which the seat's
requests are closed, and the page reads the request through `selectPending`, which hides one at or
below it. Before, both wrote `pending: null` into the store's view, so that view was not exactly
the fold of the events, and a full re-fold (an inserted event, a new seat) could bring a closed
request back (read in the code). A status may close a request only when the request's seq is at or
below the status's own `last_seq`; otherwise a status asked before a new turn and answered after
it would close the turn.

![Figure 7: a late status answer cannot close a turn request it could not have seen](figures/07-the-open-turn-race.svg)

**The turn's deadline.** The request event keeps the deadline it was asked with, but the server
moves a seat's clock afterwards: when the seat goes absent, when a game that waited with nobody
connected resumes, when a draft's time is given back. Since 2026-11-23 the server sends the
deadline in force as an unsaved `deadline` message to the seat's own streams each time it moves,
including when the seat connects with a turn open (`seat_clocks.py::on_seat_returned`, read in the
code). The store keeps the latest in `turnDeadline` (`applyDeadline`) and empties it when it is
reset for a new stream. The page counts down to it (`deadlineInForce`); the request's own deadline
only says whether the turn is timed, since a solo game's is not. The status no longer sets a
deadline. When the count runs out, the turn state gives the turn to the seat's agent (`expired`,
which sets `ranOut`); a later deadline reopens such a turn (`extended`), but never one that was
sent. The case behind this was read in the code on 2026-11-23, then reproduced with a browser test:
a player back in a game that had waited with nobody connected found the old deadline long past,
the page gave the turn to the agent, and nothing reopened it (`improvements.md` row 67 in
`evidence/_study/engineering_notes/`).

**Whom a waiting wolf waits for (2027-01-01).** The pack talks one wolf at a time. While a human
packmate's turn is open, the server sends the other wolves an unsaved `pack_turn` message with that
seat, what it is asked and its deadline, kept as the store's `packTurn` and reset for a new stream.
`packWaitFor` (`live-state.ts`) turns it into the notice on the night screen and in the pack's
room: "Seat 4 is talking to the pack · 1:12". With no message the packmate is an AI, and the
notice says only that it is thinking.

The status poll (every 3 seconds while a room waits, every 12 while the game runs) is also the only
thing that detects a dead game task, which sends no stream signal at all.

**Alternatives considered.** Sending the current state instead of the missed events was rejected on
the server side (transport §7): the state holds every secret and would need a second filter. A
silent reconnect was the v1 rule and the owner overruled it. Leaving reconnection to the browser was
the 2026-08-20 plan.

**The trade-off accepted.** During a drop, every event is history, so a death or an open turn that
arrives then lands still, and the notice is how the viewer learns of it. The stream's message ids
carry the global seq, so the gaps between the ids a viewer receives count the hidden events between
them; the owner kept this because reconnects resume from those ids.

| Where it lives | |
|---|---|
| The line, the blocks, the backlog, the blip, the watch | `src/hooks/catch-up-boundary.ts`: `catchUpBoundary`, `catchUpBatch`, `isBacklog`, `briefDrop`, `streamStalled`, `STREAM_SILENT_MS` |
| The stream and the status | `src/hooks/useGameStream.ts` (the `history` and `backlog` batches; `reopenNow`; `refetchOnMount: 'always'`) |
| The store's side | `store.ts::applyCatchUp`, `applyLive`, `applyLiveBlock`, `addDurable`, `syncPending`, `clearPending`, `closedThrough`, `selectPending`, `applyDeadline` |
| The turn on the page | `live-state.ts::turnReducer`, `deadlineInForce`, `requestIsActive`; `LiveTheatre.tsx` (the `expired` and `extended` effects) |
| The notice | `src/lib/storage.ts::liveSeen`, `awayTold`; `live-state.ts::missedEvents`; words in [`ux_journeys.md`](../ux_journeys.md) D23 |

| What went wrong | The fix | What pins it |
|---|---|---|
| Every refresh would have replayed the role reveal and the ending (build_log §3.2) | The line drawn from the status | `store.test.ts`, "marks NOTHING live on hydrate"; `catch-up-boundary.test.ts`, "on the first connection, history is everything up to the status's last seq" |
| The live reveal threw away its own backlog (§3.8, found by an independent review) | Dedupe by membership | "absorbs the exact R7 order: game_over first, then unseen lower-seq backlog" |
| Each withheld event at the reveal was a sort, a whole fold and a store write of its own (2026-11-25) | Gathered into blocks, still marked live | "takes the withheld backlog as one block: one store write, the same view, every one live"; the `isBacklog` tests |
| An answered turn stayed actionable; a stale status cleared a new one (§3.9) | Request owns the controls, status owns whether it is current, guarded by seq | "lets status clear a historical request"; "does not let an older status response erase a newer SSE request" |
| An older status gave a new turn the old deadline (audit finding 8) | Fixed then by the same guard; since 2026-11-23 the status sets no deadline | Its test, "does not let an older status response give a newer request its passed deadline", was removed with the status's deadline |
| A returning player's turn was given to the agent on a deadline the server had moved (2026-11-23) | The `deadline` message; a turn shut by the page's clock reopens on a later one | `store.test.ts`, "keeps the deadline the stream last sent, and a new connection starts with none"; `live-state.test.ts`, "a later deadline reopens a turn that ran out here, and no other", "counts down to the deadline the stream sent, never to the one on the request" |
| A cached status made a return play as news (finding 9) | Always refetch on mount | No unit test; the query options |
| A dead stream went unnoticed (finding 7) | The watch and the named ping | "a stalled stream" |
| A one-second drop opened the notice (owner, 2026-10-17) | The blip rule | "a drop under 20 s is a blip; longer is an absence" |

**Dated note.** The plan's error handling (ignore errors while hidden, otherwise close and surface)
was replaced on 2026-10-11, 2026-10-15 and 2026-10-17 by the reopen, the watch, the blip rule and
the connection pill. The first connection now asks for the whole log; only the page's own reopen
carries a cursor. The hook's head comment still shows the planned URL.

## 4. What the page may show

The security boundary is what the server sends, per connection, per event (transport §5, §6). The
page's rule follows from that: it renders everything it received, arranged for the viewer, and it is
never a permission system. The view's flag for observer data means "arrived", not "allowed". A
wolf's screen differs from a villager's only in which sections have content.

The reveal switch is arrangement. In a replay it re-cuts the beats, and it is disabled when the log
holds no observer data. Live, after game over, every viewer is entitled to the observer events, but
the page shows the reveal only once the stage has reached the first ending beat, so a viewer whose
stage is still in the last night is not spoiled. That is the page's one lock, and it guards against
spoilers only.

Two more rules came with the ten-seat cast (2026-10-10 and 2026-10-11). A concealed body stays
concealed on every surface but the reveal: the wire's empty role becomes "unknown" in the view, so no
screen prints a blank. And the night's progress bar counts living seats, one unit each, computed the
same way on the server and the stage, so the bar cannot show which roles still have uses left.

The first build got this wrong in the direction of hiding. The wolf channel rendered only with the
reveal switch on, which a live wolf cannot turn on, and private results had no renderer at all: the
server delivered what the seat was entitled to and the page hid it. "The reveal" had become a client
gate by accident. The audit of 2026-10-15 found the opposite error on the server: a public status
counter that ticked once per night action, so a spectator polling it could count the night actors.
The page needed nothing for that fix, because it only ever receives its own events.

What the page cannot do is prove any of this. The browser suite runs against a mocked API, and the
live spec decides what a seat receives from its own copy of the server's entitlement table, so a
tier change on the server passes the browser tests. The night's length still shows that a human
night actor is choosing; the owner accepted that.

| Where it lives | |
|---|---|
| Never gate; "arrived" not "allowed" | `foldEvents.ts` head; `types.ts::XrayView.available` |
| The ending's lock | `live-state.ts::seesXray` |
| The bar | `server/game/pacing.py`; the stage's `nightUnits` |

| What went wrong | The fix | What pins it |
|---|---|---|
| Faction and private data delivered and hidden (build_log §3.10) | Live renders all entitled data; the switch arranges a replay | `drawer-lines.test.ts`, "gives a seated investigator its own reading as an Only-you line", "gives a seated wolf the pack's chat"; `beatsFor.test.ts`, "keeps private results out of the public replay and in the X-ray" |
| A public counter leaked the night's progress (audit finding 1) | Server-side: the status counts only what the viewer may see | Server test |

## 5. Who the page is

There are no accounts. A seat is a random token minted when the seat is claimed. It travels as an
HttpOnly cookie, because a browser attaches cookies to the stream automatically and `EventSource`
cannot set a header (transport §6b). Every request is sent with credentials, and the API is
same-origin in production because the cookie is same-site.

A cookie dies with cleared data or a new browser session, so the join response also hands the token
to the page once, and the page keeps a copy in local storage, a different lifecycle that usually
survives what kills the other. Recovery is a reclaim door: one rejoin call re-proves the seat and
re-sets the cookie. The hard part was the trigger. The status endpoint is public, so a lost cookie
does not make it fail; it answers "you are nobody". The page rejoins when the status says nobody,
the game is past its waiting room, and this device holds a token for it. A refused turn does the
same, once, and retries the unchanged answer.

Two refinements came from use. A rejoin restored the cookie but not the stream: an open stream keeps
the credential it began with, so the status said "you are seat 4" while role and turn events kept
arriving on the public tier. The stream's lifetime is now keyed to the seat as well as the game;
when a rejoin resolves the seat, the anonymous stream closes and a credentialed one catches up. And a
rejoin that failed for any reason used to forget the token, including a network blip or a server
restarting, leaving the player a spectator. Since 2026-10-15 the token is forgotten only when the
server refuses it (403, 404, 410); on anything else it is kept and tried again after five seconds.

A lost send is retried after 2, 5 and 10 seconds, and a retry that lands on an answer already taken
gets a 409, which the page reads as answered (2026-10-17). In the waiting room the creator keeps a
separate host key for departing, locking and closing; a second join from a browser already aboard
gets its own seat back.

With both copies gone, on a new device, the seat is orphaned and its agent plays it: an orphaned seat
and an absent player are the same failure mode (`seat_continuity.md`). That convergence is why the
demo needs no accounts. The price is that the local copy is readable by page script, unlike the
cookie.

| Where it lives | |
|---|---|
| Credentials on every request | `src/lib/request.ts::requestWithHeaders`; the stream's `withCredentials` |
| The trigger and the retry | `src/app/games/[gameId]/_components/GameClient.tsx`; `src/stage/containers/LiveTheatre.tsx::asSeat`, `postTurn` |
| Forgetting | `request.ts::ApiError.refusesToken` |
| The stream following the seat | `useGameStream`'s effect, keyed on the status's `you` |

| What went wrong | The fix | What pins it |
|---|---|---|
| Recovery wired to a failed status request, which never fails (build_log §3.1) | The trigger above | Driven against the real API; no unit test drives the effect |
| Rejoin restored the cookie but not the stream (§3.11) | The stream keyed to the seat | No unit test on the hook |
| Coming back to your own room made a second passenger (§3.13, found by the owner) | A browser aboard gets its seat back | Server tests |
| A network blip during a rejoin cost the seat (audit finding 11) | Forget only on a refusal | `request.test.ts`, "is one the server will never take, not a failure that says nothing about it" |

## 6. What stays on the device

Twelve keys, and the server reads none of them. Ten are named in one module whose accessors survive
disabled or full storage; two live outside it, which breaks the plan's "one module owns the key
names". "Local" is `localStorage`; "tab" is `sessionStorage`, gone with the tab.

| Key | Where | Holds | Cleared |
|---|---|---|---|
| `seat_{gameId}` | local | The seat token's copy | Leaving a room, the host closing it, or a refusal; kept after the game, so the device can list the games it played |
| `host_{gameId}` | local | The room creator's host key | After Depart succeeds, or the room closes |
| `byok_key:{provider}` | local | A player's own API key, one per company, opt-in only (2026-10-21; the old single slot is migrated) | The clear button |
| `ghost_{gameId}` | local | Ghost-mode guesses; nothing reads or writes it today | Never |
| `notes_{gameId}` | local | The seated player's notes on each seat (in the case file since 2026-10-18); sent only with a draft when the player ticks it | Never |
| `music` | local | On or off | Never |
| `live_{gameId}` | tab | The newest event this tab saw live | With the tab |
| `away_{gameId}` | tab | The last event the "You're back" notice told | With the tab |
| `depart_{gameId}` | tab | A solo game's departure: puppet and time; ignored after 60 s | Once the train has left |
| `ninth-express:home-screen-tip` | local | How many times the "add to Home Screen" line showed | Never |
| `music-bench-keep` | local | The music workbench's kept takes | Never |

Where it lives: `src/lib/storage.ts::KEYS`; `src/stage/HomeScreenTip.tsx`;
`src/app/workbench/music/_components/MusicBench.tsx`. Against the plan's table: the death-only notice key
was folded into "You're back" on 2026-10-11, whose two tab keys the plan lacked; the plan cleared the
seat token when a game finished, and the code keeps it.

## 7. How the page knows the shapes

Python on one side, TypeScript on the other, and a union of 33 event types that grows with the game.
A silent mismatch shows up weeks later as a blank panel. The contract has one definition, the
Pydantic schema the owner wrote, and everything downstream is generated from it or tested against it
(transport §10). On the client: a script dumps the server's OpenAPI document into the repo and
generates TypeScript from it; a hand-written façade is the only contracts module app code imports,
and it aliases and narrows, never redefines, so a regenerated file breaks it at compile time rather
than at runtime; the event union is derived from the replay route's response, so the server owns its
membership. A server-side test fails when the committed document and the live server disagree.

Two things sit outside that. The turn body has no schema: the route takes a dictionary and the
engine validates it, so the client's four payload shapes were read out of the engine's source. One
consequence is visible to players: the request carries no "may pass" flag, so Pass is offered on
every discussion turn and the server's own refusal is shown in its words. And the bodies of the
`pacing` and `deadline` messages are transcribed by hand (`PhaseProgress`, `TurnDeadline`), because
they are sent only on the stream and never reach the OpenAPI document.

**Alternatives considered.** Hand-written interfaces; runtime validation on the client (skipped,
since the server already validates); generating from a running server (the plan, replaced by the
committed document).

**The trade-off accepted.** Every build carries the whole union, so a villager's bundle knows the
shape of a wolf message it never receives; privacy is what the server sends, not what the client
was compiled with. The turn body stays a dictionary because the engine's validation is the
contract, which leaves one place the client cannot check before sending.

| Where it lives | |
|---|---|
| The pipeline | `package.json` `generate-api-types`; `src/types/contracts/openapi.json`, `api.ts`, `index.ts` (the façade) |
| The drift test | `tests/server/test_openapi_snapshot.py::test_saved_openapi_matches_the_server` |
| The turn body | `server/routes/games.py::submit_turn`; `src/lib/api.ts::TurnPayload`; `Agents/turn/human_turn.py::validate_human_response` |
| The hand-copied stream bodies | `src/types/contracts/index.ts::PhaseProgress`, `TurnDeadline`, from `server/schemas/events.py` |
| An unknown event type | the fold's `default` case records it in `GameView.droppedEventTypes` |

| What went wrong | The fix | What pins it |
|---|---|---|
| Six contract facts no document stated (build_log §2): slots, nights, absent phases, no pass flag, the untyped body, the stream's frame names | Read out of a real game and written at the call sites | `foldEvents.test.ts` on the fixture, "drops nothing it was not told to drop" |
| The countdown needed the server's clock (§3.12) | `server_time` became a required generated field | The generated types |

**Dated notes.** The façade's comment says the union "is 27 members"; it is 33. It also says a new
type makes the fold's switch fail to compile; it does not, because the switch has a default case.

## What is not established

- There is no CI. Every test named here runs only when a person or an agent runs it.
- The stream hook's wiring has no unit test: which listener gets which label, and whether a frame
  goes to history, the backlog or `applyLive`. Its pure parts (`catch-up-boundary.ts`) and the store
  functions it calls are tested. The seat-recovery effect has no unit test either.
- The browser suite never meets the server. The API is mocked, and the live spec's tier table is a
  hand copy of the server's.
- A new event type does not fail the build; it lands in a field only the fixture test reads.
- The server can reuse a seq across a restart (audit finding 12, accepted). The store deduplicates
  by membership, so a different event under a seq the page holds would be dropped.
- No real multi-human game has been measured; the audit was two read-only scans.
- How many times the browser renders at the reveal is not measured, before or after the block
  write; only the store's own time was measured, in Node (§3). The cost of a full re-fold in a
  browser is not measured. The phone numbers behind §2's structure are one phone's, one session
  (build_log §8).

## Glossary

Defined in §0: label, `type`, seq, event list, the fold, view, the store's view, the stage's view.

| Term | Meaning |
|---|---|
| beat | One step of what the stage shows, cut from the event list; the beat sheet lists every one |
| hold | How long a beat stays on the stage at normal speed |
| history, news | Events that arrived as catch-up and land still; events that arrived live and play |
| backlog | The events withheld until `game_over`, sent after it with lower seqs; the page recognises them as news below the newest seq it holds (`isBacklog`) |
| land still | Show a beat at once in its final state, with no animation, sound or hold |
| status | `GET /games/{id}`: the game's state, the viewer's seat (`you`), the newest seq it may see (`last_seq`), the seats the server waits on; asked on load and polled |
| tier | An event's audience: public, faction (the pack), seat (one player), observer (nobody until game over) |
| the dock | The seated human's controls for a speaking turn |
| the strip | The band across the top of the stage: the reveal switch, the tabs, the door out |
| the reveal (the X-ray in code and older docs) | The observer-tier reading of a game: every role, the agents' reasons, the private night acts |
| the bar | The count of a vote or night in progress, fed by the server's `pacing` messages |
| seat token | The random secret proving a browser holds a seat: an HttpOnly cookie with a copy in local storage |
| park | The server leaving a human seat's question waiting with nobody connected |

## Sources

`server_client_transport.md` §3, §5 to §7, §10; `build_plan.md` §4, §5; `build_log.md` §2, §3, §4,
§8; `stage_architecture.md` §2, §8, §10; `ux_journeys.md` §0, D22, D23; `beat_sheet.md` §0, §11 to
§13; `live_timing_sheet.md`; `multiplayer-audit-2026-10-15.md`; `ten_seat_pass.md` §1, §10, §11;
`frontend_lessons.md` 32, 35; for the 2026-11 changes, `evidence/_study/engineering_notes/improvements.md`
(row 67 and the 2026-11-25 row). The code named in each section's table, read in the working tree on
2026-11-25.
