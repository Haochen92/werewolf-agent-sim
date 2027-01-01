/**
 * The players of the multiplayer test, each playing its own seat until the game ends.
 *
 * - `BrowserPlayer` is a person at a page: it reads what the screen asks and presses what a
 *   person would press. Each has its own browser context, so its own seat cookie. A habit
 *   (`when`) replaces its answer to one question, which is how the test makes it slow, silent,
 *   or gone.
 * - `WirePlayer` has no page: it holds the seat's event stream open and posts its answers, as a
 *   page would. Six pages more would be too much for the machine.
 *
 * Both keep what they sent (`sent`), for the test to compare with the game's record.
 */
import {
  expect,
  type Browser,
  type BrowserContext,
  type Locator,
  type Page,
} from '@playwright/test';
import { noActionWord } from '@/game/turn-words';
import type { DurableGameEvent, GameStatus, InputRequest } from '@/types/contracts';

export const SERVER = 'http://localhost:3122';

/** A clock on the screen: `0:42`. */
export const CLOCK = /(\d):(\d\d)/;

/** An answer the server took: the words said, or the seat (or no-action word) chosen. */
export interface Sent {
  seq: number;
  said?: string;
  chose?: string;
}

/** What the table agrees on beforehand, so that the game is long enough and then ends. */
export interface Plan {
  /** The seats to go, in order, all players without a page: the wolves and the vote take them. */
  outFirst: string[];
  /** Two seats everyone accuses on day 2, so that they must answer, one at a time, and then
   *  both get a last word before the vote. */
  accused: string[];
}

/** The seat a kill or a vote names: the next to go that it may take. */
const nextOut = (candidates: readonly string[], plan: Plan): string =>
  plan.outFirst.find((seat) => candidates.includes(seat)) ?? candidates[0];

/** The seat any other act names: one nobody means to attack, so that no act stops a death. */
const bystander = (candidates: readonly string[], plan: Plan): string =>
  candidates.find((seat) => !plan.outFirst.includes(seat)) ?? candidates[0];

/** What someone says in the first round of a day: on day 2, an accusation of one of the two. */
const opening = (name: string, when: string, plan: Plan): string =>
  `${name}, speak ${when}.` +
  (when === 'Day 2' ? ` I accuse ${plan.accused[name.charCodeAt(0) % 2]}.` : '');

// --- a person at a page ---------------------------------------------------------

/** What the screen asks: `speak` and `vote` by day; by night `pack` (talk) and `act`. */
export type Ask = 'speak' | 'vote' | 'pack' | 'act';

export interface Question {
  ask: Ask;
  /** The strip's big line: "Day 1", "Night 2". */
  when: string;
  /** The `seq` of the request the page has open. */
  seq: number;
  /** The box the question is asked in, with its clock. */
  panel: Locator;
}

type Habit = (question: Question) => Promise<void>;

export class BrowserPlayer {
  readonly sent: Sent[] = [];
  /** What the page or its requests reported going wrong. */
  readonly problems: string[] = [];
  seat = '';
  page!: Page;
  private gameId = '';
  private readonly habits = new Map<string, Habit>();

  private constructor(
    readonly name: string,
    private readonly context: BrowserContext,
  ) {}

  static async arrive(browser: Browser, name: string): Promise<BrowserPlayer> {
    const player = new BrowserPlayer(name, await browser.newContext());
    await player.openPage();
    return player;
  }

  /** Answer one question in another way than usual, once: `when('Day 1', 'vote', …)`. */
  when(when: string, ask: Ask, habit: Habit): void {
    this.habits.set(`${when} ${ask}`, habit);
  }

  /** The habits whose moment never came. */
  get unused(): string[] {
    return [...this.habits.keys()].map((moment) => `${this.name}: ${moment}`);
  }

  // the room

  async openRoom(): Promise<string> {
    await this.page.goto('/play/room');
    await this.page.getByLabel('Room name').fill('Ten people');
    await this.page.getByRole('button', { name: 'Open the room' }).click();
    await this.page.waitForURL(/\/games\//);
    return this.page.url().split('/games/')[1];
  }

  async board(gameId: string): Promise<void> {
    this.gameId = gameId;
    if (!this.page.url().includes(gameId)) await this.page.goto(`/games/${gameId}`);
    await this.page.getByLabel('Your name on the platform').fill(this.name);
    await this.page.getByRole('button', { name: 'Step onto the platform' }).click();
    await expect(this.page.getByRole('group', { name: 'The platform' })).toBeVisible();
  }

  async depart(): Promise<void> {
    await this.page.getByRole('button', { name: 'Depart' }).click();
  }

  // coming and going

  async closePage(): Promise<void> {
    await this.page.close();
  }

  async openPage(): Promise<void> {
    this.page = await this.context.newPage();
    this.page.on('pageerror', (e) =>
      this.problems.push(`${this.name}'s page: ${e.message}`),
    );
    this.page.on('response', (r) => {
      // at the end the page asks for the replay until it is filed: a 404 there is its answer
      const notFiledYet = r.status() === 404 && r.url().includes('/replays/');
      if (r.status() >= 400 && r.url().startsWith(SERVER) && !notFiledYet)
        this.problems.push(
          `${this.name}: ${r.status()} ${r.request().method()} ${r.url()}`,
        );
    });
    if (this.gameId) await this.page.goto(`/games/${this.gameId}`);
  }

  /** The server's snapshot for this seat, asked with the browser's own cookie. */
  async status(): Promise<GameStatus> {
    return (await this.context.request.get(`${SERVER}/games/${this.gameId}`)).json();
  }

  /** Post a line for a question as a page that has not yet heard it is over would. */
  async postLate(seq: number, message: string): Promise<number> {
    const response = await this.context.request.post(
      `${SERVER}/games/${this.gameId}/turns`,
      {
        data: { message, question_seq: seq },
      },
    );
    return response.status();
  }

  // the game

  async play(plan: Plan): Promise<void> {
    for (;;) {
      const question = await this.nextQuestion();
      if (!question) return;
      await expect(question.panel, `${this.name} can see their clock`).toContainText(CLOCK);
      const moment = `${question.when} ${question.ask}`;
      const habit = this.habits.get(moment);
      this.habits.delete(moment);
      if (habit) await habit(question);
      else await this.answer(question, plan);
    }
  }

  /** The next question on the screen, or null once the game is over. */
  async nextQuestion(): Promise<Question | null> {
    for (;;) {
      const question = await this.question();
      if (question) return question;
      const { state, error } = await this.status();
      // a game that died still says "running": only its error tells
      if (error) throw new Error(`the game died: ${error}`);
      if (state !== 'running') return null;
      await this.page.waitForTimeout(300);
    }
  }

  /** The question on the screen now, if its box is there and can be answered. */
  private async question(): Promise<Question | null> {
    const back = this.page.getByRole('alertdialog', { name: 'You’re back' });
    if (await back.isVisible()) {
      await back.getByRole('button', { name: 'Carry on' }).click();
      return null;
    }
    const seq = await this.openSeq();
    if (seq === null) return null;
    for (const [ask, panel, ready] of this.boxes()) {
      if (!(await ready.isVisible()) || !(await ready.isEnabled())) continue;
      const when = await this.page
        .getByText(/^(Day|Night) \d+$/)
        .first()
        .innerText();
      return { ask, when, seq, panel };
    }
    return null;
  }

  /** Each kind of question's box, and the button that shows it can be answered. */
  private boxes(): [Ask, Locator, Locator][] {
    const speak = this.page.locator('[data-dock="discuss"]');
    const vote = this.page.locator('[data-ballot="open"]');
    const pack = this.page.locator('form', {
      has: this.page.getByLabel('Your line to the pack'),
    });
    const act = this.page.locator('div[data-plate]:not([data-sealed])');
    return [
      ['speak', speak, speak.getByRole('button', { name: 'Pass' })],
      ['vote', vote, vote.getByRole('button', { name: 'Let my agent vote' })],
      ['pack', pack, pack.getByRole('button', { name: 'Pass' })],
      ['act', act, act.getByRole('button', { name: 'Let my agent choose' })],
    ];
  }

  private async openSeq(): Promise<number | null> {
    const open = this.page.locator('[data-open-prompt]');
    if (!(await open.count())) return null;
    return (
      Number(
        await open.getAttribute('data-open-prompt', { timeout: 1000 }).catch(() => null),
      ) || null
    );
  }

  async answer(question: Question, plan: Plan): Promise<void> {
    const { ask, when, seq } = question;
    // a line the first time each day and night, but for day 1: its lines play at reading pace
    // after the server has gone on to the night, and would keep the wolves' pages there
    const speaks =
      when !== 'Day 1' && !this.sent.some((s) => s.said?.includes(`${ask} ${when}.`));
    if ((ask === 'speak' || ask === 'pack') && speaks)
      await this.say(
        question,
        ask === 'speak' ? opening(this.name, when, plan) : `${this.name}, pack ${when}.`,
      );
    else if (ask === 'speak' || ask === 'pack')
      await question.panel.getByRole('button', { name: 'Pass' }).click();
    else if (ask === 'vote') await this.vote(question, plan);
    else await this.act(question, plan);
    await this.closed(seq);
  }

  /** Type a line and send it, then wait until the page has closed the turn. */
  async say({ ask, seq, panel }: Question, line: string): Promise<void> {
    if (ask === 'pack') {
      await panel.getByLabel('Your line to the pack').fill(line);
      await panel.getByRole('button', { name: 'Say it' }).click();
    } else {
      await panel.getByRole('button', { name: 'Write your line' }).click();
      const composer = this.page.getByRole('dialog', { name: 'Your line, full screen' });
      await composer.getByLabel('Your line', { exact: true }).fill(line);
      await composer.getByRole('button', { name: 'Send' }).click();
    }
    await this.closed(seq);
    this.sent.push({ seq, said: line });
  }

  private async vote({ seq, panel }: Question, plan: Plan): Promise<void> {
    const chose = nextOut(await seatsOf(panel.locator('button[data-seat]')), plan);
    await panel.locator(`button[data-seat="${seatNumber(chose)}"]`).click();
    await panel.locator('button[data-plate]').click();
    this.sent.push({ seq, chose });
  }

  /** Tonight's act: a seat's photo, then the plate; the plate alone when it takes no seat. */
  private async act({ seq, panel }: Question, plan: Plan): Promise<void> {
    const photos = this.page.locator('button[data-seat][aria-pressed]');
    const seats = await seatsOf(photos);
    if (seats.length) {
      const kill = (await panel.innerText()).includes('to kill');
      const chose = (kill ? nextOut : bystander)(seats, plan);
      await this.page
        .locator(`button[data-seat="${seatNumber(chose)}"][aria-pressed]`)
        .click();
      this.sent.push({ seq, chose });
    }
    await panel.getByRole('button').first().click();
  }

  /** The page has let go of the question: answered, or over. */
  async closed(seq: number): Promise<void> {
    await expect(this.page.locator(`[data-open-prompt="${seq}"]`)).toHaveCount(0);
  }
}

const seatNumber = (seat: string) => Number(seat.split('_')[1]);

const seatsOf = async (buttons: Locator): Promise<string[]> =>
  buttons.evaluateAll((all) => all.map((b) => `player_${b.getAttribute('data-seat')}`));

/** The seconds left on the clock in a box. */
export async function secondsLeft(box: Locator): Promise<number> {
  const [, minutes, seconds] = CLOCK.exec(await box.innerText()) ?? [];
  return Number(minutes) * 60 + Number(seconds);
}

// --- a player without a page ------------------------------------------------------

export class WirePlayer {
  readonly sent: Sent[] = [];
  /** Every event the server sent this seat while the game was still being played. */
  readonly seen: DurableGameEvent[] = [];
  /** The unsaved messages it was sent, by name (`pacing`, `deadline`, `pack_turn`). */
  readonly signals = new Set<string>();
  seat = '';

  private constructor(
    readonly name: string,
    private readonly url: string,
    private readonly cookie: string,
  ) {}

  static async board(gameId: string, name: string): Promise<WirePlayer> {
    const url = `${SERVER}/games/${gameId}`;
    const response = await fetch(`${url}/join`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ name }),
    });
    expect(response.status, `${name} boards`).toBe(200);
    const { token } = (await response.json()) as { token: string };
    return new WirePlayer(name, url, `seat_${gameId}=${token}`);
  }

  async status(): Promise<GameStatus> {
    return (await fetch(this.url, { headers: { cookie: this.cookie } })).json();
  }

  async play(plan: Plan): Promise<void> {
    for await (const [name, data] of this.stream()) {
      if (name !== 'game') {
        this.signals.add(name);
        continue;
      }
      const event = JSON.parse(data) as DurableGameEvent;
      this.seen.push(event);
      if (event.type === 'game_over') return;
      if (event.type === 'input_request') await this.answer(event, plan);
    }
    throw new Error(`${this.name}'s stream ended before the game did`);
  }

  /** The seat's event stream, a named message at a time. */
  private async *stream(): AsyncGenerator<[string, string]> {
    const response = await fetch(`${this.url}/events`, {
      headers: { cookie: this.cookie },
    });
    const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
    let text = '';
    for (;;) {
      const { done, value } = await reader.read();
      if (done) return;
      text += value;
      const messages = text.split('\n\n');
      text = messages.pop()!;
      for (const message of messages) {
        const name = /^event: (.*)$/m.exec(message)?.[1];
        const data = /^data: (.*)$/m.exec(message)?.[1];
        if (name && data && name !== 'ping') yield [name, data];
      }
    }
  }

  private async answer(asked: InputRequest, plan: Plan): Promise<void> {
    const answer = this.choose(asked, plan);
    const response = await fetch(`${this.url}/turns`, {
      method: 'POST',
      headers: { 'content-type': 'application/json', cookie: this.cookie },
      body: JSON.stringify({ ...answer, question_seq: asked.seq }),
    });
    expect(response.status, `${this.name}'s answer to ${asked.action_kind}`).toBe(200);
    if ('message' in answer) this.sent.push({ seq: asked.seq, said: answer.message });
    if ('target' in answer) this.sent.push({ seq: asked.seq, chose: answer.target });
  }

  /**
   * A line in each opening after day 1, and whenever a line of others asks for an answer; every
   * vote; and no night act where it may be refused.
   */
  private choose(asked: InputRequest, plan: Plan) {
    const { action_kind: kind, round, day, seq, candidates = [] } = asked;
    if (kind === 'discuss' && round === 'opening')
      return day > 1
        ? { message: opening(this.name, `Day ${day}`, plan) }
        : { pass_turn: true };
    if (kind === 'discuss')
      return round === 'proactive'
        ? { pass_turn: true }
        : { message: `${this.name} answers, ${round} ${seq}.` };
    if (kind === 'vote') return { target: nextOut(candidates, plan) };
    return { target: noActionWord(candidates) ?? bystander(candidates, plan) };
  }
}
