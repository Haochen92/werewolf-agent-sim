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

# Case 62

### s062 (key `voices-08.off:3:player_5:1`)

Speaker: player_5, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_4 was stabbed by the serial killer last night. They were a chanteuse. player_10 was killed by the wolves last night. Their role is hidden by an illusionist.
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

-- Claims made in the day discussion (claims, not facts; a note starting "Record:" or "Rules:" is an exact check by the game master; a plan said in the day binds no one: a player may choose a different target at night) --
player_3: claimed healer (day 2).
  Night 1: says they tried to protect player_7 and were roleblocked.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
[Day 2] player_6 (revealed sigilist, voted out day 2) → player_7: player_6 argued that player_7 is pushing for votes without naming a lynch target. Defense: player_7 said they had no lynch yet, since the only thing to test is player_3's claim, and waiting for tonight's report beats guessing.
[Day 2] player_6 (revealed sigilist, voted out day 2), player_7 → player_3: player_6 and player_7 asked player_3 to name tonight's protection target before the report, so a save could be checked against the attack. Defense: player_3 refused to name tonight's target before the report, said night 1 protection was blocked, and said tonight's report is the test. player_3 also claimed player_4 visited them before dying.

Today's discussion so far, as the speaker saw it:
player_1: I'm the sentinel. Night 2 I watched player_7: player_2 and player_3 both visited them. I have one watch left.
player_7: I'm the Investigator. Night 1 I checked player_5 (Not suspicious), and night 2 I checked player_3 (Not suspicious), so neither is a wolf.

THE LINE:
Two claims clash here. player_7 says player_3 checked Not suspicious, and player_3 says they're the healer and protected player_7 on night 1 before being roleblocked. Night 2 went wrong for player_3 anyway, so whoever is telling the truth about player_3 matters. player_1, did your watch on player_7 show anyone visiting player_3 that night?


## Response for Case 62

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-08.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 65

### s065 (key `voices-06.on:2:player_1:2`)

Speaker: player_1, during the day's discussion.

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
Night 1 I followed player_8 and they visited no one, so they didn't go to anyone. Player_2, you say you checked player_7 Not suspicious, but that's only your word. I'd rather the Sentinel or Trailseer claims come out before we lean on it. Who wants to go first?


## Response for Case 65

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-06.on", "type": "open_floor_line", "kind": _}
]
```

---

# Case 67

### s067 (key `voices-08.off:2:player_5:1`)

Speaker: player_5, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_4 was stabbed by the serial killer last night. They were a chanteuse. player_10 was killed by the wolves last night. Their role is hidden by an illusionist.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
player_3: I'm the healer. Night 1 I meant to protect player_7, but I was roleblocked, so that protection didn't happen. That means the chanteuse, player_4, came to me before they died.

THE LINE:
player_3, you say you're the healer and your block meant nobody got saved on night 1. Who did you try to protect on night 2 onward, and did anyone get saved? Anyone claiming a role, tell us which night results you'd expect to see if the chanteuse was blocking someone.


## Response for Case 67

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-08.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 69

### s069 (key `voices-04.off:5:player_2:1`)

Speaker: player_2, during the day's discussion.

Earlier days (summary, most recent part):
lves and the serial killer last night. Their role is hidden by an illusionist.

-- Claims made in the day discussion (claims, not facts; a note starting "Record:" or "Rules:" is an exact check by the game master; a plan said in the day binds no one: a player may choose a different target at night) --
player_5: claimed investigator (day 3).
  Night 1: checked player_1, says they read Not suspicious.
  Night 2: checked player_3, says they read Not suspicious.
player_9: claimed healer (day 4).
  Night 2: protected player_5, says they saved them from an attack. Record: player_5 was attacked and saved by the healer that night.
  Night 3: protected player_5, says they saved them from an attack. Record: player_5 was attacked and saved by the healer that night.
player_8: claimed trailseer (day 4). Record: revealed as trailseer when they were voted out on day 4, as claimed.
  Night 1: followed player_10; says they visited player_7 (a visit alone does not establish what they did there).
  Night 2: followed player_3; says they visited no one.
  Night 3: followed player_9; says they visited player_5 (a visit alone does not establish what they did there).
player_6: claimed sentinel (day 4).
  Night 1: watched player_2; says no one visited them.
  Night 3: watched player_9; says player_8 visited them (a visit alone does not establish a visitor's role or what they did).
player_7: claimed sigilist (day 4).
  Night 1: says they did not act.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
[Day 4] player_6, player_7, player_9, player_5 → player_8 (revealed trailseer, voted out day 4): player_6 wanted player_8 to answer the night 1 question. player_7 and player_9 argued player_8's night 1 claim lacks support, since player_7 got no block or visit. player_5 said that would make it wrong. Defense: player_8 stood by the night 1 follow showing player_10 visiting player_7. Said a block only shows if it takes, so player_7 may have been unblocked. Asked player_7 to check. Disputed: player_6 confirmed the night 3 follow of player_9 via their own watch, and player_9 called that visit true. player_2 pressed player_8 to answer the night 1 question before any vote.
[Day 4] player_8 (revealed trailseer, voted out day 4) → player_7: player_8 argued player_7's no-message argument fails because a block shows only if it takes. player_8 asked who stabbed player_10 on night 1 if not player_7. Defense: player_7 said they took no action on night 1 and cannot say who the serial killer was. Argued a chanteuse visit always produces a block message, so no message means no visit.
[Day 4] player_3 → player_6: player_3 asked how player_6 learned of the night 3 visit to player_9, since only a watch or follow shows it. Asked whether player_6 holds a role that would give that knowledge. Defense: player_6 said they are the sentinel, watched player_9 on night 3 and saw player_8 come to them, and watched player_2 on night 1 with no visitors.

Today's discussion so far, as the speaker saw it:
No messages yet.

THE LINE:
player_9's healer claim is the only one that has stood unchallenged, and player_5's story that player_9 saved them on night 3 is something I'd like to see tested. player_6, your night 3 watch corroborated by player_8's will is the strongest piece of evidence we have, so I'd lean on that for now. Who else has a night result that can be cross-checked?


## Response for Case 69

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-04.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 70

### s070 (key `voices-03.on:4:player_4:1`)

Speaker: player_4, during the day's discussion.

Earlier days (summary, most recent part):
stain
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
[Day 3] Here's the vote result for day 3:
  player_1 voted to abstain
  player_2 voted to eliminate player_9
  player_4 voted to eliminate player_9
  player_5 voted to abstain
  player_7 voted to eliminate player_4
  player_8 voted to eliminate player_4
  player_9 voted to eliminate player_4
  player_10 voted to eliminate player_9
It's a tie between ['player_9', 'player_4']. No one is voted out this day.
[Day 3] Night of day 3: player_10 was killed by the wolves last night. Their role is hidden by an illusionist. The Speculator has picked Town.

-- Claims made in the day discussion (claims, not facts; a note starting "Record:" or "Rules:" is an exact check by the game master; a plan said in the day binds no one: a player may choose a different target at night) --
player_8: claimed no role.
  Night 2: says they did not act.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
[Day 3] player_7, player_2 → player_9: player_7 argued player_9's day-2 lynch push on player_4 had no real basis and said they vote for player_9. player_2 asked player_9 to explain that push before a vote. Defense: player_9 said player_4 had barely spoken on day 1, called it a thin read, and said they would hear player_4 out before voting again. Disputed: player_10 asked player_7 whether the vote on player_9 rests on anything beyond the same thin day-2 push.
[Day 3] player_2 → player_10: player_2 argued player_10 pushed a single day-2 lynch and asked them to explain why before a vote. Defense: player_10 said they did not push anyone on day 2 and abstained, and that the sentinel's watch on them showed no visitors on night 1. (Game record shows player_10 voted to eliminate player_1 on day 2.)
[Day 3] player_10, player_9 → player_7: player_10 asked player_7 whether the vote on player_9 rests on more than the day-2 lynch. player_9 asked the same question about player_7's vote.
[Day 3] player_1 → player_8: player_1 asked player_8 to say whether they are the vigilante and to name the night they would shoot and why they are holding fire. Defense: player_8 said they held fire on nights 1 and 2, are not claiming yet, and need a real contradiction between two claims before shooting.
[Day 3] player_1 → player_4: player_1 argued player_4 has been targeted twice without saying anything and should answer directly. Defense: player_4 said they will not claim a role on a thin read, would not name a night they would shoot, and want someone to make a concrete claim first.

Today's discussion so far, as the speaker saw it:
player_7: I'm the investigator. On night 3 I checked player_9 and got Suspicious, so player_9 is a wolf; please vote them out today.
player_9: I'm not a wolf, so that check on me came back wrong somewhere. Two checks is a lot to sit on for three nights, so why wait until day 4 to call it out? If you're the investigator, say who you checked on nights 1 and 2 and what they came back as.
player_7: player_9, I am the investigator. Night 1 I checked player_2 and got Not suspicious. Night 2 I was roleblocked, so no check. Night 3 I checked you and got Suspicious. Vote player_9 today.
player_9: player_7, I'm the healer, and I'd rather say it now than sit on it. I protected player_8 on night 2 and player_2 on night 3, and nothing was attacked either time. If you checked me Suspicious, one of us is lying, and the healer is Town. Why would an investigator check someone on day 4 and not earlier?
player_7: player_9, I checked you on night 3 and you read Suspicious. I didn't wait to call it out; night 2 I was blocked, and I'd rather have a Suspicious read than a guess. Your healer claim doesn't hold: a save on player_2 on night 3 couldn't have stopped the kill on player_10, and the wolves' only roles that fit your claim are the Chanteuse or the Illusionist. Vote player_9 today.
player_2: I'm player_2 and I wasn't attacked on night 3, so I can't confirm or rule out player_9's save. Only one of the two claims can be true. player_7's check is the only hard result on the table, and a Suspicious read on a real healer would be strange. I'd vote player_9 today unless someone shows a reason not to.
player_9: player_2, player_7's check is one result, and I'm the healer: I protected player_8 on night 2 and player_2 on night 3, and nothing was attacked either time. A save on player_2 doesn't stop the kill on player_10, so that's not a contradiction. If player_7 is the investigator, a Suspicious read on a real healer is the mistake to look at, so I'd like player_7 to say why they checked me on night 3 and not earlier.

THE LINE:
Oh, I hate that player_9 is still standing there so calmly! Their healer claim can't be right, since a save on player_2 couldn't have touched the kill on player_10. player_7's Suspicious read on them fits that, so I lean toward voting player_9 today. player_8, you said you held fire nights 1 and 2. Did you hold fire on night 3 too?


## Response for Case 70

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-03.on", "type": "open_floor_line", "kind": _}
]
```