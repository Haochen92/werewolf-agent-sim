# Report C plan: what a game leaves behind

**Note, 2026-11-20.** No separate report was written from this plan. The report for this topic is
[`evidence/tracing/report.md`](../../tracing/report.md), which was revised in place on 2026-11-18,
after this plan was gathered. Where the two disagree, the tracing report is the later record.

*Written 2026-11-18 from the notes, the dated records and the git history. Awaiting the owner's
review. Nothing here is page copy. Code state read at `acd4b3ad` (HEAD, 2026-11-17) plus the
working tree on 2026-11-18; the website's server image is still `2ecec0cc` (deployed 2026-10-26).*

This plan covers observability and provenance: the records a game leaves (the Langfuse trace, the
local evaluation records, the prompt capture, the event log, the usage ledger, error reports, logs)
and the stamp that says which code, prompts and models produced a result. It covers the batch path
(`scripts/run_batch.py`, the command-line game and the capture scripts) and the served path (a game
hosted by the FastAPI server).

Unlike the other plans, a topic report on this subject already exists:
[`../../tracing/report.md`](../../tracing/report.md), rewritten on 2026-10-26 against commit
`5d8ea41c`, with its companion [`../../tracing/fingerprinting/report.md`](../../tracing/fingerprinting/report.md),
which was revised in place on 2026-11-16. Section 1.5 compares the existing report with the notes
and the code changes made since it was written.

---

## Part 1: the gathered material

### 1.1 The requirements

Each statement is taken from a source; none is new.

| # | Requirement | Source |
|---|---|---|
| R1 | For any model call, it must be possible to find what the model was given and what it returned, because a fault is often diagnosed by reading the input beside the bad answer, and the leak checks need every prompt a seat was given | [tracing report, "What has to be visible"](../../tracing/reference.md#what-has-to-be-visible), question 1 |
| R2 | The server must keep a record of what it sent each viewer that survives the process dying | [U8 3.2](../../_study/engineering_notes/08_llm_observability.md#32-the-records-a-game-leaves) |
| R3 | A crash in a live game must be found without reading the container's log, and tied to its game | [`server/error_reporting.py`](../../../server/error_reporting.py) docstring; tracing report question 4 |
| R4 | Each game's cost must be known per model, and a corrected price must correct past games | [`server/game/usage.py`](../../../server/game/usage.py) docstring |
| R5 | Evaluation records must be readable in bulk, without depending on the trace service being up or able to answer large queries | tracing report, "Two constraints apply to all of them" |
| R6 | A result must name the code, prompts, models and settings that produced it, so that a difference between two runs can be explained | [fingerprinting experiment log §1](../../tracing/fingerprinting/experiment_log.md); [U9 "The whole idea"](../../_study/engineering_notes/09_experiment_provenance.md) |
| R7 | Nothing written down may hold a player's API key. Scoped: the sinks examined are Sentry events, log tracebacks and the error text shown to viewers | tracing report; [treatment table row 14](../../../writeup/_planning/production_and_frontend_treatment.md) |
| R8 | The records must share an id (the game id) and be written by different code at different times, so that a disagreement between them points at a step that never reached the recording code | [U8 3.1, 3.4](../../_study/engineering_notes/08_llm_observability.md#31-why-this-matters-a-failure-with-no-failed-call); stated as a lesson from the 2026-10-17 incident, not as a design goal written before it |

R8 is the one requirement that was recognised after the fact. No record shows the records were
designed to disagree usefully; the 2026-10-17 diagnosis showed that they do.

### 1.2 The decisions

Twelve decisions. The first three concern where records live, the next five concern the served
game, and the last four concern provenance.

#### D1. Traces go to a self-hosted Langfuse

| Field | Content |
|---|---|
| Decision | Every model call on the batch and command-line paths, and on the served path once it is configured, is recorded as a span in a Langfuse server run on the project's own host, through Langfuse's LangChain callback. |
| Chosen over | LangSmith and Arize Phoenix. **Listed in a later record**: the June version of the tracing report (commit `766bdf27`, 2026-06-29) gives the shortlist and the reasoning, but Langfuse was already a dependency in the first Poetry setup (`d407b560`, 2026-05-01). No record from May shows the shortlist being weighed then. |
| Reason | As written on 2026-06-29: the backend had to be self-hostable and free, so that the trace data belongs to the project, there is no charge per trace, and any old span can later be turned into a new kind of evaluation case. That ruled out LangSmith, whose self-hosting is a paid tier. Between Phoenix and Langfuse, two needs chose Langfuse: hand-shaped spans that carry a case in their output and are read back by name, and LangGraph wiring through the standard LangChain callback. |
| Cost | The project runs and stores the stack itself. Its storage helped fill the host's disk; spans were dropped without an error in July, and on 2026-07-21 the trace data (43 GB) was deleted, so traces before that date are gone. Unread: what the SDK does when Langfuse is unreachable. |
| Rests on | Judgment ("a fit judgment at decision time, not a benchmarked shootout", June report). |
| Origin | Adopted on or before 2026-05-01 (`d407b560`); reasoning first recorded 2026-06-29 (`766bdf27`). |
| Stage | Deployed on the batch path from May. On the served path: the deploy log says on 2026-09-15 that "production has never traced"; on 2026-11-16 the trace store held 14 hosted traces among the latest 30 ([U8 3.6](../../_study/engineering_notes/08_llm_observability.md#36-known-limitations)). The date hosted tracing started is not recorded. |
| Where it is written | [tracing report decision 1](../../tracing/reference.md#decision-1); `git show 766bdf27:evidence/tracing/report.md`, "Infrastructure decisions"; [deploy log 2026-09-15](../../../frontend/docs/deploy_log.md); [U8 Part 2](../../_study/engineering_notes/08_llm_observability.md#part-2--what-the-libraries-do-and-what-my-application-does) |

#### D2. An evaluation case is built and frozen when the decision is made

| Field | Content |
|---|---|
| Decision | At each gradable step (a seat's turn, a day summary, the extraction input), the code builds a structured case and calls `freeze_case`, which stamps the live span's trace and observation ids on it, writes it into the span's output, and appends the same dump to the game's in-process sink. The case is not derived from the trace later. |
| Chosen over | Keeping only the raw trace and building cases from it on demand. **Listed in the existing report** (decision 2); no dated record shows it weighed. |
| Reason | Some fields exist at decision time and are not otherwise kept: the pool of memory candidates before reranking cut it down, the private context as assembled for the seat, the lookup's queries. And reading heavy traces back in bulk did not scale (the 422 incident, D3). |
| Cost | A field not put in the case, or in another surviving record, cannot be recovered later. A wolf's chat case records that the turn was a chat, not the line written. |
| Rests on | Judgment, then the 2026-06-06 sufficiency audit, which listed each evaluation consumer and the fields it needs and closed four gaps (measurement on one game: 72 of 72 turn cases carried the store stamp, 46 of 72 the candidate pool). |
| Origin | Before 2026-06-06: the audit of that date describes cases embedded in spans as the existing contract. The first date is not recorded. |
| Stage | Committed; used on batch runs (no deploy step applies). The served game builds the same cases; see D5 for where they go. |
| Where it is written | [tracing report decision 2 and "Evaluation cases"](../../tracing/reference.md#evaluation-cases-and-their-local-copy); [implementation_notes experiment log, "Tracing-sufficiency audit"](../../tracing/implementation_notes/experiment_log.md); [`Agents/observability/case_sink.py`](../../../Agents/observability/case_sink.py) |

#### D3. The local case file is the primary evaluation record; Langfuse is a secondary archive

| Field | Content |
|---|---|
| Decision | `run_batch` writes each game's case sink to `batch_results/<experiment>/eval_cases/<session>/<game>.jsonl`, in exactly the shape the Langfuse reader produces from a fetched span, and the test-set builders read these files first. Span names are defined in one module (`Agents/observability/span_names.py`) that producers and the reader both import. |
| Chosen over | **Considered at the time.** (a) The 2026-06-06 design, in which every evaluation consumer read its cases from Langfuse ("Langfuse-as-truth"). (b) Keeping Langfuse primary and only rebuilding the reader to list a trace's spans cheaply and fetch the named case span. The 2026-06-11 issue record names the local file "PRIMARY" and the rebuilt reader "secondary by design", and both were built. (c) Two converters, one per source: listed in the existing report (decision 4), not dated. |
| Reason | The 422 incident. The issue record: with a local file there is "no Langfuse read path → no 422, no truncation, no prefix" collision. The existing report adds that a tracer's read API caps query cost, truncates large outputs and ties every build to a service being up. One shape for both copies means one set of converters and a case id that is the same in both. |
| Cost | Fixes future games only; games run before 2026-06-11 still need the Langfuse reader. Two exceptions remain where evaluation reads Langfuse: stage fit reads served traces for timing, and the learning loop read a session's cost from Langfuse (`evaluation/src/loop/cost.py`, deleted in the working tree on or before 2026-11-18). Served games never write the file (D5). |
| Rests on | Incident (2026-06-11) and measurement: 3 of 5 traces built before the fix; 20 of 20 games of the seed batch after it; identical `(trace_id, observation_id)` sets from the two sources on the throwaway game `sidecar_smoke_001` (148 cases). The local copy later survived the 2026-07-21 deletion of the trace data. |
| Origin | 2026-06-11, [`ISSUE_frozen_set_fetch.md`](../../tracing/implementation_notes/ISSUE_frozen_set_fetch.md) (commits `0a90214`, `0cf73d2`, `12b7a28`). |
| Stage | Committed; used on batch runs. |
| Where it is written | [tracing report decisions 3–5 and the 422 incident](../../tracing/reference.md#the-422-collapse-2026-06-11); the issue record and its [plain retelling](../../tracing/implementation_notes/frozen_set_fetch_explained.md). Not in U8, which covers the served path. |

#### D4. A served game opens one trace per run of its task, grouped by the game id as the session

| Field | Content |
|---|---|
| Decision | `GameSession._run` opens a root span `werewolf-game` in a trace named `werewolf_game`, with the session id set to the game id and metadata (game id, model, whether the player paid, whether this run is a recovery). A game resumed after a restart is a second trace in the same session. A human's draft preview is its own trace in that session. |
| Chosen over | **Considered at the time.** One trace per game, kept across restarts by seeding the trace id from the game id. It was built on 2026-09-09 (`0bf9efec`, "one Langfuse trace per game, stable across restarts") and replaced on 2026-09-15 (`74a0baaa`). |
| Reason | From the 2026-09-15 commit: seeding the trace id made the SDK treat the root span as the child of a remote parent that never exists, so Langfuse saw no root, named the trace after the first LangChain chain, and never set the session id. Handing the ids to the callback instead made LangGraph's chain span a second root, named "LangGraph" (code comments in `_run`). Grouping by session keeps the game findable by its id. |
| Cost | A resumed game is two traces. No trace id is stored on the game's row, so a turn is found by span name inside the session (U8 3.4). |
| Rests on | Incident: the traces with no root or the wrong name, September 2026. Where they were seen is not recorded: the deploy log says production had not traced as of 2026-09-15. |
| Origin | 2026-09-09 (first design), 2026-09-15 (replacement), commit messages. |
| Stage | Deployed: `74a0baaa` is in the 2026-09-17 image (`223fc9b`), not in the 2026-09-15 one. |
| Where it is written | [tracing report decision 9 and the September incident](../../tracing/reference.md#server-traces-with-no-root-or-named-langgraph-september-2026); [U8 3.3](../../_study/engineering_notes/08_llm_observability.md#33-what-a-hosted-games-trace-looks-like); commit messages `0bf9efec`, `74a0baaa`; [`server/game/game_session.py`](../../../server/game/game_session.py) |

#### D5. A served game's evaluation cases are not written to a file or table

| Field | Content |
|---|---|
| Decision | The session creates an `EvalCaseSink` and hands it to the graph, but never saves it. A served game's cases reach a durable store only as span outputs in Langfuse. |
| Chosen over | Saving them, as batch runs do. **Listed in the note** (U8 3.6 gap 7) and in the existing report's "When to revisit". |
| Reason | **Not recorded.** The existing report says so twice ("no record says why"). |
| Cost | The cases depend on trace export and retention. No routine builder reads served cases. |
| Rests on | Not recorded. |
| Origin | The sink has been in the session since `42854d75` (2026-08-18); no record of a decision. |
| Stage | Deployed (the omission). |
| Where it is written | [tracing report decision 9, "What a served game does not record"](../../tracing/reference.md#what-is-not-recorded-and-what-is-not-read); [U8 3.6 gap 7](../../_study/engineering_notes/08_llm_observability.md#36-known-limitations) |

#### D6. A served game's prompts are saved once, compressed, when the game ends

| Field | Content |
|---|---|
| Decision | Each AI seat's prompt input (the named fields the template is filled from, not the rendered text) and its private reads go to a per-game `TurnCapture` held in a context variable. When the game ends, the session packs them with six fields of the final state, gzips the result, and writes one row to `prompt_captures`, with a 60-second limit; a failed save is logged and does not fail the game. A game resumed after a restart is marked partial. |
| Chosen over | Saving the prompt with every call (which the trace does) or writing the capture as the game goes. **Listed in the note** (U8 Part 4, U8 3.6 gap 5; improvements row 32). No dated record shows either weighed. Before 2026-10-15 the capture was one process-wide list; see Origin. |
| Reason | From the code: each prompt repeats the conversation so far, so a game's prompts run to megabytes of repeated text, which gzip shrinks many times over; the capture has its own table because game listings read whole `games` rows (existing report decision 10). The purpose, from the commit: the nightly leak audit. **Why at the end and not as the game goes is not recorded.** |
| Cost | A game that dies leaves no capture, and a resumed game's capture holds only the part after the restart. The capture holds template inputs, not the text sent or the reply. The audit job that reads captures is not installed on the host (found 2026-10-23; improvements row 51), so none of the 11 captures counted on 2026-10-26 had been audited. |
| Rests on | Judgment for the design. One incident shaped it: the process-wide prompt list, which the server never cleared, interleaved served games' prompts (existing report decision 6), fixed by the per-game context variable (`b2a1c347`, 2026-10-15). |
| Origin | 2026-10-15, commits `b2a1c347` and `35ca4c9c`. The existing report dates the decision 2026-10-14. |
| Stage | Deployed 2026-10-15 (image `2482f370`, migration `0013`). |
| Where it is written | [tracing report "The prompt capture and the leak audit", decision 10](../../tracing/reference.md#the-prompt-capture-and-the-leak-audit); [U8 3.2](../../_study/engineering_notes/08_llm_observability.md#32-the-records-a-game-leaves); [`server/storage/prompt_captures.py`](../../../server/storage/prompt_captures.py); [deploy log 2026-10-15](../../../frontend/docs/deploy_log.md) |

#### D7. The usage ledger stores counts per model per UTC hour, and the cost is worked out when read

| Field | Content |
|---|---|
| Decision | A `UsageMeter` callback counts each model call's calls, failures, input tokens (with cached and cache-written parts), output tokens (with the reasoning part) and seconds, per model per UTC hour. The session saves the counts on `games.usage` when a chunk arrives and 30 seconds have passed since the last save, and at the end; a failed save is retried at the next chunk. `game_cost` prices the counts from a dated price table whenever a replay is read. A model with no price for that date shows no cost. |
| Chosen over | Storing a cost. **Listed in the note** (U8 1.5, Appendix A answer E). Langfuse's own cost accounting also exists and was read by the learning loop for batch sessions; no record shows it weighed for served games. |
| Reason | From `usage.py`: a model's price can change on a date, and DeepSeek bills peak hours at twice the off-peak rate, so counts are kept per hour; pricing when read means "a corrected price corrects every game it applied to". From the price-table commit (`658fee1a`): an unpriced model "gives no cost rather than a guess". **Why 30 seconds is not recorded.** |
| Cost | Failures are counted in one total per model per hour, not by kind (key refusal, stall, other), so "how many stalls this week?" cannot be answered (U8 3.5a; improvements row 2). One turn cannot be found in the ledger. Not checked: whether a timed-out attempt adds to `failed`. |
| Rests on | Judgment, then an incident that shaped one detail: Phase 3 games on gemini-3.5-flash were archived with no price for that model and "nothing complained", so the meter now logs a warning the first time an hour's calls on a model have no price (`09ba025f`, 2026-10-12). A pricing correction followed on 2026-10-13: a cache write is priced at its premium (`968bdad6`). |
| Origin | 2026-10-04, commits `f0b10f91` (ledger) and `658fee1a` (dated price table). |
| Stage | Deployed 2026-10-04 (image `2d8bab5e`, migration `0010`). Smoke on that day's later deploy: the replay API gave `cost_usd` 0.5151 and `avg_call_seconds` 5.13 for game `48e56d44`. |
| Where it is written | [tracing report decision 11](../../tracing/reference.md#decision-11); [U8 3.2, Appendix B "Usage and cost"](../../_study/engineering_notes/08_llm_observability.md#appendix-b--implementation-and-evidence-reference); [`server/game/usage.py`](../../../server/game/usage.py); [deploy log 2026-10-04](../../../frontend/docs/deploy_log.md) |

#### D8. Error reports go to Sentry with every collected category turned off, and only for failures that are the server's to fix

| Field | Content |
|---|---|
| Decision | Server: `sentry_sdk` is started only when `SENTRY_DSN` is set; every category of collected data (user info, cookies, headers, bodies, query strings, stack-frame variables, model inputs and outputs) is named and off; the auto-enabled model-provider integrations are off; log lines become breadcrumbs, not events; `before_send` drops four named private fields at any depth; a game failure is tagged with game, model, whether the player paid, and stage, with the game's keys scrubbed. A refused player key (`ProviderKeyRejected`) is not reported. A bug such as an unknown engine chunk (`TranslationError`) is deliberately not caught by name, so it reaches the generic report. Browser: `@sentry/browser`, off without a build-time DSN, all data categories off, typing never kept; a page that crashes while drawing sends the stage's position. |
| Chosen over | **Not recorded.** No other error-reporting tool or design is named in any record. U8 1.6 discusses reporting versus handling in general terms. |
| Reason | From the commits and docstring: the owner asked for "error monitoring an AI can sweep" (2026-10-17); a crash in a live game should be found without reading the container's log; a `POST /games` body and a frame's local variables can hold the player's key; the provider integrations "would report every failed call", and a game's 401s and 429s are the turn's to handle; routine ERROR log lines must not spend the plan's monthly quota. A refused key is "the player's to fix". Browser side: "a page that fell over on a phone was invisible" (the solo platform crash and the stuck "Reconnecting"). |
| Cost | Errors handled inside the turn (rescues, random fallbacks) are only log lines, with no game id on engine lines and no count. A dropped game stores its error as text, recognised later by a fixed phrase (`error_kind`). The safeguards do not prove that no other path can carry a key; the accurate wording is "these fields are excluded" (U8 3.5; content plan claim 6). Not checked: whether a 500 for `IncompleteReplay` reaches Sentry. |
| Rests on | Judgment, plus one finding while building: sentry-sdk 2.71's `data_collection` defaults collect user info, cookies, headers, bodies and model inputs, and the SDK's own scrubber is off once `data_collection` is given (`22bc79cf`). Three tests pin the server side (named in U8 3.5). |
| Origin | 2026-10-17, commits `bbd708bc`, `22bc79cf` (server) and `ac7acec7` (browser); `ProviderKeyRejected` ending a game the same day (`34cefb05`, `c018f6a5`, `6962f065`). |
| Stage | Deployed 2026-10-17 (image `ac7acec7`; the server logs "error reporting on"). |
| Where it is written | [tracing report decision 12](../../tracing/reference.md#decision-12); [U8 3.5, 3.5a](../../_study/engineering_notes/08_llm_observability.md#35-error-reports-what-is-sent-and-what-is-left-out); [`server/error_reporting.py`](../../../server/error_reporting.py); [deploy log 2026-10-17](../../../frontend/docs/deploy_log.md) |

#### D9. Batch results carry a runtime fingerprint; prompts are versioned in git, not in a registry

| Field | Content |
|---|---|
| Decision | `runtime_fingerprint()` records `fingerprint_schema`, the git commit and a dirty flag, a hash of the prompt source files, the game model and its backend, temperature, reasoning levels, the pro and backup models and the embedder. It is read once per process. `run_batch` writes it on every game record (success or error) and in the experiment's `config.json`; the command-line game puts it in the trace's metadata; the memory tick and the model admission run write it in their own records. A dirty tree is recorded, not refused. |
| Chosen over | **Considered at the time (2026-06-06):** git commit only; prompt hash only; copying every rendered prompt into the fingerprint; moving prompts into Langfuse's prompt management. All four are in the experiment log's "Alternatives rejected". **Considered on 2026-07-23** (the ownership audit): refusing citable runs from a dirty tree, or storing enough to rebuild the tree; listed as "needs correction", not built. Saving the uncommitted diff: listed in the note (U9 Part 4). |
| Reason | From the experiment log: a commit alone misses uncommitted prompt edits and the model settings; a prompt hash alone misses the rest of the program; rendered prompts vary by player and Langfuse already holds them; the prompts are Python assembled from shared parts, and a registry would be a second source of truth. Model settings and backend are recorded because "the project had observed that Google AI and Vertex could return different outputs even with temperature set to zero". Dirty runs are allowed because "nothing blocks a quick experiment" (U9 Part 4, a note written 2026-11-16, not a record from the time). |
| Cost | The stamp shows drift; it does not make a run repeatable. A dirty run cannot be recovered. The rescue model is not recorded (improvements row 36). Model-visible text outside `Agents/prompts/` (the output schemas, the deduction engine's lines) is outside the hash. Results stamped before 2026-11-16 have a hash over 14 of 41 prompt files (role cards, extraction and memory prompts outside it) and a backend field that says `vertex` or `google` for a Claude game; they are not re-stamped. |
| Rests on | Judgment, plus an observation (Google AI against Vertex at temperature 0) whose own record is not named. The 2026-11-16 corrections rest on a count: 14 of 41 files covered; on one tree the old definition gave `6876d34cb388c496` over 14 files and the new `4f1fb31086c1c5a6` over 39. |
| Origin | 2026-06-06, commit `31b2e8e`. Coverage drifted on 2026-06-16 when prompts were split into packages (`815f014`, `c871e80`). Gaps listed 2026-07-23. Corrected 2026-11-16 (`26959b87`: recursive hash keyed by path, `fingerprint_schema` 2, then 3 for the backend field). |
| Stage | Committed (`26959b87`). Used on batch, command-line, tick and admission runs; no deploy applies. |
| Where it is written | [fingerprinting experiment log §1–4, 7, 9, 11, 12](../../tracing/fingerprinting/experiment_log.md); [fingerprinting report](../../tracing/fingerprinting/report.md) (current, revised 2026-11-16); [U9 3.1–3.3, 3.5, Part 4](../../_study/engineering_notes/09_experiment_provenance.md); [improvements Done table](../../_study/engineering_notes/improvements.md) |

#### D10. Within one learning-loop run, games with different fingerprints are refused

| Field | Content |
|---|---|
| Decision | Before the learning loop uses its games, it takes the first game's fingerprint as the reference and compares every other game's; any difference stops the run with a message naming the differing fields (`assert_fingerprint_consistent`). |
| Chosen over | A person reading the fingerprints. **Listed in the note** (U9 3.4); no dated record shows other options weighed. |
| Reason | The same model served by two backends does not score the same, so results from the two must never be averaged; a run resumed the next day under a different setting would otherwise mix them silently (U9 3.4). |
| Cost | It covers one run of the loop. Across two separate runs nothing compares fingerprints (improvements row 38). |
| Rests on | Judgment, with the same Google AI against Vertex observation as D9. Unit test: `test_assert_fingerprint_consistent_detects_backend_flip`. |
| Origin | On or before 2026-06-23: the function first appears in `1a0a9bcb`, a commit that moved existing code into `evaluation/src/loop/`. |
| Stage | Committed. **In the working tree on 2026-11-18, `evaluation/src/loop/` (with `invariants.py` and `driver.py`) and its test are deleted, not committed**, as part of removing code from closed experiments (`evaluation/README.md` diff). If that is committed, no code in the repository refuses mixed fingerprints. |
| Where it is written | [U9 3.4, Appendix B](../../_study/engineering_notes/09_experiment_provenance.md#34-the-check-that-refuses-to-mix); [fingerprinting report §2, §7](../../tracing/fingerprinting/report.md) |

#### D11. A hosted game is tied to its build by the trace's release stamp, set from a build argument; it carries no fingerprint

| Field | Content |
|---|---|
| Decision | Since `68845870` the server image takes the commit as a build argument (`GIT_COMMIT`) and sets it as `LANGFUSE_RELEASE`, so a hosted trace's release names the commit. A build without the argument still stamps `unknown`. A hosted game still carries no runtime fingerprint: the session calls `build_runnable_config(run)` with no metadata. Until the fix is deployed, a hosted game is matched to its code by the deploy log's dates. |
| Chosen over | Copying `.git` into the image is not mentioned anywhere. Passing the fingerprint as run metadata, as the command-line game does: **listed in the note** (U9 3.5 gap 5; improvements row 37), not built. |
| Reason | For the release stamp: the image has no git history, so the engine could only stamp `unknown` (commit message). For having no fingerprint: **not recorded** (existing report: "no explicit design rationale is recorded"). |
| Cost | Before the next deploy every hosted trace says `unknown`. The deploy log gives dates, not times, so a game played on a deploy day is ambiguous. With the fix, the release names the commit but not the model settings, the rescue model or the catalogue settings in the database. |
| Rests on | Measurement: on 2026-11-16, of the 30 most recent game traces, all 14 hosted ones said `unknown` and all 16 command-line and batch ones carried a commit id. The fix was checked in a throwaway build. |
| Origin | 2026-11-16, commit `68845870`, after the trace-store check made while writing U8. |
| Stage | Committed, not deployed (last server deploy 2026-10-26, `2ecec0cc`). The fingerprint for hosted games: not chosen, not built. |
| Where it is written | [U8 3.6](../../_study/engineering_notes/08_llm_observability.md#36-known-limitations); [U9 3.3](../../_study/engineering_notes/09_experiment_provenance.md#33-which-results-carry-a-stamp); [fingerprinting report §2](../../tracing/fingerprinting/report.md#2-what-the-fingerprint-covers-on-each-path); [improvements row 34 and Done table](../../_study/engineering_notes/improvements.md); `Dockerfile`, `docker-compose.yml` |

#### D12. The tracing client is built by a call at start-up, not when its module is imported

| Field | Content |
|---|---|
| Decision | `init_tracing()` builds the Langfuse client once, with the release passed as an argument; the server calls it in its lifespan before recovery restarts games, and the command-line game calls it in `main()`. Other code calls `get_langfuse()`, which builds the client on first use if no entry point did. `create_langfuse_handler()` builds this client before the LangChain callback, because the first Langfuse object in a process fixes the release for every later one. |
| Chosen over | **Considered at the time:** the design it replaced, `langfuse = get_client()` at the top level of `Agents/tracing.py`, with three workarounds (the module loading `.env` itself, the commit written into `os.environ`, the tests setting a variable before import). First use only: kept as the fallback for scripts and tests. Both are in the 2026-11-16 commit message and U8 Part 4. |
| Reason | A client created at import reads its settings before the entry point loads `.env`, and a client created without keys does not raise: it is disabled and drops every span, so a game can run with no trace and no error (commit `9a22bfd6`). |
| Cost | Each entry point has to make the call. A script that relies on first use learns of a wrong key at its first span, not at start-up. |
| Rests on | Judgment, plus a run against the SDK in both orders on 2026-11-16: callback first gave release `None`, client first gave the release passed in. Four tests in `tests/engine/test_tracing_setup.py`, run 2026-11-16. No incident is recorded in which a trace was lost this way. |
| Origin | 2026-11-16, commit `9a22bfd6`, found while writing U8. |
| Stage | Committed, not deployed. |
| Where it is written | [U8 Part 4](../../_study/engineering_notes/08_llm_observability.md#part-4--design-choices); [improvements Done table](../../_study/engineering_notes/improvements.md); [`Agents/tracing.py`](../../../Agents/tracing.py) |

### 1.3 Incidents and measurements

| Date | What happened or was measured | Record | Supports |
|---|---|---|---|
| 2026-06-06 | Sufficiency audit: five gaps found between what evaluation consumers need and what a game emitted, four closed; on one seeded game, 72 of 72 turn cases carried the store stamp and 46 of 72 the candidate pool. The Langfuse session it was read from was deleted on 2026-07-21 | [implementation_notes experiment log](../../tracing/implementation_notes/experiment_log.md) | D2 |
| 2026-06-06 | The runtime fingerprint built, with four alternatives rejected | [fingerprinting log §3–4](../../tracing/fingerprinting/experiment_log.md) | D9 |
| 2026-06-10 | Two hash changes with no change to prompt text, when formatter files moved into the prompts folder and one was renamed | fingerprinting log §5 | D9 (a hash means something only with a fixed definition of what it covers) |
| 2026-06-11 | The 422 collapse: 3 of 5 traces built from Langfuse; after the fix 20 of 20; the SDK's read timeout of about 5 s was too short for listing a 1,439-span trace (about 7 s) and became 120 s | [ISSUE_frozen_set_fetch.md](../../tracing/implementation_notes/ISSUE_frozen_set_fetch.md) | D3 |
| 2026-06-11 | Local and Langfuse copies of `sidecar_smoke_001` (148 cases) had identical id sets | same | D3 |
| 2026-06-16 | Prompt packages split; the hash silently stopped covering them | fingerprinting log §7 | D9 |
| 2026-07-09 | Traces with missing heads: the disk was full, Langfuse returned 500s, and the SDK dropped span batches with no error in the game | [tracing report, "Disk full"](../../tracing/reference.md#disk-full-spans-silently-dropped-2026-06-07-to-2026-10-22); the report says the primary record is the operations notes, outside `evidence/` | D1 cost, D3 |
| 2026-07-21 | Trace data at 43 GB deleted; local records untouched | same | D1 cost, D3 |
| 2026-07-23 | Ownership audit of the fingerprint: six corrections listed, none built then | fingerprinting log §9 | D9 |
| 2026-08-24 | A game stuck at "player_2 is thinking" with no model trace; the seat was the human's, whose browser had lost its seat cookie | [server challenges §7](../../../frontend/docs/server_encountered_challenges.md) | Reading a missing record (U8 1.4). See hole 3 |
| 2026-09-09 to 2026-09-15 | Served traces with no root, or named "LangGraph" | commits `0bf9efec`, `74a0baaa`; tracing report | D4 |
| 2026-09-15 | Deploy log: "production has never traced" | [deploy log](../../../frontend/docs/deploy_log.md) | D1 stage |
| 2026-10-04 | Ledger deployed; replay API `cost_usd` 0.5151 for game `48e56d44` | deploy log | D7 |
| 2026-10-12 | Phase 3 games archived with no price for their model, unnoticed; warning added | commit `09ba025f` | D7 |
| 2026-10-15 | Process-wide prompt list interleaved served games; per-game capture | commit `b2a1c347`; tracing report decision 6 | D6 |
| 2026-10-17 | sentry-sdk 2.71 defaults found to collect user info, cookies, headers, bodies and model inputs | commit `22bc79cf` | D8 |
| 2026-10-17 | Game `51226f24`: seat 9 passed with `generation_failed`; the ledger showed 142 calls, 0 failed; the capture held opening prompts for 8 of 9 AI seats, none for seat 9. Cause: the turn cache keyed without the game id. Fix deployed 2026-10-26 | tracing report; [U8 3.1](../../_study/engineering_notes/08_llm_observability.md#31-why-this-matters-a-failure-with-no-failed-call); [deploy log 2026-10-26](../../../frontend/docs/deploy_log.md); [orchestration decision 12](../../gameplay/orchestration/report.md#decision-12) | R8; D6, D7 |
| 2026-10-23 | The nightly leak audit found not installed | tracing report | D6 cost |
| 2026-10-26 | Database counts: 68 served games (2026-08-21 to 2026-10-21), 51 completed, 11 with a capture, 37 with usage counts, 49 with checkpoint threads | tracing report | Context only; content plan claim 9 limits their use |
| 2026-11-16 | Trace store: 14 of 14 hosted traces among the latest 30 said `unknown`; 16 of 16 others carried a commit | U8 3.6; commit `68845870` | D11; also shows hosted games were being traced |
| 2026-11-16 | Prompt hash covered 14 of 41 files; widened to 39 | fingerprinting log §11 | D9 |
| 2026-11-16 | SDK order: callback first gives release `None` | commit `9a22bfd6` | D12 |

### 1.4 Holes: questions for the owner

1. **When did hosted games start sending traces to Langfuse?** The deploy log says "production has
   never traced" on 2026-09-15, and the compose change that puts the server on Langfuse's network is
   `04b31bc1` of the same day. On 2026-11-16 the store held 14 hosted traces. No deploy entry records
   the Langfuse keys being set. Content plan claim 8 ("verify before L2 C says hosted games are
   traced") can now be partly answered, but the start date is needed for any statement about which
   hosted games have traces.
2. **Did the hosted traces counted on 2026-11-16 contain evaluation-case spans and model-call spans,
   or only the root?** The check read the release field only.
3. **The 2026-08-24 empty trace.** Server challenges §7 says "Langfuse showed no model trace", and
   both the existing report and U8 3.3 read that as "no model was called for the human seat". If
   production had never traced by 2026-09-15, there would have been no trace for any seat that day.
   Which is right: was that game traced (for example from a local run), or does the lesson need
   rewording?
4. **Why do served games not save their evaluation cases (D5), and why do they carry no fingerprint
   (D11)?** No record gives a reason for either. "Not chosen, an omission" is an acceptable answer,
   but the report needs to say which.
5. **Why is the prompt capture written at the end rather than as the game goes (D6)?** The size
   reason explains the gzip, not the timing.
6. **Why 30 seconds for the usage save (D7)?** Not recorded.
7. **Was the LangSmith / Phoenix / Langfuse shortlist (D1) weighed in May when Langfuse was adopted,
   or reconstructed when the June report was written?** This decides whether the report may say
   "chosen over".
8. **Was any other error-reporting tool considered on 2026-10-17 (D8)?**
9. **Where is the record of Google AI and Vertex returning different outputs at temperature 0?** D9
   and D10 rest on it. The fingerprinting log says "the project had observed" it and names no record.
10. **The learning loop's deletion in the working tree (D10).** Is the deletion of
    `evaluation/src/loop/` meant to be committed? If so, the drift guard and `session_cost`'s only
    caller go with it, and U9 3.4, the fingerprinting report §2 and §7, and the existing report's
    decision 3 all need a dated note.
11. **The improvements Done table's header** says "none of it is committed or deployed as of
    2026-11-12", but three of its 2026-11-16 rows are committed (`26959b87`, `68845870`, `9a22bfd6`).
    Should the header be updated?
12. **Two small date disagreements.** The existing report dates the capture decision 2026-10-14;
    its commits are dated 2026-10-15. Treatment table row 15 says "Served games get only the git SHA
    as the trace release"; in fact they got `unknown` until the build fix is deployed.
13. **Content plan open questions 4 and 9 still stand:** is the fingerprint a closing section of C or
    its own L2 page (D), and may the 2026-07-21 trace deletion appear on the page?

### 1.5 The existing report against the notes

The existing report is [`../../tracing/report.md`](../../tracing/report.md), describing `5d8ea41c`
(2026-10-26). "Stale" means a later record or commit contradicts it; "missing" means the notes hold
it and the report does not.

| Statement in the existing report | Status | Source |
|---|---|---|
| Version line: code at `5d8ea41c`, site on `2ecec0cc` | Still true for the site; stale for the code, which has three observability commits since (`9a22bfd6`, `68845870`, `26959b87`) | git log |
| Gap table: "The fingerprint's backend field still resolves only Google or Vertex"; "`runtime_fingerprint()` uses `_use_vertex()` for every model" | Stale. Since 2026-11-16 the field is the game model's provider family (`fingerprint_schema` 3) | fingerprinting log §12; U9 3.1 |
| "The prompt hash covers only top-level `Agents/prompts/*.py`, excluding nested role cards" | Stale for results stamped from 2026-11-16 (39 of 41 files, keyed by path); still true for older results | fingerprinting log §11; U9 3.5 gap 1 |
| "The release is the git commit, set in `Agents/tracing.py` at import, before the Langfuse client exists" | Stale. The client is built by `init_tracing()` at start-up or on first use, with the release passed as an argument | commit `9a22bfd6`; U8 Part 4 |
| "Which build served a game": the release reads `unknown` by the code; "a code-based expectation, not a release value checked in the live trace store" | Stale. Checked on 2026-11-16: 14 of 14 hosted traces said `unknown`. The build now passes the commit (committed, not deployed) | U8 3.6; commit `68845870` |
| Served-game Langfuse section and decision 9 describe the trace without saying whether production traces | Missing. The 2026-11-16 check shows hosted traces exist; the start date is unknown (hole 1) | U8 3.6, Appendix B |
| "Error reports" covers the server only | Missing: the browser's error reports (`@sentry/browser`, 2026-10-17, stage context with event number) | U8 3.2, Appendix B; commit `ac7acec7` |
| Error reporting described as one integration | Missing: which errors are deliberately not reported and why; the ten error types and where each is caught; failures counted only in total; a dropped game's error stored as text and matched by a phrase | U8 3.5a |
| "A call counts as failed when the provider raises; a failed call adds no tokens" | Still true as far as it goes. Missing: not established whether a timed-out attempt inside a call adds to `failed` | U8 3.7, Appendix B "Not established" |
| Usage saved "at most every 30 seconds and at the end" | Still true. Missing: the save runs only when a chunk arrives, and a failed save is retried at the next chunk, so 30 s is a throttle, not a guaranteed interval | U8 Appendix B |
| "What a served game does not record": build, cases, unfinished prompts, cache hit, hang | Still true. Missing: rescues and fallbacks are not counted; a random fallback vote carries no marker; engine log lines carry no game id; no trace id on the game's row; events have no time column; `/health` always answers healthy; `flush()` blocks the event loop | U8 3.6 gaps 1–3, 6, 9, 10; improvements rows 2, 7, 28–31, 33 |
| Nothing on how a failure that starts in the browser is followed across records | Missing | U8 3.4 |
| Nothing on the layers with no record (the browser's receipt of an event, the host) | Missing | U8 3.8 |
| Decision 3: "the learning loop reads a session's cost from Langfuse" | Still true at HEAD; becomes stale if the working-tree deletion of `evaluation/src/loop/` is committed | git status, 2026-11-18 |
| Decision 9 cost: "the cases inside them are the only copy (the sink is not written; no record says why)" | Still true | U8 3.6 gap 7 |
| Decision 9 ("one trace per run") does not mention that a one-trace-per-game design was built first | Missing the dated origin: built 2026-09-09, replaced 2026-09-15 | commits `0bf9efec`, `74a0baaa` |
| Decision 11 has no origin date and no incident | Missing: 2026-10-04 origin; the 2026-10-12 unpriced-model warning | commits `f0b10f91`, `658fee1a`, `09ba025f` |
| Decision 12 does not mention the SDK's defaults | Missing: sentry-sdk 2.71 collected user info, cookies, headers, bodies and model inputs by default | commit `22bc79cf` |
| The 422 collapse, the disk incidents, the cross-game cache, the empty trace of 2026-08-24, rebuilding a turn, batch records | Still true, with hole 3 on the 2026-08-24 reading | tracing report; U8 3.1, 3.3 |
| Counts on 2026-10-26 (68 games, 11 captures, 37 with usage) | Still true as dated counts | tracing report |
| "No alternative recording design was compared" | Accurate if "compared" means measured. But alternatives were weighed at the time for D3, D4 and D12, and the revision should say so | 1.2 above |

**Revise in place or write a new report?** Revise in place, with a new version line and a dated
note on each corrected statement. The report guide (section 3) says a topic report states the
commit it describes and is revised when the design changes, and the fingerprinting report next to
it was revised in place on 2026-11-16. A new report would repeat most of the existing one: the
batch path, the 422 collapse and the turn rebuild are still correct and are not in the notes. The
fingerprinting report stays separate and linked; it is already current. Folding it into C is the
owner's call (hole 13).

---

## Part 2: the proposed narrative

### What the report establishes

A game leaves several records, written by different code at different times and joined by the game
id; when they disagree, the disagreement shows where a step never reached the recording code, as in
the 2026-10-17 turn that failed without a model call. Batch results also carry a stamp of the code,
prompts and models behind them, which makes drift between runs visible; a hosted game carries no
such stamp, and its trace names its commit only from the next deploy.

### Sections, in order

Following the topic-report outline in [report_guide.md §3](../../../docs/writing/report_guide.md).

1. **Version and the answer.** The commit described, the deployed image, the review date. The
   records table for both paths (the existing report's table, updated: hosted traces exist,
   browser error reports added). Uses D1, D4–D8, D11.
2. **The problem and the requirements.** Lead with the 2026-10-17 incident as the reason the
   records matter, then R1–R8, with R8 stated as learned from that incident. Uses 1.1.
3. **The batch path.** Kept from the existing report: the trace, cases and their local copy, the
   prompt log, the game record and `calls.json`. Uses D2, D3.
4. **The served path.** The event log, the capture, the ledger, error reports (server and browser),
   the trace. Uses D4–D8.
5. **Following one turn across the records**, and what a missing record can and cannot show. From
   U8 3.4, including the failure that starts in the browser. Uses R8.
6. **Rebuilding a turn.** Kept from the existing report.
7. **The decisions.** In the order of 1.2, each written as the guide says: decision and reason,
   alternatives considered, the finding it rests on, then the cost.
8. **Provenance.** The fingerprint's contract and its gaps, in short, linking to the fingerprinting
   report for the mechanism. Uses D9–D11.
9. **Incidents.** The existing five, plus the 2026-10-12 unpriced-model warning and the 2026-11-16
   trace-store check.
10. **What is not recorded.** Regrouped as U8 3.6 does: things that leave no record (group A) and
    trouble nothing notices while it happens (group B), with the improvements row for each.
11. **Code and data.** Updated paths.

### Which decisions are told in full, and which get one line

| Decision | Treatment | Why |
|---|---|---|
| D3 local copy primary | Full | Alternatives considered at the time, an incident with numbers before and after, and a later event (the 2026-07-21 deletion) that tested it |
| D4 one trace per task run | Full | A dated first design, its failure, and its replacement |
| D6 prompt capture | Full | The record that settled the 2026-10-17 diagnosis; its limits (end-only, audit not installed) affect what the page may claim |
| D7 usage ledger | Full | A clear reason in the code and a dated incident behind one detail; chapter 6 reads it |
| D8 error reporting | Full | Content plan claim 6 needs the exact scope; the SDK-defaults finding is the concrete evidence |
| D9 fingerprint | Full, short, linking to the fingerprinting report | Alternatives weighed at the time; the 2026-11-16 corrections change what may be claimed |
| D11 hosted release stamp | Full, short | The 2026-11-16 measurement is the only check of hosted traces on record |
| D1 Langfuse | One paragraph | Judgment only, and its alternatives were recorded after the choice (hole 7) |
| D2 freeze at decision time | Folded into D3 | Same records, same evidence |
| D5 served cases not saved | One line, under "What is not recorded" | No reason recorded |
| D10 drift guard | One line, or a dated note if the deletion is committed | Its code may be removed (hole 10) |
| D12 client at start-up | One paragraph | A real lesson with a dated origin, but no incident and not deployed; the write-up page does not need it |

### What the report adds beyond the notes

Little for the write-up page's main point, and some for its accuracy. The page's argument (records
written separately disagree, and the disagreement located the 2026-10-17 fault) and its current
state are already in U8 Part 3 and U9 Part 3. The revision adds four things a page needs and the
notes do not give together:

- **Dated origins and alternatives weighed at the time** for D3, D4, D9 and D12. The notes give
  the alternatives as general design tables (U8 and U9 Part 4) without saying which were weighed
  when the decision was made.
- **The batch path** (cases, the local copy, the 422 collapse, the turn rebuild), which U8 does not
  cover.
- **Corrections the content plan depends on.** Claim 8 (whether hosted games are traced) is partly
  answered by the 2026-11-16 check. Claim 12's wording ("its backend field is wrong for runs on
  Claude, and the prompt hash misses the role cards") holds only for results stamped before
  2026-11-16. Treatment row 15's "only the git SHA as the trace release" is wrong.
- **One report to link to.** Today the page's evidence link would point to a report that
  contradicts the notes in five places.

If the owner prefers not to revise, the corrections in the last two points still have to reach the
content plan and treatment table before the page is drafted.
