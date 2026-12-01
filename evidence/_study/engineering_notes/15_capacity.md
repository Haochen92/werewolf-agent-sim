# U15. Capacity: limits, the bottleneck, and a cap on games

**Reading time:** about 25 minutes for Parts 1 and 3 (estimate); Part 5, 5 minutes · **Builds on:** U2 (threads, pools, the event loop), U14 (the daily limit on house-paid games) · **Related:** U1 (what a seat does when a provider answers 429), U6 (one queue per viewer), U8 (recording what a measurement needs) · **Feeds write-up chapters:** 7, if at all

**The question:** how much work can this service take at once, which resource runs out first,
and what happens to the next request when it does?

**First answer, before reading on:** what are the columns of a capacity table, and why does
raising a limit that is not the smallest one change nothing? A rough answer is enough; Part 5
is the stopping check.

**Reading path.** Part 1 is the general method in six short sections. Part 3 is my Werewolf
server, and its centre is one table (3.2). Part 5 is the summary. This note is short on
purpose.

**What this note can and cannot say.** No load test has been run on my server, and the memory
one game uses has never been measured. So Part 3 gives the limits read from the code, the
arithmetic that follows from them, and the plan for measuring. It does not give a measured
number of games. Each figure is marked **measured**, **arithmetic** or **unknown**.

**Enough for this pass (2026-11-22).** Answer "how many games can it run, and how would you
scale it?" without notes: the method, the limits that exist, which ones are candidates for the
bottleneck and why that is not settled, what I would measure first, and what more processes
would and would not add.

**Core and detail.** The core is four ideas: capacity is a table of resources, not one number
(1.1); the smallest result in the table is the bottleneck (1.2); what happens at a limit is a
design choice between waiting, refusing and failing (1.3); and adding processes multiplies only
the limits that belong to a process (1.6). How to measure (1.5) is detail for this pass.

## The whole idea

```text
for each resource one unit of work uses:

   limit of the resource  ÷  use per unit of work  =  units at which it runs out

   threads       64        ÷   9 per game            =   7 games      (arithmetic)
   memory        ? GB      ÷   ? MB per game         =   ?            (unknown)
   provider      ? calls/min ÷ ? calls/min per game  =   ?            (unknown)
                                                         ───
                                    the smallest of these is the bottleneck,
                                    and it sets the cap on running work
```

| Concept | The question it answers |
|---|---|
| Capacity table | Which resources does one unit of work use, and what is the limit of each? |
| Bottleneck | Which resource runs out first? |
| Behaviour at the limit | Does the next request wait, get refused, or break something? |
| Admission control | Who decides, and when, that no more work is accepted? |
| Shared limits | Which limits are outside my process and shared with other work? |
| Scaling | What does a bigger machine or a second process add, and what does it not? |

---

# Part 1 — Fundamentals

The example is the support assistant from U6 and U8 to U10. One request is one customer
question: the agent looks an order up in the database, calls a model twice, and streams its
answer to the browser. The whole request takes about twenty seconds.

## 1.1 Capacity is a table

"How many requests can it handle" has no single answer until each resource is listed. One
request uses several resources at once, and each has its own limit:

| Resource | One request uses | Limit | Where the limit is set | When it is used up | How the figure is known |
|---|---|---|---|---|---|
| Worker threads | 1 for 20 s | 40 | The server's thread pool | The next request waits for a thread | Read from configuration |
| Database connections | 1 for 50 ms | 10 | The connection pool | The next query waits, then fails after a timeout | Read from configuration |
| Memory | 30 MB | 2 GB | The container | The operating system kills the process | Measured under load |
| Model calls | 2 calls, 6,000 tokens | 200,000 tokens a minute | The provider, per API key | The provider answers 429 | The provider's account page |

The last column matters as much as the others. A limit read from configuration is certain. A
"use per request" is certain only when it was measured. A figure that was worked out by
dividing two numbers is arithmetic, and it is reported as arithmetic.

## 1.2 The bottleneck

Divide each limit by the use per request. The result is the number of requests at which that
resource runs out. The smallest result is the **bottleneck**.

In the table above: threads give 40 requests at once. Memory gives about 66. The provider gives
about 33 requests a minute, which at 20 seconds each is about 11 at once. So the provider's
rate limit is the bottleneck, and the service can run about 11 requests at once.

Two consequences:

1. **Raising any other limit changes nothing.** Doubling the thread pool to 80 leaves the
   answer at 11.
2. **Removing a bottleneck exposes the next one.** With a higher rate limit, threads become the
   bottleneck at 40. Capacity work is repeated: find the smallest, raise it, measure again.

For an application built on model calls, the provider's rate limit is often the bottleneck,
because one request uses thousands of tokens and the limit is shared by every user of the key.

## 1.3 What happens at the limit

Each resource does one of three things when it is used up, and the difference is what the user
experiences.

| Behaviour | What the user sees | When it is acceptable |
|---|---|---|
| **Wait** (a queue) | The request is slow. If the queue has no size limit, it grows and every request becomes slow | Short bursts, with a bounded queue and a timeout |
| **Refuse** | A fast, clear answer: "busy, try again in a minute" (HTTP 429 or 503, with `Retry-After`) | Always preferable to the row below |
| **Fail** | An error part-way through, or the process is killed and every request in it is lost | Never by design |

**Admission control** is the decision to refuse new work before it starts, at a cap chosen from
the capacity table. Its purpose is to keep the work already accepted healthy. A service without
it accepts everything and degrades for everyone at once. **Load shedding** is the same idea
applied under overload: drop the least important work first. **Backpressure** is a slow
consumer making its producer slow down, in place of an unbounded queue between them.

The cap and the limits form a pair. Once a cap of N requests exists, each pool is sized from
it: N times the use per request, plus a margin.

### Check

A service has a thread pool of 40, a database pool of 10, and no cap on requests. Under a
burst, requests begin to fail with "timed out waiting for a connection" after 30 seconds. Which
behaviour from the table is this, and what are two fixes?

<details><summary>Answer</summary>

Waiting that turns into failing: the 11th concurrent query waits in the pool's queue and fails
at the pool's timeout, after the user has already waited 30 seconds. Fix one: a cap on requests
at the number the database pool supports, so the extra requests are refused at once with a
clear message. Fix two: raise the database pool, if the database itself has room for more
connections. The first fix is needed in any case, because every limit can be exceeded by a
large enough burst.

</details>

## 1.4 Limits outside the process

Some limits do not belong to the service's own process:

- **The provider's rate limit** belongs to an API key. Every process, every user and every
  batch job that uses the key shares it.
- **The database's connection limit** belongs to the database. Every process that connects
  shares it.
- **The host's memory and processors** are shared with whatever else runs on the machine.

These are the limits that a second copy of the service does not raise (1.6).

## 1.5 Detail: measuring it

1. **Decide the unit of work and the mix.** For the assistant, one question with two model
   calls.
2. **Replace the model with a stand-in that waits for a realistic time.** This measures the
   service's own limits (threads, memory, connections, the event loop) without spending money
   and without the provider's limit interfering. The provider's limit is then read from the
   account and added to the table.
3. **Raise the number of concurrent units in steps** (1, 2, 5, 10, 20) and record at each step:
   memory, threads in use, time waiting for a thread or a connection, and the time a request
   takes.
4. **Find the step where a request first becomes slower.** That is where a resource began to
   queue. The memory readings give memory per unit.
5. **Run one step for a long time** (a soak test). This shows memory that is never released,
   which a short test does not.

A measurement with a stand-in shows the service's own limits only. It says nothing about the
provider.

## 1.6 Raising capacity

| Step | What it adds | What it does not add |
|---|---|---|
| Raise the bottleneck's limit (a bigger pool, a higher rate limit) | Capacity up to the next bottleneck | Anything beyond that |
| A bigger machine (vertical scaling) | Memory and processors for one process | The provider's rate limit, the database's limit |
| More processes (horizontal scaling) | Everything that belongs to a process: threads, the event loop, process memory | The provider's rate limit, the database's connection limit, the host's memory if they share a host. Each process's pools add up against those shared limits |

More processes also need the work to be able to run in any of them. State that lives in one
process's memory (a session, a cache, a queue of events for connected browsers) ties a unit of
work to that process. That state has to move to a shared store, or the work has to be routed
to the process that holds it.

## 1.7 Deciding it for a new system

| Question | What the answer decides |
|---|---|
| 1. What is one unit of work, and which resources does it use? | The rows of the table |
| 2. What is each limit, where is it set, and is it mine or shared? | The limit columns, and which rows more processes will not raise |
| 3. Which per-unit figures are measured? | What to measure before trusting the table |
| 4. Which row gives the smallest result? | The bottleneck and the cap |
| 5. What does a refused caller see? | The status code, the message and when to retry |
| 6. What state lives in process memory? | What must change before a second process can be added |

---

# Part 3 — My Werewolf system

The unit of work is one running game: ten seats, up to twelve days, and for each AI seat's turn
between one and three model calls. A game runs for tens of minutes.

## 3.1 The shape of the server

- **One process and one event loop.** The server is started as a single `uvicorn` process with
  no worker setting. Each game is one asyncio task in it.
- **One host, shared.** The host has 4 processors. It also runs the trace store and other
  projects. One reading on 2026-11-12 showed 23 GB of memory with about 12 GB available, and
  the idle server using about 256 MB.
- **The engine is blocking code**, so each model call occupies a thread while it waits (U2).

## 3.2 The capacity table

| Resource | One game uses | Limit | Where it is set | When it is used up | How the figure is known |
|---|---|---|---|---|---|
| Main thread pool | 1 thread by day; up to 9 in a night step | 64, shared by every game and by request jobs | `server/app.py` | The next engine step waits for a thread | Limit read from code. Per-game use from U2, not measured on a real game |
| Per-phase threads | Up to 10 (one per seat) during a round or a vote | No shared limit: a pool is created for each phase | `Agents/config/langgraph.py` | Does not run out | Read from code |
| Memory | Unknown | No container limit; the host's free memory | `docker-compose.yml` | The host runs short and the operating system kills a process; if it is the server, every game stops | Idle use measured once. **Per game: unknown** |
| Checkpoint connections | 1 during a save | 4, shared by every game | `server/graph_runtime.py` | A save waits, then fails after 30 s | Read from code |
| Lesson store connections | 1 during a lookup | 4, shared by every game | `Agents/memory/persistence/postgres.py` | A lookup waits, then fails after 30 s | Read from code |
| The server's own table connections | 1 during a query | 5, plus 10 more under load | Library default (`server/db.py` sets none) | A query waits, then fails after 30 s | Read from code |
| Postgres connections in total | Up to 23 from this server (15 + 4 + 4) | Not set in the repository | The database container | New connections are refused | 23 is arithmetic. **The limit: unknown** |
| Model calls | Up to 10 at once in a round or a vote | The provider's rate limit for the key | The provider | 429, which the seat treats as a stall (U1) | **Unknown: the limit is recorded nowhere** |
| Viewer connections | One open response and one queue per viewer | None; the queue has no size limit | — | Memory grows | Read from code |
| Processor time | Unknown | 4 processors, one event loop | The host | Every game and every request slows | Not measured |
| Running games | — | **None** | — | Nothing refuses a game | Read from code |

**Arithmetic from the first row.** 64 threads divided by 9 threads for a night step gives 7. So
seven games that reach a night step at the same moment fit in the main pool, and an eighth
would wait for a thread. This is arithmetic from two numbers. It is a statement about one
resource at one coinciding moment, not the server's capacity.

## 3.3 Which resource runs out first

Not settled. No load test has been run, and memory per game is unknown, so the table cannot be
completed. What I can say from the code:

- **Threads are unlikely to be first.** They need seven games to be in a night step at the same
  moment, and the result is waiting, not failure.
- **The two shared database pools of 4 were the limit in an earlier design**, when one lock made
  every game's saves and lesson lookups take turns. Measured with stand-ins on my own machine,
  eight saves of 0.2 s for eight games took 1.6 s. Each game now has its own saver and its own
  lesson store on the shared pools, so up to four saves run together. The pools of 4 are the
  next limit on that path; a loaded server has not been measured.
- **The provider's rate limit is the most likely bottleneck for house-paid games**, by the
  reasoning of 1.2: every house-paid game shares one API key, one game sends up to ten model
  calls at once, and no code limits model calls across games. Its value is not recorded, so
  this is reasoning and not a result. A game on a player's own key uses that player's limit
  instead.
- **Memory is the one that would do the most harm**, because it is the only row whose failure
  stops every game at once, and it is the row with no measurement.

## 3.4 What happens at each limit today

Nothing refuses a game. A game that the server cannot serve well is accepted, and the effect
appears later:

| Limit reached | What players experience |
|---|---|
| Main thread pool | Turns start late in every game |
| A database pool | A save or lookup waits up to 30 s, then raises an error inside a game |
| Provider rate limit, on a house-paid game | The seat's call counts as a stall. House-paid games have no rescue model, so the seat passes in discussion or gets a default move (U1) |
| Memory | Every running game stops; each resumes from its last checkpoint after the restart (U3) |

## 3.5 The limits that do exist

- **10 house-paid games per UTC day.** The check counts the day's game rows and refuses with
  402 and `Retry-After`. It checks and does not reserve, so games started at the same moment can
  pass it together (the race in U7 1.5). Games on a player's own key are never counted.
- **Per game:** 30 seconds and 2 attempts per model call, 12 days at most, 3 drafts per human
  question, 120 seconds for a human turn in a multiplayer game.
- **A game left waiting with nobody connected** is removed from memory after 1 hour (solo) or
  1 day (multiplayer).
- **No rate limit** on any route, in the application or at the proxy, and no limit on viewers.

Because of the first limit, the number of house-paid games running at once is small in
practice. The open case is games on players' own keys, which nothing limits.

## 3.6 How I would measure it

Not done. The order I would follow, by 1.5:

1. **Memory per game first**, because it is the missing figure and the worst failure. Run the
   server with scripted players (the model replaced, as the restart test already does) and
   read the container's memory with 0, 1, 5 and 10 games running.
2. **Set the two limits as a pair:** a cap on running games, and a container memory limit of
   idle use plus per-game memory times the cap, plus a margin. A refused game is told "the
   server is full, try again shortly" with 503 and `Retry-After`.
3. **Derive the main pool from the cap** (cap times 9, plus room for request jobs). Today's 64
   came from one incident, not from a cap.
4. **Record threads in use and time spent waiting for a thread**, which nothing records today
   (U8), then raise the number of games in steps until a turn first starts late.
5. **Read the provider's rate limit from the account** and add it to the table.

## 3.7 Beyond one process

A design for several worker processes exists on paper
(`working/u15_detail_workers_and_leases.md`): games advanced by workers that claim jobs from a
Postgres table, with a lease per game. It is not built. By 1.6 it would add threads, event
loops and process memory. It would not add host memory, database connections or provider quota.
Three things in my server live in one process's memory and would have to change first: the
game session with its event history and viewer queues, the turn cache, and a player's API key.

## 3.8 Known limitations

| Gap | Consequence | Possible direction |
|---|---|---|
| 1. No load test or soak test exists | "How many games" has no measured answer | 3.6 |
| 2. Memory per running game is unknown, and the container has no memory limit | The one failure that stops every game is the one with no figure | 3.6, steps 1 and 2 |
| 3. Nothing limits running games | A game the server cannot serve well is accepted | A cap, set from the table |
| 4. The provider's rate limit for the house key is not recorded, and no code limits model calls across games | The likely bottleneck for house-paid games is not known | Record it; a shared limiter if it proves to be the bottleneck |
| 5. The turn cache deletes an expired entry only when the same key is read again. The keys contain the game's id, so a finished game's entries are not read again | Finished games' cached turn results probably stay in memory until the process restarts. Read in the library's code, not measured | Clear a game's entries when the game ends, or a cache with a size limit |
| 6. The daily limit on house-paid games checks without reserving | Games started together can exceed it | Reserve when the game is launched |
| 7. The Postgres connection limit is not set or recorded | Whether 23 connections from this server fit beside other clients is not known | Read it from the database and record it |
| 8. Viewer queues have no size limit, and no route has a rate limit | A viewer that stops reading, or a client that reconnects in a loop, costs memory and processor time | A queue limit (U6 gap 1); a limit at the proxy |

---

# Part 4 — Design choices

**What happens to a game the server has no room for?**

| Design | Benefit | Cost | My system |
|---|---|---|---|
| Refuse at a cap | Running games stay healthy; the caller gets a clear answer at once | A player is turned away; the cap has to be measured | No |
| Queue the game until there is room | Nobody is refused | A waiting room and its timeouts; a long wait is worse than a refusal for a game | No |
| Accept everything | Nothing to build | Every game degrades together, and memory can stop them all | Yes, today |

**How would capacity be raised?**

| Design | Benefit | Cost | My system |
|---|---|---|---|
| One process, limits sized from a cap | The simplest to run and to reason about | One process's ceiling; a restart stops every game | Yes, without the cap |
| Several worker processes | More threads, loops and memory; a crashed worker stops only its games | State must leave process memory; leases and a job table to get right | On paper only |
| An engine without blocking calls | No thread per model call | A rewrite of the engine | No (U2) |

---

# Part 5 — Review

## In 30 seconds

Capacity is a table: for each resource, what one unit of work uses, the limit, where it is set,
what happens when it is used up, and whether the figure is measured. Dividing the limit by the
use gives where each resource runs out, and the smallest result is the bottleneck. Raising any
other limit changes nothing. At a limit, work waits, is refused or fails; a cap that refuses
early protects the work already running. Limits outside the process (the provider's rate limit,
the database's connections, the host) are not raised by adding processes, and state held in
process memory has to move before a second process can share the work.

## My Werewolf system in one paragraph

My server is one process on a 4-processor host, with one task per game and blocking model calls
on threads. I have not load-tested it, so I do not have a measured number of games. From the
code: the main thread pool of 64 fits seven games in a night step at the same moment, which is
arithmetic; the database pools are 4, 4 and 15 connections; nothing limits running games; and
memory per game has never been measured, with no container limit. For house-paid games the
likely bottleneck is the provider's rate limit, because they share one key and one game sends
ten calls at once, but that limit is not recorded. The first thing I would do is measure memory
per game with scripted players, then set a cap on running games and a container memory limit
together, and refuse a game beyond the cap with a clear message. More processes would add
threads and memory but not provider quota or database connections, and the session, the turn
cache and the player's key would first have to leave process memory.

## Stopping check

In two minutes, without the note: the columns of the table; why the smallest result decides;
the three behaviours at a limit; which of my limits are read from code and which figures are
unknown; what I would measure first and why; what a second process would not add. If those
connect, this pass is done.

## Problems

**Problem A.** A document question-answering service receives 50 questions a second at its
peak. One question retrieves passages from a vector database and makes one model call of about
4,000 tokens. Build the capacity table's rows and say which one to check first.

**Problem B.** "How many concurrent games can your server handle, and how would you scale it?"
Answer for my system from memory.

**Problem C.** A draft sentence for the write-up: "The server supports seven concurrent games."
What is supported, what is not, and what is the accurate wording?

---

# Appendix A — Answers to the problems

**Problem A.** Rows: the model provider's rate limit (50 questions a second at 4,000 tokens is
12 million tokens a minute, which is far above an ordinary account's limit, so this is the row
to check first); the embedding call for each question, which has its own rate limit; vector
database queries a second and its connection pool; the service's concurrency (threads or
tasks), which depends on how long one question takes; memory per in-flight question; and the
open streaming connections. Beyond the cap, a question is refused with a clear message or
queued with a bounded queue. Caching answers to repeated questions lowers the use per question
on the bottleneck row.

**Problem B.** The paragraph in Part 5. Its order: no measured number and why; the limits read
from the code; the likely bottleneck and the reasoning; what I would measure first; the cap;
what more processes add and do not add.

**Problem C.** Supported: the main thread pool is 64, and by U2's count a night step uses up to
9 of its threads, so seven games in a night step at the same moment fit without waiting. Not
supported: "supports". Seven is arithmetic on one resource; memory per game, the provider's
limit and processor time are unknown, and no load test was run. Accurate wording: "No load test
has been run. Read from the code, the thread pool fits seven games in their busiest step at
once; memory per game and the provider's rate limit are not measured."

---

# Appendix B — Implementation and evidence reference

*Each claim carries its support: **code** (the file and symbol were read on 2026-11-22),
**run** (a measurement, with its conditions), **doc** (a written record, not re-read in the
code). Paths are from the repository root.*

**The shape (3.1)**

- One `uvicorn` process, no worker setting: **code** `Dockerfile` (`CMD`)
- One task per game: **code** `server/game/game_session.py` (`GameSession.start`)
- 4 processors; 23 GB with about 12 GB available; about 256 MB idle: **run** one reading on the
  production host, 2026-11-12, recorded in U2 Appendix B; not repeated

**The table (3.2)**

- Main pool of 64: **code** `server/app.py` (`lifespan`)
- 1 thread by day, up to 9 in a night step: **doc** U2 section 3.4; not re-derived, not measured
  on a real game
- Per-phase pool, one thread per seat: **code** `Agents/config/langgraph.py`
  (`subgraph_max_concurrency`)
- No memory limit on the server's container: **code** `docker-compose.yml`
- Checkpoint pool of 4 and one saver per game: **code** `server/graph_runtime.py` (`startup`,
  `graph_for_game`)
- Lesson store pool of 4: **code** `Agents/memory/persistence/postgres.py` (`open_store`)
- The server's own engine created with no pool settings, so the library's 5 plus 10 apply:
  **code** `server/db.py` (`Database.startup`)
- No size limit on a viewer's queue: **code** `server/game/game_session.py` (`subscribe`)
- No limit on running games: **code** `server/game/live_game_registry.py`

**Which runs out first (3.3)**

- Eight 0.2 s saves took 1.6 s under the earlier shared saver: **run**
  `measurements/u2_saver_lock.py`, 2026-11-11, my own machine, stand-ins with fixed delays
- A saver and a lesson store per game (commit `2c41646b`): **code** `graph_for_game`; **test**
  `tests/server/integration/test_game_isolation.py`
- House-paid games share one key: **code** `Agents/llm_factory/providers/anthropic.py`; no rescue
  model for the house-funded model: **code** `Agents/llm_factory/catalog.py`

**Existing limits (3.5)**

- The daily limit and its "checks without reserving" note: **code** `server/house.py`
  (`HousePolicy.authorize`), `server/config.py` (`HOUSE_GAMES_PER_DAY`)
- Per-call limits: **code** `Agents/llm_factory/accessors.py`; drafts: `DRAFTS_PER_TURN`
- No rate limit at the proxy: **doc** the fact gathering for this note read the production
  Caddyfile; I did not re-read it

**The turn cache (3.8 gap 5)**

- An expired entry is deleted only in `get`, for the key being read: **code** the installed
  library, `langgraph/cache/memory.py` (`InMemoryCache.get`, `set`)
- One cache for the process, 6-hour expiry: **code** `Agents/graphs/day.py`,
  `Agents/config/langgraph.py` (`TURN_CACHE_TTL_SECONDS`)

**Not established**

- Memory per running game; processor time per game; the provider's rate limit for the house
  key; the Postgres connection limit; how many games run before a turn first starts late.
- No load test, soak test or capacity test exists in the repository.

**Out of date elsewhere, found while writing this note**

- `working/u15_seed_notes.md` and U2 section 3.8 still describe the two database paths as
  behind one shared lock; rows 4 and 5 of `improvements.md` still say "chosen to build". The
  code has a saver and a lesson store per game.
