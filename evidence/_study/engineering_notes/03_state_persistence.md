# U3. State persistence: the concepts, and a review of my system

**Reading time:** 2 to 3 hours for a first read of the core path (estimate); the summary in Part 6, 5 minutes · **Builds on:** U0, U2 · **Feeds write-up chapters:** 7 and 8

**The question these notes answer:** the process dies in the middle of a task. What must already
have been saved, and what can be rebuilt from it?

**First answer, before reading on:** two or three sentences, with an example that is not from this
project.

U2 ended on a fact it could not use: everything a game holds in one process's memory is gone when
that process stops. This note is about what is kept outside it.

## What these notes cover

1. What a crash takes, and the two things that can be saved against it: the current state, or the
   list of what happened.
2. When a save happens, and why the moment decides how much work is lost.
3. How work starts again, and what it means that some of it is done twice.
4. Which record is believed when two of them disagree.
5. A review of what my Werewolf server saves, when, and what a restart really does, with the gaps.

**Core and detail.** The core is four things: what a crash takes and what a save survives, how
often to save, which record is trusted, and what is done twice after recovery. Sections and
paragraphs marked **Detail** go further into how it is built and can wait for a second read.

**Covered in other notes:** which store is the record of which fact (U0), the saver's lock as a
concurrency limit (U2), making a repeated action harmless (U4), a game waiting for a person (U5),
catching a viewer up after a reconnect (U6), and traces (U8).

---

# Part 1 — What survives a crash

A long task holds its progress in memory while it runs. This part is about getting that progress
somewhere safer, and about the price of each way of doing it. It answers five questions:

1. **What does a crash take?** (memory, and durable storage)
2. **What is saved: the state, or what happened?** (a snapshot, an event log)
3. **When is it saved?** (save points, and the window of loss)
4. **How does the work start again?** (resume, replay, and redone work)
5. **Which record is believed?** (one authority for each fact)

The example is a background job that processes 100 files, one at a time. The input files and
job configuration are already saved on disk. A web page shows how many files have finished.
The question is how to preserve the job's progress when its process stops.

## 1.1 What does a crash take?

**In-memory state** is data held by a running process: variables, objects, queues and caches.
It disappears when that process stops. **Persistent state** is data saved outside the process
so that a new process can read it after a restart.

For the file-processing job, an in-memory variable might say:

```python
completed_files = 40
```

If this is the only record of progress, a new process does not know that 40 files finished.
The input files still exist, but that does not tell it how far the previous process got.
If a database contains a successfully saved progress record, the new process can load that
record instead of starting with no progress information.

**Persistence** is the act of saving that state. **Durability** is the guarantee that a
successful save survives a specified failure. This note focuses on a process stopping: a
database or file can survive that without necessarily surviving loss of the machine or disk.
Starting a write is not the same as completing a durable save.

**Detail (U4).** A third property sits beside these two. **Atomicity** means a save happens completely or not at
all: a crash halfway through leaves the old record, never half of the new one. A database gives
this inside one transaction. It covers one save to one place; two saves to two places that
cannot share a transaction are the subject of U4. The rest of this note assumes each single
save is atomic.

Not every variable needs saving. Each piece of state needs one of three decisions:

| Decision | In the file-processing job |
|---|---|
| Save it | Which files finished, and where their saved results are |
| Rebuild it from saved data | The progress percentage, calculated from finished files and the total |
| Accept losing it | The browser connection; the browser can reconnect |

Recovery requires enough saved information to continue correctly. A count alone may be enough
if files are always processed in a fixed order; if they can finish out of order, save their IDs.
Any result needed later must also survive. Saving "40 finished" while losing their output files
would leave a misleading progress record.

## 1.2 What is saved: the state, or what happened?

There are two forms a saved record can take, and they are alternatives for the same purpose:
having enough outside the process to recover. One saves the state itself. The other saves the
changes, and the state is worked out from them. A system can use either, or both.

**A snapshot** is a saved copy of state at a particular point. For this job, a simplified
snapshot might be:

```json
{"job_id": "job-7", "completed_files": 40, "total_files": 100}
```

Loading it gives the saved progress directly. It does not, by itself, say when each file finished
or whether any file failed before succeeding. A real recovery snapshot must include or refer to
all required state, including the input order and saved results.

**An event log** saves a sequence of facts as they happen. For the same job:

```text
1   JobStarted(total_files=100)
2   FileCompleted(file_id=1, output="results/1")
3   FileCompleted(file_id=2, output="results/2")
...
41  FileCompleted(file_id=40, output="results/40")
```

These are structured records the program can read, not just free-form debugging messages.
**Append-only** means new facts are added rather than overwriting earlier entries. Retention or
archiving is a separate decision; append-only does not require keeping every event forever.

The snapshot says **40 files are complete**. The log records **which completion events led to
that state**. It only preserves facts actually recorded: these entries do not explain failures
or processing times because those details are absent.

| | Snapshot | Event log |
|---|---|---|
| Records | State at a save point | A sequence of recorded facts |
| To recover progress | Load the saved state | Apply the recorded events |
| History | Only history included in the state or retained older snapshots | The events retained, with the fields recorded |
| Cost | Writing and storing the saved state | Storing events and processing them during recovery |

### Check

The latest snapshot says 40 files finished. The log contains the completion events shown above.
Which can identify the completed files? Which can tell how long each file took?

<details>
<summary>Answer</summary>

The log explicitly identifies them. The snapshot's count identifies them only with the extra
assumption that files always finish in the known input order. Neither record contains durations
or timestamps, so neither establishes how long each file took.
</details>

### Replay and projections

**Replay** means reading saved events and applying them to rebuild state. Starting with zero
completed files, each distinct `FileCompleted` event adds that file to the completed set.
After the first 40 completion events, the set contains files 1 to 40.

That derived state is a **projection** of the log. One projection could be the progress count;
another could be a list of completed files and their output locations. Applying events one by
one to the state built so far is also called **folding** the events.

Replaying `FileCompleted` does not process the file again. It reads the fact that processing
finished. This distinction matters: rebuilding state and repeating the work that produced it
are different operations.

### Event sourcing and event order

**Event sourcing** means the event log is the authoritative record for a particular state, and
that state is derived from the events. If the job's progress is event-sourced, its saved events
determine which files are complete. A cached progress count can be rebuilt from them.

Event sourcing is not a third form of record beside the snapshot and the log. It is one of two
ways to arrange them, and the difference is which record is trusted:

| Arrangement | Trusted record | The other record |
|---|---|---|
| Event-sourced | The event log | Stored state is a projection: it can be deleted and rebuilt |
| State-stored | The stored state: a snapshot, or a database row updated in place | A log, if one is kept, is an audit trail and is not used to recover |

State-stored is the ordinary arrangement of most applications with a database. The test between
the two is what happens when the records disagree: in an event-sourced system the log wins and
the state is rebuilt; in a state-stored system the state wins.

So writing an audit log beside an independently maintained progress row is not event sourcing.
Recovery trusts the row, and the events may not contain enough to rebuild it.

#### Detail: event order, and two writers

The numbers on the left are **sequence numbers**: each event's position in this job's log.
Event number 41 is not file number 41; it is the 41st event recorded.

Order matters because folding gives a different result in a different order. `JobPaused` then
`JobResumed` leaves the job running. The same two events the other way round leave it paused.
So the log must record one definite order, and the sequence number is that record.

The hard case is two processes writing to the same log at once. Each reads that the last event
is number 41, and each tries to write number 42. If both succeed, there are two events 42 and no
definite order. There are two ways to prevent it:

- **A single writer.** Only one process ever writes to this log, so the question never arises.
- **A conditional append.** The database accepts "write event 42" only if no event 42 exists,
  through a unique key on (job, number). One writer succeeds; the other is refused, reads the
  log again and tries with 43.

Timestamps do not replace sequence numbers. Two events can carry the same timestamp, and two
machines' clocks can disagree, so time alone does not give one definite order.

The numbers are per log. Job 7's event 42 and job 8's event 42 are unrelated, and nothing here
says which of the two happened first.

### Check

A job's log includes `FileCompleted(file_id=12, output="results/12")`. During replay, should the
worker process file 12 again? What if the saved output file has disappeared?

<details>
<summary>Answer</summary>

Replay marks file 12 complete and restores its output reference. It does not rerun processing.
If the output is missing, the progress record alone cannot restore it. The system needs a
separate repair or retry decision. Recording completion should follow saving the required result.
</details>

## 1.3 When is it saved?

Whatever form the record takes, there is always some work done after the last save, and a
crash takes it. Suppose the worker has finished 43 files and its last saved snapshot says 40.
A crash now loses the progress for files 41 to 43.

The **window of loss** is the work done since the last save that succeeded. Its size is set by
when saves happen, and that is a trade: saving more often loses less in a crash and costs a
write more often.

| When to save | A crash loses | Cost |
|---|---|---|
| After each file | At most the file in progress | A database write for every file |
| On an interval, such as every thirty seconds | Up to about one interval of work | Low |
| Only when the job completes | Everything | None |

Two conditions decide whether the window is really the size the table says:

- **The work waits for the save.** If the save runs in the background while the next file
  starts, the work can get several files ahead of what is saved. "Save after each file" gives a
  one-file window only when the next file starts after the save has finished.
- **The save succeeds.** The window is measured from the last save that succeeded, not the last
  one that was attempted. A database that refuses writes makes the window grow whatever the
  schedule says.

An event log follows the same trade. If each `FileCompleted` event is saved before the
completion is reported anywhere, nothing that has been reported can be lost. A progress count
held in memory can lag behind or be lost, because it can be rebuilt from the saved events.

One case is left for U4: a crash after a write is sent and before its confirmation arrives. The
caller cannot tell whether the write landed.

### Check

A service starts a snapshot write every thirty seconds, but the database has rejected writes for
two minutes. Can it promise at most thirty seconds of lost progress?

<details>
<summary>Answer</summary>

No. The boundary is the last successful durable save, not the last timer tick. The service must
stop accepting progress, retain it in another durable record, or accept and expose a larger loss
window. The timer alone establishes no such guarantee.
</details>

## 1.4 How does the work start again?

Recovery has two steps: get the state back, then carry on with the unfinished work. There are
three standard patterns for the first step, and what separates them is which record is trusted.

| Pattern | Trusted record | How the state comes back | Where it is seen |
|---|---|---|---|
| **Checkpointing** | The saved state | Load it | Most applications with a database; a graph library's checkpointer; a game's save file |
| **Event sourcing** | The event log | Apply every event, from the first | Ledgers, order systems |
| **Event sourcing with snapshots** | The event log | Load a saved projection, then apply the events after it | The same systems once their logs grow long; a database's own crash recovery |
| **Durable execution** | The recorded history of what the code did | Run the code again, reusing each saved result | Workflow engines such as Temporal |

**Checkpointing.** The state is saved at chosen points and loaded to resume. Section 1.2 called
this arrangement state-stored. The checkpoint must hold everything needed to continue. A count of
40 is enough only if files run in a fixed order and their outputs are kept.

**Event sourcing.** The log is the trusted record, and recovery folds its events from the first
one. Recorded completions come back without any file being processed again. The log must hold
every change the state depends on.

**Event sourcing with snapshots.** This is the same pattern with a shortcut, not a fourth one.
Replaying a long log from event 1 is slow, so the system saves the derived state now and then,
with the log position it includes. A snapshot through event 41 holds 40 completed files. If the
log ends at event 44, load it and apply 42, 43 and 44.

The snapshot here is a saved projection of the log. It holds nothing the log lacks, so losing it
costs time and no data. The one rule is that the state and its position match: apply an event
the snapshot already includes and a change counts twice; start one event late and a change is
lost.

**Durable execution.** A workflow engine saves the result of each finished step, then recovers by
running the code again and reusing those results. U5 covers it.

A saved state and a log that hold different things, neither built from the other, is a mix of
these patterns and not one of them. Section 1.5 takes it up.

Whichever pattern is used, work whose result was not saved is done again. That is harmless for a
pure calculation. A repeated model call costs money and can return a different answer.

### Check

A snapshot is labelled "through event 41", but its contents include only events through 40.
What goes wrong when recovery starts replay at event 42?

<details>
<summary>Answer</summary>

Event 41 is omitted. The snapshot claims to contain a change it never saved. Save the state and
its matching stream position together from a consistent view. A newer label cannot make an
older state correct.
</details>

## 1.5 Which record is believed?

**Authority** means which record determines the accepted value of a fact. In the event-sourced
job, the progress page may show 40 while the log records 43 completed files. The page is a stale
projection: apply the missing events to catch it up. An older snapshot is also expected, not a
competing truth.

A different design can keep a workflow checkpoint and a separate log of outgoing messages.
The checkpoint holds internal execution state; the message log records output. Neither
necessarily contains enough information to reconstruct the other. This is my project's shape.

Such a system is still event-sourced in part. The output log is the trusted record for what it
covers: the view shown to an audience is rebuilt from it alone. The workflow's internal state is
not event-sourced; it is checkpointed. Authority is settled per fact, not once for the system.

| Design | Authority | Recovery rule |
|---|---|---|
| Event sourcing, optionally with snapshots | Event stream for the state it represents | Rebuild from events, optionally starting at a snapshot's position |
| Workflow checkpoint plus output log | Checkpoint for execution; log for recorded output | Restore each from its own record; define how overlapping facts agree |

For example, a job could report "43 files complete" while its independent checkpoint still says
40. Restoring that checkpoint may repeat three files. If the repeated work produces different
results, suppressing duplicate progress messages will not make the results agree. The system
must preserve and reuse the committed results, coordinate persistence and publication, or
reconcile the conflict.

The useful question is: is this snapshot a saved projection of the log, or a record of different
state? That determines whether "load it and replay the tail" is valid.

## 1.6 One job, one crash, start to finish

This section runs sections 1.2 to 1.5 through one crash. The thing to watch is the line the
crash draws: work whose completion was saved is read back, and work whose completion was not
saved has to be done again or checked.

Here the job uses an authoritative event log. It processes files in order, saves each result
before committing its completion event, and updates the progress page from committed events.

```text
Save event 1: JobStarted(total_files=100).
Process and save results for files 1 to 40.
Save their FileCompleted events, numbered 2 to 41.
Save snapshot: job-7, through event 41, completed_files=40.

Process file 41 and save its output.
Save event 42: FileCompleted(file_id=41, output="results/41").
The progress page applies event 42 and shows 41 complete.
Start a new snapshot write. The process dies before it completes.

Surviving records: valid snapshot through 41; log through 42; saved outputs.
Lost: in-memory progress and connections.

Restart: load the valid snapshot, which says 40 files complete.
Read and apply event 42. Recovered progress: 41 complete.
Continue processing at file 42. Do not process file 41 again.
```

Recovery ignores the incomplete new snapshot. Without the older snapshot, replaying events 1
to 42 would recover the same progress with more work. If the crash happened before event 42
committed, the log alone would not establish completion of file 41, even if its output existed.
The recovery policy would need to verify and adopt that output or repeat the work safely.

The key distinction is between **replaying a saved completion** and **repeating processing whose
completion was not saved**. Section 3.6 applies that distinction to model calls in my system.

---

# Part 2 — The choices

This part restates Part 1 as tables, with my system placed in each. On a first read it can be
skimmed for the last column.

The decisions below are not alternatives to each other. The choices are inside each one. Within a
table, a system can use more than one row, in different places; the last column says where mine
uses each.

**Which record carries the state?**

| Design | What it buys | What it costs | Fits when | In my system |
|---|---|---|---|---|
| Current-state snapshot alone | Direct loading | Earlier changes unavailable unless separately retained | Current state is sufficient | Checkpoints provide engine recovery state; earlier checkpoints are also kept |
| Authoritative event log, replayed from the beginning | Rebuildable state and recorded history | Replay cost; event ordering and version compatibility | History and alternative views justify the extra design work | What viewers see: the server's view of a game, the browser's state and a finished game's replay are rebuilt from the events. Not the engine. |
| Authoritative log plus snapshots at known positions | History with shorter recovery | Consistent state/position pairs; snapshot storage | Streams are long enough to make full replay costly | Not the engine recovery design |
| Workflow checkpoint plus a separate output log | Internal execution state and a record of output | A recovery contract for overlapping facts | The output log omits internal workflow state | Checkpoints resume the engine; events rebuild the server's view |

Retention is a separate choice in each design. Keeping the full log preserves recorded history;
compacting or deleting an old prefix can reduce storage but limits later replay and audit uses.

**When does a save happen?**

| Design | What it buys | What it costs | Fits when | In my system |
|---|---|---|---|---|
| After each step, and wait for it | Confirmed saves survive the assumed process crash | One write's delay on every step | Losing a step is expensive | Events: written and waited for after every chunk of engine output |
| After each step, in the background | Overlaps writing with work | Uncommitted progress may be lost; writes still consume capacity | Redoing a step is cheap | Checkpoints: the library's default mode, which I never changed |
| On a timer | Fewer writes | Loss since the last successful save, including delays and failures | The data is a tally, not a commitment | Usage counts: at most every 30 seconds |
| Only at the end | Nothing during the run | Everything in progress is lost | The task is short, or the data is optional | The prompt capture for the leak audit |

**How does work start again?**

| Design | What it buys | What it costs | Fits when | In my system |
|---|---|---|---|---|
| Resume from the snapshot | Direct loading of saved workflow state | Unsaved work may need repeating | Steps can be repeated | The engine, after a restart and after every human answer |
| Replay the log to rebuild state | Reuses recorded facts without making decisions again | The log must hold everything the task needs | State is fully derivable from events | The server's view of a game (what was sent, the send-once guards). Not the engine. |
| Load snapshot at N, replay after N | Avoids replaying the whole history | Snapshot must match its stream position | Long event streams | Not used for engine recovery |
| Re-run code against recorded results | Reuses outcomes recorded in workflow history | Compatible deterministic workflow code; unresolved calls still need handling | Long workflows where a repeated call is costly | Not used |

**What is done about work that runs twice?**

| Design | What it buys | What it costs | Fits when | In my system |
|---|---|---|---|---|
| Accept the repeat | Nothing to build | The repeat's cost, and a possibly different answer | Repeats are rare and cheap | A sequential turn in flight at a crash: the model is called again |
| Cache the first result | The repeat is free and identical | The cache has to survive whatever caused the repeat | Results are costly or non-deterministic | AI turns in parallel steps are cached, in memory. It covers a human pause. It does not cover a restart. |
| Refuse to send the same thing twice | No doubled output | The first output and the new state can differ | Output must not repeat | The translator's send-once guards, rebuilt from the log on restart |
| Persist the choice before showing it, then reuse it | Avoids showing an unrecoverable choice | Coordinated save and publication; delivery retries remain | The output is a commitment | Not used |

The requirements decide which rows fit: recovery time, required history, tolerated loss and the
cost of repeated work. A design that cannot preserve a promised fact is unsuitable for that promise.

---

# Part 3 — My Werewolf system

## 3.1 The picture I had wrong

Until I checked the code on 2026-11-11, I held this picture: the checkpoint is only used to build
events, and after a restart a game is rebuilt from the event log, since the database holds it
anyway. A draft of the write-up said "recovery replays the event log".

That is not what the server does. The engine restarts from the checkpoint. The event log is used
too, but only to rebuild the server's own view of the game. The log is never fed into the engine.
The rest of this part is why, and what follows from it.

## 3.2 What a crash takes

Everything below lives only in the server process's memory.

| Lost on a restart | What the restart does about it |
|---|---|
| The futures a game waits on for human answers, and the list of open questions | Rebuilt: the open questions are read from the checkpoint and asked again |
| An answer a human had submitted that had not yet been saved | Lost. The seat is asked again. |
| Each viewer's queue | Gone. The browser reconnects and is caught up from the log (U6). |
| The cache of AI turns | Empty. Section 3.6 is about what that costs. |
| The breaker's stall count (U1) | Starts from zero. The game tries its main model first again. |
| The clocks on human seats | Started again with a full time limit |
| The progress bar's state | New. No bar shows until the engine's next output. |
| A player's own API key | Never stored, on purpose. The game waits until a seat holder supplies it again. |
| Usage counts since the last save | Up to 30 seconds of them |
| The prompt capture so far | Lost, and the capture is marked partial |
| Waiting rooms that had not started | Gone, by an earlier ruling |

A planned shutdown is no gentler than a crash. It cancels each game's task and its clocks and
writes nothing extra. So the save points in 3.4 are all there is.

## 3.3 What is saved

A game writes to three records in Postgres, and each has one job.

| Record | Kind | What it holds | Believed for |
|---|---|---|---|
| Checkpoints | A snapshot after each engine step, kept as a chain | The engine's whole state: rule counters, who acts next, the input of a paused human turn, open questions | Running the game |
| The events table | An append-only log, keyed by game and event number | Every event, each marked with who may see it | What each audience was sent; the replay of a finished game |
| The game's row | One row, updated in place | Identity, status, seats, model, usage, completion details | Whether the game exists and what state it is in |

There is no separate replay archive. A finished game's replay is its rows in the events table.

**Why the engine resumes from the checkpoint and not from the log.** The log holds everything
that can be shown. The checkpoint holds everything the engine needs, and some of that is never
shown: how many uses a role has left, a streak counter, the exact input of the turn a human is in
the middle of, and where the engine is in its run. The log cannot restart the engine because that
state is not in it. My engine does not implement reconstruction from a complete domain-event
stream or re-execution against a recorded workflow history. Those are different designs, not
alternative ways to read my existing events table.

**What is event-sourced.** Everything on the viewer's side. Three states are rebuilt from the
events table and nothing else: the server's view of a game after a restart, the state a browser
holds (it folds the log from event 1 on a page load, and the missed events on a reconnect), and
a finished game's replay. So the accurate description is that what viewers see is event-sourced
and the engine is checkpointed. Neither "the game is event-sourced" nor "nothing here is" is
right.

**Where the server reads a checkpoint.** In three places only: restart recovery, the preview of a
paused human turn, and the prompt capture after a game ends. Events are never built from a
checkpoint. They come from the engine's live output, through the translator.

The lesson store is a fourth thing in Postgres, and games mostly read it. One exception: a game
with memory on updates counters in it during a turn. Section 3.8 returns to that.

## 3.4 When it is saved

The two main records are saved on different schedules.

**Events: after every chunk, and waited for.** Each time the engine puts out a chunk, the game's
task translates it into events and writes them to the table before reading the next chunk. The
write ignores an event number it already has, so a repeat does no harm. If the write fails, the
unsaved events stay queued and the whole tail is tried again after the next chunk.

**Checkpoints: after every step, in the background.** The graph library starts the save and moves
on to the next step without waiting. This is its default mode, called "async", and my code never
sets another. Two finer points, both read in the library's source:

- The library also saves each task's result on its own as that task finishes, again in the
  background. My seed note said "the checkpoint is written only when a whole step finishes", which
  left this out. It matters in 3.6.
- The day phase and the wolf pack's phase are graphs inside the main graph. They save their own
  checkpoints, one for each inner step, through the same saver.

**Everything else.** Usage counts are saved at most every 30 seconds and at the end. The game's
status changes when it finishes or fails. The prompt capture is saved once, after the game ends.

**The one-step lead.** Put the two schedules together: an event is written and waited for, while
the checkpoint for the same step is still on its way. A crash in that gap leaves the events table
one step ahead of the checkpoint. That was recorded as a known behaviour when the server was
built, and the library code that causes it is unchanged.

**Saved before sent (since 2026-11-25, built and tested, not deployed).** Within one chunk the
order is: translate, write the events to the table and wait, add them to the in-memory log, then
send them to the viewers' queues. So every event a viewer has seen is already in the table. A
failed write does not hold the events back: they are added and sent, and written again with the
next chunk. Until 2026-11-25 the order was send, then write, and a crash between the two would
have left a viewer having seen an event that was not in the table (gap 7 in section 3.8).

## 3.5 Starting again

At start-up the server opens the database and the graph, then looks for games to bring back.

1. **Which games.** Every game whose row says "running". A finished or failed game is not
   touched. If bringing one game back raises an error, that game is marked failed with the reason
   "recovery failed on restart", and the rest carry on.
2. **The server's view, from the log.** The game's events are loaded and replayed into a fresh
   translator. That restores the event counter, who has which role, and the send-once guards.
   This recovery replay rebuilds the server's memory, not the engine's.
3. **The engine, from the checkpoint.** The server reads the game's latest checkpoint.
   - If nothing is left to run, the game had in fact finished and only its row was out of date.
     The row is closed.
   - Otherwise every open question in the checkpoint is asked again, and the engine is started
     from that point.
4. **A game on a player's own key** is rebuilt but not started. It waits for a seat holder to
   send the key again, since the key was never stored.

A viewer who reconnects is replayed the log from the last event their browser received, with each
event filtered for what that viewer may see, and then gets live events. A solo game whose player
has not reconnected reads one chunk and waits (the backpressure of U2's section 3.4).

**How this is tested.** The recovery logic has tests, and they pass. They run against a stand-in
for the graph and the database, as the test file's own header says. The real path, a server
killed and restarted against real Postgres, was checked by hand in August and is recorded in one
line as "restart smoke passed". No automated test kills and restarts a real game.

## 3.6 The work that is done twice

Resuming from a checkpoint re-runs the step that was in flight. In my engine that happens in two
situations, and they differ in one important way.

**After a human answers.** The engine pauses a step to ask a person. When the answer comes, the
library runs the paused step again from the top. If that step holds several seats acting side by
side, such as a vote, the AI seats that had already finished are run again too. That would be a
second model call for each, and possibly a different answer.

The fix is a cache on those AI turns. A repeated turn with the same input is answered from the
cache, with no model call and the same result. Human turns are never cached: a cached human answer
would be played back instead of asking the person.

**After a restart.** The same re-run happens, but the cache was in the process's memory and is now
empty. So the AI seats of the step in flight call the model again, are billed again, and may
answer differently. The cache covers a pause. It does not cover a restart.

What exactly is redone depends on where the step sits. I measured this with a small stand-in
graph using an in-memory saver and the blocking stream, not Postgres and the async stream.
Appendix B records those limits; this is not a real-process restart measurement.

| The crash lands in | Run again | Not run again |
|---|---|---|
| A parallel step in the main graph (the solo night roles) | Only the tasks that had not finished | Finished tasks: their saved results are reused |
| A parallel step inside the day or pack phase (a vote, a round) | Every task of that step, finished or not | All earlier steps of the phase |
| A one-at-a-time step inside the day phase (a discussion turn) | That turn | All earlier turns |

**What stops a repeated turn being shown twice.** The translator keeps send-once guards, and a
restart rebuilds them from the log. A discussion line with a day and number it has already sent
is dropped. Wolf chat, memory events and private reads are guarded the same way. Votes need no
guard: ballots are held back until the whole vote is collected, so a re-run ballot is simply the
one that counts. That covers a crash before the vote is collected. A crash just after the ballots
are published, and before the voting step's checkpoint is saved, would run the vote again and
publish a second set of ballots. The result would follow the second set, which the engine also
holds, since the translator checks its tally against the engine's. Read in the code; whether the
library leaves that window open is not verified.

**What that leaves.** This is the separate-checkpoint/output-log risk described in 1.5. Suppose a discussion turn's
line was written to the events table, and the process died before the checkpoint for that step
landed. After the restart the turn runs again and the model may write a different line. The guard
drops the new line, so viewers keep the old one. The engine's state holds the new one, and the
next speakers are prompted with it. The log and the engine then disagree about what that player
said. I read this in the code. It has not been reproduced, and no test covers it.

### Check

A game is in the middle of a day vote: seven AI seats have voted and three are still calling the
model. The server process is killed and restarted. How many model calls are made for this vote
after the restart, and why is the answer different from a pause for a human voter?

<details>
<summary>Answer</summary>

The stand-in experiment predicts ten, assuming all ten seats are AI and the vote step was not
durably completed. This has not been verified with a real Postgres restart. In that experiment,
every seat of the inner step runs again, and
the cache that would have answered the seven finished seats was in memory and is gone. After a
human pause in the same process the cache is still there, so the seven are answered from it and
only the unfinished work is done. No ballot was shown before the crash, because ballots are held
until the vote is collected, so the re-run does not contradict anything a viewer saw.
</details>

## 3.7 Detail: the saver

The saver is the library object that writes checkpoints and reads them back. Two facts about it
bear on recovery.

**Every game's checkpoints go through one saver, one at a time.** One saver object serves every
game. It has a pool of 4 database connections, but a lock inside it lets one checkpoint operation
run at a time, so the pool does not give four at once. With many games running, saves queue
behind each other, which can lengthen the time a finished step waits to be saved (the window in
3.4). The fix is a saver per game, all sharing the one pool. U2 section 3.7 (gap 1.2) has it in
full; it was built on 2026-11-18 (`2c41646b`) and deployed the next day, so each game now has its own saver on the shared pool and this paragraph describes the earlier design. Appendix B has the detail of which operations
hold the lock.

**A checkpoint is only useful if it can be read back.** State is saved as data and rebuilt into
the engine's classes when loaded. The saver rebuilds only the classes on its allow-list. A class
missing from the list loads as plain data with a warning, and the engine then receives the wrong
type. A test checks the list against the engine's state types. It covers Pydantic models and
enums and not dataclasses, and two state classes are dataclasses (improvements.md row 19).

## 3.8 Gaps

**What a restart keeps.** Four things hold after a restart:

- A running game continues from its last saved step.
- A finished game's replay is complete.
- Open questions to human players are asked again.
- No viewer is shown the same discussion line, wolf-chat line, memory event or private read
  twice. Ballots are a separate case (section 3.6).

**What a restart does not keep.** Each row is one thing that is not promised, what has to happen
for it to fail, and what it costs when it does.

| Not promised | Fails when | Cost when it fails | Gap |
|---|---|---|---|
| No model call is repeated | Any restart while a game is in the middle of a step | The AI seats of that one step are called and billed again | 3 |
| The token counts are exact | Any crash | Up to 30 seconds of counts are missing, so the cost shown is slightly low | 6 |
| A submitted human answer is kept | A crash after the answer arrives and before its step is saved | The seat is asked again | 6 |
| The engine and the record agree on every line | A crash after an event is saved and before that step's checkpoint is saved | One line differs between what viewers saw and what later speakers are prompted with, for the rest of that game | 2 |
| Every event a viewer saw is in the record | Until 2026-11-25: a crash after a chunk is sent and before it is saved. Since then the write comes first, and the case is left only when a write fails and the server stops before the retry | A page left open shows one chunk the record does not hold, until it is refreshed | 7 |
| The lesson counters are exact | A restart in the middle of a turn, in a game with memory on | A counter may be one too high | 5 |

The first three happen at any badly timed restart and cost little. The next three need a crash
inside a window of one step or one chunk. None of the six has been reproduced, and the four
things that hold are tested against stand-ins only (gap 1).

**Detail.** The numbered gaps below are the reasoning behind each row. The list and the table
above are the part to keep.

The first five are also rows 9 to 13 of [improvements.md](improvements.md), the one list of
limitations across the notes.

**1. The real restart path has no automated test.** The logic is tested against stand-ins. A kill
and restart of a real game on real Postgres was last checked by hand in August.

**2. A restart can leave the log and the engine disagreeing about a line.** Section 3.6. Read in
the code, not reproduced. Three candidate changes to investigate; none is verified here as closing the whole crash window:

| Fix | Good | Bad |
|---|---|---|
| Wait for checkpoints and coordinate publication with their completion | Could ensure the choice is durable before viewers receive it | Waiting before the next step alone does not establish output ordering; verify that path and measure latency |
| On a re-run, reuse the line already in the log | Viewers and engine agree | The engine would read its own output back from the log, which crosses the authority line of 3.3 |
| Persist turn results and reuse them on restart | A recorded result can prevent another model call and a changed line | Requires stable keys and saving the result before publication; cache misses and failed writes still need handling |

**3. The turn cache does not survive a restart.** AI seats of the step in flight are billed again.
The third row could avoid repeated calls whose results were successfully recorded.

**4. Nothing is ever deleted.** No code removes a finished game's checkpoints or events. The
design notes say retention was left out on purpose and never built. Nobody has measured how large
one game's saved state is. The one figure on record is an estimate of a few megabytes per game,
with growth faster than the number of steps.

**5. A re-run turn may count twice in the lesson store.** A game with memory on bumps counters in
the lesson store during a turn. A turn that runs twice would bump them twice. This is my reading
of the code and I did not trace the conditions under which those writes happen.

**6. Smaller losses that are accepted:** up to 30 seconds of usage counts, a human's answer that
had not been saved, and the prompt capture of a game that was restarted.

**7. A viewer can see an event that is then lost.** Section 3.4: events are sent before they are
saved. After a restart the step runs again and makes the event again under the same number,
perhaps with different content. The send-once guards cannot drop it, because the log they are
rebuilt from never held the first one. A page that stayed open keeps the first version until it
is refreshed. Read in the code, not reproduced. The fix is to swap the order: write, then send.
Viewers would then wait one database write per chunk, and a failed write would need a rule:
hold the events back, or send them anyway. Row 18 of improvements.md.

*Closed on 2026-11-25 (built and tested, not deployed).* The order is now write, then add to the
in-memory log, then send. The rule for a failed write is "send anyway, and write again with the
next chunk", so the gap can reopen only while the database is refusing writes. The deployed
server still runs the old order until the next deploy.

---

# Part 4 — What would change at a larger scale?

**Games on workers.** U2's Part 4 said games can only be spread over several processes once their
progress is in a durable record. It already is, which is the good news of this note. What is not
ready is everything in 3.2 that lives in memory, and the turn cache above all: a game moved to
another worker would meet an empty cache exactly as after a restart.

**Waiting for saves.** With one process, a lost step costs a few repeated model calls. With many
workers and games moving between them, restarts of one kind or another become routine, and the
disagreement of gap 2 becomes routine with them. The first change I would investigate is coordinating output publication with durable checkpoint
completion, testing crash positions on both sides of the writes and measuring the latency cost.

**Retention.** Storage accumulates even at low volume. Finished-game checkpoints are candidates
for deletion because viewer replay uses events, but deletion must follow completion of prompt
capture and any required debugging or recovery uses. Measure size and define a retention boundary
before removing either checkpoints or events.

---

# Part 5 — Worked problems

Each is answered from memory first; my answers are in Appendix A.

## Problem A: The same concepts in another system

A chat service rewrites one JSON conversation snapshot after each message. It shows the message
before the save completes. After crashes, users report missing messages; support also cannot
reconstruct earlier versions of edited messages. Each conversation can grow to 100,000 changes.

1. Choose records and an authority for message content and edits. What must succeed before a
   message is acknowledged as saved? Does this establish that another user saw it?
2. Design recovery using a snapshot through event 800 and a log through event 805. What must
   the snapshot's label mean, and which events are applied?
3. Two server processes edit the same conversation at once. Who assigns order, and why are
   timestamps alone insufficient? Which two projections could use the resulting log?
4. What does deleting events 1 to 800 buy and lose? What if support needs all previous edits?
5. An event says an AI reply was generated. Does replay call the model again? What must the
   event contain to reconstruct the reply?

## Problem B: My system, without Part 3 open

1. Which three records does a game write, and what is each one believed for?
2. After a restart, what is rebuilt from the event log and what from the checkpoint?
3. Why can the engine not be restarted from the event log?

## Problem C: A claim, checked against the code

"If the server restarts in the middle of a game, the game carries on exactly where it was and
nothing is lost."

Which parts of this does the code support, which does it contradict, and what has never been
tested?

## Problem D: The sharp question

What can an event log tell that a state snapshot cannot, and what does it cost? Answer with
one example from outside this project and one from mine.

---

# Part 6 — Summary

Four things to keep, each with my system's answer.

**1. A crash takes everything in memory; a save survives only the failure it was built for.**
Persistence is saving state outside the process. Durability is the promise that a finished save
survives a named failure. For each piece of state the choice is: save it, rebuild it from
something saved, or accept losing it.
*My system:* everything a game needs is in Postgres, which survives the server process dying.
What lives only in memory is either rebuilt, asked for again, or cheap to lose (section 3.2).

**2. How often to save is a trade between lost work and write cost.** A crash loses whatever
was done since the last save that succeeded. Saving after every step and waiting for it loses
the least and costs a write each time. Saving in the background or on a timer costs less and
lets the work get ahead of what is saved.
*My system:* events are written and waited for after every chunk of engine output. Checkpoints
are saved after every step, in the background. Usage counts are saved every 30 seconds.

**3. Each fact has one trusted record: the saved state, or the log of what happened.**
Checkpointing trusts the state and loads it. Event sourcing trusts the log and rebuilds the
state by replaying it. A system can use both, for different facts. Trouble starts when two
records hold the same fact and neither is built from the other.
*My system:* the engine is checkpointed, and what viewers see is event-sourced. The two
records overlap on what a player said, which is where they can disagree after a crash.

**4. Recovery repeats the work that was in flight.** Getting the state back is not the end.
Work whose result was saved is read back; work whose result was not saved runs again. That is
harmless for a calculation and not for a model call, which costs money and can answer
differently.
*My system:* after a restart the step in flight runs again and its AI seats are billed again.
Guards stop a repeated line from being shown twice. They do not make the second answer match
the first. The table at the top of section 3.8 lists what a restart does not promise.

### My system in one paragraph

A game writes three records: checkpoints (a snapshot of the engine's state after each step), the
events table (an append-only log of everything each audience was sent) and the game's row. What
viewers see is event-sourced; the engine is checkpointed. Events
are written and waited for after every chunk of engine output; checkpoints are saved in the
background, so the log can be one step ahead after a crash. On a restart the server rebuilds its
own view of each running game by replaying the log, and restarts the engine from the checkpoint,
asking open human questions again. Unsaved work can run again. Within one process a cache can
reuse completed AI turns in cached parallel steps; after a restart the cache is empty, so those
turns can be billed again and
may differ, and a send-once guard keeps viewers from seeing a line twice while the engine may hold
a different one. The recovery logic is tested against stand-ins; a real kill and restart was last
checked by hand. No checkpoint or event retention is implemented.

U4 takes up the remaining question: how to handle a repeated action without repeating its effect.

---

# Appendix A — Answers to the problems

## Problem A: The chat service

1. One suitable design is an authoritative per-conversation event stream containing message IDs,
   original content and subsequent edits. Acknowledge a saved change only after its append
   commits. The current conversation is a projection. This records accepted content, not proof
   of display on another device; that would need separate delivery or display evidence. A
   transactionally maintained current row plus edit history is another valid design if its
   authority and recovery rules are explicit.
2. Assuming the snapshot contains exactly the state after event 800, load it and apply 801 to
   805 in order. Persist the state and its matching position consistently. If the snapshot is
   absent, the full retained log can rebuild the conversation from the beginning.
3. The append path assigns and enforces per-conversation sequence numbers, using a single writer
   or conditional appends against the expected stream version. A competing write must reload
   and resolve the conflict. Equal or skewed timestamps cannot establish the intended order.
   The current conversation and support's edit-history view are two projections.
4. Removing the prefix reduces storage. A valid snapshot plus the tail may still restore the
   current conversation, but cannot necessarily reconstruct earlier edits or new historical
   views. If support needs every edit, preserve those events in the live log or an accessible
   archive. A snapshot alone is not permission to delete its source history.
5. Projection replay uses the recorded reply text and message ID, not a fresh model call. An
   event that merely says "generated" is insufficient. If no outcome was durably recorded,
   recovery faces a separate decision about retrying the call and accepting its cost and
   potentially different answer.

## Problem B: Werewolf

1. Checkpoints, for running the game. The events table, for what each audience was sent and the
   replay of finished games. The game's row, for whether the game exists and its status.
2. From the log: the server's view, meaning the event counter, roles and the send-once guards.
   From the checkpoint: the engine's state and the open human questions.
3. The log holds what can be shown. The engine also needs state that is never shown: rule
   counters, the input of a paused turn, and where it is in its run. The existing event stream
   and recovery code do not implement reconstruction of that state.

## Problem C: The claim

**Supported:** a running game is found at start-up and brought back; the engine restarts from its
last checkpoint; open human questions are asked again; viewers are caught up from the log; all
steps included in durable checkpoints are available for recovery. A step finishing in memory
is not sufficient evidence that it survived.

**Contradicted:** "exactly where it was" and "nothing is lost". The step in flight runs again. A
human answer not yet saved is lost. After a restart the AI turns of that step are billed again and
may differ, and a discussion line can end up different in the log and in the engine. Up to 30
seconds of usage counts and the prompt capture are lost.

**Never tested:** an automated kill and restart of a real game on real Postgres; the disagreement
between log and engine; the behaviour of saves already under way when the process stops.

A claim the code supports: "a restarted server brings its running games back from their last
saved step, asks any open human question again, and catches viewers up from the event log; the
step in flight is repeated, which can re-bill AI turns."

## Problem D: The sharp question

A log can say how the present state came about, and can be read again for a purpose nobody had in
mind when it was written, if the needed facts were captured. A current-state snapshot alone does
not explain the sequence of changes. The cost is size, the work
of replaying, and having to decide what the log is believed for when it disagrees with other
records.

Outside example: a file-processing job's log identifies each completed file and its output;
a snapshot containing only the completed count needs a fixed input-order assumption to do that.
From my system: one events table serves the wolves' view, the spectators' view and
the replay of a finished game, and an audience can be widened at game over, because every event is
stored once with who may see it. The project serves those views from events; its checkpoints
are used for engine state.

---

# Appendix B — Implementation and evidence reference

*Each claim carries its support: **code** (the file and symbol were read), **library** (the
installed library's source was read), **measured** (a local script, with no network and no
database), **test** (named; run or not run is stated), **doc** (a project document says so and it
was not confirmed in code), **none**. A code read was done for this note on 2026-11-12. Items I
checked a second time myself are marked "re-checked". Library versions: langgraph 1.1.10,
langgraph-checkpoint 4.2.0, langgraph-checkpoint-postgres 3.1.0.*

**What a crash takes (3.2)**

- The in-memory items and what recovery does with each: **code**
  [game_session.py](../../../server/game/game_session.py),
  [seat_clocks.py](../../../server/game/seat_clocks.py),
  [live_game_registry.py](../../../server/game/live_game_registry.py),
  `Agents/llm_factory/health.py`
- A planned shutdown writes nothing extra: `LiveGameRegistry.shutdown` calls `suspend()` on each
  session. **code**
- What happens to background saves already submitted when the task is cancelled: **none**

**What is saved (3.3)**

- The saver: `AsyncPostgresSaver`, built in `GraphRuntime.startup` and passed to
  `parent_graph.compile`. **code** [graph_runtime.py](../../../server/graph_runtime.py)
- Events: `GameRepository.record_events`, with `on_conflict_do_nothing` on game and event number.
  **code** (re-checked) [game_repository.py](../../../server/storage/game_repository.py)
- The three checkpoint tables and their keys: **library** `checkpoint/postgres/base.py`
- No separate replay archive: **code** (the comment in `_drive_graph`; `complete_game`)
- The three places the server reads a checkpoint: `_resume_from_checkpoint`, `_save_capture`,
  `_turn_payload`. **code**
- The authority split written down: **doc** `frontend/docs/server_client_transport.md` section 4;
  `frontend/docs/server_design_notes.md` section 5c
- The lesson store written during a turn: `process_strategy_adoption`, called from
  `Agents/turn/pipeline.py`. **code**; the conditions of those calls: **none**

**When it is saved (3.4)**

- Events awaited after every chunk: `_drive_graph` calls `await self._persist_tail()`. **code**
  (re-checked)
- A failed save retries the whole unsaved tail: **test**
  `test_failed_saves_retry_the_whole_unsaved_tail_and_human_assignment` (run, passed)
- Checkpoint saves in the background, per step and per task: **library**
  `langgraph/pregel/_loop.py` (`put_writes`, `after_tick`, `_put_checkpoint`)
- The default mode is "async" and the project never sets another: **library**
  `langgraph/pregel/main.py` (re-checked); **code** (search of `Agents/`, `server/`, `scripts/`)
- Inner graphs save their own checkpoints through the parent's saver: **library**; **measured**
- Usage at most every 30 seconds: `_USAGE_SAVE_EVERY_S = 30.0`. **code** (re-checked)
- The one-step lead recorded when the server was built: **doc**
  `frontend/docs/server_encountered_challenges.md` section 8

**Starting again (3.5)**

- Start-up order: **code** [app.py](../../../server/app.py)::`lifespan`
- Only "running" games are recovered: `RECOVERABLE_STATUSES = (RUNNING,)`. **code** (re-checked)
  `server/database_models/game.py`, `server/housekeeping/recovery.py`
- `revive`, `reload_history`, `Translator.hydrate`, `_resume_from_checkpoint`: **code**
- An open question raised inside an inner graph is visible in the top-level state: **measured**
  (re-run by me, same result)
- Tests of the recovery logic, all against stand-ins: `tests/server/test_durability.py`, whose
  header says the real Postgres path "is exercised by the manual restart smoke, not here".
  **test** (the 30 tests in the four files named in this appendix: run during the code read and
  again by me, all passed)
- The manual check: **doc** `frontend/docs/build_plan.md`, "restart smoke passed", August 2026

**The work that is done twice (3.6)**

- Cached nodes and their uncached human twins; the cache is an `InMemoryCache` on each inner
  graph; lifetime 6 hours. **code** (re-checked) `Agents/graphs/day.py`,
  `Agents/graphs/night/pack.py`, `Agents/config/langgraph.py`
- The cache key includes the game: **test** `test_key_separates_games` and two others (run,
  passed)
- The table of what is redone: **measured** with a stand-in graph on an in-memory saver and the
  blocking stream (run during the code read and again by me, same results). Not the Postgres
  saver and not the async stream. See the limits below. The scripts are kept in
  [measurements/](measurements/README.md).
- Send-once guards and their rebuild: `Translator._discuss`, `hydrate`. **code**
- Ballots held until collected: **test**
  `test_recovered_cached_votes_wait_for_collection_and_include_every_voter` (run, passed)
- The log and engine disagreeing after a re-run line: **code** reading only; **none** for a test
- Whether a re-run wolf kill that picks a different target is guarded: **none**

**The saver (3.7)**

**Its lock, corrected from U2.** U2's section 3.5 said a save holds the saver's single lock while
it waits for a worker thread. Reading the library again for this note:

| Operation | Holds the lock while waiting for a thread? |
|---|---|
| Saving a step's checkpoint | Yes |
| Reading a checkpoint | Yes |
| Saving one task's result | No. It prepares the data first and takes the lock after. |

So U2's statement holds for checkpoint saves and for reads, and not for the per-task saves. The
main point stands: one lock for all games, taken before a connection, so the pool of 4 works as 1.

**One saver per game is possible, with a catch.** U2 left this open. The library reads the saver
from a run's settings before it falls back to the one attached to the graph, so a game could be
given its own saver while one graph still serves all games. Several savers can share one
connection pool, each with its own lock. The catch: the setting is an internal one, not part of
the library's public interface, and one place in my server reads the graph's saver directly and
would have to change. None of this was tried. There is also a way that avoids the internal
setting: copy the compiled graph for each game with that game's saver, which costs 0.1 ms and
about 4 KiB per game (measured for U2 section 3.7, gap 1.2, on 2026-11-12).

**What can be read back.** The saver is told which of my classes it may rebuild when loading a
checkpoint. A class missing from that list is loaded as plain data with a warning. That happened
twice, and a test now checks the list against every type the engine's state can hold.

- One lock, taken before a connection: `self.lock = asyncio.Lock()`; `_cursor`. **library**
  (re-checked) `checkpoint/postgres/aio.py`
- `aput` and `aget_tuple` hop to a thread inside the lock; `aput_writes` prepares its data before
  taking it. **library** (re-checked)
- A saver read from the run's settings before the graph's own: **library**
  `langgraph/pregel/main.py` (`_defaults`; the key is `CONFIG_KEY_CHECKPOINTER`). Not tried.
- `_turn_payload` reads `self._graph.checkpointer` directly: **code**
- The allow-list of classes: `durable_serde()`. **code** `Agents/memory/checkpointer.py`; **test**
  `tests/engine/test_checkpoint_allowlist.py` (run, passed)

**Gaps (3.8)**

- Nothing deletes checkpoints, events or games: **code** (search for `delete_thread`, re-checked)
- Retention left out on purpose: **doc** `server_design_notes.md` section 8;
  `server_client_transport.md` section 4
- Size of one game's saved state: an estimate only. **doc**; measured: **none**

**Not established**

- That a kill on the real path (Postgres saver, async stream) behaves as the stand-in did. The
  resume logic is the library's shared code, but the real path was not run.
- The log and engine disagreement of 3.6, in a real game.
- Double counting in the lesson store on a re-run.
- A per-game saver, in practice.
- Why the library re-runs the finished tasks of an inner step in flight.

**Where a document and the code disagree**

- `server_encountered_challenges.md` section 8, `interview_prep/langgraph_langfuse_issues.md`
  section 6.4 and my own seed note say the checkpoint is written only when a whole step finishes.
  The library also saves each task's result as it finishes.
- The same section 8 says a repeated one-at-a-time turn's events "would be sent twice". For
  speech, wolf chat, memory and reads, the send-once guards drop them.
- `server_encountered_challenges.md` section 3 and my LangGraph issues note say an inner graph treats a
  fresh input as a new run. The stand-in graph resumed from its own last inner step.
- `build_plan.md` says games on a player's own key are dropped at restart. The code rebuilds them
  and waits for the key.
- `server_design_notes.md` section 8 says recovery covers waiting and running games. The code
  recovers running games only.
- U2 section 3.5: corrected in the saver reference above.

**Revision scope (2026-11-12)**

The concept explanation, comparisons and exercises were revised against the syllabus. Existing
implementation evidence and recorded test results above are retained from the original code
review; this editorial revision did not rerun those tests or the stand-in experiments. Proposed
fixes are hypotheses until their publication and persistence ordering is tested.

**Reading**

- [Microsoft Azure Architecture Center, Event Sourcing pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing),
  "Solution" and the "Event ordering" and "Entity state re-creation" items under "Problems and
  considerations": authority, ordering and snapshots used to shorten replay. The file-processing and
  chat scenarios here are worked design examples, not measurements of that platform.

- `frontend/docs/server_client_transport.md` section 4, "Where each truth lives"
- `frontend/docs/server_encountered_challenges.md` sections 3, 4, 5 and 8
- `interview_prep/langgraph_langfuse_issues.md` sections 6 and 7
