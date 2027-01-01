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

# Case 122

### s122 (key `voices-02.off:4:player_5:1`)

Speaker: player_5, during the day's discussion.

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

THE LINE:
Plainly: night 1 I followed player_4 and they went to player_8. Nights 2 and 3 my follow on player_9 was roleblocked, so a wolf Chanteuse is hitting me. player_9, you say a block only shows someone blocked, but you are the one who wanted player_9 kept out of the follow. Vote player_9 for now unless you give a real reason.


## Response for Case 122

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-02.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 123

### s123 (key `voices-03.on:3:player_5:1`)

Speaker: player_5, during the day's discussion.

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

THE LINE:
Good day to you all. I'd like to hear from player_10 on the lynch on player_1: what in player_1's play made it worth a vote on day 2? Since the sentinel is gone, the sentinel's night 1 watch on player_10 gives us nothing to lean on, so a direct answer would help us more than another round of general talk.


## Response for Case 123

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-03.on", "type": "open_floor_line", "kind": _}
]
```

---

# Case 124

### s124 (key `voices-07.off:2:player_6:2`)

Speaker: player_6, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_7 was attacked by the serial killer but was saved by the healer!

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
player_5: Night 1 was a healer save on player_7, so the healer is alive and that's worth protecting. I'd like the healer and any other power role to claim early. Whoever is claiming, give a target and result so we can cross-check. Nobody has any real evidence yet, so I'm waiting on the first claims before I lean on anyone.

THE LINE:
Agree the healer should come out, but I'd rather see who claims first before anyone commits. Night 1 tells us the SK hit player_7 and got stopped, so keep an eye on who's pushing hardest for an early lynch. I'm holding my info for now and will share it once there's a conflict to test against.


## Response for Case 124

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-07.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 127

### s127 (key `voices-01.off:4:player_4:1`)

Speaker: player_4, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_3 was stabbed by the serial killer last night. They were a illusionist. player_9 was killed by the wolves last night. Their role is hidden by an illusionist.
[Day 2] Here's the vote result for day 2:
  player_1 voted to abstain
  player_2 voted to abstain
  player_4 voted to abstain
  player_5 voted to abstain
  player_6 voted to abstain
  player_7 voted to abstain
  player_8 voted to abstain
  player_10 voted to abstain
The town chose to abstain. No one is eliminated today.
[Day 2] Night of day 2: player_2 was killed by the wolves last night. They were a sigilist. player_5 was stabbed by the serial killer last night. They were a chanteuse.
[Day 3] Here's the vote result for day 3:
  player_1 voted to abstain
  player_4 voted to abstain
  player_6 voted to eliminate player_1
  player_7 voted to abstain
  player_8 voted to abstain
  player_10 voted to abstain
The town chose to abstain. No one is eliminated today.
[Day 3] Night of day 3: player_6 was stabbed by the serial killer last night. They were a trailseer. The record of player_6, the trailseer: night 1, followed player_7; they visited no one; night 2, followed player_5; they visited player_2 and player_7.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
No messages yet.

THE LINE:
Both wolves are dead, so the killer left is the Serial Killer, and the record puts it among 1, 8 and 10. Before anyone votes, I'd like claims from those three, especially about who visited whom last night. A town check on any of them would narrow this quickly.


## Response for Case 127

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-01.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 131

### s131 (key `voices-04.on:4:player_9:1`)

Speaker: player_9, during the day's discussion.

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

THE LINE:
player_6's night 2 watch checks out against what I know: I went to player_8 that night, and the serial killer's attack means player_4 did too, so player_4's 'nobody' was false. That leaves player_2 as the one visitor to player_8 I can't account for, with no claim to explain it. I'd vote player_2 today.


## Response for Case 131

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-04.on", "type": "open_floor_line", "kind": _}
]
```