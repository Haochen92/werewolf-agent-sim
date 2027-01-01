"""Structured dedup GATE — the deterministic partition shared by both dedup paths (per-game and batch).

The point (see the dedup discussion): with v6's many dimensions, "is this a duplicate?" is not a
reliable high-dimensional LLM/cosine judgment. So the hard structured fields become a DETERMINISTIC
gate — two observations only become dedup candidates if they share a `gate_key` — which collapses the
LLM's job to the free-text residual WITHIN an already-matched bucket. `net_verdict` is a separate hard
rule (different verdict never collapses — the contrast IS the lesson), not part of the partition key
(keeping the key minimal avoids over-fragmenting).

Backward-compatible: a v5 observation has none of the v6 fields, so `gate_key` returns None and the
filter is a no-op (current behavior). Only v6 observations are gated.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from Agents.memory.retrieval.dimension_gating import stage_facts


def _read(obs: Any, field: str) -> Any:
    """Read a field from either a stored value dict or an Observation-like object."""
    return obs.get(field) if isinstance(obs, Mapping) else getattr(obs, field, None)


def _alive_bucket(players_alive: Any) -> str:
    """Coarse criticality bucket — early/mid/late is a different playbook; finer is noise."""
    if not isinstance(players_alive, int):
        return "unknown"
    if players_alive >= 8:
        return "early"   # 8-9 alive
    if players_alive >= 5:
        return "mid"     # 5-7 alive
    return "late"        # <=4 alive (endgame)


# The tags two observations must share before dedup compares them, in both passes. `_GATE_KEY_FIELDS`
# and `_PAIRCHECK_FIELDS` below are the whole list: to stop requiring a tag, remove it from its tuple
# (the search filter and the batch partition both follow) and take it out of `_SITUATION_HIDE`, so the
# judge sees it again. The set is deliberately wide: a wrong or needless tag can only keep two
# duplicates apart, never discard a distinct entry.
_GATE_KEY_FIELDS = ("is_swing", "players_alive", "consensus_direction")


def _key_slot(field: str, value: Any) -> Any:
    """A gate-key tag's value as the key holds it: the swing flag as a bool, players alive as its bucket."""
    if field == "is_swing":
        return bool(value)
    if field == "players_alive":
        return _alive_bucket(value)
    return value


def gate_key(obs: Any) -> tuple | None:
    """Deterministic partition key from the v6 structured fields in `_GATE_KEY_FIELDS`: is_swing +
    alive bucket + consensus_direction. Returns None if `obs` carries none of them (a v5 entry) — then
    gating is a no-op. net_verdict is intentionally NOT in the key (it's the separate same_verdict rule)."""
    values = [_read(obs, field) for field in _GATE_KEY_FIELDS]
    if all(value is None for value in values):
        return None
    return tuple(_key_slot(field, value) for field, value in zip(_GATE_KEY_FIELDS, values))


# Hard pair-checks applied WITHIN a gate bucket (DEDUP only — never retrieval): if two obs disagree on
# any of these, they are never a duplicate (no LLM). Unlike the partition key, pair-checks add precision
# WITHOUT multiplying buckets, so the genuinely playbook-invalidating dims live here:
#   net_verdict          — the positive/negative contrast IS the lesson
#   info_landscape_class — a behavioral-read lesson doesn't transfer to an info-rich board, and vice versa
#   exposure_class       — safe-in-the-majority vs primary-target is a different playbook
_PAIRCHECK_FIELDS = ("net_verdict", "info_landscape_class", "exposure_class")


def same_verdict(a: Any, b: Any) -> bool:
    """The verdict-only pair-check (different net_verdict => never a duplicate). Kept for callers/tests
    that want just the verdict rule."""
    va, vb = _read(a, "net_verdict"), _read(b, "net_verdict")
    return va is None or vb is None or va == vb


# ── Structured-residual situation display (shared by per-game and batch dedup) ──
# The LLM judging dedup should see ONLY the non-gated free-text residual — never re-reason a field the
# gate already decided. So `situation_for_dedup` shows the non-gated situation dims field-by-field (the
# `_SITUATION_HIDE` set strips the gated structured fields + their prose echoes + routing + the
# approach/outcome which have their own slots). Falls back to the composed prose for v5 / pre-dimensions.
_SITUATION_HIDE = frozenset({
    "players_alive", "distance_to_parity", "is_swing", "consensus_direction", "net_verdict",
    "info_landscape_class", "exposure_class",  # coarse gate enums — the gate decides them
    "criticality_stakes", "consensus_text", "perspective", "action_phase",
    "approach", "impact_on_final_game_outcome", "immediate_response", "outcome",
    "decision_day", "pack_turn", "pack_move",  # which decision, not what the situation was
})
_V6_MARKERS = ("information_landscape", "my_position", "target_landscape", "heat_now", "forward_exposure")


def residual_situation(dims: dict) -> str:
    """Non-gated situation dimensions, field-by-field, with readable labels."""
    lines = []
    for key, value in dims.items():
        if key in _SITUATION_HIDE or not value:
            continue
        lines.append(f"{key.replace('_', ' ')}: {value}")
    return "\n".join(lines)


def situation_for_dedup(dims: dict, fallback: str) -> str:
    """Structured residual when the entry has v6 dimensions; else the composed prose (v5 / pre-dims)."""
    if not any(dims.get(m) for m in _V6_MARKERS):
        return fallback
    return residual_situation(dims)


def batch_partition_key(obs: Any) -> tuple | None:
    """Full DEDUP partition for the batch / system-wide pass: the gate_key PLUS the pair-check fields,
    so every cluster the LLM resolves is fully homogeneous (same regime AND same verdict/landscape/
    exposure). Used to pre-partition before clustering; the per-game path puts the same tags into its
    search as a filter (`observation_search_filter`).
    None if the obs has no v6 fields (no gating)."""
    base = gate_key(obs)
    if base is None:
        return None
    return base + tuple(_read(obs, field) for field in _PAIRCHECK_FIELDS)


# The alive buckets of `_alive_bucket`, as conditions the store's search accepts on `players_alive`.
_ALIVE_BUCKET_CONDITIONS = {
    "early": {"$gte": 8},
    "mid": {"$gte": 5, "$lte": 7},
    "late": {"$lte": 4},
}


def observation_search_filter(obs: Any) -> dict[str, Any] | None:
    """The conditions a stored observation must meet to be a dedup candidate for `obs`, in the form
    the store's search takes as `filter`. The store drops non-matching entries before it ranks by
    similarity, so every place among the nearest hits goes to an entry dedup may compare.

    The same tags as the batch partition (`batch_partition_key`): those in `_GATE_KEY_FIELDS` and
    `_PAIRCHECK_FIELDS`. A tag `obs` does not carry adds no condition (a night action of a role that
    acts alone has no consensus direction).

    The alive condition is a number comparison, which the in-memory store cannot apply to an entry
    without `players_alive`; every observation written since the v6 fields carries one.

    Args:
        obs: the new observation, or a stored value dict.

    Returns:
        The filter, or None when `obs` carries no v6 fields (the search is then unfiltered).
    """
    if gate_key(obs) is None:
        return None
    conditions: dict[str, Any] = {}
    for field in (*_GATE_KEY_FIELDS, *_PAIRCHECK_FIELDS):
        value = _read(obs, field)
        if value is None:
            continue
        if field == "players_alive":
            if isinstance(value, int):
                conditions[field] = _ALIVE_BUCKET_CONDITIONS[_alive_bucket(value)]
        else:
            conditions[field] = _key_slot(field, value)
    return conditions


# ── Strategy-point gate ────────────────────────────────────────────────────────
# An SP's dedup signature is NOT the situation enums (those go SOFT, as similarity within the bucket) —
# it is the move classification: direction + honesty, within the (role, action_phase) namespace, plus the
# board's stage. Two SPs match only if all agree AND their situations are similar; differ on a label →
# distinct move (e.g. "pressure the accuser" [offensive] vs "lay low" [defensive] in the same spot).
# The whole signature is the partition, so there are no separate pair-checks. None for a v5 strategy
# point (no classification, no stage).
_SP_SIGNATURE_FIELDS = ("direction", "honesty")
_STAGE_DIM_FIELDS = ("players_alive", "ally_revealed", "uses_left", "bullets_left")


def sp_gate_key(sp: Any) -> tuple | None:
    """SP dedup partition: (direction, honesty, alive bucket, partner lost, has uses), the stage slots
    from the stage filter's own `stage_facts`, None where the SP lacks a fact. Stage is in the key
    because lessons from different stages give advice for different boards and are served to different
    seats, so the judge should never weigh one against the other. None if the SP carries nothing (v5)."""
    values = tuple(_read(sp, field) for field in _SP_SIGNATURE_FIELDS) + stage_facts(_sp_stage_dims(sp))
    if all(v is None for v in values):
        return None
    return values


def _sp_stage_dims(sp: Any) -> dict:
    """The SP's stage dims: a stored value nests them under `dimensions`; a freshly extracted point
    carries them as its own fields."""
    dims = _read(sp, "dimensions")
    if isinstance(dims, Mapping):
        return dims
    return {field: _read(sp, field) for field in _STAGE_DIM_FIELDS if _read(sp, field) is not None}


def sp_gate_filter(item: Any, candidates: list[Any]) -> list[Any]:
    """Narrow cosine candidates to the SP's signature (labels + stage). No-op for v5 SPs."""
    key = sp_gate_key(item)
    if key is None:
        return candidates
    return [c for c in candidates if sp_gate_key(getattr(c, "value", c)) == key]


# ── memory_kind dispatch for the batch pre-partition ──
def partition_key_for(memory_kind: str, value: Any) -> tuple | None:
    """The batch pre-partition key for a stored value, by memory kind (SP signature vs obs gate+pair-checks)."""
    if memory_kind == "strategy_points":
        return sp_gate_key(value)
    return batch_partition_key(value)
