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

# Case 86

### s086 (key `voices-02.off:3:player_3:2`)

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
player_6: player_5, if your follow on player_9 tonight shows anyone visiting player_9 that is checkable, post it. Also, player_9 can you say who, if anyone, came to you on night 1? That would confirm or break player_4's claim of visiting you, and it tells us whether player_4 was lying.
player_5: player_6, my night 2 follow on player_9 was blocked, so I have nothing on them from last night. Tonight's follow hasn't happened yet, so I can only post it after the night. If it shows a visit to player_9, I'll say who. Player_9, your answer on who came to you on night 1 would help.
player_9: player_6, I can't say anyone came to me on night 1. I didn't see a watch or anything like that, so I have nothing to check player_4's claim against. What I do see: player_5's night 1 follow put player_4 at player_8, and player_8 was the one stabbed, which fits player_4 being the killer. That makes player_4's visit to player_9 the odd part.
player_7: player_5, you were roleblocked on night 2, so the claim that your follow on player_9 was blocked fits. Your night 1 follow on player_4 is the only checkable piece so far. I'd like to see tonight's follow result before deciding on a lynch. I'm not voting yet.
player_5: player_7, fair ask. Tonight I follow player_9 and I'll post the result in the morning if it shows a visit. Night 1 is the only checkable piece so far, and I'd rather not give a lynch vote before I have that. A block on me on night 2 fits a wolf targeting the Trailseer.
player_10: player_5, you were roleblocked on night 2, so your night 2 follow didn't happen. Tonight's follow on player_9 will be the first real test. Can you say the result plainly in the morning, including if it shows no visitors? Then we can see whether it fits what player_9 says about night 1.
player_5: player_10, yes, I'll post tonight's follow result plainly in the morning, including if no one visited player_9. Night 2 was the block, so I have nothing from that night. Tonight's follow is the first real check.

THE LINE:
Worth noting for the morning: player_5 says the follow on player_9 is tonight's test. If it shows nobody visiting player_9, that tells us little on its own, since a wolf-side block or a hidden kill would look the same. I'd rather see the follow on player_9 and whether player_9 or anyone else was reported as blocked before deciding.


## Response for Case 86

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-02.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 89

### s089 (key `voices-06.off:5:player_5:1`)

Speaker: player_5, during the day's discussion.

Earlier days (summary, most recent part):
isitor's role or what they did).
  Night 3: watched player_4; says player_6 visited them (a visit alone does not establish a visitor's role or what they did).
player_10: claimed no role.
  Night 3: went to player_2.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
[Day 3] player_4 (revealed chanteuse, killed night 3), player_5, player_10 (revealed illusionist, voted out day 4) → player_1: player_4 argued player_1's trailseer claim rested on one night 1 follow and an unverifiable night 2 block. player_5 and player_10 said they voted on the same thin case. Defense: player_1 said a block means someone with a block visited them and the Chanteuse is alive, but could not say who. player_1 asked the day 2 voters to explain their votes. Disputed: player_2 said their checks on player_1 read Not suspicious and they would not vote player_1. player_7 said the Necromancer's attack and healer save fit a power role. player_6 said the block story explains the missing follow.
[Day 3] player_6, player_7, player_1 → player_4 (revealed chanteuse, killed night 3): player_6 said player_4 voted player_1 on day 2 without a reason. player_7 wanted player_4 to explain and asked for a concrete check on player_4's night 2. player_1 said three day 2 voters gave no reasons. Defense: player_4 said they voted player_1 because the trailseer claim rested on one follow and an uncheckable block. player_4 said they are not claiming a power role and asked what evidence would change minds. Disputed: player_5 and player_10 gave the same reason for their day 2 votes as player_4.
[Day 3] player_6, player_8 (revealed speculator, killed night 4), player_1 → player_5: player_6 said player_5 voted player_1 on day 2 without a reason. player_8 said player_5 voted without a reason. player_1 said three day 2 voters gave no reasons. Defense: player_5 said they voted player_1 for the untestable night 1 follow and night 2 block. player_5 said that case is thin and they want a real read before a vote.
[Day 3] player_8 (revealed speculator, killed night 4), player_7, player_1 → player_10 (revealed illusionist, voted out day 4): player_8 said player_10 voted player_1 on day 2 without a reason and asked what they saw. player_7 wanted to hear from player_10. player_1 said three day 2 voters gave no reasons. Defense: player_10 said they voted player_1 with no strong reason, the same as player_4's. player_10 corrected an earlier claim that they abstained and said they are open to player_1 being town.
[Day 4] player_1, player_6 → player_10 (revealed illusionist, voted out day 4): player_1 argued player_10 voted player_1 on day 2 with no reason and admitted a night 3 visit to player_2. player_6 made the same case, with low confidence, and said it is the clearest thing they have. Defense: player_10 admitted visiting player_2 on night 3 to learn what they knew, and voting player_1 on day 2 without strong reason; said they are not pushing anyone today.

Today's discussion so far, as the speaker saw it:
player_1: Night 4 check: my follow on player_5 saw no visits from them, and the shot on player_8 needed a visit, so player_5 isn't the reanimated shooter. That leaves player_6 or player_7 as the Necromancer. Both claims match what I can confirm, so tonight I'm following player_6 to test it.

THE LINE:
player_1, a follow on player_5 would have shown a visit to player_8 on night 4, since the shot on player_8 was a visit from someone. Saying you saw no visits doesn't fit that. Either the follow or the night 4 read is off, so which one was it?


## Response for Case 89

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-06.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 92

### s092 (key `voices-06.off:4:player_5:2`)

Speaker: player_5, during the day's discussion.

Earlier days (summary, most recent part):
ain
It's a tie between ['player_10', 'player_4', 'player_1', 'abstain']. No one is voted out this day.
[Day 3] Night of day 3: player_2 was killed by the wolves last night. Their role is hidden by an illusionist. player_4 was struck down by a sigil last night. They were a chanteuse.

-- Claims made in the day discussion (claims, not facts; a note starting "Record:" or "Rules:" is an exact check by the game master; a plan said in the day binds no one: a player may choose a different target at night) --
player_1: claimed trailseer (day 2).
  Night 1: followed player_8; says they visited no one.
  Night 2: says they tried to follow player_7 and were roleblocked.
player_2: claimed investigator (day 3).
  Night 1: checked player_7, says they read Not suspicious.
  Night 2: checked player_1, says they read Not suspicious.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
[Day 3] player_4 (revealed chanteuse, killed night 3), player_5, player_10 → player_1: player_4 argued player_1's trailseer claim rested on one night 1 follow and an unverifiable night 2 block. player_5 and player_10 said they voted on the same thin case. Defense: player_1 said a block means someone with a block visited them and the Chanteuse is alive, but could not say who. player_1 asked the day 2 voters to explain their votes. Disputed: player_2 said their checks on player_1 read Not suspicious and they would not vote player_1. player_7 said the Necromancer's attack and healer save fit a power role. player_6 said the block story explains the missing follow.
[Day 3] player_6, player_7, player_1 → player_4 (revealed chanteuse, killed night 3): player_6 said player_4 voted player_1 on day 2 without a reason. player_7 wanted player_4 to explain and asked for a concrete check on player_4's night 2. player_1 said three day 2 voters gave no reasons. Defense: player_4 said they voted player_1 because the trailseer claim rested on one follow and an uncheckable block. player_4 said they are not claiming a power role and asked what evidence would change minds. Disputed: player_5 and player_10 gave the same reason for their day 2 votes as player_4.
[Day 3] player_6, player_8, player_1 → player_5: player_6 said player_5 voted player_1 on day 2 without a reason. player_8 said player_5 voted without a reason. player_1 said three day 2 voters gave no reasons. Defense: player_5 said they voted player_1 for the untestable night 1 follow and night 2 block. player_5 said that case is thin and they want a real read before a vote.
[Day 3] player_8, player_7, player_1 → player_10: player_8 said player_10 voted player_1 on day 2 without a reason and asked what they saw. player_7 wanted to hear from player_10. player_1 said three day 2 voters gave no reasons. Defense: player_10 said they voted player_1 with no strong reason, the same as player_4's. player_10 corrected an earlier claim that they abstained and said they are open to player_1 being town.

Today's discussion so far, as the speaker saw it:
player_6: I'm the sigilist. My sigil on player_4 last night struck them down, and the announcement confirms they were a chanteuse, so one wolf is gone. I still have one sigil and will only use it on a player who looks like they're attacking.
player_7: I'm the sentinel, and I've used both watches: on night 2 I watched player_1 and saw player_2, player_3, player_4 and player_9 come to them. On night 3 I watched player_4 and only player_6 came to them, which fits the sigil that struck player_4.
player_1: Since I'm already claimed trailseer, here's the night 3 result: I followed player_10 and they went to player_2. player_2 then died hidden, which fits an illusionist concealing the body. player_10 also said they abstained on day 2, but they voted. I'd vote player_10 today.
player_10: player_1, I won't deny that. On night 3 I went to player_2 because they were claimed investigator and I wanted to see what they knew. I didn't get anything useful from it. I did vote you on day 2 with no strong reason, same as player_4 and player_5, and I'm not pushing anyone today.
player_8: player_7's night 2 watch saw player_4 come to player_1, which is the Chanteuse's block player_1 described. That backs player_1's block story. player_7, did you see anyone else visit player_1 that night? It tells us whether the block was the only visit.
player_7: player_8, yes, I'm the sentinel. On night 2 I watched player_1 and four came: player_2, player_3, player_4 and player_9. Nobody else, so player_4's visit on player_1 was the only block visit there. That's why I think player_1's block story holds.

THE LINE:
player_7, your night 2 watch on player_1 showed four visitors, and player_1 says the block came from player_4. If player_6's sigil claim is true, player_4 was struck on night 3 while it carried the kill, so that is one wolf down. The Illusionist is the live question. I'd test player_8 and player_10 before anyone else.


## Response for Case 92

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-06.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 93

### s093 (key `voices-03.off:3:player_10:1`)

Speaker: player_10, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_6 was killed by the wolves last night. Their role is hidden by an illusionist.
[Day 2] Here's the vote result for day 2:
  player_1 voted to abstain
  player_2 voted to abstain
  player_3 voted to abstain
  player_4 voted to abstain
  player_5 voted to abstain
  player_7 voted to abstain
  player_8 voted to abstain
  player_9 voted to abstain
  player_10 voted to abstain
The town chose to abstain. No one is eliminated today.
[Day 2] Night of day 2: player_4 was killed by the wolves last night. They were a necromancer.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
No messages yet.

THE LINE:
Night 2 went through a necromancer kill, so the wolves are still active and two of us are wolves. Player_6 died hidden by an illusionist, so anyone who claims a role should say what they checked or watched. I have no new results to share yet. I'd like the investigator and sentinel to say what they've done so far, starting with whoever has checks or watches left.


## Response for Case 93

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-03.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 94

### s094 (key `voices-03.off:5:player_3:2`)

Speaker: player_3, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_6 was killed by the wolves last night. Their role is hidden by an illusionist.
[Day 2] Here's the vote result for day 2:
  player_1 voted to abstain
  player_2 voted to abstain
  player_3 voted to abstain
  player_4 voted to abstain
  player_5 voted to abstain
  player_7 voted to abstain
  player_8 voted to abstain
  player_9 voted to abstain
  player_10 voted to abstain
The town chose to abstain. No one is eliminated today.
[Day 2] Night of day 2: player_4 was killed by the wolves last night. They were a necromancer.
[Day 3] Here's the vote result for day 3:
  player_1 voted to abstain
  player_2 voted to abstain
  player_3 voted to abstain
  player_5 voted to eliminate player_3
  player_7 voted to abstain
  player_8 voted to abstain
  player_9 voted to abstain
  player_10 voted to abstain
The town chose to abstain. No one is eliminated today.
[Day 3] Night of day 3: player_10 was killed by the wolves last night. Their role is hidden by an illusionist. The Speculator has picked Town.
[Day 4] Here's the vote result for day 4:
  player_1 voted to eliminate player_5
  player_2 voted to eliminate player_5
  player_3 voted to eliminate player_5
  player_5 voted to eliminate player_3
  player_7 voted to eliminate player_5
  player_8 voted to eliminate player_5
  player_9 voted to eliminate player_3
Player player_5 has been voted out and was a illusionist.
[Day 4] Night of day 4: player_1 was killed by the wolves last night. They were a speculator.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
[Day 4] player_2, player_3, player_8 → player_5 (revealed illusionist, voted out day 4): player_2 argued player_5's day 3 vote was the only elimination vote and had no basis. player_3 asked why player_5 put them up with no reason. player_8 argued the same. Defense: player_5 said its day 3 vote was a read on player_10 with no hard information. Said it is not pushing anyone today and asked abstainers for reasons.
[Day 4] player_2, player_8 → player_7: player_2 argued player_7 abstained every day with no reason given. player_8 argued player_7 abstained three days running and should give at least one reason. Defense: player_7 said it abstained because it had nothing to go on and will not vote on a bare read. Asked player_9 to give its reason too.
[Day 4] player_2, player_8 → player_9: player_2 argued player_9 abstained every day with no reason given. player_8 argued player_9 abstained three days running and should give at least one reason. Defense: player_9 said nobody has put up anything concrete, so it will not vote on a bare read. Asked holders of night roles to state what they would have learned.

Today's discussion so far, as the speaker saw it:
player_7: I'm the Investigator. I checked player_2 on night 1 and player_3 on night 3, and both read Not suspicious, so both are clear. That leaves the surviving wolf as player_8 or player_9, and I'll use my last check on whichever one looks worse.
player_2: player_7, you say you checked me, and I'm town, so that result is fine. But a Chanteuse could claim Investigator too, and the clears would then point the table at 8 and 9. I'd like to hear from the other night roles before anyone votes on the Investigator claim.
player_8: player_7, you say you checked player_2 on night 1 and player_3 on night 3, which is two checks, and then say you'll use your last check now. That's three. Which is it? If you're really the Investigator, explain that before anyone accepts the clears. I'd vote player_7 today on that count.
player_7: player_8, that was my mistake. I checked player_2 on night 1 and player_3 on night 3, that's two checks, and both are used up. I have none left, so my 'last check' line was wrong. Both results are Not suspicious, so the wolf is 8 or 9. Player_9, you've abstained every day with no reason; what's yours?
player_9: player_7, I abstained on days 2 and 3 because nobody had a concrete case. On day 4 I voted player_3 because player_5 had pushed them on day 3 with no basis, and that made me want to test that push. Your checks: if you're the Investigator, how did the day 3 check on player_3 come about, and why did you not say so before today?

THE LINE:
I'd vote player_7 today. Its check count changed mid-argument, and it cited a check on player_3 on night 3 with a clear result, which I can't verify. If it's the Investigator, the clears on 2 and 3 can't both stand on that story. player_8 and player_9 have both asked for reasons, and I'd rather hear player_7 answer that before anyone leans on the clears.


## Response for Case 94

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-03.of", "type": "open_floor_line", "kind": _}
]
```