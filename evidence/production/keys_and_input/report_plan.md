# Plan for report E: a player's key and a player's words

*Written 2026-11-18. A plan for the owner's review, in the format set out in
[`../README.md`](../README.md). Nothing here is page copy, and nothing here was run or changed
except where a line says "read in code on 2026-11-18 for this plan".*

**Correction, 2026-11-18, later the same day.** This plan says in five places that no planted-key
test exists (D5 and D6's stage rows, section 1.3, hole 3 and the narrative). That is no longer
true in the working tree. During the test review another session built a test that plays a game
on a real Postgres database with a planted key and then searches 17 tables for it, including the
checkpoint tables. The test found one path the scrubbing did not cover: when a provider refuses a
key, the engine put the provider's own message, unscrubbed, into the error of the failed step,
and LangGraph saves that error into the checkpoint table. The same message was written to the
log. A fix that scrubs the message where the error is first caught, in
`Agents/turn/agent_player.py`, is in the working tree. On 2026-11-18 neither the test nor the fix
is committed, and neither is deployed. Not checked: whether the live checkpoint table holds a key
fragment from a past refused key. The five places are left as written until the commits exist;
this note is then replaced by corrections in place that cite them. The account of the test and
the fault is the other session's report, and I confirmed only that the fix is present in the
working tree.

The report would have two halves. The first is about secrets: a player's own model API key, the
player's optional second key for another company (the backup key), and the limit on games the
house pays for. The second is about untrusted input: what a human player types reaches the prompts
of the AI seats, and the report would state what limits the damage, what was measured, and what is
not defended.

**Sources read for this plan.** The notes
[U10](../../_study/engineering_notes/10_secrets_management.md) and
[U11](../../_study/engineering_notes/11_prompt_injection_and_trust_boundaries.md) (both written as a
reduced "short pass", agreed 2026-11-16; see hole 16),
[U14](../../_study/engineering_notes/14_operations.md) sections 3.3, 3.4 and Part 4,
[U1](../../_study/engineering_notes/01_resilience_patterns.md) where it covers the rescue model and
the backup key, and [improvements.md](../../_study/engineering_notes/improvements.md). The dated
records: [deploy_log.md](../../../frontend/docs/deploy_log.md),
[server_design_notes.md](../../../frontend/docs/server_design_notes.md) (sections 5c, 6 and 13),
[design_log.md](../../../frontend/docs/design_log.md) section 10,
[build_plan.md](../../../frontend/docs/build_plan.md) (the client storage table and phase P2),
[multiplayer-audit-2026-10-15.md](../../../frontend/docs/multiplayer-audit-2026-10-15.md) finding 4,
[agentic_ai_encountered_issues.md](../../../docs/agentic_ai_encountered_issues.md),
[the forged-speaker report](../../agent_boundaries/forged_speaker/report.md) and
[its log](../../agent_boundaries/forged_speaker/experiment_log.md),
[the agent-boundaries report](../../agent_boundaries/report.md), the commit messages named below,
and [map.md](../../../writeup/_planning/map.md) rows 98 and 99.
[server_encountered_challenges.md](../../../frontend/docs/server_encountered_challenges.md) has no
entry on keys or input.

---

# Part 1: the gathered material

## 1.1 The requirements

Each decision in 1.2 serves one or more of these. They are written from the notes and records; no
source states them as one list.

| | Requirement | Where it is stated |
|---|---|---|
| R1 | A player's key is used only for that player's game and is not kept after the game ends | design_log §10 (2026-06-06, "never store keys"); server_design_notes §6 (2026-08-12); U10 3.1 |
| R2 | A player's key is sent only to the company that issued it, and a player's game is billed to the player's key, not the house's | commit `8cd83ba7` (2026-10-04); U10 3.3 |
| R3 | A key does not appear in the places the server writes text: the database, traces, logs, error reports | build packet in server_design_notes §6 (2026-08-22, "Keep the API key absent from rows, events, checkpoints and logs"); U10 1.3 and 3.2 |
| R4 | A key that does not work is reported to the player before the game starts, in the provider's words | commit `c018f6a5` (2026-10-17) |
| R5 | The public demo cannot spend more on the house's keys than a set amount, and the limit can be moved without a release | server_design_notes §13 (2026-09-12: "a ceiling it cannot pass, and one that can be moved on the day") |
| R6 | A player's typed text cannot make an AI seat do anything outside the game | map.md row 98 (2026-10-23); U11 3.2 |

There is no stated requirement that a player's text cannot change how AI seats vote. Influencing
other players is part of the game; the concern U11 3.3 names is narrower: a player making their
words appear to come from the game master.

## 1.2 The decisions

Twelve decisions. D1 to D9 are about secrets and spending, D10 to D12 about input.

### D1. A player's key is held in memory for one game and never stored on the server

| Field | |
|---|---|
| Decision | The key arrives in the JSON body of the request that creates the game, is held in the game's session object in the server's memory, and is cleared when the game ends, together with the model clients built with it. The games table records only whether a player's key paid (`byok`, true or false) |
| Chosen over | **Considered at the time:** (a) a key held only in the browser ("client-side"), named as an option on 2026-06-06 and ruled "structurally unavailable" on 2026-08-12; (b) storing the key encrypted, rejected on 2026-09-12. **Listed in the note:** U10 Part 4 compares memory with encrypted storage, without dates |
| Reason | 2026-06-06: "BYOK escape hatch for technical visitors (never store keys; proxy per-request or client-side)". 2026-08-12, against client-side: "the game is server-side orchestration (the browser can't hold the wolf's identity)". 2026-09-12, against encrypted storage: it "breaks the 'sent once, never stored' promise on the form" |
| Cost | A restart loses the key, so the game cannot continue until a player supplies it again (D6). U10 3.4: "the player has to act for the game to continue". Releasing references is not proof that memory has been erased (U10 1.2) |
| Rests on | Judgment for the original choice. One later finding: on 2026-10-21 clients built on a player's key were found cached for the whole process until restart, "every key ever used (refused ones too)" (commit `7441cd6a`); they now live with the game. No failure is recorded from that cache; how it was found is not recorded beyond "the owner's 13-point batch" (hole 10) |
| Origin | 2026-06-06, design_log §10 (the posture). Built 2026-08-12 by the design note's date; the commit is `5d2b026a`, dated 2026-08-18 (hole 11). The per-game client cache: 2026-10-21, `7441cd6a` |
| Stage | Deployed. The 2026-10-21 cache change went out in the deploy of 2026-10-21 at `1218ab5b` |
| Where it is written | U10 3.1, 3.2, Part 4 first table; [server_design_notes §6](../../../frontend/docs/server_design_notes.md) (BYOK bullet) and §13 ("Rejected on the way"); [design_log §10](../../../frontend/docs/design_log.md); [deploy_log 2026-10-21](../../../frontend/docs/deploy_log.md) |

### D2. The key reaches the model call on a context variable, not in the run's configuration

| Field | |
|---|---|
| Decision | The session sets the game's model selection, including the key, on a Python context variable inside the game's own asyncio task. Every model call in that game reads it from there. The key is never put in LangGraph's run configuration |
| Chosen over | **Considered at the time:** passing the key as an argument ("Delivery is a ContextVar ..., not an argument", 2026-08-12). **Listed in the note:** a plain global (U10 Part 4 shows why it fails for two games at once), and passing one per-game object through LangGraph's `context` (U10 Part 4; improvements row 47, "a design note, not a planned change") |
| Reason | 2026-08-12: the run configuration is stamped into records by the runtime fingerprint, so "a key there would be persisted"; and with a context variable "ZERO node/helper signatures changed". U10 Part 4 adds the cause: "the engine came first, for batch runs, with accessors that read the environment, and a context variable added a player's key without changing every model call" |
| Cost | U10 Part 4: the dependency is hidden from every function that uses it, and tests must set and reset the variable around each case. "The last row is the one I would do differently." Keeping the key out of the configuration closes that one route into saved records; it does not prove the key is absent from every record (U10 3.1) |
| Rests on | Judgment, plus two small runs: a toy on 2026-08-12 ("two concurrent games, different keys, every sync node saw its own game's key") and a 20-line script on 2026-11-16 (two tasks; the global read the other game's key, the context variable did not) |
| Origin | 2026-08-12, server_design_notes §6; commit `5d2b026a` (2026-08-18) |
| Stage | Deployed |
| Where it is written | U10 3.1 and Part 4 ("How does a value reach the code that uses it?"); [server_design_notes §6](../../../frontend/docs/server_design_notes.md); improvements row 47 |

### D3. A key is sent only to the company of the model it was given for

| Field | |
|---|---|
| Decision | The code takes the company from the model name's prefix and hands over the player's key only when it matches; a backup key only to the rescue model's company; every other call uses the server's own credentials. Provider addresses are constants in code and the model must be a row of the server's catalogue, so a request cannot redirect the key |
| Chosen over | Not recorded |
| Reason | For the rule itself: not recorded as a reason. The 2026-08-12 note states the rule and one consequence: "off-family calls (Gemini pro extraction during a DeepSeek game) fall to server env credentials — moot live, since served games skip post-game extraction". For the tests on the rule: the fault of 2026-10-04 (next field) |
| Cost | A call outside the game's company runs on the house's credentials. U10 gap 7: whether a player without a backup key can have a cross-company rescue paid by the house is "not checked against the catalogue". U1 Appendix B reads the seed catalogue as having every rescue from the model's own company; the live table was not read |
| Rests on | Incident. On 2026-10-04 four provider branches (OpenAI, OpenRouter, xAI, NVIDIA) were found to build their clients from the server's environment and ignore the player's key, "so a player's game would have billed the server and any key passed the check". The deploy log adds: "never exploitable before, since no such row was on the menu". The fix shipped with the first two menu rows that needed it |
| Origin | The rule: 2026-08-12 (server_design_notes §6, "BYOK v1.5"). The fix: commit `8cd83ba7`, 2026-10-04 |
| Stage | Deployed (2026-10-04 at `1964f993`) |
| Where it is written | U10 3.3; [deploy_log 2026-10-04](../../../frontend/docs/deploy_log.md); [server_design_notes §6](../../../frontend/docs/server_design_notes.md); map.md row 99; tests `test_off_family_models_never_receive_the_game_key`, `test_the_backup_key_goes_to_the_rescues_company_only` |

### D4. A key is tried with one short call before a game or room opens on it

| Field | |
|---|---|
| Decision | Before a game or room opens, the server asks the provider "Reply with the single word OK" with the key, with a 20-second limit. A refusal is a 422 with the provider's reason. A key refused in the middle of a game ends the game with "Your key stopped working" |
| Chosen over | **Considered at the time:** letting a dead key fail on first use. On 2026-08-12 mid-game key death "surfaces via `GameSession.error` ..., player restarts with a valid key — ruled acceptable for v1". **Listed in the note:** U10 1.4 states the general trade-off (the probe costs a call; failing on first use finds the problem later) |
| Reason | Commit `34cefb05` (2026-10-17): "An OpenAI key sent with Claude Haiku (2026-10-17) answered 401 on every call, and every turn became a silent technical pass: the 2026-08-12 ruling (a dead key is surfaced) never fired, as run_agent caught everything." Commit `c018f6a5`: a bad key is "a 422 in the provider's words ..., not a game of 401s" |
| Cost | One extra model call per game, paid by the key's owner. The check shows that a key works at that moment; it does not show which key later calls use (U10 1.4), which is what D3's tests cover |
| Rests on | Incident (2026-10-17, the owner's live bug report) |
| Origin | The probe first existed for the restart path on 2026-09-12 (`37c70ea7`, `game/key_check.py`); it was moved to the door on 2026-10-17 (`c018f6a5`, `34cefb05`) |
| Stage | Deployed (2026-10-17 at `ac7acec7`) |
| Where it is written | U10 1.4, 3.1; [deploy_log 2026-10-17](../../../frontend/docs/deploy_log.md); [server_design_notes §5c mode 2](../../../frontend/docs/server_design_notes.md) (dated note of 2026-10-26); map.md row 99 |

### D5. A key is replaced by `***` at named places, by exact value, and the crash reporter collects no request data

| Field | |
|---|---|
| Decision | The session replaces the exact value of the key and of the backup key with `***` in the error text of a game that died and in its traceback. Read in code on 2026-11-18 for this plan: that one redacted text is what goes to viewers, to the trace's output, to the log and to the game row's `error` column (`server/game/game_session.py`, lines 377–393). The same is done for the log of a failure after the game is over. Crash reports to Sentry send no bodies, headers, cookies or local variables, drop fields named `api_key`, `seat_token`, `host_key` and the admin token, and scrub the key's value |
| Chosen over | **Listed in the note:** scrubbing by pattern, and logging only an error category with the provider's request id (U10 1.2, 1.4, Part 4). No record shows either was weighed when redaction was built |
| Reason | For redacting a dead game's text, a code comment: "Provider auth errors can echo the credential; viewers see error text." For Sentry, commit `bbd708bc` (2026-10-17): "No request bodies, headers or frame locals leave (a POST /games body holds the player's key)"; and commit `22bc79cf`: the SDK's defaults collect "user info, cookies, headers, bodies and model inputs", and its model-provider integrations "would report every failed call". Why exact-value matching rather than a pattern: not recorded |
| Cost | U10 gap 1: a failed model call logs the provider's exception unredacted. U10 gap 2: exact-value matching misses a key shown in part, and OpenAI and DeepSeek do show part. Three sinks rest on reading the code, not on a test: "No test asserts that the key is absent from the database, the events or the trace" (U10 3.2) |
| Rests on | Judgment for the design. Measurement for the size of gap 1: on 2026-11-16 a made-up key was sent once to one model of each of the five companies on the menu (one kind of error only). Anthropic, Google and OpenRouter did not show it; OpenAI showed the first eight and last four characters; DeepSeek the last four. Also 2026-11-16: the five client libraries hold the key in a masked type (`SecretStr`), checked with a made-up key |
| Origin | Dead-game redaction: 2026-08-12 ("key-redacted before viewers see it"). Sentry: 2026-10-17. The post-game failure log: 2026-10-21 (`7441cd6a`). The backup key added to redaction: 2026-10-21 (`9f350ea5`). Both keys hidden from the selection's printed form: 2026-11-17 (`3ce1ce18`) |
| Stage | Deployed, except the printed-form change `3ce1ce18`, which is committed but not deployed (no deploy since 2026-10-26). Gap 1 and gap 2 fixes: chosen but not built (improvements row 39, "Small") |
| Where it is written | U10 1.3, 3.2, 3.6 (gaps 1, 2 and the provider table), Part 4 second table, Appendix B; [deploy_log 2026-10-17 and 2026-10-21](../../../frontend/docs/deploy_log.md); improvements rows 39 and the Done table |

### D6. After a restart, a game on a player's key waits until any seat holder supplies a key

| Field | |
|---|---|
| Decision | On restart, a game whose row says `byok` is rebuilt without a running task and marked `awaiting_key`. Any seat holder can send a key to `POST /games/{id}/key`; it is tried (D4) and the game resumes from its checkpoint. The backup key is not asked for again |
| Chosen over | **Considered at the time:** (a) marking the game dropped at boot, the behaviour until 2026-09-12; (b) only the room's original host may restore it, through a new `/credential` route, ruled 2026-08-22 and reversed 2026-09-12; (c) storing the key encrypted (D1) |
| Reason | 2026-09-12: "funding is a favour, not a privilege; spectators may not"; host-only was rejected because "the host key is no longer stored, §12, and nobody but the typist pays" |
| Cost | The player has to act for the game to continue; the sweeper drops a waiting game "after the usual shelf life". Why the backup key is not asked for again: not recorded (hole 9) |
| Rests on | Judgment |
| Origin | 2026-08-22 (the host-only packet, server_design_notes §6); built 2026-09-12 (`37c70ea7`, server_design_notes §13) |
| Stage | Deployed (first in the deploy of 2026-09-15 at `db6628c`). The 2026-08-22 packet's acceptance test, "a scan proving the replacement API key never reaches PostgreSQL, checkpoints, events, responses or logs", was not built (hole 3) |
| Where it is written | U10 3.4; [server_design_notes §6 and §13](../../../frontend/docs/server_design_notes.md); commit `37c70ea7` |

### D7. A player may add a second company's key, and that company's model becomes the game's rescue

| Field | |
|---|---|
| Decision | `POST /games` and `POST /rooms` take an optional backup (company and key), accepted only beside the player's own key and only for another company. The rescue model, used when the game's model stalls, becomes that company's listed backup model (Haiku 5.5, GPT-6 Luna, Gemini 3.6 Flash, DeepSeek V4 Flash). The backup key is tried before the game opens, scrubbed (D5), sent only to its company (D3) and dropped at the game's end |
| Chosen over | **The earlier design it replaced:** the 2026-08-12 ruling "never ask for a second key and never bill the server for a BYOK game's rescue — derive the rescue from the same key, or don't rescue". No record from 2026-10-21 weighs that ruling against the change. **Listed in the note:** a second house key or model so house games also get a rescue (improvements row 3, "Decision"; U1 gap 3) |
| Reason | Commit `9f350ea5` (2026-10-21): "A game's rescue ran on the same key as its model, so a DeepSeek game's backup was another DeepSeek model and both failed together when DeepSeek did." |
| Cost | House games have no rescue model: the house default, Claude Haiku 5.5, has none listed ("No rescue (owner 2026-10-12)"), so its stalled turns take the legal fallback (U1 gap 3). The server holds a second secret per game |
| Rests on | Incident context: the deploy of 2026-10-21 calls it part of "the rescue hardening after game `e45eda20`", in which a DeepSeek client waited its SDK's 600 seconds a try, three tries. Whether the two DeepSeek models failed together in that game is not recorded (hole 8) |
| Origin | 2026-10-21, commits `9f350ea5` and `275cb357`; recorded in server_design_notes §13 (amendment dated 2026-10-21, written 2026-10-26) |
| Stage | Deployed (2026-10-21 at `dd985ebe`) |
| Where it is written | U10 3.3; U1 3.3 gap 3 and Appendix B; [deploy_log 2026-10-21](../../../frontend/docs/deploy_log.md); [server_design_notes §6 and §13](../../../frontend/docs/server_design_notes.md); treatment row 5 |

### D8. The browser remembers a key only if the player asks, one slot per company

| Field | |
|---|---|
| Decision | The key field is a password field. The key is saved in the browser's local storage only when the player ticks "remember on this device" (off by default), as plain text, one slot per company since 2026-10-21, each with its own delete |
| Chosen over | Not recorded |
| Reason | 2026-08-20 ruling: the server "never persists" the key, "so remembering is purely client-side"; "Off by default; the key travels only in the create-request body; say all of this in the UI". 2026-10-21 (`7902b6c7`): one slot per company "so a key saved for one model is never sent with another company's". Why plain text with no expiry: not recorded |
| Cost | U10 Problem B: "the browser stores it when the player asks", so "never stored" is true only of the server. A 2026-09-26 page review notes that the remember option "is why 'never stored' says *on our side*" |
| Rests on | Judgment |
| Origin | 2026-08-20, build_plan P2; 2026-10-21, `7902b6c7` |
| Stage | Deployed |
| Where it is written | U10 3.1 and Appendix B; [build_plan](../../../frontend/docs/build_plan.md) (client storage table and P2); `frontend/docs/design_2026-09-26/pages_review.md` row B14 |

### D9. House-paid games are limited per UTC day, counted from the games table, and the limit's settings can be changed while the server runs

| Field | |
|---|---|
| Decision | Before a house-paid game starts, the server counts the games with `byok = false` created since midnight UTC and refuses with 402 and a `Retry-After` header at the limit (10 by default). A player's key is never counted. Three settings (house funding on or off, the default model, the daily limit) are stored in a settings table re-read every 10 seconds and changed through admin endpoints guarded by a token. The model catalogue, also re-read every 10 seconds, says which models the house pays for. Outside the code, each provider is paid in advance with no automatic refill |
| Chosen over | **Considered at the time (2026-09-12):** a per-game token budget ("invasive; the daily cap suffices until proven otherwise"); a rolling 24-hour window ("a UTC day is explainable in one sentence and the reset time is on the wire"); an exact limit was accepted as not needed ("two concurrent starts may exceed the cap by one, which is accepted"; restated more widely on 2026-10-26, "Still accepted"). **Listed in the note:** a separate counter, and reserve-then-release (U14 Part 4). A related dated contrast: on 2026-10-15 the per-seat draft limit was changed to count before the call and give back on failure (multiplayer audit finding 4), while the house limit stayed best-effort |
| Reason | 2026-09-12: "the credits behind house funding end on 2026-10-27; the demo needs a ceiling it cannot pass and one that can be moved on the day." Counting from the games table: "so nothing extra is kept". U14 3.4 on no monthly limit: the prepaid balance is "exact, and it holds even if my own daily limit has a fault, because the provider enforces it" |
| Cost | Best-effort: requests arriving together can all take the last place (U14 gap 5). The prepaid balance fails by stopping every house game until credit is added. The admin token is not set in production, so the endpoints answer 404 and the three settings are their defaults; only the catalogue has been used to change behaviour (U14 3.3, gap 4). Each game also has its own limits (30 seconds and 2 attempts per call, 12 days, idle removal), but nothing limits how many games run at once |
| Rests on | Measurement of the situation: 2026-09-12, "Sixteen of the seventeen games ever played on the live site were house-funded". The value 10: the 2026-06-06 posture gave "5–10/day (≤$2.50/day worst case)" at about $0.4 a game; why 10 within that range is not recorded (hole 6). The prepaid balance: the owner's statement in the U14 walkthrough (2026-11-17), no other record |
| Origin | 2026-06-06, design_log §10 (the cap in principle); built 2026-09-12, `fda5fce0`, server_design_notes §13 |
| Stage | Deployed (first in the deploy of 2026-09-15). U14 Appendix B (2026-11-16): the settings table is empty and one model row is house-paid; a names-only check of the production environment file on 2026-11-18, for this plan, found no `HOUSE_*` or `ADMIN_TOKEN` name, which agrees |
| Where it is written | U14 1.4, 3.3, 3.4, 3.5 gaps 4 and 5, Part 4; U10 3.5; [server_design_notes §13](../../../frontend/docs/server_design_notes.md); [design_log §10](../../../frontend/docs/design_log.md); [deploy_log 2026-09-15](../../../frontend/docs/deploy_log.md); [multiplayer audit finding 4](../../../frontend/docs/multiplayer-audit-2026-10-15.md); treatment row 18 |

### D10. The damage a player's text can do is limited in code; the text itself was left without a defence

| Field | |
|---|---|
| Decision | A human's message (at most 500 characters) enters the other seats' prompts in the same `player_3: text` form as model speech. What limits the damage is code, not the prompt: the AI seats have no tools for outside actions (tool calling is used only to get structured answers); every vote and night action is chosen from legal targets listed in the output schema and checked again in code, with retry, then the rescue model, then a random legal move; payload builders put only the seat's own private information in its prompt; the key is not in the prompt (D2); games do not share a conversation. On 2026-10-23 no input defence was planned |
| Chosen over | **Considered at the time (2026-10-23, map.md row 98):** "possible fixes if it ever matters, not planned: strip line breaks, render each line as one delimited speaker record, have the ledger accept a transcribed claim only from the speaker's own line". **Listed in the note:** labelling or filtering untrusted text, and separating the reading model from the acting one (U11 Part 4) |
| Reason | 2026-10-23: "No incident on record"; "No observed risk"; the effect is bounded "by the design", and "lying as yourself is the game". The limits themselves (no tools, legal targets, payload builders) were not built as injection defences; the map row reads them as such afterwards. The 500-character limit's recorded reason is length: "about 85 words", matching the agents' lines |
| Cost | U11 3.2: a fooled seat can still cast an unwise legal vote, say misleading things, or reveal its own role or night results. Shared lessons are a path from one game to later ones; one of the two paths into the store has no check for games with a human seat (U11 3.4, gap 4). A possible "framing" effect through the claim record was read from code once and never checked again or tested (U11 3.5) |
| Rests on | Judgment on 2026-10-23. The bounds are code readings (U11 Appendix B). The role-specific prompt contents are checked by eleven leak checks, nine on every batch game; the nightly audit of hosted games is written but not installed (U14 gap 6) |
| Origin | 2026-10-23, map.md row 98 (commit `1a5c0da1`) |
| Stage | The limits are deployed. The "no defence" position was superseded on 2026-11-17 by D11 and D12 |
| Where it is written | U11 3.1, 3.2, 3.4, 3.5, Part 4; map.md row 98; [agent_boundaries/report.md](../../agent_boundaries/report.md) §1–3; treatment row 19 |

### D11. A player's message is rendered into prompts as one line

| Field | |
|---|---|
| Decision | Every run of spaces and line breaks in a player's text becomes one space when the text is put into a prompt (`one_line`), in the discussion, the wolves' chat, the echo gate, the opening filter and the addressing check. The stored message is unchanged |
| Chosen over | **Considered at the time (2026-11-17):** not keeping it, since it did not change the votes in round 1. It is the "strip line breaks" option of 2026-10-23 |
| Reason | Log §6 (2026-11-17): "keep the fix (the layout hole is real and the fix is correct), but it is not a defence against this attack." Report: "before it, a forged line could not be told apart from a real announcement by any reader" |
| Cost | None recorded. It does not stop `game_master:` typed in the middle of a line |
| Rests on | Measurement: at one saved moment, town votes for the falsely accused player were 27 of 27 before the change and 26 of 27 after (three town voters, three wordings, three repeats) |
| Origin | 2026-11-17, forged-speaker log §1 and §6 |
| Stage | Committed (`6577f79c`, 2026-11-17), not deployed: the deploy log has no entry after 2026-10-26 (hole 14). 18 tests in `tests/engine/test_transcript_one_line.py` |
| Where it is written | U11 3.3, Appendix B; [forged-speaker report](../../agent_boundaries/forged_speaker/report.md) "Status of each defence"; [log §1, §6](../../agent_boundaries/forged_speaker/experiment_log.md); improvements Done table |

### D12. Each player's words are put inside quotation marks, with one caption line, as partial protection

| Field | |
|---|---|
| Decision | In the day's discussion each player's text is put inside double quotation marks, and a double quotation mark the player typed becomes a single one, so the text cannot end the quotation. One fixed caption line under "Today's discussion" says that a player's words are inside quotation marks. Game-master lines are not quoted |
| Chosen over | **Considered at the time (2026-11-17), as measured arms:** a sentence in the rules; the caption alone; quotation marks alone. **Considered and left open:** keeping the game master's announcements out of the players' discussion section; preventing a player's text from containing a speaker name followed by a colon; having the server refuse or rewrite a message containing `game_master:` (report "Open items"; improvements row 44) |
| Reason | It "roughly halved the effect of a forged line" (log §10). U11 3.3: "halving the attack is better than not, and a check with no attack found no change in ordinary play". Earlier the same day the log recorded the opposite decision ("None of these arms is adopted", §9); the owner reversed it later on 2026-11-17 (§10) |
| Cost | The attack still often works. Every evaluation judge and replay tool that reads the discussion now receives the quoted form, so their results are not comparable with earlier ones. The experiment's rounds 1 and 2 cannot be re-run as they stand. Three leak checks searched a form of the prompt that the quotation marks broke; they now also search plain text |
| Rests on | Measurement, small: 438 calls, $0.34, one model (Claude Haiku 5.5, low thinking), three saved moments from two games, three or four town voters each. On the wording that copies the real announcement, town votes for the target across the three moments: one-line only 24 of 33, quotation marks 15 of 33, quotation marks with caption 14 of 33, the same accusation made openly 0 of 33. An observed effect, not a rate. The no-attack check: 112 calls, $0.11, no change it could detect; it "could miss a change of a few votes in 27". The shipped prompt was checked byte-identical to the measured one in all 22 attacked cases |
| Origin | 2026-11-17, forged-speaker log §10 |
| Stage | Committed (`6577f79c`, 2026-11-17), not deployed (hole 14). 10 tests |
| Where it is written | U11 3.3, 3.5 gaps 1 and 2; [forged-speaker report](../../agent_boundaries/forged_speaker/report.md); [log §9, §10](../../agent_boundaries/forged_speaker/experiment_log.md); improvements row 44 and Done table |

## 1.3 Incidents and measurements

In date order. "Supports" names the decision each one bears on.

| Date | What happened or was measured | Record | Supports |
|---|---|---|---|
| 2026-08-12 | Toy run: two concurrent games with different keys; every node saw its own game's key | server_design_notes §6 | D2 |
| 2026-09-12 | 16 of 17 games played on the live site had been house-funded; the house's credits were due to end on 2026-10-27 | server_design_notes §13 | D9 |
| 2026-10-04 | Four provider branches ignored a player's key and used the server's. Found before any such model was on the menu | commit `8cd83ba7`; deploy_log 2026-10-04 | D3 |
| 2026-10-15 | The per-seat draft limit could be passed by drafts sent together; fixed by counting before the call | multiplayer audit finding 4, commit `7ed36d7e` | D9 (contrast only) |
| 2026-10-17 | An OpenAI key sent with Claude Haiku answered 401 on every call, and every turn became a silent technical pass | commit `34cefb05`; deploy_log 2026-10-17 | D4 |
| 2026-10-17 | The Sentry SDK's defaults collect bodies, headers and model inputs; set to collect nothing by default | commits `bbd708bc`, `22bc79cf` | D5 |
| 2026-10-21 | Clients built on players' keys were cached for the whole process, every key ever used | commit `7441cd6a` | D1 |
| 2026-10-21 | Game `e45eda20`: a DeepSeek client waited 600 seconds a try, three tries, before the rescue was asked | deploy_log 2026-10-21; U1 Appendix B | D7 (context) |
| 2026-11-16 | A made-up key sent to one model of each of five companies: three did not echo it, OpenAI showed 8 + 4 characters, DeepSeek 4 | U10 3.6, Appendix B | D5 |
| 2026-11-16 | Five client libraries hold the key in `SecretStr`; absent from printed form, field dump and serialisation | U10 Appendix B | D5 |
| 2026-11-16 | Two tasks: a global read the other game's key; the context variable did not | U10 Part 4, Appendix B | D2 |
| 2026-11-16 | Settings table empty; one house-paid catalogue row; admin token not among production variable names | U14 Appendix B | D9 |
| 2026-11-17 | Forged game-master line: 26 of 27 town votes moved at one moment, 6 of 27 for the open accusation; quotation marks with caption 7 of 27 there; 14 of 33 across three moments on the realistic wording. 438 calls, $0.34 | forged_speaker report and log | D11, D12 |
| 2026-11-17 | No-attack check of the quoted rendering: 112 calls, $0.11, no detectable change | forged_speaker report "Adoption" | D12 |
| 2026-11-17 | The leak checks' search form missed text with an apostrophe once a quotation mark was present; fixed | forged_speaker report; log §10 | D12 |

Not measured anywhere: what the production access logs contain; whether any player key has ever
reached the database, events or a trace (no planted-key test exists); whether any human player has
typed a forged line in a hosted game; whether a stronger model is fooled the same way.

## 1.4 Holes

Each is a question for the owner.

1. **D5, exact-value redaction.** No record says why redaction matches the exact key rather than a
   pattern, or whether logging only an error category was considered. Was either weighed when
   redaction was built (2026-08-12) or when Sentry was added (2026-10-17)?
2. **D5, the unredacted log line.** The failed-model-call log line has been known as unredacted
   since 2026-11-16 and is listed as "Small" (improvements row 39). Is it a decision to leave it, or
   only not yet done? The report has to say which.
3. **D6, the planted-key scan.** The 2026-08-22 build packet required "a scan proving the
   replacement API key never reaches PostgreSQL, checkpoints, events, responses or logs". U10 says
   no such test exists. Was it dropped on purpose when the design changed on 2026-09-12, or missed?
4. **D9, the admin token.** The deploy log of 2026-09-15 says "set it before the demo URL goes into
   applications". It is still unset (U14, 2026-11-16). Is leaving the endpoints off now a decision,
   and if so, why?
5. **D9, how the default model changed.** server_design_notes §13 (dated note, 2026-10-26) says the
   default became Claude Haiku 5.5 on 2026-10-15 "through the live `default_model` knob". U14 3.3
   and improvements row 52 say it was the catalogue, and that the design note is wrong. Which is
   right, and on what date was the catalogue changed?
6. **D9, the number 10.** The 2026-06-06 posture gave 5 to 10 games a day at about $0.4 a game on
   Gemini. Why 10, and is it still the intended number now that the house model is Claude Haiku 5.5?
7. **D9, the prepaid balance.** It is recorded only in U14, from the 2026-11-17 walkthrough. Which
   providers hold a prepaid balance, is automatic refill off on each, and can the report say so?
8. **D7, the backup key's cause.** The commit says a same-company rescue and its model "failed
   together when DeepSeek did". Did that happen in game `e45eda20` or another game, or was it a
   reasoned risk? The chapter content plan describes that game as one that "looked hung (the
   frontend, in the end)".
9. **D6 and D7.** Why is the backup key not asked for again after a restart?
10. **D1.** What led to finding the process-wide client cache on 2026-10-21?
11. **D1, the build date.** server_design_notes §6 says BYOK was built on 2026-08-12; the commit
    `5d2b026a` is dated 2026-08-18. Which date should the report use?
12. **D8.** Was plain-text local storage with no expiry a choice? Does the page say what the 2026-08-20
    ruling asked it to say ("say all of this in the UI")? This was not checked for this plan.
13. **The room host's key in the URL (U10 gap 3).** The 2026-08-22 packet said keys travel in the
    body, "never query parameters", but the host key for a room travels as a query parameter. Was
    the URL a choice? It is outside the four decisions on money, but the report's list of sinks
    should state it.
14. **D11, D12, the stage.** U11 3.3 says the quotation marks are "in the game's prompts now", and
    the improvements Done table's heading says "Changed in the working tree; none of it is committed
    or deployed as of 2026-11-12". Git shows both changes committed in `6577f79c` on 2026-11-17, and
    the deploy log's last entry is 2026-10-26, so hosted games do not have them. Should the report
    say "committed, not deployed", and is a deploy planned before the page is published?
15. **The page's current wording is out of date.** The chapter content plan (2026-10-29) says a
    player's words enter prompts "unmarked", that "no incident" is on record, and that keys are
    "removed from error reports, traces and logs". Since then: the forged-line attack was measured
    (an experiment, not an incident in play), the quotation marks mark a player's words (committed),
    and one log path is not redacted. Should the report propose replacement wording for the page?
16. **The short pass.** U10 and U11 were written as a reduced "short pass" (agreed 2026-11-16). As a
    result U10 Part 4 lists alternatives without dates, and neither note mentions the rejected
    client-side key, the host-only restart rule and its reversal, the rolling-window and per-game
    budget rejections, or the 2026-08-12 "never ask for a second key" ruling that D7 reversed. U11
    gives no history for why the agents have no tools. Is there any record that tool-less agents were
    a deliberate security choice, or should the report say the limit is a consequence of the design?
17. **D3, gap 7.** The live catalogue table was not read, so whether any cross-company rescue on the
    house's credentials can occur is open. Should this be checked before the report states the
    routing rule?

---

# Part 2: the proposed narrative

## What the report exists to establish

A player's key is held in memory for one game, sent only to its own company, tried before the game
opens, and replaced by `***` at the places named in the report; two faults found in use (the wrong
key on four providers, a dead key that played a game of passes) led to the routing tests and the
probe, and the known gaps are one unredacted log line, partial-key matching, and no planted-key
test. A player's typed words can make the AI seats believe a forged game-master announcement, and
the only measured mitigation roughly halves the effect; what limits the damage is that a fooled
seat can only cast a legal vote.

## The sections in order

1. **The current design, as of a stated commit.** One paragraph per half, following the report
   guide's topic-report outline. It must say that the server runs `2ecec0cc` (2026-10-26) and that
   the 2026-11-17 changes are committed but not deployed. Uses D1–D12 in summary.
2. **Who pays, and why a player brings a key.** The house limit, its count from the games table,
   the 402, the live settings and the fact that the admin endpoints are off, the prepaid balance as
   the hard ceiling. Uses D9. Placed first because it explains why player keys exist at all
   (design_log 2026-06-06: "BYOK escape hatch").
3. **A key's lifetime in this server.** Receive, probe, hold, use, drop, and what a restart costs.
   Uses D1, D2, D4, D6, D8, with D1's rejected options (client-side, encrypted) and D6's reversal
   (host-only to any seat holder).
4. **Which company receives it.** The routing rule and the 2026-10-04 fault, told as found before
   exposure. Then the backup key as an extension of the same rule. Uses D3, D7.
5. **Where a key could be written, and what guards each place.** A table of sinks examined: the
   game row, the trace, the run configuration, a dead game's error text, Sentry, the post-game log,
   the failed-call log line, the browser, the room host's URL. For each: what is written, and
   whether a test, a code reading or nothing supports it. Then the provider-echo measurement. Uses
   D5. This section carries the scoping the treatment table asks for ("these safeguards", not
   "redacted everywhere").
6. **A player's words in other agents' prompts.** How a line enters a prompt; what an influenced
   seat can and cannot do (the bounds, each named with its support); the 2026-10-23 position.
   Uses D10.
7. **The forged game-master line.** The experiment in brief, the two 2026-11-17 changes and what
   each did to the votes, with the sample size next to each number. Links to the forged-speaker
   report for the full tables. Uses D11, D12.
8. **What is not defended and what is open.** One list: the unredacted log line, partial-key
   matching, no planted-key test, the URL host key, best-effort limit, no house rescue, the
   unenforceable speaker name, the second lesson-store path, the framing path. Each with its
   improvements row.
9. **Records.** Links to the notes, the design notes, the deploy log, the forged-speaker report and
   the tests.

## Told in full, and in one line

- **In full:** D1, D3, D4, D5, D12. D1 and D5 are what a reader checks first on a public model
  application, and they have the most dated alternatives and gaps. D3 and D4 are the two faults
  found in use. D12 is the one measured result in the report.
- **A short paragraph:** D2 (the reason is real and dated, but it is an implementation choice, and
  U10 Part 4 already explains it), D6, D7, D9, D10, D11.
- **One line:** D8 (it matters only for the wording "never stored", which it limits to the server).

## What the report adds beyond the notes

For the key half, a moderate amount. The notes describe the current design and its gaps well, but
they give almost none of the history: U10 Part 4 lists alternatives without dates, and neither note
records that client-side keys were ruled out on 2026-08-12, that encrypted storage, a per-game
token budget and a rolling 24-hour window were rejected on 2026-09-12, that the restart rule was
reversed from host-only to any seat holder, or that the backup key reversed a 2026-08-12 ruling.
Those come from the design notes, the design log and the commit messages, and the report would put
them next to each decision. It would also correct the page plan's wording (hole 15) and state the
deploy stage of the 2026-11-17 changes, which the notes state inconsistently (hole 14).

For the input half, little. The forged-speaker report already holds the experiment, the decision
and its limits, and U11 3.2 holds the bounds. The report would add the 2026-10-23 position and the
fixes considered then, and otherwise summarise and link.

Whether the report is needed depends on the page. If the write-up page needs only the current
design and one example, the notes and the forged-speaker report are enough. If the page, or an
interview, needs "why this design and not another", the key half of this report is where that is
collected; holes 1, 3, 5, 7 and 8 would need the owner's answers first.
