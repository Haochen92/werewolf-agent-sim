# Drafting a line for a human player

*Written 2026-12-06 against the code at commit `dde9b9d4`. The live server runs a build made from
commit `3c2430d7` on 2026-11-20, and every commit named below is included in that build, so the
feature described here is deployed. This is a reference report: it describes how the feature works
today and what has been checked. No experiment was run for it.*

Werewolf is a hidden-role game in which players discuss whom they suspect and vote on whom to
eliminate. On this server AI players fill the seats, and a person can take one of them. When it is
that person's turn to speak, the game pauses and waits for them to type a line.

A person may not know what to say, or may know what they want to say and not how to word it. The
draft feature lets them ask the AI agent of their own seat to write the line. The agent's line is
shown to the player and nowhere else. The player can send it as it is, change it, ask for another
version, or ignore it and type their own. Nothing enters the game until the player sends a line
themselves.

Two naming points. The page shows seats by number ("seat 5"), and the server and the agents call
the same seat `player_5`. This report calls the thing the game is waiting for, such as one
player's line, a **pending turn**.

## 1. What the player can do

On a speaking turn the player's screen shows a box for the line and a smaller box for instructions
to the agent. One button asks the agent for a line. It is labelled **Draft** while the line box is
empty and **Redraft this** once the box holds text. **Send** and **Pass** are the usual buttons for
ending the turn.

| The player does this | What happens |
|---|---|
| Presses **Draft** with both boxes empty | The agent writes the line it would say if it were playing the seat. |
| Writes an instruction first, such as "push on seat 5" or "softer, ask seat 4 instead" | The agent builds its line around that instruction. |
| Writes an instruction and presses **Redraft this** while the line box holds text | The agent revises the text in the box as the instruction asks. |
| Leaves "Use my seat notes" ticked | The player's own notes about each seat go to the agent with this one draft. |
| Edits the returned line | Only the edited text is sent as the player's turn. |
| Presses **Send**, or **Pass** | The line is sent through the same route as a typed line, or the seat passes. |

The seat notes are a notebook the player keeps during the game: a guess at each seat's role, what
each seat has claimed, and what happened to it at night. The notebook is stored only in the
player's browser. The box "Use my seat notes" appears when the notebook holds something, and it is
ticked to start. The player unticks it to keep the notes out of the draft. I chose this so that the
player decides whether their notes are used in the generation at all.

A draft that comes back empty means the agent, left to itself, would pass this turn.

## 2. What the agent is given

### The same input as the real turn

When a human seat's turn begins, the game engine saves the input for that turn in its checkpoint
and pauses. A checkpoint is the saved state from which the engine resumes after a pause or a
restart. The draft reads that saved input back and runs the seat's agent on it, with the prompt
it uses for day discussion
(the functions `GameSession._turn_payload`, then `preview_discuss`).

This is the agent that speaks for the seat when the player hands the turn over or the turn's time
runs out. For a draft it gets the same prompt, the same model and the same retries. A game can
also be run with memory, which means each agent is shown a few lessons extracted from earlier
games; when the game has memory, the draft retrieves those lessons as the real turn would. So a
draft with no instruction is the line the seat's agent would have said.

Two things an AI seat's prompt can contain are left out of a human seat's draft:

- **The deduction engine's lines.** For AI seats, code works out what the public facts imply and
  adds lines such as "so player_3 is not a wolf" to the prompt. A human seat gets none of these,
  whatever the game's setting. The code's stated reason is that "the human plays on their own
  reasoning".
- **The persona voice.** AI seats can be given a speaking style. A human seat's draft is not.

### The player's instruction, added as one extra message

Whatever the player supplies is turned into one short block of text and sent as an extra message
after the agent's normal prompt, by a function named `player_direction`. The agent's own prompt is not changed. If the
player supplies nothing, no message is added, and the model receives exactly what the real turn
would send.

The request can carry four things, all optional:

| Field | What it holds | Limit |
|---|---|---|
| `notes` | What the line should do, in the player's words | 500 characters |
| `current` | The text now in the line box. It is used only together with `notes`, as the draft to revise | 1,000 characters |
| `seat_notes` | The notebook: one note per seat | 300 characters a note, 16 seats |
| `suspect` | One seat the player marked as their suspect | One seat |

The current page no longer has a control for marking a suspect (removed 2026-10-14), so in practice
the page sends the first three.

This is the block the code produces when all four are given. I produced it by calling
`player_direction` with the instruction "push on player_2", the current line "player_2 is odd", one
note and one suspect:

```
The human playing your seat gives you this direction for your message: push on player_2
Their current draft of it: player_2 is odd
Their notes on the table: player_5: quiet
They suspect player_2.
Revise the draft as they ask; everything above still applies. Speak this turn (pass_turn=false).
```

The last line changes with what was supplied:

| Supplied | Closing instruction to the agent |
|---|---|
| An instruction and the current line | "Revise the draft as they ask" |
| An instruction only | "Build your message around their direction" |
| Notes only | "Weigh their notes as their reads, not as facts" |

The third wording matters because a player's note can be wrong. A note that says a seat is a wolf
is the player's guess, and the agent is told to treat it as a guess.

In every case the block ends by telling the agent to speak this turn. The agent's reply has a
field, `pass_turn`, that says whether it passes; the block tells it to set that field to false.
Without this, an agent that would have passed could return an empty draft to a player who had just
asked for a specific line.

## 3. What a draft does not do

A draft is a request to the server, not a turn in the game. The table lists what a real agent turn
records and what a draft does with each.

| A real agent turn | A draft |
|---|---|
| Publishes the line to every player | Returns the line to the one player who asked |
| Advances the game | The game keeps waiting for the same pending turn |
| Saves the short note the agent writes to itself each turn, which it reads on its next turn | The note is discarded |
| Saves the turn's input and output as a case for later evaluation | No case is saved |
| Records which retrieved lessons the agent followed | Nothing is written back to the lesson store |
| Stores its inputs with the game | The player's instruction and notebook are not stored by the game |

A day-speech draft is traced in Langfuse, the tool that records each model call. Each draft
appears as its own trace named `draft_preview`, grouped with the game's other traces, with the
player's instruction block as its input and the line as its output. So the instruction and any shared notes are kept in the trace record even
though the game does not store them. The model call is also counted in the game's usage totals.

## 4. Sending the line

The returned draft is placed in the player's line box. From there it is ordinary text. The player
sends it through the normal turn route, and the server applies the same rules as for a typed line,
including the limit of 700 characters. The server does not record whether a sent line began as a
draft.

## 5. Limits

Each draft is a paid model call and takes several seconds, during which the other players wait. The
limits exist to bound both.

| Limit | Value | Why |
|---|---|---|
| Drafts per turn | 3 | A cap is needed so that a player who keeps redrafting cannot keep the other players waiting. The number three was chosen without a measurement behind it. |
| Time added back to the seat's countdown | The time the model took, up to 20 seconds a draft | Waiting for the model should not use up the player's thinking time. Without the 20-second cap, a model call that hangs would extend the turn, and every other player's wait, by as long as it hung. |
| Drafts in progress per seat | 1 | A second request while one is running is refused. |
| Which turns can be drafted | Speaking turns only | Votes and night actions are choices, not lines. |
| Notebook entries | Must name seats at this table | A note about a seat that is not in the game is refused. |

In a multiplayer game a seat has 120 seconds to answer. A game with one human seat runs no
countdown, so there the time rule has nothing to extend and only the cap of three applies. Three drafts at up to 20 seconds each
means drafting can extend a turn by at most 60 seconds (3 × 20, worked out for this report).

When the model fails, the draft is not counted against the three, and the page tells the player to
type the line instead.

## 6. One failure, and its fix

Until 2026-10-15 the three-draft limit could be passed.

A draft first checked that fewer than three had been used, then called the model, and only after
the model answered did it add one to the count. Several drafts sent at the same moment all read the
count before any of them had increased it, so all of them passed the check. Each was a paid call,
and each could add up to 20 seconds to the seat's countdown, so one player could make all the
others wait.

The count was done after the call for a reason: a failed draft should not cost the player one of
their three. The page also disables the button while a draft is running, so a player using the
page could not send two at once. Passing the limit required sending requests to the server directly,
without the page.

The fix (commit `7ed36d7e`) has three parts:

- The draft is counted before the model is asked. If the call fails, the count is put back.
- A seat can have only one draft in progress. A second is refused with the message "a draft is
  already on its way".
- The time is added back only to the pending turn the draft was made for. If the game has moved on
  to a new pending turn by the time the model answers, the new turn's countdown is not extended.

The failure is recorded in a review of the multiplayer code dated 2026-10-15.

## 7. The wolves' private talk uses an older, simpler helper

At night the wolves talk among themselves, and a human wolf can ask for a draft there too. That
path does not run the seat's agent. A separate, smaller prompt turns the player's notes into one
line of at most 60 words, and is told to "say only what the notes say". With no notes it writes a
line of its own from what the wolves have said to each other so far. This helper is not given the
seat's role or its private knowledge, and its prompt forbids it from guessing or revealing the role.

A night-talk draft counts toward the same three and has its time added back in the same way,
because both kinds of draft pass through the same counting code. It is not given a `draft_preview`
trace. I did not check whether it is traced in some other way.

This was the first form of the feature for every speaking turn (2026-09-25). On 2026-09-29 the day
speech moved to running the seat's own agent, and the night talk kept the helper.

## 8. How the feature reached its current form

| Date | Commit | Change |
|---|---|---|
| 2026-09-25 | `c8a41e63` | A helper prompt drafts a line from the player's notes. Three a turn, with the wait added back to the countdown. |
| 2026-09-29 | `eea9e995` | A draft with no notes writes a line of its own from the discussion so far. |
| 2026-09-29 | `d9e0bfee` | On a day speech turn the draft runs the seat's real discussion agent on the paused turn's input. The player can steer it with an instruction, the current line and the notebook. |
| 2026-09-30 | `b7517eca` | The time given back for one draft is capped at 20 seconds. A human's line is capped at 700 characters. |
| 2026-10-15 | `7ed36d7e` | The draft is counted before the model call, one draft at a time per seat, and time is added back only to the pending turn it was drafted for. |

The helper prompt of section 7, as it stands today, is given the discussion so far and the list of
living players. It is not given the seat's role, what the seat learned at night, or the note the
agent writes to itself. On 2026-09-29 day speech stopped using the helper and began running the
seat's own agent, which has the role, the night knowledge and the note. The commit messages and
design notes I read do not state the reason for this change, so it is not established here.

## 9. What has been checked

I ran the tests that cover drafting on 2026-12-06 at `dde9b9d4`: 26 passed. They establish these
points:

| Claim | Test |
|---|---|
| A draft with no instruction sends the model exactly the prompt of the real turn, for each of the six roles the test covers | `test_draft_preview.py`. The repository keeps a saved copy of the prompt an AI seat receives; the test compares the draft's prompt with it |
| An instruction adds one message and changes nothing else | `test_preview_with_direction_adds_one_message_and_nothing_else` |
| A draft changes no game state, records no evaluation case and writes nothing to the memory store | `test_preview_commits_and_records_nothing`, `test_a_draft_previews_the_seats_real_turn_and_changes_nothing` |
| A human seat's draft has no deduction lines and no persona voice | `test_the_ai_turn_has_deduction_lines_the_human_draft_does_not`, `test_a_human_seats_draft_gets_no_voice` |
| A notebook that names a seat outside the game is refused | `test_a_draft_refuses_a_notebook_naming_a_stranger` |
| The model's time is added back to the countdown and the turn is capped at three drafts | `test_drafting_credits_the_wait_and_caps_the_turn` |
| A model failure tells the player to type the line | `test_draft_failure_tells_the_player_to_type` |
| The wolves' night talk still rewrites the notes | `test_draft_on_the_pack_talk_still_rewrites_the_notes` |

The frontend has its own tests for the composer and the notebook. I did not run them for this
report.

## 10. What is not established

- **Why day speech moved from the helper to the seat's own agent** (section 8).
- **How often drafts are used.** Each day-speech draft leaves a trace, so the count could be taken
  from Langfuse. No one has taken it.
- **How good the drafts are.** No test or reading compares drafted lines with typed ones, or checks
  whether the agent follows the player's instruction.
- **Whether drafted lines change games.** The server does not mark a sent line as drafted, so the
  game record cannot answer this.
- **The effect of a wrong note.** The agent is told to treat notes as guesses. Whether it does has
  not been tested.
- **Text in the instruction that tries to redirect the agent.** The instruction is free text placed
  in the agent's prompt. The player is steering the agent of their own seat, the agent has no tools,
  and its only output is a line shown back to that player, so what such text can achieve is small.
  No test has tried it.
- **Why the suspect field remains.** The server still accepts a suspect, and the page stopped
  sending one on 2026-10-14.

## Code and records

- Route: `server/routes/games.py::draft_turn` (`POST /games/{id}/draft`); request and response
  shapes in `server/schemas/requests.py` (`DraftRequest`, `DraftResponse`).
- Limits and clock: `server/game/game_session.py::GameSession.draft_line`, with `DRAFTS_PER_TURN`
  and `DRAFT_CREDIT_CAP_S`.
- The agent run: `Agents/nodes/day/actors.py::preview_discuss` and
  `Agents/turn/pipeline.py::preview_agent_action`.
- The function that builds the instruction block (`player_direction`) and the night-talk helper:
  `Agents/turn/drafting_agent.py`.
- The page: `frontend/src/stage/instruments/TurnDock.tsx` and `turn-dock.ts`; the notebook in
  `frontend/src/stage/notebook.ts`.
- The limit failure: `frontend/docs/multiplayer-audit-2026-10-15.md`, finding 4. The clock rule:
  `frontend/docs/seat_continuity.md`, section 4.
- Related: [human-turn orchestration](../session_and_human_turn/report.md) covers how the game
  pauses for a person and resumes.
