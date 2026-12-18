# When a dependency fails

*As of server image `087812dd`, on which no game has yet been played. Last reviewed 2026-11-20. Dates and commits are in the record table at the end.* *Status update 2026-11-22: the server has run image `3c2430d7` since 2026-11-20. Its three changes are to what a hosted game records and are described in the [observability report](../../tracing/report.md); this report has not been re-reviewed against that image, and no game has been played on it either.*

Werewolf is a hidden-role game. Players discuss whom they suspect and vote on whom to
eliminate. On this server, AI players can fill every seat, or a person can take one of them.
The server runs the game engine, which keeps track of whose turn it is, what each player may
see and which moves the rules allow. To play an AI seat, the engine sends that player's view
of the game to a language model hosted by an outside provider. One game can require several
hundred such calls.

## 1. The design today

**Before the first turn.** Someone starting a game can play at the project's expense (a
house-funded game) or supply their own API key to pay a model provider. The game has a primary
model for its AI seats. The server's model catalogue can pair that model with a second one,
called the rescue, that can answer for the same seat. Both can use the same provider key.
A player who supplies a second provider's key can use a rescue from that provider instead.
The catalogue's starting configuration gives the house model no rescue. The live database
setting has yet to be checked.

The player also chooses whether the AI seats can consult lessons from past games. With memory
off, the game can start even if the lesson store is empty. With memory on, the server checks
that usable lessons are available before accepting the game. If the check fails, the player
gets a reason while they can still change that choice.

**Follow one AI vote.** Suppose it is time to vote and an AI player has three legal targets.
The engine asks the primary model to choose. The provider's client library sends the request.
When the reply comes back, the engine reads the choice, checks it against the legal targets
and records the vote. The voting phase can finish once it has the votes it needs. Several
things can happen between asking the question and recording that vote.

| What happens | How this vote proceeds |
|---|---|
| The model replies in the wrong format or picks an ineligible target. | The engine gives the same model one chance to correct its answer. If it still has no valid vote, it tries the rescue when one is configured. |
| The primary is silent or the provider reports overload. | On the Gemini, OpenAI-protocol and Claude clients, the ordinary timeout is 30 seconds per attempt. The client library can retry once. When it reports a stall to the engine, the engine asks the rescue for this vote if one is available. |
| Neither model supplies a usable vote, or the primary stalls and there is no rescue. | The engine selects a random legal target and records it. The vote can change who is eliminated. In a discussion turn the corresponding default is a recorded technical pass. |
| The provider refuses the primary API key. | The server ends the game and gives the player the reason. Later seats would need the same key. If only the rescue key is refused, the engine can still supply the legal default for this turn. |

**What the next seat inherits.** If one seat's primary stalls and its rescue casts the vote,
the next seat would ordinarily try the primary again. After two consecutive primary stalls,
the game starts subsequent seat decisions on the rescue for five minutes, where one exists.
This is the circuit breaker. All AI seats in that game share it because they use the same
model configuration. A separate game keeps its own count. Once the five minutes expire, turns
can try the primary again.

**Where a single turn can still wait.** With memory enabled, the engine can first ask a model
to summarize the seat's situation. An embedding service turns that query into a numeric
vector so the lesson store can find relevant past lessons to include in the seat's prompt.
If the lookup fails during play, the seat receives its prompt without lessons. A discussion
turn can also make a model call after drafting a line to check whether it adds anything new.
Those two helper model calls follow the same circuit breaker as the seat, so they do not go back to a primary the game has moved away from. Time spent preparing the prompt, choosing the move and
checking a draft all contributes to the player's wait. The server sets timeouts on individual
requests and has no deadline covering the entire turn.

## 2. Why a slow provider needs a timeout

During a hosted Gemini game, a draft took 301 seconds. The browser still received keep-alives
and the server answered status requests. Of the 301 seconds, 282 were spent retrieving lessons,
a step that itself calls a model. The provider held requests for minutes before returning a
rate-limit error. Its client library (the provider SDK) retried, and the framework calling that library could retry again. The
configured rescue was waiting for an error that never reached it during the observed delay.
The issues log estimated up to thirty sends under the old settings. The number actually sent
during that draft is unknown. [Incident record](../../../docs/agentic_ai_encountered_issues.md)

**Put a timeout on each attempt and give the SDK the retry.** The timeout makes a silent wait
visible to the engine. Once the SDK reports a stall, retrying the same decision on the primary
would make the player wait through another set of attempts. The trade-off is that a briefly
overloaded primary might have answered on a third attempt.

I considered 60 seconds. The figure available when I chose 30 was 11 seconds for the slowest
normally answered turn measured so far. The underlying sample was never recorded. A later
measurement on 389 Claude Haiku 5.5 discussion calls found a 95th percentile of 10.8 seconds
and a maximum of 16.6 seconds. All those calls fit within 30 seconds. This later sample covers
one model and one kind of call. [Timing data](../../../frontend/docs/stage_fit/results.json)

The day summary reads the whole day's discussion and gets 90 seconds per attempt. If generation
fails, the game uses the transcript. The record identifies that fallback but gives no basis for
the exact 90-second value.

**Apply the timeout wherever a game can call a model.** The first fix reached only Gemini. Three
weeks later, a DeepSeek game waited through three attempts with the SDK's 600-second timeout
before reaching rescue. The fix then reached the OpenAI-protocol and Claude clients, as well as
the judge and extractor named in the deploy record. The Mistral client still lacks the explicit
game timeout. Whether a current game uses that client is unknown. [Deployment history](../../../frontend/docs/deploy_log.md)

## 3. How the engine chooses the next move

**A wrong answer gets a correction attempt.** A malformed reply shows that the provider is
answering. The engine asks the same model again, enforcing the output format where the provider
supports it. It also retries a move the rules reject. This lets the original model make the move
before another model takes over. A refused primary credential has a different consequence:
later turns would use that credential too, so the server ends the game with a reason.

**A stall goes to a rescue the game can pay for.** The catalogue defines the model pairings.
A player using one provider key can use a second model from that provider. For the first Gemini
pairing, the rescue was a generally available model in a different quota pool. That gave it a
chance to answer during congestion on the primary's pool, although an outage across the provider
could still affect both. No measurement compared pairings. Switching Gemini from Vertex to
Google's Developer API was also considered. It was unclear whether the trial credits covered
that API. A later change let players supply a second provider's key for rescue. A viewer gets
no transcript notice when a different model takes a turn. [Incident and alternatives](../../../docs/agentic_ai_encountered_issues.md)

**A house game follows its catalogue setting.** The starting row for Claude Haiku 5.5 records
my decision to give it no rescue, without a reason. In that configuration, a stalled house turn
goes from the primary to the legal default, and the breaker has no model to redirect turns to.
A later issues-log entry names Sonnet 5.5 as the rescue. The server reads the live catalogue
from a database table, and that row has yet to be checked. [Catalogue evidence and conflicting record](report_plan.md)

**The breaker belongs to one game.** A provider-wide shortage and a single key over quota can
both produce the same rate-limit error (HTTP 429). In the Gemini incident the message was “resource exhausted”.
Redirecting every game on that provider could move players whose keys still work. Counting
primary stalls within one game confines the decision to seats that share its configuration.
The cost is that, in a provider-wide outage, each affected game encounters the outage separately.

A short run of consecutive stalls was easier to act on than a failure rate from one game's
sparse calls. The default threshold is two and the cooldown is 300 seconds. Their exact values
were matters of judgment. A successful primary move clears the count. When the cooldown ends,
concurrent turns can each try the primary. Another primary stall can reopen the breaker.
A recovery attempt therefore costs a real turn its ordinary request budget. The engineering
note compares per-model, per-provider and per-key breakers. The incident record does not establish
that those alternatives were weighed at the time. [Resilience note](../../_study/engineering_notes/01_resilience_patterns.md)

**When generation is exhausted, the rules supply a move.** A failed discussion turn becomes a
technical pass so the record distinguishes it from a player's choice to stay silent. A vote or
wolf kill gets a random legal target. A night role takes its “do nothing” action when available,
and otherwise gets a random legal target. The phase can finish, although a random vote or kill
can change who wins.

## 4. How the server isolates a lesson-store failure

After an embedding-model change, every request to start a game returned a 500. Each new game
tried to rebuild a search index made with the previous embedding model. The rebuild needed to write new vectors
to a read-only folder.
Even a player who had switched memory off could not start a game.

The fix moved the store to Postgres and removed the per-game rebuild. A separate job publishes
lessons. Games with memory off skip the store. When a player requests memory, the server checks
that lessons have been published, the index matches the embedding model and strategy lessons
exist. A failed check returns a 409 with the reason. During the deploy, memory-off games became
available while the store was empty, and a memory-on request received the 409. After publication,
a house-funded memory-on game ran. [Deploy checks](../../../frontend/docs/deploy_log.md)

Once play has begun, a failed lookup costs the seat its lessons for that turn. Ending the whole
game would cost the player more. The player currently receives no notice of the missed lookup.
The record leaves open why an empty set of strategy lessons alone makes the store unready.

**Embedding hosts.** The server requests Nebius first and DeepInfra second. A third host was
excluded because it serves a reduced-precision model. Lesson matching compares vectors against
fixed thresholds, so a change in precision could affect which lessons match. That consequence
is an inference. A check on ten sentences found cosine similarities of 0.99723 to
0.99790 between the two selected hosts' vectors. The script and results were not retained.
The check compared vectors and did not exercise failover when a host refused a request.
[Probe record](../../_study/engineering_notes/01_resilience_patterns.md)

## 5. What the design establishes and what remains open

**A turn can still take minutes.** If both models time out twice, their four configured
30-second timeouts add up to 120 seconds. The table applies the same arithmetic to longer
paths. SDK retry delays and time spent elsewhere in the turn are outside these sums.

| Example path | Sum of configured attempt timeouts |
|---|---|
| The primary and rescue both stall | 120 seconds |
| The primary returns a malformed reply, the correction attempt stalls, then the rescue stalls | 180 seconds |
| The same discussion turn also stalls on its echo check | 240 seconds |
| Memory retrieval first needs a situation summary, and both its primary and rescue stall | Add 120 seconds |

With memory on, the last two discussion paths can therefore account for 300 or 360 seconds in
configured timeouts alone. Actual elapsed times for these paths have yet to be measured.

The proposed change gives the two helper calls shorter timeouts and checks the elapsed turn
time between calls. An over-budget turn would take its legal default. The budget value is open.
A call already in progress could still run past it. An asynchronous engine could enforce a
deadline during a call but would require a rewrite. Shortening every call and removing the SDK
retry would also discard some healthy slow replies. With the seed house configuration, that
retry is the last opportunity for the model to answer. [Options considered](report_plan.md)

**The helper calls and the embedding request were brought under the same rules.** The situation summary prepares a lesson query, and the echo check judges whether a discussion line adds anything new. Earlier those helpers could still call a primary that the seat's breaker had moved away from. They now respect the breaker and count stalls (`d0ed20c5`). The embedding request has an explicit 30-second timeout, and the application has sole control of embedding retries, with up to five attempts and waits of 2, 4, 8 and 16 seconds (`999f2a76`). Both changes are deployed and have not yet been exercised in a hosted game. [Implementation status](../../_study/engineering_notes/improvements.md)

**What was checked.** Engine tests exercise a stalled primary handing over to rescue, an
exhausted discussion becoming a technical pass, and a failed rescue producing a legal target.
Checks made at an earlier deploy exercised the lesson-store behavior at game creation. These answer
different questions from how often players encounter a fallback. [Engine tests](../../../tests/engine/test_model_fallback.py) · [Deploy record](../../../frontend/docs/deploy_log.md)

**What an operator can see.** Rescues and legal defaults appear in logs, but there is no
aggregate count for stalls, rescues or defaults. (A per-game record of rescued and defaulted turns is now saved on the game's row; see the [observability report](../../tracing/report.md), section 4.4.) A successful SDK retry can hide the first
attempt's timeout. The available records do not establish failure frequency or how long a
player typically waits for rescue. Some failure classification depends on words in provider
messages and could change if a provider changes its wording. A game that stops producing output
for a reason outside a model request has no watchdog.

## 6. Incident and deployment record

| Date | Evidence |
|---|---|
| 2026-09-30 | The 301-second Gemini draft exposed the silent wait and layered retries. The first timeout and breaker changes reached the server on 2026-10-01 at `a651988`. |
| 2026-10-14 | The stale lesson index blocked all game creation. The Postgres store and readiness check shipped at `344b9e58`. The memory-on smoke game after publication was `2f19d908`. |
| 2026-10-21 | DeepSeek game `e45eda20` exposed the gap in timeout coverage. Wider client coverage and second-provider rescue shipped at `dd985ebe`. |
| 2026-11-11 | Code review identified the helper and embedding gaps. The two subsequent commits are described in section 5. |
| 2026-11-19 | Server image `087812dd` is deployed, carrying every change above. No game was played on it. |

The [issues log](../../../docs/agentic_ai_encountered_issues.md) and
[deploy log](../../../frontend/docs/deploy_log.md) preserve the sequence of events.
The [report plan](report_plan.md) indexes the evidence for each decision, including alternatives,
deployment status and unresolved questions.
