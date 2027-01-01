"""Which finished turns run again when a paused step resumes? No model, no database.

One parallel step holds an AI turn that finishes and a human turn that pauses. The step is placed
in three ways: in the main graph, in a subgraph added to the main graph as a node, and in a
subgraph called from a wrapper node. The script counts how often each function runs across one
pause and one resume. It also checks two related claims.

Run on the installed LangGraph:       python evidence/gameplay/orchestration/resume_rerun_check.py
Run on another release, without installing it in the project:
    uv run --no-project --python 3.11 --with langgraph==1.2.16 python <this file>

Results are in report.md, "Human seats".
"""

from collections import Counter
from importlib.metadata import version
from operator import add
from typing import Annotated, TypedDict

from langgraph.cache.memory import InMemoryCache
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import CachePolicy, Command, Send, interrupt


class State(TypedDict):
    log: Annotated[list, add]


CONFIG = {"configurable": {"thread_id": "one-game"}}


def parallel_step(runs: Counter, *, cache_human: bool = False) -> StateGraph:
    """An earlier node, then a router that sends one AI turn and one human turn in parallel."""

    def earlier(state):
        runs["earlier node"] += 1
        return {}

    def router(state):
        runs["router"] += 1
        return [Send("ai", {}), Send("human", {})]

    def ai(payload):
        runs["AI turn"] += 1
        return {"log": ["ai"]}

    def human(payload):
        runs["human turn"] += 1
        return {"log": [interrupt("your vote?")]}

    graph = StateGraph(State)
    graph.add_node("earlier", earlier)
    graph.add_node("ai", ai)
    policy = CachePolicy(key_func=lambda payload: "human") if cache_human else None
    graph.add_node("human", human, cache_policy=policy)
    graph.add_edge(START, "earlier")
    graph.add_conditional_edges("earlier", router, ["ai", "human"])
    graph.add_edge("ai", END)
    graph.add_edge("human", END)
    return graph


def build(placement: str, runs: Counter, *, cache_human: bool = False):
    step = parallel_step(runs, cache_human=cache_human)
    cache = InMemoryCache() if cache_human else None
    if placement == "main graph":
        return step.compile(checkpointer=InMemorySaver(), cache=cache)

    subgraph = step.compile(cache=cache)

    def wrapper(state):
        runs["wrapper"] += 1
        return {"log": subgraph.invoke({"log": []})["log"]}

    def solo(state):
        runs["solo turn in the main graph"] += 1
        return {"log": ["solo"]}

    parent = StateGraph(State)
    parent.add_node("phase", subgraph if placement == "subgraph as a node" else wrapper)
    parent.add_node("solo", solo)
    for name in ("phase", "solo"):
        parent.add_edge(START, name)
        parent.add_edge(name, END)
    return parent.compile(checkpointer=InMemorySaver())


def pause_and_resume(app) -> None:
    app.invoke({"log": []}, CONFIG)
    app.invoke(Command(resume="player_3"), CONFIG)


if __name__ == "__main__":
    print("langgraph", version("langgraph"))
    for placement in ("main graph", "subgraph as a node", "subgraph from a wrapper"):
        runs = Counter()
        pause_and_resume(build(placement, runs))
        print(f"  {placement:24}", dict(runs))
    try:
        pause_and_resume(build("main graph", Counter(), cache_human=True))
        print("  cache on a node that pauses: resumed")
    except Exception as error:
        print("  cache on a node that pauses:", type(error).__name__)
