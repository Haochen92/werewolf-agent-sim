"""The real server, started on its own for the multiplayer browser test, with scripted models.

    poetry run python -m tests.factories.multiplayer_server

`frontend/playwright.multiplayer.config.ts` runs this, and stops it, around
`frontend/e2e/multiplayer/full-game.spec.ts`.

What is real: the whole FastAPI application (`create_app`, its startup and shutdown, every
route and the event stream), the game graph, the seat clocks, and a Postgres database made for
the run in a container, with the server's own migrations.

What is replaced, and so not tested:

- the models: every seat's agent is the scripted model, whom a person's line accuses is read
  from its words, and building a real model is refused;
- the clocks' two limits, shortened so that a turn that runs out does not take two minutes;
- the room's id, which decides the deal: `GAME_ID` gives the first two people to board the two
  wolves and the third the healer. A room has a random id otherwise. So a server plays one room
  of this test, and the next run starts a new server.

`GET /test/problems` lists what the server logged at ERROR, and every request for a real model:
the test expects an empty list.
"""

from __future__ import annotations

import logging
import os
import random
import re
import signal
import sys

import tests.conftest  # noqa: F401  the suite's environment: no tracing, no paid extraction, seed models

PORT = 3122
PAGE_ORIGIN = "http://localhost:3121"
GAME_ID = "ten-humans-2940"
THINKING_SECONDS = 45.0
ABSENCE_SECONDS = 10.0

# Set before the server is imported: its settings are read once, and a real value in `.env`
# (the live database, the crash reports) must lose to these.
os.environ.update(WW_POSTGRES_DSN="", SENTRY_DSN="", CORS_ALLOWED_ORIGINS=PAGE_ORIGIN,
                  SEAT_COOKIE_SECURE="false", SEAT_COOKIE_PATH_PREFIX="",
                  WW_MEMORY_ENABLED="false", HOUSE_FUNDED_ENABLED="true",
                  # made-up keys: some clients want one at import, and no real one is in reach here
                  **dict.fromkeys(("OPENROUTER_API_KEY", "OPENAI_API_KEY", "CLAUDE_API_KEY",
                                   "GOOGLE_API_KEY", "DEEPSEEK_API_KEY"), "made-up"))

import pytest  # noqa: E402
import uvicorn  # noqa: E402
from langchain_core.runnables import RunnableLambda  # noqa: E402

from Agents.schemas.game_events import AddressedTarget  # noqa: E402
from Agents.schemas.output import AddressingExtraction  # noqa: E402
from server.app import create_app  # noqa: E402
from server.config import server_settings  # noqa: E402
from server.game import seat_clocks  # noqa: E402
from server.game.live_game_registry import LiveGameRegistry  # noqa: E402
from server.game.lobby import GameLobby  # noqa: E402
from tests.factories.scripted_model import (  # noqa: E402
    ScriptedModels,
    refuse_model_clients,
    script_helper_calls,
)
from tests.factories.served_game import give_models  # noqa: E402
from tests.fixtures.database import migrate_server_tables, run_postgres  # noqa: E402


def main() -> None:
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # so that the container is stopped too
    with run_postgres() as container, pytest.MonkeyPatch.context() as patch:
        dsn = container.get_connection_url(driver=None)
        migrate_server_tables(dsn)
        patch.setattr(server_settings, "WW_POSTGRES_DSN", dsn)
        patch.setattr(seat_clocks, "AFK_TIMEOUT_SECONDS", THINKING_SECONDS)
        patch.setattr(seat_clocks, "ABSENCE_GRACE_SECONDS", ABSENCE_SECONDS)
        _script_models(patch)
        _fix_the_deal(patch)
        uvicorn.run(_app(), host="127.0.0.1", port=PORT, log_level="warning",
                    timeout_graceful_shutdown=3)


class _AddressingModel:
    """Stands in for the model that reads whom a person's line is addressed to. A line that says
    "I accuse player_7." accuses player_7, who then owes an answer; any other addresses nobody.
    So the test decides who is asked on their own, and who gets a last word before the vote."""

    def with_structured_output(self, schema, **kwargs):
        def read(prompt) -> AddressingExtraction:
            line = prompt.to_string().rsplit("New message from", 1)[-1]
            return AddressingExtraction(addressed_targets=[
                AddressedTarget(target=seat, addressed_form="question", stance="accusation")
                for seat in re.findall(r"I accuse (player_\d+)", line)])

        return RunnableLambda(read)


class _HumanTableModels(ScriptedModels):
    """`ScriptedModels` for a table of people, whose lines are read by one more model."""

    def extractor(self):
        return _AddressingModel()


def _script_models(patch: pytest.MonkeyPatch) -> None:
    """Give every room's game the scripted models the moment it starts."""
    script_helper_calls(patch)
    refuse_model_clients(patch)
    start = LiveGameRegistry.start

    async def start_scripted(self, game_id, host_key):
        session = await start(self, game_id, host_key)
        give_models(session, _HumanTableModels(random.Random(1)))
        return session

    patch.setattr(LiveGameRegistry, "start", start_scripted)


def _fix_the_deal(patch: pytest.MonkeyPatch) -> None:
    build = GameLobby.__init__

    def with_known_id(self, **kwargs):
        build(self, **kwargs)
        self.game_id = GAME_ID

    patch.setattr(GameLobby, "__init__", with_known_id)


class _Problems(logging.Handler):
    """Keeps the log lines the test must not find."""

    def __init__(self) -> None:
        super().__init__(logging.DEBUG)
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        line = record.getMessage()
        # the engine catches a failed model call and plays on, so the refusal is looked for here
        if record.levelno >= logging.ERROR or "asked for a real model" in line:
            self.lines.append(f"{record.name}: {line}")


def _app():
    app = create_app()
    problems = _Problems()
    logging.getLogger().addHandler(problems)
    app.add_api_route("/test/problems", lambda: problems.lines)
    return app


if __name__ == "__main__":
    main()
