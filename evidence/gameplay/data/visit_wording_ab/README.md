# Visit-wording replay A/B (2026-10-21): generation

Question: does the physical "visit" metaphor ("came to", "went to", "at my door", "follow") cause the
definition arguments seen on day 2 of game 2b29bfe8 (DeepSeek V4.1 Flash), where ~15 lines went on
whether a Trailseer's "player_3 came to visit me" was watch or follow language?

**Generation only.** Judging is done afterwards on `blind.jsonl` by chat subagents (no bench judge,
no Claude API calls here).

## Arms

| arm | checkout | wording |
|---|---|---|
| A | worktree `../ww-visit-a` on tag `visit-wording-baseline` (= 1371b5e5) | current: visit / follow / came to / went to / at the door |
| B | worktree `../ww-visit-b`, detached at the same tag + uncommitted edits (`arm_b.diff`) | same rules, mechanical: "X targeted Y", "who targeted X", "targeted no one"; the Trailseer *tracks*; the Sentinel *watches*; door/approach metaphors deleted |

Arm B changes only words a model reads: the rules block (`game_rules.py`), the role cards, the night
record and will templates (`night_record.py`, with the will parser in `public_prose.py` taught the new
wording too), the claim ledger, the deduction engine's wording modules, the night-record verbs in
`prompt_formatters.py`, and the field descriptions of the discussion output's `claimed_night_actions`
(`lineup_output.py`). Engine identifiers (action `follow`, `visit`, result `no_visitors`, field names)
are unchanged. A shim in `prompt_formatters.py` (`retarget`) rewrites the stored outcome prose of the
replayed games ("Tonight player_3 visited player_4.") and the game master's read-out wills into the
new wording as they are rendered. Not rewritten: anything a player or the summariser wrote (the
transcript, earlier days' summaries, the seat's own strategy notes), so arm B's prompts still carry
the original game's "visit"/"follow" words wherever players used them. The summariser's own schema
(`schemas/output.py`) is unchanged; it does not run in this replay. In B, the rules goldens were
regenerated and `tests/engine/test_game_rules_render.py` + `tests/engine/test_night_whiff_disclosure.py`
pass.

## Run

- First run: model `deepseek/deepseek-flash` (DeepSeek V4.1 Flash), as in the source games (samples in `deepseek/`; the owner then ruled experiments run on Haiku, and asked for the finished DeepSeek run to be judged too); the catalogue row has
  no turn thinking or structured mode, so the game ran at the default `minimal` thinking and the
  provider's default structured mode. Both arms: `GOOGLE_GENAI_MODEL=deepseek/deepseek-flash
  GOOGLE_GENAI_THINKING_LEVEL=minimal`, `LLM_STRUCTURED_MODE` unset, memory none, n=5, workers 3.
- Command per arm, from its worktree, with the main repo's `.venv` python:
  `python -m evaluation.src.cli_runner.regen_replay.both.hallucination_bench --worker --dataset
  <abs>/cases.jsonl --out <abs>/samples_{A,B}.jsonl --n 5 --memory none --workers 3`
- Second run (the main one): `anthropic/claude-haiku-5-5`, `GOOGLE_GENAI_THINKING_LEVEL=low`, `LLM_STRUCTURED_MODE=json_schema`, n=5, same cases; `samples_{A,B}.jsonl` here. Haiku cost ≈ $0.21 (2.39M input, 1.79M of it cached; 260k output).

## Cases (`cases.jsonl`, 19)

Built by `evaluation/experiments/visit_wording_cases.py` (states read read-only from the games'
LangGraph checkpoints on the server's Postgres; seqs in the runner are the `events` table's).

- `report` (8): a seat's turn reporting its own watch/follow result: 2b29bfe8 seq 125 (player_4,
  Trailseer, opening) and 223 (player_3, Sentinel, its first watch report, mid-discussion);
  25003626 (Claude Haiku 5.5) seq 550, 556, 691, 802; 64e0f58b (DeepSeek V4.1 Flash) seq 127, 320.
- `react` (11): turns answering a sighting claim: 2b29bfe8 day 2 seq 144, 172, 181, 199, 239, 248,
  266; 25003626 seq 566, 572, 605, 708.
- Skipped: none (every turn had its checkpoint). Game 140610ad was searched and has no Sentinel or
  Trailseer in its lineup, so no report turns.

## Files

- `cases.jsonl`: the frozen turns (bench case format, no golden).
- `samples_A.jsonl`, `samples_B.jsonl`: the worker's samples (units, claim, usage).
- `blind.jsonl`: every valid sample's public line (or "(passed)"), shuffled, with an opaque id, case,
  slice and seat, no arm; `key.jsonl`: opaque id → arm, case, sample. Made by
  `poetry run python evaluation/experiments/visit_wording_cases.py blind`.
- `case_context.md`: per case, the true roles, every night record (who targeted whom, in arm A's
  wording), the claims on record, the last lines before the turn and the original line.
- `arm_b.diff`: arm B's edits against the tag.

## Judging (2026-10-21)

Blind, by eight chat subagents (four per model, ~47 lines each), against `judge_rubric.md` with
`case_context.md`: per line `mech` (states or relies on false visit/watch/follow mechanics), `chew` (main
point is rules or wording), `clear` (report slice: own result stated correctly and unambiguously).
Verdicts: `judged_*.jsonl` (Haiku), `deepseek/judged_*.jsonl`. Unblinded by the runner's `score`
command (joins `key.jsonl`); the sign test counts cases whose rate differs between the arms.

| model | arm | mech | chew | clear (report) | sign test vs A |
|---|---|---|---|---|---|
| DeepSeek V4.1 Flash | A visit | 23/91 (25%) | 7/91 (8%) | 23/39 (59%) | |
| DeepSeek V4.1 Flash | B target | 22/95 (23%) | 9/95 (9%) | 25/40 (62%) | mech 5–5, chew 0–2, clear 4–4 (all p ≥ 0.5) |
| Haiku 5.5 | A visit | 19/95 (20%) | 1/95 (1%) | 22/40 (55%) | |
| Haiku 5.5 | B target | 28/95 (29%) | 2/95 (2%) | 14/40 (35%) | mech 3 better–6 worse (p=0.51), clear 1–4 (p=0.38) |

**Result: the wording is not the cause.** (Corrected 2026-12-06: this is too strong. It holds only as "rewording did not help on these frozen turns"; see the day replay at the end of this file.) Swapping "visit/follow" for "target/track" changed nothing on
DeepSeek and was, if anything, worse on Haiku (not significant at this n). The mechanics errors cluster
on one interaction in both models and both arms: in 2b29bfe8 the Sentinel (player_3) watched player_4
while the Trailseer (player_4) followed player_3, so the follow showed player_3 going to player_4 while
the watch on player_4 listed no one. Players (the Sentinel itself included) read the two results as
contradictory, or the Sentinel denied visiting at all, because watching is a visit and the watcher is
never listed in its own result. Cases b77857, cb1f34, 5b2f63, 83e5f3, 9c6a0a and 4e5ab6 hold most of
the `mech` lines. A smaller second group asks players who visited them, as if a visited player is told.

## Arm C: the fix in the deduction engine (2026-10-21)

Owner picked the cheap fix: keep the word, inject what a seat should conclude. Rows A56 (the Sentinel's own
record: "Your watch was itself your visit to X; your own result never lists you. So a follow on you that
night shows you going to X.") and E19 (two claims, a watch on X and a follow on the watcher that saw it go
to X, "fit together"), plus a fix in `joins/reports.py` (`visits_of` dropped a follow sighting that named
the follower itself, so player_4's follow never reached any deduction). Catalogue:
evidence/gameplay/deduction/deduction_catalogue.md. Arm C = the working tree with those rows, Haiku 5.5 n=5
($0.11), judged blind together with arm A by four fresh judges (`deduction_ac/`; arm A re-judged, so the two
share judges).

| arm | mech all | mech report | mech react | chew | clear |
|---|---|---|---|---|---|
| A (visit, no rows) | 23/95 (24%) | 6/40 (15%) | 17/55 (31%) | 1/95 | 22/40 (55%) |
| C (visit + A56/E19) | 19/95 (20%) | 2/40 (5%) | 17/55 (31%) | 4/95 | 20/40 (50%) |

Sign test on `mech`: C better on 6 cases, worse on 2 (p=0.29). Where it helps: the Sentinel's own turns
(b77857 4→2, cb1f34 2→0 errors), the seat whose denial started the dispute. Where it does not: other seats
replying inside the original transcript (5b2f63 4→4, 83e5f3 3→3, 9c6a0a 2→5), which already holds the
Sentinel's denial and a dozen "they can't both be right" lines; the E19 line loses to that. A replay of
those turns cannot show the downstream effect of the Sentinel no longer denying, so the react slice
understates the fix; a live game is the real test.

## Day replay from the start of the day (2026-12-06, exploratory)

**Why it was run.** Every arm above regenerated single turns inside the recorded discussion of game
2b29bfe8. In most of those turns the Sentinel's denial was already in the prompt, and the players'
earlier lines still used the word "visit" in arm B. So those arms could show how a seat answers a
dispute that already exists. They could not show how often the dispute begins. The day replay
answers that second question.

**What a day replay is here.** The runner reads the exact input the original game gave its day graph
for day 2. LangGraph saved that input as the day subgraph's first checkpoint, and the runner reads it
read-only from the server's Postgres. It holds the roles, the living players, every seat's night
records and notes, and no line of day 2. The runner then runs the real day graph on it through the
vote. Nothing is rebuilt by hand. The night results are the recorded ones: the Sentinel (player_3)
has "No one visited player_4 tonight." and the Trailseer (player_4) has "Tonight player_3 visited
player_4."

**What was compared.** Ten replays of the day on each of three checkouts, all on
`deepseek/deepseek-flash` (the original game's model) with its catalogue rescue model, memory off,
persona voices on and the original puppets at each seat:

| Folder | Checkout | How it differs |
|---|---|---|
| `day_replay/game_code/` | `5b5a23e4` | The server commit that played the original game on 2026-10-20 |
| `day_replay/october/` | `1371b5e5` (tag `visit-wording-baseline`) | One day later. Adds `0ec4a653` (the Sentinel sees "Watches left" in its day and vote prompts; a line for each night a seat did not act), `7e36c23a` (the Necromancer cannot be killed on nights 1 and 2) and `7441cd6a` (key storage). No deduction rows A56 or E19 |
| `day_replay/current/` | `03f72788` | Today's code, with rows A56 and E19 and six weeks of other changes |

The comparison was not planned in advance. The arms were added one at a time as each result came in,
so this is exploratory work and its result is a set of observations, not a controlled finding.

**What happened.** A day counts as a dispute when the Sentinel or the Trailseer calls the other's
true report false or invented, and the argument continues over several lines.

| Checkout | Days with the dispute | Town voted out its Sentinel or Trailseer | Sentinel reported its watch in the opening round |
|---|---|---|---|
| `5b5a23e4`, the original game's code | 2 of 10 | 2 (the Trailseer, on both dispute days: 8 and 6 of 9 votes) | 9 of 10 |
| `1371b5e5`, one day later | 0 of 10 | 1 (the Sentinel) | 8 of 10 |
| `03f72788`, today | 0 of 10 | 1 (the Sentinel) | 8 of 10 |

The two dispute days are `game_code/replay_02.json` and `replay_03.json`. In both, the Sentinel
accepts that it watched player_4 and rejects the follow, because it pictures the Trailseer walking
behind it and arriving at the same door:

- replay 2, the Sentinel: "if you trailed me to your own door, you are a visitor there, and you would
  be on that list. You were not. So either your follow is invented, or…"
- replay 3, the Sentinel: "A Trailseer who truly followed me would have gone to me, not stayed at
  home denying it. Your follow is invented".

This differs in form from the original game, where the Sentinel denied going anywhere ("I visited no
one on night 1"). Both forms reason wrongly about how a watch and a follow on each other combine.

The two days on the later checkouts where the Sentinel was voted out (`october/replay_02.json`,
`current/replay_01.json`) are not this dispute. In both, the Sentinel hid its role when the Trailseer
raised the visit, changed its account under questions, and was voted out for the changing account.

**What this shows, and what it does not.**

- *The original dispute recurs on the code that produced it.* It developed on 2 of 10 days. It was
  neither a single accident nor the usual outcome.
- *The physical reading of "visit" is a possible cause.* It is what the Sentinel says on both dispute
  days. No day replay changed the word, so this is consistent with what was seen and is not tested.
  **The result line above, "the wording is not the cause", is too strong** (dated correction,
  2026-12-06): arm B showed no improvement on frozen turns that still contained the old word and the
  existing dispute, which is a narrower statement.
- *The deduction rows could have helped.* Two results point that way. On frozen turns, arm C cut
  the errors in a seat's report of its own result from 6 of 40 to 2 of 40. In the day replay,
  today's code, which has both rows, showed no dispute in 10 days, and on 6 of those days a seat
  said outright that the watch and the follow fit or confirm each other. The day replay does not
  isolate the rows, because the checkout from one day later has neither row and also showed no
  dispute in 10 days.
- *No change is identified as the remedy.* Two changes between the first two checkouts could matter
  (`0ec4a653`, `7e36c23a`), and the difference could also be chance: 2 of 10 against 0 of 20 on the
  two later checkouts has a one-sided Fisher exact probability of 45/435 = 0.10 (newly derived here
  from those counts).

**Limits.**

- The days were read by the assistant that ran them, for the Sentinel's and Trailseer's lines and
  for lines that argue about them. They were not judged blind, and the owner has not read them.
- The original game had a human at player_2 (the Vigilante, who held its fire on night 1). In every
  replay a model plays that seat.
- All three checkouts ran today, on today's Python environment and against today's
  `deepseek-flash`. If the provider changed the model behind that name since October, every arm ran
  on the changed model.
- One night pattern from one game. Nothing here says how often a Sentinel and a Trailseer act on
  each other in play.

**Decision (owner, 2026-12-06).** The word "visit" stays. A rename to "used an ability on" is not
tested: the dispute appears only on six-week-old code, and today's code showed none in ten days. The
rates are not firmed up with more replays for now.

**Code and cost.** `evaluation/experiments/visit_day_replay.py` (the two older checkouts ran a copy
with one difference: the game's model is set through the `GAME_LLM` context variable, which those
commits used before the graph context carried the models). Each replay file holds the day's lines,
votes, token counts and the checkout's commit. Cost: $0.41 (today), $0.36 (one day later) and $0.42
(original game's code), $1.19 in total at DeepSeek's off-peak rate.
