/** How a track is written. A track turns a bar number and the heat of the fight into notes. */
import type { Rng } from '../../core/rng.ts';
import type { InstId } from '../instruments.ts';

export interface Note {
  /** Start in beats from the bar line. */
  readonly at: number;
  readonly i: InstId;
  /** MIDI note. Drums leave it out. */
  readonly m?: number;
  readonly g: number;
  /** Length in beats. Without it the sample rings out. */
  readonly d?: number;
  /** Starts this many semitones away and slides to the note, as a guqin player does. */
  readonly slide?: number;
  /** Slow left hand vibrato on a long note. */
  readonly sway?: boolean;
}

export interface Bar {
  readonly n: number;
  /** 0 to 1. */
  readonly heat: number;
  readonly rnd: Rng;
  /** Random numbers that stay the same for the whole phrase of four bars, so its parts belong together. */
  readonly phrase: Rng;
}

export interface Bed {
  readonly i: InstId;
  readonly m?: number;
  readonly g: (heat: number) => number;
}

export interface Score {
  readonly bpm: number;
  readonly beats: number;
  /** Level of the whole track, so sparse and dense tracks sit where they should. */
  readonly level: number;
  /** Random timing in seconds. A solo player is loose, a war drum is tight. */
  readonly loose: number;
  /** Samples that must exist before the first bar. */
  readonly needs: readonly InstId[];
  readonly beds: readonly Bed[];
  readonly bar: (b: Bar) => readonly Note[];
}

const STEP: Readonly<Record<string, number>> = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
export const midi = (name: string): number => {
  const flat = name[1] === 'b' ? 1 : 0;
  return STEP[name[0]!]! - flat + 12 * (Number(name.slice(1 + flat)) + 1);
};

/**
 * Reads a line such as "A4:1.5 /G4:.5 ~A4:2 -:1".
 * A slash slides up into the note, a tilde sways it, and a minus rests.
 */
export const line = (i: InstId, text: string, g: number, shift = 0): Note[] => {
  let at = 0;
  return text.trim().split(/\s+/).flatMap((word) => {
    const [head, len] = word.split(':') as [string, string];
    const start = at;
    at += Number(len);
    if (head === '-') return [];
    const slide = head.startsWith('/');
    const sway = head.startsWith('~');
    const m = midi(slide || sway ? head.slice(1) : head) + shift;
    return [{ at: start, i, m, g, d: Number(len), ...(slide ? { slide: -2 } : {}), ...(sway ? { sway } : {}) }];
  });
};

/** Reads drum steps: X accent, x stroke, o ghost, dot rest. */
export const beat = (i: InstId, steps: string, g: number, step = 0.25): Note[] =>
  [...steps.replace(/\s/g, '')].flatMap((c, k) => (c === '.' ? [] : [{ at: k * step, i, g: g * (c === 'X' ? 1 : c === 'x' ? 0.66 : 0.32) }]));

/** 0 below `from`, 1 above `to`. Layers use it to enter without a jump. */
export const enter = (heat: number, from: number, to: number): number => Math.min(1, Math.max(0, (heat - from) / (to - from)));

/** Leaves out notes that a layer has turned down to almost nothing. */
export const audible = (notes: readonly Note[]): Note[] => notes.filter((n) => n.g > 0.015);
