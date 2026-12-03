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

# Case 72

### s072 (key `voices-02.off:4:player_10:2`)

Speaker: player_10, during the day's discussion.

Earlier days (summary, most recent part):
- The game master's record (exact; it outranks anything a player or a summary says) --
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
[Day 3] Here's the vote result for day 3:
  player_1 voted to eliminate player_7
  player_3 voted to abstain
  player_5 voted to eliminate player_9
  player_6 voted to eliminate player_9
  player_7 voted to eliminate player_6
  player_9 voted to eliminate player_5
  player_10 voted to eliminate player_5
It's a tie between ['player_9', 'player_5']. No one is voted out this day.
[Day 3] Night of day 3: player_6 was killed by the wolves last night. Their role is hidden by an illusionist.

-- Claims made in the day discussion (claims, not facts; a note starting "Record:" or "Rules:" is an exact check by the game master; a plan said in the day binds no one: a player may choose a different target at night) --
player_5: claimed trailseer (day 2).
  Night 1: followed player_4; says they visited player_8 (a visit alone does not establish what they did there).
  Night 2: says they tried to follow player_9 and were roleblocked.
  Night 3: on day 3 said they planned to follow player_9.
player_4: claimed no role.
  Night 1: went to player_9.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
[Day 2] player_1, player_5, player_7 → player_4 (revealed serial killer, voted out day 2): player_5 argued a night 1 follow showed player_4 went to player_8, the stabbed player; player_1 said that contradicts player_4's player_9 visit; player_7 would vote player_4. Defense: player_4 said they visited player_9 on night 1 and nobody came to them, denied going to player_8, and refused to confirm a visit they did not make. Disputed: player_6 asked whether player_9 said who visited them and whether the follow shows other destinations; player_10 said they would not vote until one claim was checkable.
[Day 2] player_4 (revealed serial killer, voted out day 2) → player_5: player_4 argued player_5 may not be the Trailseer, or may be a wolf who targeted player_4 with a follow claim, since player_4 says their visit was to player_9. Defense: player_5 repeated that the night 1 follow showed player_4 visited only player_8, and suggested player_4 could be a wolf-side Chanteuse whose block shows as no visit.

Today's discussion so far, as the speaker saw it:
player_5: Night 3 I was roleblocked again trying to follow player_9, so that's two blocks on the same target. Someone wanted player_9 kept out of my follow, so watch who benefits from that.
player_7: Night 3 nobody attacked player_5, and the wolves went for player_6 instead, which fits player_5 being a real trailseer the pack doesn't want to hit. Whoever blocked player_5 twice is a wolf, and the blocker is likely someone who doesn't want player_9 followed. I'd vote player_9 for now unless someone can show why the blocks don't point there.
player_9: player_7, a roleblock only tells us someone was blocked, not who did it. Blocks on player_5 point at whoever is blocking, and I'm not going to explain my night. Voting me on that is a leap. If you want a real read, ask player_5 for a concrete follow result and see if the numbers line up with the blocks.
player_5: Plainly: night 1 I followed player_4 and they went to player_8. Nights 2 and 3 my follow on player_9 was roleblocked, so a wolf Chanteuse is hitting me. player_9, you say a block only shows someone blocked, but you are the one who wanted player_9 kept out of the follow. Vote player_9 for now unless you give a real reason.
player_9: player_5, you're asking me to be the answer to your block, but a roleblock only says someone was blocked, not who did it. I won't say where I went at night. If your follow is real, pick the next target you follow and post exactly where they went, then we can check whether the blocks line up with anyone.

THE LINE:
player_7, your block argument points at player_9 only if the blocker is a wolf who wants the follow stopped. Player_5 has a follow on player_9 blocked twice, so a concrete test: player_5, post your night 1 follow result and name the next target you follow, so we can see whether the blocks match anyone's stated night.


## Response for Case 72

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-02.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 75

### s075 (key `voices-04.off:4:player_2:2`)

Speaker: player_2, during the day's discussion.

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
[Day 3] Here's the vote result for day 3:
  player_2 voted to eliminate player_4
  player_3 voted to abstain
  player_4 voted to eliminate player_9
  player_5 voted to eliminate player_9
  player_6 voted to eliminate player_9
  player_7 voted to abstain
  player_8 voted to abstain
  player_9 voted to abstain
The town chose to abstain. No one is eliminated today.
[Day 3] Night of day 3: player_5 was attacked by the wolves and the serial killer but was saved by the healer!

-- Claims made in the day discussion (claims, not facts; a note starting "Record:" or "Rules:" is an exact check by the game master; a plan said in the day binds no one: a player may choose a different target at night) --
player_5: claimed investigator (day 3).
  Night 1: checked player_1, says they read Not suspicious.
  Night 2: checked player_3, says they read Not suspicious.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
player_9: I'm the healer, player_9. On nights 2 and 3 I protected player_5, and both nights they were saved from attacks, so that is my save and not a claim about anyone else.
player_6: player_9's healer claim fits the saves on player_5, so I'm inclined to take it at face value for now. The one thing I'd want answered is who player_8 went to on night 3, since that visit lands on the healer claimer. I'd vote player_8 today unless someone gives a better reason.
player_8: I'm the trailseer, player_8. My night 3 visit was following player_9, not a visit to anyone else. That follow saw player_9 go to player_5, which fits player_9's healer claim. Night 2 I followed player_3 and saw no visits; night 1 I followed player_10, who went to player_7.
player_7: player_8, your trail says player_10 went to player_7 on night 1, but I have no visit to report from that night. Your claim is the only source for it, so it can't be checked yet. If you're the trailseer, your night 3 follow of player_9 is the claim that matters most. I'd vote player_8 today on that, low confidence.
player_8: player_7, a roleblock fits what you saw. The chanteuse was dead by night 1 in the morning report, so if you got a 'roleblocked' message that night, that settles it. Did you?

THE LINE:
player_8, you haven't answered player_7's question. Did you actually see player_10 go to player_7 on night 1, or was that just a note you're carrying? Until that's cleared up, I'd rather not vote on a claim that can't be checked. Also, player_5 and player_9 agree on the saves, so their stories line up, which helps them both for now.


## Response for Case 75

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-04.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 77

### s077 (key `voices-04.off:2:player_3:1`)

Speaker: player_3, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_1 was killed by the wolves last night. Their role is hidden by an illusionist. player_10 was stabbed by the serial killer last night. They were a chanteuse.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
No messages yet.

THE LINE:
Night 1 hit player_1 and the serial killer took player_10, so the wolves are down to the illusionist. Nobody has said anything about what they did at night yet. I'd like the Sentinel and Trailseer to come forward if they have results, since a single watch on the right person could cut the field fast.


## Response for Case 77

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-04.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 78

### s078 (key `voices-06.off:2:player_7:1`)

Speaker: player_7, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_3 was killed by the wolves last night. They were a vigilante.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
player_1: I'm the trailseer. On night 1 I followed player_8, and they visited no one, so there's no visit to read from that. I'll follow someone else tonight and report what I see.

THE LINE:
Nothing is settled yet, so I'd like to hear from the claimed trailseer first. player_1, if your follow on player_8 gives you anything tonight, say who player_8 went to, and we can check that against the night-two kill. I'm not ready to vote on anyone without more to go on.


## Response for Case 78

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-06.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 81

### s081 (key `voices-04.on:3:player_2:2`)

Speaker: player_2, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_1 was killed by the wolves last night. Their role is hidden by an illusionist. player_10 was stabbed by the serial killer last night. They were a chanteuse.
[Day 2] Here's the vote result for day 2:
  player_2 voted to eliminate player_7
  player_3 voted to eliminate player_8
  player_4 voted to eliminate player_7
  player_5 voted to abstain
  player_6 voted to abstain
  player_7 voted to eliminate player_8
  player_8 voted to eliminate player_7
  player_9 voted to eliminate player_7
Player player_7 has been voted out and was a sigilist.
[Day 2] Night of day 2: player_8 was attacked by the wolves and the serial killer but was saved by the healer!

-- Claims made in the day discussion (claims, not facts; a note starting "Record:" or "Rules:" is an exact check by the game master; a plan said in the day binds no one: a player may choose a different target at night) --
player_8: claimed trailseer (day 2).
  Night 1: followed player_10; says they visited player_7 (a visit alone does not establish what they did there).
player_7: claimed sigilist (day 2). Record: revealed as sigilist when they were voted out on day 2, as claimed.
  Night 1: says they did not act.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
[Day 2] player_8, player_9, player_2, player_3 → player_7 (revealed sigilist, voted out day 2): player_8 claimed player_10 visited player_7 on night 1 as a block; player_9 said this conflicts with player_7's clean report and leaned toward voting player_7. Defense: player_7 said they placed nothing, visited no one, got no roleblock notice, and that a lone follow is one claim against their word. Disputed: player_5 argued that if player_8's follow is real, player_7 was blocked and so is Town. player_6 said both player_8's and player_7's accounts cannot be true.
[Day 2] player_7 (revealed sigilist, voted out day 2), player_3 → player_8: player_7 argued player_8's follow conflicts with player_7's no-block morning report, so either the follow or the report is off; player_3 said player_8's account only holds if honest. Defense: player_8 said the follow was real, that a blocked player is told so in the morning, and asked player_7 for the exact morning report wording. Disputed: player_9 argued player_7 should recheck the morning report since both accounts cannot be right; player_2 said player_8 gave a specific result naming player_7.
[Day 2] player_7 (revealed sigilist, voted out day 2) → player_9: player_7 said the players pushing against them, namely player_9, have no night 1 result of their own.

Today's discussion so far, as the speaker saw it:
player_5: I'm the investigator, and I checked player_8 last night: Not suspicious, so they're not a wolf. That's one solid read for the town to work from, and I'll keep my last check for whoever needs testing next.
player_8: Last night I followed player_9, and they went to me. I was attacked and saved, so player_9 is worth watching closely for the healer's visit.
player_4: Captain's log, day 3. Player_5 cleared player_8 as Not suspicious, and player_8 says they followed player_9. Player_9, if player_8's follow is real, you were the one who went to them, so what did you do on night 2? Answer that plainly and we can weigh both accounts.
player_9: Plainly: last night I went to player_8. That's all I'll say about my night. player_4, you're asking me to explain a night while you haven't said what you did yourself, so what was yours?

THE LINE:
The morning report says player_8 was saved by the healer on night 2. player_9 says they visited player_8 that night, which fits that save. If player_9 is the healer, player_8's follow of player_9 is consistent with the rest of the record. player_5's check on player_8 is still just one claim.


## Response for Case 81

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-04.on", "type": "open_floor_line", "kind": _}
]
```