# Evaluation coverage by component

*Compiled 2026-11-30. A companion to [report.md](report.md), which is organised by method. This page is
organised by component: for each model call and each piece of evaluated code, it follows the evaluation
from the objective to the checks on the measurement.*

**How this page was made, and how far to trust it.** The day summariser's block was written from its
design report and the old judge's record. Every other block was compiled by model readers from the
reports named under "Sources", and was not re-verified against logs or raw data. Numbers are copied as
those reports give them. "Not found" means the reports read do not say; it does not mean the work was
not done. Where the records disagree, the disagreement is listed at the end of the page and left
unresolved.

**The game has two versions.** The nine-seat game ran until July 2026 and the ten-seat game has run
since October 2026. A result from one does not automatically hold for the other, so each block says
which version a result belongs to where the record does.

## The eight elements

| Element | The question it answers |
|---|---|
| **A. Objective** | What is the component for? |
| **B. Definition of good** | What are the written criteria for a good output, and where did they come from? |
| **C. Constraints** | Which pass-or-fail requirements (format, cost, speed) were checked, and was a rate measured? |
| **D. Cases** | Which inputs was it evaluated on, how many, and how were they chosen? |
| **E. Instrument** | What does the scoring: code, an LLM judge, a model reader, a person? |
| **F. Instrument checked** | Was that instrument itself validated, and against what? |
| **G. Comparison design** | How were versions compared, and was run-to-run variation measured? |
| **H. Tested by its use** | Was the component's effect on later decisions or play measured, or only the component alone? |

## At a glance

"Yes" means the records cover the element; "partly" means they cover it with a stated gap; "no" means
the records say it was not done, or say nothing.

| Component | A. Objective | B. Good defined | C. Constraints | D. Cases | E. Instrument | F. Instrument checked | G. Comparison | H. Tested by use |
|---|---|---|---|---|---|---|---|---|
| A player's turn | yes | yes | yes | partly | yes | partly | yes | partly |
| Day summariser | yes | partly | partly | partly | yes | partly | partly | partly |
| Echo gate | yes | yes | partly | yes | yes | partly | yes | partly |
| Opening filter | yes | yes | partly | partly | yes | no | no | no |
| Addressing classifier | yes | partly | partly | no | no | no | no | no |
| Memory search query writer | yes | yes | partly | yes | yes | partly | partly | partly |
| Extraction | yes | yes | yes | partly | yes | partly | partly | no |
| De-halo pass | yes | yes | yes | partly | yes | no | partly | no |
| Decision tagger | yes | yes | yes | yes | yes | partly | not needed | no |
| Dedup decision and point dedup | yes | yes | partly | yes | yes | partly | partly | partly |
| Strategy synthesis | yes | yes | yes | partly | yes | no | partly | no |
| Reranker (off by default) | yes | partly | no | partly | yes | partly | partly | partly |
| Deduction engine | yes | yes | partly | yes | yes | yes | partly | partly |
| Prompt builder and leak checks | yes | yes | yes | yes | yes | yes | partly | no |
| Play scores | yes | yes | not needed | yes | yes | partly | partly | partly |
| Judges, the labelling panel and model readers | yes | yes | partly | partly | yes | partly | partly | no |

**What the table shows.** Every component has a stated objective and an instrument, with one exception:
the addressing classifier was never evaluated. The two weakest columns are F and H. On the ten-seat game
almost no instrument has been checked against a person, and for most memory components the effect on
play was never measured. The components checked most completely are the two pieces of code with a
computable right answer: the deduction engine and the prompt builder.

---

## Playing

### A player's turn

- **A. Objective.** The turn produces a line, a vote or a night action, plus a private note and role
  guesses. Players should use the available facts correctly while reasoning about hidden roles.
  Deliberate deception is part of the game.
- **B. Definition of good.** A factual error is a statement the game record contradicts, or reasoning
  that depends on something false. For moves, the rules define a good move: on ten seats, the owner's
  table rating each kind of turn good, neutral or bad, written before any data; on nine seats, scores
  picked by checking them against winning (48 tried, 11 kept). Role guesses are scored by Brier score
  against the true roles. No record says how the factual-error categories were chosen, and the private
  note has no written criteria of its own.
- **C. Constraints.** The format check requires that the reply parses, fills the field the game acts on,
  names a listed player and carries the role guesses (27–170 calls per mode). Unenforced `json_mode`
  failed about once in 400 calls. Haiku turns took a median of 5.4 s, against a 30 s request budget.
- **D. Cases.** A census of 50 nine-seat games gives the only error rate (68 of 2,292 public messages).
  The nine-seat test set has 129 cases, day turns only, mostly the screening model's own failures. Ten
  seats: pinned failure turns, 16 vote turns sampled 10 times each, and 78 games for the play scores.
  There is no ten-seat error rate.
- **E. Instrument.** Code (legal targets, votes and grades against the true roles, Brier score, the
  census screen); LLM judges (the census reader and the expectation judge); blind model readers; the
  owner playing and reading games.
- **F. Instrument checked.** The nine-seat census reader: the owner read 90 flags, precision about 0.8;
  10 of 12 verdicts upheld; re-judging moved totals by 1–2 of 267. The current default judge model has
  no person's check. Every ten-seat expectation-judge verdict was read by hand. The model readers were
  never checked against a person.
- **G. Comparison design.** The same frozen cases and the same judge, with paired tests (for example 82
  → 27 of 267, 36 better and 4 worse). Run-to-run variation was measured: two runs of the same setting
  gave 10% and 16%, and one case swung from 8 of 10 to 1 of 10. Arms ran in one sitting, sometimes
  shuffled.
- **H. Tested by its use.** Partly. The stronger model's gain was smaller in 6 whole games than on
  frozen turns. Play scores were correlated with winning (nine-seat 50 and 180 games; ten-seat 78). A
  frozen turn stops at the response, and the one-day replay has been built and run once.
- **Sources.** [factual_errors](factual_errors/report.md); [metrics](metrics/report.md) §2–4, §6;
  [turn replays](evaluation_scopes/turn/report.md) §1, §2, §4;
  [sampled reads](labeling/sampled_reads/report.md) §3–4; [model_admission](model_admission/report.md)
  §1–3; [llm_judge](llm_judge/report.md) case 1.

## Running the game

### Day summariser

- **A. Objective.** It stands in for a past day in every later prompt and keeps each prompt a bounded
  size. It records what was said and never judges whether it is true.
- **B. Definition of good.** Defined by categories: accusations with their reasoning and defence, role
  claims, retractions and stated plans. The records do not say how the categories were chosen; they were
  not derived from what players cite when they vote.
- **C. Constraints.** A reply that breaks the schema is retried with the schema enforced; if every
  attempt fails the day is stored as the raw transcript. No failure rate is reported. The transcription
  design made stored summaries 55% shorter; no size target was set.
- **D. Cases.** Nine seats (May): 18 transcript and summary pairs, chosen as available and not balanced
  by difficulty. Ten seats: each summary that went wrong, frozen and replayed 5 samples a case; 6 days
  from two games for the stronger-model test; ten audited games. There is no error rate for today's
  prompt on today's model.
- **E. Instrument.** An LLM rubric judge scoring 1–5 (May; it now scores sections the summary no longer
  writes); code checks on the structured fields; a stronger model judging each summary against the
  transcript and the record (October).
- **F. Instrument checked.** The May judge was never checked against human labels or a second judge, and
  its scores bunched between 4.4 and 5.0. The claim-ledger code has unit tests. No calibration is
  recorded for the October judge.
- **G. Comparison design.** Paired comparisons on a fixed bench of frozen moments (24 cases better and
  14 worse, p = 0.14; then 11 better and 11 worse). Judge variation was never separated from generation
  variation.
- **H. Tested by its use.** Partly. The players' own errors when reading the summary were measured on
  the bench. No comparison has given players the full earlier discussion in place of the summary, and no
  whole-game comparison exists.
- **Sources.** [`extraction/day_summary/report.md`](../extraction/day_summary/report.md) §1, §4, §6, §8;
  [llm_judge/day_summary.md](llm_judge/day_summary.md).

### Echo gate

- **A. Objective.** Holds back an open-floor line that adds nothing, so the table hears each point once.
  It judges whether a line is new, never whether it is true.
- **B. Definition of good.** Hold: a restatement, agreement with no new reason, a repeated request,
  filler. Keep: a new fact, the speaker's own reading with its reason, an unasked question. Source: the
  owner's ruling of 2026-10-18, built on the four kinds the readers used in the silence calibration.
- **C. Constraints.** On an error the line is kept. One extra call per open-floor turn, at low thinking.
  No failure rate and no added delay were recorded.
- **D. Cases.** 146 nine-seat lines (2026-10-07); 65 ten-seat open-floor lines from 16 games, drawn by
  seed; 4 ten-seat games. The gate is never called on a day's first line.
- **E. Instrument.** The gate is an LLM classifier on the players' model. It was checked by four blind
  model readers, one reader per line, and its holds were read by hand.
- **F. Instrument checked.** In the reports, the readers were never checked against a person. An
  assisted owner check of the same 65 lines was scored on 2026-11-28 and is not yet written into the
  labelling report: the gate agreed with the labels on 72.3% and the readers on 81.5%, both below the
  acceptance bar. Most of those labels were proposed by the assistant, with a per-item record in
  `labeling/owner_checks/echo_gate/human_provenance.json`.
- **G. Comparison design.** The same 146 lines under three prompt versions (held 29% → 27% → 18%); the
  same 65 lines across bars and thinking levels; two runs of one version (5 and 8 held) show the
  run-to-run variation; before and after games on the same four deals.
- **H. Tested by its use.** Partly. In 4 games, open-floor turns spoken rose from 41 of 100 to 54 of 93,
  and all 7 held lines were restatements. The effect on players' reasoning was not measured.
- **Sources.** [llm_judge](llm_judge/report.md) case 2; [`gameplay/discussion/report.md`](../gameplay/discussion/report.md)
  decisions 12–14; `gameplay/data/silence_calibration/README.md`; `Agents/turn/echo_gate.py`;
  `labeling/owner_checks/echo_gate/`.

### Opening filter

- **A. Objective.** One call labels each simultaneous opening line by kind. Only claims, the speaker's
  own night action or result, and challenges are published; deductions, advice and padding are held.
- **B. Definition of good.** The allowed kinds above; a repeat that is not a claim is held. Source: the
  game's rules for an opening round.
- **C. Constraints.** On an error or a missing verdict the line is kept. A human's line is never held.
  One call per opening round. No failure rate or delay recorded.
- **D. Cases.** 13 real openings from two test games plus one planted padding line; the 7 lines it held
  in 16 ten-seat games, from before its fix of 2026-10-18. Nothing since the fix.
- **E. Instrument.** An LLM classifier; since the fix, code overrides its label when the speaker's own
  structured fields state a night action or a named claim. Checked by blind model readers and one
  offline run.
- **F. Instrument checked.** No. The readers were never checked against a person, and no owner-check
  packet exists for the filter.
- **G. Comparison design.** None recorded. Re-running the fixed filter on the lines the readers already
  labelled is proposed; no runner exists for it.
- **H. Tested by its use.** Not measured separately. Before the fix, readers judged 6 of the 7 held
  lines worth hearing.
- **Sources.** [llm_judge](llm_judge/report.md) case 2; [`gameplay/discussion/report.md`](../gameplay/discussion/report.md)
  "The opening round", decision 16; `Agents/turn/round_filter.py`.

### Addressing classifier (human seats)

- **A. Objective.** Tags whom a human's message addresses, with its form and stance, so that human
  speech drives the reply order the same way an AI seat's own tags do.
- **B. Definition of good.** Form (question, response, mention) and stance (accusation, defence,
  agreement, neutral), defined in the prompt and set by design to match the agents' tags. No other
  criteria found.
- **C. Constraints.** On an error it returns no tags. Code drops targets that are off the roster, the
  speaker, or duplicates (unit tests). No failure rate, cost or delay recorded.
- **D. Cases.** None. It was never evaluated.
- **E. Instrument.** None for meaning. Unit tests with fake models cover the error path and the roster
  filter only.
- **F. Instrument checked.** Not applicable.
- **G. Comparison design.** None.
- **H. Tested by its use.** Not measured. Proposed: draw human messages from website games into an owner
  check.
- **Sources.** [llm_judge](llm_judge/report.md) case 3; [`gameplay/discussion/report.md`](../gameplay/discussion/report.md)
  "Reactive turns"; `Agents/turn/addressing_agent.py`.

## Building and serving memory

### Memory search query writer

- **A. Objective.** The seat describes its situation in the same structured fields that stored lessons
  use, from only what the seat can know, so that the search matches the two.
- **B. Definition of good.** Describe the board and never give advice; write in the seat's own voice;
  add a second situation only for a separate decision. These rules came from the May labelled tests and
  the May model comparison.
- **C. Constraints.** A bad reply is retried once, then a generic query is used; one such fallback
  occurred in 20 demo games, and no rate is given. Lookups were 20–28% of game cost on one model and
  about 40% on Haiku, not re-measured since the cache fixes. Delay: not found.
- **D. Cases.** Nine seats (May): 15 frozen cases for the model comparison; 20 owner-labelled cases (340
  labels, 6 fairly scorable) for the ranking test. Ten seats: 96 of 352 lookups from 7 games, stratified
  by model, role and phase.
- **E. Instrument.** An LLM pairwise judge and a rubric judge (May); a ranking score against human
  relevance labels; four model readers (ten-seat); a code audit of the numbers the model wrote; unit
  tests.
- **F. Instrument checked.** Partly. The 20 cases were labelled by the owner. The pairwise judge has no
  reference answers. The 108 extra labels came from a model and were never checked by a person. The
  ten-seat readers were never checked against a person.
- **G. Comparison design.** Prompt versions were scored on the same labels. One artifact was caught: a
  new query returns results nobody labelled, which count as irrelevant. The pairwise judge alternated
  order but generated and judged in one pass. No measure of run-to-run variation found.
- **H. Tested by its use.** Partly. Retrieval was measured: the ranking score, and lesson fit of 15% →
  24–27% on the same 96 lookups (approximate, because the readers differed). Effect on play is not
  established.
- **Sources.** [`extraction/situation_summary/report.md`](../extraction/situation_summary/report.md)
  §3–7; [llm_judge](llm_judge/report.md) case 6; [`memory_system/v8/experiment_log.md`](../memory_system/v8/experiment_log.md).

### Extraction

- **A. Objective.** Turns a finished game into observations: one move, its board and its effect, seen by
  the role that made it. It is the write side of memory.
- **B. Definition of good.** No seat ids; the role's own move; keep only what the record supports; a win
  is not credit; situation fields describe the board, not advice. The naming rule came from a seat-id
  count, and "a win is not credit" from the outcome-bias finding.
- **C. Constraints.** A script counts seat ids in the text: 1 of 872 observations on one model, 18 of
  1,405 on a second, 74 of 146 on a third, which was ruled out. A reply that fails validation is
  retried, and a call that still fails is recorded as missing. Cost: about $0.55 or $0.95 a game,
  depending on the model.
- **D. Cases.** Nine seats (May): 48 games for the judge; 5 games for the per-role study. Ten seats
  (October): one smoke game (43 observations) and two pilot games (66 observations) read for facts; 40
  games for the seat-id counts and the outcome-bias measurement.
- **E. Instrument.** Code counts; an LLM rubric judge scoring 1–5 (May); single readings by one model
  reader for factual errors; a manual read that decided the per-role design.
- **F. Instrument checked.** Partly. The judge was corrected against its design intent, never against
  human labels. Two faults in the judge were found and fixed, after which its scores bunched (grounding
  4 of 5 on all 48 games). A manual read overturned the recall measure.
- **G. Comparison design.** Per-role against single call on the same 5 games (the judge preferred
  per-role in 16 of 20 pairings). Model comparisons used the same game and fixed prompts. A backend
  change made absolute scores incomparable.
- **H. Tested by its use.** No. The record says: "No measurement links observation quality to how
  memory-on agents play", and extraction alone was never isolated.
- **Sources.** [`extraction/post_game/report.md`](../extraction/post_game/report.md) §3–6;
  [llm_judge/extraction.md](llm_judge/extraction.md); [llm_judge](llm_judge/report.md) case 5.

### De-halo pass

- **A. Objective.** A model re-reads each verdict against the game record and rewrites a verdict the
  record does not tie to the move, so that verdicts stop following who won. It changes only the verdict
  word.
- **B. Definition of good.** Keep the verdict when the record links the move to its effect; change it to
  "unclear" when the outcome merely followed; flip it only when the move worked against the player's own
  side. The criteria trace to the owner's case study of the outcome bias.
- **C. Constraints.** About $0.006 a game. It revised 25–29% of verdicts across three extraction runs.
  Four of 12 seeding games hit the output limit and were cut off; the limit was raised and the games
  redone. No failure rate since.
- **D. Cases.** Model choice: one ten-seat smoke game, 40 observations. Effect: 1,472 observations from
  40 ten-seat games, and 482 night and vote observations from 19 games.
- **E. Instrument.** The model was chosen on one reader's marks. The effect was measured by code: the
  verdict against a rule-based grade of the move and whether the side won.
- **F. Instrument checked.** No person checked the pass. The rule grade is a proxy; its rows are
  unit-tested and set by the owner. The record says the judge "varies between runs; these are single
  samples, one game, one reader."
- **G. Comparison design.** Four judge models on the same 40 observations, single samples. Before and
  after on the same observations: winners' bad moves called positive fell from 18% to 9%; losers' good
  moves called positive went from 23% to 21%. Variation between runs was not measured.
- **H. Tested by its use.** No. Whether its verdicts give synthesis better input than the rule grades
  has not been compared.
- **Sources.** [`extraction/observation_quality/report.md`](../extraction/observation_quality/report.md)
  §3–6; [`memory_system/v8/report.md`](../memory_system/v8/report.md) §3.3.

### Decision tagger

- **A. Objective.** Tags each observation with the decision it describes, so that the decision can be
  graded by the rule table. This makes the outcome bias measurable.
- **B. Definition of good.** A tag must name a decision the seat actually made, chosen from the record
  so that a decision cannot be invented (owner ruling, 2026-10-13). The pass bar, 90% agreement with a
  blind reader, was set beforehand.
- **C. Constraints.** $0.08 for 2,277 observations. Code checks: 2,100 match a recorded decision, 151
  match none (mostly declined night actions), 26 name a pattern.
- **D. Cases.** Ten seats, 40 games. A blind read of six random games with 17 random observations each
  (102), plus 25 tags flagged by code, reported separately.
- **E. Instrument.** Code checks against the saved record, then one model reader per game, who named
  each decision without seeing the tag.
- **F. Instrument checked.** Partly. 98 of 102 agreed (96.1%); 24 of 25 flagged tags agreed. The reader
  was never checked against a person, and new tags are not checked today.
- **G. Comparison design.** Not needed: a single run against a bar fixed in advance.
- **H. Tested by its use.** No. Its tags feed the outcome-bias measure; its effect on lessons or play
  was not measured.
- **Sources.** [`memory_system/v8/report.md`](../memory_system/v8/report.md) §3.4;
  [sampled reads](labeling/sampled_reads/report.md); [llm_judge](llm_judge/report.md) case 4.

### Dedup decision and point dedup

- **A. Objective.** Keep repeated observations and lessons out of the store without removing a distinct
  lesson. Copies take up the few places a seat is shown and split a lesson's credit.
- **B. Definition of good.** Two observations are duplicates when the situation, the kind of move and
  the kind of outcome match. Two lessons are duplicates when the situation matches and the actions do
  not differ in target, timing, direction or risk. The rules were "pinned down by relabelling, not
  declared up front". A wrong discard is treated as worse than a wrong keep.
- **C. Constraints.** On a failure the entry is stored. The model was chosen on cost and speed. The
  40-game build took 4.7 hours, nearly all of it on dedup at write time. Error and failure rates: not
  found.
- **D. Cases.** Nine seats (May): 65 hand-labelled cases sampled from 390 decisions across 30 games; 111
  entries in 11 clusters; 232 model-labelled pairs. Ten seats: a dry run on 605 lessons against the
  readers' 65 duplicate groups. The keep-or-discard decision has nine-seat human labels; point dedup has
  only ten-seat model-reader references.
- **E. Instrument.** Human-labelled sets scored by code; model-labelled sets for the similarity
  thresholds; four model readers for the ten-seat duplicate groups; unit tests.
- **F. Instrument checked.** Partly. The 65 labels went through two review rounds (14 labels changed),
  with no second labeller. The 232 pairs: two models agree on 75%. The ten-seat readers were not checked
  against a person and disagreed with each other.
- **G. Comparison design.** Eleven prompt versions on the same 65 cases; scores are not comparable
  across backends. The October recheck on the current model was one run per set: 52 of 65 (80.0%).
- **H. Tested by its use.** Partly. One nine-seat retrieval study (40 scenarios, three stores, one model
  judge, no significance test): light dedup traded relevance for efficiency; heavy dedup lost relevance.
  Effect on play was never tested.
- **Sources.** [`dedup/report.md`](../dedup/report.md); [labeling](labeling/report.md);
  [`memory_system/v8/experiment_log.md`](../memory_system/v8/experiment_log.md) 2026-10-13.

### Strategy synthesis

- **A. Objective.** Condenses groups of similar observations into lessons: advice for one role at one
  kind of decision.
- **B. Definition of good.** One move per lesson, at most three sentences; mechanics only as the rules
  state them; advice for the cell's own phase; no inferring that the opposite of a failed move is good.
  These rules came from the rule screen and one reader's side-by-side read of 7 cells (2026-10-12).
- **C. Constraints.** Code counts found no player ids in any lesson. All 112 batched requests parsed
  with no retries. Cost: $5.31 for the 40-game store.
- **D. Cases.** Ten seats only: 12 seeding games (150, 164 and 176 lessons for three variants) and the
  40-game store of 605 lessons.
- **E. Instrument.** Model readers checking lessons against the rules text; one model reader for advice
  quality; code counts.
- **F. Instrument checked.** No. Each figure is one read. Readers differ in strictness: on the same task
  one reader flagged 4 rule errors and another 13.
- **G. Comparison design.** Three variants on the same merged 12-game store, one read each (a wrong rule
  in 9%, 20% and 11% of lessons). The later fall from 10.8% to 6.1% crosses stores and readers, so it is
  approximate.
- **H. Tested by its use.** No. One demonstration of the credit pass ran on 20 memory-on games; the
  record says it shows "the pass working, not which lessons are good". Memory on against off was never
  compared on ten seats.
- **Sources.** [`memory_system/v8/report.md`](../memory_system/v8/report.md) §1.3, §3.2, §3.5, §4;
  [`memory_system/v8/experiment_log.md`](../memory_system/v8/experiment_log.md).

### Reranker (off by default)

- **A. Objective.** A model call re-scores the retrieved candidates against the situation. Plain search
  returned advice on the right topic for the wrong moment, and sets that repeated one lesson.
- **B. Definition of good.** The judge scored relevance and efficiency (1–5) and counted unique lessons.
  The ranking score used relevance labels of 0, 1 and 2 ("would help decide what to do"). Where the
  criteria came from: not found.
- **C. Constraints.** No. The record says "No cost or latency was recorded". On a failed call it falls
  back to search order.
- **D. Cases.** Nine seats only: 5 frozen cases and 17 held-out test turns (319 pairs).
- **E. Instrument.** An LLM judge, and a ranking score against labels from a model panel.
- **F. Instrument checked.** Partly. The first judge model was dropped: it scored almost every set 3–4
  and broke its output format on about 30% of calls. The replacement was never checked against a person.
  Of the first-round labels a person reviewed 84 and corrected 14; the 1,848 second-round labels are
  models only.
- **G. Comparison design.** The same 5 cases and frozen queries, so only the stage changed. Ranking
  score 0.871 against 0.767 for plain search order, 17 turns, no paired test.
- **H. Tested by its use.** Partly. A June nine-seat comparison ran a reranked arm: no measured
  advantage (town vote accuracy 0.710 to 0.686, p = 0.518, 30 paired boards). It has never run in a
  served game.
- **Sources.** [`retrieval/report.md`](../retrieval/report.md) part 2;
  [`retrieval/reranking/report.md`](../retrieval/reranking/report.md);
  [`fine_tuning/report.md`](../fine_tuning/report.md); [labeling](labeling/report.md).

## Evaluated code

### Deduction engine

- **A. Objective.** Writes conclusions that follow from the game's mechanics into each seat's prompt, so
  the model does not have to work them out each turn. It must never write a false conclusion.
- **B. Definition of good.** A "certain" line holds in every legal deal the seat's knowledge allows; a
  conditional line names its premise; a list of explanations is complete; no line depends on hidden
  state. The owner set this bar on 2026-10-16, from the game rules.
- **C. Constraints.** Run time was measured (0.45 ms median over 3,408 views) and so was prompt size. No
  pass-or-fail limit on either was found.
- **D. Cases.** Ten seats only. 20,000 random legal nights per test family; four real failures from two
  games; 150 random games (3,408 seat views). Evidence on what the engine misses rests on the four
  cases.
- **E. Instrument.** Code checks against the real night engine; an independent brute-force search that
  lists every compatible deal; tests of the rendered lines. Behaviour screens were scored by code or by
  model judges.
- **F. Instrument checked.** Yes. Rules were broken on purpose at build time, and each break was caught
  and then reverted. All 168 single-trait flips were caught. The search and the engine share the same
  written rules, so a shared misreading could pass.
- **G. Comparison design.** Behaviour screens replayed frozen turns: one case with 10 samples per arm;
  one screen of 41 turns with 2 samples each. Agreement between judges was not measured, and one
  intervention was bundled with a repaired night record.
- **H. Tested by its use.** Partly. On one frozen turn the healer's assessment moved from 2 of 10 to 8
  of 10. There is no whole-game comparison with the engine on and off, and no factual-error rate
  measured after the engine was added.
- **Sources.** [`gameplay/deduction/report.md`](../gameplay/deduction/report.md) §8–10;
  [deterministic_audits](deterministic_audits/report.md) case 2.

### Prompt builder and leak checks

- **A. Objective.** Each role's prompt contains only what that role may know. This is enforced where the
  prompt's inputs are assembled, and checked on every batch game.
- **B. Definition of good.** A table of private fields, each with one allowed reader. The rule follows
  from the game being one of hidden information; which fields are public was set by design in October
  2026.
- **C. Constraints.** A batch stops with an error on any leak. 109 flags on the first wired run
  (2026-06-06), 0 after the fix. The checks make no model call.
- **D. Cases.** Every batch game, nine-seat and ten-seat; the number of games is not stated. Unit tests
  use a hand-built ten-seat state. Not covered: memory, two unlogged call sites, the final rendered
  prompt, and a leak expressed in different words.
- **E. Instrument.** Code: eleven check functions, nine of them run on live batch games; unit tests on
  the real builders.
- **F. Instrument checked.** Yes. Each unit test plants a leak and requires that it is caught. Four
  false alarms each led to a narrower rule. On 2026-10-14 three checks were found to have been given no
  input; fixed the same day.
- **G. Comparison design.** One run before the fix and one after (109 → 0). No other comparison.
- **H. Tested by its use.** No. The 109 flagged fields never reached a model, so no game result was
  affected; any effect on play was not measured.
- **Sources.** [`agent_boundaries/report.md`](../agent_boundaries/report.md) §1–5;
  [deterministic_audits](deterministic_audits/report.md) case 1.

### Play scores

- **A. Objective.** Code scores each decision against the true roles, to assess play beyond who won. A
  win carries too much luck for small batches.
- **B. Definition of good.** The rules define a good move. Nine seats (June): scores chosen by
  correlation with winning (48 tried, 11 kept). Ten seats (October): the owner's table rating each kind
  of turn good, neutral or bad, written before any data.
- **C. Constraints.** Not needed: the scores make no model call. Coverage: grades reached 1,711 of 2,277
  observations.
- **D. Cases.** Nine seats: 50 games, then 180 games. Ten seats: 78 games, 49 with memory off; 41 games
  were excluded for missing night outcomes. The grades came from 40 games.
- **E. Instrument.** Code computes the scores from the game record. Each score's correlation with its
  side's win is reported with a 95% range.
- **F. Instrument checked.** Partly. One pilot game was checked by hand. Unit tests show that the code
  follows the grade table, not that the table is right. Three scorers counted new evil roles as town
  until 2026-10-24. A keyword count was 8 times too high until the matches were read.
- **G. Comparison design.** Each score was read over all games, within batch, and on memory-off games
  only. Prompt and rule counts used 4–31 games on one model, without ranges.
- **H. Tested by its use.** Partly, where "use" means tracking winning. Town vote scores go with winning
  on both games. Healer save rate: +0.36 on nine seats, −0.03 (−0.26 to +0.20) on ten. The ten-seat
  grades as a whole and the Brier score were never tested against winning.
- **Sources.** [metrics](metrics/report.md) §1–7; [deterministic_audits](deterministic_audits/report.md).

## Measuring

### Judges, the labelling panel and model readers

- **A. Objective.** Label or score other calls' outputs on questions of meaning that code cannot
  compute, at a scale no person could read.
- **B. Definition of good.** Each rubric comes from what the judged output is required to do: the
  generator's own prompt text, an owner ruling, the game rules, or a study's question. One read (the
  decision tags) fixed a 90% bar beforehand.
- **C. Constraints.** Output is retried once, and a score that still fails to parse is dropped. Totals
  moved by 1 to 2 of 267 when the same outputs were judged again (nine-seat). No cost or speed
  requirement found.
- **D. Cases.** Nine seats: a 23-case reference set; the owner read 90 flagged messages, 25 notes and 15
  rejections. Ten seats: 47 pinned cases; 102 decision tags from six games. One-off reads drew mostly
  from chosen failure cases, 20–100 items per version.
- **E. Instrument.** Model judges and the panel label or score; model subagents read with the version
  hidden; code scores their labels against reference labels.
- **F. Instrument checked.** Partly. The nine-seat factual-error reader: precision about 0.8, 10 of 12
  verdicts upheld. In the reports, no ten-seat judge or reader has been checked by a person (the
  echo-gate check of 2026-11-28 is described under the echo gate). In the labelling panel, discard
  majorities were wrong 37% of the time on review.
- **G. Comparison design.** Pairwise judging alternated the order of outputs. Agreement between readers
  was never measured. When items happened to be read twice, labels about a plain act held, and labels
  needing judgement drifted (29 to 19 of 73). Judges and players have used the same model since
  2026-10-12.
- **H. Tested by its use.** No, with one exception: the retired discussion tagger's scores were checked
  against the game's winner. The 1–5 rubric judges could not rank versions, so design decisions used
  other instruments.
- **Sources.** [llm_judge](llm_judge/report.md) cases 1–8; [labeling](labeling/report.md);
  [sampled reads](labeling/sampled_reads/report.md); [scoring](scoring/report.md).

---

## Where the records disagree

These were found while compiling the page and are not resolved here.

| Topic | The disagreement |
|---|---|
| Deduction engine, deliberately broken rules | The deterministic-audits log says random nights caught them, with one caught only by hand-built nights. The deduction report §8.6 says several were caught only by constructed tests. |
| Deduction engine, evil-cover screen counts | The deduction report gives 36 → 44 of 82 claims; the sampled-reads report gives claims 13 → 33. These may be different steps of the screen. |
| Echo gate, restatements held | The docstring in `Agents/turn/echo_gate.py` says 12 of 29; the reports give 10 of 29 for the shipped gate, and 12 for a trial version. |
| De-halo pass, sample behind the fit figures | The LLM-judge report says "on one game"; the v8 records give 482 observations from 19 games, with one game applying only to the model choice. |
| Point dedup, duplicates caught | The LLM-judge report says 16 of 65; the dedup report and the v8 log give 9 of 65 for the live setting and 16 only under a looser one. |
| Reranker, ranking score | The scoring report gives 0.882 for "the reranker"; the fine-tuning report gives 0.882 for the trained cross-encoder and 0.871 for the LLM reranker. |

Three sizes are quoted for the deduction engine's exhaustive check (400 games, 150 games, and 25,946
views) and three for its prompt size; these look like separate runs, not a contradiction.
