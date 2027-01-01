# Server ↔ Client Transport & Event Schema — Design Record

Status (2026-10-26): Design record. Ruled 2026-07-28; the server was built 2026-08-18 to
2026-08-20 and the frontend after it. Sections §6b and §6c (2026-08-20), §6d (2026-09-09) and §8b
(2026-10-06, extended 2026-10-17) were added later. The mechanisms hold as ruled; dated notes mark
the places where the build departed. The status in the box below was true on 2026-07-28.

> **What this is:** the decision record for how the game backend talks to the frontend — the
> transport (SSE + POST), the wire pattern (an event log the client folds), the event schema
> (one discriminated union with audience filtering), and the relationship to LangGraph's own
> state. Each section states the problem, the chosen design, the alternatives considered and
> why they were dropped, and the trade-off knowingly accepted.
>
> **Status (2026-07-28):** design ruled; implementation of `server/schemas/events.py` in
> progress; server app + frontend not yet built. Companion docs: `frontend/design_log.md`
> (product design, esp. §8 pacing and §11 ghost mode), `Agents/schemas/game_events.py`
> (the internal transcript records these wire events are translated from).

---

## 1. The big picture — what actually travels

Three kinds of traffic cross the server↔client boundary, and only three:

| # | Payload | Direction | Channel | When |
|---|---------|-----------|---------|------|
| 1 | **GameConfig** | client → server | plain POST `/games` | once, at game start |
| 2 | **GameEvent stream** | server → client | SSE `/games/{id}/stream` | continuously, as the game runs |
| 3 | **input_request / HumanTurnResponse** | server → client / client → server | SSE event / plain POST `/games/{id}/action` | each human turn |

[2026-10-26: as built (2026-08-18) the stream is `GET /games/{id}/events` and a turn is
`POST /games/{id}/turns` (`server/routes/games.py::event_stream`, `::submit_turn`). Later routes
sit beside them: `POST /games/{id}/key` and `/draft`, `GET /games/{id}/ledger`, and the room doors
in `server/routes/rooms.py` (join, rejoin, leave, close, lock, start, character). The two rules
below still hold: everything the client sends is a plain request, and SSE only carries server to
client.]

Two rules fall out of this table and never bend:

- **SSE only ever carries server → client data.** Anything the client sends (config, a vote,
  a speech) is an ordinary HTTP POST. SSE is a one-way pipe by design, not by limitation.
- **`input_request` and `HumanTurnResponse` are a matched pair, not one payload.** The server
  asks over SSE ("your turn — here are your legal targets"); the human answers over POST.
  They travel on different channels in different directions, linked by a `request_id`
  (a late or duplicate answer gets a 409, not a silent double-apply).

---

## 2. Transport: SSE + POST — not WebSockets, not a message broker

### The decision rule

> **Look at the *upstream* direction (client → server). If it is discrete, human-paced
> actions, SSE + POST wins. If it is machine-paced, high-frequency, or binary, you need
> WebSockets.**

Our upstream is a human clicking "vote" a few times per minute at most. That is the textbook
SSE + POST case.

### Why the FastAPI app does not own an HTTP client

`POST` and SSE describe the wire protocol, not which process needs an HTTP client library.
The browser initiates both connections: `fetch` sends the ordinary GET/POST requests and
`EventSource` opens the long-lived SSE request. Uvicorn accepts those connections, FastAPI
dispatches them to route handlers, and Starlette writes either a finite response or an SSE
`StreamingResponse` back over the connection the browser already opened. Returning or streaming
a response does not require FastAPI to initiate a second request to the frontend, so the app does
not need an app-owned `httpx.AsyncClient` or `aiohttp.ClientSession` for this boundary.

The Docker network does not change that classification: direction is determined by which process
opens the connection. A browser or frontend-server call to FastAPI is outbound from that caller
and inbound to FastAPI, even when both containers share a private network. If FastAPI later calls
another HTTP service directly, that would be outbound from FastAPI and one shared, lifespan-owned
HTTP client should be added to the app resource container. Today the LLM, embedding, and Langfuse
SDKs manage their own underlying HTTP transports; Postgres connections are separately owned
non-HTTP network resources. Starlette's HTTPX-backed `TestClient` is test infrastructure, not a
production application resource.

### Why not WebSockets

| Consideration | SSE + POST | WebSockets |
|---|---|---|
| Fits our traffic shape | ✅ downstream stream + occasional upstream POSTs | ✅ but overkill |
| Auto-reconnect with resume point | ✅ built into `EventSource` (`Last-Event-ID`) | ❌ hand-rolled |
| Plain HTTP toolchain (auth, proxies, curl-debuggable) | ✅ | ⚠️ separate upgrade path, separate middleware |
| Needed for bidirectional? | POST covers our upstream fine | only wins when upstream is *continuous* |

The trap to avoid: "games like Town of Salem use WebSockets, so a game needs WebSockets."
Real-time *multiplayer* games have machine-paced upstream (cursor positions, keystroke-speed
chat, presence pings). Our upstream is a turn-based click. **"Uses WS in the wild" ≠ "needs
WS"** — much of the wild is ecosystem inertia.

*Trade-off accepted:* if a future feature ever needs continuous upstream (live voice, shared
cursors), SSE won't stretch to it and that feature would get its own WS endpoint. No current
or planned feature does.

### Why no message broker (Redis Streams etc.)

A broker earns its complexity when producers and consumers live in **different processes**.
Our server is a single asyncio FastAPI process: the game loop (producer) and the SSE
connections (consumers) share one event loop. The in-process equivalent is trivial:

- one append-only in-memory list of events per game (the log),
- one `asyncio.Queue` per connected subscriber (the fan-out).

We wrap this in a small `EventBus` class so that *if* the server ever splits into multiple
processes, the swap to Redis is one class, not a rewrite. That's insurance, not speculation —
we don't build the Redis path until a second process exists.

[2026-10-26: no `EventBus` class was built. `server/game/game_session.py::GameSession._deliver`
puts each event into every subscriber's `asyncio.Queue` directly, and the log is
`GameSession.log`; `::subscribe` and `::unsubscribe` manage the queues. The single-process
argument holds; those three methods are what a broker would replace.]

---

## 3. Wire pattern: an event log the client folds

### The four ways to keep a client in sync

When a server pushes updates over SSE, there are four broad patterns:

| Pattern | Each message contains | Example | History kept? |
|---|---|---|---|
| **State sync** | the full current state | Dota Oracle predictor (this owner's other project) | no |
| **Delta sync** | a diff/patch against last state | JSON Patch streams | no |
| **Event log** ← ours | one discrete fact ("p3 voted p5") | this project | **yes — the log IS the history** |
| **Notify-and-pull** | "something changed, come fetch" | webhook-style | no |

### The selection heuristic

> **Does the history itself have product value?** If yes → event log. If only the latest
> state matters → state sync.

For the Dota predictor, only the current prediction matters; last minute's prediction is
garbage — state sync was correct there. For werewolf, the history **is** the product three
times over:

1. **Live play** — the transcript on screen is the accumulated events.
2. **Reconnect** — a returning client replays the events it missed (§7).
3. **Replay mode** — a finished game's event file *is* the free-tier product, and the X-ray
   inspector is a richer read of the same log (§5, observer tier).

One list of ordered events, three consumers. State sync would rebuild each of those three as
a separate feature; the event log gets them from one artifact.

### What the client does with events

The frontend holds a **board state** (transcript, dead roster, phase, tally…) that is a pure
fold of events — a ~40-line reducer:

```ts
function onEvent(board: Board, e: GameEvent): Board {
  switch (e.type) {
    case "speech":       return { ...board, transcript: [...board.transcript, e] };
    case "death":        return { ...board, deadRoster: [...board.deadRoster, e],
                                  alive: board.alive.filter(p => p !== e.player) };
    case "phase_change": return { ...board, phase: e.phase, day: e.day };
    // ... exhaustive — the compiler errors if a variant is unhandled
  }
}
```

Key property: **the board is a disposable derived cache.** Throw it away, refold the log,
get it back. The client is never the source of truth for anything. And the frontend contains
**zero LangGraph code** — it speaks only `GameEvent`.

---

## 4. What this is NOT: pure event sourcing (a naming collision, defused)

"Event sourcing" names two different things at two different layers, and conflating them is
the most common critique this design will meet:

- **Layer 1 — wire format:** "send small facts; the client accumulates them." We do this.
- **Layer 2 — persistence architecture:** "the event log is the *database*; application
  state is derived by replaying it; the engine itself runs on the log." We deliberately do
  **not** do this.

> **One-liner: event-style on the wire, checkpoint-based underneath.**

### Where each truth lives

| Record | Is the authority for | If lost |
|---|---|---|
| **LangGraph checkpoint** | running the game: resume, HITL interrupts, crash recovery | a running game cannot continue |
| **Event log** | what each audience saw; replay mode; the X-ray record of *finished* games | running game unaffected; replay/history lost |
| **Client board state** | nothing — disposable render cache | refold the log |

Note the lifecycle split: for a **running** game the checkpoint is boss; for a **finished**
game the event log is the authoritative record (finished-game checkpoints are disposable).
That's why "presentation stream" undersells the log — the honest term is a **durable,
audience-filtered domain-event projection**.

### Why pure event sourcing was dropped

The litmus test: *"delete every LangGraph checkpoint — can the game restart from the events
alone?"* For us, no, and intentionally so. Making the answer yes would require:

1. **Rewriting the engine's memory.** In pure ES, reading state means folding the log and
   writing state means appending an event — the log IS the engine's memory. LangGraph
   already gives us exactly that fold structure internally (nodes emit deltas, reducers fold
   them, checkpoints persist it), with durability included. Pure ES means re-implementing
   what LangGraph already does, around a store we'd have to build.
2. **The marquee ES benefit has nothing to bite on.** ES's headline promise is "rebuild any
   state by replaying the log." We already own rebuild-and-resume via checkpoints. Building
   a second, everything-included record to earn an ability we have is work with no payoff.
3. **It would force every secret into one canonical log.** For replay-to-rebuild to work,
   the log must contain role assignments, night targets, scheduler internals — and that same
   log is what the server reads to feed clients. Every client-facing read would then touch a
   store containing all secrets, protected only by filtering code being correct forever.
   Our split is safer *by construction*: engine internals are never written into the wire
   log at all — you can't leak what isn't in the store (§6).

### Relationship between the log and LangGraph's records

The event log is **not** extracted from checkpoints. It is a translation of the stream of
*committed state updates*, observed live:

```
1. EVERYTHING that happens during execution
   (LLM calls, retries, validation failures, novelty-gate deliberation, prompt building)
        │   most of this never touches state — invisible to the stream by construction
        ▼
2. COMMITTED STATE UPDATES            ← what stream_mode="updates" hands the server
   {day_channel: [entry]}, {dead_roster: [record]}, {current_phase: "night"} ...
        │   translate() — the hand-written mapping (§8)
        ▼
3. THE EVENT LOG
   SpeechEvent, DeathEvent, PhaseChangeEvent ... (renamed, reshaped, audience-tagged)
```

A checkpoint is a *snapshot*; the log is a *history*. They are siblings derived from the
same execution, not parent and child. Two log entries come from outside the update stream:
`input_request` (born from the `__interrupt__` control signal) and `turn_started` (the one
deliberate pre-commit event — see §9).

### Caveat: checkpoint storage grows quadratically (bounded, mitigated, upgrade path known)

Verified in installed source (`langgraph 1.1.10` / `langgraph-checkpoint 4.1.1`, 2026-07-28):
append channels checkpoint their **full current value** every superstep they change
(`BinaryOperatorAggregate.checkpoint()` returns `self.value`), so cumulative checkpoint
bytes over a game grow triangularly — O(n²) across the history, though each *individual*
checkpoint is O(n) and unchanged channels are never re-serialized (savers write blobs only
for `new_versions`).

- **Why it doesn't bite here:** a full game's transcript is ~100 KB across a bounded run
  (~10 days, then over) → a few MB per game thread. Noise.
- **The real mitigation is retention, not channel format:** resume needs only the latest
  checkpoint, and the checkpoint's authority ends when the game does (see the truth table
  above). M2 rule: *finished game → event log persisted → checkpoint thread deleted.*
  [2026-10-26: the deletion half of the M2 rule was never built. Finished games keep their
  checkpoint threads: nothing in `server/` deletes one, and design notes §8 records deletion as a
  retention policy not yet ruled. Retention as built is `seat_continuity.md` §7: the sweeper
  marks abandoned games dropped and deletes nothing.]
- **Upgrade path if the live service ever cares:** `langgraph 1.2` introduced
  `DeltaChannel` (`langgraph.channels.delta`) — per-step delta blobs + a full snapshot
  every `snapshot_frequency` steps (default 50), turning storage O(n²) → O(n) with resume
  bounded by walk-back-to-nearest-snapshot. Drop-in annotation swap for plain list-append
  channels (reducer must be batching-invariant; check the custom `merge_strategies` reducer
  before converting). Old full-value checkpoints migrate gracefully as base state. Not
  adopted at time of writing (we're on 1.1.10); revisit at the next LangGraph bump.
  Aside: `DeltaChannel` is LangGraph adopting for persistence the same
  deltas-plus-periodic-snapshot shape this design uses on the wire (§3, §7).

---

## 5. The event schema: one flat union, audience as routing

### Shape

One file (`server/schemas/events.py`), one vocabulary: ~12 small Pydantic classes, each a
complete self-describing fact, joined in a discriminated union:

```python
class SpeechEvent(BaseModel):
    type: Literal["speech"] = "speech"
    seq: int          # monotonic per game — the ordering + resume cursor
    day: int
    player: str       # or "game_master"
    message: str

GameEvent = Annotated[
    SpeechEvent | DeathEvent | VoteCastEvent | PhaseChangeEvent | ...,
    Field(discriminator="type"),
]
```

Every SSE message is **one small complete event** — never a growing blob, never a partial
patch.

### What qualifies as an event at all

> **An event is a committed game fact that at least one audience is entitled to learn.**

Two tests, both must pass:

1. **Committed** — it became game truth (a state commit; not a retry, not a gated
   candidate presented as speech). This is the §8 emission rule restated as a schema rule.
2. **Non-empty audience** — some seat, faction, or the observer/X-ray may know it.
   Scheduler internals fail this test and are never events.

The tempting-but-wrong definition is *"causes a UI change displayed to the user."* That gets
the dependency backwards — the UI is a *consumer* of events, so defining events by UI
effects makes the contract chase the renderer. Two concrete failures: `strategy_note`
changes no live player's UI at all yet clearly qualifies (the post-game X-ray is entitled to
it), and a single `death` event causes *three* UI changes (roster append, alive-list
removal, a toast) — counting by UI mutations would mint three events for one fact. UI change
is a consequence for tiers that have live UIs, not the criterion.

(The one sanctioned exception to test 1 is `turn_started` — pre-commit, but it asserts only
"X's turn began," which is already true when emitted. See §9.)

### The variant criterion — when a fact gets its own type

> **A fact gets its own event type when it has a different SHAPE or a different AUDIENCE —
> never because of who did it, and never because of what it does to the UI.**

The two-question test, both axes checked independently:

1. **Different shape?** It carries different fields than any existing type
   (`wolf_speech` carries `round`; `speech` doesn't → separate types).
2. **Different audience?** Even at identical shape, different clearance → different type —
   because the filter selects *whole events by type*, so audience must be decidable from
   `type` alone (never one type with an "is this the private version?" flag).

Same shape AND same audience → reuse the existing type. The two rejected axes, and why:

- **Who did it** (role-tagged variants): a role tag on day speech changes neither shape nor
  audience for the receiver — all day speech renders as the same chat bubble — so it carries
  zero renderable information while carrying the game's central secret (see the dropped-
  alternatives table below and §6).
- **Type of UI state change** (phase-change vs message-append): *append vs overwrite* is the
  reducer's business, not the vocabulary's. `speech` and `vote_cast` are both client-side
  appends yet are obviously distinct events — distinct *facts*; conversely "day advanced"
  and "phase advanced" are plausibly one fact → one `phase_change` event carrying both
  fields, even though clients fold it as two overwrites. The taxonomy is **domain facts,
  not UI operations** — events say what happened in the game; each client (live board,
  replay theater, X-ray) decides what that does to its own screen.

Putting both criteria together, the decision loop for any candidate fact:

```
Is it committed game truth?                       no → not an event (engine internal)
Is anyone entitled to know it?                    no → not an event
Is it derivable from already-public events?       yes → client-side derived state, not an event
Same shape+audience as an existing type?          yes → reuse that type
Otherwise                                         → new variant + audience entry, done
```

The third line matters more than it looks: a fact can be public *and* wrong to ship.
`no_lynch_streak` is public information, but it is a pure fold of events the client already
receives (`vote_cast`, `death`) — broadcasting it would create two sources of the same truth
that can disagree. Entitled-but-derivable facts are the client reducer's job.

Worked example — a future `heal_result`: committed ✓, healer-seat entitled ✓, no existing
seat-private type with that shape → new variant, `SEAT_PRIVATE` row in the audience map.

### Where events come from: three sources

Deriving the vocabulary from the state schema alone misses events, because not every game
fact lives in state. The stream chunk is `{node_name: delta}`, and **both halves carry
information**:

| Source | What it yields | Examples |
|---|---|---|
| **State deltas** (the dict half) | most events — committed facts | `speech`, `death`, `vote_cast`, `investigation_result` |
| **Interrupt signals** (`__interrupt__` chunks) | the human-turn handshake | `input_request` |
| **Node identity** (the name half) | facts encoded in *graph position*, not data | `phase_change`, `turn_started` |

The third source is easy to miss and worth dwelling on: **phase is not a state key anywhere
in this codebase.** "It's day" means "the `DAY_PHASE` node is running" — the topology encodes
it, so the state never says it. `translate()` therefore keys on node names as well as delta
contents: `INITIALIZE_GAME` commits → `phase_change(day=1)`; `START_VOTING` →
`phase_change("voting")`; `DAY_RESOLUTION` → `phase_change("night")`; `ONE_MORE_DAY` → dawn.

[2026-10-26: the night's source changed before the build. On 2026-08-08 the owner ruled a
`NIGHT_START` marker node (design notes §4), built 2026-08-18: it runs only when the day did not
end the game, and its entry in `server/game/translate.py` emits `phase_change("night")`. So
`DAY_RESOLUTION` announces nothing, and the conditional-edge rule in §8 is history. The point of
this section holds: phase lives in graph position, and the wire must make it data.]

The general statement: some facts live in **data**, some live in **where the program counter
is** — and a wire contract must externalize both, because the client has no program counter.

### The four audience tiers

Audience is a **routing classification, not a schema structure** — the schema file is one
flat list; tiers are rows in a server-side lookup table:

| Tier | Who receives | Example events |
|---|---|---|
| **Public** | every connection | `speech`, `vote_cast`, `death`, `phase_change`, `game_over` |
| **Faction** | wolf seats | `wolf_speech`, `wolf_vote` |
| **Seat** | exactly one player | `role_assigned`, `investigation_result`, `shot_result`, `input_request` |
| **Observer** | **no playing seat, ever** | `strategy_note`, firing reasons, novelty-gate rejections |

```python
AUDIENCE: dict[str, Audience] = {
    "speech": PUBLIC, "death": PUBLIC, ...,
    "wolf_speech": FACTION_WOLF,
    "investigation_result": SEAT_PRIVATE,
    "strategy_note": OBSERVER,
}
```

The audience label is deliberately **not a field on the wire** — it's derivable from `type`,
and shipping it would invite client-side filtering (see §6 for why that's fatal). A dict
also makes the boundary mechanically auditable: an exhaustiveness test asserts every event
type has an audience entry.

**The observer tier is the X-ray.** During live play, observer events are appended to the
log but streamed to nobody. At `game_over`, the clearance flips: the finished game's full
log — thoughts included — unlocks for the (former) player, and replay mode reads it from the
start. Mechanically that's one boolean in the filter predicate
(`allowed(event, seat, game_finished)`), not a second log or format. What the X-ray shows is
what agents *committed* (strategy notes, gated candidates) — recorded state, not raw
chain-of-thought, which is never state and never logged.

### Alternatives considered and dropped

| Alternative | Why dropped |
|---|---|
| **Four per-tier unions / endpoints** | No connection receives exactly one tier — a wolf gets public + faction + seat events *interleaved in one ordered stream*. Per-tier partitions force the client to re-merge (union-of-unions = the flat union with extra ceremony) and turn one `seq` cursor into four. Tiers classify *routing*; types classify *shape* — orthogonal axes, don't fold one into the other. |
| **One big board-state blob per update** | State sync — loses the history that is the product here (§3), and oversends on every tick. |
| **Inheritance (`BaseEvent` subclasses)** | OpenAPI→TS codegen maps `allOf` hierarchies awkwardly; flat siblings with a shared envelope shape cost nothing and generate cleanly. (The minor reason — merely friction.) |
| **Role-tagged variants (`TownSpeechEvent`, `WolfSpeechEvent` for day speech)** | Fatal regardless of implementation: the role tag crosses the wire, and anything on the wire is public to that client (§6). Dead even with flat classes. |
| **One event type with per-audience field redaction** (blank fields per seat) | Leaks become field-level bugs the type system can't see; optional fields make weak TS types (`role?:` — redacted, or not applicable?). Whole-event include/exclude keeps the filter a one-line predicate and the leak test a stream-level assertion. **Rule: a different per-seat version of a fact = a different event type, never a mutated field.** |

*Trade-off accepted:* the flat union grows monotonically — every new fact-shape is a new
class. Fine at ~12–20 variants; would want namespacing at hundreds, which a fixed rulebook
game will never reach.

[2026-10-26: the union now holds 33 durable event types, each with a tier in
`server/schemas/events.py::EVENT_TIERS`, plus one ephemeral type, `PhaseProgress`, which has no
`seq` and is never stored. It is still flat and unnamespaced. Several names in this section's
examples are July's (`strategy_note`, `wolf_speech`, `shot_result`); the current names and tiers
are `EVENT_TIERS`, and `event_derivation.md` gives each node's events. The audience check is an
import-time assertion in the same file rather than a test: a type without a tier stops the server
from starting.]

---

## 6. The security model: the wire is the boundary

> **Anything sent to a client is public to that client.** "The UI doesn't display it" is not
> a defense — the data sits in plaintext in the browser's network tab. This is a social
> deduction game; the entire product is "you don't know who the wolves are," so the
> incentive to press F12 is maximal (and the demo's audience is engineers).

Consequences, all following from that one sentence:

- **Filtering is server-side, per connection, whole-event.** The projection selects which
  events a connection receives; it never edits fields.
- **No secret-bearing metadata rides "hidden" fields** — no role discriminators on public
  events, no audience labels on the wire.
- **The engine's secrets aren't in the wire log at all** (§4) — defense in depth: one class
  of leak is impossible by construction rather than prevented by filtering.
- **The boundary gets a standing test**: `check_event_stream_isolation` joins the existing
  `tests/leak_test.py` `check_*` family, asserting per-seat streams contain no
  out-of-clearance events. Same principle as the prompt-payload leak tests — there the
  boundary is what enters the model's prompt; here it's what crosses the wire.
  [2026-10-26: `check_event_stream_isolation` was never written. The boundary is pinned by
  `tests/server/test_game_session.py::test_faction_reaches_wolves_only`,
  `::test_seat_reaches_the_named_recipient_only` and
  `::test_observer_reaches_nobody_live_and_everybody_after_game_over`, by
  `tests/server/test_translator.py::test_every_emitted_type_is_tier_registered`, and by the
  import-time tier check in `server/schemas/events.py`. The rule they test is
  `server/game/entitlement.py::entitled`. The multiplayer audit (2026-10-15, findings 1 and 2)
  found two side channels these event-level tests could not see, the status's `last_seq` and a
  turn's refusal message; both were fixed then.]

---

## 6b. Seat authentication: proving a seat, not a person (decided 2026-08-20)

§6 decides what a *seat* may see; this section is how a connection proves **which seat it
is**. Until this decision the answer was "it says so in the URL" — `?seat=player_3` was
trusted verbatim, an explicitly-admitted demo hole: anyone with the game URL could read any
seat's role and night results, unlock wolf chat by claiming a wolf seat, or answer another
player's turn.

### The design: a per-seat secret token, and no accounts

There is no login. Each human seat gets a **uuid4 token minted when the seat is claimed**
(`POST /join`, or game creation on the solo door). Holding the token IS the identity — it
proves "owns this seat in this game," nothing more. No cross-game identity, no person
behind it, no password to reset. This is deliberately the same shape as the room's
`host_key` (the sibling credential: "may start this game"): both are delivered exactly once
in a response body and never appear in any later response.

The token maps to an engine seat by **join order**: the orchestrator deals human seats
deterministically (first the pre-shuffle candidate, then post-shuffle extras), so token *i*
owns `human_players[i]`. The mapping resolves lazily — identity binds at INITIALIZE_GAME,
like the roles map, and is re-asked per entitlement check rather than frozen at connect
time (a player's EventSource connects before seats are dealt).

### Why an HttpOnly cookie, not a header or the query string

The constraint that decides everything: **SSE must carry identity, and `EventSource`
cannot set headers.** Whatever channel authenticates the stream has to be one the browser
attaches automatically.

| Channel | Verdict | Why |
|---|---|---|
| `Authorization` header | ❌ | `EventSource` can't set headers — the one connection that most needs identity couldn't carry it |
| Query string (`?token=`) | ❌ | Tokens land in server logs, browser history, and proxies; it's also literally the hole being fixed |
| **HttpOnly cookie** | ✅ | Browsers attach cookies to SSE and `fetch` automatically; `HttpOnly` keeps it out of page JavaScript's reach entirely — an XSS can't exfiltrate seats |

Cookie shape: named per game (`seat_<game_id>`) so one browser can hold seats in several
games; `Path=/games/<id>` so it only rides requests to its own game; `Max-Age` 24h
(comfortably outlives any in-memory game); `SameSite=Lax`.
[2026-10-26: since 2026-08-24 the path carries the browser-visible prefix, `Path=/api/games/<id>`
in production, because the proxy strips `/api` before FastAPI sees the request
(`server/routes/_shared.py::set_seat_cookie`, `server/config.py::ServerSettings.SEAT_COOKIE_PATH_PREFIX`;
`server_encountered_challenges.md` §7).]

**The accepted constraint:** `SameSite=Lax` requires the frontend and API to be
**same-site** — localhost ports in dev, sibling subdomains deployed — and the client must
send credentialed requests (`fetch(..., {credentials: "include"})`,
`new EventSource(url, {withCredentials: true})`). CORS is already credential-enabled with
explicit origins. Truly cross-site hosting would force `SameSite=None; Secure`; we chose
the constraint over the weaker cookie.

### Loss and recovery: the token has two copies

A cookie dies with its browser: switch devices mid-game, clear browsing data, close an
incognito window — the seat's proof is gone. Without accounts there is no "verify it's
really you," so recovery is a **reclaim door, not re-verification**:

1. The join response carries the token **once in the body** alongside the Set-Cookie. The
   frontend stashes it in localStorage — a different lifecycle from cookies, so one copy
   usually survives.
2. `POST /games/{id}/rejoin {token}` re-proves ownership and re-sets the cookie. It works
   in both registry phases (waiting room and running game).
3. Both copies gone (a genuinely new device): the seat is orphaned. The game must not
   stall for it — an orphaned seat and an AFK player are the *same failure mode*, and the
   AFK timer's deterministic defaults (slice 4) keep the game moving either way. That
   convergence is why accounts aren't needed for the demo.
   [2026-10-26: the remedy as built is the delegate, not scripted defaults: an orphaned seat's
   turns are played by its own agent (design notes §7, ruled the same day), and since 2026-10-15
   a seat whose agent has played two turns in a row while it was away has its turns delegated
   at once (`seat_continuity.md` §4). A solo game with an orphaned seat suspends instead, and the
   sweeper drops it after an hour (`seat_continuity.md` §5b, §7).]

**403 is loud on purpose.** A presented-but-unknown token is rejected everywhere — turns,
events, status — never silently downgraded to spectator ("I can't see my role" is a
confusing bug; a 403 is an instruction). Status doubles as the auth probe: the client's
poll hitting 403 is exactly the trigger for its rejoin UX.
[2026-10-26: as built the page reclaims on either of two signals: a 403 (a cookie the server does
not know), or, the commoner case, a status that names nobody while the device holds a token for
the game, because a lost cookie makes `GET /games/{id}` answer as for a spectator rather than fail
(`frontend/src/app/games/[gameId]/_components/GameClient.tsx::GameClient`; `seat_continuity.md`
§2). Since 2026-10-15 the stored copy is cleared only when the server definitely refuses the
token, a 403, 404 or 410 (`frontend/src/lib/request.ts::ApiError.refusesToken`; multiplayer
audit, finding 11).]

### What reconnect costs under this scheme: nothing

`EventSource` auto-reconnect (§7) reuses the original URL and attaches both
`Last-Event-ID` *and* the cookie automatically — identity and cursor both survive a
dropped connection with zero client code. This composability is the quiet payoff of
putting identity in the cookie rather than the URL: the reconnect story (§7) and the
authentication story never had to learn about each other.

> Lifecycle map of everything above plus absence and parking: [`seat_continuity.md`](seat_continuity.md).

## 6c. The room browser: from invite links to a public list (decided 2026-08-20)

Rooms were originally invite-link-only: creating a room gave you a URL, and "who may
join" was decided by who you sent it to — not sharing the link *was* the door policy.
The frontend design upgraded this to a public **room browser** (`GET /rooms`): anyone
on the site can see the waiting rooms and join one. That one change drags three small
features with it, because each replaces something the invite link used to do for free:

- **Room names.** A browsable list of bare UUIDs is unusable, so `POST /rooms` takes an
  optional `name` (capped at 40 characters — it is the one free-text field strangers
  see). Unnamed rooms are legal; the client renders a fallback.
- **The lock (`POST /games/{id}/lock`, host-key-gated).** With invite links, a full
  table stopped getting gate-crashed because nobody else had the link. On a public
  list, the host needs an explicit door: locking bounces new joins (409) without
  touching anyone already seated, and is reversible (`?locked=false`). Locked rooms
  still *appear* in the list, visibly locked — a room vanishing mid-browse reads as a
  bug, a padlock reads as a full table.
- **A listing TTL.** Durability (§6b's sibling work) revives waiting rooms across
  server restarts — which means an abandoned room now lives forever. Left alone, the
  public list would slowly fill with the undead. So the browser hides rooms older than
  `ROOM_LIST_TTL_SECONDS` (default 2 h). Deliberately a *browse filter, not expiry*:
  the direct room URL keeps working past the cutoff, so a slow-gathering friend group
  loses nothing — their room just stops advertising itself to strangers.
  [2026-10-26: since 2026-09-27 the TTL also expires rooms: the sweeper closes a room that has
  not departed within `ROOM_LIST_TTL_SECONDS`, and its URL then answers 410 with the reason
  (`server/game/live_game_registry.py::LiveGameRegistry.expire_rooms`, `::closed_reason`). A
  guest can leave and the host can close the room (`::leave`, `::close`). Rooms are not
  persisted since 2026-09-12 (design notes §12), so a restart closes them too.]

**What was deliberately left out: kicking a seated player** (deferred ruling
2026-08-20). Pre-start, the lock already covers the griefing case at a fraction of the
machinery (a kick must also invalidate the kicked seat's token, or their cookie walks
right back in at start). Post-start, a kick is meaningless — a vanished human's seat
is already absorbed by the AFK delegate ladder. If moderation needs ever grow real,
kick slots in beside lock as a second host-key-gated endpoint.

## 6d. Absent seats: presence decides between delegating and parking (decided 2026-09-09)

Ruled and recorded in [`seat_continuity.md`](seat_continuity.md) — the lifecycle map for disconnection,
the two AFK clocks, delegate-or-park, restart recovery and retention. Kept as a heading here
so the section numbering of the security model stays stable.

---

## 7. Reconnect and catch-up: replay the log, never send the checkpoint

**How reconnect works:** every event carries a per-game monotonic `seq`, sent as the SSE
event id. On a dropped connection, `EventSource` auto-reconnects and sends `Last-Event-ID`;
the server replies with only the **missed suffix** of that seat's filtered log. A fresh
connect (page load) replays the filtered log from `seq` 1. Either way, the client runs the
*same reducer* over the backlog as over live events — reconnect is not a special case.

[2026-10-26: two rulings of 2026-08-18 complete this section; their dated originals are design
notes §6. The cursor travels in two channels: `Last-Event-ID` heals a dropped connection, and
`?last_seq=` tells a fresh EventSource where to start; the header wins when both are present
(`server/routes/games.py::event_stream`). And the cursor is tier-aware: an event at or below it is
skipped only if the viewer was entitled to it live, so the observer backlog still arrives after
game over (`server/routes/games.py::_sse`, its `cursor_skips`). The client's half of catch-up is
in [`client_design/client_design.md`](client_design/client_design.md).]

**Why not send current state (the checkpoint) instead?** Three reasons, in order:

1. **The checkpoint is radioactive.** It contains every secret. Serving state to a seat
   would require a *second* per-seat filter — state-shaped, alongside the event-shaped one —
   doubling the leak surface and the leak-test obligation. The event backlog is by
   construction exactly what that seat was ever allowed to see.
2. **It would need a second wire schema and client path.** A `BoardSnapshot` DTO, its
   codegen, and "install snapshot, reconcile with events already held" client logic — the
   reconcile step is where sync bugs classically live. Suffix replay needs zero new code.
3. **There is no cost to optimize.** A whole game is a few hundred small events — tens of
   KB, folded in milliseconds. Snapshotting is a real optimization for *unbounded* logs
   (an event-sourced bank sends balance + recent deltas); our log is bounded by one game.
   If a future mode ever unbounds it, the snapshot would be a *derived, per-audience* fold
   of the filtered log — never the raw checkpoint (reason 1 is permanent).

---

## 8. Emission: events are born at commit points

The server drives the graph with `stream(..., stream_mode="updates", subgraphs=True)` and
translates each committed state delta into events — a **stream consumer**, requiring no
changes inside the graph:

```
LangGraph node commits a delta ──► stream yields {node: delta} ──► translate() ──► bus.publish(events)
                                   (interrupts arrive as __interrupt__ chunks
                                    in the same iteration → input_request event)
```

Why commit-point emission is a correctness rule, not a convenience: **the novelty gate can
veto a generated speech after generation**, and validation retries can discard model output.
Emitting at "end of LLM generation" would broadcast things that never became game truth
(ghost text that then vanishes). Listening at the commit boundary makes non-truth invisible
by construction — a retried call or gated speech never touches state, so it never becomes a
player-visible event. (The gated *candidate* does surface — as an observer-tier event, which
is exactly the said-vs-thought X-ray material.)

[2026-10-26: the novelty gate was removed on 2026-10-07 with the day's Phase 2. The vetoes now
come from the echo gate on sweep turns (`Agents/turn/echo_gate.py`) and the opening round's filter
(`Agents/turn/round_filter.py`). The argument holds for both: a held line becomes an
observer-tier `pass_marker` carrying `gated_candidate`.]

### Keeping the wire schema honest against the graph schema

Wire events are hand-translated from internal records
(`Agents/schemas/game_events.py` → `server/schemas/events.py`), **not** auto-generated from
them — deliberately: observability fields (`firing_reason`, `gated_candidate`) must not ride
public events, and the split keeps internal refactors from silently changing the public
contract. The coupling is confined to one function plus one alarm:

- **`translate()`** — the single place internal deltas become wire events.
- **An exhaustiveness test** — `assert set(state_keys) == MAPPED | IGNORED`: every state key
  is either explicitly translated or explicitly ignored. Add a state field and forget to
  decide → red test, not silent drift.
  [2026-10-26: built as declared writes per node plus `tests/server/test_engine_sync.py`, not
  this assertion; see the note at the end of the marker table below.]

### Phase events: the marker table (deliberate hardcoding, alarmed)

The updates stream has **no entry signal** — chunks arrive at node *commits*, never at node
starts — so phase transitions are announced at the commit of the node that causes them, via
a hardcoded **marker table** in `translate()`: `INITIALIZE_GAME` → day 1 discussion,
`START_VOTING` → voting, `DAY_RESOLUTION` → night, `ONE_MORE_DAY` → dawn.

Hardcoding is the right call, not a shortcut: the table mirrors the graph topology, which is
itself static, in the same repo, versioned by the same commits — two representations of one
design, changed in the same PR. And there is no non-hardcoded alternative: deriving phases
from chunk namespaces at runtime still needs a mapping from node names to the client-facing
phase vocabulary (which is *designed* — flat, night-opaque — not the graph's internal
names); that's the same table smeared across inference logic, plus lag.

Two rules keep it honest:

- **Conditional edges disambiguate by delta content, not prediction.** `DAY_RESOLUTION`
  branches (night vs game over), so blindly emitting `phase_change("night")` at its commit
  would announce a night that never comes on a game-ending lynch. The branch condition is in
  the delta already (the winner determination): emit `phase_change("night")` only if no
  winner; else emit nothing and let `END_GAME`'s commit produce `game_over` — mirroring the
  routing function's own input, not guessing.
- **The node-axis exhaustiveness alarm** — the marker table's twin of the state-key test:
  `assert graph_node_names == PHASE_MARKERS.keys() | PHASE_IGNORED`. Add a node and forget
  to decide its phase consequence → red test, not silent drift.

[2026-10-26: as built, the night comes from the `NIGHT_START` node (see the note in §5, "Where
events come from"), so the first rule has nothing left to disambiguate. The two alarms were built
as one runtime check and one test. Each translator entry declares the fields its node writes
(`server/game/translate.py::node`, `::silent_node`); the first chunk from an unregistered node, or
carrying an undeclared field, raises `TranslationError`. `tests/server/test_engine_sync.py`
compares the declared fields with the engine's state schemas; no test covers the node axis, so a
new node is caught by the first live game. The as-built table is `server/README.md`, "When the
engine changes". The policy in the next paragraph holds.]

Net effect: `translate()` is not a pure per-chunk function but a small **state machine over
the chunk stream** — per-chunk mapping + the topology table. The general coupling policy
this exemplifies (with the state-key table, the openapi.json drift guard, and the leak
tests): cross-boundary couplings are allowed; *silent* ones are not — name the coupling,
confine it to one place, and put an exhaustiveness alarm on it.

---

## 8b. A human's turn is announced before its step ends (decided 2026-10-06)

**The problem.** A day vote and the night are each one parallel LangGraph step: every
survivor's vote node, or every night actor's branch, runs at once and a barrier node rejoins
them. A human seat's turn is an `interrupt()` inside that step, and LangGraph surfaces an
interrupt only when the *whole* step has finished. So the seat's `input_request` arrived after
the agents' ballots had already dropped into the jar, and a human healer's room opened only
after the pack's entire night talk. Commit-point emission (§8) is exactly right for game truth,
and exactly wrong for *asking*: a question is not truth, and waiting for the step to commit it
costs the human the whole step.

**Options considered.**

1. *Serialise: humans first, then agents.* Split the step in two (a humans-only step, a
   barrier, then the agents). Built and reverted the same day: the prompt opens at once, but
   the agents now wait on the human, so the vote takes human time *plus* agent time, and a
   human healer would hold up the pack. It trades one wait for another.
2. *Block instead of interrupt.* A human node that announces itself and then blocks on the
   session's answer, no `interrupt()` at all. Rejected: the interrupt is what makes a human turn
   durable (a restart recovers from the checkpoint at the interrupt and re-parks the seat), and
   the CLI driver and every HITL test are written against it.
3. *Announce early, commit on the interrupt.* **Chosen.**

**The design.** The routing edge that fans the step out (`fan_out_vote`, `route_night_actors`,
and since Phase 2 of the day `fan_out_round` for the opening, proactive and closing rounds)
writes a custom stream chunk per human solo turn, `human_turn_opened`: player, role, phase,
day, the exact targets the node will offer (the same `valid_targets_for_action` the node
calls) and, for a round turn, `day_round`, which the translator puts on the `input_request` as
`round` so the composer can label the ask. Routing edges run before the step, so the chunk
reaches the server at once, the way `turn_started` already does for "X is thinking".

- **Session.** On the chunk it parks the seat (`announce`) with a request built from the
  announcement, starts the AFK clock, and only then lets the translator emit, so the event is
  born with its deadline. An answer that arrives before the interrupt exists is accepted and
  held in the seat's Future. When the interrupt surfaces, `park` *adopts* the parked question:
  it records the interrupt id to file the answer under and changes nothing else (the clock
  checks the question by identity, so the announced object stays on record). The game task's
  `_collect_answers` then finds the early answer already set and resumes immediately.
- **Translator.** The chunk becomes the one `input_request`; the interrupt for the same
  (player, day, phase) emits nothing. A repeated announcement is dropped by the same key.
  (Corrected 2027-01-01: this said a router runs again on a resume. In small graphs on 1.1.10 it
  does not, because it belongs to the step before the pause. The key is kept as a safeguard.)
- **Engine.** Nothing else changes: the interrupt remains the point where the answer is taken,
  the checkpoint is the same, recovery re-parks from the interrupt as before, and the CLI
  driver (which never sees custom chunks) is untouched.

**What is announced.** The day vote for every seated human, and the four solo night roles
(healer, investigator, serial killer, vigilante) when a human holds one. A human wolf is not:
the pack's talk is sequential inside its branch and already prompts at the turn. Day
discussion is sequential too and needs nothing. *Since 2026-10-17:* a human wolf's skill turn
(the chanteuse's block, the illusionist's conceal) is, from `pack_fan_out_skills`, because the
skill turns run in parallel *inside* the pack's subgraph. Measured on langgraph 1.1.10 with the
server's stream settings: an interrupt in a parallel step at the top level reaches the root
stream at once, but one in a parallel step nested in a subgraph reaches it only when that inner
step ends (the subgraph's own chunk comes at once, and the session acts on root-level interrupts
only). That nesting is the real cause of the original delay: the vote and the rounds run inside
the day's subgraph. The pack's chat and kill are single turns inside its subgraph, and the pack
sits at the top level beside the solo actors, so they prompt at once.

**Invariants to keep.** The announcement must offer exactly the targets the node will accept
(the node still validates). Only the seat's own announcement is written, and `input_request`
is seat-tier, so the announcement reveals nothing to anyone else. The interrupt must never be
skipped on the engine side: it is the commit point, the announcement is a courtesy.

## 9. Typing UX: stream events, not tokens

(Ruled in `design_log.md` §8; recorded here because it's a transport decision.)

An agent's turn is presented as: `turn_started` event → typing indicator → beat → the
committed `speech` event, rendered with a **client-side typewriter effect**. No token
streaming, ever, because:

1. the novelty gate can veto a speech post-generation — streamed tokens would visibly vanish;
2. validation retries would show ghost text;
3. a corrected/retried message breaks the fiction of a character speaking.

`turn_started` is the schema's one deliberate pre-commit event: it announces "X is thinking,"
which is true the moment the node starts, and commits us to nothing about what (or whether)
X will say. The typewriter gives token-streaming's *feel* with none of its truthfulness
problems.

**Mechanism (ruled):** a `get_stream_writer()` one-liner at the top of each turn node — the
single sanctioned graph-code touch in this design. The alternative (listening to the engine's
debug/task-start records) was rejected: those records carry the full role-gated Send payload,
turning a typing indicator into a standing filter-the-firehose security obligation, and their
shape is semi-internal API. The writer emits only what we author (`player`, `day`) — private
data never enters the stream, safe by construction (§6). It fires for human turns too (other
seats see "X is thinking" while the human deliberates); note the interrupt-resume replay
re-runs the node top, so human turns double-fire it — the client treats the typing indicator
idempotently (or the translator dedupes).

[2026-10-26: built from the routing edge instead, on 2026-07-29: `turn_started` is written in
`Agents/nodes/day/flow.py::route_speaker`, which a resume after `interrupt()` does not re-run, so
it cannot double-fire and nothing has to dedupe it (`event_derivation.md`, the `route_speaker`
entry). It is still written through `get_stream_writer()` and still carries only `player` and
`day`. §8b's announcements later took the same route for the same reason.]

### Night pacing: there is deliberately no `night_progress` event

At night, seats without an action (villagers) or whose action resolved early would otherwise
stare at a silent screen. The fix is entirely client-side, because everything needed is
already local: the seat's own `role_assigned` ("you have no night action" / "you act after
the wolves"), `phase_change("night")`, and the night *order*, which is public rulebook
knowledge shipped as a frontend constant. The client fills the silence with ambient pacing
(flavor beats, a fixed-rhythm "night deepens…") that carries no information.

A *truthful* progress signal ("the healer is acting now…") is forbidden, not just skipped:
night sub-phase nodes are routed around when their role is dead, so real progress — even
night *duration* correlating with which sub-nodes ran — is a timing side-channel on
role-aliveness that the dead roster hasn't announced. Night's inner structure maps to:
nothing public; wolf-faction sees its own activity (`wolf_turn_started`); each acting seat
sees its own `input_request`. Public gets exactly two truths: `phase_change("night")` and
dawn's deaths.

[2026-10-26: a night progress bar was added on 2026-07-31 as the ephemeral `phase_progress`
(`server/schemas/events.py::PhaseProgress`, `server/game/pacing.py`). It counts from public
knowledge only, one padded unit per living seat since 2026-10-11, so the ban above on progress
read from the engine stands (`event_derivation.md`, "Ephemeral pacing channel").]

[2026-11-23: a second ephemeral message, `turn_deadline` on the `deadline` channel
(`server/schemas/events.py::TurnDeadline`), carries the deadline now in force for a seat's
open turn, to that seat's own streams only. `input_request.deadline` is the value the turn was
asked with and is never rewritten, while the seat's clock moves afterwards
(`server/game/seat_clocks.py`), so the page counts down to the latest `turn_deadline` and
reads the event's field only to know whether the turn is timed. Before this, a player who came
back to a game that had waited with nobody connected had their turn shut by the old deadline
(`improvements.md` row 67).]

[2027-01-01: a third ephemeral message, `pack_turn` on the `pack_turn` channel
(`server/schemas/events.py::PackTurn`), tells the other wolves which human wolf the pack waits
for, what it is asked (its line, or the kill) and its deadline, when that turn opens, when its
clock moves and when it ends. It goes to wolves' streams only, since it names a night actor.
The page also sends `question_seq`, the `seq` of the `input_request` it answers, with each
`POST /turns`; the server refuses (409) an answer to a turn that is over.]

This is the general division of labor at its sharpest: **the wire promises truth and order;
pacing and drama are the client's job** — the dawn-reveal beat (client may hold rendering
night deaths until the dawn `phase_change`), the typewriter effect, and the night-idle
screen are all the same rule.

---

## 10. How the frontend knows the shapes: generated types, one source of truth

Nobody hand-writes the TypeScript interfaces. The contract has exactly one authoritative
definition — the Pydantic file — and everything downstream is generated or tested against it:

```
server/schemas/events.py  (Pydantic, discriminated union)
        │  app.openapi() dump (script)
        ▼
server/openapi.json       (committed; contains oneOf + discriminator)
        │  openapi-typescript (frontend build step)
        ▼
generated .d.ts           (tagged TS union)
        │  import
        ▼
frontend reducer          (switch on `type`; compiler-enforced exhaustive)
```

- **Drift guard:** a pytest snapshot test (`tests/server/test_openapi_snapshot.py`) compares the
  saved `openapi.json` with the server's own; a schema change that skipped regeneration fails the
  test suite. (Corrected 2026-10-22: there is no CI; an earlier version said CI ran this check.)
- **SSE blind spot, fixed:** OpenAPI doesn't describe SSE payloads, so the union is
  registered in the spec via the replay route
  (`GET /games/{id}/events -> list[GameEvent]`) — a route we want anyway.
  [2026-10-26: `GET /games/{id}/events` became the SSE route itself, so the union enters the
  OpenAPI document through the replay route, `GET /replays/{game_id}`, whose
  `server/schemas/replays.py::ReplayGame` carries it as `events`. The saved document is
  `frontend/src/types/contracts/openapi.json`, not `server/openapi.json`.]
- **Every client build contains the full union** — a villager's client *knows the shape of*
  `wolf_speech`; it just never receives one. Privacy is which events the server put on your
  connection (§6), never which types your client was compiled with.

---

## Appendix: the one-paragraph version

> The backend drives the LangGraph game and, at each committed state update, translates the
> delta into small typed **GameEvents** — one flat discriminated union, each event tagged
> server-side with an audience (public / wolf-faction / single-seat / observer). A per-seat
> server-side filter selects whole events per SSE connection; the client folds its stream
> into a disposable board state with one reducer, and reconnect is just replaying the missed
> suffix by `seq`. Execution truth stays in LangGraph checkpoints; the event log is a
> durable, audience-filtered projection that doubles as the replay product and the post-game
> X-ray. **Event-style on the wire, checkpoint-based underneath** — SSE + POST because the
> upstream is human-paced clicks, and not pure event sourcing because the engine's state
> transitions include LLM decisions: replaying a log can't re-derive those, so making the
> engine run on the log would cost a rewrite to buy nothing, while keeping engine internals
> out of the log entirely removes a class of leaks instead of filtering it.
