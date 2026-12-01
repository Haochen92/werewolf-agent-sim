# Orchestrating the conversation

*Level 2 · [Game design and orchestration](../game_design_orchestration.md) · previous: [Enabling richer strategic interactions](../strategic_interactions/strategic_interactions.md) · next: [Multi-Agent Game Orchestration](../day_and_night/day_and_night.md) · status: page copy drafted 2026-10-26 with the level prompts; for the owner's review.*

## Original drafting brief

This brief records the earlier outline. The 2026-10-27 editorial revision and verification questions
are recorded in the editorial notes (removed 2026-12-01; in git history).

Copied from `../content_plan.md` (removed 2026-12-01; in git history), "Level 2 page briefs", section 2 (condensed); the
plan keeps its copy until the owner moves it.

**Reader question:** when every player is a model call, how does the engine decide who speaks, what gets
published and when the day ends, without the machinery itself becoming evidence the players argue
about?

**Promise:** openings, replies, speaking opportunities, publication filters and closing defences.
Silence is the featured investigation; the voices are a short final subsection.

**Featured story:** silence had three sources, and the largest was invisible (block 126): 367 of 517
passes came from a judge's hold; three passes in a row ended day 1 in 28 of 28 games; on 8 of 96 voting
days a player was never offered a turn. Separating "never offered", "held" and "chose to pass"
redirected the October rebuild, ending in the calibration that made speech the default and moved the
filter after the line (128).

**Subsections:** (1) what a good day needs, and what code decides, the day's flow, about 30 calls a
voting day (117); (2) talk in sequence, vote at once, the five openers, the acceptance study's scope
(118); (3) turn order is computed, not chosen: debts, freshness, the pair cap, sweeps, the stateless
scheduler, the tags, the player_7 / player_9 exchange, the tag numbers with their scopes (119, 120);
(4) silence had three sources (126); (5) the opening round and the investigator-lynch chain (122, 127);
(6) speak by default, filter after the line: the calibration, the volume-knob table, the shipped gate,
why a separate judge, what a held line leaves behind, the readers' scope, the possible Level 3 link
(128, 121, 123); (7) a last word for the most-accused, its effect on votes unmeasured (124); (8) how
players sound (125); (9) how it is checked, and what is not established (129, 130).

**Cross-links:** page 3 (parallel and sequential steps as execution); chapter 2 (what each speaker may
see); chapter 3 (the vote-reason and reply briefs, block 145; the night-1 lot, block 146); Evaluation
(the readers' calibration, hardening task 1b).

**Level 3 (possible, owner to decide):** "Silence calibration: a volume knob, not a filter", beneath
subsection 6.

**Tags:** multi-agent orchestration, dialogue management, event-driven scheduling, output guardrails,
LLM-as-a-judge.

This page's exhibit rows are proposed in the drafting notes, for the owner to merge into
[`../exhibits/source_map.md`](../exhibits/source_map.md).

---

<!-- Drafted 2026-10-26 from the sources listed at the end. Not independently verified. -->

## Page copy (draft)

In a traditional Werewolf game, human players follow the discussion continuously, decide when they have something to contribute, and respond when questioned or accused. The conversation progresses naturally as players react to one another.

An LLM agent, however, only receives a snapshot of the conversation when invoked. It cannot independently decide when to enter a discussion or react to another player's statement without being given a turn. Even when called, it may repeat what others have already said or choose to remain silent despite having useful information to share.

These limitations introduce three responsibilities for the conversation system: determining who speaks next, deciding which contributions should be published, and determining when the discussion should end.

These decisions can also influence the gameplay itself. A player who is never given a turn may be perceived as deliberately staying silent, while a publication filter may prevent an important defence from reaching the other players. The conversation system must therefore balance responsiveness, participation and the quality of contributions while keeping the discussion within a reasonable length.




### Evolution of the design



The first design asked every players to speak simultaneously in each round. This was chosen for it's simplicity and to prevent later speakers from having an informational advantage over earlier ones. Agents were asked to be silent if they have nothing to add (the silence rule), and discussion ended once a daily cap was reached.  

While easy to implement, this simple design had multiple weaknesses. Because everyone responded to the same conversation state, multiple agents often asked the same questions or echoed the same points. The silence rule couldn't effectively prevent this repetition, as agents were unaware of what others were generating the same round. 

The simplest alternative solution was to make everyone speak in predetermined fixed sequence, in either position or random order. However, this could leave accusations unanswered until much later, breaking the natural flow of conversation.

The first part of the solution was a scheduler that combines proactive and reactive speaking opportunities. A small number of players are invited to speak sequentially when no response is outstanding (proactive turns), while every players who have been questioned or accused are given priority and required to respond (reactive turns). This allows the speaking order to adapt to the conversation as it unfolds. Later testing revealed some agents did not get a chance to speak when they need to. This led to the introduction of an opening round and closing defence round, each serving a distinct purpose. 

The resulting design combines parallel and sequential execution, with different speaking rules and publication mechanisms at each stage to balance participation, responsiveness and repetition. 

![A day's conversation in four steps: opening round, opening filter, discussion, closing defence (only if a player has two or more accusers)](../exhibits/discussion_day_flow.svg)


### The Opening Round

In the initial proactive-reactive scheduler design, three players were sequentially offered proactive speaking opportunities at the start of the day or whenever the reactive queue had been drained. Each player could choose to speak or pass based on the silence rule. If all three players passed, the discussion ended.

This design often led to discussions ending prematurely. On the first day, the discussion ended without anyone speaking in 28 of 28 nine-seat test games and 8 of 9 games played on the hosted website. Across 96 voting days, there were eight days on which at least one living player was never offered a turn.

This meant that a player holding useful information might never receive an opportunity to share it. Prioritising players with investigative information would introduce another problem: the speaking order itself could reveal which players held investigative roles.

To address this, an opening round was introduced, in which every living player is given an opportunity to speak before the main discussion begins.

An opening may contain a role claim or counterclaim, a private night result not already published by the morning announcement, or a reasoned challenge to a claim made on an earlier day. Players are instructed to pass if they have nothing to disclose and may strategically choose to keep their information private.

Restricting the types of contributions permitted during the opening round reduces the problem of repetitive dialogue encountered in the initial simultaneous discussion design. Unlike general observations and questions about the game, role claims and private night results are more specific to individual players.

Generating these openings sequentially would introduce unnecessary latency, with a round consisting mostly of passes taking about a minute. Instead, openings are generated in parallel. This also prevents agents from adapting their openings to one another's contributions. For example, an opposing agent cannot wait to see the Investigator's opening claim before constructing its own.

The openings are then presented in a randomly determined order.
### Choosing the next speaker

After the openings, the scheduler picks speakers from the day's transcript. **The first scheduler design** borrowed from the bidding mechanism in Werewolf Arena (Bailis et al., 2024), where agents bid for the next turn according to how urgently they need to speak, and the highest bidder speaks. Collecting a bid from every player before every turn would have added a model call per player per turn. The first draft kept the idea but cut its cost. Code scored each player from the transcript: whether they had been questioned or accused, and how much they had already spoken. Only the one or two quiet players with the highest scores were then asked whether they had a new point to make, and their answer was added to their score. The player with the highest total spoke next.

**Issues with the first design:** In testing, agents could not reliably judge whether their own point was new. And the score made a reply likely but never certain: an accused player was ranked first only when the engine recognised the accusation, and the weights and tier boundaries were set by hand with nothing to calibrate them against, which also made the scheduler's pick hard to explain or test. The current design replaces the score with two fixed routes, and a player who owes a reply always speaks first. The cost is that an urgent point can no longer jump the queue.

**The current scheduler** has two routes to the floor: a reply that is owed, and the open floor. After the opening round, any player who owes a reply is scheduled to speak first. A reply that itself questions or accuses the other player opens a new debt, so two players can keep answering each other. To stop one argument from taking over the day, a player can put the same opponent in debt only twice. The count resets once the pair has left each other alone for as many lines as there are living players. Also, a player owes an opponent at most one reply at a time. If A presses B again before B has answered, B still owes one reply, not two.

**When nobody owes a reply, the open floor provides another route to speak.** A sweep offers turns
in seat order to players who have not spoken today. New questions and accusations are answered
before the sweep continues. This gives quiet players an opportunity without requiring the scheduler
to guess whether they hold useful evidence.

![The scheduler's decisions before each discussion turn: a reply if one is owed, the end of discussion at the cap, otherwise an open-floor turn in sweep 1 or sweep 2; an open-floor line is a voluntary pass, published, or held by the echo gate, and the scheduler then runs again](../exhibits/discussion_scheduler.svg)

**Managing reply obligations**

Alongside its dialogue, each agent generates structured metadata describing its interactions with other players, requiring no additional model call. For each player addressed, the agent identifies the form of interaction (question, response or mention) and its stance (accusation, defence, agreement or neutral). These are separate dimensions because a question can also be an accusation.

A question or accusation creates a reply debt. Players with outstanding debts are prioritised, newest debt first, and multiple debts owed by the same player are grouped into a single turn. Any subsequent tagged interaction with the original speaker clears the debt, regardless of its form. This accommodates tagging errors: in an earlier implementation, a reply incorrectly tagged as a mention left the debt outstanding, causing the same player to be selected seven times consecutively.
A real exchange from an October test game (nine-seat, Flash-Lite, day 2), with the tags each speaker
wrote:

```
player_7 (open floor)            → player_9: question, accusation
  "Checking someone who died on night one is awfully convenient since it can't be cross-checked.
   Player_9, if you're the real investigator, who are you looking at tonight?"
player_9 (reply, owes player_7)  → player_7: response, defence
  "Player_7, I didn't plan for player_1 to get hit by both the wolves and the serial killer on
   night one. It's just bad luck that my first check died right away."
```

Player_9 spoke next because player_7's tags opened a debt, not because a model chose it, and its
prompt said so: "You were directly addressed by player_7. Respond to them this turn." The reply
defends the earlier check but never says whom player_9 will investigate. The scheduler can give a
turn; it cannot make the turn an answer. The [turn-prompt
report](../../../evidence/gameplay/turn_prompt/report.md) explains the wording supplied to the
player.

**Stateless scheduler.** Rather than maintaining a separate scheduling state that tracks outstanding reply debts, completed exchanges and speaking opportunities, the scheduler reconstructs this information from the day's recorded turns before selecting the next speaker.
This avoids inconsistencies between the conversation history and the scheduling state caused by missed or incorrect updates. It also makes the scheduler independently testable: given a constructed transcript, the expected next speaker can be verified without running the game or invoking a model.

This design requires the conversation record to contain all the metadata needed for scheduling. Human players' messages therefore require a separate tagging call, unlike AI-generated messages, which include tags in their structured output.
 ([Adding a human in
the loop](../human_in_the_loop/human_in_the_loop.md)).

**Reliability of speech-act tagging.** Model-generated tags were chosen over text-matching rules following a small comparative evaluation, as they were better able to identify conversational interactions expressed through natural language.

However, the effectiveness of reactive scheduling depends on the accuracy of these tags. If an agent fails to tag an accusation, the scheduler cannot identify the corresponding reply obligation. A preliminary model-based evaluation suggested that missed accusations were a particular weakness, although their frequency has not been established against human-labelled examples.


### Ending discussion

The discussion ends when there are no outstanding reply debts and all eligible proactive opportunities have been exhausted. To prevent discussions from being excessively long, a **global cap** is imposed on the number of published dialogues each day. It is currently capped at 3 x number of living players, with a minium value of 6.

However, immediately terminating the discussion upon reaching the cap could leave accusations unanwered. Instead, all players with existing reply debts are given one final turn to respond without creating new debts.

### Giving Players a closing defence

Inspired by the defence phase in *Town of Salem*, up to two players who has been accused by at least 2 distinct players are given a chance to give a closing speech, ranked by total number of accusors. 
How much this changes voting outcome has not been thoroughly evaluted. 

<!-- Supporting notes (moved out of the page copy 2026-10-28; interview defence, not page text).
Source: ../../../evidence/gameplay/discussion/report.md#decision-18 (the closing defence); the cap and
drain: #decision-19 and #decision-20 in the same report.
- Why most-accused, not an unanswered accusation: the trigger first wanted was an accusation still
  unanswered, but the scheduler lets an accused player reply before the day can end, so those existed
  only on capped days. Most-accused works: in the 28 nine-seat games on the June design, the lynched
  player was among the day's most-accused on 61 of 67 voting days.
- Why the cap drains instead of stopping: a hard stop had left accusations hanging; on the June
  design, every day that ended with one unanswered had hit the cap. The cap is three real lines per
  living player; at the cap each debtor answers at most once more.
- A model summary of the case was the obvious alternative to the code-written line; rejected because
  players take moderator lines as fact. The code line first named the accusers too; a tag can be
  wrong, so since 2026-10-16 it names only who is called.
- A turn for each accused player's top accuser was considered and dropped: two more calls, and one more
  prominent turn for a wolf pushing a lynch.
- Test games (nine-seat, October 2026): the closing ran on 7 of 12 voting days in four games, and the
  defended player was voted out all 7 times.
- Design intent: the accused player's last word before the vote, as in Town of Salem, without a second
  vote. -->



### Managing repetitive dialogue

Giving every player a chance to speak does not make the discussion productive. Agents often repeat a
suspicion, question or argument that is already on the table, and each repeat uses up part of the
day's cap on published lines.

Two things work against this. Each agent's prompt carries a silence rule that tells it when to
speak. Separate model calls then check a finished line before it is published: one check for the
opening round and one for open-floor turns.

#### The silence rule and its limits

The silence rule tells an agent to speak only when it has something new to contribute, and otherwise
to pass its turn.

To test whether agents made that choice well, I took 65 open-floor turns from recorded games. On 25
of them the agent had spoken. On the other 40 it had passed, so I replayed each of those turns with
the same inputs and an added instruction to speak. A separate model then read all 65 lines without
knowing which group each came from. It judged a line worthwhile if the line added a new fact, a new
reading of known facts, or a new question or test, and repetitive otherwise.

| Where the line came from | Judged worthwhile |
|---|---:|
| A turn the agent had passed, replayed with an instruction to speak | 23 of 40 (58%) |
| A turn on which the agent chose to speak | 13 of 25 (52%) |

The two rates are close. An agent's choice to pass or to speak therefore did not separate the turns
on which it had something worthwhile to say from the turns on which it did not.

These labels came from a model, not a person. A second blind pass over the same 65 lines, in which I
decided or confirmed 24 labels and a second frontier model reader gave the other 41, agreed with the first on
whether a line was worthwhile or repetitive for 56 lines. Under the second labels the two rates
above change by one line.

The choice is therefore no longer left to the agent alone. On the open floor the prompt asks for a
contribution, and a separate check judges the finished line.

#### The opening round's filter

As described earlier, an opening may contain only a role claim, a night action or result the table
has not heard, or a challenge to an earlier claim. The restriction is what makes it workable to
write the openings at the same time: general observations written in parallel come out alike, while
claims and night results differ from player to player.

Agents do not always follow the restriction. One model call therefore reads the whole batch of
openings before any is published. It labels the kind of each line, and holds a line that is outside
the three kinds or that only repeats an earlier opening.

The filter judges the kind of statement, not whether it is true. Two players who claim the same
role are both published, because weighing conflicting claims is what the game is about.

#### The open-floor echo gate

An open-floor turn allows more than an opening does: suspicions, deductions, questions and
proposals.

I first tried having each agent rate the novelty of its own line as part of its structured answer.
The ratings were unreliable, so the check became a separate model call that reads the finished
line. This check is the echo gate. It compares the line with the lines already published that day:

| Published | Held |
|---|---|
| A fact the table has not heard | A restatement of an earlier line or of the game record |
| A new reading, with its reason | Agreement with no new reason |
| A question or test nobody has asked | A request that was already made |
| The speaker confirming or denying what was said about them | Filler |

I set the gate's bar on the 65 labelled lines described above:

| Lines the readers judged | Held by the earlier gate | Held by the current gate |
|---|---:|---:|
| Repetitive | 0 of 29 | 10 of 29 |
| Worthwhile | 0 of 36 | 0 of 36 |

The current gate held no line judged worthwhile, and it let 19 of the 29 repetitive lines through.
Under the second set of labels the result is nearly the same: 10 of 28 repetitive lines held, and
none of the 37 worthwhile ones. The gate was tuned on these lines, so the figures describe the
sample it was fitted to, not new games.

Two kinds of line skip the gate. A reply turn is never checked, because letting a questioned or
accused player answer matters more than avoiding a repeat; the same applies to an open-floor line
that answers a player who named the speaker. A human player's line is never held by either check.

A held line stays in the game record, but no prompt shows it, its author's included. The private
note written with it is discarded, and its tags open no reply debt. A player whose line the echo
gate held is not given the open floor again that day.

Both checks publish the line if their model call fails.

The cost is one more model call for each checked line, and most repetition still gets through. I
accepted that to keep the chance of silencing a useful line low.

How the pass instruction was tested and how the gate's bar was set are described in
[Deciding when an agent should speak](silence_calibration.md).

### Giving characters a voice

Each website character gets a short voice instruction in its player's prompt. It describes tone,
such as “Brisk and polite, like a porter on a busy shift: short and practical”, without signalling a
role or side. Batch games run without voices, and human players are not assigned one.

A separate rewrite call was rejected after 19 of 90 rewrites changed something a listener could act
on, even though blind readers preferred the wording in 74 cases. Putting the voice in the original
turn avoids that second transformation. It does not establish that voice instructions leave
decisions unchanged: the frozen-turn comparison was small, whole games also differed in speech
volume, and factual errors in voiced lines have not been counted. The [voice
studies](../../../evidence/gameplay/data/persona_line/README.md) record those comparisons.

### What the checks establish, and where the rules fail

The scheduler's rules are tested apart from their effect: unit tests on hand-written transcripts,
with no model, pin debts opening and closing, freshness, the pair cap and its reset, the sweeps, the
drain and the choice of who gets a closing turn. They show the rules work as written, not that they
make a good day. The tags, opening filter and gate have separate behavioural checks (the opening
filter's, for one, kept 13 real openings and held one planted padding line: a small check, not an
accuracy estimate); whole-game reads supplement those tests. Any revision has to keep three things apart, **getting a turn**,
**publishing a line** and **answering a question**, since one can improve while another gets worse:
the player_9 exchange got a turn and was published, and still did not answer.

What is not established:

- **No standing regression bar.** There are no fixed thresholds for repetition, response
  opportunities, substantive answers or participation under the current design, and today's discussion
  has not been measured against the nine-seat design's.
- **The tags are the weak joint.** A rebuttal that tags nobody opens no debt. In one October test game
  (nine-seat, Flash-Lite, day 3), the accusations against player_7 carried no tags, so every route to
  speak failed together: no reply was queued; its open-floor line, a defence, reached the gate without
  the exemption for answering an accuser and was held as a repeat; a held player is not asked again;
  and no closing ran. Player_7 was voted out as a villager without having spoken that day.
- **Order effects are unmeasured.** A later speaker's advantage and the framing set by early speakers
  have not been quantified; a comparison with seats permuted is the proposed test.
- **The numbers were set by hand and never swept:** two rounds per pair, the reset after a table's
  worth of turns, two sweeps, three lines per player. One shipped wrong: the reset sat at three tables'
  worth instead of one, and was corrected about 20 days later, found on a reading of the code.

**Evidence.**

- [The day discussion: who speaks, when, and when the day ends](../../../evidence/gameplay/discussion/report.md),
  "The problem", "A day today", decisions 1–4, 7–21, "How it was checked" and "What is not
  established".
- [Discussion evidence](../../../evidence/gameplay/discussion_evidence.md), §2.4 (the three sources of
  silence), §7.1 (what the game records say), §7.4 step 8 and §7.5 (the October test games and the
  investigator chain).
- [Silence calibration](../../../evidence/gameplay/data/silence_calibration/README.md), steps 1–5.
- [Voice rewrite study](../../../evidence/gameplay/data/voice_rewrite/README.md),
  [prompted-voice line study](../../../evidence/gameplay/data/persona_line/README.md) and
  [paired voice games](../../../evidence/gameplay/data/persona_voice_games/README.md).
- [June acceptance study](../../../evidence/gameplay/discussion/quality_gate/experiment_log.md).

<!-- Sources for the page copy (drafted 2026-10-26):
Opening: map 117; discussion/report.md "The problem" (the engine decides the rest), decision 15
("they may read the machinery as behaviour"); content plan brief 2 reader question.
Needs and two choices: report "The problem" (four needs; two distinctions); day flow: "A day today"
(closing only if anyone has two accusers: stated in the closing subsection); ~30 calls: "Who decides
what" footnote and discussion_evidence §7.4 step 8 (four games, flash-lite, memory off, "about 30 calls
a voting day"); model gemini-3.5-flash-lite per §7.4 step 8 and §7.3.
Sequence vs concurrent: decision 1 (sound first choice; five openers verbatim; enables, does not
guarantee; cost; acceptance study: 4 vs 8, gemini-3.1-flash-lite, written rubric, unpaired, reader had
built the design, descriptive; tag concurrent-baseline). Lexical echo metric (0.00 vs 0.05–0.06) left
out: the 0.60 threshold misses paraphrase, so it needs a caveat longer than its value here. Parallel
open floor: decision 7 (2026-10-07, seven lines to keep two, tag phase2-parallel-proactive); nine-seat
flash-lite from §7.4 (the step 6 capture predates the step 8 games, same model).
Scheduler: decisions 3 (weighted score, two hard paths), 8–10 (tags, two dimensions, any engagement
discharges; seven times in a row, June), 11 (freshness, pair cap, talk-time penalty replaced, reset),
4 (stateless; human tags), 19–20 (drain; cap 3/player, floor 6; 10 capped June days with an open
accusation debt per §7.1; the cap never reached in four October games, closest day 11 of 12, cut for
length); "Reactive turns" exchange and prompt line verbatim (phase2-step8-game1, day 2); "The sweeps".
Tag numbers: decision 8 evidence (Smoke 1, June, gemini-3.1-flash-lite, 30 frozen cases, 11
disagreements favoured the model; 145/183, 24 missed, 1 added, message-level, judge unchecked;
2026-10-28: owner's wording, counts kept here only; "small comparison" = Smoke 1, "model
review" = the 183-message judge read; the hand-labelled set is
evidence/evaluation/labeling/owner_checks/accusation_tags/, not yet labelled). Quietness "one in eight": §2.4 extrapolates from 25 sampled accusations in
the "behaviour pattern" bucket (about a fifth about silence), hence "a read of sampled accusations". Vote-reason / reply briefs: block 145, chapter 3 (linked to the
turn-prompt report until the chapter 3 page exists).
Three sources: discussion_evidence §2.4 (517 passes, 367 novelty gate, 150 chose, 71%; 25 sampled
accusations, ~1 in 8; 5 of 95 days, keyword search, unjudged) and §7.1 (28 of 28, 8 of 9 website, 8 of
96 voting days); model and date: discussion_evidence closing sources line (gemini-3.5-flash-lite on
Vertex) and report decision 12 (played 2026-09-17); §2.5 (thin talk = one uncontested source; engine
silence not the main cause). Rule sentence: decision 15 ("less than expected"). Mapping to the rebuild:
map 126 ("redirected the October rebuild (the opening round, the sweeps, default speech)"); decisions
16, 20, 13.
Opening: "The opening round"; decision 16, ../../../evidence/gameplay/discussion/report.md#decision-16 (why a round, at once, restricted, allow-list; 13 + 1
offline; 5 of 106); decision 6 (no guaranteed slot for the investigator: priority would single it out).
Chain: decision 17 (2026-10-07, nine-seat, gemini-3.5-flash-lite, three of three, 7-1; three links;
two fixes); §7.4 step 8 (5 of 106, no evil claim). Night-1 lot evidence: block 146, chapter 3.
Gate: "The sweeps" (holds/keeps/exemptions/fails open); low thinking: Agents/turn/echo_gate.py
get_llm_judge("low"), checked 2026-10-26. Separate judge: decision 12 (Smokes 2-4, 20/20 and 20/20,
temperature 0 and 1.0; does not isolate the cause); discussion/experiment_log.md Smokes 2-4
(flash-lite, June).
Calibration: decision 13; silence_calibration/README.md step 1 (162 turns, 16 games = the persona voice
games, Haiku 5.5; 156 lines; four blind Sonnet subagents, one per line, blind to spoken/held/forced;
open-floor pass 40 at 57% = 23; posted open floor 25 at 52% = 13), step 2 (rewrite moved no decision),
step 3 table (pass sentence cut: worth hearing 13/35 → 23/35; D 7/29 → 18/29; total 20/64 → 41/64;
37/24 → 66/62), step 4 (v3 as ported 10/29, 0/36; current bar 0/29, 0/36), step 5 (4 games on the
deals of voices-01..04; 41 of 100 → 54 of 93; 7 held, all restating a line spoken shortly before).
Readers unchecked: map 128, hardening task 1b. "Holds about a third": report "What is not
established". Failed call vs wrong verdict: portfolio-writing-prompt evidence discipline; content plan
page 4 subsection 6. Held line: decision 14 (note dropped; no debt; closing; not re-asked; four
accusers of six; four calls nothing kept); the 2026-10-14 layout change left out (dated history, not
needed to explain the rule).
Closing: "The closing defence"; decision 18 (design intent, Town of Salem; trigger; 61 of 67 (28 June
games); public tags not private reads; code-written line; names dropped 2026-10-16; top-accuser turn
dropped; 7 of 12 voting days, 7 of 7 voted out, effect open); §7.1 (unanswered accusations only on
capped days).
Voices: "The voices"; decision 21; voice_rewrite/README.md (30 lines, three voices, Haiku 5.5
rewriter, blind Sonnet subagents; 74/90; 19/90; gate 1 of 19; drift pair verbatim); persona_line/
README.md (15 frozen Haiku turns judged as 30 voiced-vs-plain pairs, 10 per voice, plus 10
plain-vs-plain pairs; stance 9/30 vs 3/10; the 25-of-30 naturalness preference left out for length);
persona_voice_games/README.md (8 pairs, Haiku 5.5, Brier better 7 of 8; p ≈ 0.07 and the town-wins
figures left out, the plan asks for a lean; 206 vs 246 lines ≈ 19% more). Voices on in hosted games:
server/game/run_config.py persona_voices=True (checked 2026-10-26).
Checks and limits: "How it was checked" (tests/engine/test_scheduler.py, test_sweep.py,
test_closing.py, test_day_rounds.py; four games read in full per version); "When to revisit the
design" (getting a turn / publishing / answering); "What is not established" (no regression bar; tags
weak joint; held-defence case = discussion_evidence §9 item 9, phase2-step8-game1, day 3; order
effects, seat-permuted test; knobs; opening-order sentence, Agents/prompts/game_rules.py line 43
"in an order drawn at random that day", checked 2026-10-26); decision 11 (reset shipped wrong ~20
days, found 2026-06-24). Discussion quality vs nine-seat: gameplay hub problem 2; content plan
"No overclaims". -->
