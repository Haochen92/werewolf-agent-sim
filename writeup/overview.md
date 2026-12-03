# The Ninth Express

The Ninth Express is a multiplayer social deduction game played alongside AI agents. As a variant of Mafia, it involves secret roles, competing objectives and incomplete information.

In a typical Mafia game, the majority faction (Town) must identify and eliminate a hidden minority faction (wolves or Mafia). The game alternates between day (discussion and voting) and night (actions), and ends when a faction fulfils its victory conditions. 
My version takes inspiration from *Town of Salem*, extending the format with additional factions and role-specific abilities. It features ten players and twelve possible roles across four factions.

The inclusion of AI agents enables more flexible participation and dynamic gameplay. Players can play without assembling a full group, and AI agents can take over from human players who leave during a multiplayer game. Human players can also collaborate with their own agents, providing rough notes for dialogue or delegating individual turns entirely. LLM-powered agents can engage in free-form discussions and adapt their decisions to the evolving game state, allowing each game to unfold differently.

Games can also be watched live or as a replay. After a game has ended, the **Reveal** feature allows viewers to read the agents' private assessments and strategies alongside their public dialogue and actions, offering a different perspective on how the game unfolded.

> **Exhibit placeholder (interactive snapshot of the replay, with the Reveal switch).**
>
> **Purpose.** Show the replay feature: any finished game can be watched again, and the Reveal switch shows what was hidden during play. The exhibit is about the feature, not about how well the agent reasoned.
>
> **The scene.** One frozen moment from the featured game (`e45eda20`, day three, speech event 335). Seat 10 is at the stand and says: “That's not two investigators at dawn — that's one man correcting his story.”
>
> **The one interaction.** The stage's own Reveal switch, and nothing else. No playback controls.
>
>
> | Reveal                   | What the reader sees                                                                                                                                                                                                                                                                                  |
> | ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
> | Off (the starting state) | The scene as a spectator saw it during the game: the five remaining seats, the speaker and the line. No roles.                                                                                                                                                                                        |
> | On                       | The same scene with the role on every seat (Seat 10 is the Illusionist, the last wolf; Seat 1 is the real Investigator) and Seat 10's private note from that turn: “Lone wolf. Public cover: Investigator, held nights 1 and 2. … lean on the fact … that he surfaced the claim only after mine.” |
>
> **Caption.** “A replay of a finished game. Reveal shows each seat's role and the private notes its agent wrote at the time.”
>
> **Link under it.** “Watch the whole game” to the replay on the site.
>
> **Where it cannot be interactive** (a plain markdown page): two pictures side by side, Reveal off and Reveal on, with the same caption.

Delivering these capabilities introduces engineering challenges in coordinating independent agents, improving their decision-making, and keeping the application reliable, responsive and affordable. These challenges are explored in the following sections.

The railway setting draws inspiration from *Murder on the Orient Express*, the staged dialogue presentation from the murder mystery franchise *Danganronpa*, and the visual style from the video game *Sea of Stars*. I designed and developed the application independently, using AI coding agents to accelerate development and generative AI to create visual assets.

[Play or watch](https://wolf.liuhaochen.com/) · [Game guide](https://wolf.liuhaochen.com/guide) · [Source code](https://github.com/Haochen92/werewolf-agent-sim)

## System overview


| Model calls per game     | Observed inference cost per completed game |
| ------------------------ | ------------------------------------------ |
| **104–254 (median 183)** | **USD 0.08–0.26 (median 0.17)**           |

*Both figures are from the same 16 AI-only Haiku games.*

At the time of writing, Haiku is the default model, and the site pays for games played on it with a daily cap. With their own API key, players can choose from a wider range of models from several providers, each admitted after testing. The site shows each model's average cost per finished game beside its name when a player is starting a game.

A key design objective is to achieve a coherent and engaging gameplay experience using relatively **inexpensive models**. Given the number of model calls required per game, much of the experimentation and engineering work focuses on the lowest-cost models from each provider that are viable for gameplay. While more capable models may overcome some of the behavioural and reasoning limitations discussed, relying on them would substantially increase the cost of running each game.

The game engine is orchestrated by LangGraph, which manages the game state, phase progression and execution of player turns. During an AI agent's turn, the engine constructs its system prompt and seat-specific context, calls the selected model provider for a structured response, and validates the response before accepting its decision.

The hosted application is built around a FastAPI server, which manages game sessions, human participation and connections to the browser. Human players submit their decisions through HTTP requests, while game events are delivered to players and spectators through Server-Sent Events. PostgreSQL stores the event history and engine checkpoints, supporting replay, reconnection and recovery after server restarts.

Alongside live game execution, Langfuse records traces of the workflow and model calls, while saved prompt inputs and game records support offline analysis. Individual agent decisions can be reconstructed for evaluation, and completed games can be analysed to extract strategic lessons for retrieval during subsequent games. 



```mermaid
flowchart TD
    B["Browser<br/>Next.js · React"]

    subgraph S["FastAPI server"]
        G["Game session<br/>Players, viewers and deadlines"]
        E["LangGraph engine<br/>Game state, turns and rules"]
        G <--> E
    end

    M["Model providers<br/>LLM APIs"]
    T["Langfuse traces"]
    D[("PostgreSQL<br/>Events, checkpoints and captures")]

    subgraph O["Offline processing"]
        V["Evaluation"]
        X["Memory extraction and synthesis"]
    end

    L[("Lesson store<br/>Strategic advice")]

    B -->|"Human decisions over HTTP"| G
    G -->|"Authorised events over SSE"| B
    E <-->|"Seat input and decision"| M
    E -->|"Execution traces"| T

    S --> D
    D --> V
    D --> X
    X --> L
    L -->|"Optional lesson retrieval"| E
```

**Stack:** Python, LangGraph, FastAPI, PostgreSQL, Langfuse, Sentry, Docker, Next.js, React, TypeScript and Mantine.

### Building the Ninth Express

[01 · Agent system design](#01--designing-and-orchestrating-a-multi-agent-system-for-a-coherent-gameplay-experience) · [02 · Agent evaluation and improvement](#02--improving-and-evaluating-agent-behaviour) · [03 · Live application engineering](#03--running-a-live-game-for-humans-and-agents) · [Explore the engineering](#explore-the-engineering)

## 01 — Designing and orchestrating a multi-agent system for a coherent gameplay experience

*Multi-agent orchestration · LangGraph · Conversation scheduling · Context isolation · Structured outputs*



In a traditional social deduction game, human players decide when to contribute to a discussion, respond to one another and develop strategies based on the information available to them. These interactions emerge naturally as the game unfolds.

Recreating this experience with LLM agents presents several design challenges. The game mechanics must encourage meaningful deduction and deception, the orchestration of independently invoked agents must support responsive and coherent interactions, and each agent must operate within the information boundaries and rules of the game.
### Creating room for strategic interactions

Meaningful discussion requires multiple roles capable of contributing evidence; otherwise, accusations and voting tend to rely on tone, subjective impressions and bandwagoning. At the same time, the information available to each Town role must remain incomplete, leaving room for opposing factions to construct plausible false claims.

I designed Town roles to obtain different but complementary pieces of evidence, while giving opposing factions abilities that support deception. Their role-specific instructions were also refined to encourage them to prepare plausible cover identities and maintain consistent accounts of their night actions.


 [Enabling richer strategic interactions](1_game_design_orchestration/strategic_interactions/strategic_interactions.md)



### Orchestrating the conversation and action flow

Earlier designs based on simultaneous speaking and fixed-order sequential discussion each had significant limitations. The resulting hybrid design combines parallel and sequential execution across different stages of the game. Each day begins with a parallel opening round, ensuring every player has an opportunity to share information without revealing their role through the speaking order. On voting days, a **proactive-reactive scheduler** then coordinates the discussion one speaker at a time, followed by a closing defence round where applicable. Both closing defences and voting are conducted in parallel.

At night, wolves discuss their strategy privately before collectively selecting a target, while other roles independently decide on their actions. These workflows run concurrently to reduce waiting time. Once all decisions have been collected, the engine resolves the interactions between them according to the game rules, independently of the order in which model responses arrive.
![Day and night phases showing sequential discussion, parallel choices and the rule-based resolution step](1_game_design_orchestration/exhibits/phase_execution.svg)

[Game design and orchestration](1_game_design_orchestration/game_design_orchestration.md)

The scheduler determines who speaks next using two pieces of metadata in each agent's structured response: whom the speaker addresses and what kind of exchange it represents. A question or accusation creates an outstanding reply. The scheduler prioritises these replies, newest first, and a player can respond to several accusers in one turn. When no replies are outstanding, players who have not spoken get priority. Caps on repeated exchanges prevent individual arguments from dominating the discussion. 

![The scheduler gives the next turn to a player who owes a reply, otherwise to a player who has not spoken yet, and chooses again after every line](1_game_design_orchestration/exhibits/discussion_scheduler_overview.svg)

 [Orchestrating the conversation](1_game_design_orchestration/conversation/conversation.md)

### Restricting what each player can know



While the game engine requires complete knowledge of the game state to enforce its rules, each agent must operate only with the information it is entitled to access. Some information is public, some is shared within a faction, and some is private to an individual player.

To enforce these boundaries, the engine first constructs a restricted view of the game state for each agent. Formatters convert this information into prompt variables, and role-specific prompt templates include only the variables they require. Unit tests and post-game audits check for information leakage at different stages of this process, rather than relying solely on inspecting the final prompts.




![From the full game state, the engine selects seat-specific information, formats it into prompt variables and applies a role-specific template, so an Investigator and a wolf receive different inputs; unit tests and post-game audits check the prepared inputs](1_game_design_orchestration/exhibits/context_isolation_pipeline.svg)



[Information boundaries](2_information_boundaries/information_boundaries.md)

## 02 — Improving and evaluating agent behaviour

*LLM evaluation · Context engineering · Constraint propagation · Retrieval-augmented generation (RAG) · Experimental design*



Effective gameplay requires agents to reason with incomplete information, maintain an understanding of earlier events, and adapt their strategies as the game progresses. Simply supplying the relevant information is not enough to ensure that the agents interpret and use it effectively.

Beyond improving how agents reason with existing information, I also explored whether they could improve their strategic gameplay by leveraging past gameplay experience.
Both efforts required systematic methods to investigate agent behaviour, understand the factors influencing their decisions and evaluate the effectiveness of different interventions.
### Context engineering and reasoning support

As each agent's turn involves an independent model call, its context must contain the information necessary to make a decision while maintaining continuity with its earlier assessments and strategies. 

![The prompt for one seat, built from fixed text, the game state, earlier turns, deductions and optional lessons, and the answer: reads, memory verdicts, a strategy note, then the decision](3_context_engineering/exhibits/turn_context_and_answer.svg)

The structured output guides agents through a sequence of assessments before producing a decision. Agents assess other players, evaluate the relevance of retrieved lessons where applicable, and formulate their strategy before deciding what to say or do. This also makes their decisions easier to investigate by providing a record of their stated assessments and intended strategies.

Maintaining continuity across turns presents a separate challenge. Day summaries reduce the need to repeatedly supply the entire conversation history, while a structured claim ledger tracks players' claimed roles and night actions. Private strategy notes allow agents to carry forward and adapt their assessments and plans across turns.

![Earlier discussion becomes a day summary, claim fields become a checked claim ledger, and the strategy note returns to the same player](3_context_engineering/exhibits/carried_forward.svg)




Agents may also recognise individual facts without connecting them to derive the appropriate conclusions. To address this, I introduced a deduction engine that combines rule-based deductions with constraint propagation to derive conclusions from the information available to each player. It distinguishes established conclusions from those conditional on players' claims and presents the remaining possibilities where the evidence is inconclusive.

The deduction engine supports agents in reasoning about the available evidence, while strategic judgement and decision-making remain the responsibility of the agents.
[Context engineering](3_context_engineering/context_engineering.md)

### Learning from previous games

Unlike human players who can accumulate experiences across games to play better, AI agents begin each game with a fresh context. I wanted to explore whether agents could benefit from accumulated gameplay experience without the computational cost and inflexibility of reinforcement learning.

The system uses a retrieval-augmented approach, where strategic lessons are stored alongside descriptions of the situations in which they apply. During gameplay, relevant lessons are retrieved based on the agent's role, decision phase and semantic similarity to the current situation. 


![Offline learning writes lessons into a store, gameplay retrieves them for the player's current situation, and offline curation removes weak lessons](4_memory/exhibits/memory_pipeline.svg)





An offline pipeline analyses completed games, extracting observations of individual decisions and their consequences before synthesising them into reusable strategic lessons. While offline analysis has access to the complete game record, the situations used for retrieval must be described using only information that would have been available to the player at that time. As the memory store grows, deduplication prevents redundant lessons from competing for limited retrieval slots. Agents also record whether they followed, overrode or considered each retrieved lesson irrelevant. Combined with decision-level evaluation, these records inform the retention and pruning of lessons, allowing the memory store to be refined over successive learning cycles.

Experiments with earlier iterations produced mixed results and did not establish an improvement in gameplay. Memory therefore remains an experimental option that is off by default. 
 [Memory pipeline and evidence](4_memory/memory.md)

### Evaluating agent behaviour

Evaluation of the system addresses two fundamental questions: whether its components behave as intended, and whether proposed changes improve that behaviour.

Given the interdependencies between LLM components and the considerable variation in gameplay outcomes, I evaluate components against their individual responsibilities, examine their effects on agent decisions, and assess whether improvements translate into better overall gameplay.

![Three evaluation scopes (component, frozen turn and whole game), each with examples and measures, resting on shared experimental controls and measurement validation](5_evaluation/exhibits/evaluation_framework.svg)

**Establishing intended behaviour.** Deterministic checks are used where correctness can be established programmatically, while human review and LLM judges assess outputs requiring semantic interpretation. To investigate individual agent decisions, I developed a frozen-turn replay mechanism that reconstructs recorded gameplay situations. In one case, an Investigator fabricated an investigation result in all 20 replayed responses. Revising the representation of its investigation results eliminated the error in all 20 subsequent responses to that recorded situation.

**Evaluating improvements.** Comparative evaluations use controlled inputs, repeated sampling and consistent experimental conditions. During an earlier memory experiment, rerunning an unchanged baseline across the same 20 starting role assignments produced seven Town victories instead of the previous twelve. Twenty games are too few to distinguish that difference from chance, but it motivated evaluating baseline and candidate implementations within the same time window. For gameplay-level comparisons, decision-level metrics such as voting accuracy and successful protective actions complement faction win rates.

**Validating measurements.** Evaluators themselves require validation against reference examples. During memory deduplication, further review overturned 80 of 373 discard decisions unanimously agreed upon by three models. The validity of proxy metrics was also examined by assessing the relationship between individual performance measures and overall faction performance.

[Evaluation framework and experimental design](5_evaluation/evaluation.md)

## 03 — Running a live game for humans and agents

*Human-in-the-loop · Checkpointing · Client–server synchronisation · Prompt caching · Inference reliability*

A player can take their own turns, hand a decision to an agent or reconnect to a game already in progress. Meanwhile, other players may be waiting for a vote to finish, and spectators may still be reading the previous exchange. The server owns the running game so it can coordinate those decisions independently of any one browser. The browser controls the pace of presentation, and the engine can use the time players spend reading to prepare the next turn.

### Integrating human players into a running game

Human players and AI agents participate in the same game, but their decisions become available at different times. The engine must accommodate these waits without blocking the server or holding up other games. Each game runs as a separate task in the FastAPI server. Blocking engine steps run on worker threads. Once the engine pauses for human input, the session keeps the outstanding questions in memory and waits asynchronously for the answers. A person taking time to vote therefore leaves the worker thread available for other work. In multiplayer, a deadline lets the seat’s agent take over so one unanswered turn cannot hold up the other players indefinitely.

By the time the last human answers, the AI players may already have voted. LangGraph saves the workflow’s position in PostgreSQL, but resuming a round can re-enter steps that generated those ballots. In the first two-human voting test, some AI seats voted again and changed their choices. I added a cache for completed AI decisions so the engine can reuse those ballots as it collects the new human answer.

![A voting round resumes with cached AI ballots and a freshly submitted human answer](1_game_design_orchestration/exhibits/human_resume.svg)

The games share a server process, so a restart interrupts every active session. The server can rebuild a session from its stored event history and resume the engine from its checkpoint. In a restart test during a solo turn, the returning player saw the same pending question, delegated it to the AI and continued playing. The ballot cache lives in memory, so an AI decision can still be generated again during crash recovery. [Human turns](1_game_design_orchestration/human_in_the_loop/human_in_the_loop.md) · [Restart recovery](7_running_in_production/restart_recovery/restart_recovery.md)

### Streaming a live game to different viewers

The server represents changes in the game as numbered events, such as a player speaking, voting or acting at night. These events are delivered to browsers through Server-Sent Events (SSE), while human decisions travel to the server over HTTP. The browser reconstructs its view of the game from these events, allowing the same stored event history to support live play, reconnection and replay.

Not every viewer is entitled to receive the same events. During the same night phase, a wolf can read the pack’s discussion and select a target while a spectator sees only that night actions are under way. The server filters events according to each viewer’s entitlement before sending them to the browser.
![During the same night a spectator sees the progress bar and a wolf has access to the pack room and target selection](8_frontend/exhibits/same_night_two_viewers.jpg)

A viewer’s access can change. When a finished game reveals the private exchanges, a spectator who has already seen event 50 may receive private event 32 for the first time. The browser checks whether it has seen that particular event before adding it to the history. This lets it place the newly visible exchange back in its original sequence and show what the wolves were discussing while everyone else waited. [Client synchronisation](8_frontend/event_stream_and_sync/event_stream_and_sync.md)

### Managing inference cost, latency and provider failures

Inference costs are managed through task-specific model selection and reasoning effort, prompt caching, compression of historical context and offline batch processing of post-game analysis.



To reduce player waiting time, independent decisions such as votes are generated in parallel, while the engine continues generating events as the browser presents earlier ones. This allows much of the inference latency to be absorbed by the time players spend following the game. Across seven hosted development games, inference-related waiting was estimated to account for only 3–5% of stage playing time, excluding time spent waiting for human decisions. Although individual model calls can take several seconds, players can follow most of the game without having to wait for the next event. [Inference cost and latency](6_cost_and_latency/cost_and_latency.md)



While these strategies can absorb much of the normal inference latency, prolonged provider stalls can still interrupt gameplay once the browser exhausts its queued events. In one hosted game, an AI player's turn took 301 seconds, of which 282 seconds were spent waiting on a model call within the memory retrieval component. The provider was slow to return rate-limit errors, while both the provider SDK and LangChain automatically retried failed requests. Although a rescue model was configured, these nested retries prevented control from returning to the game engine to initiate failover.

I introduced per-attempt timeouts, consolidated retries into a single layer and added a per-game circuit breaker. After repeated stalls, subsequent turns can bypass the primary model and use the rescue model without affecting other games. These timeouts bound individual attempts rather than the entire turn, which may involve multiple model calls and retries.
[Provider stalls and failover](7_running_in_production/stalled_model_call/stalled_model_call.md)

## Explore the engineering

### Game design and orchestration

How do ten independently called AI agents play one coherent game? Follow a day and a night, from designing evidence worth debating to deciding who speaks next, coordinating simultaneous actions and keeping every decision within the rules. The chapter also explores how human players join the same workflow without disrupting the game's progress.

*Multi-agent orchestration · LangGraph · Structured outputs · Human-in-the-loop*

[Explore game design and orchestration](1_game_design_orchestration/game_design_orchestration.md)

### Information boundaries

The engine holds every secret, but a model cannot unsee its input. Explore how each agent receives only the information its role permits, where those boundaries are enforced, and how automated tests and post-game audits uncover mistakes that might otherwise go unnoticed.

*Context isolation · Least privilege · Information-leak testing*

[Explore information boundaries](2_information_boundaries/information_boundaries.md)

### Context engineering

Giving an agent the right information does not mean it will draw the right conclusions. Follow how a turn's context is constructed, how earlier discussion is preserved without turning claims into facts, how prompts guide strategic reasoning, and which deductions are better worked out in code.

*Context engineering · Prompt engineering · Context compression · Rule-based reasoning*

[Explore context engineering](3_context_engineering/context_engineering.md)

### Experience-based agent memory

What should an agent remember from a game, and when should it use that experience again? Follow a lesson from a completed game into a future decision, exploring how strategic knowledge is extracted, synthesised, retrieved and curated, and how experiments assess whether remembering actually helps.

*Retrieval-augmented generation (RAG) · Agent memory · Semantic search · Memory consolidation · Memory curation*

[Explore agent memory](4_memory/memory.md)

### Evaluation

A winning agent is not necessarily a good decision-maker, and a high evaluation score does not necessarily mean the evaluator is right. Explore how individual failures become reproducible experiments, how code checks and LLM judges are validated, and how fair comparisons distinguish improvements from variation between runs.

*LLM evaluation · LLM-as-a-judge · Regression testing · Ground-truth labels · Experimental design*

[Explore evaluation](5_evaluation/evaluation.md)

### Cost and latency

Which model calls drive the bill, and which ones actually make a player wait? Explore how token consumption, model choice, reasoning effort, prompt caching and offline batching affect the cost of a complete game, the quality of agent decisions and the experience of watching them unfold.

*Cost optimisation · Latency measurement · Model selection · Prompt caching · Batch inference*

[Explore cost and latency](6_cost_and_latency/cost_and_latency.md)

### Running in production

A game that runs successfully in an experiment faces different challenges when real people start playing. Explore how sessions survive disconnections and server restarts, how the system handles unreliable model providers, how failures are investigated through traces, and how player-supplied credentials and messages are handled securely.

*Crash recovery · Circuit breakers · LLM observability · Prompt-injection testing · Secrets management*

[Explore production engineering](7_running_in_production/running_in_production.md)

### Client–server architecture

Two people can watch the same game while being entitled to different information. Follow an event from the engine to the browser, exploring how live updates, reconnection and replay share one event history, how viewer access is enforced, and how the React stage was made less expensive to render on mobile devices.

*Server-Sent Events · Event-driven architecture · Authorization · Web performance*

[Explore client-server architecture](8_frontend/frontend.md)
