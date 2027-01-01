"""Runtime sessions plus the game router's entitlement, pacing, and SSE framing.

The end-to-end test drives a real GameSession over the captured fixture through a fake
graph (zero LLM), asserting the task → translator → log → fan-out pipeline. The interrupt
test proves the full park/validate/resume round-trip with the CLI's HITL contract. No HTTP
server is spun up — the SSE generator is driven directly (it's just an async generator);
the HTTP layer has its own suite (test_http_api.py). Async tests run on pytest-asyncio
(asyncio_mode=auto); shared machinery comes from tests/fixtures + tests/factories.
"""
from __future__ import annotations

import asyncio
import threading
from contextlib import contextmanager
from types import SimpleNamespace

import pytest
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send, interrupt

from Agents.schemas.human_player import HumanTurnRequest
from Agents.state import DayGraphState, OrchestratorGraph
from Agents.turn.human_turn import HumanTurnContractError, validate_human_response
from server.game import game_session as rt
from server.routes.games import _sse, event_stream
from server.game.pacing import PacingTracker
from server.game.entitlement import entitled
from server.schemas import events as ev
from server.game.translate import Translator
from tests.factories.builders import human_turn_request
from tests.fixtures.server import FakeGraph, HangingGraph

ROLES = {"w0": "wolf", "w1": "wolf", "v1": "villager", "inv": "investigator"}


class _TraceRoot:
    trace_id = "stable-game-trace"
    id = "game-root-span"

    def __init__(self):
        self.updates = []
        self.trace_updates = []

    def update(self, **kwargs):
        self.updates.append(kwargs)

    def update_trace(self, **kwargs):
        self.trace_updates.append(kwargs)


async def test_server_session_opens_one_named_trace_in_the_games_session(
        quiet_session, monkeypatch):
    # Arrange: Langfuse replaced by fakes that record the trace and the handler
    captured = {}
    root = _TraceRoot()

    @contextmanager
    def observation(**kwargs):
        captured["observation"] = kwargs
        yield root

    monkeypatch.setattr(rt, "get_langfuse", lambda: SimpleNamespace(
        start_as_current_observation=observation,
    ))

    def create_handler(*, trace_context=None):
        captured["handler_context"] = trace_context
        return "game-handler"

    monkeypatch.setattr(rt, "create_langfuse_handler", create_handler)
    monkeypatch.setattr(rt, "flush", lambda: captured.setdefault("flushed", True))

    session = quiet_session(FakeGraph([]))

    # Act: run the session to its end
    session.start()
    await asyncio.wait_for(session.wait_finished(), timeout=10)

    # Assert
    assert session.config["callbacks"] == ["game-handler", session.usage_meter]
    # No explicit ids anywhere: a seeded trace id made the SDK hang the root under a remote
    # parent that never exists, and ids handed to the handler made the graph's chain span a
    # second root that Langfuse named the trace after. Both nest through the active context.
    assert captured["handler_context"] is None
    assert "trace_context" not in captured["observation"]
    assert captured["observation"]["name"] == "werewolf-game"
    assert root.trace_updates[0]["name"] == "werewolf_game"
    assert root.trace_updates[0]["session_id"] == session.game_id
    assert root.trace_updates[0]["metadata"]["game_id"] == session.game_id
    assert root.trace_updates[-1]["output"]["status"] == "success"
    assert captured["flushed"] is True


async def test_the_server_keeps_running_other_work_while_a_finished_games_spans_are_sent(
        quiet_session, monkeypatch):
    """The send can take seconds when the trace store is slow (5 to 15 s measured with the
    store unreachable). Every viewer of every game is served by the same event loop, so the
    send must not hold it."""
    # Arrange: a send that stays busy until this test, running on the event loop, releases it
    send_started = threading.Event()
    release_send = threading.Event()
    send_finished = threading.Event()
    seen = {}

    def slow_send():
        send_started.set()
        # The bound only ends a failing run: an event loop held by the send never sets it.
        seen["released_during_send"] = release_send.wait(timeout=3)
        send_finished.set()

    monkeypatch.setattr(rt, "flush", slow_send)
    session = quiet_session(FakeGraph([]))

    # Act: the game ends, and while its spans are being sent the event loop does other work
    session.start()
    await asyncio.to_thread(send_started.wait, 10)
    release_send.set()
    await asyncio.to_thread(send_finished.wait, 10)

    # Assert
    assert seen["released_during_send"] is True


async def test_a_game_stopped_at_shutdown_has_its_spans_sent_before_the_stop_returns(
        quiet_session, monkeypatch):
    """Shutdown cancels the game's task. The send happens as the task leaves, and the process
    exits soon after the stop returns, so the stop has to wait for it."""
    # Arrange: a game that never ends by itself, and a send that stays busy until released
    send_started = threading.Event()
    release_send = threading.Event()
    sent = threading.Event()

    def slow_send():
        send_started.set()
        release_send.wait(timeout=3)  # the bound only ends a failing run
        sent.set()

    monkeypatch.setattr(rt, "flush", slow_send)
    session = quiet_session(HangingGraph())
    session.start()
    await asyncio.sleep(0)  # let the task reach the graph

    # Round 1: stop the game as shutdown does; the stop is still waiting while the send runs
    stopping = asyncio.create_task(session.suspend())
    await asyncio.to_thread(send_started.wait, 10)
    finished_early, _ = await asyncio.wait({stopping}, timeout=0.2)
    assert not finished_early

    # Round 2: the send completes, and only then does the stop return
    release_send.set()
    await asyncio.wait_for(stopping, timeout=10)
    assert sent.is_set()


# ---- entitled(): the tier gate ----------------------------------------------------------


def _ev(cls, **kw):
    return cls(seq=1, day=1, **kw)


def test_public_reaches_everyone_including_spectators():
    e = _ev(ev.GmMessage, channel_seq=0, text="dawn")
    assert entitled(e, "", ROLES, False)
    assert entitled(e, "v1", ROLES, False)


def test_faction_reaches_wolves_only():
    # Arrange
    e = _ev(ev.WolfMessage, round=1, wolf="w0", message="target?")

    # Act and assert
    assert entitled(e, "w0", ROLES, False)
    assert not entitled(e, "v1", ROLES, False)
    assert not entitled(e, "", ROLES, False)


def test_seat_reaches_the_named_recipient_only():
    e = _ev(ev.InvestigationResult, player="inv", target="w0", role="wolf")
    assert entitled(e, "inv", ROLES, False)
    assert not entitled(e, "w0", ROLES, False)


def test_observer_reaches_nobody_live_and_everybody_after_game_over():
    e = _ev(ev.NightAction, actor="inv", role="investigator", target="w0")
    assert not entitled(e, "inv", ROLES, False)
    assert all(entitled(e, seat, ROLES, True) for seat in ("", "v1", "w0"))


# ---- seat_for_token(): the proof-of-identity lookup -------------------------------------


def test_token_maps_to_the_dealt_seat_in_join_order(quiet_session):
    """Join order IS deal order: token i owns human_players[i] (the orchestrator
    builds the list deterministically — pre-shuffle candidate, then extras)."""
    # Arrange
    session = quiet_session(FakeGraph([]), seat_tokens=["tok-a", "tok-b"])

    # Round 1: before the deal
    # Before INITIALIZE_GAME lands: valid tokens resolve to "" (seatless), not None.
    assert session.seat_for_token("tok-a") == ""
    assert session.seat_for_token("forged") is None
    assert session.seat_for_token("") is None  # no cookie is never a valid token

    # Round 2: after the deal
    session.human_players = ["player_4", "player_7"]  # what INITIALIZE_GAME sets
    assert session.seat_for_token("tok-a") == "player_4"
    assert session.seat_for_token("tok-b") == "player_7"
    assert session.seat_for_token("forged") is None


def test_owns_mirrors_the_lobby_contract(quiet_session):
    session = quiet_session(FakeGraph([]), seat_tokens=["tok-a", "tok-b"])
    assert session.owns("tok-b") is True
    assert session.owns("forged") is False


# ---- the session over the real captured game --------------------------------------------

async def test_session_replays_the_fixture_end_to_end(quiet_session, fixture_chunks):
    # Arrange
    session = quiet_session(FakeGraph(fixture_chunks))

    # Act: run the fixture game to its end
    session.start()
    await asyncio.wait_for(session.wait_finished(), timeout=30)

    # Assert
    assert session.error is None
    assert session.game_over is True

    expected = Translator()
    n_expected = sum(len(expected.translate(p)) for p in fixture_chunks)
    assert len(session.log) == n_expected
    assert session.public_alive_counts, "census must be derivable from the log"


async def test_sse_replays_the_whole_log_after_game_over(quiet_session, fixture_chunks):
    # Arrange: a game run to its end
    session = quiet_session(FakeGraph(fixture_chunks))
    session.start()
    await session.wait_finished()

    # Act: read the whole stream as a spectator
    frames = []
    gen = _sse(session, "", last_seq=0)
    async for frame in gen:
        if frame.startswith("event: ping"):  # the stream's heartbeat, no event
            continue
        frames.append(frame)
        if len(frames) == len(session.log):
            break
    await gen.aclose()

    # Assert
    # Post-game connection: observer unlock means every event replays, in seq order.
    ids = [int(f.split("\n", 1)[0].removeprefix("id: ")) for f in frames]
    assert ids == [e.seq for e in session.log]
    assert all("event: game" in f for f in frames)


async def test_pre_start_subscriber_still_gets_faction_events(quiet_session, fixture_chunks,
                                                              monkeypatch):
    """Regression: a viewer connecting BEFORE the first chunk is processed must not freeze
    an empty roles map — the translator REBINDS roles at INITIALIZE_GAME, so _sse must
    read them fresh per entitlement check, not capture the reference at connect time."""
    # Arrange: a stream opened as the wolf's seat before the game starts
    expected = Translator()
    for p in fixture_chunks:
        expected.translate(p)
    wolf_seat = next(s for s, r in expected.roles.items() if r in ev.PACK_ROLES)

    session = quiet_session(FakeGraph(fixture_chunks))
    monkeypatch.setattr(session, "seat_of_viewer", lambda token: wolf_seat)  # view as the wolf
    gen = _sse(session, "wolf-token", last_seq=0)

    async def collect():
        async for frame in gen:
            if '"wolf_message"' in frame:
                return True

    # Act and assert: start the game and wait for a wolf message on the stream
    collector = asyncio.ensure_future(collect())
    await asyncio.sleep(0)  # let the generator subscribe while the log is still empty
    session.start()
    try:
        assert await asyncio.wait_for(collector, timeout=30) is True
    finally:
        await gen.aclose()


async def test_postgame_reconnect_cursor_does_not_skip_the_withheld_backlog(
        quiet_session, fixture_chunks):
    """Ruled 2026-08-18 (variant 1): a spectator who watched live up to the end, then
    reconnects AFTER game over, sends a high last_seq — but that cursor only ever covered
    public events. The replay must still deliver the withheld tiers below the cursor,
    and must NOT resend the public events the cursor genuinely covers."""
    # Arrange: a game run to its end, and a cursor past every public event
    session = quiet_session(FakeGraph(fixture_chunks))
    session.start()
    await asyncio.wait_for(session.wait_finished(), timeout=30)

    roles = session.translator.roles
    live_public = [e for e in session.log if entitled(e, "", roles, False)]
    cursor = max(e.seq for e in live_public)  # "I received everything public, live"
    withheld = {e.seq for e in session.log if not entitled(e, "", roles, False)}
    assert withheld, "fixture must contain withheld events for this test to mean anything"

    # Act: reconnect with that cursor
    frames = []
    gen = _sse(session, "", last_seq=cursor)
    async for frame in gen:
        if frame.startswith("event: ping"):  # the stream's heartbeat, no event
            continue
        frames.append(frame)
        if len(frames) == len(withheld):
            break
    await gen.aclose()

    # Assert
    ids = {int(f.split("\n", 1)[0].removeprefix("id: ")) for f in frames}
    assert ids == withheld  # every withheld event arrives; no covered public event resent
    assert all(i <= cursor or i in withheld for i in ids)


async def test_reconnect_header_overrides_the_frozen_query_cursor(
        quiet_session, fixture_chunks):
    """Ruled 2026-08-18 (①): the browser's auto-reconnect reuses the ORIGINAL url verbatim
    (query cursor = a fossil from construction time) and carries its real position in the
    Last-Event-ID header — the header must win when present."""
    # Arrange: a game run to its end, and a cursor past every public event
    session = quiet_session(FakeGraph(fixture_chunks))
    session.start()
    await asyncio.wait_for(session.wait_finished(), timeout=30)

    roles = session.translator.roles
    cursor = max(e.seq for e in session.log if entitled(e, "", roles, False))
    withheld = {e.seq for e in session.log if not entitled(e, "", roles, False)}

    # Act
    # Stale query cursor (0) + living header cursor: header must be used. (The Game
    # dependency is resolved by FastAPI in production; here the session is passed direct.)
    response = await event_stream(session, token="", last_seq=0, last_event_id=str(cursor))
    frames = []
    gen = response.body_iterator
    async for frame in gen:
        if frame.startswith("event: ping"):  # the stream's heartbeat, no event
            continue
        frames.append(frame)
        if len(frames) == len(withheld):
            break
    await gen.aclose()

    # Assert
    ids = {int(f.split("\n", 1)[0].removeprefix("id: ")) for f in frames}
    assert ids == withheld  # header honored: only the withheld backlog replays, not all 0+


async def test_live_unlock_flushes_withheld_backlog_below_a_reconnect_cursor(
        quiet_session, fixture_chunks):
    """Ruled 2026-08-18 (variant 2): a viewer reconnects MID-game with a cursor, then the
    game ends while they are connected. The R7 flush must not treat the cursor as covering
    the withheld events below it."""
    # Arrange
    # Split the fixture at the first point where wolf chat sits BELOW the public
    # high-water mark (a later public event outranks it) — so the reconnect cursor,
    # built from public seqs, is above withheld traffic. Park phase 1 behind a
    # synthetic interrupt there.
    probe, seen, split_at = Translator(), [], None
    for i, p in enumerate(fixture_chunks):
        seen.extend(probe.translate(p))
        wolf_seqs = [e.seq for e in seen if e.type == "wolf_message"]
        public_max = max((e.seq for e in seen
                          if entitled(e, "", probe.roles, False)), default=0)
        if wolf_seqs and min(wolf_seqs) < public_max:
            split_at = i + 1
            break
    assert split_at is not None
    session = quiet_session(FakeGraph(fixture_chunks[:split_at] + [_interrupt_chunk()],
                                      fixture_chunks[split_at:]))
    session.start()
    while not session.pending_requests:
        await asyncio.sleep(0.01)

    roles = session.translator.roles
    cursor = max(e.seq for e in session.log if entitled(e, "", roles, False))
    wolf_below_cursor = {e.seq for e in session.log
                         if e.type == "wolf_message" and e.seq <= cursor}
    assert wolf_below_cursor, "phase 1 must hold withheld wolf chat below the cursor"

    # Act and assert: reconnect with that cursor, then let the game end
    gen = _sse(session, "", last_seq=cursor)  # mid-game reconnector

    async def collect():
        got: set[int] = set()
        async for frame in gen:
            if frame.startswith("id: "):
                got.add(int(frame.split("\n", 1)[0].removeprefix("id: ")))
            if wolf_below_cursor <= got:
                return True

    collector = asyncio.ensure_future(collect())
    await asyncio.sleep(0)          # let the generator subscribe + replay
    session.submit_turn({"message": "hello table"}, seat="player_3")  # resume -> game over
    try:
        assert await asyncio.wait_for(collector, timeout=30) is True
    finally:
        await gen.aclose()


# ---- the interrupt round-trip -----------------------------------------------------------

def _interrupt_chunk() -> dict:
    """A day-channel interrupt chunk, request built by the shared HITL builder."""
    value = human_turn_request(player_id="player_3", phase="day_channel",
                               valid_targets=[], surviving_players=["player_3"]).model_dump()
    return {"type": "updates", "ns": [], "data": {"__interrupt__": [{"value": value, "id": "int-a"}]}}


async def test_interrupt_parks_validates_and_resumes(quiet_session):
    # Arrange: a game parked on a human question
    session = quiet_session(FakeGraph([_interrupt_chunk()], []))
    session.start()
    while not session.pending_requests:
        await asyncio.sleep(0.01)

    # Round 1: an answer that breaks the contract
    # A contract-violating action bounces AND the request stays pending for a retry.
    with pytest.raises(HumanTurnContractError):
        session.submit_turn({"message": "   "}, seat="player_3")
    assert session.pending_requests

    # Round 2: a valid answer
    session.submit_turn({"message": "hello table"}, seat="player_3")
    await asyncio.wait_for(session.wait_finished(), timeout=10)

    assert session.error is None
    # The input_request event sent to the log, seat-tiered to the human.
    (request_event,) = [e for e in session.log if e.type == "input_request"]
    assert request_event.player == "player_3"
    assert request_event.action_kind == "discuss"
    # A lone answer is keyed by its question too: sent bare, the engine could hand it to a
    # later question (test_a_seats_answer_never_reaches_a_later_question).
    assert session._graph.calls[1].resume == {"int-a": {
        "message": "hello table", "pass_turn": False, "target": None, "body": None,
        "role_named": None, "delegate": False}}


async def test_child_namespace_interrupt_mirrors_park_and_send_once(quiet_session):
    """subgraphs=True streams each interrupt twice — child ns first, root mirror after
    (parallel-interrupt probe, 2026-08-19). Only the root copy parks the seat and sends
    an input_request; the child copy is dropped, or every request doubles on the wire."""
    # Arrange: an interrupt streamed twice, from the child namespace and then the root
    root = _interrupt_chunk()
    child = {**root, "ns": ["DAY_PHASE:abc123"]}
    session = quiet_session(FakeGraph([child, root], []))

    # Round 1: run until the seat is parked
    session.start()
    while not session.pending_requests:
        await asyncio.sleep(0.01)

    assert len([e for e in session.log if e.type == "input_request"]) == 1
    assert sorted(session.pending_requests) == ["player_3"]

    # Round 2: the seat answers
    session.submit_turn({"message": "hello table"}, seat="player_3")
    await asyncio.wait_for(session.wait_finished(), timeout=10)
    assert session.error is None


class _GatedGraph(FakeGraph):
    """The vote step as the engine streams it: the announcement first, then (once the test
    lets it) the interrupt that ends the step."""

    def __init__(self, announce, interrupt, gate):
        super().__init__([announce, interrupt], [])
        self.gate = gate

    async def astream(self, payload, *, config, context, stream_mode, subgraphs, version):
        self.calls.append(payload)
        if len(self.calls) == 1:
            yield self.phases[0][0]
            await self.gate.wait()
            yield self.phases[0][1]


def _announce_chunk(player="player_3", phase="day_votes", day=1) -> dict:
    return {"type": "custom", "ns": [], "data": {
        "event": "human_turn_opened", "player": player, "role": "villager", "phase": phase,
        "day": day, "valid_targets": ["p9", "abstain"]}}


async def test_an_announced_vote_opens_at_once_and_its_answer_waits_for_the_interrupt(quiet_session):
    """The announcement parks the seat and sends the one input_request; an answer given
    before the interrupt exists is held and filed under the interrupt's id when it comes."""
    # Arrange: a vote step whose interrupt is held back until the test releases it
    value = human_turn_request(player_id="player_3", phase="day_votes", day=1,
                               valid_targets=["p9", "abstain"]).model_dump()
    interrupt = {"type": "updates", "ns": [], "data": {"__interrupt__": [{"value": value, "id": "int-a"}]}}
    gate = asyncio.Event()
    session = quiet_session(_GatedGraph(_announce_chunk(), interrupt, gate))

    # Round 1: start the game; the announcement parks the seat
    session.start()
    while not session.pending_requests:
        await asyncio.sleep(0.01)
    assert [e.type for e in session.log if e.type == "input_request"] == ["input_request"]
    (opened,) = [e for e in session.log if e.type == "input_request"]
    assert (opened.player, opened.action_kind, opened.candidates) == ("player_3", "vote", ["p9", "abstain"])

    # Round 2: answer before the interrupt, then release it
    session.submit_turn({"target": "p9"}, seat="player_3")  # before the interrupt
    assert not session.pending_requests
    gate.set()
    await asyncio.wait_for(session.wait_finished(), timeout=10)
    assert session.error is None
    # still the one prompt on the wire, and the early answer resumed the engine
    assert len([e for e in session.log if e.type == "input_request"]) == 1
    assert session._graph.calls[1].resume["int-a"]["target"] == "p9"


async def test_an_announced_discussion_turn_may_be_passed(quiet_session):
    """Live testing 2026-10-11: a human in the opening round could not pass. The announced
    question is the one on record, and it was parked with can_pass=False whatever its phase,
    so the pass failed the rules check. A discussion turn may always be passed."""
    # Arrange: an announced opening-round turn whose interrupt is held back
    value = human_turn_request(player_id="player_3", phase="day_channel", day=1,
                               valid_targets=[], can_pass=True, day_round="opening").model_dump()
    interrupt = {"type": "updates", "ns": [], "data": {"__interrupt__": [{"value": value, "id": "int-a"}]}}
    gate = asyncio.Event()
    chunk = _announce_chunk(phase="day_channel")
    chunk["data"]["valid_targets"] = []
    chunk["data"]["day_round"] = "opening"
    session = quiet_session(_GatedGraph(chunk, interrupt, gate))

    # Round 1: start the game and pass before the interrupt
    session.start()
    while not session.pending_requests:
        await asyncio.sleep(0.01)
    session.submit_turn({"pass_turn": True}, seat="player_3")  # before the interrupt
    assert not session.pending_requests

    # Round 2: release the interrupt
    gate.set()
    await asyncio.wait_for(session.wait_finished(), timeout=10)
    assert session.error is None
    assert session._graph.calls[1].resume["int-a"]["pass_turn"] is True


async def test_an_announced_vote_answered_after_the_interrupt_resumes_as_before(quiet_session):
    # Arrange: a vote step whose interrupt follows its announcement at once
    value = human_turn_request(player_id="player_3", phase="day_votes", day=1,
                               valid_targets=["p9", "abstain"]).model_dump()
    interrupt = {"type": "updates", "ns": [], "data": {"__interrupt__": [{"value": value, "id": "int-a"}]}}
    gate = asyncio.Event(); gate.set()
    session = quiet_session(_GatedGraph(_announce_chunk(), interrupt, gate))

    # Round 1: run until the interrupt has parked the seat
    session.start()
    while len(session._graph.calls) < 1 or not session._pending_ids.get("player_3") == "int-a":
        await asyncio.sleep(0.01)
    assert len([e for e in session.log if e.type == "input_request"]) == 1

    # Round 2: the seat answers
    session.submit_turn({"target": "abstain"}, seat="player_3")
    await asyncio.wait_for(session.wait_finished(), timeout=10)
    assert session.error is None
    assert session._graph.calls[1].resume["int-a"]["target"] == "abstain"


def _two_seat_interrupt_chunk() -> dict:
    """One parallel superstep interrupting for two human seats (multi-human room)."""
    def item(player, interrupt_id):
        value = human_turn_request(player_id=player, phase="day_votes",
                                   valid_targets=["p9"]).model_dump()
        return {"value": value, "id": interrupt_id}
    return {"type": "updates", "ns": [], "data": {
        "__interrupt__": [item("player_3", "int-a"), item("player_5", "int-b")]}}


async def test_parallel_interrupts_park_per_seat_and_resume_as_one_batch(quiet_session):
    # Arrange: a game parked on two seats at once
    session = quiet_session(FakeGraph([_two_seat_interrupt_chunk()], []))
    session.start()
    while len(session.pending_requests) < 2:
        await asyncio.sleep(0.01)

    # Round 1: an answer from a seat that owes nothing
    # An unknown-seat submission bounces, state intact.
    with pytest.raises(LookupError, match="player_8"):
        session.submit_turn({"target": "p9"}, seat="player_8")

    # Round 2: the first seat answers
    # First answer: accepted, but the game stays parked on the second seat.
    session.submit_turn({"target": "p9"}, seat="player_3")
    await asyncio.sleep(0.05)
    assert sorted(session.pending_requests) == ["player_5"]
    assert not session.ended

    # Round 3: the second seat answers
    # Last answer completes the batch: one id-addressed mapping resumes the graph.
    session.submit_turn({"target": "p9"}, seat="player_5")
    await asyncio.wait_for(session.wait_finished(), timeout=10)
    assert session.error is None
    resume = session._graph.calls[1].resume
    assert set(resume) == {"int-a", "int-b"}
    assert all(answer["target"] == "p9" for answer in resume.values())


def _closing_then_vote_graph(heard: list):
    """A real engine graph with the shape of a day: one node of the game graph runs the whole
    day as a subgraph, which asks one seat (the discussion), then two seats at once (the
    closing round), then both again (the vote). Each answer is checked as a turn checks it,
    and noted in ``heard`` with the question it reached."""
    def ask(payload):
        request = human_turn_request(**payload)
        answer = validate_human_response(request, interrupt(request.model_dump()))
        heard.append((request.player_id, request.phase, answer.message or answer.target))
        return {}

    def ask_both(node, **over):
        return lambda _: [Send(node, {"player_id": seat, **over}) for seat in ("p1", "p2")]

    talk = {"phase": "day_channel", "can_pass": True}
    day = StateGraph(DayGraphState)
    day.add_node("discuss", lambda _: ask({"player_id": "p1", **talk}))
    day.add_node("round_turn_human", ask)
    day.add_node("START_VOTING", lambda _: {})
    day.add_node("vote_human", ask)
    day.add_edge(START, "discuss")
    day.add_conditional_edges("discuss", ask_both("round_turn_human", **talk), ["round_turn_human"])
    day.add_edge("round_turn_human", "START_VOTING")
    day.add_conditional_edges(
        "START_VOTING", ask_both("vote_human", phase="day_votes", valid_targets=["p3"]),
        ["vote_human"])
    day.add_edge("vote_human", END)
    day_compiled = day.compile()

    def day_phase(_):
        day_compiled.invoke({"current_day": 1})
        return {}

    game = StateGraph(OrchestratorGraph)
    game.add_node("DAY_PHASE", day_phase)
    game.add_edge(START, "DAY_PHASE")
    game.add_edge("DAY_PHASE", END)
    return game.compile(checkpointer=MemorySaver())


async def test_a_seats_answer_never_reaches_a_later_question(quiet_session):
    """The crash of 2026-12-31: a discussion answer, then a closing round of two humans, then
    the vote. The engine kept the discussion answer and gave it to the first voter."""
    # Arrange
    heard = []
    session = quiet_session(_closing_then_vote_graph(heard), seat_tokens=["t1", "t2"],
                            human_players=["p1", "p2"])
    said = []

    async def answer_everything():
        while not session.ended:
            for seat, request in list(session.pending_requests.items()):
                line = f"line {len(said)} from {seat}"
                body = {"target": "p3"} if request.phase == "day_votes" else {"message": line}
                said.append((seat, request.phase, body.get("message") or "p3"))
                session.submit_turn(body, seat=seat)
            await asyncio.sleep(0.01)

    # Act
    session.start()
    await asyncio.wait_for(answer_everything(), timeout=10)

    # Assert: every question got the answer its own seat gave to it
    assert session.error is None
    assert len(said) == 5
    assert sorted(heard) == sorted(said)


# ---- the AFK timer: multi-human games delegate a parked seat's turn ----------------------

async def test_afk_timeout_delegates_the_parked_turn(quiet_session, monkeypatch):
    """The seat is absent but ANOTHER human is watching: at expiry the table delegates
    this one turn to the seat's agent (seat_continuity.md §5, "someone connected")."""
    # Arrange: a short absence grace, and another human watching
    monkeypatch.setattr("server.game.seat_clocks.AFK_TIMEOUT_SECONDS", 10.0)
    monkeypatch.setattr("server.game.seat_clocks.ABSENCE_GRACE_SECONDS", 0.05)
    session = quiet_session(FakeGraph([_interrupt_chunk()], []), seat_tokens=["t1", "t2"],
                            human_players=["player_3", "player_5"])
    session.subscribe("t2")  # the other human's open stream

    # Round 1: run until the seat is parked
    session.start()
    while not session.pending_requests:
        await asyncio.sleep(0.01)
    assert list(session.turn_deadlines) == ["player_3"]  # the client's countdown source
    # The input_request translated from the SAME chunk carries the deadline (parking
    # runs before translation): the countdown rides the push channel, no poll needed.
    (request_event,) = [e for e in session.log if e.type == "input_request"]
    assert request_event.deadline == session.turn_deadlines["player_3"]

    # Round 2: nobody answers
    # Nobody answers: the stopwatch rings, the delegate sentinel resumes the game.
    await asyncio.wait_for(session.wait_finished(), timeout=10)
    assert session.error is None
    assert session._graph.calls[1].resume["int-a"]["delegate"] is True
    assert session.turn_deadlines == {}


def _day_graph_with_a_checkpoint():
    """The real day subgraph, run the way the parent graph runs it (imperatively, from a
    node), under an in-memory checkpointer: the geometry the draft has to read back."""
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import END, START, StateGraph

    from Agents.graphs.day import day_graph_compiled
    from Agents.state import DayGraphState

    def day_phase(state, config):
        day_graph_compiled.invoke(dict(state), config=config)
        return {}

    parent = StateGraph(DayGraphState)
    parent.add_node("DAY_PHASE", day_phase)
    parent.add_edge(START, "DAY_PHASE")
    parent.add_edge("DAY_PHASE", END)
    return parent.compile(checkpointer=InMemorySaver())


async def test_a_draft_previews_the_seats_real_turn_and_changes_nothing(quiet_session, refuse_real_models):
    """The draft reads the paused turn's own input back from the checkpoint and runs the
    seat's agent on it: with no notes, the model gets exactly the prompt the real turn
    would send; notes add one message after it. The game is left as it was."""
    from Agents.nodes.day.actors import discuss
    from tests.factories.scripted_model import FakeModels
    from tests.fixtures.day_discuss_prompt_golden import board, capturing_model, runtime

    # Arrange: a real day graph paused on a human seat's round turn
    graph = _day_graph_with_a_checkpoint()
    session = quiet_session(graph)
    state = board("sentinel")  # the seat drafted below is the lowest id, player_1, the sentinel
    state["human_players"] = state["surviving_villagers"] + state["surviving_wolves"]
    await graph.ainvoke(state, session.config)
    snapshot = await graph.aget_state(session.config, subgraphs=True)
    # The day opens with a round, so every human seat is paused at once; take one of them.
    # The draft must read that seat's own round turn back, as it does a discussion turn.
    interrupt = sorted(snapshot.tasks[0].interrupts, key=lambda i: i.value["player_id"])[0]
    request = HumanTurnRequest.model_validate(interrupt.value)
    seat = request.player_id
    session.park(request, interrupt.id)
    before = await graph.aget_state(session.config, subgraphs=True)

    # Round 1: build the paused turn's payload
    sent: list = []
    models = FakeModels(seat=capturing_model(sent))
    session._context["models"] = models  # the server's own call reads the models from its context
    payload = await session._turn_payload(seat)
    assert payload["player_id"] == seat and payload["human_player"] is True
    assert payload["day_round"] == "opening"

    # Round 2: a draft with no notes, against the AI turn's prompt
    line, left = await session.draft_line(seat, "")
    assert (line, left) == ("player_2, answer the question.", 2)
    # The AI turn in a game set to no deductions, since a human seat never gets them
    # (Agents/deduction/seat_view.py).
    off = {**session.config, "configurable": {**session.config["configurable"], "deduction_mode": "off"}}
    discuss({**payload, "human_player": False}, off, runtime(models))
    assert sent[0] == sent[1]

    # Round 3: a draft with notes
    await session.draft_line(seat, "push on player_2", current="player_2?",
                             seat_notes={"player_5": "quiet"}, suspect="player_2")
    assert sent[2][:-1] == sent[1]
    kind, block = sent[2][-1]
    assert kind == "human" and "push on player_2" in block and "player_2?" in block
    assert "player_5: quiet" in block and "They suspect player_2." in block

    # Round 4: the game is unchanged
    after = await graph.aget_state(session.config, subgraphs=True)
    assert after.tasks[0].state.values == before.tasks[0].state.values
    assert after.tasks[0].state.config == before.tasks[0].state.config  # no new checkpoint
    assert list(session.pending_requests) == [seat]  # still owed; nothing was sent


async def test_a_draft_refuses_a_notebook_naming_a_stranger(quiet_session, monkeypatch):
    # Arrange: a seat with a question in a game of two seats
    session = quiet_session(FakeGraph([]))
    session.log.append(ev.GameStarted(seq=0, day=1, seats=["player_3", "player_5"],
                                      cast_role_counts={"villager": 2}))
    session.pending_requests["player_3"] = human_turn_request(
        player_id="player_3", phase="day_channel", valid_targets=[])

    # Act and assert
    with pytest.raises(ValueError, match="player_9"):
        await session.draft_line("player_3", "", seat_notes={"player_9": "who?"})
    with pytest.raises(ValueError, match="player_7"):
        await session.draft_line("player_3", "", suspect="player_7")
    assert session._drafts_used == {}  # a refused draft is not charged


async def test_drafting_credits_the_wait_and_caps_the_turn(quiet_session, monkeypatch):
    """A draft costs the player no thinking time (the wait is credited back to the clock),
    and a turn allows only so many, so an unhappy drafter cannot stretch the table's wait."""
    import time
    from datetime import datetime, timedelta

    # Arrange: a slow draft model, and a seat parked in a two-human game
    monkeypatch.setattr("server.game.seat_clocks.AFK_TIMEOUT_SECONDS", 10.0)

    def slow_preview(payload, config, runtime, direction):
        time.sleep(0.05)
        return f"{direction}, tidied"

    async def turn_payload(seat):
        return {"player_id": seat}

    monkeypatch.setattr(rt, "preview_discuss", slow_preview)
    session = quiet_session(FakeGraph([_interrupt_chunk()], []), seat_tokens=["t1", "t2"],
                            human_players=["player_3", "player_5"])
    monkeypatch.setattr(session, "_turn_payload", turn_payload)
    session.subscribe("t1")
    session.start()
    while not session.pending_requests:
        await asyncio.sleep(0.01)
    before = datetime.fromisoformat(session.turn_deadlines["player_3"])

    # Round 1: one draft
    line, left = await session.draft_line("player_3", "4 dodging")
    assert left == 2 and line.endswith("4 dodging\nBuild your message around their direction;"
                                       " everything above still applies. Speak this turn"
                                       " (pass_turn=false)., tidied")
    after = datetime.fromisoformat(session.turn_deadlines["player_3"])
    assert after - before >= timedelta(seconds=0.05)  # the wait, credited back
    assert sorted(session.pending_requests) == ["player_3"]  # nothing was sent

    # Round 2: two drafts at once, then the turn's last drafts
    # two at once (two tabs, a script): the second is refused while the first is on its way,
    # and only the one that ran is counted
    both = await asyncio.gather(session.draft_line("player_3", "again"),
                                session.draft_line("player_3", "and again"),
                                return_exceptions=True)
    assert [r[1] for r in both if not isinstance(r, Exception)] == [1]
    assert [str(r) for r in both if isinstance(r, Exception)] == [
        "a draft is already on its way"]
    await session.draft_line("player_3", "")  # no notes: a free draft counts the same
    with pytest.raises(LookupError, match="no drafts left"):
        await session.draft_line("player_3", "one more")

    # Round 3: the seat answers
    session.submit_turn({"message": line}, seat="player_3")
    await asyncio.wait_for(session.wait_finished(), timeout=10)
    assert session.error is None


async def test_afk_timer_never_arms_in_solo(quiet_session, monkeypatch):
    """One human seat = nobody is held hostage; the lone human may think forever."""
    # Arrange
    monkeypatch.setattr("server.game.seat_clocks.AFK_TIMEOUT_SECONDS", 0.02)
    session = quiet_session(FakeGraph([_interrupt_chunk()], []), seat_tokens=["t1"])

    # Round 1: run until the seat is parked, then let time pass
    session.start()
    while not session.pending_requests:
        await asyncio.sleep(0.01)
    assert session.turn_deadlines == {}
    (request_event,) = [e for e in session.log if e.type == "input_request"]
    assert request_event.deadline is None  # no timer, no countdown to render
    await asyncio.sleep(0.1)  # several windows pass; the seat still owes input
    assert sorted(session.pending_requests) == ["player_3"]

    # Round 2: the seat answers
    session.submit_turn({"message": "took my time"}, seat="player_3")
    await asyncio.wait_for(session.wait_finished(), timeout=10)
    assert session.error is None


async def test_afk_stopwatch_dies_with_its_own_question(quiet_session, monkeypatch):
    """Identity, not membership: the stopwatch for an ANSWERED question must not fire
    into the seat's NEXT question (answered at 119s, next turn parks at 119.5s, the
    old stopwatch rings at 120s — the new question keeps its full window)."""
    # Arrange: a seat that answered one question and now owes the next
    monkeypatch.setattr("server.game.seat_clocks.AFK_TIMEOUT_SECONDS", 0.01)
    session = quiet_session(FakeGraph([]), seat_tokens=["t1", "t2"], human_players=["p1", "p2"])
    answered = human_turn_request(player_id="p1")
    next_question = human_turn_request(player_id="p1", day=2)
    session.pending_requests["p1"] = next_question  # the seat owes input — but not THIS

    # Act
    await session.clocks._expire("p1", answered, _now())  # the stale stopwatch rings

    # Assert
    assert session.pending_requests == {"p1": next_question}  # untouched


# ---- presence: the table decides between delegating and parking (seat_continuity §3–§5)

def _now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc)


def _seconds_left(session, seat) -> float:
    from datetime import datetime
    return (datetime.fromisoformat(session.turn_deadlines[seat]) - _now()).total_seconds()


def _park(session, seat="p1", **over):
    """Hand-park one question on a seat, the way _on_chunk does, and arm its clock."""
    request = human_turn_request(player_id=seat, **over)
    session.pending_requests[seat] = request
    session._pending_ids[seat] = seat
    session._pending_answers[seat] = asyncio.get_running_loop().create_future()
    session.parked_since = _now()
    session.clocks.arm(request)
    return request


@pytest.mark.timing
async def test_afk_expiry_parks_when_nobody_is_connected(quiet_session, monkeypatch):
    """No human stream at all: the delegate is NOT submitted. The question keeps
    waiting like a solo game, the graph idles, and the countdown is withdrawn.

    Waits real time, so it can fail on a slow machine; if it fails alone, rerun it once
    before investigating."""
    # Arrange
    monkeypatch.setattr("server.game.seat_clocks.AFK_TIMEOUT_SECONDS", 10.0)
    monkeypatch.setattr("server.game.seat_clocks.ABSENCE_GRACE_SECONDS", 0.05)
    session = quiet_session(FakeGraph([_interrupt_chunk()], []), seat_tokens=["t1", "t2"])

    # Act: run until the seat is parked, then let several grace windows pass
    session.start()
    while not session.pending_requests:
        await asyncio.sleep(0.01)
    await asyncio.sleep(0.2)  # several grace windows pass

    # Assert
    assert sorted(session.pending_requests) == ["player_3"]  # still parked
    assert session.turn_deadlines == {} and session.clocks._tasks == {}
    assert len(session._graph.calls) == 1  # never resumed
    assert not session.ended


async def test_connected_seat_keeps_the_full_thinking_window(quiet_session, monkeypatch):
    # Arrange
    monkeypatch.setattr("server.game.seat_clocks.AFK_TIMEOUT_SECONDS", 10.0)
    monkeypatch.setattr("server.game.seat_clocks.ABSENCE_GRACE_SECONDS", 0.5)
    session = quiet_session(FakeGraph([]), seat_tokens=["t1", "t2"], human_players=["p1", "p2"])
    session.subscribe("t1")

    # Act
    _park(session)

    # Assert
    assert _seconds_left(session, "p1") > 9


async def test_absent_seat_gets_the_grace_not_the_thinking_window(quiet_session, monkeypatch):
    # Arrange
    monkeypatch.setattr("server.game.seat_clocks.AFK_TIMEOUT_SECONDS", 10.0)
    monkeypatch.setattr("server.game.seat_clocks.ABSENCE_GRACE_SECONDS", 0.5)
    session = quiet_session(FakeGraph([]), seat_tokens=["t1", "t2"], human_players=["p1", "p2"])

    # Act
    _park(session)

    # Assert
    assert 0 < _seconds_left(session, "p1") <= 0.5


async def test_stream_drop_starts_the_grace_and_a_return_lifts_it(quiet_session, monkeypatch):
    """Mid-turn disconnect: the effective deadline drops to the grace. Reconnect: it
    goes back to the ORIGINAL thinking deadline — absence never extends the clock."""
    # Arrange: a connected seat parked on a question
    monkeypatch.setattr("server.game.seat_clocks.AFK_TIMEOUT_SECONDS", 10.0)
    monkeypatch.setattr("server.game.seat_clocks.ABSENCE_GRACE_SECONDS", 0.5)
    session = quiet_session(FakeGraph([]), seat_tokens=["t1", "t2"], human_players=["p1", "p2"])
    q = session.subscribe("t1")
    _park(session)
    thinking = session.turn_deadlines["p1"]

    # Round 1: the seat's stream drops
    session.unsubscribe(q)
    assert _seconds_left(session, "p1") <= 0.5
    assert sorted(session.pending_requests) == ["p1"]  # not delegated on the drop itself

    # Round 2: the seat returns
    session.subscribe("t1")
    assert session.turn_deadlines["p1"] == thinking


@pytest.mark.timing
async def test_a_seat_that_left_hands_its_turns_over_at_once_until_it_returns(
        quiet_session, monkeypatch):
    """Two turns in a row played by its agent while the seat had no connection: it is taken
    to have left, and its next question goes to the agent at once instead of after the
    grace. Connecting again ends that.

    Waits real time, so it can fail on a slow machine; if it fails alone, rerun it once
    before investigating."""
    # Arrange: a seat with no connection, while another human is at the table
    monkeypatch.setattr("server.game.seat_clocks.AFK_TIMEOUT_SECONDS", 10.0)
    monkeypatch.setattr("server.game.seat_clocks.ABSENCE_GRACE_SECONDS", 0.5)
    session = quiet_session(FakeGraph([]), seat_tokens=["t1", "t2"], human_players=["p1", "p2"])
    session.subscribe("t2")  # the friend still at the table

    # Round 1: two turns pass to the agent, then a third question is parked
    for _ in range(2):
        _park(session)
        assert 0.4 < _seconds_left(session, "p1") <= 0.5  # the grace
        await asyncio.sleep(0.6)
        assert "p1" not in session.pending_requests  # played by p1's agent
    _park(session)
    assert _seconds_left(session, "p1") <= 0.01  # gone: no grace
    await asyncio.sleep(0.05)
    assert "p1" not in session.pending_requests

    # Round 2: the seat comes back, then a question is parked
    q = session.subscribe("t1")  # p1 is back
    session.unsubscribe(q)
    _park(session)
    assert 0.4 < _seconds_left(session, "p1") <= 0.5  # the grace again


@pytest.mark.timing
async def test_returning_seat_unparks_and_the_others_get_the_grace(quiet_session, monkeypatch):
    """A parked table (two absent seats). One human comes back: their own question gets
    a fresh thinking window; the other absent seat gets the grace, and at ITS expiry
    the presence test now finds someone — so that turn is delegated.

    Waits real time, so it can fail on a slow machine; if it fails alone, rerun it once
    before investigating."""
    # Arrange: a table parked on two absent seats
    monkeypatch.setattr("server.game.seat_clocks.AFK_TIMEOUT_SECONDS", 10.0)
    monkeypatch.setattr("server.game.seat_clocks.ABSENCE_GRACE_SECONDS", 0.05)
    session = quiet_session(FakeGraph([]), seat_tokens=["t1", "t2", "t3"],
                            human_players=["p1", "p2", "p3"])
    _park(session, "p1")
    _park(session, "p2")
    await asyncio.sleep(0.2)
    assert session.turn_deadlines == {} and session.clocks._tasks == {}  # parked

    # Act: one seat comes back
    session.subscribe("t1")

    # Assert
    assert _seconds_left(session, "p1") > 9        # fresh window for the returner
    assert 0 < _seconds_left(session, "p2") <= 0.05  # grace for the still-absent seat
    await asyncio.sleep(0.2)
    assert sorted(session.pending_requests) == ["p1"]  # p2 delegated, p1 still theirs
    assert session._pending_answers["p2"].result()["delegate"] is True


@pytest.mark.timing
async def test_a_long_park_gives_every_waiting_seat_a_fresh_window(quiet_session, monkeypatch):
    """The park outlasted the thinking window (a table left over lunch). When one human
    returns, the still-absent seat must get the grace, not an instant delegation off a
    deadline that is hours in the past.

    Waits real time, so it can fail on a slow machine; if it fails alone, rerun it once
    before investigating."""
    from datetime import timedelta

    # Arrange: a table parked on two absent seats for longer than the thinking window
    monkeypatch.setattr("server.game.seat_clocks.AFK_TIMEOUT_SECONDS", 10.0)
    monkeypatch.setattr("server.game.seat_clocks.ABSENCE_GRACE_SECONDS", 0.05)
    session = quiet_session(FakeGraph([]), seat_tokens=["t1", "t2", "t3"],
                            human_players=["p1", "p2", "p3"])
    _park(session, "p1")
    _park(session, "p2")
    await asyncio.sleep(0.2)
    assert session.clocks._tasks == {}  # parked
    session.clocks._thinking["p2"] = _now() - timedelta(hours=3)  # the park ran long

    # Act: one seat comes back
    session.subscribe("t1")

    # Assert
    assert _seconds_left(session, "p1") > 9
    assert 0 < _seconds_left(session, "p2") <= 0.05  # the grace, not the past
    assert sorted(session.pending_requests) == ["p1", "p2"]  # nothing delegated yet
    await asyncio.sleep(0.2)
    assert sorted(session.pending_requests) == ["p1"]
    assert session._pending_answers["p2"].result()["delegate"] is True


def _deadline_frames(queue) -> list[ev.TurnDeadline]:
    """Take every deadline frame waiting in one stream's queue, in the order it was sent."""
    frames = []
    while not queue.empty():
        kind, frame = queue.get_nowait()
        if kind == "deadline":
            frames.append(frame)
    return frames


@pytest.mark.timing
async def test_a_seat_returning_to_a_parked_game_is_sent_its_new_deadline(
        quiet_session, monkeypatch):
    """The turn request event keeps the deadline it was asked with. A game that waited with
    nobody connected gives the returning seat a new one, and the stream must say so, or the
    page counts down to the old one and shuts a turn the server is still waiting on.

    Waits real time, so it can fail on a slow machine; if it fails alone, rerun it once
    before investigating."""
    # Arrange: a game parked on one absent seat, its first deadline gone
    monkeypatch.setattr("server.game.seat_clocks.AFK_TIMEOUT_SECONDS", 10.0)
    monkeypatch.setattr("server.game.seat_clocks.ABSENCE_GRACE_SECONDS", 0.05)
    session = quiet_session(FakeGraph([]), seat_tokens=["t1", "t2"],
                            human_players=["p1", "p2"])
    _park(session, "p1")
    await asyncio.sleep(0.2)
    assert session.turn_deadlines == {}  # parked: no deadline in force

    # Act: the seat comes back
    queue = session.subscribe("t1")

    # Assert: the last frame on its stream is the deadline now in force
    frames = _deadline_frames(queue)
    assert frames, "the returning seat was sent no deadline"
    assert frames[-1] == ev.TurnDeadline(player="p1", deadline=session.turn_deadlines["p1"])
    assert _seconds_left(session, "p1") > 9


async def test_a_deadline_is_sent_only_to_the_seat_it_belongs_to(quiet_session, monkeypatch):
    """A deadline says that a seat owes a turn, and at night that names a private actor. It
    goes to that seat's own streams: not to another seat's, and not to a spectator's."""
    # Arrange: three streams open, none owing anything yet
    session = quiet_session(FakeGraph([]), seat_tokens=["t1", "t2"],
                            human_players=["p1", "p2"])
    own, other, spectator = (session.subscribe(token) for token in ("t1", "t2", ""))

    # Act: p1 is asked a question
    _park(session, "p1")

    # Assert
    assert [frame.player for frame in _deadline_frames(own)] == ["p1"]
    assert _deadline_frames(other) == [] and _deadline_frames(spectator) == []


async def test_a_stream_carries_a_deadline_frame_without_a_number(quiet_session):
    """The deadline is not a saved event: its frame has no id line, so it does not move the
    position a reconnecting page reports, and it reaches the page on its own channel."""
    # Arrange: p1 connected through the real stream handler, then asked a question
    session = quiet_session(FakeGraph([]), seat_tokens=["t1", "t2"],
                            human_players=["p1", "p2"])
    gen = _sse(session, "t1", last_seq=0)
    await anext(gen)  # the opening ping; the stream is now subscribed
    _park(session, "p1")

    # Act
    frame = await anext(gen)
    in_force = session.turn_deadlines["p1"]  # read before closing: a seat leaving moves it
    await gen.aclose()

    # Assert
    assert frame.startswith("event: deadline\n") and "id:" not in frame
    assert f'"deadline":"{in_force}"' in frame


async def test_solo_games_ignore_presence(quiet_session, monkeypatch):
    # Arrange: a solo seat with a question
    monkeypatch.setattr("server.game.seat_clocks.ABSENCE_GRACE_SECONDS", 0.01)
    session = quiet_session(FakeGraph([]), seat_tokens=["t1"], human_players=["p1"])
    request = human_turn_request(player_id="p1")
    session.pending_requests["p1"] = request

    # Act: the seat's stream drops and comes back
    q = session.subscribe("t1")
    session.unsubscribe(q)
    session.subscribe("t1")
    await asyncio.sleep(0.05)

    # Assert
    assert session.turn_deadlines == {} and session.clocks._tasks == {}
    assert session.pending_requests == {"p1": request}


async def test_answer_cancels_the_stopwatch(quiet_session, monkeypatch):
    # Arrange
    monkeypatch.setattr("server.game.seat_clocks.AFK_TIMEOUT_SECONDS", 10.0)
    session = quiet_session(FakeGraph([]), seat_tokens=["t1", "t2"], human_players=["p1", "p2"])
    session.subscribe("t1")
    _park(session, valid_targets=["p2"])

    # Act
    session.submit_turn({"target": "p2"}, seat="p1")
    await asyncio.sleep(0)

    # Assert
    assert session.clocks._tasks == {} and session.clocks._thinking == {}


def test_spectators_never_count_as_presence(quiet_session):
    # Arrange
    session = quiet_session(FakeGraph([]), seat_tokens=["t1", "t2"], human_players=["p1", "p2"])

    # Round 1: two spectators connect
    session.subscribe()      # a spectator: no token at all
    session.subscribe("")    # the same, spelled out
    assert session.connected_seats == set() and not session.humans_present

    # Round 2: a seat connects
    session.subscribe("t2")
    assert session.connected_seats == {"p2"} and session.seat_present("p2")


async def test_sse_registers_the_seat_for_its_lifetime(quiet_session, monkeypatch):
    """The stream's token is the presence signal: subscribed for as long as the
    generator lives, gone the moment it closes."""
    # Arrange
    monkeypatch.setattr("server.routes.games._HEARTBEAT_SECONDS", 0.01)
    session = quiet_session(FakeGraph([]), seat_tokens=["t1", "t2"], human_players=["p1", "p2"])

    # Round 1: open the seat's stream
    stream = _sse(session, "t1", 0)
    # a ping as the stream opens, then one each quiet interval: named, so the page hears it
    assert (await stream.__anext__()).startswith("event: ping")
    assert (await stream.__anext__()).startswith("event: ping")
    assert session.connected_seats == {"p1"}

    # Round 2: close it
    await stream.aclose()
    assert session.connected_seats == set()


async def test_shutdown_cancels_a_parked_game(quiet_session):
    """Lifespan teardown path: a game parked mid-stream is cancelled cleanly —
    _finished still fires (the finally), no pending-task noise on server exit."""
    # Arrange
    session = quiet_session(HangingGraph())

    # Act: start the game, then shut it down
    session.start()
    await asyncio.sleep(0)  # let the task enter astream
    await asyncio.wait_for(session.suspend(), timeout=5)

    # Assert
    assert session.ended


class _FailsAfterGameOverGraph(FakeGraph):
    """Plays the whole game, then the post-game step raises (2026-10-17: a draw's empty winner
    broke the extraction input after END_GAME)."""

    async def astream(self, payload, **kw):
        async for part in super().astream(payload, **kw):
            yield part
        raise ValueError("post-game step failed")


async def test_a_failure_after_game_over_keeps_the_game(quiet_session, fixture_chunks):
    # Arrange
    session = quiet_session(_FailsAfterGameOverGraph(fixture_chunks))

    # Act: run the game to its end
    session.start()
    await asyncio.wait_for(session.wait_finished(), timeout=30)

    # Assert
    assert session.game_over is True
    assert session.error is None  # archived as finished, not dropped


class _KeyEchoAfterGameOverGraph(FakeGraph):
    """The post-game step fails with an error that echoes the player's key."""

    async def astream(self, payload, **kw):
        async for part in super().astream(payload, **kw):
            yield part
        raise ValueError("401: API key not valid: sk-player-123")


async def test_a_failure_after_game_over_never_logs_the_key(quiet_session, fixture_chunks,
                                                             caplog):
    # Arrange
    session = quiet_session(_KeyEchoAfterGameOverGraph(fixture_chunks), api_key="sk-player-123")

    # Act: run the game to its end
    session.start()
    await asyncio.wait_for(session.wait_finished(), timeout=30)

    # Assert
    assert session.game_over is True
    assert "failed after game over" in caplog.text
    assert "sk-player-123" not in caplog.text


async def test_an_ended_game_lets_the_players_key_go(quiet_session, fixture_chunks):
    # Arrange
    session = quiet_session(FakeGraph(fixture_chunks), api_key="sk-player-123", model="gemini-3.6-flash")

    # Act: run the game to its end
    session.start()
    await asyncio.wait_for(session.wait_finished(), timeout=30)

    # Assert
    assert session._api_key == ""
    assert session._models._api_key == "" and not session._models._clients
    assert session._context["models"] is session._models  # the engine's copy is the keyless one too
    assert session.model == "gemini-3.6-flash"  # what the game ran on is still known


async def test_a_failure_before_game_over_still_ends_the_game_with_its_error(quiet_session):
    # Arrange
    session = quiet_session(_FailsAfterGameOverGraph([]))

    # Act: run the game until it fails
    session.start()
    await asyncio.wait_for(session.wait_finished(), timeout=10)

    # Assert
    assert session.game_over is False
    assert "post-game step failed" in session.error


# ---- a solo game suspends while its player is away ---------------------------------------


def _silent_chunk() -> dict:
    """A step finishing that sends nothing to the wire (the day wrapper's commit)."""
    return {"type": "updates", "ns": [], "data": {"DAY_PHASE": {}}}


class _CountingGraph(FakeGraph):
    """Yields silent step chunks, counting each one the session pulls from the stream."""

    def __init__(self, n_chunks: int):
        super().__init__([_silent_chunk() for _ in range(n_chunks)])
        self.pulled = 0

    async def astream(self, payload, *, config, context, stream_mode, subgraphs, version):
        self.calls.append(payload)
        for part in self.phases[0]:
            self.pulled += 1
            yield part


async def _until(predicate, timeout=5.0):
    async def poll():
        while not predicate():
            await asyncio.sleep(0.01)
    await asyncio.wait_for(poll(), timeout)


async def test_a_solo_game_stops_while_its_player_is_away_and_resumes_on_their_return(
        quiet_session):
    """Live testing 2026-10-11: the phone slept for two minutes and the night was played
    and resolved without its player. Now the game reads no further than the chunk it is
    on until the player's stream opens again, and the returning viewer gets the bar first."""
    # Arrange: a solo game with three chunks to play
    graph = _CountingGraph(3)
    session = quiet_session(graph, seat_tokens=["t1"], human_players=["player_3"])

    # Round 1: start with the player away
    session.start()
    await _until(lambda: session.suspended_since is not None)
    await asyncio.sleep(0.05)
    assert graph.pulled == 1 and not session.ended  # nothing read past the first chunk

    # Round 2: a spectator connects
    spectator = session.subscribe()  # a spectator is not the player
    await asyncio.sleep(0.05)
    assert graph.pulled == 1 and session.suspended_since is not None

    # Round 3: a bar is showing, and the player returns
    session._tracker.on_event(_ev(ev.GameStarted, seats=["player_3", "p9"], cast_role_counts={}))
    session._tracker.on_event(_ev(ev.PhaseChange, phase="voting"))  # a bar is showing
    q = session.subscribe("t1")
    kind, frame = q.get_nowait()
    assert kind == "pacing" and (frame.stage, frame.done, frame.total) == ("day_vote", 0, 2)
    await asyncio.wait_for(session.wait_finished(), timeout=5)
    assert graph.pulled == 3 and session.suspended_since is None and session.error is None
    session.unsubscribe(q)
    session.unsubscribe(spectator)


async def test_a_solo_game_whose_player_has_died_plays_on_to_its_end(quiet_session):
    """A dead player is not waited for: the game finishes so its replay is saved. The
    death is read from the log, a hidden body included."""
    # Arrange: a solo game whose player died in the night, the body hidden
    graph = _CountingGraph(3)
    session = quiet_session(graph, seat_tokens=["t1"], human_players=["player_3"])
    session.log.append(_ev(ev.NightResult, deaths=[ev.NightDeath(
        player="player_3", role="", attacker_types=["wolves"], concealed=True)]))

    # Act: run the game
    session.start()
    await asyncio.wait_for(session.wait_finished(), timeout=5)

    # Assert
    assert graph.pulled == 3 and session.error is None


async def test_a_room_with_several_humans_never_suspends(quiet_session):
    # Arrange
    graph = _CountingGraph(3)
    session = quiet_session(graph, seat_tokens=["t1", "t2"],
                            human_players=["player_3", "player_5"])

    # Act: run the game
    session.start()
    await asyncio.wait_for(session.wait_finished(), timeout=5)

    # Assert
    assert graph.pulled == 3 and session.suspended_since is None


async def test_a_solo_game_stopped_while_suspended_clears_the_mark(quiet_session):
    # Arrange
    session = quiet_session(_CountingGraph(2), seat_tokens=["t1"], human_players=["player_3"])

    # Act: start the game, wait until it suspends, then stop it
    session.start()
    await _until(lambda: session.suspended_since is not None)
    await asyncio.wait_for(session.suspend(), timeout=5)  # the server going down

    # Assert
    assert session.ended and session.suspended_since is None


# ---- pacing: public denominator + padded completion -------------------------------------

_TEN_SEATS = [f"p{i}" for i in range(1, 11)]


async def test_pacing_totals_are_the_publicly_alive_seats_and_shrink_with_every_death():
    """One unit per living seat, acting tonight or not; a concealed body still counts off."""
    # Arrange
    snapshots = []
    tracker = PacingTracker(snapshots.append)

    # Round 1: the first night
    tracker.on_event(_ev(ev.GameStarted, seats=_TEN_SEATS, cast_role_counts={"wolf": 2}))
    tracker.on_event(_ev(ev.PhaseChange, phase="night"))
    assert (snapshots[-1].stage, snapshots[-1].done, snapshots[-1].total) == ("night", 0, 10)

    # Round 2: a concealed death, then the vote
    tracker.on_event(_ev(ev.NightResult, deaths=[ev.NightDeath(
        player="p3", role="", attacker_types=["wolves"], concealed=True)]))
    tracker.on_event(_ev(ev.RosterUpdate, surviving_players=[s for s in _TEN_SEATS if s != "p3"]))
    tracker.on_event(_ev(ev.PhaseChange, phase="voting"))
    assert (snapshots[-1].stage, snapshots[-1].total) == ("day_vote", 9)

    # Round 3: a lynch, then the next night
    tracker.on_event(_ev(ev.LynchResult, outcome="lynched", player="p4", role="healer",
                         vote_counts={}, no_lynch_streak=0))
    tracker.on_event(_ev(ev.RosterUpdate,
                         surviving_players=[s for s in _TEN_SEATS if s not in ("p3", "p4")]))
    tracker.on_event(_ev(ev.PhaseChange, phase="night"))
    assert (snapshots[-1].stage, snapshots[-1].done, snapshots[-1].total) == ("night", 0, 8)

    # Round 4: one branch finishes, then dawn
    tracker.on_branch_done()
    assert snapshots[-1].done == 1
    tracker.on_event(_ev(ev.NightResult, deaths=[], save=None))  # dawn: stage closes
    assert (snapshots[-1].done, snapshots[-1].total) == (8, 8)


@pytest.mark.timing
async def test_pacing_real_ticks_plus_padding_never_exceed_the_total(monkeypatch):
    """Waits real time, so it can fail on a slow machine; if it fails alone, rerun it once
    before investigating."""
    # Arrange
    monkeypatch.setattr("server.game.pacing._PAD_SECONDS", (0.0, 0.01))
    snapshots = []
    tracker = PacingTracker(snapshots.append)
    tracker.on_event(_ev(ev.GameStarted, seats=["p1", "p2", "p3"], cast_role_counts={}))
    tracker.on_event(_ev(ev.PhaseChange, phase="night"))

    # Act: two real ticks, the timers, then a late tick
    tracker.on_branch_done()
    tracker.on_branch_done()
    await asyncio.sleep(0.05)  # all three timers fire on top of the two real ticks
    tracker.on_branch_done()  # a late real tick on a full bar adds nothing

    # Assert
    assert [f.done for f in snapshots] == [0, 1, 2, 3]
    assert all(f.total == 3 for f in snapshots)


@pytest.mark.timing
async def test_pacing_a_night_with_no_real_tick_still_fills_by_the_timers(monkeypatch):
    """A spent vigilante, a necromancer on night 1, a seat with no night action: no
    turn finishes for them, and the timers fill their units all the same.

    Waits real time, so it can fail on a slow machine; if it fails alone, rerun it once
    before investigating."""
    # Arrange
    monkeypatch.setattr("server.game.pacing._PAD_SECONDS", (0.0, 0.01))
    snapshots = []
    tracker = PacingTracker(snapshots.append)
    tracker.on_event(_ev(ev.GameStarted, seats=["p1", "p2", "p3", "p4"], cast_role_counts={}))

    # Act: a night starts and no turn finishes
    tracker.on_event(_ev(ev.PhaseChange, phase="night"))
    await asyncio.sleep(0.05)

    # Assert
    assert [f.done for f in snapshots] == [0, 1, 2, 3, 4]
    assert tracker.current_frame == ev.PhaseProgress(day=1, stage="night", done=4, total=4)


async def test_a_viewer_joining_mid_stage_is_handed_the_bar_first(quiet_session):
    # Arrange: a night with one of two branches done
    session = quiet_session(FakeGraph([]), seat_tokens=["t1"], human_players=["p1"])
    tracker = session._tracker
    tracker.on_event(_ev(ev.GameStarted, seats=["p1", "p2"],
                         cast_role_counts={"wolf": 1, "healer": 1}))
    tracker.on_event(_ev(ev.PhaseChange, phase="night"))
    tracker.on_branch_done()

    # Round 1: a viewer joins mid-stage
    q = session.subscribe()
    kind, frame = q.get_nowait()
    assert kind == "pacing" and (frame.stage, frame.done, frame.total) == ("night", 1, 2)

    # Round 2: dawn, then another viewer joins
    tracker.on_event(_ev(ev.NightResult, deaths=[], save=None))  # dawn: no bar showing
    assert session.subscribe().empty()


async def test_pacing_vote_stage_counts_ballots_against_survivors():
    # Arrange
    snapshots = []
    tracker = PacingTracker(snapshots.append)
    tracker.on_event(_ev(ev.GameStarted, seats=["p1", "p2", "p3"], cast_role_counts={
        "wolf": 1, "villager": 2,
    }))

    # Round 1: the vote opens
    tracker.on_event(_ev(ev.PhaseChange, phase="voting"))
    assert snapshots[-1] == ev.PhaseProgress(
        day=1, stage="day_vote", done=0, total=3)

    # Round 2: two ballots
    tracker.on_ballot()
    tracker.on_ballot()
    assert snapshots[-1].done == 2


async def test_pacing_a_round_counts_lines_against_its_players_and_closes_full_when_collected():
    """The opening: every player writes at once; the bar counts lines written (an AI's or a
    human's), extra finishes never push it past the total, and the round's collection closes
    it full."""
    # Arrange
    snapshots = []
    tracker = PacingTracker(snapshots.append)

    # Round 1: the opening round opens
    tracker.on_event(_ev(ev.RoundOpened, round="opening", players=["p1", "p2", "p3", "p4"]))
    assert snapshots[-1] == ev.PhaseProgress(day=1, stage="opening", done=0, total=4)

    # Round 2: lines are written
    tracker.on_chunk("DAY_PHASE", ["round_turn"])
    tracker.on_chunk("DAY_PHASE", ["round_turn_human"])
    tracker.on_chunk("root", ["round_turn"])  # not the day phase's: ignored
    assert snapshots[-1].done == 2
    for _ in range(5):  # more finishes than players: capped
        tracker.on_chunk("DAY_PHASE", ["round_turn"])
    assert snapshots[-1].done == 4

    # Round 3: the round is collected
    tracker.on_chunk("DAY_PHASE", ["COLLECT_ROUND"])
    assert snapshots[-1] == ev.PhaseProgress(day=1, stage="opening", done=4, total=4)
    assert tracker.current_frame is None
    sent = len(snapshots)
    tracker.on_chunk("DAY_PHASE", ["round_turn"])  # no bar showing: nothing sent
    assert len(snapshots) == sent


async def test_pacing_the_closing_is_its_own_bar_with_the_accused_as_its_total():
    """The closing is keyed apart from the opening (the client keeps the max per day and
    stage), so the accused's count starts from nothing."""
    # Arrange: an opening round played and collected
    snapshots = []
    tracker = PacingTracker(snapshots.append)
    tracker.on_event(_ev(ev.RoundOpened, round="opening", players=["p1", "p2", "p3"]))
    tracker.on_chunk("DAY_PHASE", ["round_turn", "round_turn", "round_turn"])
    tracker.on_chunk("DAY_PHASE", ["COLLECT_ROUND"])

    # Round 1: the closing opens
    tracker.on_event(_ev(ev.RoundOpened, round="closing", players=["p2"]))
    assert snapshots[-1] == ev.PhaseProgress(day=1, stage="closing", done=0, total=1)

    # Round 2: the accused speaks
    tracker.on_chunk("DAY_PHASE", ["round_turn"])
    assert snapshots[-1].done == 1


async def test_an_announced_necromancer_turn_takes_a_body_after_the_interrupt(quiet_session):
    """The announcement parks the bodies with the targets; the interrupt adopts that question,
    so the body check runs against the announced bodies (review 2026-10-09, point 2)."""
    # Arrange: a necromancer turn announced with its bodies, then its interrupt
    announce = {"type": "custom", "ns": [], "data": {
        "event": "human_turn_opened", "player": "player_3", "role": "necromancer",
        "phase": "necromancer_target", "day": 3, "valid_targets": ["p9", "stay_put"],
        "bodies": ["p1"]}}
    value = human_turn_request(player_id="player_3", role="necromancer", phase="necromancer_target",
                               day=3, valid_targets=["p9", "stay_put"], bodies=["p1"]).model_dump()
    interrupt = {"type": "updates", "ns": [], "data": {"__interrupt__": [{"value": value, "id": "int-a"}]}}
    gate = asyncio.Event(); gate.set()
    session = quiet_session(_GatedGraph(announce, interrupt, gate))

    # Round 1: run until the interrupt has parked the seat
    session.start()
    while len(session._graph.calls) < 1 or not session._pending_ids.get("player_3") == "int-a":
        await asyncio.sleep(0.01)
    (opened,) = [e for e in session.log if e.type == "input_request"]
    assert opened.bodies == ["p1"]

    # Round 2: an answer with a body that was not announced
    with pytest.raises(HumanTurnContractError):
        session.submit_turn({"target": "p9", "body": "p7"}, seat="player_3")

    # Round 3: a valid answer
    session.submit_turn({"target": "p9", "body": "p1"}, seat="player_3")
    await asyncio.wait_for(session.wait_finished(), timeout=10)
    assert session.error is None
    assert session._graph.calls[1].resume["int-a"]["body"] == "p1"
