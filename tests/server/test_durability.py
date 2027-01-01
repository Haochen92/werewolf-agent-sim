"""Live-session durability: translator hydration, the write path, boot recovery.

All hermetic — the autouse guard blanks the DSN, so durable's write helpers no-op
unless a test monkeypatches its seams (recorders for writes; a FakeDurableGraph for
the checkpoint's aget_state/astream). The real-Postgres path is exercised by the
manual restart smoke, not here.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from langgraph.types import Command

from server.game.live_game_registry import LiveGameRegistry
from server.housekeeping import recovery
from server.database_models.game import DROPPED, RUNNING, WAITING, GameRow
from server.storage.game_repository import derive_completion_metadata, event_log_shortfall
from server.game.translate import Translator
from server.schemas import events as ev
from tests.factories.builders import human_turn_request
from tests.fixtures.server import FakeGraph
from tests.fixtures.translator_golden import _updates

# ---- translator hydration ------------------------------------------------------------------


def test_hydrate_rebuilds_the_shadow_from_the_log(fixture_chunks):
    """Round-trip: state rebuilt from EVENTS must match state built from PARTS —
    same roles, same continued seq, and (the load-bearing one) the same ship-once
    guards, or a post-restart resume would re-ship every delivered message."""
    # Arrange: translate the fixture game live, keeping its event log
    lived = Translator()
    log = [e for p in fixture_chunks for e in lived.translate(p)]

    # Act: rebuild a translator from the log alone
    revived = Translator()
    revived.hydrate(log)

    # Assert
    assert revived.roles == lived.roles
    assert revived.wolves == lived.wolves
    assert revived.seq == lived.seq  # next event continues, never collides
    assert revived._seen_day_entries == lived._seen_day_entries
    assert revived._seen_wolf_msgs == lived._seen_wolf_msgs
    assert revived._strategies == lived._strategies
    assert revived._last_day_ballots == lived._last_day_ballots
    # Uncollected ballots come back from the resumed step, including cached chunks. (The
    # night keeps no buffer: NIGHT_RESOLUTION commits the night report the wire reads.)
    assert revived._day_ballots == {}


@pytest.mark.parametrize("resolution", ["DAY_RESOLUTION", "NIGHT_RESOLUTION"])
def test_restart_before_every_resolution_matches_uninterrupted_play(fixture_chunks, resolution):
    """The producing phase is committed; only its consumer runs after this restart."""
    # Arrange
    lived = Translator()
    log = []
    checked = 0

    # Act and assert: replay the game, restoring a translator before each resolution
    for chunk in fixture_chunks:
        restored = None
        if resolution in chunk.get("data", {}):
            restored = Translator()
            restored.hydrate(log)
        expected = lived.translate(chunk)
        if restored is not None:
            assert restored.translate(chunk) == expected
            checked += 1
        log.extend(expected)
    # Three of each in the ten-seat game: a day 1 with no vote and two lynches; a night of
    # three deaths, one with a concealed death, one that ends the game; multi-day resets.
    assert checked == 3


async def test_recovered_cached_votes_wait_for_collection_and_include_every_voter(
        quiet_session, fixture_chunks):
    # The day vote only: the ten-seat pack has no vote (the carrier names the kill, sent as
    # it is made), so the wolf-vote case of this test is gone with the buffer it covered.
    # Arrange: a session that reaches the day vote with one AI ballot cast
    scope, node, human_node, collector = "DAY_PHASE", "vote", "vote_human", "COLLECT_VOTES"

    def ballot(player, target):
        return {"day_votes": [{"voter": player, "votee": target}]}

    before = quiet_session(FakeGraph([]))
    await before._on_chunk(fixture_chunks[0])
    await before._on_chunk(_updates("START_VOTING", {}))
    ai_vote = ballot("player_4", "player_6")
    await before._on_chunk(_updates(node, ai_vote, scope))

    # Round 1: rebuild a session from that log, then send it the cached AI ballot twice
    restored = quiet_session(FakeGraph([]))
    restored.reload_history(before.log, [])
    original = list(restored.log)
    # A cached AI sibling has no new event or pacing tick; it still has a ballot.
    await restored._on_chunk(_updates(node, ai_vote, scope, cached=True))
    await restored._on_chunk(_updates(node, ai_vote, scope, cached=True))  # duplicate is harmless
    assert restored.log == original

    # Round 2: the human's ballot arrives
    await restored._on_chunk(_updates(human_node, ballot("player_9", "player_6"), scope))
    assert not any(e.type == "vote_cast" for e in restored.log)

    # Round 3: the votes are collected
    await restored._on_chunk(_updates(collector, {}, scope))
    votes = [e for e in restored.log if e.type == "vote_cast"]
    assert len(votes) == 2
    assert {e.voter for e in votes} == {"player_4", "player_9"}
    assert {e.votee for e in votes} == {"player_6"}
    await before.suspend()
    await restored.suspend()


# ---- the write path (runtime -> durable) -----------------------------------------------------


async def test_run_persists_events_and_finalizes_one_game_row(quiet_session, fixture_chunks):
    # Arrange
    repository = RecordingGameRepository()

    session = quiet_session(FakeGraph(fixture_chunks), repository=repository)

    # Act: run the fixture game to its end
    session.start()
    await asyncio.wait_for(session.wait_finished(), timeout=30)

    # Assert
    assert [e.seq for e in repository.events] == [e.seq for e in session.log]
    assert repository.completions == [(session.game_id, len(session.log), 0)]
    # The fixture game is all-LLM: human_players never changes, so no seat upsert.
    assert all("human_players" not in fields for fields in repository.updates)


async def test_death_marks_the_row_dead_and_cancellation_does_not(quiet_session):
    # Round 1: a game whose graph raises an error
    repository = RecordingGameRepository()

    class FailingGraph:
        async def astream(self, payload, **_):
            raise RuntimeError("provider died")
            yield  # pragma: no cover

    session = quiet_session(FailingGraph(), repository=repository)
    session.start()
    await asyncio.wait_for(session.wait_finished(), timeout=10)
    assert repository.updates[-1]["status"] == DROPPED
    assert "provider died" in repository.updates[-1]["error"]
    assert repository.completions == []

    # Round 2: a game cancelled at shutdown
    # Shutdown cancellation must leave the durable status untouched ('running'), so
    # the next boot recovers the game instead of burying it.
    from tests.fixtures.server import HangingGraph

    repository.updates.clear()
    parked = quiet_session(HangingGraph(), repository=repository)
    parked.start()
    await asyncio.sleep(0.05)
    await parked.suspend()
    assert all("status" not in fields for fields in repository.updates)


# ---- boot recovery ---------------------------------------------------------------------------


class FakeDurableGraph:
    """aget_state serves a canned checkpoint view; astream records the resume."""

    def __init__(self, state):
        self._state = state
        self.calls = []

    async def aget_state(self, config):
        return self._state

    async def astream(self, payload, *, config, context, stream_mode, subgraphs, version):
        self.calls.append(payload)
        return
        yield  # pragma: no cover


class RecordingGameRepository:
    """The runtime's narrow persistence contract, with no database or globals."""

    configured = True

    def __init__(self, rows=()) -> None:
        self.rows = list(rows)
        self.events = []
        self.completions = []
        self.updates = []
        self.update_calls = []
        self.captures = {}
        self.eval_cases = {}

    async def record_events(self, game_id, events):
        self.events.extend(events)
        return True

    async def update_game(self, game_id, **fields):
        self.updates.append(fields)
        self.update_calls.append((game_id, fields))
        return True

    async def complete_game(self, game_id, log, n_humans, extraction_input=None):
        self.completions.append((game_id, len(log), n_humans))

    async def record_capture(self, game_id, capture, *, n_prompts, partial):
        self.captures[game_id] = (capture, n_prompts, partial)
        return True

    async def record_run(self, game_id, run):
        self.runs = [*getattr(self, "runs", []), run]
        return True

    async def record_eval_cases(self, game_id, cases, *, n_cases, partial, record_format):
        self.eval_cases[game_id] = (cases, n_cases, partial, record_format)
        return True

    async def load_recoverable_games(self):
        return self.rows

    async def load_events(self, game_id):
        return []

    async def record_cast(self, game_id, cast):
        self.cast = list(cast)
        return True

    async def load_cast(self, game_id):
        return getattr(self, "stored_cast", [])


async def test_failed_saves_retry_the_whole_unsaved_tail_and_human_assignment(quiet_session):
    # Arrange: a repository whose saves fail until told otherwise
    class FlakyRepository(RecordingGameRepository):
        fail = True

        async def record_events(self, game_id, events):
            return False if self.fail else await super().record_events(game_id, events)

        async def update_game(self, game_id, **fields):
            return False if self.fail else await super().update_game(game_id, **fields)

    repository = FlakyRepository()
    session = quiet_session(FakeGraph([]), repository=repository, human_players=["player_3"])

    # Round 1: a save while the repository fails
    first = ev.PhaseChange(seq=1, day=1, phase="day")
    await session._save_events([first])
    await session._persist_tail()
    assert session._unsaved_events == [first] and session._saved_humans == []

    # Round 2: the repository recovers, and two more saves run
    repository.fail = False
    second = ev.PhaseChange(seq=2, day=1, phase="voting")
    await session._save_events([second])
    await session._persist_tail()
    await session._persist_tail()  # a successful save is not sent again
    assert repository.events == [first, second]
    assert repository.updates == [{"human_players": ["player_3"]}]
    assert session._unsaved_events == [] and session._saved_humans == ["player_3"]


@pytest.mark.parametrize("persistent_failure", [False, True])
async def test_final_chunk_gets_one_bounded_retry_before_completion(
        quiet_session, fixture_chunks, persistent_failure):
    # Arrange: a repository whose save of the final chunk fails once, or every time
    class FinalSaveFails(RecordingGameRepository):
        attempts = 0

        async def record_events(self, game_id, events):
            if any(e.type == "game_over" for e in events):
                self.attempts += 1
                if self.attempts == 1 or persistent_failure:
                    return False
            return await super().record_events(game_id, events)

        async def complete_game(self, game_id, log, n_humans, extraction_input=None):
            assert self.attempts == 2
            assert (self.events == log) is not persistent_failure
            await super().complete_game(game_id, log, n_humans)

    repository = FinalSaveFails()
    # Stop at game over so there is truly no subsequent chunk to retry the failed save.
    end = next(i for i, chunk in enumerate(fixture_chunks) if "END_GAME" in chunk["data"])
    session = quiet_session(FakeGraph(fixture_chunks[:end + 1]), repository=repository)

    # Act: run the game up to game over
    session.start()
    await asyncio.wait_for(session.wait_finished(), timeout=10)

    # Assert
    assert session.error is None and session.game_over
    assert len(repository.completions) == 1


def _game_events(queue: asyncio.Queue) -> list[ev.DurableEvent]:
    """Take everything a viewer's queue holds and keep the game events."""
    taken = []
    while not queue.empty():
        kind, item = queue.get_nowait()
        if kind == "game":
            taken.append(item)
    return taken


async def test_an_event_reaches_no_viewer_and_no_log_before_its_write_has_finished(
        quiet_session, fixture_chunks):
    # Arrange: a repository whose write waits until the test lets it finish
    class SlowRepository(RecordingGameRepository):
        def __init__(self) -> None:
            super().__init__()
            self.release = asyncio.Event()

        async def record_events(self, game_id, events):
            await self.release.wait()
            return await super().record_events(game_id, events)

    repository = SlowRepository()
    session = quiet_session(FakeGraph([]), repository=repository)
    viewer = session.subscribe()

    # Act: hand the session the deal, and look while its write is still open
    handling = asyncio.create_task(session._on_chunk(fixture_chunks[0]))
    for _ in range(5):
        await asyncio.sleep(0)

    # Assert: nothing has been shown or logged yet
    assert not handling.done()
    assert session.log == [] and _game_events(viewer) == []

    # Act: the write finishes
    repository.release.set()
    await handling

    # Assert: the saved events are now logged and sent, in the same order
    assert session.log and session.log == repository.events
    assert _game_events(viewer) == session.log


async def test_events_whose_write_failed_are_still_sent_and_are_saved_with_the_next_chunk(
        quiet_session, fixture_chunks):
    # Arrange: a repository whose first write fails
    class FirstWriteFails(RecordingGameRepository):
        calls = 0

        async def record_events(self, game_id, events):
            self.calls += 1
            return False if self.calls == 1 else await super().record_events(game_id, events)

    repository = FirstWriteFails()
    session = quiet_session(FakeGraph([]), repository=repository)
    viewer = session.subscribe()

    # Act: the deal, whose write fails
    await session._on_chunk(fixture_chunks[0])

    # Assert: the game goes on as if it had been saved
    dealt = list(session.log)
    assert dealt and repository.events == []
    assert _game_events(viewer) == dealt

    # Act: the next chunk
    await session._on_chunk(fixture_chunks[1])

    # Assert: its write carries the deal's events too
    assert len(session.log) > len(dealt)
    assert repository.events == session.log
    assert _game_events(viewer) == session.log[len(dealt):]


def _row(**over):
    base = dict(game_id="g-1", status=RUNNING, host_key="", model="", byok=False,
                seats=[{"name": "hao", "token": "tok-1"}], human_players=["player_3"])
    base.update(over)
    return GameRow(**base)


async def _recover(monkeypatch, rows, graph, check_key=None):
    repository = RecordingGameRepository(rows=rows)
    extra = {"check_key": check_key} if check_key is not None else {}
    games = LiveGameRegistry(repository, SimpleNamespace(graph=graph, graph_for_game=lambda: graph), **extra)
    await recovery.recover_registry(games, repository)
    return games, repository


async def test_a_waiting_row_is_never_rebuilt(monkeypatch):
    # Rooms live in memory only (ruled 2026-09-12): a restart closes them. A waiting row
    # can only predate that ruling; it is left alone, neither revived nor rewritten.
    # Arrange
    row = _row(status=WAITING, host_key="hk-9", room_name="wolves den")

    # Act: recover the games at boot
    games, repository = await _recover(monkeypatch, [row], FakeDurableGraph(None))

    # Assert
    assert games.get("g-1") is None and len(games) == 0
    assert repository.update_calls == []


@pytest.mark.parametrize("partial_park", [False, True], ids=["checkpoint-read", "second-prompt"])
async def test_failed_recovery_removes_the_session_and_cancels_partial_clocks(
        monkeypatch, partial_park):
    from server.game.seat_clocks import SeatClocks

    # Arrange: a checkpoint that cannot be read, or that holds one good and one bad prompt
    armed = []
    original_arm = SeatClocks.arm

    def arm(self, request):
        original_arm(self, request)
        armed.extend(self._tasks.values())

    monkeypatch.setattr(SeatClocks, "arm", arm)
    request = human_turn_request(player_id="player_3")
    state = SimpleNamespace(next=("DAY_PHASE",), tasks=[SimpleNamespace(interrupts=[
        SimpleNamespace(value=request.model_dump(), id="good"),
        SimpleNamespace(value={"not": "a prompt"}, id="bad"),
    ])])

    class BrokenGraph(FakeDurableGraph):
        async def aget_state(self, config):
            if not partial_park:
                raise RuntimeError("checkpoint read failed")
            return self._state

    row = _row(seats=[{"token": "t1"}, {"token": "t2"}])

    # Act: recover the game at boot
    games, repository = await _recover(monkeypatch, [row], BrokenGraph(state))
    await asyncio.sleep(0)  # settle cancellation of any clock armed before the failure

    # Assert
    assert games.get(row.game_id) is None
    assert repository.updates[-1] == {"status": DROPPED, "error": "recovery failed on restart"}
    assert bool(armed) is partial_park
    assert all(task.cancelled() for task in armed)


async def test_parked_game_revives_reparked_and_resumes_on_the_answer(monkeypatch):
    # Round 1: a game parked on a question comes back at boot
    request = human_turn_request(player_id="player_3", phase="day_channel",
                                 can_pass=True, valid_targets=[])
    state = SimpleNamespace(next=("DAY_PHASE",), tasks=[SimpleNamespace(
        interrupts=[SimpleNamespace(value=request.model_dump(), id="int-9")])])
    graph = FakeDurableGraph(state)

    from datetime import datetime, timezone
    stamp = datetime(2026, 8, 24, 3, 32, tzinfo=timezone.utc)
    games, _ = await _recover(monkeypatch, [_row(updated_at=stamp)], graph)
    session = games.get("g-1")
    assert sorted(session.pending_requests) == ["player_3"]  # the returning-player view
    assert session.parked_since == stamp  # the retention clock survives the restart
    assert session.seat_for_token("tok-1") == "player_3"

    # Round 2: the player answers the question
    session.submit_turn({"message": "back from the dead"}, seat="player_3")
    await asyncio.wait_for(session.wait_finished(), timeout=10)
    resume = graph.calls[0]
    assert isinstance(resume, Command) and resume.resume["int-9"]["message"] == "back from the dead"


async def test_a_recovered_solo_game_with_no_viewer_suspends_at_its_first_chunk(monkeypatch):
    """A restart brings a solo game back with nobody watching: it reads one chunk, then
    waits for its player like any solo game whose player is away."""
    # Arrange: a graph that yields two silent chunks
    silent = {"type": "updates", "ns": [], "data": {"DAY_PHASE": {}}}

    class SteppingGraph(FakeDurableGraph):
        pulled = 0

        async def astream(self, payload, **_):
            self.calls.append(payload)
            for _ in range(2):
                self.pulled += 1
                yield silent

    graph = SteppingGraph(SimpleNamespace(next=("NIGHT_RESOLUTION",), tasks=[]))

    # Round 1: recover the game with nobody watching
    games, _ = await _recover(monkeypatch, [_row()], graph)
    session = games.get("g-1")
    while session.suspended_since is None:
        await asyncio.sleep(0.01)
    assert graph.calls == [None] and graph.pulled == 1  # resumed from the checkpoint

    # Round 2: a viewer subscribes
    q = session.subscribe("tok-1")
    await asyncio.wait_for(session.wait_finished(), timeout=10)
    assert graph.pulled == 2 and session.error is None
    session.unsubscribe(q)


async def test_a_rebuilt_game_gets_its_cast_and_its_picks_back(monkeypatch):
    """The puppets are a fact about the game: the cast table says who stood where, and
    the row's seats carry each joiner's pick, so a restart cannot redraw either."""
    from server.game.cast import CastSeat

    # Arrange: a stored cast, and a row whose seat carries a pick
    state = SimpleNamespace(next=("DAY_PHASE",), tasks=[SimpleNamespace(interrupts=[])])
    row = _row(seats=[{"name": "hao", "token": "tok-1", "character": "whale"}])
    stored = [CastSeat(f"player_{i}", c, c == "whale") for i, c in enumerate(
        ["owl", "hare", "whale", "cat", "badger", "cyclops", "dragon", "onion", "shade"], 1)]
    repository = RecordingGameRepository(rows=[row])
    repository.stored_cast = stored
    graph = FakeDurableGraph(state)
    games = LiveGameRegistry(repository, SimpleNamespace(graph=graph, graph_for_game=lambda: graph))

    # Act: recover the games at boot
    await recovery.recover_registry(games, repository)

    # Assert
    session = games.get("g-1")
    assert session.cast == stored and session._saved_cast
    assert session._picks == ["whale"]


async def test_byok_game_waits_for_its_key_and_resumes_when_a_seat_holder_funds_it(monkeypatch):
    # Arrange: a BYOK game parked on a question, and a key check that refuses "sk-bad"
    request = human_turn_request(player_id="player_3", phase="day_channel",
                                 can_pass=True, valid_targets=[])
    state = SimpleNamespace(next=("DAY_PHASE",), tasks=[SimpleNamespace(
        interrupts=[SimpleNamespace(value=request.model_dump(), id="int-9")])])
    graph = FakeDurableGraph(state)
    probed = []

    async def check_key(model, api_key):
        probed.append((model, api_key))
        if api_key == "sk-bad":
            raise ValueError("the provider rejected this key: 401")

    stamp = datetime(2026, 9, 11, 9, 0, tzinfo=timezone.utc)

    # Round 1: recover the game at boot
    games, repository = await _recover(
        monkeypatch, [_row(byok=True, model="gemini-2.5-pro", updated_at=stamp)], graph,
        check_key=check_key)

    # Rebuilt, live, idle: no task, no question re-parked yet, the row left as it was.
    session = games.get("g-1")
    assert session.awaiting_key and session._task is None and not session.pending_requests
    assert session.parked_since == stamp  # the sweeper's clock runs from the last write
    assert repository.update_calls == []

    # Round 2: a bad key
    # A bad key is refused by the provider probe and the game keeps waiting.
    with pytest.raises(ValueError, match="rejected"):
        await games.resume_with_key("g-1", "sk-bad")
    assert session.awaiting_key and session._task is None

    # Round 3: a good key
    # A good key: the model is the row's, the question is re-parked, the task runs.
    await games.resume_with_key("g-1", "sk-good")
    assert probed == [("gemini-2.5-pro", "sk-bad"), ("gemini-2.5-pro", "sk-good")]
    assert not session.awaiting_key
    assert session._models._api_key == "sk-good"
    assert session._models.model == "gemini-2.5-pro"
    assert session._context["models"] is session._models  # the object the engine is handed
    assert "player_3" in session.pending_requests and session._task is not None
    with pytest.raises(LookupError):  # not waiting any more
        await games.resume_with_key("g-1", "sk-again")
    await session.suspend()


async def test_house_selected_model_survives_restart(monkeypatch):
    # Arrange
    model = "gemini-3.6-flash"
    state = SimpleNamespace(next=("resume",), tasks=[])

    # Act: recover the games at boot
    games, _ = await _recover(
        monkeypatch, [_row(model=model, byok=False)], FakeDurableGraph(state))

    # Assert
    assert games.get("g-1")._models.model == model


async def test_memory_switch_survives_restart(monkeypatch):
    # A game is rebuilt with the switch it was started with — a memory-on game must not
    # quietly continue memory-off, and a memory-off game must not pick memory up.
    # Arrange
    state = SimpleNamespace(next=("resume",), tasks=[])

    # Act: recover the games at boot
    games, _ = await _recover(
        monkeypatch, [_row(memory=True), _row(game_id="g-2")], FakeDurableGraph(state))

    # Assert
    assert all(games.get("g-1").config["configurable"]["memory_config"].values())
    assert not any(games.get("g-2").config["configurable"]["memory_config"].values())


async def test_stale_running_row_of_a_finished_game_is_closed_and_not_kept(monkeypatch):
    # Arrange
    state = SimpleNamespace(next=(), tasks=[])

    # Act: recover the games at boot
    games, repository = await _recover(monkeypatch, [_row()], FakeDurableGraph(state))

    # Assert
    assert games.get("g-1") is None  # completed games live in the archive, not the table
    assert repository.completions == [("g-1", 0, 1)]


def test_completion_metadata_is_lifted_from_the_event_log():
    from server.schemas import events as ev

    # Arrange
    log = [
        ev.GameStarted(seq=1, day=1, seats=["p1", "p2"],
                       cast_role_counts={"wolf": 1, "villager": 1}),
        ev.PhaseChange(seq=2, day=2, phase="day"),
        ev.GmMessage(seq=3, day=2, channel_seq=0, text="dawn"),
        ev.PhaseChange(seq=4, day=3, phase="night"),
        ev.GameOver(seq=5, day=3, winner="wolves", neutral_result="won"),
    ]

    # Act and assert
    assert derive_completion_metadata(log) == {
        "winner": "wolves",
        "neutral_result": "won",  # the neutral's own result, beside the winner
        "days": 3,
        "ended_phase": "night",  # the last phase change before the end
        "n_events": 5,
        "cast_role_counts": {"wolf": 1, "villager": 1},
    }
    assert derive_completion_metadata(log[:-1]) is None
    # A log with no phase change still completes; it just cannot say when it ended.
    assert derive_completion_metadata([log[0], log[-1]])["ended_phase"] is None


def test_event_log_shortfall_names_a_short_or_holed_log():
    assert event_log_shortfall(expected=3, stored=3, last_seq=3) is None
    # A batch failed to write during play: fewer rows than the game produced.
    assert event_log_shortfall(3, 2, 3) == "event log incomplete: 2 of 3 events stored, last seq 3"
    # The hole a restart hides: the revived game's log was rebuilt from the rows, so the
    # counts agree, but the seq numbers skip.
    assert event_log_shortfall(2, 2, 3) == "event log incomplete: 2 of 2 events stored, last seq 3"
    # Nothing stored at all (storage was off while the game ran, then turned on).
    assert event_log_shortfall(3, 0, 0) == "event log incomplete: 0 of 3 events stored, last seq 0"
