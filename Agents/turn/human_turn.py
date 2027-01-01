"""The human seat — a human's substitute for an LLM decision, via LangGraph ``interrupt()``.

``run_human_decision`` is the entry point (the counterpart of ``run_agent``): the pipeline branches
here when ``payload["human_player"]`` is set. Instead of prompting an LLM, we pause the graph,
surface a ``HumanTurnRequest`` to the driver, and resume with the human's ``HumanTurnResponse``. The
response is then shaped into an object **indistinguishable from an LLM decision** to the downstream
consumers (``extract_agent_reasoning`` / ``resolve_decision``), so the human takes the exact same
resolve path — no retry, no random fallback, no LLM prompt.

A human types free text, so ``addressed_targets`` (which drive the reactive scheduler) are tagged
after the fact: the extractor classifies the message, and the human's own reactive debts are
discharged deterministically from ``firing_reason.owes``. This module is generation-only — the
resolution/validation of what it returns stays in resolve.py.
"""

from types import SimpleNamespace
from typing import Any

from langgraph.config import get_stream_writer
from langgraph.types import interrupt

from Agents.llm_factory import GameModels
from Agents.prompts.prompt_inputs import build_agent_prompt_input
from Agents.schemas.game_events import AddressedTarget
from Agents.schemas.human_player import HumanTurnRequest, HumanTurnResponse
from Agents.schemas.turn import ResolvedTurn
from Agents.schemas.roles import ROLE_SPECS, role_for_field
from Agents.turn.action_space import KILL_TARGET, target_field_of, valid_targets_for_action
from Agents.turn.addressing_agent import extract_addressed_targets
from Agents.turn.resolve import RETRY, extract_agent_reasoning, resolve_decision


def announce_human_turn(player_id: str, role: str, phase: str, day: int,
                        valid_targets: list[str], *, day_round: str | None = None,
                        bodies: list[str] = ()) -> None:
    """Tell the server a human's turn is coming, before the step it sits in has ended.

    A vote or a night action runs in one parallel step with the agents' siblings, and when that
    step sits inside a subgraph (the day's, the pack's skills) LangGraph surfaces the
    ``interrupt()`` at the root only when the whole step is done, so the human's prompt used to
    arrive after the agents had acted. Written from the routing edge that fans the step out, this
    reaches the server at once; the server opens the prompt and holds the answer until the
    interrupt arrives, which stays the point where the answer is taken (the checkpoint, recovery
    and the CLI driver know nothing of this). A resume does not run the routing edge again, since
    it belongs to the step before the pause; the server still drops a repeat by (player, day,
    phase), in case that step itself runs again after a crash. ``day_round`` names the round of a
    discussion turn (a round's turns are the announced ones), so the browser can label the ask.
    ``bodies`` are the dead players a necromancer may act through tonight, checked like the
    targets. A no-op outside a graph run (tests)."""
    try:
        get_stream_writer()({"event": "human_turn_opened", "player": player_id, "role": role,
                             "phase": phase, "day": day, "valid_targets": list(valid_targets),
                             "day_round": day_round, "bodies": list(bodies)})
    except RuntimeError:  # direct call outside a graph run
        pass


def run_human_decision(payload: dict[str, Any], output_key: str, *,
                       models: GameModels | None = None) -> ResolvedTurn | None:
    """The human seat's whole turn — the counterpart of ``run_agent``, taking the SAME
    ``resolve_decision`` path but none of the agent scaffolding. The pipeline routes here BEFORE the
    span / memory retrieval / adoption / EvalCase, so a human turn pays for none of them (they'd feed
    a prompt/eval the human never participates in).

    ``_human_player_action`` pauses for input (interrupt) and returns an object shaped like an LLM
    decision; ``resolve_decision`` turns it into the same legal resolved turn. No retry, no random
    fallback — an invalid resumed action means the driver breached its contract, so raise rather than
    degrade. Returns None when the human DELEGATED the turn (the server's AFK default): the caller
    falls through to the agent path, which plays the seat with the full retry/rescue ladder.
    ``models`` is the game's (the tagger of the human's line runs on it); None takes the accessors'.
    """
    valid_targets = valid_targets_for_action(payload, output_key)
    result = _human_player_action(payload, output_key, valid_targets, models=models)
    if result is None:
        # Delegate (the AFK default): None tells the pipeline to fall through to the
        # agent path, inheriting its retry/rescue/technical-pass ladder and billing.
        return None
    reasoning = extract_agent_reasoning(result)
    outcome = resolve_decision(result, reasoning, output_key, payload, valid_targets, models=models)
    if outcome is RETRY:
        raise HumanTurnContractError(f"invalid resumed human action for {output_key}")
    return outcome


# The longest line a human may say, in characters: about 85 words, a little over the 40-80 words the
# agents are asked for, so a seat can't feed the table (and every agent's prompt) an essay.
MAX_LINE_CHARS = 500


def validate_human_response(request: HumanTurnRequest, raw_response: Any) -> HumanTurnResponse:
    """Check a human's answer against the question they were asked, and return it typed.
    Pure, no side effects: the server calls it before resuming the engine, and the node
    re-checks defensively.

    What counts as a legal answer depends on the request's phase:
    - ``day_channel`` (discussion): a message, or a pass when the request allows one.
      No target.
    - ``wolf_channel`` (wolf night talk): a message. No pass, no target.
    - every other phase (votes, wolf vote, night actions): a target from the request's
      ``valid_targets``, which already lists the abstain / hold_fire choices. No pass.
    - ``delegate`` alone is legal in every phase: it hands the turn to the seat's agent,
      and the phase rules then apply to what the agent produces.

    Raises HumanTurnContractError with a player-facing message when the answer breaks
    those rules (the server serves it as 422), and pydantic's ValidationError when the
    payload is not even the right shape. A message longer than MAX_LINE_CHARS is refused
    the same way, whatever the phase."""
    response = HumanTurnResponse.model_validate(raw_response)
    if response.message and len(response.message) > MAX_LINE_CHARS:
        raise HumanTurnContractError(
            f"Keep your line under {MAX_LINE_CHARS} characters "
            f"(yours is {len(response.message)})."
        )

    if response.delegate:
        if response.pass_turn or response.message or response.target is not None:
            raise HumanTurnContractError("A delegate response carries no other content.")
        return response

    if request.phase == "day_channel":
        if response.pass_turn:
            if not request.can_pass:
                raise HumanTurnContractError("This turn cannot be passed.")
        elif not (response.message and response.message.strip()):
            raise HumanTurnContractError("Enter a message or choose pass.")
        if response.target is not None:
            raise HumanTurnContractError("A discussion turn cannot include a target.")
    elif request.phase == "wolf_channel":
        if not response.pass_turn and not (response.message and response.message.strip()):
            raise HumanTurnContractError("Enter a message to your pack, or pass.")
        if response.target is not None:
            raise HumanTurnContractError("The chat turn takes no target — the carrier names the kill after.")
    else:
        if response.pass_turn:
            raise HumanTurnContractError(f"{request.phase} cannot be passed.")
        if response.target not in request.valid_targets:
            raise HumanTurnContractError(f"Invalid target: {response.target!r}")
        role = role_for_field(request.phase)
        if role == "necromancer" and response.target != ROLE_SPECS[role].no_action:
            if response.body not in request.bodies:
                raise HumanTurnContractError(f"Choose a body to act through: {response.body!r} is not one.")

    return response


class HumanTurnContractError(ValueError):
    """A resumed human action violated the turn contract for its request. The driver is expected to
    run ``validate_human_response`` BEFORE ``Command(resume=...)`` and surface a UI error, so this
    firing means the driver resumed with an action the request never permitted — a driver bug, not a
    user typo. Raised loudly rather than degraded to a silent no-op."""


# Human-readable ask per phase, shown to the human seat in the interrupt request.
_PHASE_INSTRUCTION = {
    "day_channel": "Your turn in the day discussion — speak, or pass if you have nothing to add.",
    "day_votes": "Cast your vote for who to eliminate today.",
    "wolf_channel": "Wolf night chat — message your pack, or pass (the carrier names the kill after the chat).",
    KILL_TARGET: "You carry the pack's kill tonight — name the target.",
    "healer_target": "Choose a player to protect tonight.",
    "investigator_target": "Choose a player to check tonight, or keep your checks.",
    "sentinel_target": "Choose a player to watch tonight, or keep your watches.",
    "trailseer_target": "Choose a player to follow tonight.",
    "serial_killer_target": "Choose a player to kill tonight.",
    "vigilante_target": "Choose a player to shoot tonight, or hold your fire.",
    "sigil_target": "Choose a player to place a sigil on tonight, or keep your sigils.",
    "block_target": "Choose a player to block tonight.",
    "conceal": "Hide the role of the pack's victim tonight, or keep your uses.",
    "necromancer_target": "Choose a body to act through and a target, or stay put.",
    "speculator_pick": "Pick the side you expect to win, or wait.",
    "bet_target": "Bet on who dies tonight (name a role too for two points), or bet on yourself.",
}


# The ask for a round turn (Phase 2): a discussion turn with a narrower brief.
_ROUND_INSTRUCTION = {
    "opening": "Anything to put on the table before the talk starts? A role claim, something from "
               "last night, or a challenge to a claim. Keep it short, or pass.",
    "proactive": "The floor is open. One point, and what it rests on, or pass.",
    "closing": "The village has its eye on you. Say your piece before the vote.",
}


def _instruction_for(payload: dict[str, Any], output_key: str) -> str:
    """The human-readable ask: the round's own brief for an opening or closing turn, else the
    phase's."""
    if output_key == "day_channel":
        day_round = payload.get("day_round", "discussion")
        if day_round in _ROUND_INSTRUCTION:
            return _ROUND_INSTRUCTION[day_round]
    return _PHASE_INSTRUCTION.get(output_key, "Make your move.")


def _human_player_action(
    payload: dict[str, Any], output_key: str, valid_targets: list[str], *, models: GameModels | None = None
) -> SimpleNamespace | None:
    """The human seat's substitute for ``_generate``: pause the graph, collect the human's action,
    and return it shaped exactly like an LLM decision so the shared ``extract_agent_reasoning`` ->
    ``resolve_decision`` path treats it identically. None = the human delegated the turn.

    The human's free text is tagged for ``addressed_targets`` after the fact so day discussion drives
    the reactive scheduler the same way an agent's self-tagged output would.
    """
    request = _build_human_request(payload, output_key, valid_targets)
    raw_action = interrupt(request.model_dump())
    response = validate_human_response(request, raw_action) # Defensive re-validation: the driver validates before resuming, so a failure here means the
    if response.delegate:
        return None
    addressed = _human_addressed_targets(response, payload, output_key, models=models)
    return _human_result_shaped(response, output_key, addressed)


def _build_human_request(
    payload: dict[str, Any], output_key: str, valid_targets: list[str]
) -> HumanTurnRequest:
    """The interrupt request: the same board the LLM sees (role-filtered upstream), curated to what a
    human needs to decide, plus the legal choices and whether a pass is allowed this turn."""
    ctx = build_agent_prompt_input(payload)
    day_round = None
    if output_key == "day_channel":
        day_round = payload.get("day_round", "discussion")
    return HumanTurnRequest(
        player_id=payload.get("player_id", ""),
        role=payload.get("player_role", ""),
        phase=output_key,
        day=payload.get("current_day", 1),
        day_round=day_round,
        instruction=_instruction_for(payload, output_key),
        valid_targets=valid_targets,
        # A human may decline ANY discussion turn, reactive included — a mention isn't a demand;
        # resolve_decision discharges the reactive obligation on a human pass. A chat round may
        # be passed too.
        can_pass=(output_key in ("day_channel", "wolf_channel")),
        dialogue=ctx["day_channel"],
        day_summaries=ctx["day_summaries"],
        surviving_players=payload.get("surviving_players")
        or (payload.get("surviving_wolves", []) + payload.get("surviving_villagers", [])),
        dead_roster=ctx["dead_roster"],
        alive_roles=ctx["alive_roles"],
        # The agent brief ends "Do not stay silent." — true for agents (their pass wouldn't
        # discharge the obligation) but not for the human seat, whose pass does. Swap the sentence
        # rather than duplicating the brief builder.
        firing_brief=ctx["firing_brief"].replace(
            "Do not stay silent.",
            "You may also pass — declining to answer is itself a visible signal.",
        ),
        wolf_channel=ctx["wolf_channel"],
        pack=ctx["surviving_wolves"],
        night_actions=ctx["night_actions"] if payload.get("night_actions") is not None else "",
        uses_left=payload.get("uses_left"),
        bodies=list(payload.get("bodies", [])),
        previous_strategy=ctx["previous_strategy"],
    )


def _human_result_shaped(
    response: HumanTurnResponse, output_key: str, addressed: list[AddressedTarget]
) -> SimpleNamespace:
    """Shape the human's response into an object indistinguishable from an LLM decision to the
    consumers: they read the action via attributes, so expose exactly those — the target under the
    field name ``resolve_decision`` expects for this ``output_key``. No reads, verdicts, or strategy
    note is set, so the resolved turn has empty effects (a human has none)."""
    result = SimpleNamespace(
        message=response.message,
        pass_turn=response.pass_turn,
        addressed_targets=addressed,
        body=response.body,
        bet_role=response.role_named or "none",
    )
    target_field = target_field_of(output_key)
    if target_field:
        setattr(result, target_field, response.target)
    return result


def _human_addressed_targets(
    response: HumanTurnResponse, payload: dict[str, Any], output_key: str, *, models: GameModels | None = None
) -> list[AddressedTarget]:
    """Whom the human's message addresses — day discussion only (the reactive scheduler runs there).
    The extractor tags the free text; the human's own reactive debts (``firing_reason.owes``) are
    discharged deterministically, so a reactive human who speaks always clears their obligation even
    if the extractor misses it. ``[]`` for a pass, an empty message, or any non-discussion turn."""
    if (
        output_key != "day_channel"
        or response.pass_turn
        or not (response.message and response.message.strip())
    ):
        return []
    extracted = extract_addressed_targets(response.message, payload, payload.get("current_day", 1), models=models)
    firing_reason = payload.get("firing_reason")
    owes = firing_reason.owes if firing_reason is not None and firing_reason.tier == "reactive" else []
    discharge = [
        AddressedTarget(target=creditor, addressed_form="response", stance="neutral")
        for creditor in owes
    ]
    return _dedup_addressed(extracted + discharge)


def _dedup_addressed(targets: list[AddressedTarget]) -> list[AddressedTarget]:
    """Drop exact (target, form) duplicates while preserving order — the extractor and the
    owes-discharge can both name the same creditor with the same form."""
    seen: set[tuple[str, str]] = set()
    deduped = []
    for target in targets:
        key = (target.target, target.addressed_form)
        if key not in seen:
            seen.add(key)
            deduped.append(target)
    return deduped
