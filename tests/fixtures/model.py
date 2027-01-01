"""The scripted model as a fixture: every model call of a game answered offline.

`scripted_model` returns a function. Called with a seed (and, optionally, the seats no scripted
player may choose), it returns a `ScriptedModels` on `random.Random(seed)`: every seat's model is a
`ScriptedModel` on that one generator, and there is no rescue model. The test passes it to the game
in the graph context (`context={"metrics": ..., "models": models}`).

The function also replaces three helper calls a game makes outside the seats' turns, with
`monkeypatch`, so they are undone when the test ends: the day summary (a fixed string), the opening
filter (keeps every line) and the echo check (finds no echo). These stay replacements of whole
functions, not fake models: a scripted model would answer them with random verdicts, which would
hold random lines and change every game the tests play.
"""

from __future__ import annotations

import random

import pytest

from tests.factories.scripted_model import (
    ScriptedModels,
    refuse_model_clients,
    script_helper_calls,
)


@pytest.fixture
def scripted_model(monkeypatch):
    def install(seed: int, spare: frozenset[str] = frozenset()) -> ScriptedModels:
        script_helper_calls(monkeypatch)
        return ScriptedModels(random.Random(seed), spare)

    return install


@pytest.fixture
def refuse_real_models(monkeypatch):
    """Make every way of building a real chat model raise `RealModelRequested`, for the length
    of the test. A test that passes its models in through the graph context should never build
    a client; if a code path it did not expect does (a session rebuilt without the
    test's models, say), this turns what would be a paid call into a failure."""
    refuse_model_clients(monkeypatch)
