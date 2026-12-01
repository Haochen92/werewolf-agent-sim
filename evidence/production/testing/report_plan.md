# Plan for report T: what the tests establish

*Gathered on 2026-11-18 from the notes, the testing guides, the deploy log and git history, read at
that date. Awaiting the owner's review. Nothing here is page copy.*

**Read this first: several decisions are moving this week.** On 2026-11-18 the working folder holds
uncommitted changes to the tests that another agent is still making: closed-experiment code and its
tests are being cut, the paid tests are being renamed from `live` to `contract` and moved to
`tests/contract/`, and new markers (`slow`, `timing`, `integration`) are being added. Every "Stage"
field below says what was observed in the working folder on 2026-11-18. It can be out of date
within a day.

Report T covers testing once, for the backend and the frontend, as the owner ruled on 2026-11-14
([treatment map, section 6, ruling 9](../../../writeup/_planning/production_and_frontend_treatment.md)).
It is about the decisions on testing itself. The claims each check protects (leaks, restarts, keys)
belong to the other reports and appear here only as the subject of a check.

## Part 1: the gathered material

### 1.1 The requirements

Taken from [`docs/testing.md`](../../../docs/testing.md) (written 2026-11-17) and the note's Part 2
([U13](../../_study/engineering_notes/13_testing_and_verification.md)).

1. The default test run costs nothing, makes no network call, and gives the same result on every
   run and on any machine (guide, section 2).
2. Each claim that would cost most if false has a check of the claim itself, and that check must
   still be able to fail (guide, section 1).
3. A prompt, the browser events and the API change only on purpose, and any change is seen in a
   test (guide, sections 1 and 3).
4. A reported pass says which commands ran, what was replaced by a test double, which goldens were
   regenerated and why, and what was not run (guide, section 4).
5. A coding agent can find out what to test, how to run it and what to report without asking the
   owner (note, section 4.5; guide, opening paragraph).
6. The pages, as a browser draws them, can be checked without the owner at the screen
   ([`frontend/playwright.config.ts`](../../../frontend/playwright.config.ts), header comment).

### 1.2 The decisions

Ten decisions. Decisions 8 and 9 are kept apart: one is about when tests run, the other about what
an agent is told to run.

#### Decision 1. The tests are organised around a short list of the claims that cost most if false

| Field | Content |
|---|---|
| Decision | The testing guide names seven claims, each with the tests that check it (no seat's prompt holds another seat's private information; night actions are settled by the rules; every deduction fact in a prompt is true; a player's key is never written out; a prompt changes only on purpose; the server and the browser agree on the API; a game survives a restart). A change that touches one needs a test of that claim. |
| Chosen over | Writing tests feature by feature with no list, which is how the suite was built: "I did not write a ranked list of claims first" (note, Part 2 opening). A ranked list written before the tests is **listed in the note** (Known gaps, row 8) as the improvement. |
| Reason | The note: "the number of tests is a poor measure". Surviving a restart is near the top by cost, and its automatic tests replace the main part of the real recovery mechanism; "a ranked list written before the tests would have made that visible" (note, Part 2, step 1). |
| Cost | The list was written after the tests, so it records what exists rather than what was planned. Three of the seven checks are partial: the restart tests use test doubles only, the audit of hosted games for leaks exists and is not scheduled, and the key search does not cover the database, the events or the trace (note, Part 3, decision 1; [test map](../../_study/engineering_notes/working/u13_test_map.md), finding 10). The guide's table is not ranked. |
| Rests on | Judgment, from a reading of the tests on 2026-11-17. |
| Origin | 2026-11-17: the note's Part 2, step 1, and the guide's table. The owner's scope ruling of 2026-11-14 set "what to test" as the first topic ([seed notes](../../_study/engineering_notes/working/u13_seed_notes.md), "Scope for U13"). |
| Stage | Written in the guide, which is in the working tree only (untracked). The note is committed (`4f93ecd8`, 2026-11-17) with later uncommitted edits. |
| Where it is written | Note Part 2 step 1 and Known gaps row 8; [`docs/testing.md`](../../../docs/testing.md) section 1; test map section 1. |

#### Decision 2. The default tests replace the model with a scripted one; what a real model does is measured outside the test suite

| Field | Content |
|---|---|
| Decision | Every default test answers model calls with a scripted model that fills any output format with legal values chosen at random. Whole games run on the real graph and the real translator this way. A change meant to alter a model's behaviour needs a measured run with the real model, in `evaluation/` and `evidence/`, with its sample size stated. |
| Chosen over | Tests that call the real model. **Listed in the note** (section 2.4, the table of cost against what a pass shows); no dated record shows it weighed for this project. |
| Reason | The guide: "A test cannot show what a model does"; a scripted test shows that a prompt is built as intended, "and nothing about how a real model responds to it" (guide, section 1). The commit that added the whole-game tests gives their purpose: "An offline whole game per lineup runs on the real graph with a scripted model through the translator and pins the rules random play cannot reach" (`e874d2d9`, 2026-10-09). |
| Cost | No default test shows what a real model says, how often its answer fails validation, or how long a turn takes (note, Part 2, step 2). The only automatic check of real models is the paid structured-output test (decision 3), run by hand. |
| Rests on | Judgment. One measurement shows the split in practice: for the quoting change of 2026-11-17, 28 deterministic tests showed the prompt renders as intended, and a separate experiment with real model calls (438 calls, $0.34) found that votes by village-side seats for the innocent player a forged line named fell from 24 of 33 to 14 of 33 (note, Part 2, step 5). |
| Origin | The scripted whole-game tests: commit `e874d2d9`, 2026-10-09. The written rule: the guide, 2026-11-17. |
| Stage | The scripted tests are committed. The written rule is in the working tree only. |
| Where it is written | Note Part 2 steps 2 and 5; guide section 1; [`tests/engine/test_ten_seat_game.py`](../../../tests/engine/test_ten_seat_game.py) (`_fill`, `_FakeLLM`, `_script_the_model`). |

#### Decision 3. Tests that call paid models are excluded from the default run by a marker

| Field | Content |
|---|---|
| Decision | A test that calls a real model provider carries a marker, and the default run deselects it. The main such test asks each menu model (10) for each seat's output format (17), 170 cases, and checks that the reply validates. From 2026-09-10 the marker was `live`. In the working folder on 2026-11-18 it is being renamed `contract` and the folder `tests/live` moved to `tests/contract`. |
| Chosen over | Running the paid test on a schedule and recording each run is **listed in the note** (Known gaps, row 4) and in [improvements.md](../../_study/engineering_notes/improvements.md) row 53 as an improvement, not as an alternative weighed in 2026-09. |
| Reason | The commit that added it: "Marked live; pyproject now defaults to -m 'not live' so bare pytest stays offline" (`58a6feb0`, 2026-09-10). The comment in `pyproject.toml` at that commit: "never run by accident". The reason for the 2026-11-18 rename to `contract` is not recorded; the new marker's description is "calls a real outside provider; costs money". |
| Cost | The check runs only when someone runs it by hand. The only recorded run is the note in the test file, dated 2026-09-10; the note says "I did not look for later runs" (note, Part 2, step 2). A provider change can break structured output until a real game fails (Known gaps, row 4). |
| Rests on | Judgment. |
| Origin | Commit `58a6feb0`, 2026-09-10. The rename: the working folder, 2026-11-18, no written record. |
| Stage | The `live` marker and the default deselection are committed. The rename to `contract` is in the working tree only. [`CLAUDE.md`](../../../CLAUDE.md) (uncommitted) and `docs/testing.md` still say `-m live` and `tests/live`. |
| Where it is written | [`pyproject.toml`](../../../pyproject.toml), `[tool.pytest.ini_options]`; `tests/contract/test_model_structured_output.py` (module note); test map section 5; note Appendix. |

#### Decision 4. The tests are grouped into sets by marker, and the slow tests leave the default run

| Field | Content |
|---|---|
| Decision | In the working folder on 2026-11-18, `pyproject.toml` declares four markers: `slow` ("takes over 20 seconds in the full run on the development machine (a starting value)"), `integration` ("needs a service started for the test run, such as a database container"), `contract` (decision 3) and `timing` ("waits real time and asserts a time window; can fail on a slow machine"). The default run is `-m 'not contract and not slow'`; the comment says `-m "not contract"` runs everything free. Ten deduction tests carry `slow` and six session timer tests carry `timing`. No test carries `integration` yet (a text search on 2026-11-18). |
| Chosen over | The test map of 2026-11-17 (section 8, decision 1) put the question to the owner: which groups run on every push, which on a schedule, which by hand, with the ten deduction tests as candidates for a `slow` set and the roughly 180 evaluation tests on closed research as candidates for a set outside the default. It lists the options; no record shows how they were weighed. **Listed in a dated working record**, not shown as considered. |
| Reason | The `pyproject.toml` comment: "the slow ones wait for the full local run". The measurement behind it: in the full run of 2026-11-17, the ten slowest tests were all deduction tests over random games, six taking 73 to 101 s and four 22 to 26 s, about 9.5 minutes together of a run of 13 minutes 38 seconds (test map, finding 6; note, Part 2, step 4). For `timing`: the test map's finding 9 says the timer tests "could fail on a loaded machine (inferred, not measured)". |
| Cost | The default run no longer runs the random-night deduction tests, which are the evidence the guide names for "every fact the deduction engine writes into a prompt is true". The guide still says the default run takes "about 14 minutes; about 10 of them are the deduction engine's random-game tests", and still requires "the whole default set" before a change counts as finished. Whether the guide will require the slow set too is not recorded. `timing` tests stay in the default run, so that marker labels a known risk without moving the tests. |
| Rests on | Measurement for `slow` (durations of the 2026-11-17 run). Judgment for `timing` (inferred). `integration` has no test yet. |
| Origin | The `slow` marker existed and was used by no test before this week (test map, finding 6, 2026-11-17). The four-marker scheme: the working folder, 2026-11-18, with no written record beyond the marker descriptions. |
| Stage | In the working tree only, and being changed while this plan was written. |
| Where it is written | `pyproject.toml`; test map sections 1 and 8; guide section 2 (which describes the scheme before this change). |

#### Decision 5. Code from closed experiments is deleted together with its tests; what runs in production or evaluates the current system stays

| Field | Content |
|---|---|
| Decision | The rule: "Code stays if it runs in production today (the server, the game engine, the consolidation tick, the batch runner) or evaluates the current version of the system." Code left over from a past experiment or design is deleted with its tests, after an annotated git tag marks the last commit that holds it. The owner ruled on 2026-11-18. Cut: groups A, B, C1, C2, C3, D, E, F, G, H (the scorers only), J and K, the two nine-seat leak checks, and three experiment scripts that needed the cut code: 112 files, 24,072 lines, 208 tests. The default set went from 2,482 tests (2,481 passed, 1 skipped) to 2,312 (2,310 passed, 1 failed, 1 skipped). Kept for later rulings: C4, I, L, M, the manual labelling tools, the notebooks and the other experiment scripts. |
| Chosen over | Keeping the tests of closed research in a set outside the default run. The test map named this on 2026-11-17 (section 8, decision 1), and the cut list chose deletion the next day. No record says why deletion was preferred. **Named at the time; the weighing is not recorded.** |
| Reason | The rule above, and the lifecycle in [`CLAUDE.md`](../../../CLAUDE.md) ("a finished study's runner is deleted and git keeps it"), which the cut list cites. One ordering reason is recorded: the production consolidation code had almost no tests of its own, and "deleting the research tests as they are would remove the only tests of that logic", so those 39 tests were pointed at the production file first ([cut list](../../_study/engineering_notes/working/u13_cut_list.md), section 1). The cut list's title says the cut comes "before CI"; why the cut had to precede CI is not written. |
| Cost | The cut code no longer runs from the main line; the tag `pre-test-cut-2026-11-18` keeps it. About seven scripts in `evidence/memory_system/v7/` import the cut loop and stop running (cut list, section 3). Of the 39 consolidation tests now aimed at the production file, 38 test it and one fails; it waits for the owner's ruling. Links from `evidence/` and `writeup/` to cut paths were not checked. |
| Rests on | Judgment, using a read-only map by a coding agent of which file imports which; seven of its claims were checked by a second read (cut list, "How the list was made"). Nothing was run except test collection before the cut. |
| Origin | 2026-11-17 test map (the question); 2026-11-18 cut list (the rule and the ruling). |
| Stage | In the working tree only. The annotated tag `pre-test-cut-2026-11-18` exists, on commit `acd4b3ad`. |
| Where it is written | [u13_cut_list.md](../../_study/engineering_notes/working/u13_cut_list.md) (outcome paragraph and sections 1 to 4); test map sections 4 and 8. |

#### Decision 6. Outputs that must change only on purpose are pinned by exact goldens, regenerated by a named command, with the whole difference read

| Field | Content |
|---|---|
| Decision | A golden is a saved output that a test compares with the new output, whole. Five kinds: the day-discussion prompt for each of the ten roles, two translator goldens (every browser event of a whole game), the saved API description from which the frontend's types are generated, the frontend's beat goldens, and 99 screenshot goldens with 0.5% of pixels allowed to differ. Each has a regeneration command in the guide, and is regenerated only after a change meant to alter it, with the whole difference read. |
| Chosen over | Translator: the goldens were added beside the property tests, not in place of them: "The property tests say the output is well-formed; these say it is unchanged" (`84ffd464`, 2026-09-13). API: before 2026-09-15 the frontend's types were generated from a running server on demand; the commit replaces that design (`440563a2`). Both are **considered at the time**, since the commits name the other design. For the prompt and the beat goldens no alternative is recorded. |
| Reason | Translator: the sentence above. API: "nobody ran the generator and the committed contract fell 450 lines behind" (`440563a2`, 2026-09-15). Prompt: "a golden of the AI discussion prompt for all six roles proves AI-only games are unchanged" when the draft preview was added (`d9e0bfee`, 2026-09-29; now ten roles). Beats: they "hold the cutter to `beat_sheet.md`" ([frontend testing guide](../../../frontend/docs/testing.md), "What the goldens pin"). The rule to regenerate every screenshot (`--update-snapshots=all`): plain `--update-snapshots` rewrites only goldens that fail, so a small deliberate change under the 0.5% tolerance is never written ([frontend lessons](../../../frontend/docs/frontend_lessons.md), S5, 2026-10-15). |
| Cost | A golden shows that the output has not changed, not that it is correct. The prompt golden is built from one hand-written game state on day 3, so a section that state leaves empty is not checked (note, Part 2, step 2). The two ten-seat replay games have no whole beat golden. Regenerating without reading the difference removes the protection. The API test covers the API's shape, not the rules for which seat may see which event: the browser suite keeps its own copy of those rules, which on 2026-10-26 already lacked two event types, `uses_remaining` and `night_record` (frontend testing guide, "What none of this covers"). |
| Rests on | Incident for the API golden (the contract 450 lines behind) and for the regenerate-all rule (lesson S5). Judgment for the others. |
| Origin | Translator 2026-09-13 (`84ffd464`); API 2026-09-15 (`440563a2`); beat goldens 2026-09-25 (`0bc8f31e`); screenshot goldens 2026-09-25 (`c33e45e2`); prompt 2026-09-29 (`d9e0bfee`); regenerate-all rule 2026-10-15 (`1588bec9`). |
| Stage | All committed. The table of regeneration commands in `docs/testing.md` is in the working tree only. |
| Where it is written | Guide section 3; frontend testing guide; note Part 2 step 2 ("Goldens") and Part 1 section 2.5; the commits named above. |

#### Decision 7. The frontend's browser tests run headless in Chromium against a mocked API, as the way an agent sees the pages; they are not a gate

| Field | Content |
|---|---|
| Decision | Playwright drives the real pages in headless Chromium. Every API call is answered by `page.route` from games bundled with the frontend; no server runs. Tests are of two kinds: screenshots compared with goldens, and behaviour (clicks, keys, typing, then checks on attributes, text and what was posted). On 2026-11-17 there were 8 spec files, about 115 tests and 99 screenshots (note, Part 2, step 2). A run uses a scratch copy of the frontend on port 3121, regenerates every golden, and keeps only the differences the change explains. |
| Chosen over | Storybook, for the workbench the suite drives: the owner's ruling of 2026-09-25 chose a workbench route and deferred Storybook ([stage_architecture.md](../../../frontend/docs/stage_architecture.md), section 1, ruling 1). **Considered at the time**, though as a choice about the workbench rather than the test tool. WebKit for the behaviour tests is **listed** under "Later, not now" in the frontend testing guide, with its reason (WebKit draws fonts differently, so screenshots would need a second set of goldens). Running the suite against the real server: no record. |
| Reason | "It is how an agent sees the stage without the owner at the screen; not a CI gate until the scenes stop moving" (`playwright.config.ts`, header; the same in stage_architecture.md section 7). The scratch-copy procedure: several agents work in the repository at once, and "a run against someone else's build proves nothing" (frontend testing guide, "How a run is done here"). Why the API is mocked rather than served: not recorded. |
| Cost | Chromium only, so nothing in WebKit or iOS Safari is checked; "every Safari crash this project had was found" on the owner's phone. The real server is not exercised. The browser suite's copy of the server's visibility rules can drift unnoticed (decision 6, cost). Sound and accessibility are not checked. A full run takes about 16 minutes. |
| Rests on | Judgment for the design. Incidents for the limits: the Safari crashes found only on the phone (frontend testing guide). |
| Origin | 2026-09-25: `c33e45e2` ("Playwright to see the stage headless and hold screenshot goldens") and the owner's workbench ruling. The run procedure was written into the frontend testing guide on 2026-10-15 (`bd3bf551`). An owner's ruling recorded in the deploy log on 2026-10-18 (entry at `6fc5706c`): for a picture swap, "only the specs that show the pictures ran". |
| Stage | Committed and in use before frontend releases (decision 8). Not a gate. |
| Where it is written | [Frontend testing guide](../../../frontend/docs/testing.md); `frontend/playwright.config.ts`; stage_architecture.md sections 1 and 7; [deploy log](../../../frontend/docs/deploy_log.md). |

#### Decision 8. There is no CI; tests are run by hand on the working folder, and a release runs a check inside the new image, not the test suite

| Field | Content |
|---|---|
| Decision | No CI configuration, no active git hook and no Makefile exist, and no release step runs the tests (note, Part 2, step 4; [U14](../../_study/engineering_notes/14_operations.md), section 3.1). The release procedure, which settled across the deploy log's entries and is written in no document of its own, builds the image from a clean checkout of the commit, runs a start-up check inside the new image with production's settings, and smoke-tests after the swap. CI is planned: "Setting up CI is a separate build task after the note" (seed notes, owner's scope ruling, 2026-11-14). |
| Chosen over | CI on every push, and a release step that refuses a revision without a recorded pass: **listed in the note** (Known gaps, row 1) and in U14 Part 4 ("A pipeline that runs on every merge"). No record shows CI weighed when the project started. |
| Reason | Why the project has had no CI is not recorded. For the frontend, the Playwright config says the suite is "not a CI gate until the scenes stop moving". What a CI run would include is open (test map, section 8, decision 1). |
| Cost | "A pass in my system means: on my machine, on the files in the working folder at that moment, with the paid tests left out. It is not a record that the released revision passed" (note, Part 2, step 4). Some memory tests use a real Postgres when a database address is set, as on the owner's machine, so the same command tests more there than on a clean machine ([improvements.md](../../_study/engineering_notes/improvements.md) row 55). The guide's rules for agents are not enforced (Known gaps, row 9). |
| Rests on | Judgment. The deploy log shows that, without a rule, tests were run by hand before many releases: for example "Python suite 1701 passed and full e2e 175/175 on a clean build of this HEAD before the build" (2026-10-17, `9c87b441`); "Python suite 2282 passed on the clean worktree (one environment-only failure: the untracked `memory_stores`), full e2e 193/193" (2026-10-21); "Engine and server suites 1144 passed in the worktree" (2026-10-26). The start-up check inside the image is in 8 entries from 2026-09-17 (deploy log, header). |
| Origin | No dated decision against CI exists. The plan to add it: 2026-11-14 (seed notes). The start-up check: 2026-09-17 (deploy log). |
| Stage | CI: chosen, not built; its contents undecided. The release procedure: in use, by hand. |
| Where it is written | Note Part 2 step 4 and Known gaps rows 1 and 9; U14 sections 3.1 and Part 4; deploy log header and entries; seed notes "Scope for U13"; improvements rows 48 and 55. |

#### Decision 9. A written testing guide tells coding agents what to test, what to run and what to report

| Field | Content |
|---|---|
| Decision | [`docs/testing.md`](../../../docs/testing.md), pointed to from `CLAUDE.md`, gives: state the claim before the test; assert behaviour, not implementation; for a fault being fixed, write the test first and see it fail; run the whole default set once before reporting a change to `Agents/`, `server/`, `evaluation/` or `tests/` as finished; report the commands and counts, each new test with how it was shown able to fail, what was replaced, each regenerated golden and why, and what was not run; never weaken, skip or rerun a failing test until it passes; say "the tests pass on the working folder", not "validated". |
| Chosen over | Not recorded. CI as the enforcement of the same rules is **listed in the note** (Known gaps, row 9). |
| Reason | "A coding agent writes most of my test code. My part is to decide what has to be tested, to direct the agent, and to judge whether its tests are meaningful evidence" (note, opening). Section 4.5 of the note gives the three things to establish before delegating. The rule to run the whole default set rests on a dated case: on 2026-11-17 the full run of the engine tests showed that the quoting change had weakened three leak checks (Python's `repr` writes an apostrophe as `\'` when a string holds both quotation marks, so a search for leaked text would miss it), which the tests written for the change could not show (note, Part 2, step 5). The rules on random seeds and threads follow the Vigilante case (decision 10). |
| Cost | Nothing enforces the guide. On 2026-11-17 the note said: "No change has been made under it yet, so whether agents follow it is not known." Which test failed in the `repr` case is not recorded. |
| Rests on | Judgment, with one incident (the `repr` case, 2026-11-17) behind the full-run rule. |
| Origin | The owner's scope ruling, 2026-11-14 (seed notes, item 3: "Setting tests up so an agent can work with them … a written rule for 'done'"). The guide was written on 2026-11-17. |
| Stage | In the working tree only: `docs/testing.md` is untracked and the `CLAUDE.md` pointer is uncommitted. Parts of it are already out of step with the working folder (decisions 3 and 4). |
| Where it is written | `docs/testing.md`; `CLAUDE.md` "Tests"; note sections 4.5 and Part 2 step 4. |

#### Decision 10. The Vigilante test that passed or failed by thread order was repaired by fixing the situation it sets up, not by changing what it asserts

| Field | Content |
|---|---|
| Decision | `test_a_human_vigilantes_shot_is_spent_once_across_the_pause_and_resume` plays a whole game in which a person's seat is the Vigilante (two bullets) and checks that one shot went ahead and one bullet is left after the game pauses for the person and resumes. The repair: no scripted player may choose the Vigilante as the target of anything (a kill, a block, a sigil, a vote), so it cannot die or be blocked, its night-1 shot always goes ahead, and the test's two assertions hold in every game a correct engine plays. |
| Chosen over | **Considered at the time** ([experiment log](../../_study/engineering_notes/vigilante_test/experiment_log.md), 2026-11-17, "the repair chosen, and why"): (a) count shots from the night metric and assert that bullets left equal two minus shots, rejected because in a game where no shot goes ahead the test "would pass while checking nothing about a double spend"; (b) a scripted model independent of thread order, such as a generator per seat, rejected for this repair because each seed would still play one fixed game and the other whole-game tests' games would change, "still worth considering for the file as a whole"; (c) running the thread pools with one worker, rejected because "the test exists to check the pause and resume of the night's parallel turns". |
| Reason | The diagnosis: the scripted players share one `random.Random(5)` while the seats' night turns run on parallel threads, so the game played follows the thread schedule; and the test counted shots from night records, which the engine by its own rule does not keep for a seat that dies that night. Every observed failure was the Vigilante dying on the night it fired. |
| Cost | The test no longer plays games in which the Vigilante is killed or blocked on the night it fires, nor, as a side effect of how the filter is written, games in which it is voted out later. No other test was found that checks the bullet count in those games (a search of test names). The other whole-game tests in the file share the same scripted players, so their games also vary by thread order; whether any can fail by chance was not examined. |
| Rests on | Measurement (see 1.3 for the runs). |
| Origin | The test: commit `38bb17ab`, 2026-10-26. The variation found: 2026-11-12, while writing U2 (U2 section 3.7, gap 5). The repair: 2026-11-17, commit `33e67bd4`. |
| Stage | Committed, not pushed (log, entry "2026-11-17, later"). [improvements.md](../../_study/engineering_notes/improvements.md) row 15 and its record still say "not committed". |
| Where it is written | The experiment log; note Part 2, step 5; seed notes (the 2026-11-12 entry); improvements.md row 15 and "A test that passed by thread order"; [measurements/README.md](../../_study/engineering_notes/measurements/README.md). |

### 1.3 Incidents and measurements

| Date | What happened or was measured | Record | Supports |
|---|---|---|---|
| Before 2026-09-15 | The frontend's committed API contract fell 450 lines behind the server, because its types were generated from a running server on demand and nobody ran the generator | Commit message `440563a2` | 6 |
| 2026-09-17 onwards | A start-up check inside the new image before the swap, in 8 deploy entries | Deploy log header | 8 |
| 2026-10-15 | A small deliberate change stayed under the 0.5% screenshot tolerance and was never written to its golden by `--update-snapshots`; recorded as a lesson | Frontend lessons S5; commit `1588bec9` | 6, 7 |
| 2026-10-17 to 2026-10-21 | Python suite runs before releases record "one environment-only failure: the untracked `memory_stores`" (entries at `ac7acec7` on 2026-10-17 and `1218ab5b`/`dbd90b7d` on 2026-10-21, and the full run noted on 2026-10-21 at `957d0b2e`). The test map found the same dependence on 2026-11-17 (finding 5: a test asserts that the git-ignored folder `memory_stores/v6_1` exists) | Deploy log; test map finding 5 | 8 |
| 2026-10-17 | "Full e2e on a scratch build first: 173 of 175, the two failures a flaky guide test (passed on rerun) and a workbench beat index my change shifted" | Deploy log, entry at `c00ec36c` | 7, 8 |
| 2026-11-12 | Replays of the Vigilante test, with and without the thread-pool setting of the time. The records say 2 failures in 10 runs with the setting and 4 in 10 without | improvements.md record; `measurements/u2_diag_vig.py`, `u2_diag_runs.txt` | 10 |
| 2026-11-17 | The default run: 2,481 passed, 1 skipped, 170 deselected, 818 s (13 min 38 s); ten deduction tests took about 10 of the 13 minutes. Frontend unit tests: 1,607 in 73 files, passed in 56 s | Note Part 2 step 4 and Appendix | 4, 8 |
| 2026-11-17 | The full engine run showed three leak checks weakened by the quoting change (`repr` escaping) | Note Part 2 step 5 | 9 |
| 2026-11-17 | Quoting experiment with real models: 438 calls, $0.34, village-side votes for the named innocent fell from 24 of 33 to 14 of 33; a second run with no attack, 112 calls, $0.11, found no change it could detect | Note Part 2 step 5; `evidence/agent_boundaries/forged_speaker/report.md` | 2 |
| 2026-11-17 | The unchanged Vigilante test failed in 1 of 30 runs, each in a fresh process | Experiment log | 10 |
| 2026-11-17 | Probe replays: with today's pools, 20 runs with the hash seed random and 20 with it fixed gave 20 and 20 different sets of night choices, 1 failure each; with one worker per pool, 20 and 10 runs gave one set each, 0 failures. The bullet was spent once in all 70 | Experiment log; `measurements/u13_vig_probe_runs.txt` | 10 |
| 2026-11-17 | The repaired test failed on the bullet count under two deliberate double spends and passed on the unbroken engine, each run once | Experiment log; `measurements/u13_vig_mutations.py` | 10 |
| 2026-11-17 | The repaired test passed 100 of 100 runs; 40 probe replays never targeted the Vigilante and left one bullet each time; `tests/engine` passed 1,436 | Experiment log | 10 |
| 2026-11-18 | The cut: 112 files, 24,072 lines, 208 tests removed; the default set went from 2,482 to 2,312 tests (2,310 passed, 1 failed, 1 skipped) | Cut list, outcome | 5 |

### 1.4 Holes, as questions for the owner

1. **Why the project has had no CI until now.** No record gives a reason. Is it one the report
   should state (for example a choice to defer it), or should the report say only that there is
   none and that it is planned?
2. **What the first CI run will include.** The test map leaves the sets open (section 8, decision
   1). Is the plan that CI runs `-m 'not contract and not slow'`, and does anything run the slow
   deduction tests and the Playwright suite on a schedule?
3. **The `slow` set and the guide.** With `slow` out of the default run, the random-night tests
   behind "every fact the deduction engine writes into a prompt is true" no longer run by default.
   Should "before a change counts as finished" require `-m "not contract"`, at least for changes
   under `Agents/deduction`? The guide's 14-minute figure is now out of date.
4. **Why `live` became `contract`.** No record gives the reason for the new name. `CLAUDE.md` and
   `docs/testing.md` still use `live`; will they be updated with the change?
5. **Why deletion over a separate set.** On 2026-11-17 the test map named a set outside the default
   for the tests of closed research; on 2026-11-18 they were deleted. What decided it? And why
   did the cut have to come before CI, as the cut list's title says?
6. **The one consolidation test that now fails** against the production file: is the production
   code or the research copy right? Until this is ruled, the default run has a known failure.
7. **Why the browser suite mocks the API** instead of running against a real server. No record
   gives a reason.
8. **Two sources disagree on the 2026-11-12 Vigilante counts.** improvements.md, the seed notes,
   the note and the experiment log say 2 failures in 10 runs and 4 in 10. The saved file
   `measurements/u2_diag_runs.txt` holds 8 lines per setting; counting the lines with
   `fired=0` gives 2 of 8 and 4 of 8 (counted for this plan, not in any record). Were two runs per
   setting lost from the file, or were there 8? The seed notes also call the rate "roughly a third",
   which the experiment log calls "a separate, unrecorded count".
9. **improvements.md row 15** still says the Vigilante repair is not committed; the log records the
   commit `33e67bd4`. Should the row be marked done?
10. **The live check's last run.** Has `-m live` (now `-m contract`) been run since 2026-09-10?
11. **Was the testing guide used for the 2026-11-18 changes?** The note said no change had yet been
    made under it. If the cut and the marker change were reported in the guide's format, that is
    the first evidence of agents following it, and the report could say so.
12. **The scope of "decided".** Stage fields above mark the cut, the markers and the guide as "in
    the working tree only". Which of them does the owner consider decided and waiting only for a
    commit, and which still open?

## Part 2: the proposed narrative

**What the report exists to establish.** In this project a passing test shows that one stated
claim held, with the model scripted, on the working folder of one machine. The testing decisions
are about which claims get a check, keeping each check able to fail, and stating what each pass
leaves out. The Vigilante case shows all three on one test.

**Version line.** The report should state the commit it describes. It cannot be written against a
single commit until the cut, the markers and the guide are committed (holes 2 to 6 and 12).

### Sections, in order

1. **The current design.** What runs by default, what is excluded and why, the counts after the
   cut, where tests live, and that nothing runs them automatically. Decisions 3, 4, 5 and 8, one
   paragraph, numbers dated.
2. **What a pass shows here.** The costliest claims and what is real in each check; the scripted
   model, and the line between a test and an evaluation, with the quoting change as the example of
   both kinds of evidence for one change. Decisions 1 and 2.
3. **Outputs that must change only on purpose.** The goldens and the API description, with their
   origins: the contract that fell 450 lines behind, the screenshot change that stayed under its
   tolerance. What a golden cannot show. Decision 6.
4. **The browser suite.** Built as an agent's view of the pages, not as a gate; what the mocked
   API and Chromium-only leave out; how a run is done with several agents in one repository.
   Decision 7.
5. **Which tests are kept.** The rule, the tag, the count before and after, and the one test that
   the cut exposed. Decision 5.
6. **What runs when.** The sets, the paid check, no CI and the plan for it, and what the deploy
   log shows was run by hand before releases. Decisions 3, 4 and 8.
7. **Rules for an agent writing tests.** The guide, with the `repr` case as the reason for the
   full-run rule. Decision 9.
8. **A test that passed by thread order.** Symptom, two candidate causes, the probe that separated
   them, three rejected repairs, the chosen repair and its cost, and the deliberate breaks that
   show the repaired test can still fail. Decision 10.
9. **Limitations.** The partial checks (restart, hosted leaks, key sinks), the browser suite's copy
   of the visibility rules, no WebKit or Safari, the paid check run by hand, the other whole-game
   tests that share the Vigilante's scripted players.
10. **Records.** Links.

### What is told in full and what gets one line

- **In full: decision 10.** It is the only decision with alternatives weighed in a dated record,
  measurements before and after, and a check that the repaired test can fail. It is also the
  write-up's example for "reading and debugging a test an agent wrote" (seed notes, scope item 4).
- **In full: decisions 2 and 6.** Decision 2 is what every other limit rests on. Decision 6 has
  two recorded origins with reasons (the API contract, lesson S5) and feeds chapter 8 row S6.
- **A paragraph each: decisions 1, 5, 7, 8, 9.**
- **One line each, until committed: decisions 3 and 4.** Their reasons are thin (a commit message
  and two `pyproject.toml` comments) and their stage is changing this week.

### What the report adds beyond the note

Little on the concepts; some on the history and the current state. The note's Part 2 and
`docs/testing.md` already state decisions 1, 2, 6, 7, 8 and 9 and their costs, and the experiment
log already tells decision 10 in full. What a report would add:

- the origin of each golden and of the paid-test marker, with the reason the commit gives (the
  contract 450 lines behind; "well-formed" against "unchanged"; "so bare pytest stays offline"),
  which the note does not give;
- the deploy log's record that suites were run by hand before many releases from 2026-10-17, with
  counts, which qualifies the note's "no step of a release runs the tests" (still true as a rule);
- the `memory_stores` failure, recorded in deploy entries a month before the test map found it;
- the decisions of 2026-11-18 (the cut, the sets, the rename), which the note predates.

So a report adds dates, reasons from commits and this week's decisions, not new understanding. For
the write-up, chapter 8 row S6 needs one paragraph that decision 6 supplies, and the planned
section on testing as a practice for agentic coding needs decisions 9 and 10, which the note and
the experiment log already hold. A report is worth writing only after this week's decisions are
committed; written now it would describe a working folder that is still changing.
