"""Game-event / transcript value objects shared across graph state and prompts.

These are internal records — formatted into prompts as text and stored in graph state — NOT
structured-output schemas, with ONE exception: AddressedTarget is embedded in DayDiscussOutput
and is therefore part of the model-visible structured-output contract. Do not add a class
docstring or edit AddressedTarget's fields/descriptions without a prompt-freeze review (its
field descriptions are sent to the model; the others here are not).

Convention: the internal classes carry attribute docstrings (IDE hover only — never reach a
model). AddressedTarget keeps Field(description=...) because those strings ARE sent to the model.
"""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from Agents.schemas.night import AttackerType


# Model-visible: embedded in DayDiscussOutput -> its field descriptions are part of the frozen
# structured-output contract. Frozen; do not edit without a prompt-freeze review.
class AddressedTarget(BaseModel):
    target: str = Field(
        description="Player ID or name."
    )

    addressed_form: Literal["question", "response", "mention"] = Field(
        description="question=directly asks the target something that expects their reply; response=replies to the target; mention=talks about the target in the third person."
    )

    stance: Literal["accusation", "defense", "agreement", "neutral"] = Field(
        description="accusation=suspects/blames the target of being evil or lying; defense=supports/protects; agreement=agrees; neutral=no clear stance (passing commentary, e.g. noting someone has been quiet, is neutral, not accusation)."
    )


# The rounds of a day (Phase 2): the opening (every living player at once), the scheduler's
# reactive discussion chains, the scheduler's sweep over the players who have not spoken (one at
# a time, the echo gate holding repeats) and the closing defence of the most accused.
DayRound = Literal["opening", "discussion", "proactive", "closing"]


class FiringReason(BaseModel):
    """Why the scheduler fired a turn — observability only; rides the Send and is stamped onto
    the resulting DayChannel, but hidden from agents."""

    tier: Literal["reactive", "proactive"]
    """reactive = the turn answers an open obligation; proactive = the scheduler's sweep gave the
    floor to a player who had not spoken."""
    owes: list[str] = Field(default_factory=list)
    """Creditors the speaker owes a response to (reactive only). Empty for proactive."""
    sweep: int = 0
    """For a proactive turn, which sweep of the day it belongs to: 1 = the first pass over the
    players silent since the day began, 2 = the second pass over those silent since the first
    sweep began. 0 on a reactive turn. The scheduler is stateless and reads the day's sweep
    structure back from these marks (Agents/turn/scheduler.py)."""


class DiscussionPassReason(str, Enum):
    """Why a discussion turn produced a hidden pass marker instead of speech."""

    VOLUNTARY = "voluntary"
    NOVELTY_GATED = "novelty_gated"
    """A proactive turn held back because an earlier line of the day made the same point (the echo
    gate, Agents/turn/echo_gate.py). The held text is kept in gated_candidate and shown to its
    author only; its accusation tags stay on the marker for records but count for nothing (the
    closing counts spoken lines only, ruling 2026-10-07)."""
    GENERATION_FAILED = "generation_failed"
    ROUND_ECHO = "round_echo"
    """Records only. A line of the parallel proactive round held back because another line of the
    same round made the same point (Phase 2 step 4b, 2026-10-07; the round went sequential the
    same day, step 4c, and the engine no longer produces this reason)."""
    OPENING_FILTERED = "opening_filtered"
    """An opening line held back because it was not one of the kinds an opening may hold (a role
    claim, the speaker's own night action or result, a challenge to an earlier claim), or it
    repeated an earlier opening that was not a claim (Phase 2's opening filter). Held text in
    gated_candidate, shown to its author only."""


class SpokenNightAction(BaseModel):
    """One night action a speaker claimed in its own message, from the discussion output's
    claimed_night_actions field (slice 9a): what was claimed, true or not. The fields and words are
    the day summariser's (output.ClaimedNightAction), so the claim ledger reads both alike."""

    night: int
    """The night as the speaker filled it; 0 = not said. The ledger reads a night that had not
    happened by the day it was said as not said."""
    action: str
    """investigate / protect / shoot / kill / watch / follow / sigil / block / conceal / bet / pick,
    visit (went to the target, action not said), or no_action for a denial."""
    target: str
    """The player the action was on; for no_action, the one not visited, or ""."""
    result: str
    """A result word of output.NIGHT_RESULT_WORDS (never a role); "not_said" when unstated."""
    seen: list[str] = Field(default_factory=list)
    """A watch or follow: the players the speaker says they saw."""


class DayChannel(BaseModel):
    """One entry in the public day-discussion transcript (a spoken message or a pass marker)."""

    day: int
    """1-based game day this entry belongs to."""
    seq: int
    """Order within the day (monotonic; pass markers included)."""
    player: str
    """Speaker player_id, or "game_master" for narration."""
    message: str
    """The spoken text (empty for a pass marker)."""
    addressed_targets: list[AddressedTarget] = Field(default_factory=list)
    """Structured who-this-addresses tags parsed from the speech (empty for narration/passes)."""
    claim: str = "none"
    """The role the speaker claims in this message, from the output's claim field (an enum of the
    dealt roles), or "none". Public, like the words. The claim ledger takes its role lines from
    here; the summariser's transcription of the role is the cross-check (role_sheet.md, formal
    claims). "none" on passes, narration, a human's line and entries from before the field."""
    claimed_night_actions: list[SpokenNightAction] = Field(default_factory=list)
    """The night actions the speaker claims in this message, from the output's field of that name
    (slice 9a), each target and sighting named in the message; public, like the words. The claim
    ledger takes them for the speaker's day, ahead of the summariser's transcription. Empty on
    passes, narration, a human's line and entries from before the field."""
    day_round: DayRound = "discussion"
    """Which round of the day the entry belongs to: "opening" (every living player at once, before
    the discussion), "discussion" (the scheduler's reactive turns), "proactive" (a sweep turn: the
    scheduler gave the floor to a player who had not spoken) or "closing" (the accused's last
    word). Phase 2; entries from before it carry the default."""
    passed: bool = False
    """True = hidden pass marker (voluntary, held by the echo gate or the opening filter, or
    generation failure)."""
    pass_reason: DiscussionPassReason | None = None
    """Observer classification for a pass. None on speech and legacy pass records."""
    firing_reason: FiringReason | None = None
    """Scheduler trace for why this turn fired; observability only, hidden from agents. None for
    non-scheduler (e.g. legacy/human) messages."""
    gated: bool = False
    """On a pass marker: True = the echo gate or the opening filter HELD a line the agent wrote;
    False = the agent VOLUNTARILY declined (pass_turn). Lets a gate-selectivity audit tell the two apart (they
    were previously one indistinguishable passed=True marker). Observability only; never on a real
    utterance."""
    gated_candidate: str = ""
    """The held-back text of a gated or filtered pass marker; shown to its author only. ⚠️ LEAK
    BOUNDARY: this text was removed from the discussion ON PURPOSE — it must NEVER be formatted into
    any other player's prompt. Persisted-but-hidden like firing_reason: the day-channel formatters
    drop passed markers, so it is guarded there; tests/leak_test.check_held_lines_reach_only_their_author
    is the standing guard. Observability only (a future gate audit reads it), never model-visible."""
    opening_kind: str = ""
    """The opening filter's label for an opening line (claim / night_action / challenge / repeat /
    other); observer only, "" on every other entry."""


class RoundCandidate(BaseModel):
    """One round turn's line, held until the round is collected (Phase 2).

    The opening and closing rounds send every player's turn at once, and parallel turns cannot
    write day_channel themselves: each would count the same seq from the transcript it was
    given. So a round turn returns its entry here, and collect_round orders the round's
    candidates, numbers them, and writes them into day_channel in one step."""

    day: int
    """The day the round belongs to."""
    day_round: DayRound
    """"opening" or "closing" (a discussion or sweep turn writes day_channel directly). Each runs
    once a day, so (day, day_round) names a round."""
    entry: DayChannel
    """The turn's line or pass marker, with the seq it counted itself (overwritten on collection)."""
    strategy: str = ""
    """The turn's strategy note: written on collection unless the round's filter held the line, so a
    seat never keeps a note about a line nobody heard."""


class DaySummary(BaseModel):
    """One block carried into later days: either the summariser's account of a day's discussion,
    or a game-master announcement (a night's outcome, a vote result) filed alongside it."""

    day: int
    """The day summarized."""
    summary: str
    """Serialized day-summary text."""
    source: Literal["discussion", "game_master"] = "discussion"
    """Who wrote it: "game_master" = an exact engine announcement; "discussion" = the summariser's
    account of what players said. Prompts render the two apart, so a claim repeated in a summary
    never reads with the authority of an announcement (audit 2026-10-03, finding 5)."""

    @model_validator(mode="after")
    def _label_old_announcements(self) -> "DaySummary":
        # Saved before `source` existed (a checkpoint of a game in progress at the change): the
        # engine's announcements open with fixed phrases, and no discussion summary does.
        if "source" not in self.model_fields_set and self.summary.lstrip().startswith(
                ("Night of day", "Here's the vote result")):
            self.source = "game_master"
        return self
    structured: dict = Field(default_factory=dict)
    """The summariser's structured output as a dict: v4 has accusations / role_claims; older games also
    alliances / village_dynamics. Agents read previous days from it: format_day_summaries builds the
    claim ledger and the accusations from these fields (day summary v4, 2026-10-04), and shows the
    text `summary` only for a day stored without them. Also read by the post-game tagger/credit
    (role_claims for role-reveal; accusations for advocacy-correctness crosses) and the replay's
    X-ray card. {} on the raw-channel fallback."""


class WolfChannel(BaseModel):
    """One wolf-night entry: talk, a binding vote, or a hidden technical-pass marker."""

    day: int
    """Game day of this night."""
    round: int
    """Wolf-night round (talk rounds, then the binding-vote round)."""
    wolf: str
    """Speaking wolf's player_id."""
    message: str
    """The wolf's discussion text; empty for a vote or technical pass."""
    vote: str
    """The wolf's current kill-target vote (a surviving villager)."""
    passed: bool = False
    """True when the wolf passed: by choice (the pack reads that it had nothing else to add) or
    after every model attempt failed (hidden from pack prompts)."""
    pass_reason: DiscussionPassReason | None = None
    """voluntary or generation_failed."""


class InvestigatorResult(BaseModel):
    """One night's investigation outcome, private to the investigator."""

    day: int
    """Night the investigation happened."""
    player_investigated: str
    """Target player_id."""
    role_revealed: str
    """The target's true role, learned privately."""


class DayVote(BaseModel):
    """A recorded day-phase vote (public and permanent)."""

    voter: str
    """Voting player_id."""
    votee: str
    """Voted-for player_id, or "abstain"."""


class DeathRecord(BaseModel):
    """One player's death as it was PUBLICLY announced — the authoritative, ordered dead roster.

    Appended (in death order) at each death site: night_resolution for a night kill, and
    day_resolution for a lynch. Every current death path announces the dead player's role (see
    the game_master messages), so `role` is public information — this whole record is rendered
    into every role's day payload, no leak gating. Deriving the roster from this field is the
    deterministic alternative to re-parsing the game_master's prose out of the day transcript."""

    player: str
    """The dead player's player_id."""
    role: str
    """The role the announcement publicly revealed; empty when the body was concealed."""
    day: int
    """1-based game day of the death (for a night kill: the night belonging to that day)."""
    phase: Literal["night", "day"]
    """"night" = killed overnight (wolves / serial killer / vigilante); "day" = lynched by vote."""
    concealed: bool = False
    """True when the illusionist concealed the body: the role is not public until game end."""


class NightActionRecord(BaseModel):
    """One night action as its actor experienced it: written by night resolution, private to the
    actor. The healer, vigilante and serial killer each see only their own; every wolf sees the
    pack's kill. Gives the actor an exact record of what it did, which its own prose note cannot
    be relied on to keep (audit 2026-10-03, finding 1)."""

    day: int
    """The night the action was taken (the night belonging to that day)."""
    actor: str
    """The acting player_id, or "wolves" for the pack's kill."""
    action: Literal[
        "protect", "shoot", "hold_fire", "kill", "investigate", "watch", "follow", "sigil",
        "block", "conceal", "pick", "bet",
    ]
    """What the actor did: the healer protects, the vigilante shoots or holds fire, the serial
    killer and the wolves kill, the investigator investigates, the sentinel watches, the trailseer
    follows, the sigilist sets a sigil, the chanteuse blocks, the illusionist conceals, the
    speculator picks, the fortune teller bets. A necromancer's record carries the body's action."""
    target: str | None
    """Who the action was on; None for hold_fire and conceal; the side for a pick."""
    outcome: str
    """What the actor is allowed to know of the result, in plain words."""
    result: str = ""
    """A fixed word for what came of it (the list is in Agents/rules/night_record.py). The dead
    role's disclosure is composed from this and `seen`, never from the prose."""
    seen: list[str] = Field(default_factory=list)
    """Names the action learned: the sentinel's visitors, the player the trailseer's target
    visited, the role the illusionist concealed."""
    attacker_types: list[AttackerType] = Field(default_factory=list)
    """The attacks on the target, as the morning named them, when the target was attacked and
    survived (`saved`, `self_bet_saved`; a fortune teller's attacked self-bet): on a protector's,
    an attacker's and the fortune teller's own record. Empty otherwise, and on records written
    before 2026-10-17. The prose says the same; this is for code, so nothing parses the prose."""
    bet_role: str | None = None
    """The role a fortune teller's bet on another player named; None for a bet on the death
    alone, for every other action, and on records written before 2026-10-17."""
    hidden_role: str | None = None
    """The role the necromancer hid by killing through the illusionist's body, on its own record
    (the prose says it too); None otherwise, and on records written before 2026-10-18. The pack's
    kill keeps the role the living illusionist hid in `seen`."""


# How the morning said a dead player's role was hidden: not at all, by the living illusionist's
# conceal ("hidden by an illusionist"), or by the necromancer through the illusionist's body.
HiddenBy = Literal["", "illusionist", "reanimated_illusionist"]

# Who the morning said saved an attacked player: the living healer, the necromancer through the
# dead healer's body ("a reanimated healer"), or the player's own fortune-teller self-bet.
Saver = Literal["healer", "reanimated_healer", "self_bet"]


class AnnouncedDeath(BaseModel):
    """One night death as the morning announced it."""

    player: str
    attacker_types: list[AttackerType]
    """Each attack on the player, once per type, in the order the morning names them."""
    role: str
    """The role the morning revealed; "" when it was hidden."""
    hidden_by: HiddenBy = ""
    """How the role was hidden; "" when it was revealed."""


class AnnouncedSave(BaseModel):
    """One attacked player the morning announced as saved."""

    player: str
    attacker_types: list[AttackerType]
    """Each attack on the player, once per type, in the order the morning names them."""
    saver: Saver
    """Who the morning said saved the player."""


class NightAnnouncement(BaseModel):
    """One night's morning announcement as data: exactly what the moderator's prose said, built
    from the same NightReport in night_resolution (Agents/rules/announcement.py), so the two
    cannot drift. Public: it rides every seat's payload for the deduction engine, and is never
    rendered to anyone (the prose in day_channel is what the players read). The read-out wills
    are not here: they are ReadOutWill, composed from the dead player's records."""

    night: int
    """The night announced (the night belonging to that day)."""
    deaths: list[AnnouncedDeath] = Field(default_factory=list)
    """The night's deaths, in seat order."""
    saves: list[AnnouncedSave] = Field(default_factory=list)
    """The announced saves, in seat order."""
    pick: str | None = None
    """The side the speculator picked that night (town, wolves, lone_killer, self); None if none."""
    no_one_died: bool = False
    """True when the morning said "No one died last night." (no death and no save announced)."""


class WillClause(BaseModel):
    """One night of a read-out record, exactly as the moderator's sentence says it
    (Agents/rules/night_record.py `_disclosed`): nothing the sentence leaves out is kept here."""

    night: int
    """The night the action was taken."""
    action: str | None
    """The action as the record names it (protect, shoot, hold_fire, investigate, watch, follow,
    sigil); None for a roleblocked night, whose sentence does not say what was tried."""
    target: str | None
    """Who the action was on; None for hold_fire and a roleblocked night."""
    result: str
    """The record's result word (Agents/rules/night_record.py lists them)."""
    seen: list[str] = Field(default_factory=list)
    """The names a watch or a follow listed (empty = "saw no one" / "visited no one"); empty for
    every other action."""


class ReadOutWill(BaseModel):
    """A revealed town player's night record as the moderator read it out at the reveal (catalogue
    L11, R8): built in the same node, from the same records, as the prose sentence "The record of
    …" (Agents/rules/night_record.py `read_out_will`). Public from that moment on, on every seat's
    payload for the deduction engine; never rendered (the prose is what the players read). A seat
    reasoning before the reveal never has it: the state appends it at the reveal."""

    holder: str
    """The dead player whose record it is."""
    role: str
    """The holder's revealed role (always a town role)."""
    day: int
    """The day of the death: the night of a night death, or the day of a lynch."""
    phase: Literal["night", "day"]
    """When it was read out: "night" = with the morning after night `day`; "day" = with the vote
    result of day `day`."""
    clauses: list[WillClause] = Field(default_factory=list)
    """One per night the holder had on record, in night order; empty when it had nothing on record
    and no record sentence was read (catalogue B24)."""
