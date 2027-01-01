'use client';

/**
 * The live theatre: a game being played, on the stage, as it happens (beat sheet §12, handoff
 * §6). This is the one place the live stage's state lives: which beat is on the stage, what
 * the right side holds, the drawer's filters and the film's tab, the seat's own card opened over
 * the stage from "your card" (it stays open while beats go by, until a tap or Esc), the seat
 * notebook's open editor (likewise, until Done, Esc, a tap outside or its seat's death), and the
 * seated human's open turn (the line being written, the drafts, what was sent). Everything
 * below it is drawn from props; the game itself comes from the session store, which the stream
 * fills.
 *
 * There is no transport. Beats play as events arrive: each new beat animates in and holds for
 * its time at normal speed, however many are queued (ruled 2026-10-01: the stage plays at
 * reading pace and lags the server), and history (a refresh, the page opened mid-game, what a
 * reconnect caught up on) lands still on the latest beat without playing anything; only a new
 * game's deal, which is always over before the page connects, plays from its first beat, and
 * on a page that watched its platform depart, the deal and everything after it play from the
 * first beat whatever the log already held. The rules are in live-state.ts; this file runs the
 * timer and talks to the server.
 *
 * A solo seat's turn (no deadline) waits for the stage: the dock opens once every beat before
 * it has played (owner, 2026-10-12). A room's turn does not: the clock runs on the request's
 * real deadline from the moment it arrives, and the beat on the stage is cut short once (the
 * rest keep their pace up to the prompt). Answers go out from whichever scene took them (the
 * dock, the ballot, the shelf room, the pack's chat) to one place here, which picks the right
 * body for the request and says what the server said.
 * A turn that runs out is answered by the seat's agent; that seat's own screen is told so
 * when its line arrives.
 *
 * After `game_over` every viewer holds the whole log, so the X-ray is on for everyone, from
 * the moment the stage reaches the ending (its first `over.*` beat; `game_over` can land while
 * the stage is still playing the last night, 2026-10-01): then the wing takes the truth, Reveal
 * and the seats' files unlock, and the ending plays to its curtain, whose way out goes to the
 * replay or back to the lobby. The replay is filed only when the engine's run ends, moments
 * after `game_over`: until the archive answers for it, the curtain says "Winding the reels…"
 * where the link will be (`useReplayFiled`, 2026-10-01). Before the ending a seated player's
 * way out is the strip's door, which asks first ("Leave the table?") and goes to the lobby;
 * in a room their agent plays on, a solo game waits for them. A viewer back from being away (a
 * dropped stream, a phone asleep, a reload: what the page caught up on lands still, so no beat
 * played it) is told once, in a notice at the foot, that they are back and what went by, the
 * seat's own death first, with the transcript opened at the first line they missed on request
 * (`AwayNotice`, owner 2026-10-11).
 *
 * Before the game, the same stage holds the waiting room: the platform (`StationScene`), drawn
 * from the room the page hands in (`room`), with the host's Lock and Depart going back out
 * through `onRoomAct`. When the host departs (or the status says the game has begun, for
 * everyone else) the train pulls out, a curtain falls on the empty platform, and it lifts on
 * the deal's first beat: one `<Stage>` throughout, so nothing remounts and nothing flashes.
 * Until the curtain is down the game's events are held back from the stage, so the deal
 * starts from its first beat behind it (beat sheet §1a).
 */
import { useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useReducer,
  useRef,
  useState,
} from 'react';
import { selectPending, useGameSession, type PacingBar } from '@/game/store';
import { serverNow, useCountdown } from '@/hooks/useCountdown';
import { useLedger } from '@/hooks/useLedger';
import { useReplayFiled } from '@/hooks/useReplayFiled';
import { draftLine, rejoinGame, submitTurn, type TurnPayload } from '@/lib/api';
import { queryKeys } from '@/lib/queryKeys';
import { departures } from '@/lib/departures';
import { ApiError } from '@/lib/request';
import { awayTold, seatToken } from '@/lib/storage';
import { foldEvents } from '@/game/foldEvents';
import { TRACKS, bedFor, lobbyBed, stingFor, type Moment } from '@/music/cues';
import { useStageMusic } from '@/music/music';
import type { DurableGameEvent, GameStatus } from '@/types/contracts';
import { isNineSeat } from '../card-text';
import { castForRoom, liveCastSize, resolveCast } from '../cast/castForGame';
import { beatsFor } from '../beats/beatsFor';
import type { SceneBeat } from '../beats/types';
import { recordLiveFrame } from '../diagnostics';
import { DEFAULT_FILTERS, packNight, wolfViewer } from '../drawer/drawer-lines';
import { useDrawerFilters } from '../drawer/use-drawer-filters';
import { SideSlot } from '../SideSlot';
import { StageMotion } from '../motion';
import { notebookForAgent, useNotebook } from '../notebook';
import { ConnectionPill } from '../instruments/ConnectionPill';
import { CardOverlay } from '../instruments/FramedCard';
import { AwayNotice, LeaveConfirm } from '../instruments/TopStrip';
import { draftRequest } from '../instruments/turn-dock';
import { isPackRole, seatNumber, winnerKey } from '../roles';
import { SCENES } from '../scenes';
import { usesNote } from '../scenes/ShelfRoomScene';
import { StationScene } from '../scenes/StationScene';
import { StationReady } from '../scenes/station-pictures';
import { CURTAIN, departMs, stationBeat, stationBeatId } from '../scenes/station';
import type {
  ActMore,
  DockInput,
  Presentation,
  RoomAct,
  RoomInput,
  SlotInput,
  TurnInput,
} from '../scenes/types';
import { packNightStep, sideOpen } from '../slot';
import { Layer, Stage } from '../Stage';
import { geometry } from '../units';
import { createFoldCache, type FoldCache } from './fold-cache';
import {
  actSent,
  awayNotice,
  curtainReplay,
  deadlineInForce,
  packWaitFor,
  historyEnd as historyEndOf,
  historyLanding,
  initialLiveState,
  initialTurnState,
  lateSpan,
  liveReducer,
  missedEvents,
  payloadFor,
  requestBefore,
  requestIsActive,
  seesXray,
  turnClock,
  turnReducer,
  type Answer,
  type LiveCtx,
} from './live-state';
import { holdFor } from './transport';
import type { FileChoice } from '../film/case-file';
import type { RecordPick } from '../film/record-model';
import styles from './LiveTheatre.module.css';

export interface LiveTheatreProps {
  /** The full uuid: the cast is drawn from it. */
  gameId: string;
  /** The status poll's latest answer: whose turns are pending, and up to where it saw. */
  status: GameStatus | undefined;
  /** The waiting room, while the status says `waiting`: the stage shows the platform. */
  room?: RoomInput;
  /** The host's Depart went through: the train leaves before the status has caught up. */
  departed?: boolean;
  /** The host's presses on the platform's ledge. */
  onRoomAct?: (act: RoomAct) => void;
  /**
   * A game for one this tab just created (`lib/departures`): it has no room, but the page opens
   * on its platform departing with the one person aboard, wearing the ticket's puppet (null:
   * the house's, known once the seat is dealt), and the deal follows as a room's does.
   */
  solo?: { character: string | null };
  /** The platform (a game for one's, a room's) has its train and country in: the page's cover may lift. */
  onPlatformReady?: () => void;
  /** "Try now" on the connection pill: reopen the stream at once. */
  onReconnect?: () => void;
}

/**
 * Where the waiting room is in its hand-off to the game: not on the stage (`off`, a page opened
 * on a game already under way, or once the deal has taken over), waiting, the train leaving,
 * the curtain falling on the empty platform, and the curtain lifting off the deal.
 */
type Platform = 'off' | 'waiting' | 'departing' | 'closing' | 'opening';

const NO_EVENTS: readonly DurableGameEvent[] = [];
const EMPTY_VIEW = foldEvents([]);

/** A game for one's platform: no room behind it, its one person aboard, the rest agents. */
function soloPlatform(places: number): RoomInput {
  return {
    name: '',
    aboard: ['You'],
    places,
    host: null,
    locked: false,
    isHost: false,
    seated: true,
    you: null,
    minAboard: 1,
    link: '',
    bare: true,
  };
}

/** The lobby: where the curtain's "Back to the lobby" and the strip's door go. */
const LOBBY = '/rooms';

/** The drawer is open by default on a screen with room for it (as the replay's). */
function defaultSlot(): Presentation['slot'] {
  if (typeof window === 'undefined') return null;
  return window.matchMedia('(max-height: 540px)').matches ? null : 'drawer';
}

/** The live count for a beat's pill: the ballots in (the vote), the acts in (the night). */
function progressFor(
  beat: SceneBeat,
  pacing: Record<string, PacingBar>,
): TurnInput['progress'] {
  // the night's count also reaches the seat's own room and the pack's, once their act is in;
  // the opening's lines written, while the round is being written (the placard over the stand)
  const night = beat.scene === 'night' || beat.scene === 'room' || beat.scene === 'pack';
  const stage =
    beat.scene === 'vote'
      ? 'day_vote'
      : night
        ? 'night'
        : beat.id === 'day.opening-prepares'
          ? 'opening'
          : null;
  const bar = stage ? pacing[`${beat.day}:${stage}`] : undefined;
  return bar ? { n: bar.done, total: bar.total } : undefined;
}

/** A 403 means the seat cookie was lost: win it back with the stored token, then try once more. */
async function asSeat<T>(gameId: string, call: () => Promise<T>): Promise<T> {
  try {
    return await call();
  } catch (err) {
    if (!(err instanceof ApiError) || !err.isSeatLost) throw err;
    const token = seatToken.get(gameId);
    if (!token) throw err;
    try {
      await rejoinGame(gameId, token);
    } catch (rejoinError) {
      // forgotten only when the server refuses it; a blip says nothing about the token
      if (rejoinError instanceof ApiError && rejoinError.refusesToken)
        seatToken.clear(gameId);
      throw rejoinError;
    }
    return call();
  }
}

// A send the network lost (or that hung) is tried again after these waits; the server's own
// answer is never retried. A retry that lands on an answer already taken comes back 409, which
// the send treats as "already answered" (2026-10-17: a vote lost on bad wifi was never re-sent).
const SEND_RETRY_MS = [2_000, 5_000, 10_000];
const SEND_TIMEOUT_MS = 15_000;

async function postTurn(gameId: string, payload: TurnPayload, seq: number): Promise<void> {
  for (let attempt = 0; ; attempt++) {
    try {
      await asSeat(gameId, () =>
        submitTurn(gameId, payload, seq, AbortSignal.timeout(SEND_TIMEOUT_MS)),
      );
      return;
    } catch (err) {
      if (err instanceof ApiError || attempt >= SEND_RETRY_MS.length) throw err;
      await new Promise((r) => setTimeout(r, SEND_RETRY_MS[attempt]));
    }
  }
}

const failure = (err: unknown) => ({
  status: err instanceof ApiError ? err.status : 0,
  // the server's own words for a refusal; a dropped connection gets plain ones
  message: err instanceof ApiError ? err.message : 'Could not reach the table. Try again.',
});

export function LiveTheatre({
  gameId,
  status,
  room,
  departed = false,
  onRoomAct,
  solo,
  onPlatformReady,
  onReconnect,
}: LiveTheatreProps) {
  const queryClient = useQueryClient();
  const storeGame = useGameSession((s) => s.gameId);
  const storeEvents = useGameSession((s) => s.events);
  const view = useGameSession((s) => s.view);
  const liveSeqs = useGameSession((s) => s.liveSeqs);
  const caughtUpTo = useGameSession((s) => s.caughtUpTo);
  const liveBefore = useGameSession((s) => s.liveBefore);
  const pacing = useGameSession((s) => s.pacing);
  const turnDeadline = useGameSession((s) => s.turnDeadline);
  const packTurn = useGameSession((s) => s.packTurn);
  const connection = useGameSession((s) => s.connection);
  const clearPending = useGameSession((s) => s.clearPending);

  // --- the waiting room, and its hand-off to the deal -------------------------------
  // a game for one is begun already, so its platform departs at once (`begun`, below)
  const [soloRoom] = useState(() =>
    solo && !room ? soloPlatform(status?.cast?.length || 10) : undefined,
  );
  const [platform, setPlatform] = useState<Platform>(() =>
    room || soloRoom ? 'waiting' : 'off',
  );
  const [curtainDown, setCurtainDown] = useState(false);
  // the room as it last was: the train leaves with the people who were aboard
  const [heldRoom, setHeldRoom] = useState(room ?? soloRoom);
  useEffect(() => {
    if (room) setHeldRoom(room);
  }, [room]);
  // what the platform first showed lands still; after that, what changes on it moves
  const [platformSeen, setPlatformSeen] = useState(false);
  // the train left on this page: the deal, and whatever followed it, play from the first beat
  const [departedHere, setDepartedHere] = useState(false);
  useEffect(() => {
    if (platform !== 'off') setPlatformSeen(true);
    if (platform === 'departing') setDepartedHere(true);
    // a game for one's train has left: a reload from here lands on the game, never departs again
    if (platform === 'closing' && solo) departures.forget(gameId);
  }, [platform, solo, gameId]);
  const begun = status !== undefined && status.state !== 'waiting';
  // the train leaves once its picture is there: a game for one's platform is new to the page
  const [stationReady, setStationReady] = useState(false);
  const onStationReady = useCallback(() => setStationReady(true), []);
  // until then a game for one's platform is under the page's cover (the house's loading picture)
  useEffect(() => {
    if (stationReady) onPlatformReady?.();
  }, [stationReady, onPlatformReady]);
  useEffect(() => {
    if (platform === 'waiting' && (departed || begun) && stationReady)
      setPlatform('departing');
  }, [platform, departed, begun, stationReady]);
  useEffect(() => {
    const after = (ms: number, then: () => void) => {
      const t = setTimeout(then, ms);
      return () => clearTimeout(t);
    };
    if (platform === 'departing') return after(departMs(), () => setPlatform('closing'));
    if (platform === 'closing')
      return after(CURTAIN.close * 1000, () => setCurtainDown(true));
    if (platform === 'opening') return after(CURTAIN.open * 1000, () => setPlatform('off'));
  }, [platform]);
  // the game reaches the stage once the curtain is down on the platform, so the deal starts
  // from its first beat behind it; a stale log from another game never reaches it
  const fed =
    platform === 'off' || platform === 'opening' || (platform === 'closing' && curtainDown);
  const events = fed && storeGame === gameId ? storeEvents : NO_EVENTS;

  const me = view.me.seat;
  // after game over the whole log is everyone's: every viewer is an observer (what the viewer
  // sees of it waits for the stage to reach the ending: `xrayShown`, below)
  const xray = view.over;
  // a waiting room wears its picks on the platform; the dealt game wears the recorded cast
  const picks =
    status?.state === 'waiting' ? JSON.stringify(status.characters ?? []) : null;
  // the table's size: the dealt roster once it is in, the room's size until then
  const seatTotal = liveCastSize(view.seats.length, status, heldRoom?.places);
  const cast = useMemo(
    () =>
      picks !== null
        ? castForRoom(JSON.parse(picks) as (string | null)[], gameId, seatTotal)
        : resolveCast(status?.cast, gameId, seatTotal),
    [picks, status?.cast, gameId, seatTotal],
  );
  const beats = useMemo(
    () => beatsFor(events, { xray, me, live: true }),
    [events, xray, me],
  );
  const historyEnd = useMemo(
    () => historyEndOf(events, liveSeqs, caughtUpTo),
    [events, liveSeqs, caughtUpTo],
  );
  // how far the log had got when the page connected (for a waiting room: when the game began,
  // which is when the stream opened): the history is all in once it gets there
  const [connectedAt, setConnectedAt] = useState<number | null>(() =>
    begun ? (status?.last_seq ?? 0) : null,
  );
  if (connectedAt === null && begun) setConnectedAt(status?.last_seq ?? 0);
  const landing = useMemo(
    () =>
      connectedAt === null
        ? 'pending'
        : historyLanding(events, historyEnd, connectedAt, departedHere),
    [events, historyEnd, connectedAt, departedHere],
  );
  // one cache while the log only grows at its end: the folds made, and the view on the stage,
  // stay as they are when an event arrives (a new cache for an insertion or another seat)
  const foldsFor = useRef<{ cache: FoldCache; me: string | null } | null>(null);
  const folds = useMemo(() => {
    const was = foldsFor.current;
    if (was && was.me === me && was.cache.grow(events)) return was.cache;
    const cache = createFoldCache(events, { mySeat: me });
    foldsFor.current = { cache, me };
    return cache;
  }, [events, me]);

  // --- the seated human's turn ---------------------------------------------------
  const pending = useGameSession(selectPending);
  const [turn, turnDispatch] = useReducer(turnReducer, initialTurnState);
  const pendingSeq = pending?.seq ?? null;
  useEffect(() => {
    if (pendingSeq !== null) turnDispatch({ type: 'open', seq: pendingSeq });
  }, [pendingSeq]);

  // when each request arrived live, in server time: the clock's whole runs from there
  const arrivals = useRef(new Map<number, number>());
  const [arrivedAt, setArrivedAt] = useState<number | null>(null);
  useEffect(() => {
    if (pendingSeq === null) return;
    if (liveSeqs.has(pendingSeq) && !arrivals.current.has(pendingSeq))
      arrivals.current.set(pendingSeq, serverNow());
    setArrivedAt(arrivals.current.get(pendingSeq) ?? null);
  }, [pendingSeq, liveSeqs]);

  const mine = turn.seq !== null && turn.seq === pendingSeq;
  // the stream's, not the request's: the server moves a seat's clock after asking
  const deadline = deadlineInForce(pending, turnDeadline);
  const countdown = useCountdown(deadline);
  const active = requestIsActive(pending, me, status) && view.me.alive && !xray;
  const open = active && mine && !turn.answered && !countdown.expired;
  useEffect(() => {
    // run out with no answer from here: the seat's agent answers it
    if (active && mine && countdown.expired && pendingSeq !== null)
      turnDispatch({ type: 'expired', seq: pendingSeq });
  }, [active, mine, countdown.expired, pendingSeq]);
  useEffect(() => {
    // it ran out here, and then the server sent a later deadline: the turn is still the seat's
    if (active && mine && turn.ranOut && deadline !== null && !countdown.expired)
      turnDispatch({ type: 'extended', seq: turn.seq! });
  }, [active, mine, turn.ranOut, turn.seq, deadline, countdown.expired]);

  const refresh = useCallback(
    () => queryClient.invalidateQueries({ queryKey: queryKeys.games.status(gameId) }),
    [queryClient, gameId],
  );

  const send = useCallback(
    async (payload: TurnPayload, seq: number) => {
      const delegated = 'delegate' in payload;
      turnDispatch({ type: 'sending', seq });
      try {
        await postTurn(gameId, payload, seq);
        turnDispatch({ type: 'sent', seq, delegated });
        clearPending(seq);
      } catch (err) {
        const f = failure(err);
        turnDispatch({ type: 'send-failed', seq, ...f });
        // already answered (by the agent on the deadline, or a second press): let it go
        if (f.status === 409) clearPending(seq);
      } finally {
        refresh();
      }
    },
    [gameId, clearPending, refresh],
  );

  const answer = useCallback(
    (a: Answer) => {
      if (!pending || !mine || turn.answered || turn.sending) return;
      const payload = payloadFor(pending, a);
      if (payload) void send(payload, pending.seq);
    },
    [pending, mine, turn.answered, turn.sending, send],
  );
  const onSay = useCallback((text: string) => answer({ say: text }), [answer]);
  const onAct = useCallback(
    (target: string | null, more?: ActMore) => answer({ act: target, ...more }),
    [answer],
  );
  const onDelegate = useCallback(() => answer({ delegate: true }), [answer]);

  // The seat notebook goes with a draft only while "Use my seat notes" is ticked; a dead
  // seat's role guess is dropped, as the rail drops it; the player's own file is their claims.
  const book = useNotebook(me ? gameId : null);
  const notebook = useMemo(
    () =>
      notebookForAgent(
        book,
        (n) => !view.alive.includes(`player_${n}`),
        me ? seatNumber(me) : null,
      ),
    [book, view.alive, me],
  );
  const onDraft = useCallback(
    // the seat's own agent writes its line; the notes steer it and revise the line in the box
    async (notes: string, current: string) => {
      if (pendingSeq === null) return;
      const seq = pendingSeq;
      turnDispatch({ type: 'drafting', seq });
      const body = {
        ...draftRequest(notes, current, notebook, turn.shareNotebook),
        question_seq: seq,
      };
      try {
        const r = await asSeat(gameId, () => draftLine(gameId, body));
        turnDispatch({
          type: 'drafted',
          seq,
          draft: r.draft,
          draftsLeft: r.drafts_left,
        });
      } catch (err) {
        const f = failure(err);
        turnDispatch({ type: 'draft-failed', seq, ...f });
        if (f.status === 409) refresh();
      }
    },
    [gameId, pendingSeq, refresh, turn.shareNotebook, notebook],
  );

  // --- the stage -----------------------------------------------------------------
  const rolesLanded = Object.keys(view.xray.roles).length > 0;
  const openPrompt = open ? pendingSeq : null;
  const byAgent = turn.byAgent;
  // a room's prompt is on the clock and cuts the stage short; a solo one waits for it
  const onClock = open && deadline !== null;
  const ctx = useMemo(
    (): LiveCtx => ({ me, rolesLanded, openPrompt, byAgent, onClock }),
    [me, rolesLanded, openPrompt, byAgent, onClock],
  );
  const ctxRef = useRef(ctx);
  useEffect(() => {
    ctxRef.current = ctx;
  }, [ctx]);

  const [state, dispatch] = useReducer(liveReducer, undefined, () =>
    initialLiveState(defaultSlot()),
  );
  // every change to the log, or to what the stage may be waiting for, is a new cut
  useEffect(() => {
    dispatch({ type: 'recut', beats, historyEnd, landing, ctx });
  }, [beats, historyEnd, landing, ctx]);

  const index = state.cursor.index;
  const beat: SceneBeat | undefined = state.beats[index];
  // the X-ray as the viewer has it: on once the stage has reached the ending, not before
  const xrayShown = seesXray(state, xray);
  const holdMs = beat && state.holding ? holdFor(beat, state.speed) : null;
  useEffect(() => {
    if (holdMs === null) return;
    const step = state.step;
    const t = setTimeout(
      () => dispatch({ type: 'held', step, ctx: ctxRef.current }),
      holdMs,
    );
    return () => clearTimeout(t);
  }, [state.step, holdMs]);

  // the side slot's state that outlives a beat; the game's end is the X-ray's switch here
  const drawer = useDrawerFilters();
  // a wolf's night: the transcript opens on the pack's lines and goes at dawn (slot.ts)
  const packOpened = useRef<number | null>(null);
  const wolf = wolfViewer(view, me);
  const setFilters = drawer.setFilters;
  useEffect(() => {
    if (!beat) return;
    const step = packNightStep(beat, wolf, packOpened.current);
    if (!step) return;
    packOpened.current = step === 'open' ? beat.day : null;
    setFilters((f) =>
      step === 'open' ? packNight(f) : { ...f, show: DEFAULT_FILTERS.show },
    );
    dispatch({ type: 'pack-night', open: step === 'open' });
  }, [beat, wolf, setFilters]);
  // the seat's own card, opened over the stage from "your card": it stays open as beats go by
  const [cardOpen, setCardOpen] = useState(false);
  useEffect(() => {
    if (!cardOpen) return;
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && setCardOpen(false);
    window.addEventListener('keydown', esc);
    return () => window.removeEventListener('keydown', esc);
  }, [cardOpen]);
  const [filmTab, setFilmTab] = useState('notes');
  const [fileSeat, setFileSeat] = useState<FileChoice | null>(null);
  const [recordPick, setRecordPick] = useState<RecordPick | null>(null);
  // Keep the displayed beat separate from the server's ending in crash reports: the
  // stream can finish while this viewer is still reading earlier speeches or the vote.
  const diagnosticBeat = beat?.id ?? null;
  const diagnosticSeq = beat?.seq ?? null;
  const diagnosticSeat = fileSeat?.seat ?? null;
  useLayoutEffect(() => {
    recordLiveFrame({
      gameId,
      beat: diagnosticBeat,
      seq: diagnosticSeq,
      slot: state.slot,
      revealed: xrayShown,
      serverOver: xray,
      fileTab: filmTab,
      fileSeat: diagnosticSeat,
    });
  }, [
    gameId,
    diagnosticBeat,
    diagnosticSeq,
    state.slot,
    xrayShown,
    xray,
    filmTab,
    diagnosticSeat,
  ]);
  // the claim ledger for the file's Record (public, so from the first morning): asked again
  // each time a new day begins, which is a new morning's ledger
  const morning =
    storeGame === gameId
      ? view.timeline.reduce((m, t) => (t.phase === 'day' ? Math.max(m, t.day) : m), 0)
      : 0;
  const ledger = useLedger(gameId, morning);
  // the strip's door: "Leave the table?" is open (a seated player, until the game ends)
  const [leaving, setLeaving] = useState(false);
  // what went by while the page was away (a drop, a sleep, a reload): told once in this tab,
  // the seat's own death first; "See what happened" opens the transcript at the first of it
  const [toldHere, setToldHere] = useState(0);
  const [seek, setSeek] = useState<number | null>(null);
  const logHere = storeGame === gameId ? storeEvents : NO_EVENTS;
  const told = Math.max(toldHere, storeGame === gameId ? awayTold.get(gameId) : 0);
  const missed = useMemo(
    () =>
      missedEvents(logHere, liveSeqs, {
        liveBefore,
        seated: !!me,
        told,
        departed: departedHere,
      }),
    [logHere, liveSeqs, liveBefore, me, told, departedHere],
  );
  const away = useMemo(
    () =>
      awayNotice(view, logHere, missed, {
        turnOpen: open,
        late: lateSpan(missed, liveSeqs, liveBefore),
      }),
    [view, logHere, missed, open, liveSeqs, liveBefore],
  );
  const tellAway = useCallback(() => {
    if (!away) return;
    awayTold.mark(gameId, away.last);
    setToldHere((t) => Math.max(t, away.last));
  }, [gameId, away]);
  const seeAway = useCallback(() => {
    if (!away) return;
    tellAway();
    // every line, so the first missed one is there to open at
    drawer.setFilters({ ...drawer.filters, day: 'all', seat: null });
    setSeek(away.first);
    if (state.slot !== 'drawer') dispatch({ type: 'transcript' });
  }, [away, tellAway, drawer, state.slot]);
  const router = useRouter();
  const ahead = useMemo(
    () => (xrayShown ? folds.at(events.length) : null),
    [xrayShown, folds, events.length],
  );
  // the replay is filed when the run ends: until the archive answers for it, the curtain's way
  // to it is a plaque
  const archived = !!status?.archived;
  const answered = useReplayFiled(gameId, xray && !archived);
  const toReplay = curtainReplay(gameId, { archived, answered });
  const slotInput = useMemo(
    (): SlotInput => ({
      filters: drawer.filters,
      onFilters: drawer.setFilters,
      drawerScroll: drawer.scroll,
      drawerSeek: seek,
      filmTab,
      onFilmTab: setFilmTab,
      fileSeat,
      onFileSeat: setFileSeat,
      ledger,
      recordPick,
      onRecordPick: setRecordPick,
      onShowRecord: () => dispatch({ type: 'show-record' }),
      // the closed file's way to the thinking turn by turn (the curtain's "Watch the replay"),
      // once the replay is filed
      replayHref: toReplay.replay ?? undefined,
      ahead,
      onTranscript: () => dispatch({ type: 'transcript' }),
      // the file opens any time: until the game's end it holds the Record alone
      onFile: () => dispatch({ type: 'file' }),
      // a seat's file: the agent's after the game; until then the seated player's own on it,
      // which opens the case file as the Record does (it is theirs to see)
      onOpenFile: (seat) => {
        setFileSeat({ seat, key: null });
        dispatch(xrayShown ? { type: 'show-file', xray: true } : { type: 'show-record' });
      },
      // Reveal is locked until the stage reaches the game's end, then on for good
      revealLocked: !xrayShown,
      // a seated player's way out, until the game's end brings the curtain's
      onLeave: me && !xrayShown ? () => setLeaving(true) : undefined,
      sound: true,
    }),
    [
      drawer.filters,
      drawer.setFilters,
      drawer.scroll,
      seek,
      filmTab,
      fileSeat,
      ledger,
      recordPick,
      ahead,
      xrayShown,
      toReplay.replay,
      me,
    ],
  );

  // the "You're back" notice stands at the foot: the boxes there are not drawn meanwhile
  const liveOn = platform === 'off' || platform === 'opening';

  // --- the music (src/music/cues.ts) ----------------------------------------------
  // the waiting room plays the lobby's three in turn, from one picked for this visit; it fades
  // as the train pulls out, and from the deal on the music follows the beat on the stage
  const [lobbyStart] = useState(() => Math.floor(Math.random() * TRACKS.lobby.length));
  const moment: Moment = {
    beat: liveOn ? (beat ?? null) : null,
    winner: view.over ? winnerKey(view.winner) : null,
    fast: state.speed === 'fast',
    // the table at the beat on the stage, not the wire's: the music follows the stage
    alive: liveOn && beat ? folds.at(beat.end).alive.length : 0,
  };
  // a moment's one-shot only as its beat plays: history landing still plays none
  useStageMusic({
    bed: platform === 'waiting' && heldRoom ? lobbyBed(lobbyStart) : bedFor(moment),
    sting: stingFor(moment),
    beat: liveOn && beat ? `${index}:${beat.id}` : null,
    played: state.cursor.animate,
  });
  const awayShown = liveOn && !!beat && !!away && !leaving && !xrayShown;
  const presentation = useMemo(
    (): Presentation => ({
      xray: xrayShown,
      slot: state.slot,
      motion: state.speed,
      hud: 'live',
      cast,
      animate: state.cursor.animate,
      game: gameId,
      footHidden: awayShown,
    }),
    [xrayShown, state.slot, state.speed, cast, state.cursor.animate, gameId, awayShown],
  );

  const sceneView = useMemo(() => (beat ? folds.at(beat.end) : null), [folds, beat]);
  // What the scene is handed is kept as the same object while what it says is the same: the
  // scene host and its set are memoised, so an event, a status poll or a keystroke that changes
  // nothing on the stage redraws none of it (2026-10-15).
  const hasPending = !!pending;
  const clock = useMemo(
    () => (open && hasPending ? turnClock(deadline, arrivedAt) : null),
    [open, hasPending, deadline, arrivedAt],
  );
  const onShared = useCallback(
    (share: boolean) => turnDispatch({ type: 'share-notebook', share }),
    [],
  );
  const yourTurn = beat?.id === 'day.your-turn';
  const closed = !(open && beat?.seq === pendingSeq);
  const round = pending?.round ?? null;
  const hasNotebook = !!notebook;
  const dock = useMemo(
    (): DockInput | undefined =>
      yourTurn
        ? {
            text: turn.text,
            landed: turn.landed,
            round,
            onDraft,
            notebook: hasNotebook ? { shared: turn.shareNotebook, onShared } : undefined,
            draftsLeft: turn.draftsLeft,
            drafting: turn.drafting,
            sending: turn.sending,
            error: turn.error,
            closed,
          }
        : undefined,
    [yourTurn, turn, round, onDraft, hasNotebook, onShared, closed],
  );
  const agentSpoke =
    beat?.id === 'day.speech' && beat.subject === me && me !== null
      ? turn.byAgent.includes(requestBefore(events, beat.seq, me) ?? -1)
      : false;
  // the kill decided on the night this seat was asked for its vote (nine-seat) or, as the
  // carrier, for the kill itself (ten-seat): how that answer went in
  const votedTonight =
    beat?.id === 'pack.decided' &&
    events.some(
      (e) =>
        e.seq === turn.seq &&
        e.type === 'input_request' &&
        (e.action_kind === 'wolf_vote' || e.action_kind === 'carrier_kill') &&
        e.day === beat.day,
    );
  const onCard = useCallback(() => setCardOpen(true), []);
  // a wolf between its turns: whom the pack waits for, while the stage is on that night
  const packWait = useMemo(
    () => (beat?.day === view.day ? packWaitFor(view, packTurn, open) : null),
    [beat?.day, view, packTurn, open],
  );
  const turnInput = useMemo(
    (): TurnInput | undefined =>
      beat
        ? {
            clock: beat.liveOnly && beat.seq === pendingSeq ? clock : null,
            // the night room's plate seals once its act is in, and reopens if the send failed
            ...(beat.liveOnly && beat.seq === turn.seq ? actSent(turn) : {}),
            ...(votedTonight ? { sent: actSent(turn).sent } : {}),
            progress: progressFor(beat, pacing),
            agentSpoke,
            dock,
            onCard,
            packWait,
          }
        : undefined,
    [
      beat,
      pendingSeq,
      clock,
      turn,
      votedTonight,
      pacing,
      agentSpoke,
      dock,
      onCard,
      packWait,
    ],
  );
  const myRole = me ? (view.me.role?.role ?? null) : null;

  // the curtain is down and the deal's first beat is on the stage under it: lift it
  useEffect(() => {
    if (platform === 'closing' && curtainDown && beat) setPlatform('opening');
  }, [platform, curtainDown, beat]);

  // the step the tap answers, current before the frame is painted: a tap can never carry the
  // step before (the reducer drops a stale one)
  const stepNow = useRef(state.step);
  useLayoutEffect(() => {
    stepNow.current = state.step;
  }, [state.step]);
  const onNext = useCallback(
    () => dispatch({ type: 'held', step: stepNow.current, ctx: ctxRef.current }),
    [],
  );
  const replayAt = toReplay.replay;
  const wayOut = useMemo(() => ({ replay: replayAt, lobby: LOBBY }), [replayAt]);

  const Scene = beat ? SCENES[beat.scene] : null;
  const platformOn = platform !== 'off' && heldRoom !== undefined;
  const stationId = stationBeatId(heldRoom ?? { locked: false }, platform !== 'waiting');
  // a game for one boards its person at the first place, in the seat's puppet once it is known
  const youAt = status?.you ? seatNumber(status.you) - 1 : -1;
  const boardWith = solo?.character ?? (youAt >= 0 ? (cast[youAt] ?? null) : null);
  const stationCast = useMemo(
    () => (heldRoom?.bare ? castForRoom([boardWith], gameId, heldRoom.places) : cast),
    [heldRoom, boardWith, gameId, cast],
  );
  const stationPresentation: Presentation = {
    xray: false,
    slot: null,
    motion: 'normal',
    hud: 'live',
    cast: stationCast,
    animate: platformSeen,
  };
  // a prompt that is not the day's dock (the ballot, a night act, the pack): its plate holds the
  // hand-over, and a failed send is said under the strip
  const handOver = open && beat?.liveOnly && beat.id !== 'day.your-turn';
  return (
    <div
      className={styles.theatre}
      data-beat-index={index}
      data-beat={liveOn ? beat?.id : stationId}
      data-platform={platform}
      data-holding={state.holding}
      data-open-prompt={openPrompt ?? undefined}
    >
      <Stage fit="contain">
        {platformOn ? <StationReady onReady={onStationReady} /> : null}
        {platformOn ? (
          <StationScene
            view={EMPTY_VIEW}
            beat={stationBeat(stationId)}
            me={null}
            presentation={stationPresentation}
            room={{
              ...heldRoom,
              curtain:
                platform === 'closing'
                  ? 'closing'
                  : platform === 'opening'
                    ? 'opening'
                    : null,
            }}
            onAct={(act) => onRoomAct?.(act as RoomAct)}
          />
        ) : null}
        {liveOn && beat && sceneView && Scene ? (
          <StageMotion speed={state.speed}>
            <Scene
              view={sceneView}
              beat={beat}
              me={me}
              presentation={presentation}
              slot={slotInput}
              turn={turnInput}
              onAct={onAct}
              onSay={onSay}
              onDelegate={onDelegate}
              // a tap on the speech box: this page is read, end its hold
              onNext={onNext}
              wayOut={wayOut}
            />
            <SideSlot
              view={sceneView}
              beat={beat}
              me={me}
              presentation={presentation}
              slot={slotInput}
            />
          </StageMotion>
        ) : null}
        <Layer name="hud">
          {!beat && !platformOn ? (
            <p className={styles.waiting}>The table is being seated…</p>
          ) : null}
          {beat?.id === 'over.epilogue' ? (
            <button
              type="button"
              className={styles.onward}
              onClick={() => dispatch({ type: 'dismiss', ctx: ctxRef.current })}
            >
              Close the sheet
            </button>
          ) : null}
          {/* a prompt's failed send, in the server's words (the hand-over is each plate's own) */}
          {handOver && turn.error ? (
            <p className={styles.error} role="alert">
              {turn.error}
            </p>
          ) : null}
          {liveOn && cardOpen && me && myRole ? (
            <CardOverlay
              role={myRole}
              seat={seatNumber(me)}
              u={geometry('live', sideOpen(presentation)).u * 1.6}
              alone={isPackRole(myRole) && !view.packRoster.some((s) => s !== me)}
              note={usesNote(
                myRole,
                view.me.role?.uses ?? null,
                view.me.role?.bullets ?? null,
              )}
              onClose={() => setCardOpen(false)}
              legacy={isNineSeat(view)}
            />
          ) : null}
          {awayShown && away ? (
            <AwayNotice
              hud="live"
              side={sideOpen(presentation)}
              lines={away.lines}
              clock={clock}
              onSee={seeAway}
              onCarryOn={tellAway}
              onLeave={
                away.death
                  ? () => {
                      tellAway();
                      router.push(LOBBY);
                    }
                  : undefined
              }
            />
          ) : null}
          {liveOn && beat && leaving && me && !xrayShown ? (
            <LeaveConfirm
              hud="live"
              side={sideOpen(presentation)}
              out={!view.me.alive}
              // one human seat: the server's solo table (no seat clocks), which waits for them
              solo={(status?.human_players ?? []).length === 1}
              onStay={() => setLeaving(false)}
              onLeave={() => router.push(LOBBY)}
            />
          ) : null}
          <ConnectionPill
            connection={connection}
            // a game for one has no clocks and waits; a room's seat clock runs on the server
            table={
              !me ? 'watching' : (status?.human_players ?? []).length > 1 ? 'room' : 'solo'
            }
            onRetry={onReconnect}
          />
        </Layer>
      </Stage>
    </div>
  );
}
