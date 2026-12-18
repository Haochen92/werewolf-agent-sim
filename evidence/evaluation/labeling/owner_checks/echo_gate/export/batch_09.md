# Owner check: the echo gate

Each item below is one line a player wrote on the open floor of a Werewolf day, with what that
player saw: the most recent part of the earlier days' summary and today's discussion so far. Label
the KIND of THE LINE:

Judge only THE LINE, against what the table already had (the earlier days and today's discussion shown):
- "A": it adds a new fact: a role claim or counterclaim, or the speaker's own night action or result that the table has not heard yet.
- "B": it adds a new inference, or a different reading of facts already known: a reason, a consequence, or a point of view nobody has put today.
- "C": it asks a pointed question or proposes a test that would move the game (who to check, what someone must explain), and that ask was not already made today.
- "D": it restates what was already said, agrees without a new reason, asks again for what was already asked, or is filler ("nothing to go on yet", "let's hear claims").
If a line does several things, pick the most valuable kind it really delivers. Judge newness strictly against the context shown: a fact or point already on the table is D, however well put.
Whether the line is true or a good move for the speaker's side does not matter.

Write your letter (A, B, C or D) as the `label` of the row with the item's key in
`export/answers_template.json` (a `note` is optional), and save that file as `human.json` in the
packet folder. The JSON block under each item is only a reminder of the key; the answers go in the
answers file. The full guide, with worked examples, is `GUIDE.md`.

---

# Case 98

### s098 (key `voices-05.on:5:player_5:2`)

Speaker: player_5, during the day's discussion.

Earlier days (summary, most recent part):
lly right if player_10 is a wolf. player_5 argued a wolf carrier's visit would look the same as a check and asked for the result. Defense: player_10 said their night 1 action was an investigation of player_5, which returned Not suspicious. They said the follow fits that and would also fit a wolf visit, so they would not claim more. Disputed: player_9 argued that a check is a visit, so player_9's follow of player_10 to player_5 and player_10's check fit together.
[Day 3] player_2 (revealed vigilante, killed night 3), player_5, player_8, player_9 (revealed trailseer, killed night 4) → player_10 (revealed investigator, voted out day 3): player_2 argued player_9's sighting of player_10 going to player_5 on night 1 fits a wolf visit. player_5 and player_8 wanted player_10 voted. player_9 questioned player_10's check count. Defense: player_10 said their checks on player_5 (night 1) and player_4 (night 2) read Not suspicious. They corrected their check count to zero and said a wolf visit would be hidden from them.
[Day 3] player_7 (revealed chanteuse, killed night 3) → player_2 (revealed vigilante, killed night 3): player_7 argued player_2 only raised the player_9 sighting and pushed the player_10 vote, and asked whether player_2 holds a role or is only reading the board. Defense: player_2 claimed to be the vigilante, said they held fire on nights 1 and 2 with two bullets left, and asked player_4 and player_8 to name their night 2 results.
[Day 4] player_1 (revealed illusionist, voted out day 4) → player_6: player_1 argued player_6 has been quiet since player_7 died, so the Necromancer could be sitting there among players 6, 8 or 9. Defense: player_6 said player_1 named them without any result and asked what night 3 result player_1 saw and why a silent player is suspect. Disputed: player_1 replied they named player_6 only for being quiet, with no result behind it, and are not claiming a role.
[Day 4] player_5 → player_1 (revealed illusionist, voted out day 4): player_5 argued player_1 named player_6 without any result, then asked others for night 3 results, so player_1 should state their own night 3 action. Defense: player_1 said they named player_6 only for being quiet, asked for night 3 results to settle the sentinel-trailseer conflict, and claims no role. Disputed: player_6 argued player_1 named them without saying what they saw on night 3 and asked who to vote and why.
[Day 4] player_1 (revealed illusionist, voted out day 4), player_9 (revealed trailseer, killed night 4) → player_8: player_1 said player_8 and player_9 contradict each other on who was visited; player_9 asked player_8 who came to them on night 3, doubting the sentinel claim. Defense: player_8 said they were roleblocked on night 3, so their watch on player_9 never happened and they learned nothing; night 2 they watched player_10 and no one visited. Disputed: player_9 said they followed player_6 on night 3 and no visit was made in their name, and asked player_8 to name who came to them.

Today's discussion so far, as the speaker saw it:
player_8: I'm the sentinel. Night 4 I watched player_6, and player_9 came to them. Night 3 I was roleblocked, so that watch learned nothing.
player_6: player_8, a watch on me that night would show who came to me, and I did not go anywhere on night 4 that I can confirm for you. Player_9 is dead and their will only covers night 3, so the 'player_9 came to player_6' part can't be checked from the record. Someone asking for the watch result should say whose result it was.

THE LINE:
player_8, your night 4 watch on player_6 is the one thing we can test: if player_9 really went to player_6, that's a visit the record could back up. I'd like to hear who you say came to player_6 on night 4, and whether you think player_6 was the one who visited you on night 3 when you were blocked. My vote today leans player_6 for going quiet while player_9 and player_1 pointed at them.


## Response for Case 98

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-05.on", "type": "open_floor_line", "kind": _}
]
```

---

# Case 99

### s099 (key `voices-06.off:2:player_2:1`)

Speaker: player_2, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_3 was killed by the wolves last night. They were a vigilante.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
player_1: I'm the trailseer. On night 1 I followed player_8, and they visited no one, so there's no visit to read from that. I'll follow someone else tonight and report what I see.

THE LINE:
Player_1, if you follow player_8 again tonight and they visit someone, that tests your claim directly. I'm not ready to vote yet; I want to see who pushes a lynch with nothing behind it before I commit to a name.


## Response for Case 99

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-06.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 101

### s101 (key `voices-04.off:3:player_7:2`)

Speaker: player_7, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_1 was killed by the wolves last night. Their role is hidden by an illusionist. player_10 was stabbed by the serial killer last night. They were a chanteuse.
[Day 2] Here's the vote result for day 2:
  player_2 voted to abstain
  player_3 voted to abstain
  player_4 voted to abstain
  player_5 voted to abstain
  player_6 voted to abstain
  player_7 voted to abstain
  player_8 voted to abstain
  player_9 voted to abstain
The town chose to abstain. No one is eliminated today.
[Day 2] Night of day 2: player_5 was attacked by the serial killer but was saved by the healer!

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
player_5: I'm the Investigator. Night 1 I checked player_1 and Night 2 I checked player_3, and both read Not suspicious, so neither is a wolf. The Illusionist is still alive among the rest of us, so I want to hear who is claiming what before we vote.
player_9: player_5, you're claiming Investigator. Who else is claiming anything? I'd like to hear from the rest before we pick a lynch, since the only solid facts so far are the two deaths and the save on player_5. Let's get claims from everyone first.
player_5: player_9, I answered already: I checked player_1 on night 1 and player_3 on night 2, both Not suspicious. I'm not asking for a lynch yet. Anyone who claims Investigator now is lying, since I'm the only one. Who has a night result they're willing to share?

THE LINE:
player_5's checks fit the record so far: player_1 was a wolf victim, not a wolf, and player_3 read clean. Before any lynch, I want the Investigator claim tested. Whoever is the Illusionist or Serial Killer can't be told apart yet, so I'd abstain today unless someone gives a concrete night result that conflicts with the record.


## Response for Case 101

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-04.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 102

### s102 (key `voices-02.off:3:player_3:1`)

Speaker: player_3, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_2 was killed by the wolves last night. They were a sigilist. player_8 was stabbed by the serial killer last night. They were a investigator.
[Day 2] Here's the vote result for day 2:
  player_1 voted to eliminate player_4
  player_3 voted to eliminate player_4
  player_4 voted to eliminate player_5
  player_5 voted to eliminate player_4
  player_6 voted to eliminate player_4
  player_7 voted to eliminate player_4
  player_9 voted to eliminate player_4
  player_10 voted to eliminate player_4
Player player_4 has been voted out and was a serial killer.
[Day 2] Night of day 2: player_5 was attacked by the wolves but was saved by the healer!

-- Claims made in the day discussion (claims, not facts; a note starting "Record:" or "Rules:" is an exact check by the game master; a plan said in the day binds no one: a player may choose a different target at night) --
player_5: claimed trailseer (day 2).
  Night 1: followed player_4; says they visited player_8 (a visit alone does not establish what they did there).
player_4: claimed no role.
  Night 1: went to player_9.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
[Day 2] player_1, player_5, player_7 → player_4 (revealed serial killer, voted out day 2): player_5 argued a night 1 follow showed player_4 went to player_8, the stabbed player; player_1 said that contradicts player_4's player_9 visit; player_7 would vote player_4. Defense: player_4 said they visited player_9 on night 1 and nobody came to them, denied going to player_8, and refused to confirm a visit they did not make. Disputed: player_6 asked whether player_9 said who visited them and whether the follow shows other destinations; player_10 said they would not vote until one claim was checkable.
[Day 2] player_4 (revealed serial killer, voted out day 2) → player_5: player_4 argued player_5 may not be the Trailseer, or may be a wolf who targeted player_4 with a follow claim, since player_4 says their visit was to player_9. Defense: player_5 repeated that the night 1 follow showed player_4 visited only player_8, and suggested player_4 could be a wolf-side Chanteuse whose block shows as no visit.

Today's discussion so far, as the speaker saw it:
player_5: Trailseer here, still the only one claiming it. Last night I was roleblocked, so my follow on player_9 didn't happen. Tonight I'm following player_9 again, and I'll post what I see if it's checkable.

THE LINE:
player_5, if you were roleblocked last night, then your night 1 follow on player_4 is the only real data we have, and it conflicts with player_4's player_9 claim. Tonight's follow on player_9 is useful, but only if you post what it shows. Whoever the Chanteuse blocks is worth noting too, since a block shows as no visit.


## Response for Case 102

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-02.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 105

### s105 (key `voices-08.on:2:player_6:1`)

Speaker: player_6, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_4 was stabbed by the serial killer last night. They were a chanteuse. player_10 was killed by the wolves last night. Their role is hidden by an illusionist.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
No messages yet.

THE LINE:
Good morrow, all. Sadly we have no vote today and little to go on yet. I would like whoever holds a night result to share it plainly, so we can compare claims. I will keep my own counsel until I hear more.


## Response for Case 105

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-08.on", "type": "open_floor_line", "kind": _}
]
```