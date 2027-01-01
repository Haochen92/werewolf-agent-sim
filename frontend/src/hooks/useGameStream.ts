'use client';

/**
 * The live wire: snapshot, then stream (build_plan §5).
 *
 *   1. GET /games/{id} seeds status — state, `you`, `last_seq`, deadlines.
 *   2. EventSource(/games/{id}/events?last_seq=N) carries three frame kinds: `game`
 *      (durable, folded), `pacing` (ephemeral, monotonic-max) and `deadline` (ephemeral,
 *      the latest replaces the one before: the deadline now in force for this seat's turn).
 *   3. A status poll runs alongside while the game is running. It is not redundant: a dead
 *      game task emits NO stream signal — heartbeats keep flowing and `state` stays
 *      "running" — so the poll's `error` field is the ONLY way to detect it.
 *
 * The load-bearing subtlety is the catch-up boundary. The stream replays the log from the
 * client's cursor before going live, and on a first connection that cursor is 0 — so the
 * entire history arrives through the same socket as the future. Everything at or below the
 * snapshot's `last_seq` is folded as HISTORY, in blocks of the frames that arrive together
 * (`catchUpBatch`); only what is above it counts as news and can fire a beat. Without that split, every refresh would replay the role reveal and the
 * game-over takeover for events that happened an hour ago (ux_journeys §0, D23). A reconnect
 * moves the boundary on to what it caught up on (catch-up-boundary.ts).
 *
 * When the page comes back (shown again, or back online) and the stream is not open, it is
 * reopened at once from where the page has got to, instead of waiting on the browser's own
 * retry; what it then sends is a reconnect's catch-up like any other (2026-10-11). A watch
 * reopens it too when it has been silent past the server's pings (a dead connection a phone
 * held through its sleep), or when the browser closed it for good (2026-10-15: a stream that
 * died either way left the stage frozen, and the seat's agent played its turns unseen).
 */
import { useCallback, useEffect, useRef } from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiUrl } from '@/lib/config';
import { getGameStatus } from '@/lib/api';
import { queryKeys } from '@/lib/queryKeys';
import { useGameSession } from '@/game/store';
import {
  briefDrop,
  catchUpBatch,
  catchUpBoundary,
  isBacklog,
  reopenNow,
  streamStalled,
} from './catch-up-boundary';
import { recordServerClock } from './useCountdown';
import type {
  DurableGameEvent,
  GameState,
  GameStatus,
  PhaseProgress,
  PackTurn,
  TurnDeadline,
} from '@/types/contracts';

export interface GameStream {
  status: GameStatus | undefined;
  state: GameState | undefined;
  /** Set only when the game task died; the stream cannot tell you this (D23). */
  error: string | null;
  /** Failure to obtain the status snapshot itself (404, invalid cookie, network, proxy). */
  statusError: Error | null;
  isPending: boolean;
  /** Reopen the stream now, not on the next retry ("Try now"); nothing while there is none. */
  reconnectNow: () => void;
}

export function useGameStream(gameId: string, enabled = true): GameStream {
  const hydrate = useGameSession((s) => s.hydrate);
  const applyLive = useGameSession((s) => s.applyLive);
  const applyLiveBlock = useGameSession((s) => s.applyLiveBlock);
  const applyCatchUp = useGameSession((s) => s.applyCatchUp);
  const applyPacing = useGameSession((s) => s.applyPacing);
  const applyDeadline = useGameSession((s) => s.applyDeadline);
  const applyPackTurn = useGameSession((s) => s.applyPackTurn);
  const syncPending = useGameSession((s) => s.syncPending);
  const setConnection = useGameSession((s) => s.setConnection);
  const setMySeat = useGameSession((s) => s.setMySeat);

  const {
    data,
    isPending: loading,
    isFetchedAfterMount,
    error: statusError,
  } = useQuery({
    queryKey: queryKeys.games.status(gameId),
    queryFn: () => getGameStatus(gameId),
    enabled,
    // The page reads its catch-up boundary (`last_seq`) and the server's clock from the first
    // status it holds, so that must be this visit's: a status kept from a visit a few seconds
    // ago (the cache keeps it 30 s) made everything since then play as news, at reading pace,
    // with no "You're back" (2026-10-15). Always asked again, and not used until it answers.
    refetchOnMount: 'always',
    // A waiting room has no stream, so this poll is how joiners see the roster fill and
    // the host press start: keep it quick. Once running the stream carries the game and
    // the poll is only the dead-game detector, so it can relax.
    refetchInterval: (query) => {
      const state = query.state.data?.state;
      if (state === 'waiting') return 3_000;
      return state === 'running' ? 12_000 : false;
    },
  });

  // the open stream's reopen, for "Try now"
  const tryNow = useRef<(() => void) | null>(null);
  const reconnectNow = useCallback(() => tryNow.current?.(), []);

  const status = isFetchedAfterMount ? data : undefined;
  const isPending = loading || (!isFetchedAfterMount && !statusError);

  // `you` arrives with the status, often after events have already folded.
  useEffect(() => {
    if (!status) return;
    const seat = status.you ?? null;
    recordServerClock(status.server_time);
    setMySeat(seat);
    // InputRequest owns the form shape; status owns whether that request is still current.
    // This clears historical requests after catch-up. The deadline is the stream's to send.
    syncPending(seat, status.pending_seats ?? [], status.last_seq ?? 0);
  }, [status, setMySeat, syncPending]);

  useEffect(() => {
    // No stream for a waiting room (nothing to stream yet) or an archived game (the live
    // object is gone; the row answered the poll and the page shows the ended card).
    if (!enabled || !status || status.state === 'waiting' || status.archived) return;
    if (status.awaiting_key) return; // idle until a seat holder funds it; the poll will say

    // Frozen at connect time; every seq at or below it is history, not news (until a reconnect).
    const boundary = catchUpBoundary(status.last_seq ?? 0);
    const history = catchUpBatch(applyCatchUp);
    // the events withheld until game_over arrive a frame each, below what the page holds:
    // gathered like catch-up so the reveal is not one fold and one render per event
    const backlog = catchUpBatch(applyLiveBlock);
    hydrate([], { gameId, mySeat: status.you ?? null });
    setConnection('connecting');

    // last_seq=0: we want the whole log, and the catch-up boundary above — not a cursor —
    // is what keeps the replay silent. The browser's auto-reconnect reuses this URL
    // verbatim and carries its real position in Last-Event-ID, which the server prefers.
    // A reopen of our own (below) carries the page's position in the URL instead.
    const url = apiUrl(`/games/${encodeURIComponent(gameId)}/events`);
    // when the stream last said anything: an event, a pace, the server's ping, or opening
    let heard = Date.now();
    const hear = () => {
      heard = Date.now();
    };
    // when the stream last spoke before the current drop; null while it is up
    let quietFrom: number | null = null;
    const drop = () => {
      quietFrom ??= heard;
      boundary.dropped();
    };
    const connect = (at: string): EventSource => {
      const source = new EventSource(at, { withCredentials: true });
      source.addEventListener('ping', hear);
      source.addEventListener('open', () => {
        const gone = quietFrom === null ? 0 : Date.now() - quietFrom;
        quietFrom = null;
        hear();
        setConnection('open');
        if (!boundary.resuming()) return;
        // a blip: everything past what the page holds is news
        if (briefDrop(gone)) boundary.resumed(useGameSession.getState().view.lastSeq);
        // back after a drop: ask how far the log has got; up to there is catch-up, not news
        else
          getGameStatus(gameId).then(
            (fresh) => boundary.resumed(fresh.last_seq ?? 0),
            () => boundary.resumed(useGameSession.getState().view.lastSeq),
          );
      });

      source.addEventListener('game', (message) => {
        hear();
        try {
          const event = JSON.parse(
            (message as MessageEvent<string>).data,
          ) as DurableGameEvent;
          if (boundary.isHistory(event.seq)) history.add(event);
          else if (isBacklog(event.seq, useGameSession.getState().view.lastSeq))
            backlog.add(event);
          else {
            history.flush();
            backlog.flush();
            applyLive(event);
          }
        } catch {
          // A frame we cannot parse is a wire problem, not a render problem. Dropping it
          // keeps the session alive; the status poll remains the authority on game state.
        }
      });

      source.addEventListener('pacing', (message) => {
        hear();
        try {
          applyPacing(JSON.parse((message as MessageEvent<string>).data) as PhaseProgress);
        } catch {
          /* pacing is decorative — never worth breaking a session over */
        }
      });

      source.addEventListener('deadline', (message) => {
        hear();
        try {
          applyDeadline(JSON.parse((message as MessageEvent<string>).data) as TurnDeadline);
        } catch {
          // Without it the turn shows no count and stays open; the server still keeps time.
        }
      });

      source.addEventListener('pack_turn', (message) => {
        hear();
        try {
          applyPackTurn(JSON.parse((message as MessageEvent<string>).data) as PackTurn);
        } catch {
          // Without it a waiting wolf is told only that their packmate is thinking.
        }
      });

      source.addEventListener('error', () => {
        // the browser is reopening the stream: what it resends until the fresh status is catch-up
        if (source.readyState === EventSource.CONNECTING) drop();
        // A backgrounded tab gets throttled and drops the connection; that is the browser
        // doing its job, not a fault, and surfacing it would cry wolf on every tab switch.
        if (typeof document !== 'undefined' && document.hidden) return;
        setConnection(
          source.readyState === EventSource.CONNECTING ? 'reconnecting' : 'closed',
        );
      });
      return source;
    };
    let source = connect(url);

    // Back from a sleep or a dropped network: reopen now, from the newest seq folded, rather
    // than wait for the browser's retry. Until a fresh status says how far the log has got,
    // what the new stream sends is catch-up, as after any drop. An open stream is left be,
    // unless the watch below finds it silent.
    const reopen = (force = false) => {
      if (!force && !reopenNow(source.readyState, document.hidden)) return;
      drop(); // before hear(): the gap runs from the last thing the old stream said
      hear();
      source.close();
      history.flush();
      backlog.flush();
      setConnection('reconnecting');
      const at = useGameSession.getState().view.lastSeq;
      source = connect(at > 0 ? `${url}?last_seq=${at}` : url);
    };
    const onBack = () => reopen();
    tryNow.current = () => reopen(true);
    document.addEventListener('visibilitychange', onBack);
    window.addEventListener('online', onBack);
    const watch = setInterval(() => {
      if (streamStalled(source.readyState, Date.now() - heard, document.hidden))
        reopen(true);
    }, 5000);

    return () => {
      document.removeEventListener('visibilitychange', onBack);
      window.removeEventListener('online', onBack);
      clearInterval(watch);
      tryNow.current = null;
      source.close();
      history.drop();
      backlog.drop();
      setConnection('idle');
    };
    // Reconnect when seat identity changes. Rejoin sets a NEW cookie, but an EventSource's
    // request credential is frozen at open time; keeping the anonymous source would leave a
    // recovered player on the spectator tier. Primitive dependencies avoid reconnecting on
    // every twelve-second status object refresh.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gameId, enabled, Boolean(status && status.state !== 'waiting'), status?.you]);

  return {
    status,
    state: status?.state as GameState | undefined,
    error: status?.error ?? null,
    statusError,
    isPending,
    reconnectNow,
  };
}
