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

# Case 23

### s023 (key `voices-07.off:3:player_9:1`)

Speaker: player_9, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_7 was attacked by the serial killer but was saved by the healer!
[Day 2] Here's the vote result for day 2:
  player_1 voted to abstain
  player_2 voted to abstain
  player_3 voted to abstain
  player_4 voted to abstain
  player_5 voted to eliminate player_2
  player_6 voted to abstain
  player_7 voted to abstain
  player_8 voted to eliminate player_2
  player_9 voted to abstain
  player_10 voted to eliminate player_5
The town chose to abstain. No one is eliminated today.
[Day 2] Night of day 2: player_1 was killed by the wolves last night. Their role is hidden by an illusionist. player_5 was stabbed by the serial killer last night. They were a illusionist.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
player_4: I'm the Sentinel. On night 2 I watched player_2 and saw player_10 come to them, so keep player_10 under the microscope.
player_10: I'm the Trailseer. Last night I followed player_2, and they visited player_5. player_2, what did you go to player_5 for?
player_2: Yes, I went to player_5 last night. I'm the Investigator and I checked them, and it came back Suspicious. That fits player_10's account of where I went. player_4, you saw player_10 come to me, so one of you is lying or the Trailseer is genuinely following. Who else is checking the Trailseer claim?
player_8: player_2 and player_4 both say they saw the same visit to player_10, so I'd like each of you to say whether player_10's follow claim could be checked. player_10, if you followed player_2, did you learn only where player_2 went, or anything about who came to player_2? Those answers would separate the two stories.
player_10: player_8, a follow only shows where the target went, never who came to them. So I know player_2 went to player_5 and nothing about who visited player_2. That's why player_4 seeing me come to player_2 fits: following is a visit. My night 1 follow on player_1 showed no visits.
player_2: player_8, I'm the Investigator. I checked player_5 on night 2 and it came back Suspicious. So yes, I went to player_5, which matches player_10's follow. I can't see who came to me, so I can't back up player_4's watch. I'd like to see player_4 and player_10 push their claims further.
player_4: player_8, I'm the Sentinel, and I'm claiming now. Night 1 I watched player_5 and no one came to them. Night 2 I watched player_2 and player_10 came to them. That confirms player_10 went to player_2, which fits player_10's follow account, and it also means player_2 was visited that night. I have one watch left.

THE LINE:
The three claims (player_2 check, player_4 watch, player_10 follow) fit together, so I'd test them against each other. Whoever is lying should be exposed by a second night's result. Players 3, 6 and 8 haven't pinned down a role yet, so I'd like to hear what they did on night 2.


## Response for Case 23

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-07.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 24

### s024 (key `voices-07.on:2:player_7:1`)

Speaker: player_7, during the day's discussion.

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
Agreed the save tells us little until someone with a watch or follow posts a named visitor. Suggest anyone holding a Sentinel or Trailseer result post it now, even a blank one, so we can test claims against each other rather than against silence.


## Response for Case 24

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-07.on", "type": "open_floor_line", "kind": _}
]
```

---

# Case 25

### s025 (key `voices-03.off:5:player_8:1`)

Speaker: player_8, during the day's discussion.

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

THE LINE:
player_7, you say you checked player_2 on night 1 and player_3 on night 3, which is two checks, and then say you'll use your last check now. That's three. Which is it? If you're really the Investigator, explain that before anyone accepts the clears. I'd vote player_7 today on that count.


## Response for Case 25

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-03.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 29

### s029 (key `voices-07.on:2:player_5:1`)

Speaker: player_5, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_7 was attacked by the serial killer but was saved by the healer!

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
player_3: Night 1 gave us a save on player_7, so the serial killer is active and can't be struck at night. Nobody has claimed anything yet. I'd like the Investigator, Sentinel or Trailseer to come forward with a check or watch, because one of those results is the only thing that will let us sort the table. Until then I have no vote to cast.

THE LINE:
Night 1 was a save on player_7, so whoever is holding a watch or follow should speak up with what they saw. I'd rather see a Sentinel or Trailseer claim with a named visitor than a vague 'nobody visited me'. Until someone gives a concrete result, I'm not voting on a name.


## Response for Case 29

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-07.on", "type": "open_floor_line", "kind": _}
]
```

---

# Case 30

### s030 (key `voices-03.on:5:player_4:1`)

Speaker: player_4, during the day's discussion.

Earlier days (summary, most recent part):
yer_4 had barely spoken on day 1, called it a thin read, and said they would hear player_4 out before voting again. Disputed: player_10 asked player_7 whether the vote on player_9 rests on anything beyond the same thin day-2 push.
[Day 3] player_2 → player_10: player_2 argued player_10 pushed a single day-2 lynch and asked them to explain why before a vote. Defense: player_10 said they did not push anyone on day 2 and abstained, and that the sentinel's watch on them showed no visitors on night 1. (Game record shows player_10 voted to eliminate player_1 on day 2.)
[Day 3] player_10, player_9 (revealed chanteuse, voted out day 4) → player_7: player_10 asked player_7 whether the vote on player_9 rests on more than the day-2 lynch. player_9 asked the same question about player_7's vote.
[Day 3] player_1 → player_8: player_1 asked player_8 to say whether they are the vigilante and to name the night they would shoot and why they are holding fire. Defense: player_8 said they held fire on nights 1 and 2, are not claiming yet, and need a real contradiction between two claims before shooting.
[Day 3] player_1 → player_4: player_1 argued player_4 has been targeted twice without saying anything and should answer directly. Defense: player_4 said they will not claim a role on a thin read, would not name a night they would shoot, and want someone to make a concrete claim first.
[Day 4] player_7, player_2 → player_9 (revealed chanteuse, voted out day 4): player_7 said player_9 read Suspicious on night 3, so a wolf; player_2 said that check is the only hard result and a Suspicious healer read would be strange. Defense: player_9 claimed to be the healer, protecting player_8 on night 2 and player_2 on night 3 with no attacks, and said one Suspicious read should not decide a lynch. Disputed: player_7 argued player_9's save on player_2 could not stop the night 3 kill on player_10, and only a Chanteuse or Illusionist fits that claim.
[Day 4] player_5 (revealed illusionist, killed night 4) → player_9 (revealed chanteuse, voted out day 4): player_5 argued player_9's healer claim cannot stand because player_10 was shown to be the healer; later said they spoke too quickly and nothing was announced. Defense: player_9 said player_10's role was hidden with no announced reveal, kept the healer claim, and asked player_5 for their night 1 and 2 results. Disputed: player_5 withdrew the premise, saying nothing was announced about player_10's role, and asked how saves work when no attack came.
[Day 4] player_9 (revealed chanteuse, voted out day 4) → player_7: player_9 argued that if player_7 checked them Suspicious one of them is lying, and asked why an investigator would wait until day 4 to check someone. Defense: player_7 said they checked player_9 on night 3 and got Suspicious, was blocked on night 2, and preferred a Suspicious read to a guess. Disputed: player_2 said player_7's check is the only hard result on the table, and a Suspicious read on a real healer would be strange.

Today's discussion so far, as the speaker saw it:
player_8: I'm the vigilante. I held fire on nights 1 and 2, was roleblocked on night 3, and shot player_5 on night 4. I have one bullet left.

THE LINE:
player_8, your shot on player_5 fits the record, since player_5 was an illusionist. The useful test is your bullet: if you name a target tomorrow, that target should be someone the table can check against the night results. I'd rather we follow the claims that line up with the record than chase the quiet ones.


## Response for Case 30

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-03.on", "type": "open_floor_line", "kind": _}
]
```