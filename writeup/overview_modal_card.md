# The Ninth Express: card, modal and resume versions

*Drafted 2026-12-01. Short versions of [overview.md](overview.md) for the portfolio hub and the resume. Each one states only what the overview page states.*

| Version | Where it appears | What the reader decides | Length |
|---|---|---|---|
| Card | The portfolio hub, beside the other projects | Whether to open this project | About 50 words, eight tags |
| Modal | Opens from the card | What was built and which skills it shows | About 220 words |
| Resume | The projects section of the resume | Whether the project matches the role | Five bullets |
| Overview page | Opens from the modal | How the engineering problems were approached | [overview.md](overview.md) |

---

## Card

**Image:** a screenshot of the live stage ([8_frontend/exhibits/live_stage_day.jpg](8_frontend/exhibits/live_stage_day.jpg)).

### The Ninth Express

*Multi-agent AI · Full-stack application*

A multiplayer social deduction game in which human players and LLM agents share ten seats. The agents discuss, bluff, vote and act at night with incomplete information.

I designed and built the agent orchestration, the evaluation of agent behaviour, and the live application with replay.

`Multi-agent orchestration` `LangGraph` `LLM evaluation` `Context engineering` `RAG` `FastAPI` `React` `PostgreSQL`

**View project details** (opens the modal) · [Play or watch](https://wolf.liuhaochen.com/) · [Source code](https://github.com/Haochen92/werewolf-agent-sim)

---

## Modal

### The Ninth Express

*Multi-agent AI · Full-stack application*

The Ninth Express is a multiplayer social deduction game with ten players and twelve possible roles across four factions. Human players and LLM agents hold free-form discussions, reason with incomplete information and compete for their faction's objective. Finished games can be replayed with each agent's private notes revealed.

I designed and developed the application independently, using AI coding agents to accelerate development. A design objective was a coherent, engaging game on relatively inexpensive models.

| Player seats | Median model calls per game | Median inference cost per game |
|---:|---:|---:|
| **10** | **183** | **US$0.17** |

*Calls and cost are from 16 AI-only Haiku games.*

**Engineering highlights**

- **Multi-agent orchestration.** A LangGraph engine that combines a reply-driven conversation scheduler, parallel votes and night actions, and role-specific limits on what each agent can know.
- **Context engineering and reasoning support.** Structured outputs, summaries that compress earlier days, persistent strategy notes and a rule-based deduction engine.
- **Evaluation and agent memory.** Frozen-turn replays, LLM judges checked against human labels and controlled whole-game comparisons, and an experimental RAG pipeline that turns finished games into lessons retrieved during play.
- **Live application.** Human turns that pause and resume the engine, event streaming over SSE filtered for each viewer, recovery after a server restart, and failover to a backup model when a provider stalls.

**Stack:** Python, LangGraph, FastAPI, PostgreSQL, Langfuse, Sentry, Docker, Next.js, React, TypeScript and Mantine.

**Read the engineering case study** (opens [overview.md](overview.md)) · [Play or watch](https://wolf.liuhaochen.com/) · [Source code](https://github.com/Haochen92/werewolf-agent-sim)

---

## Resume

**The Ninth Express: multi-agent AI application** | Independent project

[Live demo](https://wolf.liuhaochen.com/) · [GitHub](https://github.com/Haochen92/werewolf-agent-sim) · Technical case study (link to be added when the portfolio hub is live)

*Python, LangGraph, FastAPI, PostgreSQL, Next.js, React, TypeScript, Langfuse, Docker*

- Designed and deployed a multiplayer social deduction game for up to ten LLM agents and human players, orchestrated in LangGraph with a reply-driven conversation scheduler, parallel votes and night actions, and role-specific information isolation.
- Improved agent decisions with structured outputs, context compression, persistent strategy notes and a rule-based deduction engine, and evaluated each change with frozen-turn replays, LLM judges checked against human labels and controlled whole-game comparisons.
- Built an experimental RAG pipeline that extracts strategic lessons from finished games offline and retrieves them during play by role, decision phase and semantic similarity.
- Built the live application with FastAPI and Next.js: human-in-the-loop turns that pause and resume the engine, viewer-specific event streaming over SSE, recovery from PostgreSQL checkpoints after a restart, and failover to a backup model through timeouts and a per-game circuit breaker.
- Ran games at a median inference cost of US$0.17 across a median of 183 model calls (16 games), using low-cost models, prompt caching, parallel calls and offline batch processing of post-game analysis.

<!--
Sources and checks, 2026-12-01:
- Every claim is taken from writeup/overview.md as it stood on 2026-12-01; nothing here goes beyond it.
- 183 median calls and US$0.17 median cost: the 16 manifests in
  evidence/gameplay/data/persona_voice_games/ (median 182.5 calls, median cost 0.167).
- Memory is described as experimental and never as improving play (overview.md, "Learning from
  previous games": mixed results, off by default).
- The deduction engine is described as something the project has ("with ... a rule-based
  deduction engine"), not as code written by hand; its solver is AI-written.
- The cost bullet says the games "ran at" that cost "using" the listed measures. It does not say
  the measures produced the figure: no before-and-after comparison of whole-game cost exists.
- Starting point: a draft from a chat assistant, reviewed against the records the same day. Changed
  from that draft: tracking parameters removed from the links; "I independently designed" replaced
  by the overview's ownership sentence; "crash recovery" replaced by recovery after a restart;
  "achieving a median cost" replaced by "ran at"; "Engineered ... a deduction engine" reworded.
- If the resume needs four bullets, the third (the RAG pipeline) is the one to drop: it is the
  only bullet whose result was not established.
-->
