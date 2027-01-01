'use client';

/**
 * Whom a waiting wolf waits for (2027-01-01). The pack talks one wolf at a time and its carrier
 * names the kill alone, so a wolf between turns has nothing to do, and the first game with two
 * human wolves showed the second nothing of why. The notice names the packmate and what they are
 * doing, with their clock when they are human; the server tells that to the pack alone. An AI
 * packmate, a few seconds' wait, is only "thinking".
 */
import type { PackWaitInput } from '../scenes/types';
import { seatNumber } from '../roles';
import { CountText } from './CountText';

/** The notice's head and the line under it. */
export function packWaitWords(wait: Pick<PackWaitInput, 'seat' | 'kind'>): {
  title: string;
  line: string;
} {
  const seat = `Seat ${seatNumber(wait.seat)}`;
  if (wait.kind === 'wolf_discuss')
    return { title: `${seat} is talking to the pack`, line: 'You’re next.' };
  if (wait.kind === 'carrier_kill')
    return {
      title: `${seat} is choosing the kill`,
      line: 'You’ll see it once it’s named.',
    };
  return { title: `${seat} is thinking…`, line: 'It’s your packmate’s turn.' };
}

/** The head, its count beside it while the packmate's clock runs. */
export function PackWaitTitle({ wait }: { wait: PackWaitInput }) {
  return (
    <span data-pack-wait={wait.kind ?? 'thinking'}>
      {packWaitWords(wait).title}
      {wait.clock ? (
        <>
          {' · '}
          <CountText clock={wait.clock} />
        </>
      ) : null}
    </span>
  );
}
