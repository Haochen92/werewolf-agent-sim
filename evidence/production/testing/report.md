# Testing and verification: what the tests establish

*System snapshot: backend test code at `2c41646b` (2026-11-18); CI workflow at `09647513`; deployed server image at `087812dd` (2026-11-19). Last reviewed 2026-11-20. Dates and commits are in the timeline at the end.* *Status update 2026-11-22: the server has run image `3c2430d7` since 2026-11-20. Its three changes are to what a hosted game records and are described in the [observability report](../../tracing/report.md); this report has not been re-reviewed against that image, and no game has been played on it either.*

## Overview

Werewolf is a hidden-role game played by ten seats, each controlled by a person or an AI player. The game engine enforces turn order and game rules, and calls a language model to choose moves for AI players. The web server runs hosted games, persists game state to PostgreSQL, and streams game events to browsers. The same engine also runs command-line batch games for experiments and evaluations.

The testing system checks game rules, LangGraph execution, prompt construction, state persistence, API compatibility, and browser behaviour. It does not test all of those behaviours together in one production-like run. Different tests replace different dependencies, so a passing result has to be interpreted in terms of what was actually exercised.

At the recorded snapshot, the backend contains 2,494 automated tests. Most were written by coding agents under the project owner's direction. Every test in the default backend run uses a scripted model instead of making paid language-model calls. The main question is therefore not how many tests pass, but which failures they could detect, where they run, and what remains outside their scope.

### Testing at a glance

| Test group | What it primarily checks | How and when it runs |
|---|---|---|
| Backend quick: 2,296 tests | Rules, prompts, whole-game execution with scripted models, API compatibility, and other fast checks | CI on every branch push; about 2 minutes |
| Backend default: 2,314 tests | Quick checks plus tests requiring PostgreSQL and real-time waits | `poetry run pytest` locally; about 3 minutes |
| Backend slow: 10 tests | Deduction correctness across thousands of generated legal nights | Added to a full local run; configured for CI on `main` |
| Provider format checks: 170 tests | Whether ten selectable models return the 17 required output formats | Paid calls, invoked manually; excluded from the default run |
| Frontend unit: 1,607 tests | Frontend logic and components | Run separately; not in CI |
| Frontend browser: about 115 tests | Browser interactions, replay sequencing, and visual regressions, including 99 saved screenshots | Headless Chromium with mocked API responses; run manually before frontend releases |

The backend rows overlap. The 2,314 default tests, the ten slow tests and the 170 paid provider checks together account for the 2,494 backend tests. The CI quick count differs from the local default because CI runs six real-time tests as a separate step, excludes eleven database integration tests from the quick job, and skips one test that needs an uncommitted file. Frontend counts were recorded a few days before this review.

The most important boundaries are:

- **Scripted models** check orchestration and expected prompt construction, not real-model decisions. Behavioural changes require separate evaluations using real models.
- **Database integration tests** exercise real PostgreSQL persistence and recovery, but most server tests record writes rather than perform them.
- **The browser suite** runs real pages against saved API responses, not a running backend. No automated test currently covers the browser-to-server path end to end.
- **CI** runs a quick suite on branch pushes. The broader `main` workflow is configured but had not yet completed a run on GitHub at the time of this report.

## 1. What the tests establish

The project identified seven high-consequence claims and added an eighth: that a game can run to completion. These claims were documented after much of the testing system had been built. Reviewing them exposed the absence of a real-database recovery test, which was added the following day.

The statements below are intended invariants, not guarantees proven for every possible execution. The middle column describes the supporting evidence; the last column marks its limits.

| Intended invariant | Current verification | Not established by that verification |
|---|---|---|
| A seat's prompt contains no other seat's private information | Nine checks inspect seat-specific prompt inputs in scripted games; seven also run during every real-model batch game | Hosted-game prompts are not audited on a schedule, although an audit is implemented and tested. The checks do not establish what a seat may disclose aloud. |
| Night actions resolve according to the rules | Unit tests exercise night resolution and game rules | The tests have not been systematically reviewed for missing cases. |
| Every deduction added to a prompt is true | Ten slow tests settle thousands of generated legal nights using real game code and fixed seeds | Scenarios outside the generator's coverage. |
| A complete game reaches its end and produces browser events | Whole games execute on the real LangGraph graph using scripted models | Failure modes and behaviour of real language models. |
| A player's API key is not persisted or logged | A synthetic key is injected into whole-game and refused-key scenarios; every database table and the log are searched | Data sent to the tracing service, or a key returned only in part by a provider. |
| Prompts change only when intended | A golden snapshot compares the full day-discussion prompt for all ten roles in one hand-crafted game state | Whether the prompt is good, or changes to sections that are empty in that state. |
| The server's declared API and the browser's generated types stay aligned | A stored API description is compared with the server's current description | Whether server and browser agree on which events each seat may see. |
| A hosted game can resume after a restart | A game pauses for a human, persists through real PostgreSQL, resumes, and runs to completion | A process terminated in the middle of a database write. |

A passing test supports a particular claim under its chosen conditions; it does not turn the claim into a universal guarantee. The following sections explain those conditions.

## 2. Test architecture: what is real and what is replaced

A test double is a controlled replacement for a dependency. It can make tests faster, cheaper, and repeatable; in exchange, the test stops observing the real dependency's behaviour. Three boundaries shape the evidence in this project.

### 2.1 Language models are scripted in default backend tests

The scripted model generates legal output values from a seeded random generator. It allows an entire ten-seat game to run through the real LangGraph execution flow in seconds, without paid calls. These tests can examine state transitions, rule enforcement, prompt construction, game completion, and translation of engine steps into browser events.

They cannot establish how a real model responds to the constructed prompt, how often real output fails validation, or how long provider calls take. Those questions are handled separately through paid format checks and behavioural evaluations, both invoked manually. Scripted models were chosen on cost and practicality grounds; the project has no recorded measurement comparing this approach with real-model tests.

### 2.2 Most server tests replace persistence and game execution

Most server tests exercise the real API and game-session layer through a test client, but replace the game graph with scripted output and record database writes instead of persisting them.

That made the server suite insufficient for restart verification: until the integration tests were added, no automated recovery test exercised the actual PostgreSQL checkpoint saver. The last recorded manual restart check had been about three months earlier.

The eleven database integration tests now exercise the real game graph, session layer, and checkpoint saver against a PostgreSQL Docker container using the same database image as production. Each test receives an empty database. This is necessary because the checkpoint saver, the lesson store, and the game repository manage their own connections: rolling back a single test transaction would not isolate all their writes.

Database tests fail explicitly when Docker is unavailable rather than silently skipping. Earlier database-dependent checks could run only when the developer's configuration happened to point to a database, making the coverage environment-dependent.

### 2.3 Browser tests replace the backend

Playwright drives the real frontend in headless Chromium, but returns saved game data for API requests. This makes page behaviour and screenshots inspectable by coding agents without requiring the owner to drive the browser manually. The records do not establish why saved responses were chosen over a live backend.

The trade-off is a second source of truth. The frontend test fixtures duplicate some backend rules about which events a seat may see. At one recorded check, that duplicate already lacked two event types. A backend change to event visibility can therefore leave the browser suite passing even when its assumptions are outdated.

No automated check currently runs a real browser against a real server. The browser suite also covers Chromium only; Safari-specific behaviour is checked manually on a phone.

References: [backend testing guide](../../../docs/testing.md) · [serving and restart report, section 5](../serving_and_restart/report.md) · [frontend testing guide](../../../frontend/docs/testing.md)

## 3. Regression protection: golden snapshots and contracts

Some outputs have no simple property that would reveal every unintended change. A golden snapshot stores an expected output and compares it with the current output. It detects differences, but does not establish that the original output was correct.

| Reference output | What is compared | Why it exists |
|---|---|---|
| Day-discussion prompt golden | Complete prompt text for each of ten roles in one hand-crafted game state | Protects prompt wording, including changes that alter AI behaviour without changing a Python interface. Initially used to verify that a new feature left AI-only games unchanged. |
| Two translator goldens | Browser events from two complete games, produced by the server's engine-to-event translator | Existing tests checked event structure; these additionally detect unintended changes to the actual event sequence. |
| Saved API description | Server-generated API description against the committed copy used for frontend type generation | Introduced after generated browser types had fallen 450 lines behind the server. |
| Frontend replay-beat goldens | The ordered moments, or beats, presented during a replay | Holds replay sequencing against its documented specification. |
| 99 screenshot goldens | Rendered frontend scenes, allowing 0.5% pixel difference | Detects visual regressions visible to a coding agent. |

Two limitations apply.

**Coverage depends on the captured input.** The prompt golden protects only the game state it uses. Prompt sections that are empty for that state can change without triggering a difference.

**A snapshot is only meaningful when its changes are reviewed.** The guide requires deliberate regeneration and inspection of the complete diff, not automatic acceptance of a new output. Screenshot handling illustrates the risk: an earlier command updated only screenshots that failed, so a deliberate visual change smaller than the 0.5% threshold remained absent from the stored baseline. The workflow now regenerates every screenshot and retains only differences justified by the intended change.

The API description check guards the declared interface; it does not prove that browser behaviour matches the server's event-visibility rules. Likewise, the model-format tests establish compatibility with requested output structures when run, not the quality of the model's decisions.

References: [backend testing guide, section 4](../../../docs/testing.md) · [frontend lessons](../../../frontend/docs/frontend_lessons.md)

## 4. Verification through failures and investigations

A passing test is useful only if it can detect the failure it is meant to catch. This project uses deliberate faults, full-suite regressions, and targeted investigations to assess that ability. Four cases illustrate different problems.

### 4.1 Flaky Vigilante test: nondeterminism in scripted games

**Expected behaviour.** A whole-game test places a human in the Vigilante seat, which starts with two bullets. The game pauses for a human action, resumes, and runs the night's turns again. The test expects one shot to proceed and one bullet to remain.

**Failure.** The test failed once in 30 runs even though the game rule had not changed. The investigation compared two possible causes: thread scheduling and Python's process-dependent set ordering for strings. Four replay configurations controlled those variables.

**Finding.** Fixing set ordering had no effect. Under the engine's normal concurrent execution, 40 replays produced 40 different games; with night turns running one at a time, 30 replays produced the same game. The scripted players shared one random generator, so thread scheduling changed which random values each seat received. In failing games, the Vigilante fired and died that night. Because the engine does not retain a night record for a seat that dies during that night, the test counted no shot. The bullet was spent exactly once in all 70 replays. The assertion was sensitive to an uncontrolled game outcome, not to broken bullet accounting.

**Repair.** In this test, scripted players can no longer target the Vigilante. The test therefore reaches the situation needed to check that a shot proceeds. A weaker assertion, checking only that one bullet was consumed, was rejected because it would miss cases in which no shot actually proceeded.

**Verification and limit.** The repaired test passed 100 consecutive runs. More importantly, it failed against two deliberately broken engine variants: one that charged two bullets for a shot and another that charged a bullet every time the turn started. The trade-off is that this test no longer covers the Vigilante being killed or blocked. Other whole-game tests still share a random generator across concurrent scripted players; none has been observed to fail, but their potential for flakiness has not been investigated.

Reference: [Vigilante investigation](../../_study/engineering_notes/vigilante_test/experiment_log.md)

### 4.2 Prompt-formatting change weakened existing leak checks

Player messages were changed to appear as quoted, single-line text inside AI prompts. The purpose was to reduce the effect of messages impersonating the game master. Twenty-eight new tests checked the formatting.

A broader engine test run uncovered a separate problem. Three information-leak checks assembled prompt input with Python's `repr` and then searched for private text. Adding double quotation marks to messages changed how `repr` escaped apostrophes, so a leaked phrase such as `I'm the healer` would no longer match the test's search string. The game itself was not shown to leak information; the checks had become less capable of detecting a leak. The specific failing test that exposed this was not recorded.

This incident shows why targeted tests are insufficient on their own: the new formatting tests passed, but the change affected assumptions embedded in other tests.

A separate evaluation, not a scripted test, examined whether the prompt change influenced an actual model. Across 438 paid calls, votes against a falsely accused player fell from 24/33 to 14/33 in the recorded comparison. This is evidence from one model and three saved game positions, not a general guarantee against prompt injection, and the test suite does not repeat that evaluation.

### 4.3 Synthetic API key revealed a real persistence bug

A secret-leak test could pass vacuously if its scripted provider never returned the secret in an error message. To create a realistic failure path, the integration test made the scripted provider quote a synthetic API key in a refusal, then searched the database tables after the game.

The test found the key in a saved PostgreSQL checkpoint. The issue was fixed the same day and the fix is in the deployed image. The test demonstrates both the value of modelling a failure that can actually occur and the importance of exercising real persistence rather than a recorded write.

The coverage remains bounded: the current checks do not establish what the tracing service receives, and do not detect every possible partial disclosure of a key.

Reference: [keys and input report](../keys_and_input/report.md)

### 4.4 Earlier checkpoint-sharing design failed a concurrency check

A test asserting that two games on the same server should not block each other was run against the older design, which used one shared checkpoint saver. It failed. This is evidence that the check could distinguish the old concurrency behaviour from the intended design, rather than merely pass on the current code.

## 5. Execution workflow, CI and releases

The suite is split by cost and dependencies. Tests that should run frequently are kept fast; tests involving real databases, long randomized runs, or paid providers are invoked separately.

### 5.1 Local development

For an ordinary change, the documented workflow is:

1. **Run focused tests while editing.** For the prompt-formatting change, 28 new tests checked the single-line quoting behaviour; each ran in milliseconds.
2. **Run the default backend suite before reporting completion.** `poetry run pytest` executes 2,314 tests in about three minutes. It includes the eleven PostgreSQL integration tests and starts their database container automatically; it excludes the ten slow tests and 170 paid provider checks.
3. **Run the slow tests when the affected behaviour requires them.** Adding the ten slow deduction tests yields a full local backend run of approximately nine and a half minutes on a quiet machine. The guide requires that fuller run before reporting completion of changes to the code those tests cover.
4. **Use real-model evaluations when the claim involves model behaviour.** Prompt effectiveness, output quality, and decisions cannot be inferred from scripted-model passes.

The runtime split is based on a measurement. In one full run on a busy machine, the ten deduction tests consumed about ten minutes of 13 minutes 38 seconds. Removing them from the default path shortened feedback time, at the cost of not verifying deduction correctness on every change.

### 5.2 Continuous integration

Before CI existed, a passing test run reflected the developer's environment, which could include uncommitted changes and manually installed packages. CI now checks out a named commit on a separate machine, installs dependencies from the lock file, and uses synthetic provider credentials without the developer's settings file.

The first CI runs found two environment problems that had not appeared on the development machine:

- Three imported packages were installed manually but missing from the declared dependencies.
- An operating-system runner labelled "latest" had advanced to a release for which the project's pinned Python version is not built.

The configured execution paths are:

| Trigger | Verification configured |
|---|---|
| Push to any branch | 2,296 quick backend tests, roughly two minutes; the six real-time tests run as a separate step |
| Push or pull request to `main` | Quick checks plus PostgreSQL integration tests, ten slow deduction tests, and a server-image build that must start successfully |
| Frontend changes | Frontend unit and browser suites are run outside CI |
| Provider compatibility checks | Manual, paid invocation only |

One test in the local default set is skipped in CI because it reads a file that is not committed. The full `main` CI path had not yet run on GitHub at the time of review, so its configured coverage should not be confused with an observed successful full run.

### 5.3 What the current deployment was verified against

The deployed server image was built from a working branch, although the broader CI workflow is configured for `main`. Its recorded supporting evidence was:

- A full local backend run the day before: 2,324 passed.
- A passing short CI run on a commit with identical server code.
- A check that the deployed server started and responded.

The deploy checklist asks for a passing CI run on the deployment commit, but no automated release gate blocks a failed commit. The paid provider-format checks were not recorded as run for this deployment. No game had been played on the deployed image by the review date.

A clean CI result, a successful container startup, and a completed real game establish different things.

References: [CI workflow](../../../.github/workflows/ci.yml) · [deployment checklist](../../../docs/deploy.md) · [deployment log](../../../frontend/docs/deploy_log.md) · [testing guide](../../../docs/testing.md)

## 6. Maintaining tests written by coding agents

Coding agents authored most of the test code, feature by feature. The owner defines what must be tested and judges the evidence. A testing guide formalized that process.

The guide names seven high-consequence claims and identifies the tests intended to cover each. For a testing task it requires a report of:

- Commands executed and their test counts.
- Evidence that each new regression test can detect its intended failure.
- Dependencies replaced by test doubles.
- Checks not run and known coverage limits.

It also prohibits weakening or skipping a failing test, or simply rerunning it until it passes, as a substitute for investigation. The agents that did the work of the following day were briefed and checked under this guide. There is no evidence yet of the guide being followed by agents working without that supervision. CI enforces only part of it: it can test a pushed commit, but cannot verify statements about tests run against uncommitted code.

**Test isolation was made explicit.** The game formerly obtained model instances through module-level functions, which tests monkey-patched. It now receives a per-game object carrying the models, the player's key, and the stalled-turn count. Tests can inject their own scripted models directly. An integration test can also make construction of any real model raise an error, revealing code paths that bypass the injected dependency instead of silently calling a provider.

**Closed-experiment tests were removed without discarding live coverage.** 112 files and 208 tests belonging to completed experiments were removed after preserving the previous state under a Git tag. Before removal, 39 tests that were the only tests covering production lesson-pruning and merging logic were rewritten to exercise that production code directly. The maintenance rule is that code stays if it is used in production or evaluates the current system.

References: [testing guide, section 5](../../../docs/testing.md) · [test cleanup record](../../_study/engineering_notes/working/u13_cut_list.md)

## 7. Remaining verification gaps

Several behaviours remain either manually checked or incompletely verified.

| Area | Current gap | Practical consequence |
|---|---|---|
| CI and release enforcement | The full configured CI workflow has not completed on GitHub; the deploy process does not automatically block failed commits; the latest deployment came from a working branch | A successful quick run does not prove that the complete release path passed for the deployed commit |
| Provider compatibility | The 170 paid format tests have one recorded run, about ten weeks before the current deployment; none was recorded for that deployment | Provider-format regressions may first appear during real gameplay |
| Deployed end-to-end behaviour | The deployed build was checked for startup and responses, but had not played a game | Startup alone does not verify hosted gameplay on that image |
| Frontend-to-backend integration | Playwright uses saved responses, and backend event-visibility rules have diverged from frontend fixtures before | A cross-layer contract regression can escape the browser suite |
| Frontend coverage | Neither frontend suite is in CI; browser tests run in Chromium only; there are no automated keyboard or screen-reader checks | Frontend regressions, Safari differences, and accessibility failures need separate detection |
| Secrets and information boundaries | Hosted prompt audits are not scheduled; tracing-service payloads and partial key disclosures are not covered | The existing tests cannot establish complete coverage of all leak paths |
| Crash consistency | Recovery tests stop at a human pause, not in the middle of a database write | Abrupt process termination during persistence remains untested |
| Randomized tests | Generated deduction scenarios have finite reach; other whole-game tests share a generator across concurrent players | Some states may never be exercised, and undiagnosed nondeterminism may remain |

These are known limits of the evidence, not a claim that the corresponding production behaviours are broken.

## 8. Change and incident timeline

| Date | Recorded change or finding |
|---|---|
| 2026-09-10 | Paid model-format tests excluded from the default run with the `contract` marker; only recorded execution of the 170 checks (`58a6feb0`). |
| 2026-09-13 | Two translator goldens added (`84ffd464`). |
| 2026-09-15 | Saved API description and comparison added after frontend types drifted by 450 lines (`440563a2`). |
| 2026-09-25 | Browser suite, replay-beat goldens, and screenshot goldens added (`c33e45e2`, `0bc8f31e`). |
| 2026-09-29 | Day-discussion prompt golden added (`d9e0bfee`). |
| 2026-10-09 | Whole-game tests began running the real graph with a scripted model (`e874d2d9`). |
| 2026-10-15 | Screenshot regeneration changed to rewrite every baseline (`1588bec9`). |
| 2026-10-26 | The browser suite's copy of the event-visibility rules was found to lack two event types. |
| 2026-11-12 | Vigilante whole-game test observed to pass or fail across runs. |
| 2026-11-17 | Vigilante flakiness diagnosed and repaired (`33e67bd4`); broader engine tests exposed three weakened leak checks; testing guide created; the claims table worked out; full run on a busy machine measured at 13 min 38 s. |
| 2026-11-18 | Closed-experiment tests removed (`21d2d54d`); markers and fixtures added (`3dd3b014`); per-game model injection introduced (`584b8f52`, `81348121`, `7e7dc418`); PostgreSQL integration tests added (`1f263a3d`), exposing a key in a checkpoint (fixed at `e1ca21fb`); CI added (`bd91a155`) and first passed at `09647513`; full local run, 2,324 passed. |
| 2026-11-19 | Server deployed at `087812dd` from the working branch, supported by a full local run and short CI run. |

## Source notes

- [Backend testing guide](../../../docs/testing.md)
- [Testing and verification engineering notes](../../_study/engineering_notes/13_testing_and_verification.md)
- [CI workflow](../../../.github/workflows/ci.yml)
- [Serving and restart report](../serving_and_restart/report.md)
- [Frontend testing guide](../../../frontend/docs/testing.md)
- [Frontend lessons](../../../frontend/docs/frontend_lessons.md)
- [Deployment checklist](../../../docs/deploy.md)
- [Deployment log](../../../frontend/docs/deploy_log.md)
- [Vigilante test investigation](../../_study/engineering_notes/vigilante_test/experiment_log.md)
- [Keys and input report](../keys_and_input/report.md)
- [Test cleanup record](../../_study/engineering_notes/working/u13_cut_list.md)
- [Report plan](report_plan.md), gathered on 2026-11-18 while changes were still uncommitted; where it conflicts with this report, this later record takes precedence.
