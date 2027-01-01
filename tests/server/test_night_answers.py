"""The night with several humans: each branch goes on as soon as its own human has answered.

The night's roles and the pack are branches of one step of the game graph, which meet only at
the night's resolution. These tests play a whole hosted game with two human wolves and a human
healer on the engine's real graph, so a question's id, the questions the engine raises again and
the replayed steps are the engine's own. Only the models are replaced (the `scripted_model`
fixture), and the checkpoint is kept in memory. The restart in mid-night is in
`integration/test_restart.py`.
"""

from __future__ import annotations

import asyncio

import pytest

from server.game.game_session import GameSession
from server.game.run_config import game_run_config
from tests.factories.served_game import GAME_TIMEOUT_S, delegate_until_over, give_models

# This id deals: player_5 the healer, player_1 and player_6 the two wolves.
GAME_ID = "two-wolves-24"
HEALER, WOLVES = "player_5", ("player_1", "player_6")
TOKENS = ["t1", "t2", "t3"]


async def _at_the_first_night(game_graph, scripted_model) -> GameSession:
    """The game, running, with night 1's first questions open: one wolf's and the healer's."""
    session = GameSession(game_run_config(memory=False, human_player=3, game_id=GAME_ID),
                          graph=game_graph, seat_tokens=TOKENS)
    session.start()
    give_models(session, scripted_model(1))
    for token in TOKENS:
        session.subscribe(token)

    async def reach_night():
        while len(_wolves_asked(session)) != 1 or HEALER not in session.pending_requests:
            assert not session.ended, session.error
            for seat, request in list(session.pending_requests.items()):
                if request.phase == "day_channel":
                    session.submit_turn({"pass_turn": True}, seat=seat)
            await asyncio.sleep(0.01)

    await asyncio.wait_for(reach_night(), timeout=GAME_TIMEOUT_S)
    return session


def _wolves_asked(session: GameSession) -> list[str]:
    return [seat for seat in WOLVES if seat in session.pending_requests
            and session.pending_requests[seat].phase == "wolf_channel"]


async def _until(condition) -> None:
    async def wait():
        while not condition():
            await asyncio.sleep(0.01)
    await asyncio.wait_for(wait(), timeout=20)


def _requests(session: GameSession, seat: str) -> list:
    return [e for e in session.log if e.type == "input_request" and e.player == seat and e.day == 1
            and e.action_kind != "discuss"]


async def test_the_second_wolf_is_asked_while_the_healer_is_still_deciding(
        game_graph, scripted_model, refuse_real_models):
    # Arrange
    session = await _at_the_first_night(game_graph, scripted_model)
    (first,) = _wolves_asked(session)
    (second,) = set(WOLVES) - {first}
    healers_question = session.pending_requests[HEALER]
    healers_deadline = session.turn_deadlines[HEALER]

    # Act: the first wolf speaks; the healer does nothing
    session.submit_turn({"message": "the healer is slow tonight"}, seat=first)
    await _until(lambda: second in session.pending_requests)

    # Assert: the second wolf reads the line, and the healer's turn is as it was
    assert [e.message for e in session.log if e.type == "wolf_message"] == ["the healer is slow tonight"]
    assert session.pending_requests[HEALER] is healers_question
    assert session.turn_deadlines[HEALER] == healers_deadline
    assert len(_requests(session, HEALER)) == 1

    # And the game still plays to its end
    await delegate_until_over(session)
    assert session.error is None and session.game_over


async def test_an_answer_given_while_the_engine_is_running_is_taken_next(
        game_graph, scripted_model, refuse_real_models):
    """The healer answers in the same moment as the first wolf: the healer is not asked again,
    and the night waits for the pack alone."""
    # Arrange
    session = await _at_the_first_night(game_graph, scripted_model)
    (first,) = _wolves_asked(session)
    (second,) = set(WOLVES) - {first}

    # Act: the wolf's answer wakes the game; the healer's comes once it has gone on
    session.submit_turn({"message": "one"}, seat=first)
    await _until(lambda: first not in session._pending_answers)
    target = session.pending_requests[HEALER].valid_targets[0]
    session.submit_turn({"target": target}, seat=HEALER)
    await _until(lambda: second in session.pending_requests and HEALER not in session._pending_answers)
    session.submit_turn({"message": "two"}, seat=second)
    await _until(lambda: first in session.pending_requests)

    # Assert: one question to the healer, and the night not yet resolved
    assert len(_requests(session, HEALER)) == 1
    assert HEALER not in session.pending_requests
    assert not any(e.type == "night_result" for e in session.log)

    # And the healer's own choice is the one the night was settled on
    await delegate_until_over(session)
    assert session.error is None and session.game_over
    (acted,) = [e for e in session.log if e.type == "night_action" and e.actor == HEALER and e.day == 1]
    assert acted.target == target


async def test_every_question_of_a_night_is_asked_once_and_the_night_settles_once(
        game_graph, scripted_model, refuse_real_models):
    # Arrange
    session = await _at_the_first_night(game_graph, scripted_model)

    # Act: every human hands each turn over, one at a time
    await delegate_until_over(session)

    # Assert
    assert session.error is None and session.game_over
    nights = [e.day for e in session.log if e.type == "night_result"]
    assert len(nights) == len(set(nights))
    lines = [(e.day, e.round, e.wolf) for e in session.log if e.type == "wolf_message"]
    assert len(lines) == len(set(lines))
    asked = [(e.day, e.player, e.action_kind) for e in session.log
             if e.type == "input_request" and e.action_kind not in ("discuss", "wolf_discuss")]
    assert len(asked) == len(set(asked))
    chat_turns = [(e.day, e.player) for e in session.log
                  if e.type == "input_request" and e.action_kind == "wolf_discuss"]
    human_lines = [(d, w) for d, _, w in lines if w in WOLVES]
    assert sorted(chat_turns) == sorted(human_lines)  # one question for each line or pass


async def test_only_the_other_wolf_is_told_whom_the_pack_waits_for(
        game_graph, scripted_model, refuse_real_models):
    """Who acts at night is private: the packmate's turn and its clock go to the wolves alone."""
    # Arrange: one more stream each for the second wolf, the first, the healer and a spectator,
    # opened with the first wolf's turn already running
    session = await _at_the_first_night(game_graph, scripted_model)
    (first,) = _wolves_asked(session)
    (second,) = set(WOLVES) - {first}
    token_of = {session.seat_of_viewer(token): token for token in TOKENS}
    streams = {name: session.subscribe(token_of.get(name, ""))
               for name in (first, second, HEALER, "spectator")}

    def told(name) -> list[tuple]:
        frames = []
        while not streams[name].empty():
            kind, frame = streams[name].get_nowait()
            if kind == "pack_turn":
                frames.append((frame.player, frame.action_kind, frame.deadline))
        return frames

    # Assert, on joining: the second wolf learns whose turn it is and until when
    assert told(second)[-1] == (first, "wolf_discuss", session.turn_deadlines[first])

    # Act, round 1: the first wolf's clock is put back (a draft's wait)
    session.clocks.extend(first, 15)

    # Assert: the second wolf's count moves with it
    assert told(second)[-1] == (first, "wolf_discuss", session.turn_deadlines[first])

    # Act, round 2: the first wolf speaks, and it is the second's turn
    session.submit_turn({"message": "one"}, seat=first)
    await _until(lambda: second in session.pending_requests)

    # Assert: the second is told the first is done, and the first now waits for the second
    assert told(second) == [(None, None, None)]
    assert told(first)[-1] == (second, "wolf_discuss", session.turn_deadlines[second])

    # Act, round 3: the rest of the game
    await delegate_until_over(session)

    # Assert: nobody outside the pack was ever told
    assert told(HEALER) == [] and told("spectator") == []


async def test_an_answer_to_a_turn_that_is_over_is_refused(
        game_graph, scripted_model, refuse_real_models):
    """A line sent as the turn ran out must not become the answer to the seat's next turn."""
    # Arrange: the first wolf's first question, by the number its page saw
    session = await _at_the_first_night(game_graph, scripted_model)
    (first,) = _wolves_asked(session)
    (second,) = set(WOLVES) - {first}
    old = _requests(session, first)[-1].seq

    # Act, round 1: the agent takes that turn, and the pack comes back to the same wolf
    session.submit_turn({"delegate": True}, seat=first)
    await _until(lambda: second in session.pending_requests)
    session.submit_turn({"message": "over to you"}, seat=second)
    await _until(lambda: first in session.pending_requests and _requests(session, first)[-1].seq != old)

    # Assert: the late line is refused and the new turn is still open
    with pytest.raises(LookupError, match="earlier question"):
        session.submit_turn({"message": "too late"}, seat=first, question_seq=old)
    with pytest.raises(LookupError, match="earlier question"):
        await session.draft_line(first, "", question_seq=old)
    assert session._drafts_used.get(first, 0) == 0  # the new turn keeps all its drafts
    assert first in session.pending_requests

    # Act, round 2: an answer to the turn that is open
    session.submit_turn({"message": "in time"}, seat=first,
                        question_seq=_requests(session, first)[-1].seq)
    await _until(lambda: any(e.type == "wolf_message" and e.message == "in time" for e in session.log))

    # Assert
    assert not any(e.type == "wolf_message" and e.message == "too late" for e in session.log)
    await delegate_until_over(session)
    assert session.error is None


async def test_a_player_who_runs_out_of_time_at_night_is_played_for_without_moving_the_others(
        game_graph, scripted_model, refuse_real_models):
    # Arrange: the first wolf has spoken, so the second wolf and the healer are both deciding
    session = await _at_the_first_night(game_graph, scripted_model)
    (first,) = _wolves_asked(session)
    (second,) = set(WOLVES) - {first}
    session.submit_turn({"message": "one"}, seat=first)
    await _until(lambda: second in session.pending_requests)
    wolfs_question, wolfs_deadline = session.pending_requests[second], session.turn_deadlines[second]

    # Act: the healer's time is up
    session.clocks.extend(HEALER, -1000)
    await _until(lambda: HEALER not in session._pending_answers)
    await _until(lambda: any(e.type == "night_action" and e.actor == HEALER for e in session.log))

    # Assert: its agent acted, and the second wolf's turn is as it was
    assert session.pending_requests[second] is wolfs_question
    assert session.turn_deadlines[second] == wolfs_deadline
    await delegate_until_over(session)
    assert session.error is None and session.game_over
