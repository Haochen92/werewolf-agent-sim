"""The turn system — who gets the turn, and how it executes.

The graph nodes in Agents/nodes/ are pure wiring; they delegate every agent turn
here. Two halves, connected only by data (`firing_reason` rides the Send):

WHO (policy — day discussion only; votes and night actions are fan-out, so there
is nothing to schedule):
  scheduler.py — speaker selection: reactive obligations, the proactive sweep,
                 termination. Pure functions, no LLM.

HOW (the execution pipeline: enrich → decide → record — all actions, day + night):
  pipeline.py      — run_memory_informed_action / _night_action: the pipeline
  resolve.py       — resolve_decision: decision → typed legal turn (SHARED by agent + human seats)
  agent_player.py  — run_agent: an agent's LLM turn (constrain → generate → resolve_decision)
  human_turn.py    — the human seat: interrupt() for a human's action, shaped like an LLM decision
  action_space.py  — legal-move enforcement (valid targets + dynamic target enum)
  echo_gate.py     — the echo gate: holds a sweep turn's line that adds nothing to the day (judge call + prompt)
  round_filter.py  — the opening filter: one judge call on the collected opening round
  addressing_agent.py — post-hoc addressed-target tagging for a human turn (feeds the scheduler)
  adoption.py      — record: strategy-adoption store write-back (memory impact)
  eval.py          — record: EvalCase private-context snapshot + leak-test capture
                     (prompt_log / reads_log) + reads-completeness monitor
"""

from Agents.turn.pipeline import (  # noqa: F401
    run_memory_informed_action,
    run_memory_informed_night_action,
)
from Agents.turn.agent_player import run_agent  # noqa: F401
from Agents.turn.human_turn import run_human_decision  # noqa: F401
from Agents.turn.eval import TURN_CAPTURE, TurnCapture, prompt_log, reads_log  # noqa: F401
from Agents.turn.addressing_agent import (  # noqa: F401
    ADDRESSING_EXTRACTOR_PROMPT,
    extract_addressed_targets,
)
from Agents.turn.scheduler import (  # noqa: F401
    build_reactive_queue,
    select_next_speaker,
)
