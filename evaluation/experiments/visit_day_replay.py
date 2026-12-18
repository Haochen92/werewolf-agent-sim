"""Replay day 2 of game 2b29bfe8 from its start, many times, on the code as it is checked out.

Question (owner, 2026-12-06): on that night the Sentinel watched the Trailseer while the Trailseer
followed the Sentinel. Both results were true, and the original day spent about 12 of its 28 lines
on whether they contradict each other. How often does that dispute develop when the day is played
again from the same night results?

The October replay (``visit_wording_cases.py``) regenerated single turns inside the recorded
discussion, so the Sentinel's denial was already in every prompt. This runner starts before any
line of the day is spoken: it reads the exact input the game handed its day graph (the day
subgraph's first checkpoint, read-only from the server's Postgres) and runs the real day graph on
it to the end of the vote. Every seat is played by a model, the original human seat (player_2)
included.

Each replay writes one JSON file (the day's lines, votes and token counts). Judging is done
afterwards, on those files.

  poetry run python evaluation/experiments/visit_day_replay.py --n 1 --out <dir>          # one day, to price it
  poetry run python evaluation/experiments/visit_day_replay.py --n 10 --workers 3 --out <dir>

Record: evidence/gameplay/data/visit_wording_ab/README.md.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

GAME_ID = "2b29bfe8-714d-4aa8-a4c2-f92b08d02aa5"
DAY = 2
MODEL = "deepseek/deepseek-flash"
"""The model the original game ran on (DeepSeek V4.1 Flash)."""

ORIGINAL_CAST = ["threeEyes", "automaton", "lionCub", "cyclops", "kitsune",
                 "onion", "dragon", "whale", "badger", "polarBear"]
"""The puppet at each seat in the original game, player_1 first (the replay's ``cast``). A seat
speaks in its puppet's voice, so the replay keeps the same puppets."""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--n", type=int, default=1, help="how many times to replay the day")
    parser.add_argument("--start", type=int, default=0, help="number of the first replay (to add to a folder)")
    parser.add_argument("--workers", type=int, default=1, help="replays run at the same time")
    parser.add_argument("--out", type=Path, required=True, help="folder for the replay files")
    parser.add_argument("--model", default=MODEL)
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    day_input = load_day_input(GAME_ID, DAY)
    numbers = range(args.start, args.start + args.n)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        costs = list(pool.map(lambda number: replay_day(day_input, number, args.model, args.out), numbers))
    known = [cost for cost in costs if cost is not None]
    print(f"{len(costs)} replays, total cost ${sum(known):.4f}")


def load_day_input(game_id: str, day: int) -> dict:
    """Read the input the original game gave its day graph for ``day``.

    The parent graph runs the day as a subgraph, and LangGraph saves the subgraph's input as its
    first checkpoint (under the ``__start__`` channel). That input is the day's start state: the
    roles, who is alive, every seat's night records and notes, and no line of the day yet.

    Args:
        game_id: The recorded game.
        day: The game day to load.

    Returns:
        The day graph's input, with the game's own objects (not JSON), ready to run again.
    """
    import psycopg
    from dotenv import dotenv_values
    from langgraph.checkpoint.postgres import PostgresSaver
    from psycopg.rows import dict_row

    from Agents.memory.checkpointer import durable_serde

    dsn = dotenv_values(".env")["WW_POSTGRES_DSN"]
    with psycopg.connect(dsn, autocommit=True, row_factory=dict_row,
                         options="-c default_transaction_read_only=on") as conn:
        saver = PostgresSaver(conn, serde=durable_serde())
        namespaces = [row["checkpoint_ns"] for row in conn.execute(
            "select distinct checkpoint_ns from checkpoints where thread_id=%s "
            "and checkpoint_ns like 'DAY_PHASE:%%'", (game_id,)).fetchall()]
        for namespace in namespaces:
            checkpoints = saver.list({"configurable": {"thread_id": game_id, "checkpoint_ns": namespace}})
            for saved in checkpoints:
                day_input = saved.checkpoint["channel_values"].get("__start__")
                if day_input and day_input["current_day"] == day:
                    return day_input
    sys.exit(f"no saved start of day {day} for game {game_id}")


def replay_day(day_input: dict, number: int, model: str, out_dir: Path) -> float | None:
    """Play the day once from its start and write the result to ``out_dir``.

    Args:
        day_input: The day's start state from ``load_day_input``.
        number: This replay's number; names the output file.
        model: The model every seat plays on.
        out_dir: Folder the replay's JSON file is written to.

    Returns:
        The replay's cost in USD, or None when a model in it has no price.
    """
    from langgraph.cache.memory import InMemoryCache

    from Agents.config.langgraph import (
        build_runnable_config,
        child_runnable_config,
        discussion_recursion_limit,
        game_config_from_runnable,
    )
    from Agents.graphs.day import build_day_graph
    from Agents.llm_factory.game_models import GameModels
    from Agents.memory import store
    from Agents.tracing import Metrics
    from server.game.model_catalog import game_model
    from server.game.run_config import game_run_config
    from server.game.usage import UsageMeter, game_cost

    # The start state, with no human seat: player_2's turns go to the model like any other seat's.
    state = dict(day_input)
    state["human_players"] = []
    state["day_votes"] = []
    state["game_id"] = GAME_ID

    # The settings of a hosted game with memory off, as the original was.
    usage_meter = UsageMeter()
    run = game_run_config(memory=False, human_player=0, game_id=GAME_ID)
    config = build_runnable_config(run, callbacks=[usage_meter])
    survivors = len(state["surviving_wolves"]) + len(state["surviving_villagers"])
    day_config = child_runnable_config(
        config, recursion_limit=discussion_recursion_limit(game_config_from_runnable(config), survivors))

    catalog_row = game_model(model)
    context = {
        "metrics": Metrics(),
        "seat_puppets": {f"player_{seat}": puppet for seat, puppet in enumerate(ORIGINAL_CAST, start=1)},
        "models": GameModels(model=model, rescue_model=catalog_row.rescue_model if catalog_row else None),
    }

    # A graph of its own per replay: the day graph caches a round's turns by their input, and two
    # replays start from the same input, so a shared cache would hand the second replay the
    # first one's opening lines.
    day_graph = build_day_graph().compile(store=store, cache=InMemoryCache())
    started = datetime.now(timezone.utc)
    result = day_graph.invoke(state, config=day_config, context=context)

    usage = usage_meter.snapshot()
    cost = game_cost(usage)
    record = {
        "game_id": GAME_ID,
        "day": DAY,
        "replay": number,
        "model": model,
        "git_commit": _git_commit(),
        "started_at": started.isoformat(),
        "roles": {seat: _plain(role) for seat, role in state["roles"].items()},
        "night_records": [_plain(action) for action in state["night_actions"]],
        "lines": [_plain(line) for line in result["day_channel"] if line.day == DAY],
        "votes": [_plain(vote) for vote in result.get("day_votes", [])],
        "usage": usage,
        "cost_usd": cost,
    }
    path = out_dir / f"replay_{number:02d}.json"
    path.write_text(json.dumps(record, indent=1, ensure_ascii=False))
    spoken = sum(1 for line in record["lines"] if line["message"])
    print(f"replay {number}: {spoken} lines, {len(record['votes'])} votes, cost {cost} -> {path}", flush=True)
    return cost


def _plain(value):
    """A game object as JSON-ready data."""
    return value.model_dump(mode="json") if hasattr(value, "model_dump") else value


def _git_commit() -> str:
    """The checked-out commit, with "+dirty" when the working tree has changes."""
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                           capture_output=True, text=True).stdout.strip()
    return commit + ("+dirty" if dirty else "")


if __name__ == "__main__":
    main()
