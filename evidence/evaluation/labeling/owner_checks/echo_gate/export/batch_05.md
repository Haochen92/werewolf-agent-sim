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

# Case 47

### s047 (key `voices-08.off:4:player_5:1`)

Speaker: player_5, during the day's discussion.

Earlier days (summary, most recent part):
wolves last night. Their role is hidden by an illusionist.
[Day 2] Here's the vote result for day 2:
  player_1 voted to eliminate player_6
  player_2 voted to abstain
  player_3 voted to eliminate player_6
  player_5 voted to abstain
  player_6 voted to eliminate player_7
  player_7 voted to eliminate player_6
  player_8 voted to eliminate player_3
  player_9 voted to eliminate player_7
Player player_6 has been voted out and was a sigilist.
[Day 2] Night of day 2: player_3 was attacked by the wolves and the serial killer last night. Their role is hidden by an illusionist.
[Day 3] Here's the vote result for day 3:
  player_1 voted to eliminate player_8
  player_2 voted to eliminate player_7
  player_5 voted to abstain
  player_7 voted to eliminate player_2
  player_8 voted to eliminate player_7
  player_9 voted to eliminate player_1
Player player_7 has been voted out and was a investigator.
The record of player_7, the investigator: night 1, checked player_5: Not suspicious; night 2, checked player_3: Not suspicious.
[Day 3] Night of day 3: player_1 was attacked by the wolves and the serial killer last night. They were a sentinel. The record of player_1, the sentinel: night 1, watched player_6; saw no one; night 2, watched player_7; saw player_2 and player_3 visit them.

-- Claims made in the day discussion (claims, not facts; a note starting "Record:" or "Rules:" is an exact check by the game master; a plan said in the day binds no one: a player may choose a different target at night) --
player_3: claimed healer (day 2).
  Night 1: says they tried to protect player_7 and were roleblocked.
player_1: claimed sentinel (day 3). Record: revealed as sentinel when they died on night 3, as claimed.
  Night 2: watched player_7; says player_2 and player_3 visited them (a visit alone does not establish a visitor's role or what they did).
player_7: claimed investigator (day 3). Record: revealed as investigator when they were voted out on day 3, as claimed.
  Night 1: checked player_5, says they read Not suspicious.
  Night 2: checked player_3, says they read Not suspicious.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
[Day 2] player_6 (revealed sigilist, voted out day 2) → player_7 (revealed investigator, voted out day 3): player_6 argued that player_7 is pushing for votes without naming a lynch target. Defense: player_7 said they had no lynch yet, since the only thing to test is player_3's claim, and waiting for tonight's report beats guessing.
[Day 2] player_6 (revealed sigilist, voted out day 2), player_7 (revealed investigator, voted out day 3) → player_3: player_6 and player_7 asked player_3 to name tonight's protection target before the report, so a save could be checked against the attack. Defense: player_3 refused to name tonight's target before the report, said night 1 protection was blocked, and said tonight's report is the test. player_3 also claimed player_4 visited them before dying.

Today's discussion so far, as the speaker saw it:
No messages yet.

THE LINE:
Player_1's night 2 watch said player_2 and player_3 visited player_7. Player_3 is now dead, so only player_2 can be checked against that. player_2, what did you do on night 2, and who did you go to?


## Response for Case 47

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-08.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 52

### s052 (key `voices-06.on:2:player_5:2`)

Speaker: player_5, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_3 was killed by the wolves last night. Their role is hidden by an illusionist.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
player_2: I'm the Investigator. Night 1 I checked player_7: Not suspicious. That clears them of the wolves, so use that when you vote. I'll hold my second check for whoever the day turns on.
player_10: player_2, a check on player_7 is a useful start, but it only helps if the Investigator is genuine. I'd like to see whoever claims Sentinel or Trailseer say who visited whom, since that's the only way we can test the claims against each other before we vote.
player_2: player_10, fair test, but I'm the only Investigator claim, so I'll give you the one fact I have: player_7 read Not suspicious. Sentinel and Trailseer should say who they saw and who they followed, and I'll hold my second check until we know who's lying about it.

THE LINE:
player_2, I'd like to see the Sentinel and Trailseer answer before anyone votes. Until then, one check on player_7 is all we have, and it's only your word. Let's see who speaks up with night results first.


## Response for Case 52

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-06.on", "type": "open_floor_line", "kind": _}
]
```

---

# Case 53

### s053 (key `voices-07.on:2:player_4:2`)

Speaker: player_4, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_7 was attacked by the serial killer but was saved by the healer!

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
player_3: Night 1 gave us a save on player_7, so the serial killer is active and can't be struck at night. Nobody has claimed anything yet. I'd like the Investigator, Sentinel or Trailseer to come forward with a check or watch, because one of those results is the only thing that will let us sort the table. Until then I have no vote to cast.
player_5: Night 1 was a save on player_7, so whoever is holding a watch or follow should speak up with what they saw. I'd rather see a Sentinel or Trailseer claim with a named visitor than a vague 'nobody visited me'. Until someone gives a concrete result, I'm not voting on a name.

THE LINE:
Right then, I'll say what I can. Nobody has a result yet, so I'm not voting on a name today. Whoever is claiming a check or follow, give a named player and result, and we can test those claims against each other tonight.


## Response for Case 53

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-07.on", "type": "open_floor_line", "kind": _}
]
```

---

# Case 56

### s056 (key `voices-03.on:3:player_8:1`)

Speaker: player_8, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_6 was killed by the wolves last night. They were a trailseer.
[Day 2] Here's the vote result for day 2:
  player_1 voted to abstain
  player_2 voted to abstain
  player_3 voted to abstain
  player_4 voted to abstain
  player_5 voted to abstain
  player_7 voted to abstain
  player_8 voted to abstain
  player_9 voted to eliminate player_4
  player_10 voted to eliminate player_1
The town chose to abstain. No one is eliminated today.
[Day 2] Night of day 2: player_3 was killed by the wolves last night. They were a sentinel. The record of player_3, the sentinel: night 1, watched player_10; saw no one.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
player_2: Two info roles down already, so the wolves are clearly hunting checks. Player_10 drew the sentinel's watch on night 1 and saw no one, which is a useful bit for anyone who claims to be a Trailseer-type. Player_9 and player_10 each pushed a single lynch on day 2, so I'd like them to say why they picked those targets before we vote.
player_9: I went after player_4 on day 2 because they had said almost nothing on day 1 and I wanted them to show their hand. It was a thin read, not a strong one. I'd rather hear what player_4 has to say before we vote again.
player_10: Fair enough, player_2. The sentinel's watch on me showed no visitors on night 1, which only tells us nobody came to me that night, not what I did. I'm not going to claim a role on a thin read. Who do you think is the strongest lead for a wolf so far, and why?
player_7: Both day 2 pushes were thin. I'd like player_9 and player_10 to say what they're looking at beyond gut feel. My vote right now is on player_9 for pushing a lynch with no real basis, but I'd like to hear player_4's answer before locking that in.
player_9: As I said earlier, player_4 had barely spoken on day 1, and that's all I had. It was thin and I won't pretend otherwise. I'll hear player_4 out before we vote again. player_7, does your vote on me come with anything beyond the lynch itself?
player_10: player_7, I didn't push anyone on day 2; I abstained, so I'm not the one who put player_9 in the spotlight. You're voting on player_9 for the same thin push. Is there anything from player_9's day-1 or day-2 play you're basing that on, or is it just the lynch itself?

THE LINE:
Player_9 and player_7 are trading votes over a lynch nobody can back up, so I'd rather see player_4 speak before anyone is locked in. Abstaining today is fine by me, but I'll vote for whoever gives a concrete reason. I'm holding my bullets until a claim contradicts another.


## Response for Case 56

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-03.on", "type": "open_floor_line", "kind": _}
]
```

---

# Case 57

### s057 (key `voices-02.on:3:player_6:1`)

Speaker: player_6, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_2 was killed by the wolves last night. Their role is hidden by an illusionist. player_8 was stabbed by the serial killer last night. They were a investigator.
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
  Night 1: says they did not act.
player_6: claimed no role.
  Night 1: says they did not act.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
[Day 2] player_5, player_6, player_9 → player_4 (revealed serial killer, voted out day 2): player_5 said the night 1 follow shows player_4 visited player_8, a kill, making them the top serial killer suspect. player_6 and player_9 said one of them is lying and favoured a vote. Defense: player_4 said they visited nobody on night 1, called player_5's trail one unverified claim, and asked for a second source before any vote. Disputed: player_1 and player_10 asked whether player_5 followed anyone else and wanted the trail and claim checked before voting.

Today's discussion so far, as the speaker saw it:
player_5: New from me: on night 2 I followed player_6, and they visited no one. That's one trail, not a verdict, but it's data for whoever wants to test the accusations from yesterday.
player_3: Well, I do think player_5's night 2 trail is worth noting. If player_6 visited no one, then player_6 was not the one who went to player_5 that night, since a wolf carrying the kill would have shown up in their own follow. The wolves then went after player_5 anyway, which makes their claim look more genuine to me. I would still like a second look before anyone is put to the vote.

THE LINE:
Right then, I can confirm one bit from my side: I held fire on night 2 and visited no one, so player_5's follow on me is accurate. That doesn't prove the rest of their trail, though. Player_1 and player_10 asked for a check on player_5's trail, so I'd like someone to say which other claims about night 1 or night 2 could be tested against the healer's save on player_5.


## Response for Case 57

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-02.on", "type": "open_floor_line", "kind": _}
]
```