"""One running game: run it, turn its stream into events, deliver them to viewers.

One GameSession per running game. The game runs as a background asyncio task on the
server's event loop, consuming graph.astream(): between chunks the task is parked at its
`async for`, costing the loop nothing. The engine's nodes are synchronous, so LangGraph's
async path runs them in worker threads, and their blocking LLM calls never stall the loop
(verified on this LangGraph version: the loop stays responsive through a blocking node, and
chunk semantics are identical to the sync stream()). Our own code stays on the loop: no
hand-rolled threads, no bridge.

A solo game (one human seat) does not play on while its player is away. After each chunk,
if that player is still alive and has no stream open (the tab closed, the phone asleep, the
network down), the task stops reading the stream and waits until their browser connects
again. With nothing read, the engine stops within the step it is running, not mid-call:
the node calls that step already started finish in their worker threads and their output
waits, and the next step does not begin. A step can be long (the day's talk runs as one
step, up to the player's next turn), but a step that had not started when the game noticed
the player was gone, such as the night's resolution, waits for them. The game suspends at
once, with no grace period: a brief drop that suspends and resumes costs nothing. While
suspended it counts as parked, so the sweeper gives it up after the same shelf life. A
player who has died is not waited for, so the game runs to its end and its replay is
saved. Games with several humans keep the AFK clocks instead (seat_clocks.py).

Which model runs, and on whose key, is a choice from the model menu
(game/model_catalog.py: tested models only, each with its compatible rescue). It rides a
ContextVar set inside the game's task; LangGraph copies the task context into its worker
threads, so a player's key reaches only the chosen model's provider and never touches
RunConfig, the event log, or disk. If the game dies mid-run the error surfaces with the key
redacted. After a restart the key is gone, and the game waits for a seat holder to supply it
again (see the live registry).

Every chunk goes through the Translator; the resulting events are appended to the game's
in-memory log and pushed to each connected viewer's queue. When the game needs human
action, the graph interrupts, and the session holds one empty slot per interrupted seat.
POST /turns validates the submitted action (same rules as the CLI game) and fills that
seat's slot; once every slot is filled the answers resume the graph, except at night, when
each answer resumes it at once and the seats still deciding stay parked.

Who may see an event is decided at delivery time, per viewer, by the stream route using
`entitlement.entitled()`; the session only fans every event into every viewer's queue. At
game over everyone becomes an observer and the held-back events flush out.

The PacingTracker (game/pacing.py) drives the "3/5 players done" progress bars, computed
from public knowledge only, never from the real engine state, so the bar cannot leak who
acted (padded 20-30 s completions make a non-actor indistinguishable from a slow one).
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
import traceback
from datetime import datetime, timezone
from typing import Any, Callable, Sequence

from langchain_core.runnables.config import set_config_context
from langgraph.constants import TASKS
from langgraph.runtime import Runtime
from langgraph.types import Command, StateSnapshot
from pydantic_core import to_jsonable_python

from Agents.config import RunConfig, build_runnable_config, normalize_run_config
from Agents.llm_factory import GameModels
from Agents.llm_factory.embeddings import ProviderKeyRejected
from Agents.nodes.day.actors import preview_discuss
from Agents.llm_factory.outcomes import TurnOutcomes
from Agents.observability import EvalCaseSink
from Agents.observability.log_context import GAME_ID
from Agents.run_fingerprint import runtime_fingerprint
from Agents.graphs.parent import parent_graph_compiled
from Agents.rules.board_clocks import alive_role_counts
from Agents.schemas.human_player import HumanTurnRequest
from Agents.state import fresh_game_state
from Agents.tracing import Metrics, create_langfuse_handler, flush, get_langfuse
from Agents.turn.action_space import KILL_TARGET
from Agents.turn.drafting_agent import draft_from_notes, player_direction
from Agents.turn.eval import TURN_CAPTURE, TurnCapture
from Agents.turn.human_turn import validate_human_response

from server.error_reporting import report_game_failure
from server.game.cast import CastSeat, draw_cast
from server.storage.game_repository import GameRepository
from server.storage.eval_cases import RECORD_FORMAT, encode_cases
from server.storage.prompt_captures import build_capture, encode_capture
from server.game.model_catalog import game_model, menu_models
from server.game.pacing import PacingTracker
from server.schemas import events as ev
from server.game.seat_clocks import SeatClocks
from server.game.translate import Translator, get_source_graph, is_cached
from server.game.usage import UsageMeter

logger = logging.getLogger(__name__)

_USAGE_SAVE_EVERY_S = 30.0
# The most a finished game waits to write its prompts down for the leak audit before giving up.
_CAPTURE_SAVE_TIMEOUT_S = 60.0

# How many times one question may be drafted. The wait for each draft is
# credited back to the seat's clock, so without a cap an unhappy drafter could keep the
# table waiting for as long as they liked. The credit itself is capped too: a draft that
# stalls on the model (and is rescued after its timeouts) is not the whole table's wait.
DRAFTS_PER_TURN = 3
DRAFT_CREDIT_CAP_S = 20.0

# The phases a human is asked in by day; every other phase is a night one.
DAY_PHASES = frozenset({"day_channel", "day_votes"})
# The pack's turns that go one wolf at a time, by the name the page knows each by.
PACK_TURN_KINDS = {"wolf_channel": "wolf_discuss", KILL_TARGET: "carrier_kill"}


def _paused_task(snapshot: StateSnapshot, interrupt_id: str, seat: str):
    """The node run paused on this seat's question, and the snapshot of the graph it runs
    in, as (snapshot, task); None when there is none. The day's talk runs in a subgraph, so
    the search walks down into each subgraph the snapshot shows."""
    for task in snapshot.tasks:
        if isinstance(task.state, StateSnapshot):
            found = _paused_task(task.state, interrupt_id, seat)
            if found is not None:
                return found
        elif any(i.id == interrupt_id or (isinstance(i.value, dict)
                                          and i.value.get("player_id") == seat)
                 for i in task.interrupts):
            return snapshot, task
    return None


def served_fingerprint(models: GameModels) -> dict:
    """The runtime fingerprint of a served game: the same fields a command-line game stamps,
    with the model this game was started on, plus its rescue model. The server image holds
    no git repository, so the commit is the one the image was built with (LANGFUSE_RELEASE,
    set from the build's GIT_COMMIT argument)."""
    fingerprint = runtime_fingerprint(game_model=models.model or None)
    if fingerprint["git_commit"] == "unknown":
        fingerprint["git_commit"] = os.environ.get("LANGFUSE_RELEASE") or "unknown"
    fingerprint["rescue_model"] = models.rescue_model
    return fingerprint


class GameSession:
    """One running game: the task that drives the engine, the log of what it produced,
    and the browsers watching it.

    Two lifecycles live here, and they run independently of each other:

    * The game's: one task, from start() to _end(). It runs whether or not anyone is
      watching, pauses while a human seat owes an answer (and, in a solo game, while
      its living player is away), and ends when the game is over, dropped, or crashed.
    * The streams': one open event stream per browser tab, from subscribe() to
      unsubscribe(). There are zero to many at once, they come and go at any point in
      the game, and each is a queue that _deliver() feeds.

    They meet in two places only: a seat holder's stream opening or closing tells the
    AFK clocks whether that seat is present (and, opening, wakes a solo game suspended
    for its player), and the last stream closing after the game has ended fires on_idle
    so the registry can forget this object.

    Attributes, by job. Every one is set in __init__; this is the only place they are
    explained.

    Which model runs, and who pays. Kept out of RunConfig on purpose: RunConfig is
    fingerprinted and recorded, and a key must never be written down.
      _api_key        the player's key, if a player paid. Session memory only; also the
                      string the error report scrubs.
      _backup_key     the player's key for a second company, if they sent one: the rescue
                      runs on that company's backup model with it. Held and scrubbed as
                      the key is; gone after a restart (only the key is asked for again).
      _models         this game's models object: its model, its rescue model from the
                      catalogue, the key if any, the stall count and the clients built on
                      the key. A bare key with no model runs the catalogue's first row.
                      Carried to the engine in the graph context ("models"), so every turn
                      asks this object for its model. No model and no key = the
                      environment decides.

    Engine bootstrap: what one graph run needs, the same entry path as the CLI.
      config        the LangGraph runnable config: thread id, checkpointer wiring.
      game_id       the game's identity, minted by RunConfig; also the URL key.
      _session_id   the tracing session id: the game id unless the run config names one.
                    Langfuse groups every trace of this game under it, so a game that
                    resumed after a restart is found by its id as one session of two traces.
      _graph        the compiled parent graph; tests inject a fake.
      _repository   the database gateway; None means nothing is written down.
      _context      runtime context handed to every node: metrics and the eval-case
                    sink.
      capture       every prompt this game's AI players were sent and every private read
                    they made. Set on the TURN_CAPTURE ContextVar, so two
                    games running at once never write into each other's lists. Saved when
                    the game ends, for the offline leak audit (housekeeping/leak_audit.py).
      _capture_partial  True once the game has been resumed after a restart: what was
                    captured before the restart died with the old process.

    What travels to the browsers.
      translator    turns each engine chunk into zero or more typed events. Stateful:
                    it keeps its own view of roles and the running seq counter.
      log           every durable event, in seq order. A reconnecting viewer is caught
                    up from this list. An event is added only after its write to the
                    repository has returned, committed or failed (see _on_chunk).
      game_over     flips True on the game_over event. From then on the stream route
                    treats every viewer as an observer and sends the held-back events.

    Bookmarks for the write-through: how much of the above is already in the database,
    so each save writes only what came after.
      _unsaved_events     the events whose write failed, in seq order. They are already in
                          the log and already sent; the next write sends them again.
      _saved_humans       the human seat list as last written to the game row.
      _saved_cast         whether the cast has reached the game_cast table.

    The human turn, where the game waits.
      human_players     which seats the engine dealt to humans, read from its first
                        chunk. Served by GET /games so the client knows whose seats to
                        draw.
      _seat_tokens      each joiner's secret, in join order. Join order is deal order,
                        so token i owns human_players[i]; seat_for_token() is the
                        proof of identity behind turns, private event tiers and the
                        status "you" field.
      _picks            the puppet each joiner chose, aligned with _seat_tokens (None
                        where nobody chose). Applied when the seats are dealt.
      cast              which puppet stands at each engine seat, drawn at the deal:
                        the picks where they were made, the house's draw elsewhere.
                        Served by GET /games and written down with the game, so the
                        replay shows the same puppets. Empty until the deal.
      pending_requests  the questions the engine is waiting on, keyed by seat. A dict
                        because a parallel step (night actions, votes) can ask several
                        human seats at once. Two jobs: the keys say which seats still
                        owe an answer (the status route, the sweeper and recovery read
                        that), and each value holds that turn's rules, which the
                        answer is checked against. The full request never leaves the
                        server; the wire carries only the slim input_request event.
      _announced        seat -> (day, phase) of a question parked from the engine's
                        announcement, before its interrupt existed (a vote or a night
                        action: the prompt opens while the agents act). The interrupt
                        that follows adopts the parked question and its answer, if one
                        is already in, instead of asking again.
      _pending_ids      the engine's own id for each parked question, so a batch of
                        answers can be filed back under the names the engine expects.
      _pending_phases   the phase of each parked question, kept until its answer is handed
                        over: by day the engine waits for every answer, at night for one.
      _question_seqs    seat -> the seq of the input_request event that asked its open
                        question: what the page sends back with the answer.
      _pending_answers  one empty Future per parked seat, created at park time: the
                        hand-off between the HTTP world and the game task. submit_turn
                        sets the answer on it; _collect_answers waits for them and
                        resumes the engine with those that are in. A Future takes one
                        value only, and the task waits on the exact object created at
                        park time, so the answer is always set in place, never by
                        replacing the entry.
      clocks            the SeatClocks: one AFK timer per waiting seat. It shares the
                        pending_requests dict, asks the session who is present, and
                        answers an expired turn through submit_turn as a delegate.
                        Multi-human tables only.
      parked_since      when the current batch of questions was asked; None while the
                        engine runs. The retention sweeper reads it.
      awaiting_key      True for a key-funded game rebuilt after a restart, until a
                        seat holder supplies the key again (the live registry's
                        resume_with_key). No task runs during the wait; the sweeper
                        treats it like a parked turn.
      suspended_since   when a solo game stopped to wait for its absent player; None
                        while the player is here or the game is not solo. The sweeper
                        reads it like parked_since.
      _player_returned  set by subscribe() whenever a human seat's stream opens; the
                        suspended task waits on it, then checks it is its player.

    The streams' lifecycle.
      _subscribers  one queue per open event stream, keyed by the queue because that is
                    the handle the route holds. The value is the connection's seat
                    token, "" for a spectator, mapped to a seat on every check rather
                    than once at connect time, since seats are dealt after streams open.
      _tracker      the PacingTracker; its snapshots are pushed into the same queues.

    The game's own lifecycle.
      _task       the asyncio task running the game, created by start() or
                  resume_game().
      _finished   the "ended" flag, set by _end() on every way out; wait_finished()
                  awaits it, ended reads it.
      error       why the game died, with the key redacted, or the reason it was
                  dropped. GET /games serves it as the ended card's text.
      on_idle     set by the live registry. Fired once, when the game has ended and its
                  last viewer has gone, so the registry can forget this object.
    """

    def __init__(self, run_config: RunConfig | dict[str, Any], *,
                 api_key: str = "", model: str = "", backup_model: str = "", backup_key: str = "",
                 seat_tokens: Sequence[str] = (), picks: Sequence[str | None] = (),
                 graph=None, repository: GameRepository | None = None) -> None:

        # Which model runs, and who pays.
        self._api_key = api_key
        self._backup_key = backup_key
        if api_key and not model:
            model = menu_models()[0].model
        row = game_model(model)
        self._models = GameModels(
            api_key=api_key, model=model,
            rescue_model=(backup_model if backup_key else None) or (row.rescue_model if row else None),
            backup_key=backup_key,
        )

        # Engine bootstrap.
        run = normalize_run_config(run_config)
        # The code version, prompt hash and models go on every span of the game's trace, as
        # they do for a command-line game, and on the game's row with each run of its task.
        self.fingerprint = served_fingerprint(self._models)
        self.config = build_runnable_config(
            run, metadata={"runtime_fingerprint": self.fingerprint})
        self.game_id: str = self.config["configurable"]["game_id"]
        self._session_id = run.session_id or self.game_id
        self._graph = graph if graph is not None else parent_graph_compiled
        self._repository = repository
        # seat_puppets: the cast as the engine reads it (a seat speaks in its puppet's voice when the
        # game has voices on); filled at the deal or from the stored cast.
        self._context = {"metrics": Metrics(), "eval_sink": EvalCaseSink(), "seat_puppets": {},
                         "models": self._models}
        self.capture = TurnCapture()
        self._capture_partial = False
        # Tokens and call time per model, saved on the row as the game goes (server/game/usage.py).
        self.usage_meter = UsageMeter()
        self._usage_saved_at = 0.0
        # Which turns were not the game's own model's: kept here and shared with whichever
        # models object the game currently has, so swapping that object loses nothing.
        self.turn_outcomes = TurnOutcomes()
        self._models.outcomes = self.turn_outcomes
        self.cached_steps = 0
        self._outcomes_changed = False
        self._outcomes_saved_at = 0.0

        # What travels to the browsers, and how much of it is already saved.
        self.translator = Translator()
        self.log: list[ev.DurableEvent] = []
        self.game_over = False
        self._unsaved_events: list[ev.DurableEvent] = []
        self._saved_humans: list[str] = []
        self._saved_cast = False

        # The human turn.
        self._seat_tokens = list(seat_tokens)
        self._picks = list(picks)
        self.human_players: list[str] = []
        self.cast: list[CastSeat] = []
        self.pending_requests: dict[str, HumanTurnRequest] = {}
        self._announced: dict[str, tuple[int, str]] = {}
        self._pending_ids: dict[str, str] = {}
        self._pending_phases: dict[str, str] = {}
        self._question_seqs: dict[str, int] = {}
        self._pending_answers: dict[str, asyncio.Future] = {}
        self._drafts_used: dict[str, int] = {}
        self._drafting: set[str] = set()  # seats with a draft on its way
        self.clocks = SeatClocks(
            self.game_id, self.pending_requests, enabled=len(self._seat_tokens) > 1,
            seat_present=self.seat_present, anyone_present=lambda: self.humans_present,
            delegate=lambda seat: self.submit_turn({"delegate": True}, seat=seat),
            on_change=self.publish_deadline)
        self.parked_since: datetime | None = None
        self.awaiting_key: bool = False
        self.suspended_since: datetime | None = None
        self._player_returned = asyncio.Event()

        # The streams' lifecycle.
        self._subscribers: dict[asyncio.Queue, str] = {}
        self._tracker = PacingTracker(self.publish_pacing)

        # The game's own lifecycle.
        self._task: asyncio.Task | None = None
        self._finished = asyncio.Event()
        self.error: str | None = None
        self.on_idle: Callable[[], None] | None = None

    # -- the game's lifecycle: start, run, end ---------------------------------------------

    def start(self) -> None:
        self._task = asyncio.get_running_loop().create_task(
            self._run(fresh_game_state()), name=f"game-{self.game_id}")
        logger.info("game %s: task started (byok=%s, model=%s)",
                    self.game_id, bool(self._api_key), self.model or "server-default")

    async def _run(self, graph_input: Any, waiting_on_humans: bool = False) -> None:
        TURN_CAPTURE.set(self.capture)
        GAME_ID.set(self.game_id)  # every log line of this task and its worker threads
        recovered = graph_input is None
        self._capture_partial = self._capture_partial or recovered
        trace_input = {"game_id": self.game_id, "recovered": recovered}
        # One trace per run of the task, grouped by the game id as the session. A game
        # resumed after a restart is a second trace in the same session. (Seeding the trace
        # id from the game id was tried and made the SDK treat this span as a child of a
        # remote parent that does not exist, so the trace had no root and lost its name.)
        try:
            with get_langfuse().start_as_current_observation(
                as_type="span", name="werewolf-game", input=trace_input,
            ) as root:
                # The LangGraph callback nests under this root through the active context,
                # like the CLI path. Handing it the ids explicitly instead makes the SDK mark
                # the graph's own chain span as a trace root, and Langfuse then names the
                # trace "LangGraph" and takes the chain's output as the trace's.
                self.config["callbacks"] = [create_langfuse_handler(), self.usage_meter]
                root.update_trace(
                    name="werewolf_game", session_id=self._session_id,
                    input=trace_input, output={"status": "running"},
                    metadata={
                        "game_id": self.game_id,
                        "model": self._models.model or "server-default",
                        "byok": bool(self._api_key),
                        "recovered": recovered,
                    },
                )
                await self._record_run(getattr(root, "trace_id", "") or "", recovered)
                try:
                    await self._drive_graph(graph_input, waiting_on_humans)
                    final_output = {
                        "status": "success", "game_over": self.game_over,
                        "event_count": len(self.log),
                    }
                    root.update(output=final_output)
                    root.update_trace(output=final_output)
                except asyncio.CancelledError:
                    # A restart is an interrupted trace, not a failed game. The recovered
                    # process opens the next trace in the same session and writes success.
                    interrupted_output = {
                        "status": "interrupted", "event_count": len(self.log)}
                    root.update(output=interrupted_output)
                    root.update_trace(output=interrupted_output)
                    raise
                except Exception as exc:  # surface, don't vanish: report task death
                    # A refused key is told in plain words (the page shows them); the rest raw.
                    detail = str(exc) if isinstance(exc, ProviderKeyRejected) else repr(exc)
                    # Provider auth errors can echo the credential; viewers see error text.
                    detail = self._redact(detail)
                    self.error = detail
                    error_output = {"status": "error", "error": detail}
                    root.update(output=error_output, level="ERROR", status_message=detail)
                    root.update_trace(output=error_output)
                    trace = self._redact("".join(traceback.format_exception(exc)))
                    logger.error("game %s: task died: %s\n%s", self.game_id, detail, trace)
                    if not isinstance(exc, ProviderKeyRejected):  # the player's key, not a bug
                        report_game_failure(exc, game_id=self.game_id, model=self.model,
                                            byok=bool(self._api_key), secrets=self._secrets)
                    if self._repository is not None:
                        await self._repository.update_game(
                            self.game_id, status="dropped", error=detail)
                finally:
                    # No phase update here: cancellation must leave the durable row
                    # 'running' so the next boot's recovery picks the game up.
                    if self.error is None:
                        logger.info("game %s: finished (game_over=%s, %d events)",
                                    self.game_id, self.game_over, len(self.log))
        finally:
            # Whatever way the task leaves, including a failure in the tracing setup
            # above: mark the game ended, then push the buffered spans out.
            self._end()
            await self._send_spans()

    async def _send_spans(self) -> None:
        """Send the spans still buffered for this game, and wait until they are sent.

        The send is a blocking call that waits on the trace store: 5 to 15 seconds were
        measured with the store unreachable (2026-11-20). On the event loop it would stop
        every viewer of every game for that long, so it runs on a worker thread. The task
        still waits for it, so a game stopped at shutdown has its spans sent before the
        stop returns."""
        started = time.monotonic()
        await asyncio.to_thread(flush)
        logger.info("game %s: trace send took %.1f s", self.game_id, time.monotonic() - started)

    async def _drive_graph(self, graph_input: Any, waiting_on_humans: bool) -> None:
        """The streaming loop. Run the engine until the game ends, handling each chunk as
        it arrives. Each time the engine pauses for a human seat, the stream ends; wait
        for the answers it can go on with, then resume it. After each chunk a
        solo game may stop and wait for its absent player (_wait_for_absent_player).
        Returns only when the game is over, or a restart cancels the task, or the engine
        raises."""
        if waiting_on_humans:
            # Recovered at an interrupt: the seats were re-parked from the checkpoint
            # before this task started; wait for their answers.
            graph_input = Command(resume=await self._collect_answers())
        try:
            while True:
                interrupted = False
                async for chunk in self._graph.astream(
                    graph_input, config=self.config, context=self._context,
                    stream_mode=["updates", "custom"], subgraphs=True, version="v2",
                ):
                    if await self._on_chunk(chunk):
                        # Sticky: the interrupt chunk is often NOT last (siblings keep
                        # streaming after it), so keep consuming and remember it.
                        interrupted = True
                    # _on_chunk has already written this chunk's events before sending
                    # them; this saves the rest (seats, cast, usage, turn outcomes).
                    await self._persist_tail(events=False)
                    await self._wait_for_absent_player()
                if not interrupted:
                    break
                # Resume with user input: every answer by day, the first in at night.
                graph_input = Command(resume=await self._collect_answers())
        except Exception as exc:
            if not self.game_over:
                raise
            # The game was played to its end and only the post-game step failed: keep the
            # game (a replay without its extraction input) rather than drop it (2026-10-17: a
            # draw's empty winner broke the extraction input and lost a finished game).
            trace = self._redact("".join(traceback.format_exception(exc)))
            logger.error("game %s: failed after game over; archiving it anyway\n%s",
                         self.game_id, trace)
            report_game_failure(exc, game_id=self.game_id, model=self.model,
                                byok=bool(self._api_key), secrets=self._secrets,
                                after_game_over=True)
        if self.game_over and self._repository is not None:
            # The final chunk may have failed to save, with no next chunk to retry it.
            # One last attempt is bounded; completion still checks for any shortfall.
            await self._persist_tail()
            # Existing EventRows become the replay: completion only finalizes metadata
            # and lifecycle on their parent GameRow, never copies the log.
            await self._repository.complete_game(
                self.game_id, self.log, len(self.human_players),
                extraction_input=self.translator.extraction_input)
            await self._save_capture()
            await self._save_eval_cases()

    async def _save_capture(self) -> None:
        """Write down what this game's AI players were sent, so the nightly leak audit can
        check that no private information reached the wrong player. The game is already over
        and saved; a failure here is logged, and waiting on it is capped, so it never holds
        the game up."""
        async def write() -> None:
            if not self._repository.configured:
                return  # no database: nothing is written down, and no checkpoint to read
            final = await self._graph.aget_state(self.config)
            blob = await asyncio.to_thread(lambda: encode_capture(build_capture(
                self.capture, final.values, partial=self._capture_partial)))
            await self._repository.record_capture(
                self.game_id, blob, n_prompts=len(self.capture.prompts),
                partial=self._capture_partial)
        try:
            await asyncio.wait_for(write(), timeout=_CAPTURE_SAVE_TIMEOUT_S)
        except Exception:
            logger.exception("game %s: prompt capture not saved (game unaffected)", self.game_id)

    async def _save_eval_cases(self) -> None:
        """Write down the evaluation cases this game built, so served play can be evaluated
        later without reading the trace store. A batch game writes the same list to a file.
        The cases built before a restart died with the old process, so a resumed game's row is
        marked partial. The game is already over and saved; a failure here is logged, and
        waiting on it is capped, so it never holds the game up."""
        records = list(self._context["eval_sink"].records)

        async def write() -> None:
            if not records or not self._repository.configured:
                return
            blob = await asyncio.to_thread(encode_cases, records)
            await self._repository.record_eval_cases(
                self.game_id, blob, n_cases=len(records), partial=self._capture_partial,
                record_format=RECORD_FORMAT)
        try:
            await asyncio.wait_for(write(), timeout=_CAPTURE_SAVE_TIMEOUT_S)
        except Exception:
            logger.exception("game %s: evaluation cases not saved (game unaffected)", self.game_id)

    async def _wait_for_absent_player(self) -> None:
        """If this is a solo game and its player is away, wait here until they are back.
        Called between chunks, so while it waits the stream is not read and the engine
        goes no further than the step it is in (see the module docstring). There is no
        grace period: a drop of a second or two suspends and resumes at no cost, since the
        step in flight keeps running either way.

        Returns at once when there is nothing to wait for. Otherwise it records when the
        wait began (the sweeper reads suspended_since) and wakes each time a human seat's
        stream opens, until one of them is this player's. A restart or a drop cancels
        the wait like any other."""
        seat = self._absent_solo_seat()
        if not seat:
            return
        since = self.suspended_since = datetime.now(timezone.utc)
        logger.info("game %s: suspended, its player (%s) is away", self.game_id, seat)
        try:
            while not self.seat_present(seat):
                self._player_returned.clear()
                await self._player_returned.wait()
        finally:
            self.suspended_since = None
        logger.info("game %s: resumed, its player (%s) is back after %d s", self.game_id,
                    seat, (datetime.now(timezone.utc) - since).total_seconds())

    def _absent_solo_seat(self) -> str:
        """The player's seat when the game should wait for them, "" when it should not.
        It waits only when there is exactly one human seat, that seat has been dealt, the
        game is not over, the player is alive, and no stream of theirs is open. A game
        with several humans never waits here: it has the AFK clocks."""
        if len(self._seat_tokens) != 1 or self.game_over:
            return ""
        seat = self.seat_of_viewer(self._seat_tokens[0])
        if not seat or self.seat_present(seat) or seat in self._dead_seats:
            return ""
        return seat

    async def _persist_tail(self, *, events: bool = True) -> None:
        """Push the unsaved events + newly-learned human seats to the game repository.
        Only committed writes advance the bookmarks; a failed save is retried with the
        next chunk. Storage disabled counts as a successful no-op, and write failures
        never stop the game.

        ``events=False`` skips the events: the streaming loop passes it after each chunk,
        because _on_chunk has just tried them, and a second try at once would only double
        the wait while the database is down. The call after game over writes them, as the
        one retry of a final chunk that failed to save."""
        if self._repository is None:
            return
        if events:
            await self._save_events([])
        if self.human_players != self._saved_humans:
            if await self._repository.update_game(
                    self.game_id, human_players=self.human_players):
                self._saved_humans = list(self.human_players)
        if self.cast and not self._saved_cast:
            self._saved_cast = await self._repository.record_cast(self.game_id, self.cast)
        # Usage changes with every model call, so it is saved at most every 30 seconds, and
        # always at the end; a restart loses at most the last 30 seconds of counts.
        if self.usage_meter.changed and (
                self.game_over or time.monotonic() - self._usage_saved_at >= _USAGE_SAVE_EVERY_S):
            if await self._repository.update_game(self.game_id, usage=self.usage_meter.snapshot()):
                self._usage_saved_at = time.monotonic()
            else:
                self.usage_meter.changed = True
        # The record of rescued, defaulted and cached turns is saved on the same schedule.
        if self._repository is not None and (
                self.turn_outcomes.changed or self._outcomes_changed) and (
                self.game_over
                or time.monotonic() - self._outcomes_saved_at >= _USAGE_SAVE_EVERY_S):
            snapshot = {**self.turn_outcomes.snapshot(), "cached_steps": self.cached_steps}
            if await self._repository.update_game(self.game_id, turn_outcomes=snapshot):
                self._outcomes_saved_at, self._outcomes_changed = time.monotonic(), False
            else:
                self._outcomes_changed = True

    async def _record_run(self, trace_id: str, recovered: bool) -> None:
        """Write this run of the task on the game's row: its trace id (empty when tracing is
        off), when it started, whether it follows a restart, and the fingerprint of the code
        running it. A failure is logged and never holds the game up."""
        if self._repository is None:
            return
        await self._repository.record_run(self.game_id, {
            "trace_id": trace_id,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "recovered": recovered,
            "fingerprint": self.fingerprint,
        })

    async def _on_chunk(self, chunk) -> bool:
        """Handle one chunk from the engine's stream. Returns True when the chunk is an
        interrupt, which tells the streaming loop the engine is about to pause.

        Upon interrupt, the engine surfaces the same interrupt event twice, first in the
        subgraph, followed by the parent graph, because the stream reports nested graphs
        at every level. Only the parent graph's interrupt is parked for human input.

        Translates the chunk into events the browser understands, writes them to the
        repository and waits for the write, and only then appends them to the event log
        and sends them to every connected stream. The log comes after the write too, not
        only the send, because a new stream and the status route read the log directly.
        So a crash during the write leaves no viewer holding an event the table never
        held. A failed write does not hold the events back: they are appended and sent,
        and written again with the next chunk. Upon game over, allows all viewers access
        to all event types.

        Updates the progress bar.

        A cached chunk emits nothing and adds no pacing tick. Its ballots still refill
        the translator's buffers: a restart may have lost them before collection.
        """
        chunk = to_jsonable_python(chunk)  # engine objects -> the JSON shape the handlers read
        data = chunk.get("data") or {}
        if is_cached(chunk):
            # A step replayed from the turn cache built no prompt and called no model, so
            # nothing else records it. Counted on the game's row, and logged with the step.
            self.cached_steps += 1
            self._outcomes_changed = True
            logger.info("game %s: engine step replayed from the turn cache (%s)",
                        self.game_id, ", ".join(k for k in data if not k.startswith("__")) or "?")
            self.translator.restore_cached_inputs(chunk)
            return False

        if chunk.get("type") == "custom" and data.get("event") == "human_turn_opened":
            self.announce(data)  # parked first, so the event goes out with its deadline
        interrupted = "__interrupt__" in data and not (chunk.get("ns") or ())
        if interrupted:
            self.parked_since = datetime.now(timezone.utc)
            # At night the engine resumes on part of the answers and raises the questions
            # still open again. They keep their clock and their prompt: only new ones are
            # parked and sent. Told by id, since two rounds of the pack's talk share their
            # seat, day and phase.
            data["__interrupt__"] = [item for item in data["__interrupt__"]
                                     if not self._is_open(item.get("id", ""))]
            for item in data["__interrupt__"]:
                self.park(HumanTurnRequest.model_validate(item["value"]), item.get("id", ""))

        events = self.translator.translate(chunk, deadlines=self.turn_deadlines)
        await self._save_events(events)
        for event in events:
            self.log.append(event)
            if event.type == "input_request":
                self._question_seqs[event.player] = event.seq
            if event.type == "game_over":
                self.game_over = True
            self._deliver(event)

        self._tracker.on_chunk(get_source_graph(chunk), data)

        if "INITIALIZE_GAME" in data:  # the deal: which seats went to humans
            self.human_players = list(data["INITIALIZE_GAME"].get("human_players") or [])
            self._deal_cast(list(data["INITIALIZE_GAME"].get("roles") or {}))
        return interrupted

    async def _save_events(self, events: list[ev.DurableEvent]) -> None:
        """Write the given events, together with any whose earlier write failed, and wait.
        A failed write keeps them all for the next try; the table ignores a seq it already
        holds, so sending one twice is safe. With storage off nothing is kept."""
        if self._repository is None:
            return
        self._unsaved_events.extend(events)
        if self._unsaved_events and await self._repository.record_events(
                self.game_id, list(self._unsaved_events)):
            self._unsaved_events.clear()

    def _deal_cast(self, seats: list[str]) -> None:
        """Give every seat its puppet, now that the engine has said which seats are
        whose: each joiner's pick lands on the seat they were dealt, and the house
        draws the rest. Runs once, at the deal; a rebuilt game gets its cast back
        from the table instead."""
        if self.cast or not seats:
            return
        picks = {seat: pick for seat, pick in zip(self.human_players, self._picks) if pick}
        self.cast = draw_cast(seats, picks)
        self._share_cast()

    def _share_cast(self) -> None:
        """Hand the cast to the engine's runtime context, where each seat's voice is looked up."""
        self._context["seat_puppets"].update({c.seat: c.character for c in self.cast})

    async def drop(self, reason: str) -> None:
        """Give this game up for good: stop it and record why. Retention calls this on a
        parked game nobody is watching. The reason is what viewers see on the ended
        card; the live registry marks the row dropped."""
        self.error = reason
        await self.suspend()
        self._end()  # a never-started shell has no task to settle it

    async def suspend(self) -> None:
        """Stop the task because the process is going down; the game is not over. Its row
        stays running and the next boot rebuilds it from the last checkpoint and the
        saved events. Cancellation lands at the task's next await; a sync node already
        inside LangGraph's executor finishes its current step in its worker thread."""
        self.clocks.cancel_all()
        if self._task is not None and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            logger.info("game %s: cancelled on server shutdown", self.game_id)

    async def wait_finished(self) -> None:
        """Block until the game has ended, whichever way."""
        await self._finished.wait()

    @property
    def ended(self) -> bool:
        """The game reached its end, its task died, or it was abandoned. Read-only: the
        session ends itself through _end, and nothing outside sets it."""
        return self._finished.is_set()

    @property
    def _secrets(self) -> tuple[str, ...]:
        """The player's keys this game holds: what every report of it scrubs."""
        return tuple(key for key in (self._api_key, self._backup_key) if key)

    def _redact(self, text: str) -> str:
        """``text`` with the player's keys replaced."""
        for key in self._secrets:
            text = text.replace(key, "***")
        return text

    def _use_models(self, models: GameModels) -> None:
        """Replace the game's models object, here and in the context the engine reads. The
        new object carries on the game's record of rescued and defaulted turns."""
        models.outcomes = self.turn_outcomes
        self._models = models
        self._context["models"] = models

    def _end(self) -> None:
        """Mark the game ended, wake anyone waiting on it, and let the registry know if
        nobody is watching. The only place the ended flag is set. The player's key, and the
        clients built on it, are let go here: an ended game makes no more calls."""
        if self._secrets:
            self._use_models(self._models.without_keys())
        self._api_key = self._backup_key = ""
        self._finished.set()
        self._maybe_idle()

    # -- the human turn, where the game waits (POST /turns) --------------------------------

    def announce(self, payload: dict) -> None:
        """The engine says a human's vote or night action is coming (announce_human_turn):
        park the question now, with the targets the node will offer, so the prompt opens
        while the agents act. The interrupt, when it comes, adopts it (see park). A second
        announcement of the same question (its step re-run after a crash) changes nothing."""
        seat, key = payload["player"], (payload["day"], payload["phase"])
        if self._announced.get(seat) == key and (
                seat in self.pending_requests or seat in self._pending_answers):
            return
        self.park(HumanTurnRequest(
            player_id=seat, role=payload["role"], phase=payload["phase"], day=payload["day"],
            instruction="", valid_targets=list(payload["valid_targets"]),
            # The same rule the engine's own request applies (human_turn.py): a discussion
            # turn or a pack chat round may be passed, a vote or a night action may not. The
            # announced question stays the one on record, so it must carry the right rule.
            can_pass=payload["phase"] in ("day_channel", "wolf_channel"),
            bodies=list(payload.get("bodies") or []),
            dialogue="", day_summaries="", surviving_players=[], dead_roster="",
            alive_roles="", firing_brief="", wolf_channel="", previous_strategy=""))
        self._announced[seat] = key

    def park(self, request: HumanTurnRequest, interrupt_id: str = "") -> None:
        """Hold one question for a human seat until /turns answers it, and start the
        seat's AFK clock. The question is kept so the answer can be checked against its
        rules; the empty Future is what the game task waits on. The interrupt id is what
        the engine wants the answer filed under; without one, the seat is used.

        A question already parked from its announcement is adopted: the interrupt only
        brings the id to file the answer under. The announced question stays the one on
        record (the clock checks it by identity) and its answer, if already in, stands."""
        seat = request.player_id
        if (self._announced.get(seat) == (request.day, request.phase)
                and seat in self._pending_answers):
            self._pending_ids[seat] = interrupt_id or seat
            return
        self.pending_requests[seat] = request
        self._pending_ids[seat] = interrupt_id or seat
        self._pending_phases[seat] = request.phase
        self._question_seqs.pop(seat, None)  # known once its event is numbered
        self._drafts_used.pop(seat, None)  # a new question, a fresh allowance
        self._pending_answers[seat] = asyncio.get_running_loop().create_future()
        self.clocks.arm(request)  # a no-op for solo tables

    def _is_open(self, interrupt_id: str) -> bool:
        """This question is already parked, and its answer, if in, not yet handed over."""
        return bool(interrupt_id) and interrupt_id in self._pending_ids.values()

    def number_open_questions(self) -> None:
        """After a restart: give each question parked from the checkpoint the number of the
        event that asked it, read from the log, so the page's answer can name it."""
        for event in self.log:
            if event.type == "input_request" and event.player in self.pending_requests:
                self._question_seqs[event.player] = event.seq

    def _check_question(self, seat: str, question_seq: int | None) -> None:
        """LookupError when a request names another question than the one the seat owes."""
        if question_seq is not None and question_seq != self._question_seqs.get(seat):
            raise LookupError("that turn is over: this was for an earlier question")

    def submit_turn(self, body: dict, seat: str, question_seq: int | None = None) -> None:
        """Take one seat's answer and validate it against the question that seat was
        asked (the same rules as the CLI game). ``question_seq`` is the number of the
        input_request the page was answering: a line sent as its turn ran out must not
        become the answer to the seat's next question. None skips that check (the seat's own
        AI, and a page from before the number was sent). Raises HumanTurnContractError on an
        illegal move, LookupError when the seat owes nothing or owes another question."""
        request = self.pending_requests.get(seat)
        # one answer whether or not another seat owes a turn: which one would tell a villager
        # at night that a human night actor is choosing (multiplayer audit, 2026-10-15)
        if request is None:
            raise LookupError(f"no pending input_request for seat {seat!r}")
        self._check_question(seat, question_seq)
        response = validate_human_response(request, body)
        # Crosses the seat off so a duplicate response (second tab opened, restart lag)
        # raises LookupError. The answer is set right after: nothing between can fail.
        del self.pending_requests[seat]
        self._pending_answers[seat].set_result(response.model_dump())
        self.clocks.clear(seat)
        self._drafts_used.pop(seat, None)
        self._publish_pack_turn(seat)
        logger.info("game %s: turn accepted for %s (%d seat(s) still owe input)",
                    self.game_id, seat, len(self.pending_requests))

    async def draft_line(self, seat: str, notes: str, current: str = "",
                         seat_notes: dict[str, str] | None = None,
                         suspect: str = "", *,
                         question_seq: int | None = None) -> tuple[str, int]:
        """Draft a line for the discussion turn a seat owes, without sending anything.
        Returns the line and how many drafts the turn still allows.

        On a day speech turn the seat's own agent writes it: the turn it would take if the
        player handed it over, with the same prompt and everything it knows, but nothing it
        does is kept. Given nothing else, that is its own line. The player's ``notes`` (with
        ``current``, the line in their box, to revise) and their notebook (``seat_notes``,
        ``suspect``) are added to that prompt only here. On the wolves' night talk the
        older helper rewrites the notes into a line to the pack.

        An empty line means the agent would pass. The time the seat spent waiting on the
        model is credited back to its clock, so drafting costs the player no thinking time,
        and the cap keeps a turn from stretching. ``question_seq`` names the turn the line is
        for, as in submit_turn. LookupError when the seat owes no discussion turn, owes
        another one than that, or has used its drafts; ValueError when the notebook names a seat
        not at this table; RuntimeError when the model failed (the player can still type)."""
        request = self.pending_requests.get(seat)
        if request is None:
            raise LookupError(f"no pending input_request for seat {seat!r}")
        self._check_question(seat, question_seq)
        if request.phase not in ("day_channel", "wolf_channel"):
            raise LookupError("only a discussion turn can be drafted")
        seat_notes = seat_notes or {}
        table = self._seats or set(request.surviving_players)
        strangers = sorted({*seat_notes, *([suspect] if suspect else [])} - table)
        if strangers:
            raise ValueError(f"not a seat at this table: {', '.join(strangers)}")
        used = self._drafts_used.get(seat, 0)
        if used >= DRAFTS_PER_TURN:
            raise LookupError("no drafts left this turn: send what you have")
        if seat in self._drafting:
            raise LookupError("a draft is already on its way")
        # Taken before the model is asked, and given back if it fails: counted after it
        # answered, drafts sent together all passed the cap, each a paid call adding up to
        # the credit cap to the seat's clock (multiplayer audit, 2026-10-15).
        self._drafts_used[seat] = used + 1
        self._drafting.add(seat)
        started = time.monotonic()
        try:
            if request.phase == "day_channel":
                payload = await self._turn_payload(seat)
                direction = player_direction(notes, current, seat_notes, suspect)
                line = await asyncio.to_thread(self._preview_line, seat, payload, direction)
            else:
                line = await asyncio.to_thread(self._draft, request, notes)
        except BaseException:
            if self.pending_requests.get(seat) is request:  # a failed draft is not charged
                self._drafts_used[seat] = used
            raise
        finally:
            self._drafting.discard(seat)
        # the wait goes back to this question's clock only: a new one has its own
        if self.pending_requests.get(seat) is request:
            self.clocks.extend(seat, min(time.monotonic() - started, DRAFT_CREDIT_CAP_S))
        return line, DRAFTS_PER_TURN - used - 1

    @property
    def _seats(self) -> set[str]:
        """Every seat at the table, living or dead, from the game's opening event."""
        started = next((e for e in self.log if e.type == "game_started"), None)
        return set(started.seats) if started is not None else set()

    @property
    def _dead_seats(self) -> set[str]:
        """Every seat that has died, as the players were told: the night's deaths, a
        hidden body included, and the day's lynch. Read from the log, so a game rebuilt
        after a restart knows its dead too."""
        dead = {d.player for e in self.log if e.type == "night_result" for d in e.deaths}
        return dead | {e.player for e in self.log if e.type == "lynch_result" and e.player}

    async def _turn_payload(self, seat: str) -> dict[str, Any]:
        """What the engine handed the seat's waiting turn: the Send its paused node was
        started with, read back from the checkpoint. It is the very input the node runs on
        when the answer arrives, so a preview built from it sees what the real turn sees.
        RuntimeError when the checkpoint holds no such turn."""
        try:
            state = await self._graph.aget_state(self.config, subgraphs=True)
            found = _paused_task(state, self._pending_ids.get(seat, ""), seat)
            if found is not None:
                owner, task = found
                saved = await self._graph.checkpointer.aget_tuple(owner.config)
                for send in saved.checkpoint["channel_values"].get(TASKS) or ():
                    if send.node == task.name and send.arg.get("player_id") == seat:
                        return send.arg
        except Exception as exc:
            raise RuntimeError(f"could not read the seat's turn: {exc!r}") from exc
        raise RuntimeError(f"no paused turn for {seat} in the checkpoint")

    def _preview_line(self, seat: str, payload: dict[str, Any], direction: str) -> str:
        # Runs in a worker thread; the game's models reach it in the context, as in a turn.
        # Traced as its own trace in the game's session, with the model calls under it.
        # The preview's prompt is recorded with the game's own, like any agent turn.
        TURN_CAPTURE.set(self.capture)
        runtime = Runtime(context=self._context, store=getattr(self._graph, "store", None))
        with get_langfuse().start_as_current_observation(
            as_type="span", name=f"draft_preview_{seat}", input={"direction": direction},
        ) as span:
            span.update_trace(name="draft_preview", session_id=self._session_id)
            with set_config_context({"callbacks": [create_langfuse_handler(), self.usage_meter]}) as ctx:
                line = ctx.run(preview_discuss, payload, self.config, runtime, direction)
            span.update(output={"line": line})
        return line

    def _draft(self, request: HumanTurnRequest, notes: str) -> str:
        # Runs in a worker thread, outside the graph, so the game's models are handed in.
        with set_config_context({"callbacks": [self.usage_meter]}) as ctx:
            return ctx.run(draft_from_notes, request, notes, models=self._models)

    async def _collect_answers(self) -> dict[str, Any]:
        """Wait for the answers the engine can go on with, and return them in the shape it
        resumes with.

        By day that is every seat that was asked: in a round or a vote each acts once, and
        nothing follows until all have. At night it is whoever answers first, with any other
        answers already in. The pack talks in turns beside the solo roles, so waiting for all
        of them held a wolf's line, and the next wolf's turn, until the slowest solo role had
        acted (2026-12-31: 72 seconds). The seats still deciding stay parked, and the engine
        raises their questions again (see _on_chunk).

        The answers go back as a dict keyed by the interrupt id the engine gave each
        question, a single answer too. The engine also takes one answer as a bare value, but
        it saves that on the game graph's checkpoint, which stays the same for a whole day or
        night. After a later batch of several answers the saved one is still there, and the
        next question asked takes it as its own answer (2026-12-31: a discussion line reached
        the first voter and ended the game with "Invalid target: None")."""
        at_night = not any(phase in DAY_PHASES for phase in self._pending_phases.values())
        await asyncio.wait(
            self._pending_answers.values(),
            return_when=asyncio.FIRST_COMPLETED if at_night else asyncio.ALL_COMPLETED)
        self.parked_since = None
        answered = [seat for seat, fut in self._pending_answers.items() if fut.done()]
        answers = {}
        for seat in answered:
            answers[self._pending_ids.pop(seat)] = self._pending_answers.pop(seat).result()
            self._pending_phases.pop(seat, None)
            self._announced.pop(seat, None)
        return answers

    @property
    def turn_deadlines(self) -> dict[str, str]:
        """Effective deadline per parked seat (ISO). Sent to the seat's streams each time
        it changes (``publish_deadline``), which is what the page counts down to; also
        served in status, and stamped on input_request as the value the turn was asked with."""
        return self.clocks.deadlines

    # -- after a restart: rebuilt by the live registry -------------------------------------

    def reload_history(self, log: list[ev.DurableEvent], human_players: list[str],
                       cast: Sequence[CastSeat] = (), usage: dict | None = None,
                       turn_outcomes: dict | None = None) -> None:
        """Put back what the database holds for a game that had already started: the
        events the players were sent, which seats are human, and which puppet stands at
        each seat. The live registry reads them from the events table, the game row and
        the cast table and passes them in. All count as already saved, so the next save
        writes only what comes after. A game with no stored cast keeps none: the client
        shows such a game the way it always did. ``usage`` is the row's token counts so far,
        which the meter carries on from."""
        self.log = list(log)
        self.usage_meter = UsageMeter(usage)
        self.turn_outcomes = TurnOutcomes(turn_outcomes)
        self._models.outcomes = self.turn_outcomes
        self.cached_steps = int((turn_outcomes or {}).get("cached_steps", 0))
        self.translator.hydrate(self.log)
        self.human_players = list(human_players)
        self.cast = list(cast)
        self._share_cast()
        self.game_over = any(e.type == "game_over" for e in self.log)
        self._unsaved_events = []
        self._saved_humans = list(self.human_players)
        self._saved_cast = bool(self.cast)

    def take_key(self, api_key: str) -> None:
        """Take a player's key for the model this game runs on. Only meaningful while
        awaiting a key; the registry validates the key with the provider first."""
        row = game_model(self.model)
        self._api_key = api_key
        self._use_models(GameModels(
            api_key=api_key, model=self.model, rescue_model=row.rescue_model if row else None))
        self.awaiting_key = False

    def resume_game(self, *, waiting_on_humans: bool) -> None:
        """Start the task for a game rebuilt after a restart. The engine continues from
        its last checkpoint, re-running the step that was cut off.

        ``waiting_on_humans`` means the game was paused on a human's turn when the
        process died. The live registry has already parked those questions again, so the
        task waits for the answers first and only then resumes the engine."""
        self._task = asyncio.get_running_loop().create_task(
            self._run(None, waiting_on_humans=waiting_on_humans),
            name=f"game-{self.game_id}")
        logger.info("game %s: recovered (waiting_on_humans=%s, %d events rehydrated)",
                    self.game_id, waiting_on_humans, len(self.log))

    @property
    def model(self) -> str:
        """The model this game runs on; empty when the server default is in charge."""
        return self._models.model

    # -- the streams' lifecycle: human player's presence -----------------------------------

    @property
    def connected_seats(self) -> set[str]:
        """Human seats with at least one open stream RIGHT NOW. Spectators resolve to
        "" and never count; a snapshot, not a history of the window."""
        return {seat for token in self._subscribers.values()
                if (seat := self.seat_of_viewer(token))}

    def seat_present(self, seat: str) -> bool:
        return seat in self.connected_seats

    @property
    def humans_present(self) -> bool:
        return bool(self.connected_seats)

    # -- the streams' lifecycle: open, deliver, close; _maybe_idle is where the two meet ---

    def subscribe(self, token: str = "") -> asyncio.Queue:
        """Open a stream: make its queue and file it with the connection's seat token,
        "" for a spectator. A human seat connecting is the presence signal that lifts
        a grace, un-parks the table, or wakes a solo game suspended for its player. The
        bar showing, if any, goes into the queue first, so a player coming back to a
        suspended game sees it before the game moves on."""
        q: asyncio.Queue = asyncio.Queue()
        self._subscribers[q] = token
        frame = self._tracker.current_frame
        if frame is not None:  # a bar is showing: the late joiner gets it before anything else
            q.put_nowait(("pacing", frame))
        seat = self.seat_of_viewer(token)
        if seat:
            if self._hears_the_pack(token):  # whom the pack waits for, nobody included
                frame = self._pack_turn()
                if frame.player != seat:
                    q.put_nowait(("pack_turn", frame))
            self.clocks.on_seat_returned(seat)
            self._player_returned.set()
        return q

    def _deliver(self, event: ev.DurableEvent) -> None:
        self._tracker.on_event(event)
        for q in self._subscribers:
            q.put_nowait(("game", event))

    def publish_pacing(self, snapshot: ev.PhaseProgress) -> None:
        for q in self._subscribers:
            q.put_nowait(("pacing", snapshot))

    def publish_deadline(self, seat: str) -> None:
        """Tell a seat's own streams the deadline now in force for its open turn, or that
        there is none. The turn request event keeps the deadline it was asked with; the
        clock moves afterwards, and this is how the page learns the current value. Only the
        seat's own streams get it: at night, owing a turn names a private actor."""
        frame = ev.TurnDeadline(player=seat, deadline=self.turn_deadlines.get(seat))
        for q, token in self._subscribers.items():
            if self.seat_of_viewer(token) == seat:
                q.put_nowait(("deadline", frame))
        self._publish_pack_turn(seat)

    def _pack_turn(self) -> ev.PackTurn:
        """The human wolf the pack waits for now: at most one, since the talk and the kill go
        one wolf at a time. The skills after the kill are taken side by side, so nobody waits
        on those."""
        for seat, request in self.pending_requests.items():
            kind = PACK_TURN_KINDS.get(request.phase)
            if kind is not None:
                return ev.PackTurn(player=seat, action_kind=kind,
                                   deadline=self.turn_deadlines.get(seat))
        return ev.PackTurn(player=None)

    def _hears_the_pack(self, token: str) -> bool:
        """The same rule as a wolves-only event's (``entitled``)."""
        return self.translator.roles.get(self.seat_of_viewer(token)) in ev.PACK_ROLES

    def _publish_pack_turn(self, seat: str) -> None:
        """Tell the other wolves' streams whom the pack waits for, after a wolf's question was
        asked, answered, or had its clock moved. Nothing goes out for any other seat."""
        if self.translator.roles.get(seat) not in ev.PACK_ROLES:
            return
        frame = self._pack_turn()
        for q, token in self._subscribers.items():
            if self._hears_the_pack(token) and self.seat_of_viewer(token) != frame.player:
                q.put_nowait(("pack_turn", frame))

    def unsubscribe(self, q: asyncio.Queue) -> None:
        """A stream closed. If that was the seat's last stream mid-question, its clock
        drops to the absence grace — the tab may be retrying, or may be gone."""
        seat = self.seat_of_viewer(self._subscribers.pop(q, ""))
        if seat and not self.seat_present(seat):
            self.clocks.on_seat_left(seat)
        self._maybe_idle()

    @property
    def watched(self) -> bool:
        """Whether any stream, seat or spectator, is open on this game right now."""
        return bool(self._subscribers)

    def _maybe_idle(self) -> None:
        """Fire on_idle exactly once: the first moment the game is ended and unwatched."""
        if self.ended and not self.watched and self.on_idle is not None:
            hook, self.on_idle = self.on_idle, None
            hook()

    # -- seat identity (the token minted at /join or the solo /games door) -----------------

    def seat_for_token(self, token: str) -> str | None:
        """Resolve a seat token to its proven engine seat.

        None = unknown token (the routes 403). "" = valid token but INITIALIZE_GAME
        hasn't dealt seats yet — a real window: viewers connect to /events the moment
        /start returns, so SSE re-resolves per entitlement check rather than freezing
        the connect-time answer (the same lesson as the roles rebind)."""
        try:
            i = self._seat_tokens.index(token)
        except ValueError:
            return None
        return self.human_players[i] if i < len(self.human_players) else ""

    def seat_of_viewer(self, token: str) -> str:
        """The seat behind one connection: its token's seat, or "" when there is no token
        (a spectator), the token is unknown, or the seats are not dealt yet."""
        return (self.seat_for_token(token) or "") if token else ""

    def owns(self, token: str) -> bool:
        """Whether this token belongs to one of the game's human seats. The same
        question GameLobby.owns answers, so status and rejoin serve both stages alike."""
        return token in self._seat_tokens

    # -- census exposure (GET /games/{id}) -------------------------------------------------

    @property
    def public_alive_counts(self) -> dict[str, int]:
        started = next((e for e in self.log if e.type == "game_started"), None)
        if started is None:
            return {}
        dead = [d for n in self.log if n.type == "night_result" for d in n.deaths if d.role]
        dead += [e for e in self.log if e.type == "lynch_result" and e.role]
        return alive_role_counts(started.cast_role_counts, dead)
