# Report B, "When a dependency fails": gathered material and narrative plan

*Gathered 2026-11-18 from the U1 note and the dated records. The format is defined in
[../README.md](../README.md). The code was not re-read for this plan: every statement about the
code is taken from the note's Appendix B, which was read against the code on 2026-10-31 and
2026-11-11. The three incident records were read directly.*

Sources, with the short names used below:

- **U1**: [01_resilience_patterns.md](../../_study/engineering_notes/01_resilience_patterns.md)
- **Issues log**: [agentic_ai_encountered_issues.md](../../../docs/agentic_ai_encountered_issues.md), section 1
- **Deploy log**: [deploy_log.md](../../../frontend/docs/deploy_log.md), entries of 2026-10-01, 2026-10-14 and 2026-10-21
- **Page plan**: [content_plan.md](../../../writeup/7_running_in_production/content_plan.md), "Handling dependency failures" and section 6

---

# Part 1: the gathered material

## 1.1 The requirements

1. Every turn of an AI player ends in a legal move, even when the model provider does not answer.
2. A provider that is slow is detected, even when it returns no error.
3. A turn's wait has an upper limit.
4. The lesson store is optional: a fault in it must not stop a game that does not use it.
5. A player who asked for a feature that is unavailable is told so, and is not given a changed game
   without notice.

Requirement 3 is only partly met: each call has a limit, a whole turn does not (decision 11).

## 1.2 The decisions

### Decision 1. A model call that takes too long counts as a failure

| Field | |
|---|---|
| Decision | Each model call in a game gets 30 seconds per attempt and 2 attempts. The day summary gets 90 seconds per attempt. A timeout is treated like a rate limit or a server error: the call has stalled. |
| Chosen over | (a) The first design, in which the rescue model was used only when the primary raised an error. This was the design in place, and it failed. (b) A 60-second limit: **considered at the time**. The issues log says the owner "first asked whether 60 s was safer". |
| Reason | A provider that holds a request raises no error, so a fallback that waits for an error never acts. 30 seconds was accepted because "the worst honest turn measured before the change was 11 s, so 30 s loses nothing". The summary gets 90 seconds because its failure path, the raw transcript, is harmless. |
| Cost | A healthy reply that takes longer than 30 seconds twice is discarded. Nothing limits the turn as a whole (decision 11). |
| Rests on | **Incident**, 2026-09-30. The 30-second value rests on a measurement whose sample size was not recorded. The figure measured since is 10.8 seconds for the slowest 5% of discussion calls across 13 served games (Haiku 5.5). |
| Origin | 2026-09-30, issues log section 1. Commit `c67d47c`. |
| Stage | Deployed 2026-10-01 at `a651988`, but it reached only Gemini's clients. It reached the OpenAI-protocol and Claude clients, the judge and the extractor on 2026-10-21 (`957d0b2e`, deployed at `dd985ebe`). The Mistral client still receives neither value. |
| Where it is written | U1 sections 3.1 and 3.2, Appendix B "How long do I wait" and "Not established"; issues log section 1; deploy log 2026-10-01 and 2026-10-21. |

### Decision 2. A stalled call is retried at one layer only

| Field | |
|---|---|
| Decision | The provider's SDK makes the second attempt. My code does not ask a stalled model again in that turn. The embedding call is the mirror case: zero library retries, and my loop makes up to 5 attempts with waits of 2, 4, 8 and 16 seconds. |
| Chosen over | The state before the incident, which nobody had chosen: the SDK retried up to five times and the framework wrapped that in six attempts of its own, so one call could be sent thirty times. |
| Reason | Retries at several layers multiply. A stalled model has already had its 2 × 30 seconds inside the SDK. |
| Cost | A brief fault that a third attempt would have passed goes to the rescue model instead. |
| Rests on | **Incident**, 2026-09-30 (thirty silent retries). For the embedding call: **judgment**, from the review made while writing U1. |
| Origin | Model calls: 2026-09-30, issues log section 1. Embedding call: commit `999f2a76`, 2026-11-12. |
| Stage | Model calls: deployed. Embedding timeout and single retry layer: committed, **not deployed**. |
| Where it is written | U1 section 3.2 ("The first row is the design decision to remember"), Appendix B "How long do I wait" and "Do I ask again". |

### Decision 3. A failed call is classified three ways, and each kind gets a different answer

| Field | |
|---|---|
| Decision | A **stall** (timeout, 408, 429, 5xx, or a message such as "quota") goes to the rescue model. A **refused key** (401, 403, or a message such as "credit balance is too low") ends the game with the reason. A **wrong answer** (the reply fails to parse, or the rules reject the move) is asked again once on the same model, with the output format enforced where the provider allows it. |
| Chosen over | For the wrong answer: sending it to the rescue model. The deploy log of 2026-10-14 gives the reason for the change: "so the turn stays on its own model instead of going to the rescue". No alternative is recorded for the other two kinds. |
| Reason | Asking again helps only when the next attempt can differ. A slow provider may recover, but not within this turn. A refused key fails every later turn too. A model that broke the format may get it right when asked again. |
| Cost | The classification reads error messages, which providers can reword. On 2026-09-30 a capacity problem arrived as a 429 "resource exhausted", which reads like a quota error (U1 section 3.2). |
| Rests on | **Judgment.** The wrong-answer retry followed a case with json_mode seats (Haiku, Luna); the deploy log names the seats and gives no incident detail. |
| Origin | Stall classification: 2026-09-30. Wrong-answer retry with the format enforced: deployed 2026-10-14 at `7f508c4d`. Refused key: not found in the records read for this plan. |
| Stage | Deployed. |
| Where it is written | U1 section 3.2 (the three-row table), Appendix B "Do I ask again"; deploy log 2026-10-14. |

### Decision 4. A stalled turn goes to a rescue model that runs on the same credential

| Field | |
|---|---|
| Decision | Each model in the catalogue may name a rescue model. A stalled turn goes to it for one call, with its own 2 × 30 seconds. In the seed catalogue every rescue comes from the model's own provider, because it must run on the game's key. |
| Chosen over | (a) Moving the served game from Vertex to the provider's Developer API: **considered at the time** and not adopted, because it was unclear whether the trial credits covered it (issues log). (b) Telling the viewer that a turn ran on the rescue model: a transcript notice was offered at the time and not built. (c) A rescue from another provider: **listed in the note**; the planning outline said "from another provider", and U1's Appendix B corrects it. |
| Reason | For the first pairing (`gemini-3.6-flash` to `gemini-3.5-flash`): "a different family and quota pool, stable GA, so it is a genuine rescue and not the same pool under another name". |
| Cost | A rescue from the same provider can share the provider's outage. The game's behaviour changes with the model, and the viewer is not told. |
| Rests on | **Incident**, 2026-09-30, for having a rescue at all. The pairing for each model: **judgment**. |
| Origin | The rescue existed before 2026-09-30 and never fired in that incident. Its date of first introduction was not looked up. |
| Stage | Deployed. |
| Where it is written | U1 section 3.2 "What do I do instead", Appendix B "What do I do instead"; issues log "How it was settled" and "What to know". |

### Decision 5. The house's default model has no rescue

| Field | |
|---|---|
| Decision | Claude Haiku 5.5, the only model a house-paid game uses, has no rescue model. A stalled turn in a house game goes straight to the safe default (decision 8). |
| Chosen over | Sonnet 5.5 as its rescue. The issues log's update of 2026-10-22 says the default model has "Sonnet 5.5 as its rescue", which contradicts the catalogue. The page plan flags this contradiction. |
| Reason | The catalogue says only "No rescue (owner 2026-10-12)". The page plan connects it to the rule that Sonnet is never a player model. **The owner's reason is not written in a record.** |
| Cost | The most common kind of game has only the second attempt and the safe default. The breaker (decision 7) does nothing in a house game, because it acts only when a rescue exists. |
| Rests on | **Judgment** (an owner ruling). |
| Origin | 2026-10-12, a note in the catalogue's seed data. |
| Stage | In the seed catalogue. Whether the live catalogue table matches the seed was not checked (U1, "Not established"). |
| Where it is written | U1 section 3.3 gap 3, Appendix B; page plan section 6 item 1. |

### Decision 6. A player can add a second company's key, and that company's model becomes the rescue

| Field | |
|---|---|
| Decision | A player who brings a key may save a key for a second company. The game's rescue then runs on that company's backup model with that key. |
| Chosen over | Not recorded. |
| Reason | The deploy log records it as part of "the rescue hardening after game `e45eda20`". It gives a rescue that fails for different reasons from the primary; that reasoning is U1's (Part 2, "Fallback to a different model"), not the deploy log's. |
| Cost | A second secret to protect. The key handling belongs to report E. |
| Rests on | **Incident**, 2026-10-21 (game `e45eda20`). |
| Origin | 2026-10-21, commits `9f350ea5` and `275cb357`. |
| Stage | Deployed 2026-10-21 at `dd985ebe`. |
| Where it is written | U1 Appendix B "What do I do instead"; deploy log 2026-10-21. One line in this report, with a pointer to report E. |

### Decision 7. A breaker per game counts stalls in a row

| Field | |
|---|---|
| Decision | Each game counts its stalled turns in a row. After 2, every turn of that game starts on the rescue model for 300 seconds. Then the primary gets one try; a good answer clears the count, and a stall reopens the breaker. |
| Chosen over | One breaker per provider or per model, and one per key: **listed in the note**. No record shows these were weighed on 2026-09-30. |
| Reason | Each game can run on its own model and its own player's key, so one game's quota trouble says nothing about another's. My code cannot reliably tell a provider-wide shortage from one key's limit, and a breaker per game is never wrong about whose trouble it is. It counts stalls in a row, not a rate, because a game makes too few calls per minute for a rate to mean anything. It routes to the rescue and never fails fast, because an AI player has nobody to hand an error to. |
| Cost | When a model is overloaded for every game, each game learns it separately, at two stalled turns each. The one test turn after the cooldown is a real player's turn and can wait up to a minute. |
| Rests on | The form and the low threshold: **judgment**. The values 2 and 300: **default**. U1 says "300 seconds fits that, but no record says how it was chosen". |
| Origin | 2026-09-30, issues log section 1. Commit `c74284c`. |
| Stage | Deployed 2026-10-01 at `a651988`. |
| Where it is written | U1 section 3.2 "When do I stop asking" (the fullest reasoning in the note), Part 2 "Whose failures does the breaker count?", Appendix B. |

### Decision 8. When the rescue fails too, the turn takes a safe default

| Field | |
|---|---|
| Decision | A discussion turn becomes a pass, recorded as a technical pass and not as the player choosing silence. A vote or a wolf kill takes a random legal target. A night action takes the role's "do nothing" option, or a random legal target when the role has none. An unwritten day summary becomes the raw transcript. |
| Chosen over | Failing the turn, or ending the game: **listed in the note**. |
| Reason | The game needs a legal move to continue, and a phase such as a vote cannot finish without a target. |
| Cost | A random vote or kill can change who wins. No record counts how often a safe default is taken. |
| Rests on | **Judgment.** |
| Origin | Not looked up. The mechanism belongs to the write-up's chapter 1. |
| Stage | Deployed. |
| Where it is written | U1 section 3.2, Appendix B. One paragraph in this report. |

### Decision 9. The helper calls around a turn follow the same stall rules

| Field | |
|---|---|
| Decision | The situation summary (which describes a player's position so lessons can be looked up) and the echo check (which judges whether a discussion line adds anything) count a stall and skip the primary while the breaker is open. |
| Chosen over | The state before, which nobody had chosen: these calls did not take part in the breaker. |
| Reason | Without it, a turn could stall on a helper call after the turn's own model had been moved to the rescue. |
| Cost | While the breaker is open the echo check is skipped and the line is kept. |
| Rests on | **Judgment**: found by reading the code for U1, not by an incident. Two tests are named and were run. |
| Origin | Commit `d0ed20c5`, 2026-11-12. |
| Stage | Committed, **not deployed**. |
| Where it is written | U1 section 3.2 "The calls around the turn", Appendix B "Longer paths"; [improvements.md](../../_study/engineering_notes/improvements.md), Done table. |

### Decision 10. The lesson store is treated as optional: refused clearly at creation, skipped silently during a game

| Field | |
|---|---|
| Decision | A game with memory switched on is refused with a 409 and a reason when the store is not ready. A game with memory off never touches the store. During a game, a lesson lookup that fails is skipped and the turn is played without lessons. The store's index carries the name of the embedding model that built it, and a mismatch makes the store not ready. |
| Chosen over | The state before, which nobody had chosen: every game rebuilt a file store at start, so a fault in the store failed every game. |
| Reason | A player who asked for memory should be told it is unavailable. Ending a running game over one failed lookup would cost more than playing one turn without lessons. |
| Cost | During a game the player cannot tell that a turn was played without lessons. |
| Rests on | **Incident**, 2026-10-14: every request to create a game failed with a 500. |
| Origin | 2026-10-14, deploy log. The deploy log calls the fix "the store swap ruled in July"; the July record was not read for this plan. The page plan cites commit `923fc968`. |
| Stage | Deployed 2026-10-14 at `344b9e58`. Checked after the deploy with one memory-on game (`2f19d908`). |
| Where it is written | U1 section 3.4, Part 2 "What happens when a soft dependency is down?", Appendix B "The soft dependency"; deploy log 2026-10-14. |

### Decision 11. The embedding model is served from two named hosts, in a fixed order

| Field | |
|---|---|
| Decision | Embedding requests go to Nebius, then DeepInfra, and to no other host. |
| Chosen over | Letting the routing service pick any host. A third host was excluded because it serves a reduced-precision version of the model. |
| Reason | Vectors from different hosts differ slightly, and the lookup compares vectors against thresholds. |
| Cost | Two hosts instead of many. |
| Rests on | **Measurement**: the two hosts' vectors for the same 10 sentences had a cosine between 0.99723 and 0.99790 (a one-off probe of 8 requests on 2026-11-11; its script and results were not kept). The migration log of 2026-10-12 gives "about 0.998". |
| Origin | 2026-10-12, [the v8 memory log](../../memory_system/v8/experiment_log.md). |
| Stage | Deployed. |
| Where it is written | U1 Part 2 (last paragraphs), Appendix B "The embedder's two hosts". One paragraph in this report. |

### Decision 12 (chosen, not built). A limit on the whole turn

| Field | |
|---|---|
| Decision | Lower the limits for the two helper calls, and check the clock between calls so that a turn past its budget takes the safe default. |
| Chosen over | Rewriting the engine as async code with a real deadline, and lowering every timeout. All three are compared in U1 section 3.3. |
| Reason | The helper calls have a harmless fallback. A rewrite of working code costs more than the gap justifies. Lowering every limit would turn some healthy slow replies into passes and take away the house games' second attempt. |
| Cost | A clock check cannot stop a call that is already running, so the limit is the budget plus one call. |
| Rests on | **Judgment**, with arithmetic from the code: a turn where every model stalls takes 120 to 240 seconds with memory off and five to six minutes with memory on. None of these is a measurement. |
| Origin | U1 section 3.3 gap 1, written 2026-11-11. |
| Stage | Chosen, **not built**. |
| Where it is written | U1 section 3.3. |

## 1.3 Incidents and measurements

| Date | What happened | Record | Supports |
|---|---|---|---|
| 2026-09-30 | One AI player's turn took 301 seconds, 282 of them inside the retrieval call. The provider held requests for minutes and then returned a 429. Two libraries retried silently, up to thirty sends, so no error reached the code that picks the rescue model. | Issues log section 1 | Decisions 1, 2, 4, 7 |
| 2026-10-14 | Every request to create a game failed with a 500, memory on or off. A change of embedding model had made the stored index stale, and each new game tried to rebuild it. | Deploy log 2026-10-14 | Decision 10 |
| 2026-10-21 | In game `e45eda20` a DeepSeek client waited its SDK's 600 seconds per try, three tries, before the rescue was asked. The 30-second limit had reached only Gemini's clients for three weeks. | Deploy log 2026-10-21 | Decisions 1 (its reach), 6 |
| Before 2026-10-01 | "The worst honest turn measured" was 11 seconds. The games and turns behind it were not recorded. | Issues log section 1, note of 2026-10-26 | Decision 1, weakly |
| By 2026-10-26 | Across 13 served games on Haiku 5.5, the slowest 5% of discussion calls took 10.8 seconds. | `frontend/docs/stage_fit/`, cited in the issues log; not re-read | Decision 1 |
| 2026-11-11 | A probe of 8 live requests compared the two embedding hosts. The script and results were not kept. | U1 Appendix B | Decision 11 |

## 1.4 Holes: questions for the owner

1. **Why does the house model have no rescue?** The catalogue records the ruling and its date, not
   the reason. Is it the rule that Sonnet is never a player model, the cost, or both?
2. **The issues log's update of 2026-10-22 says the default model has Sonnet 5.5 as its rescue.**
   The catalogue says it has none. Should the log get a dated correction note?
3. **How were 2 stalls and 300 seconds chosen?** No record says. The report would call them
   defaults that have not been checked against data. Is that accurate?
4. **How often does a turn stall, get rescued, or take the safe default?** Nothing counts these, so
   the report cannot say whether the design has been used since 2026-10-01, apart from the one game
   on 2026-10-21.
5. **Does the live catalogue table match the seed?** U1 did not read the table. One read-only query
   would settle it.
6. **Three items are committed and not deployed**: the embedding timeout, the single retry layer
   for embeddings, and the helper calls' stall handling. The report has to describe either the
   deployed server (`2ecec0cc`) or the current code. Which?
7. **The 2026-11-11 probe of the embedding hosts left no script.** Its numbers can be cited as a
   one-off check, not reproduced. One case was not exercised: whether a request moves to the second
   host when the first refuses it with a 429.
8. **The Mistral client receives no time limit.** U1 did not check whether any current
   configuration uses it.
9. **Not looked up for this plan:** when the rescue model was first introduced, when the
   refused-key rule was added, and the July ruling on the store swap.

---

# Part 2: the proposed narrative

## What the report establishes

A dependency that fails must end in a bounded outcome that the design chose in advance. In this
system the failures that did damage raised no error, so each had to be made detectable first.

## The order, and why

The note tells this subject by concept: wait, retry, stop, do something else. The report tells it
by date, because here the history is real and short. Four dated events produced ten of the twelve
decisions, and each event exposed a hole left by the fix before it. That sequence is what the note
does not give: the note's body tells only the first event, and the other three sit in its appendix
or in the Done table.

| Section | What it says | Decisions |
|---|---|---|
| Header | The deployed commit, the committed items not yet deployed, and the date reviewed | |
| 1. The design today | A stalled turn from start to finish, as one timeline of about ten lines, with a pointer to U1 section 3.2 for the detail | |
| 2. What this part must guarantee | The five requirements, and that the third is only partly met | |
| 3. 2026-09-30: a turn held for 301 seconds | The hang, why the existing rescue never fired, and what was built: a time limit that counts as a failure, one retry layer, the hand-over to the rescue, the breaker per game. The alternatives weighed that day (60 seconds; the Developer API) | 1, 2, 4, 7 in full |
| 4. 2026-10-14: an optional store failed every game | The outage, and the rule built from it: refuse clearly at creation, skip silently during a game | 10 in full; 11 in one paragraph |
| 5. 2026-10-21: the limit had not reached every client | The game that waited 600 seconds a try, the three weeks the gap was open, and what closed it. The player's backup key in one line, pointing to report E | 1 (its reach) in full; 6 in one line |
| 6. 2026-11-11: found by reading, not by failing | The helper calls and the embedding call did not follow the rules. Fixed and committed, not deployed | 9 and the embedding half of 2, briefly |
| 7. Decisions without an incident | How failures are classified; the safe default; the house model has no rescue | 3 and 5 in full; 8 in one paragraph |
| 8. What is established and what is not | One row per requirement: the support behind it (code read, test run, incident, deployed and observed once) and what is missing | |
| 9. Limits and open items | No limit on a whole turn, with the fix chosen and not built; nothing counts stalls; no watchdog for a hang outside a model call; the embedding hosts' failover untested | 12 |
| 10. Records | Links | |

## What is told in full and what gets one line

Told in full: decisions 1, 2, 4, 5, 7 and 10. They are the ones a reader can question ("why 30
seconds", "why per game", "why does the default model have no rescue") and the ones the write-up
page states.

One paragraph or one line: decisions 3, 6, 8, 9 and 11. Decision 6 belongs to report E, decision 8
to chapter 1 of the write-up, and decision 11 to the memory records.

## What the report adds beyond the note

A moderate amount, about one page of new material:

- **The sequence of four events.** The note organises by concept, so the reader does not see that
  the limit of 2026-10-01 covered one provider's clients until 2026-10-21. The page plan asks for
  exactly this to be told as "caught and fixed".
- **Alternatives that were weighed at the time.** Three are in the issues log and not in the note:
  the 60-second limit, the Developer API, and the notice to the viewer.
- **The stage of each item**, which the note gives in one line of its appendix.
- **The house model's missing rescue as a decision with an owner and a date**, where the note lists
  it as a gap.

Everything else (the mechanism, the numbers, the gaps, the support for each claim) is already in
U1. A page writer could build the page from U1 and the issues log without this report. The report
would save that writer the reading of three deploy-log entries and the appendix.
