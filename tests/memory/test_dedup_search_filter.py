"""The write pass filters stored observations by their tags before it takes the nearest five.

When the tags were checked on the five nearest hits instead, entries from another game stage could
fill all five places, and a duplicate from the same stage ranked just below them was never compared.

The store here is the real in-memory store with a stub embedding, so the test exercises the store's
own order of work: filter, rank, then limit.
"""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

from langgraph.store.memory import InMemoryStore

import Agents.memory.deduplication as dedup
from Agents.memory.dedup_gate import _alive_bucket, observation_search_filter
from Agents.memory.deduplication.schemas import DedupAction

NAMESPACE = ("observations", "villager", "day_vote")
TAGS = {
    "is_swing": False, "consensus_direction": "opposes_my_read", "net_verdict": "positive",
    "info_landscape_class": "info_starved", "exposure_class": "safe",
}

# Each situation text is its own vector; cosine against the query "new" ranks the five late-game
# entries above the mid-game duplicate, and all six clear the candidate threshold.
VECTORS = {"new": [1.0, 0.0], "same_stage": [1.0, 0.3],
           **{f"late_{i}": [1.0, 0.01 * i] for i in range(1, 6)}}


def _stored(situation, players_alive):
    return {"situation": situation, "approach": "a", "outcome": "o", "observation_count": 1,
            "last_observed": "2026-01-01T00:00:00", "players_alive": players_alive, **TAGS}


def _store_with_five_nearer_entries_from_another_stage():
    store = InMemoryStore(index={
        "dims": 2, "embed": lambda texts: [VECTORS[t] for t in texts], "fields": ["situation"]})
    for i in range(1, 6):
        store.put(NAMESPACE, f"late_{i}", _stored(f"late_{i}", players_alive=3))
    store.put(NAMESPACE, "same_stage", _stored("same_stage", players_alive=6))
    return store


def _every_candidate_is_a_text_duplicate(monkeypatch):
    sim = dedup.OBS_CONTENT_DISCARD_THRESHOLD + 0.01
    monkeypatch.setattr(dedup.prefilter, "embed_texts",
                        lambda texts, model: [[0.0]] + [[sim]] * (len(texts) - 1))
    monkeypatch.setattr(dedup.prefilter, "cosine_similarity", lambda a, b: b[0])


def test_a_duplicate_ranked_below_five_entries_from_another_stage_is_found(monkeypatch):
    store = _store_with_five_nearer_entries_from_another_stage()
    _every_candidate_is_a_text_duplicate(monkeypatch)
    observation = SimpleNamespace(perspective="villager", action_phase="day_vote",
                                  composed_situation="new", approach="a", outcome="o",
                                  players_alive=7, **TAGS)

    result = dedup.dedup_single_observation(store, observation, game_id="g1")

    assert result.action == DedupAction.DISCARD and result.auto
    assert store.get(NAMESPACE, "same_stage").value["observation_count"] == 2
    assert len(store.search(NAMESPACE, limit=20)) == 6  # nothing new was stored


def test_an_observation_with_no_stored_entry_from_its_stage_is_kept(monkeypatch):
    store = _store_with_five_nearer_entries_from_another_stage()
    _every_candidate_is_a_text_duplicate(monkeypatch)
    observation = SimpleNamespace(perspective="villager", action_phase="day_vote",
                                  composed_situation="new", approach="a", outcome="o",
                                  players_alive=9, **TAGS)
    stored = []
    monkeypatch.setattr(dedup.pipeline, "_OBSERVATION_KIND", replace(
        dedup.pipeline._OBSERVATION_KIND,
        store_new=lambda store, namespace, item, game_id: stored.append(item)))

    result = dedup.dedup_single_observation(store, observation, game_id="g1")

    assert result.action == DedupAction.KEEP and result.auto
    assert stored == [observation]


def test_the_stage_condition_accepts_exactly_the_counts_of_its_own_stage():
    for alive in range(1, 13):
        condition = observation_search_filter({"is_swing": False, "players_alive": alive})["players_alive"]
        low, high = condition.get("$gte", 0), condition.get("$lte", 99)
        accepted = {n for n in range(1, 13) if low <= n <= high}
        assert accepted == {n for n in range(1, 13) if _alive_bucket(n) == _alive_bucket(alive)}


def test_every_tag_the_observation_carries_becomes_a_condition():
    assert observation_search_filter({**TAGS, "players_alive": 6}) == {
        **TAGS, "players_alive": {"$gte": 5, "$lte": 7}}


def test_a_tag_the_observation_lacks_adds_no_condition():
    # A night action of a role that acts alone records no consensus direction.
    night_action = {**TAGS, "players_alive": 8, "consensus_direction": None}
    assert "consensus_direction" not in observation_search_filter(night_action)


def test_an_observation_without_tags_is_searched_without_a_filter():
    assert observation_search_filter({"situation": "x", "approach": "y", "outcome": "z"}) is None
