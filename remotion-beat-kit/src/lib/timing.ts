import {Beat, Word} from '../types';

export const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9']/g, '');

/**
 * Returns the second at which this beat's animation should fire.
 * Uses the first transcript word inside the beat that matches triggerWord.
 * Falls back to the beat start so nothing ever fires at a random time.
 */
export const findTriggerSec = (words: Word[], beat: Beat): number => {
  if (!beat.triggerWord) return beat.startSec;
  const target = norm(beat.triggerWord);
  const hit = words.find(
    (w) =>
      w.start >= beat.startSec - 0.05 &&
      w.start <= beat.endSec &&
      norm(w.word) === target,
  );
  return hit ? hit.start : beat.startSec;
};
