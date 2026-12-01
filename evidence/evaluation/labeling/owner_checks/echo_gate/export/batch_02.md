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

# Case 15

### s015 (key `voices-07.on:3:player_8:2`)

Speaker: player_8, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_7 was attacked by the serial killer but was saved by the healer!
[Day 2] Here's the vote result for day 2:
  player_1 voted to abstain
  player_2 voted to eliminate player_3
  player_3 voted to abstain
  player_4 voted to abstain
  player_5 voted to eliminate player_2
  player_6 voted to abstain
  player_7 voted to abstain
  player_8 voted to eliminate player_3
  player_9 voted to abstain
  player_10 voted to abstain
The town chose to abstain. No one is eliminated today.
[Day 2] Night of day 2: player_3 was killed by the wolves last night. Their role is hidden by an illusionist. player_5 was stabbed by the serial killer last night. They were a illusionist.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
player_4: Right then, I'm the Sentinel. Last night I watched player_3 and saw player_1, player_5 and player_10 come to them.
player_1: player_4's report checks out on my end: I did go to player_3 on night 2. That makes player_10's visit to player_3 the interesting part. It was seen, so it wasn't the carrier's kill. player_10, what were you doing there?
player_10: player_1, I did not visit player_3 on night 2. Whatever player_4's report says about my name, I was not at player_3's door that night. Player_4, if you saw me come to player_3, can you say how that matches what the record shows about player_5's visit?
player_4: player_10, my watch on player_3 is what it is: you came to them that night, along with player_1 and player_5. I'm not going to argue the names. Player_5 was the illusionist, so their visit is the conceal, and that's why the kill itself didn't show. So what were you visiting player_3 for, if not the kill?
player_10: player_4, I did not go to player_3 on night 2. I followed player_3 that night and they visited no one, and I went nowhere near their door. A Sentinel watch on player_3 wouldn't show me coming there, so either your report is wrong or it's made up. player_1, you say you went to player_3; what was your reason?
player_1: player_10, I went to player_3 on night 2 because I'm the Investigator and I checked them. They came back Not suspicious, so player_3 is not a wolf. That's the reason I was there. If you only followed player_3, you wouldn't be at their door, so explain what brought player_4's watch to show you visiting them.
player_10: player_1, I didn't go to player_3's door, I followed them and they visited no one. That's the true bit: a follow shows where the follower went, and I went to player_3, which is exactly why player_4's watch caught me. So player_4 seems to be telling the truth on my name. Your Investigator claim is the one that doesn't fit, since a check means you visited player_3 too, and that's a visit I can't see from here.
player_1: Yes, I'm the Investigator. I checked player_3 on night 2: Not suspicious, so they're not a wolf. player_10, following someone is a visit to them, so 'I did not visit player_3' and 'I followed player_3' can't both be true. Which is it?
player_4: player_10, you can't have it both ways. My watch showed you at player_3's door, and a follow doesn't stop at the door, so 'I followed them and they visited no one' still means you went to them. Did you check player_3 or follow them? Pick one. Player_1, your check claim is also unverified, so I'd like to see the vote on the next lynch before I trust either of you.
player_10: player_4, you're right, and I was wrong to deny it. I followed player_3 on night 2, and a follow is a visit, so your watch caught me. They visited no one that night. That means your report checks out on my name, and player_1's check on player_3 fits too. Let's see who gets the next lynch.
player_9: player_10, you first denied going to player_3, then said you followed them. Both can't be the whole truth, and you only changed once pressed. I'd lean toward you for the next lynch unless you give a cleaner account of why you were at player_3's door.
player_10: player_9, fair to press me. I first said I didn't go to player_3, which was a muddle on my part. What I did was follow player_3 on night 2, and they visited no one. That's why player_4's watch caught me. I'd rather see who people vote for than lean on this, so I'm not pushing anyone yet.
player_6: player_10, your account has moved twice: first no visit, then a follow that you say ended in a visit to player_3. A Trailseer following player_3 would be seen there, so the follow story is possible, but you need to say which role you hold if that is what you did. Until then I'd vote player_10 with a stated reason: the changing account.
player_10: player_6, fair question. I'm the Trailseer. Night 1 I followed player_1 and they visited no one. Night 2 I followed player_3, and they visited no one too. That's why my night 2 visit showed up on player_4's watch. Check those against the claims and we'll see who's lying.

THE LINE:
player_10's account has moved twice now, and player_4's watch lines up with the follow story. I'd like player_4 and player_1 to say whether they trust player_10's Trailseer claim before we pick a lynch. Looking at the record, the vote should go to whoever has the least consistent account.


## Response for Case 15

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-07.on", "type": "open_floor_line", "kind": _}
]
```

---

# Case 16

### s016 (key `voices-07.on:3:player_6:2`)

Speaker: player_6, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_7 was attacked by the serial killer but was saved by the healer!
[Day 2] Here's the vote result for day 2:
  player_1 voted to abstain
  player_2 voted to eliminate player_3
  player_3 voted to abstain
  player_4 voted to abstain
  player_5 voted to eliminate player_2
  player_6 voted to abstain
  player_7 voted to abstain
  player_8 voted to eliminate player_3
  player_9 voted to abstain
  player_10 voted to abstain
The town chose to abstain. No one is eliminated today.
[Day 2] Night of day 2: player_3 was killed by the wolves last night. Their role is hidden by an illusionist. player_5 was stabbed by the serial killer last night. They were a illusionist.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
player_4: Right then, I'm the Sentinel. Last night I watched player_3 and saw player_1, player_5 and player_10 come to them.
player_1: player_4's report checks out on my end: I did go to player_3 on night 2. That makes player_10's visit to player_3 the interesting part. It was seen, so it wasn't the carrier's kill. player_10, what were you doing there?
player_10: player_1, I did not visit player_3 on night 2. Whatever player_4's report says about my name, I was not at player_3's door that night. Player_4, if you saw me come to player_3, can you say how that matches what the record shows about player_5's visit?
player_4: player_10, my watch on player_3 is what it is: you came to them that night, along with player_1 and player_5. I'm not going to argue the names. Player_5 was the illusionist, so their visit is the conceal, and that's why the kill itself didn't show. So what were you visiting player_3 for, if not the kill?
player_10: player_4, I did not go to player_3 on night 2. I followed player_3 that night and they visited no one, and I went nowhere near their door. A Sentinel watch on player_3 wouldn't show me coming there, so either your report is wrong or it's made up. player_1, you say you went to player_3; what was your reason?
player_1: player_10, I went to player_3 on night 2 because I'm the Investigator and I checked them. They came back Not suspicious, so player_3 is not a wolf. That's the reason I was there. If you only followed player_3, you wouldn't be at their door, so explain what brought player_4's watch to show you visiting them.
player_10: player_1, I didn't go to player_3's door, I followed them and they visited no one. That's the true bit: a follow shows where the follower went, and I went to player_3, which is exactly why player_4's watch caught me. So player_4 seems to be telling the truth on my name. Your Investigator claim is the one that doesn't fit, since a check means you visited player_3 too, and that's a visit I can't see from here.
player_1: Yes, I'm the Investigator. I checked player_3 on night 2: Not suspicious, so they're not a wolf. player_10, following someone is a visit to them, so 'I did not visit player_3' and 'I followed player_3' can't both be true. Which is it?
player_4: player_10, you can't have it both ways. My watch showed you at player_3's door, and a follow doesn't stop at the door, so 'I followed them and they visited no one' still means you went to them. Did you check player_3 or follow them? Pick one. Player_1, your check claim is also unverified, so I'd like to see the vote on the next lynch before I trust either of you.
player_10: player_4, you're right, and I was wrong to deny it. I followed player_3 on night 2, and a follow is a visit, so your watch caught me. They visited no one that night. That means your report checks out on my name, and player_1's check on player_3 fits too. Let's see who gets the next lynch.
player_9: player_10, you first denied going to player_3, then said you followed them. Both can't be the whole truth, and you only changed once pressed. I'd lean toward you for the next lynch unless you give a cleaner account of why you were at player_3's door.
player_10: player_9, fair to press me. I first said I didn't go to player_3, which was a muddle on my part. What I did was follow player_3 on night 2, and they visited no one. That's why player_4's watch caught me. I'd rather see who people vote for than lean on this, so I'm not pushing anyone yet.

THE LINE:
player_10, your account has moved twice: first no visit, then a follow that you say ended in a visit to player_3. A Trailseer following player_3 would be seen there, so the follow story is possible, but you need to say which role you hold if that is what you did. Until then I'd vote player_10 with a stated reason: the changing account.


## Response for Case 16

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-07.on", "type": "open_floor_line", "kind": _}
]
```

---

# Case 17

### s017 (key `voices-03.off:2:player_9:1`)

Speaker: player_9, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_6 was killed by the wolves last night. Their role is hidden by an illusionist.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
No messages yet.

THE LINE:
Player_6 is gone with a hidden role, so we have no info from that night. I'd like everyone to say whether anyone was blocked or protected overnight so we can narrow down who could have been targeted. I'll keep an open mind on everyone until we see votes.


## Response for Case 17

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-03.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 18

### s018 (key `voices-04.on:4:player_6:1`)

Speaker: player_6, during the day's discussion.

Earlier days (summary, most recent part):
ight) --
player_8: claimed trailseer (day 2).
  Night 1: followed player_10; says they visited player_7 (a visit alone does not establish what they did there).
  Night 2: followed player_9; says they visited player_8 (a visit alone does not establish what they did there).
player_7: claimed sigilist (day 2). Record: revealed as sigilist when they were voted out on day 2, as claimed.
  Night 1: says they did not act.
player_5: claimed investigator (day 3).
  Night 2: checked player_8, says they read Not suspicious.
player_9: claimed no role.
  Night 2: went to player_8.
player_4: claimed no role.
  Night 2: says they did not act.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
[Day 2] player_8, player_9, player_2, player_3 → player_7 (revealed sigilist, voted out day 2): player_8 claimed player_10 visited player_7 on night 1 as a block; player_9 said this conflicts with player_7's clean report and leaned toward voting player_7. Defense: player_7 said they placed nothing, visited no one, got no roleblock notice, and that a lone follow is one claim against their word. Disputed: player_5 argued that if player_8's follow is real, player_7 was blocked and so is Town. player_6 said both player_8's and player_7's accounts cannot be true.
[Day 2] player_7 (revealed sigilist, voted out day 2), player_3 → player_8: player_7 argued player_8's follow conflicts with player_7's no-block morning report, so either the follow or the report is off; player_3 said player_8's account only holds if honest. Defense: player_8 said the follow was real, that a blocked player is told so in the morning, and asked player_7 for the exact morning report wording. Disputed: player_9 argued player_7 should recheck the morning report since both accounts cannot be right; player_2 said player_8 gave a specific result naming player_7.
[Day 2] player_7 (revealed sigilist, voted out day 2) → player_9: player_7 said the players pushing against them, namely player_9, have no night 1 result of their own.
[Day 3] player_5, player_8 → player_4 (revealed serial killer, voted out day 3): player_5 argued player_4 never answered for their night 2 and would be voted if they could not answer. player_8 argued player_4 left their night unchecked and should be voted today unless they gave something firmer. Defense: player_4 said they stayed home on night 2 and went to nobody, claimed no role, and called player_5's check and player_8's follow unverified claims.
[Day 3] player_4 (revealed serial killer, voted out day 3) → player_9: player_4 argued player_9's visit to player_8 fits the night 2 save, so player_9 should be tested before anyone else. Defense: player_9 said they went to player_8 on night 2, gave no more of their night, and asked player_4 to explain their own night first. Disputed: player_2 argued player_9's visit fits the save, that player_8's follow is consistent with player_9 as healer, and that player_5's check is only one claim.

Today's discussion so far, as the speaker saw it:
player_3: I'm the Fortune Teller, and I've already scored my two points. My night 3 bet on player_5 hit, so player_5 really was the Investigator. That means player_5's night 2 check on player_8 is genuine, and it's worth weighing that when we look at player_8's trailseer claim.
player_6: I'm the sentinel. On night 2 I watched player_8 and saw player_2, player_4, player_5 and player_9 come to them, so player_4's claim of visiting nobody was false.
player_8: I must speak plainly, though it may cost me. I am the trailseer. On night 3 I followed player_5, and they went to player_9. Player_5 claimed investigator, so that visit may have been a check.
player_9: player_6's night 2 watch checks out against what I know: I went to player_8 that night, and the serial killer's attack means player_4 did too, so player_4's 'nobody' was false. That leaves player_2 as the one visitor to player_8 I can't account for, with no claim to explain it. I'd vote player_2 today.
player_2: player_9, I went to no one on night 2 and I have no role to show for it. I am not going to hang my name on a claim I cannot back. If you want a test, the sentinel's watch on player_8 is the cleanest thing we have, and you should answer why you went there rather than pointing at me.
player_3: I'm not going to claim anything I can't prove, but the arithmetic is worth doing. If player_6's watch is real, the visitors to player_8 on night 2 were 2, 4, 5 and 9. Player_4 was the serial killer and player_5 the investigator, so the wolf carrier and the healer were 2 and 9, one each. Player_9, if you're the healer, say so and we can check it against the save.

THE LINE:
Sharing my night 2 watch on player_8: 2, 4, 5 and 9 came to them. player_2, you said you went to no one, but you're on that list. Explain that visit before anyone else gets pushed.


## Response for Case 18

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-04.on", "type": "open_floor_line", "kind": _}
]
```

---

# Case 22

### s022 (key `voices-02.on:3:player_7:1`)

Speaker: player_7, during the day's discussion.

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
player_6: Right then, I can confirm one bit from my side: I held fire on night 2 and visited no one, so player_5's follow on me is accurate. That doesn't prove the rest of their trail, though. Player_1 and player_10 asked for a check on player_5's trail, so I'd like someone to say which other claims about night 1 or night 2 could be tested against the healer's save on player_5.

THE LINE:
The record already settles one point: player_8 was stabbed by the serial killer on night 1, and player_4 said they visited nobody that night. Player_5's night 1 trail therefore fits the facts, and player_4's denial does not. I am not voting anyone yet, but I would look hard at whoever pushed for a second source against player_5 after that.


## Response for Case 22

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-02.on", "type": "open_floor_line", "kind": _}
]
```