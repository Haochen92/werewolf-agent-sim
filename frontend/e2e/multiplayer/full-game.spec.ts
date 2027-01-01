/**
 * Ten people play one whole game on the real server.
 *
 * Why it exists. The first game with several people (2026-12-31) crashed at the day-2 vote with
 * every other test passing. Those tests check the parts: the browser suite plays saved games
 * against a mocked API, and the server's tests have no page and few people. None had several
 * people answering one game at their own pace.
 *
 * What is real: four browsers, the page, the server, the event stream, the game graph, the seat
 * clocks and the database. What is not: the agents (a scripted model), the clocks' length (45 s,
 * and 10 s for someone away), the deal (fixed, so that both wolves and the healer are people at a
 * page), and six of the ten, who play without a page (`players.ts`).
 *
 * What it cannot show: how a real model plays or fails, anything about Safari or a real phone,
 * what the proxy in front of the live server does to a stream, and whether people understand
 * the screen.
 *
 * Why there is one. It takes minutes and has many moving parts. Each fault it can find has, or
 * should get, a small test of its own (`tests/server/test_night_answers.py`, `e2e/live.spec.ts`);
 * this one shows that the parts work together for a whole game.
 */
import { expect, test } from '@playwright/test';
import type { DurableGameEvent, EventType, ReplayGame } from '@/types/contracts';
import {
  BrowserPlayer,
  CLOCK,
  SERVER,
  WirePlayer,
  secondsLeft,
  type Plan,
} from './players';

const LATE_LINE = 'This line came too late.';

test('ten people play a whole game together when some are slow, silent, reload or leave', async ({
  browser,
  request,
}) => {
  // Arrange: one room, boarded in this order, because the order decides the deal
  const ada = await BrowserPlayer.arrive(browser, 'Ada'); // a wolf, and the host
  const bo = await BrowserPlayer.arrive(browser, 'Bo'); // the other wolf
  const cleo = await BrowserPlayer.arrive(browser, 'Cleo'); // the healer
  const dev = await BrowserPlayer.arrive(browser, 'Dev'); // the sentinel
  const atPages = [ada, bo, cleo, dev];
  const gameId = await ada.openRoom();
  for (const player of atPages) await player.board(gameId);
  const onWire: WirePlayer[] = [];
  for (const name of ['Eve', 'Fay', 'Gus', 'Hal', 'Ida', 'Jo'])
    onWire.push(await WirePlayer.board(gameId, name));
  const everyone = [...atPages, ...onWire];
  const plan: Plan = { outFirst: [], accused: [] };

  // Arrange: what goes wrong, and when
  ada.when('Day 1', 'speak', async (question) => {
    // slow: answers with under 15 seconds left, and it still counts
    await expect
      .poll(() => secondsLeft(question.panel), { timeout: 60_000 })
      .toBeLessThan(15);
    await ada.say(question, 'Ada, slow but in time.');
  });
  dev.when('Day 1', 'speak', async ({ seq }) => {
    // silent: the clock runs out, and the line sent after that is refused
    await expect(dev.page.locator(`[data-open-prompt="${seq}"]`)).toHaveCount(0, {
      timeout: 75_000,
    });
    await dev.nextQuestion();
    expect(await dev.postLate(seq, LATE_LINE)).toBe(409);
  });
  bo.when('Day 2', 'vote', async (question) => {
    // reloads: the same question is back, with its clock still running down
    const before = await secondsLeft(question.panel);
    await bo.page.reload();
    await expect(bo.page.getByText(CLOCK).first()).toBeVisible();
    const again = await bo.nextQuestion();
    expect(again).toMatchObject({ seq: question.seq, ask: 'vote' });
    expect(await secondsLeft(again!.panel)).toBeLessThanOrEqual(before);
    await bo.answer(again!, plan);
  });
  cleo.when('Night 1', 'act', async (question) => {
    // slow at night: both wolves get to talk before the healer has chosen
    const wolvesTalked = () =>
      [ada, bo].every((w) => w.sent.some((s) => s.said?.includes('pack')));
    await expect.poll(wolvesTalked, { timeout: 40_000 }).toBe(true);
    await cleo.answer(question, plan);
  });
  cleo.when('Day 2', 'speak', async ({ seq }) => {
    // leaves, and comes back to the same seat after her agent has played the turn
    await cleo.closePage();
    const tableHeardTheRound = () =>
      ofType(onWire[0].seen, 'speech').some((line) => line.day === 2);
    await expect.poll(tableHeardTheRound, { timeout: 75_000 }).toBe(true);
    await cleo.openPage();
    await expect(cleo.page.getByRole('alertdialog', { name: 'You’re back' })).toBeVisible();
    expect((await cleo.status()).you).toBe(cleo.seat);
    await cleo.closed(seq);
  });
  for (const [wolf, packmate] of [
    [ada, bo],
    [bo, ada],
  ])
    wolf.when('Night 1', 'pack', async (question) => {
      // while one wolf writes, the other is told so, with the writer's clock
      await expect(packmate.page.locator('[data-pack-wait="wolf_discuss"]')).toContainText(
        CLOCK,
        { timeout: 45_000 },
      );
      await wolf.answer(question, plan);
    });

  // Act: the train leaves, and everyone plays until the game is over
  await ada.depart();
  for (const player of everyone) {
    await expect.poll(async () => (await player.status()).you ?? '').toMatch(/^player_/);
    player.seat = (await player.status()).you!;
  }
  const [eve, fay, gus, hal, ida, jo] = onWire.map((player) => player.seat);
  plan.outFirst = [eve, ida, jo, fay, gus, hal];
  plan.accused = [ida, jo];
  await Promise.all(everyone.map((player) => player.play(plan)));

  // Assert: the game ended, past the day-2 vote, and every page reached the ending
  const record = await replayOf(gameId);
  expect(ofType(record, 'game_over')).toHaveLength(1);
  expect(ofType(record, 'vote_cast').filter((v) => v.day === 2).length).toBeGreaterThan(0);
  // the order that crashed: someone answers alone, then several together, then the vote
  const day2 = askedOnDay(record, 2).filter((round) => round !== 'proactive');
  expect(day2).toEqual(['opening', 'discussion', 'closing', 'vote']);
  for (const player of atPages)
    await expect(player.page.locator('[data-beat^="over."]')).toBeVisible({
      timeout: 180_000,
    });

  // Assert: everything that could go wrong did
  expect(atPages.flatMap((player) => player.unused)).toEqual([]);

  // Assert: each answer counts once, for its own player and its own question
  for (const player of everyone) expectAnswersToCount(record, player);
  expect(JSON.stringify(record)).not.toContain(LATE_LINE);

  // Assert: nobody was sent what only the wolves, one seat or nobody may know
  for (const player of onWire) expectNothingPrivate(player);

  // Assert: nothing failed on the way, on any page or on the server
  expect(atPages.flatMap((player) => player.problems)).toEqual([]);
  expect(await (await request.get(`${SERVER}/test/problems`)).json()).toEqual([]);
});

/** The finished game as the archive holds it: every event, in order. */
async function replayOf(gameId: string): Promise<DurableGameEvent[]> {
  let game: ReplayGame | undefined;
  await expect(async () => {
    const response = await fetch(`${SERVER}/replays/${gameId}`);
    expect(response.status).toBe(200);
    game = (await response.json()) as ReplayGame;
  }).toPass({ timeout: 30_000 });
  return game!.events;
}

const ofType = <T extends EventType>(record: readonly DurableGameEvent[], type: T) =>
  record.filter((e): e is Extract<DurableGameEvent, { type: T }> => e.type === type);

/** What the players were asked on a day, in order, each kind once. */
function askedOnDay(record: readonly DurableGameEvent[], day: number): string[] {
  const asked = ofType(record, 'input_request').filter((e) => e.day === day);
  const byDay = asked.filter(
    (e) => e.action_kind === 'discuss' || e.action_kind === 'vote',
  );
  return [...new Set(byDay.map((e) => e.round ?? e.action_kind))];
}

/**
 * Each line the player sent was said once, by them, after it was asked for; each day they have
 * one ballot, and it names whom they chose.
 */
function expectAnswersToCount(
  record: readonly DurableGameEvent[],
  { name, seat, sent }: Pick<WirePlayer, 'name' | 'seat' | 'sent'>,
): void {
  const asked = ofType(record, 'input_request').filter((e) => e.player === seat);
  const said = [
    ...ofType(record, 'speech').map((e) => ({ by: e.player, seq: e.seq, line: e.message })),
    ...ofType(record, 'wolf_message').map((e) => ({
      by: e.wolf,
      seq: e.seq,
      line: e.message,
    })),
  ];
  for (const { seq, said: line, chose } of sent) {
    const question = asked.find((e) => e.seq === seq);
    expect(question, `${name} was asked what they answered`).toBeDefined();
    if (line) {
      const times = said.filter((s) => s.line === line);
      expect(times, `"${line}" was said once`).toHaveLength(1);
      expect(times[0].by).toBe(seat);
      expect(times[0].seq).toBeGreaterThan(seq);
    }
    if (chose && question?.action_kind === 'vote') {
      const ballots = ofType(record, 'vote_cast').filter(
        (e) => e.day === question.day && e.voter === seat,
      );
      expect(
        ballots.map((b) => b.votee),
        `${name}'s ballot on day ${question.day}`,
      ).toEqual([chose]);
    }
  }
}

/** The events that, before the game ends, go to the wolves alone or to nobody. */
const HIDDEN: EventType[] = [
  'pack_roster_update',
  'wolf_message',
  'wolf_vote',
  'wolf_kill_decided',
  'roles_assigned',
  'night_action',
  'pass_marker',
  'player_reads',
  'strategy_update',
];

/** The events that go to one seat, which they name. */
const OWN: EventType[] = [
  'role_assigned',
  'input_request',
  'investigation_result',
  'night_record',
];

function expectNothingPrivate({ name, seat, seen, signals }: WirePlayer): void {
  const live = seen.filter((e) => e.type !== 'game_over');
  expect(
    live.filter((e) => HIDDEN.includes(e.type)),
    `hidden events sent to ${name}`,
  ).toEqual([]);
  const others = live.filter(
    (e) => OWN.includes(e.type) && 'player' in e && e.player !== seat,
  );
  expect(others, `another seat's events sent to ${name}`).toEqual([]);
  expect([...signals], `whose turn it is in the pack, told to ${name}`).not.toContain(
    'pack_turn',
  );
}
