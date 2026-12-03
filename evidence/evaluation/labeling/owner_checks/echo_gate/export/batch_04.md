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

# Case 31

### s031 (key `voices-04.off:5:player_3:2`)

Speaker: player_3, during the day's discussion.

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
player_2: player_9's healer claim is the only one that has stood unchallenged, and player_5's story that player_9 saved them on night 3 is something I'd like to see tested. player_6, your night 3 watch corroborated by player_8's will is the strongest piece of evidence we have, so I'd lean on that for now. Who else has a night result that can be cross-checked?
player_4: player_9's healer claim is gone with them, so nothing about player_5 can be checked against it now. player_5's check claim and player_6's watch are the two results we can test. I'd like player_5 to say what they read on player_3 and whether player_3 has a claim to back it.
player_5: As I said earlier, I checked player_3 on night 2 and they read Not suspicious. player_3 has made no role claim, so I can't add more on them. Both my checks are used, so I'm not holding anything else. player_6 and player_7 have claimed roles; their night details are the ones we can test.

THE LINE:
player_6, your night 3 watch on player_9 is the only result that's been checked, and it checks out via player_8's will. But that only confirms player_8 went to player_9, not that you're the Sentinel. player_7, you say you took no action on night 1. If you're the sigilist, a sigil on someone who didn't attack would show as no effect, so could you say who you placed one on, if anyone?


## Response for Case 31

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-04.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 33

### s033 (key `voices-07.off:2:player_3:1`)

Speaker: player_3, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_7 was attacked by the serial killer but was saved by the healer!

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
No messages yet.

THE LINE:
Nothing to go on yet, so I'll ask for claims with specifics. Night 1 the serial killer hit player_7 and the healer saved them, so the healer is somewhere in the room. Anyone who holds a night result, say what you saw and who you watched or followed. I'm not voting anyone today without a read.


## Response for Case 33

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-07.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 37

### s037 (key `voices-05.on:2:player_8:1`)

Speaker: player_8, during the day's discussion.

Earlier days (summary, most recent part):
-- The game master's record (exact; it outranks anything a player or a summary says) --
[Day 1] There is no vote on day 1, so no one voted and no one is eliminated.
[Day 1] Night of day 1: player_5 was attacked by the wolves but was saved by the healer!

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
None.

Today's discussion so far, as the speaker saw it:
player_9: I'm the trailseer, and I'll share my night 1 follow: I followed player_10, and they visited player_5, who was the wolves' target that night. player_10, what was your night 1 action?
player_10: Yes, I'm the one player_9 followed. I went to player_5 on night 1 and checked them: Not suspicious. That's all I'll say about my result for now. player_9, what did you see from player_10 on night 2 onward, and who else visited player_5 that night?
player_3: player_9, you say you followed player_10 to player_5 and player_10 says they checked player_5. Both can't be fully right if player_10 is a wolf or a town role that only checks. player_10, which of your night actions did you actually take, the check or a visit? I'd like a second Trailseer or Sentinel to confirm before we weigh either claim.
player_9: player_3, fair question. My follow on player_10 showed a visit to player_5 on night 1, and that's all I know. player_10 says it was a check; a check is a visit, so the two fit together. Whoever checked player_5 should be able to tell us if player_5 was clear. player_10, what did you learn?
player_10: player_3, my night 1 action was the check on player_5, and a check is a visit, so player_9's follow fits. player_9, you saw me go to player_5, and I went there and checked. So the Trailseer claim checks out with what I did. Anyone who wants to test it, watch how the votes line up with these reports.
player_5: player_10, you say you checked me on night 1, but player_9 saw a visit to me from you, and I was attacked that night. A wolf carrier visiting me would look exactly the same. If you're the investigator, what result would you have from the check, and does player_9's follow fit a kill as well? Whoever's claim holds, the answer needs to come from you.
player_10: player_5, yes, I'm the investigator. My night 1 check on you came back Not suspicious. player_9's follow of me to you fits that, and it would also fit a wolf visiting you, which is why I'm not claiming more than that. I've got one check left, so I'll save it until a vote or claim gives me a reason to use it.

THE LINE:
The two claims don't settle it yet. player_10, if your check on player_5 was real, you have the only Investigator result, so the question is whether a wolf claiming Investigator would have said Not suspicious. I'd like player_9 to say which night-2 follows they plan, since a follow that shows where player_10 goes tonight would test both claims at once.


## Response for Case 37

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-05.on", "type": "open_floor_line", "kind": _}
]
```

---

# Case 38

### s038 (key `voices-05.off:6:player_2:1`)

Speaker: player_2, during the day's discussion.

Earlier days (summary, most recent part):
them from attacks. Disputed: player_7 said both players cannot have saved player_9 on the same night and asked player_4 to state each night's save.
[Day 4] player_4 (revealed healer, voted out day 4) → player_7 (revealed chanteuse, killed night 4): player_4 said player_7's Healer claim is false because player_4 was the one protecting player_9 on nights 2 and 3. player_4 also said player_7 has been silent about their night. Defense: player_7 said they protected player_5 on night 1 and player_9 on nights 2 and 3. player_7 asked player_4 to say which saves they made each night. Disputed: player_8 said their night 3 watch on player_7 saw no visitors, so player_7 did not carry the night 3 kill and was not healer that night.
[Day 4] player_2, player_4 (revealed healer, voted out day 4) → player_8: player_2 said player_8's night 2 list names dead player_10 and asked for an explanation. player_4 said the list may be off because it names player_10. Defense: player_8 said dead player_10 cannot be a living visitor, so that name is the Necromancer checking player_9 through a dead Investigator's body. The other three names are real visitors. Disputed: player_1 asked that player_8's list be tested before anyone votes.
[Day 4] player_1 (revealed illusionist, voted out day 5) → player_5: player_1 said player_5's Sigilist claim is unproven. player_5 has shown no placed sigil and has not said what they did on nights 1 and 2. Defense: player_5 said they are the real Sigilist, placed no sigils so player_1's claim is false, and asked why player_1's only action was a sigil on a non-attacker. Disputed: player_7 asked both Sigilist claimants to say where their sigils went.
[Day 5] player_1 (revealed illusionist, voted out day 5), player_9 → player_5: player_1 argued player_5 claims sigilist but has not said where their night 1 or 2 sigils went. player_9 said they lean player_5 for the same reason. Defense: player_5 said they placed no sigils on nights 1 or 2, so have none to show, and both sigils are unspent. player_5 also said player_1's night 2 visit fits no real Sigilist.
[Day 5] player_5 → player_1 (revealed illusionist, voted out day 5): player_5 argued player_1's claimed night 2 sigil on player_9 is a visit that player_8's watch shows, and that a visit like that does not fit a real Sigilist. Defense: player_1 argued the night 2 visit was the sigil itself, since placing a sigil is a visit, and the sigil had no effect, matching player_8's list.
[Day 5] player_1 (revealed illusionist, voted out day 5) → player_9: player_1 said whoever is the real Trailseer should explain what player_9's night 4 follow would have shown before the block, questioning the Trailseer claim. Defense: player_9 said their night 4 follow on player_1 was roleblocked, so they learned nothing. Their night 2 follow on player_4 showed player_4 going to them, which fits a save. Disputed: player_5 argued player_9's night 1 follow matching player_10's check on player_5 is a point in player_9's favour.

Today's discussion so far, as the speaker saw it:
No messages yet.

THE LINE:
Four alive, and the necromancer is one of player_3 or player_6, so we have to get it right today. player_3 abstained twice and has never said what they did at night. I'd vote player_3 if we vote now, but I want a claim from both of them before anyone locks in.


## Response for Case 38

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-05.of", "type": "open_floor_line", "kind": _}
]
```

---

# Case 41

### s041 (key `voices-02.on:4:player_1:2`)

Speaker: player_1, during the day's discussion.

Earlier days (summary, most recent part):
 night. Their role is hidden by an illusionist.

-- Claims made in the day discussion (claims, not facts; a note starting "Record:" or "Rules:" is an exact check by the game master; a plan said in the day binds no one: a player may choose a different target at night) --
player_5: claimed trailseer (day 2).
  Night 1: followed player_4; says they visited player_8 (a visit alone does not establish what they did there).
  Night 2: followed player_6; says they visited no one.
player_4: claimed no role.
  Night 1: says they did not act.
player_6: claimed no role.
  Night 1: says they did not act.
  Night 2: says they did not act.

-- Accusations in the day discussion (a summariser's account of what players argued; claims, not facts) --
[Day 2] player_5, player_6, player_9 (revealed chanteuse, voted out day 3) → player_4 (revealed serial killer, voted out day 2): player_5 said the night 1 follow shows player_4 visited player_8, a kill, making them the top serial killer suspect. player_6 and player_9 said one of them is lying and favoured a vote. Defense: player_4 said they visited nobody on night 1, called player_5's trail one unverified claim, and asked for a second source before any vote. Disputed: player_1 and player_10 asked whether player_5 followed anyone else and wanted the trail and claim checked before voting.
[Day 3] player_9 (revealed chanteuse, voted out day 3) → player_3: player_9 argued that player_3's view that the wolves going after player_5 made the claim genuine was a leap, since a healer save fits a fake trail as well. Defense: player_3 said they called the attack only a point, not proof, agreed a save fits a true or false trail alike, and would not vote on the attack alone.
[Day 3] player_9 (revealed chanteuse, voted out day 3) → player_5: player_9 said player_5's test idea felt insincere, that a healer save is as consistent with a fake trail, and asked for player_5's night 3 follow to be tested before any vote. Defense: player_5 said night 3 has not happened yet, will follow a living player tonight and post the result tomorrow, and that the night 2 follow on player_6 stands. Disputed: player_7 said player_5's night 1 trail fits the record. player_3 said the save is consistent with a true trail and wanted a night 3 test before any vote.
[Day 3] player_7 → player_1: player_7 said whoever pushed for a second source against player_5's trail should be looked at hard, after arguing player_5's night 1 trail fits the facts. Defense: player_1 said a fair test is a new follow on a living player, that they are not voting on the night 1 trail alone, and that they are not claiming anything.
[Day 3] player_7 → player_10: player_7 said whoever pushed for a second source against player_5's trail should be looked at hard, after arguing player_5's night 1 trail fits the facts. Defense: player_10 said they want player_6's held fire and player_5's night 2 follow compared with the announced healer save, and will wait for the next trail before deciding.

Today's discussion so far, as the speaker saw it:
player_5: Night 3 I followed player_3, and they visited no one, so player_3 did not go to anyone that night. I'm still open to a fresh follow on a living player tonight if the town wants another check.
player_7: I am the healer. I protected player_5 on night 2, when the wolves attacked them and it was stopped, and again on night 3 with no attack, so the save is a fact and not just a claim.
player_6: Right then, my vote now is player_7. They claim healer, but player_3 is dead with a hidden role and could be the healer, so one of those two claims is false. Player_7 also went hard after whoever asked for a second source on player_5's trail. I'd like player_7 to explain how they know the night 3 save was needed when no attack came.
player_7: I protect one player every night without knowing whether anyone will come, so I cannot know a save is needed in advance. Night 3 was a precaution on player_5, and the report said no attack came. Night 2 was the real save. Ask me anything more and I will answer it.
player_10: I'm not voting player_7 on the basis that player_3 might have been the healer. player_3's role is hidden and they're dead, so that can't settle it. A protect on a player nobody attacked is just a precaution, and it doesn't prove a lie. player_6, what would you accept as a test of player_7's claim?
player_6: player_10, a fair test is a follow on player_7 tonight. If player_7 protects someone, that shows up, and it tests their night 3 'precaution' against a real target. I'm holding my vote until that result is in.

THE LINE:
Player_6, a follow on player_7 tells us little on its own, since a healer can protect anyone and a precaution looks the same as a real save. I'd rather test the claim that matters: whoever carries the trail. player_5 says they followed player_3 on night 3 and saw no visits, yet the wolves still reached player_3 unseen. That fits a hidden Illusionist, so I'm not voting on claims alone today.


## Response for Case 41

Rate each of the 1 items above. JSON format:
```json
[
  {"idx": 1, "key": "voices-02.on", "type": "open_floor_line", "kind": _}
]
```