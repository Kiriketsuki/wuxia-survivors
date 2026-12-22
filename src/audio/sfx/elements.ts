/** Weather, water, strings and stars: the voices of the elements. */
import { drive, flat, glide, Noise, noise, perc, ring, space, swell, times, tone, tremble } from '../dsp.ts';
import type { Curve } from '../dsp.ts';
import { bronze, guqin, hz, jade, wood } from '../kit.ts';
import type { Recipe } from './recipe.ts';

const bell: Recipe = {
  len: 1.4, level: -14.5, tail: 0.5,
  *make(o) {
    yield* bronze(o, 0, hz(62), 1, 0.62, 0.9, 101);
    yield* wood(o, 0, 330, 0.5, 0.014, 103);
  },
};

const thunder: Recipe = {
  len: 1.05, level: -14, tail: 0.4,
  *make(o) {
    const r = new Noise(111);
    // The bolt is a ragged row of snaps.
    for (let i = 0; i < 13; i++) {
      const at = 0.11 * Math.pow(i / 13, 1.4) + r.range(0, 0.008);
      yield* noise(o, at, 0.05, perc(0.0005, r.range(0.005, 0.018), 2.4 * (1 - i / 18)), flat(r.range(2200, 7000)), 0.6, 'bp', 112 + i);
    }
    const roll: Curve = (t) => 0.55 + 0.45 * Math.sin(t * 37 + 3 * Math.sin(t * 11));
    yield* noise(o, 0.03, 1, times(perc(0.02, 0.24, 2.4), roll), glide([0, 1800], [0.18, 620], [0.9, 200]), 0.7, 'lp', 131);
    yield* tone(o, 0.02, 0.5, perc(0.004, 0.08, 0.5), glide([0, 150], [0.2, 60]));
    yield* drive(o, 1.4);
  },
};

const fire: Recipe = {
  len: 0.75, level: -16, tail: 0.4,
  *make(o) {
    const lick = times(tremble(23, 0.32), tremble(37, 0.25, 1));
    yield* noise(o, 0, 0.72, times(swell(0.07, 0.05, 0.55, 1.3), lick), glide([0, 320], [0.09, 1500], [0.7, 480]), 0.8, 'lp', 141);
    yield* noise(o, 0.02, 0.5, times(swell(0.06, 0.02, 0.4, 0.4), lick), glide([0, 900], [0.1, 2600], [0.5, 1200]), 0.9, 'bp', 143);
    yield* tone(o, 0, 0.3, swell(0.03, 0, 0.24, 0.35), glide([0, 62], [0.08, 125], [0.28, 58]));
    const r = new Noise(145);
    for (let i = 0; i < 26; i++) {
      const at = 0.06 + 0.52 * r.range(0, 1);
      yield* noise(o, at, 0.02, perc(0.0005, r.range(0.0015, 0.005), r.range(0.8, 2.6)), flat(r.range(1800, 5200)), 1.4, 'bp', 150 + i);
    }
  },
};

const ice: Recipe = {
  len: 0.8, level: -16.5, tail: 0.4,
  *make(o) {
    const r = new Noise(171);
    // Crystals race outwards: dense at first, then thin.
    for (let i = 0; i < 26; i++) {
      const at = 0.4 * Math.pow(i / 26, 1.7);
      yield* ring(o, at, [[r.range(2700, 7600), 0.3 * (1 - i / 34), r.range(0.012, 0.06)]]);
    }
    yield* jade(o, 0.01, hz(93), 0.6, 0.17);
    yield* jade(o, 0.07, hz(100), 0.42, 0.15);
    yield* noise(o, 0, 0.14, times(perc(0.001, 0.03, 0.9), tremble(170, 0.8)), flat(4600), 0.9, 'bp', 173);
    yield* noise(o, 0.03, 0.6, swell(0.1, 0, 0.45, 0.13), glide([0, 9000], [0.5, 5200]), 0.8, 'bp', 175);
  },
};

const wind: Recipe = {
  len: 0.85, level: -18.5, tail: 0.35,
  *make(o) {
    const path = glide([0, 330], [0.3, 980], [0.55, 640], [0.82, 380]);
    yield* noise(o, 0, 0.84, swell(0.28, 0.06, 0.48, 1), path, 2.4, 'bp', 181);
    yield* noise(o, 0.03, 0.76, swell(0.3, 0, 0.42, 1.3), (t) => path(t) * 2.02, 11, 'bp', 183);
    yield* noise(o, 0, 0.8, swell(0.3, 0, 0.45, 0.3), flat(260), 0.8, 'lp', 185);
  },
};

const water: Recipe = {
  len: 0.7, level: -17.5, tail: 0.3,
  *make(o) {
    const r = new Noise(191);
    yield* noise(o, 0, 0.5, perc(0.02, 0.085, 0.8), glide([0, 700], [0.06, 1900], [0.4, 600]), 1, 'bp', 193);
    // A bubble is a short sine that rises while it shrinks.
    for (let i = 0; i < 20; i++) {
      const at = 0.02 + 0.5 * Math.pow(r.range(0, 1), 1.3);
      const f = r.range(420, 1500);
      yield* tone(o, at, 0.09, perc(0.005, r.range(0.01, 0.026), r.range(0.15, 0.42) * (1.1 - at)), glide([0, f], [0.07, f * r.range(1.3, 1.9)]));
    }
  },
};

const string: Recipe = {
  len: 1.05, level: -16, tail: 0.5,
  *make(o) {
    // A quick rake over four open strings of the D yu tuning.
    const notes = [50, 57, 62, 69];
    for (let i = 0; i < 4; i++) yield* guqin(o, i * 0.026, hz(notes[i]!), 0.55 + i * 0.12, 1.5, 201 + i);
    yield* noise(o, 0, 0.12, perc(0.02, 0.02, 0.16), glide([0, 1200], [0.1, 3600]), 2, 'bp', 209);
    yield* space(o, 0.25, 0.7);
  },
};

const nature: Recipe = {
  len: 0.6, level: -18, tail: 0.3,
  *make(o) {
    const r = new Noise(211);
    // Leaves: many tiny dry ticks with no pitch.
    for (let i = 0; i < 44; i++) {
      const at = 0.5 * r.range(0, 1);
      yield* noise(o, at, 0.018, perc(0.001, r.range(0.0015, 0.005), 0.7 * Math.sin(Math.PI * Math.min(1, at * 1.6 + 0.22))), flat(r.range(2600, 6400)), 1.2, 'bp', 220 + i);
    }
    // Then the hollow stems knock.
    yield* wood(o, 0.03, 392, 1, 0.034, 213);
    yield* wood(o, 0.115, 587, 0.8, 0.028, 215);
    yield* wood(o, 0.19, 494, 0.45, 0.026, 217);
  },
};

const star: Recipe = {
  len: 1, level: -16, tail: 0.45,
  *make(o) {
    const fall = glide([0, hz(105)], [0.3, hz(81)]);
    yield* tone(o, 0, 0.33, swell(0.07, 0.1, 0.13, 0.4), fall);
    yield* tone(o, 0, 0.33, swell(0.07, 0.1, 0.13, 0.13), (t) => fall(t) * 1.503);
    const r = new Noise(231);
    const scale = [86, 88, 93, 95, 98, 100];
    for (let i = 0; i < 9; i++) yield* jade(o, 0.03 + i * 0.03, hz(scale[Math.floor(r.range(0, 5.99))]!), 0.1, 0.05);
    yield* jade(o, 0.31, hz(81), 0.8, 0.2);
    yield* jade(o, 0.33, hz(88), 0.4, 0.16);
    yield* tone(o, 0.31, 0.3, perc(0.002, 0.06, 0.7), glide([0, 220], [0.1, 85]));
    yield* space(o, 0.25, 0.8);
  },
};

export const ELEMENTS = { bell, thunder, fire, ice, wind, water, string, nature, star } as const;
