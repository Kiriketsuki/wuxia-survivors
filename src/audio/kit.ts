/** The instruments of the game, built from the layers in dsp.ts. Effects and music share them. */
import { drive, flat, formants, glide, noise, perc, pluck, ring, seconds, slope, times, tone, tremble, wave } from './dsp.ts';
import type { Curve, Layer, Partial4 } from './dsp.ts';

export const hz = (midi: number): number => 440 * Math.pow(2, (midi - 69) / 12);

/** Guqin: silk string, flesh of the finger, a long dark tail and a wooden box. Two strings a hair apart let it breathe. */
export function* guqin(o: Float32Array, at: number, f: number, g = 1, t60 = 3.2, seed = 1): Layer {
  yield* pluck(o, at, { f, t60, bright: 0.42, damp: 0.3, pos: 0.19, g: g * 0.7, seed });
  yield* pluck(o, at, { f: f * 1.0012, t60: t60 * 0.7, bright: 0.24, damp: 0.42, pos: 0.31, g: g * 0.5, seed: seed + 7 });
  yield* ring(o, at, [[118, 0.1, 0.05], [233, 0.09, 0.035], [410, 0.05, 0.02]], g);
  yield* noise(o, at, 0.05, perc(0.001, 0.008, g * 0.12), flat(1700), 1, 'bp', seed + 3);
}

/** Pipa: nail on a short bright string with a dry knock. */
export function* pipa(o: Float32Array, at: number, f: number, g = 1, t60 = 1.1, seed = 11): Layer {
  yield* pluck(o, at, { f, t60, bright: 0.86, damp: 0.16, pos: 0.11, g: g * 0.8, seed });
  yield* ring(o, at, [[640, 0.1, 0.012], [1480, 0.06, 0.008]], g);
  yield* noise(o, at, 0.03, perc(0.0006, 0.004, g * 0.3), flat(4200), 1.2, 'bp', seed + 5);
}

/** Taiko and war drum. The pitch falls at once, and the skin slap carries it on a small speaker. */
export function* drum(o: Float32Array, at: number, f: number, g = 1, d = 0.22, slap = 0.5, seed = 21): Layer {
  const fall: Curve = (t) => f * (1 + 0.75 * Math.exp(-t / 0.022));
  // Ratio, gain and length of the skin modes. The upper ones carry the drum on a phone, which has no bass.
  const modes = [[1, 0.6, 1], [1.59, 0.55, 0.6], [2.14, 0.5, 0.5], [2.65, 0.42, 0.4], [3.6, 0.36, 0.3], [4.9, 0.24, 0.2]] as const;
  for (const [r, mg, md] of modes) yield* tone(o, at, d * md * 6, perc(0.0012, d * md, g * mg), (t) => fall(t) * r);
  yield* noise(o, at, 0.16, perc(0.0008, 0.026, g * slap * 1.5), glide([0, 3000], [0.06, 700]), 0.7, 'bp', seed);
  yield* ring(o, at, [[f * 7.3, 0.26 * slap, 0.03], [f * 11.1, 0.16 * slap, 0.016]], g);
}

/** Ratios of an old bronze bell. Close pairs beat slowly against each other. */
const BRONZE: readonly Partial4[] = [
  [0.5, 0.5, 1], [0.5015, 0.2, 1], [1, 0.75, 0.72], [1.0035, 0.35, 0.72], [1.19, 0.38, 0.5], [1.51, 0.3, 0.4],
  [2, 0.42, 0.42], [2.004, 0.2, 0.42], [2.62, 0.26, 0.26], [3.01, 0.2, 0.2], [4.17, 0.17, 0.13], [5.43, 0.13, 0.09], [6.79, 0.09, 0.06],
];

export function* bronze(o: Float32Array, at: number, f: number, g = 1, d = 0.9, mallet = 0.4, seed = 31): Layer {
  yield* ring(o, at, BRONZE.map(([r, pg, pd]) => [f * r, pg, pd * d, 0.0015] as const), g * 0.4);
  yield* noise(o, at, 0.08, perc(0.001, 0.012, g * mallet), flat(900), 0.8, 'bp', seed);
}

/** A wide gong. Low partials speak first, then the shimmer blooms. */
export function* gong(o: Float32Array, at: number, f: number, g = 1, d = 1, seed = 41): Layer {
  const parts: Partial4[] = [];
  let r = 1;
  for (let i = 0; i < 26; i++) {
    const k = i / 26;
    parts.push([f * r, (1 - 0.62 * k) * (i % 3 === 1 ? 0.6 : 1), d * (1.05 - 0.6 * k), 0.003 + 0.12 * k]);
    r += 0.31 + 0.23 * Math.abs(Math.sin(i * 2.4 + seed)) + k * 0.6;
  }
  yield* ring(o, at, parts, g * 0.16);
  yield* noise(o, at, d * 1.6, (t) => g * 0.22 * (1 - Math.exp(-t / 0.09)) * Math.exp(-t / (d * 0.32)), glide([0, 1800], [0.25, 4200], [d, 1600]), 0.7, 'bp', seed);
}

/** A small jade or glass chime. */
export function* jade(o: Float32Array, at: number, f: number, g = 1, d = 0.12): Layer {
  yield* ring(o, at, [[f, 1, d], [f * 1.003, 0.4, d], [f * 2.76, 0.42, d * 0.42], [f * 5.4, 0.22, d * 0.2]], g * 0.5);
}

/** Hollow bamboo or a wood block. */
export function* wood(o: Float32Array, at: number, f: number, g = 1, d = 0.022, seed = 51): Layer {
  yield* ring(o, at, [[f, 1, d], [f * 1.52, 0.42, d * 0.7], [f * 2.71, 0.3, d * 0.4], [f * 4.3, 0.14, d * 0.25]], g * 0.6);
  yield* noise(o, at, 0.02, perc(0.0006, 0.003, g * 0.35), flat(f * 3), 1, 'bp', seed);
}

const XIAO = wave([1, 0.22, 0.13, 0.04, 0.02]);
const DIZI = wave([1, 0.62, 0.4, 0.3, 0.16, 0.12, 0.05, 0.04]);

/** End blown xiao: almost a sine, with air round it and a slow wave that starts late. */
export function* xiao(o: Float32Array, at: number, dur: number, f: number, amp: Curve, air = 0.5, seed = 61): Layer {
  const vib: Curve = (t) => f * (1 - 0.018 * Math.exp(-t / 0.05)) * (1 + 0.0055 * Math.min(1, t / 0.7) * Math.sin(t * 29.5));
  yield* tone(o, at, dur, times(amp, tremble(4.7, 0.07, -1)), vib, XIAO);
  yield* noise(o, at, dur, (t) => amp(t) * air * (0.5 + 1.2 * Math.exp(-t / 0.06)), vib, 9, 'bp', seed);
  yield* noise(o, at, dur, (t) => amp(t) * air * (0.1 + 0.5 * Math.exp(-t / 0.05)), flat(f * 4.2), 0.9, 'bp', seed + 1);
}

/** Dizi: brighter, with the buzz of its paper membrane. */
export function* dizi(o: Float32Array, at: number, dur: number, f: number, amp: Curve, seed = 71): Layer {
  const vib: Curve = (t) => f * (1 + 0.03 * Math.exp(-t / 0.018)) * (1 + 0.0075 * Math.min(1, t / 0.45) * Math.sin(t * 34));
  yield* tone(o, at, dur, times(amp, tremble(5.4, 0.1, -1)), vib, DIZI);
  yield* noise(o, at, dur, (t) => amp(t) * (0.16 + 0.8 * Math.exp(-t / 0.03)), (t) => vib(t) * 2, 5, 'bp', seed);
  yield* noise(o, at, dur, (t) => amp(t) * 0.07, flat(5600), 1.4, 'bp', seed + 1);
}

const BOW = wave(slope(18, 0.95));

/** Erhu: a bowed string that sings through a small nasal box. */
export function* erhu(o: Float32Array, dur: number, f: number, amp: Curve): Layer {
  const dry = seconds(dur);
  const vib: Curve = (t) => f * (1 - 0.03 * Math.exp(-t / 0.06)) * (1 + 0.009 * Math.min(1, t / 0.5) * Math.sin(t * 35));
  yield* tone(dry, 0, dur, amp, vib, BOW);
  yield* noise(dry, 0, dur, (t) => amp(t) * 0.12, flat(2600), 0.8, 'bp', 81);
  yield* formants(dry, o, [[flat(520), 1.6, 1], [flat(1150), 3, 0.8], [flat(2500), 3.4, 0.55], [flat(3700), 4, 0.2]]);
}

const THROAT = wave(slope(24, 0.8));

/** A big animal. `f` is the pitch of the throat, and `open` moves the mouth. */
export function* growl(o: Float32Array, at: number, dur: number, f: Curve, amp: Curve, open: Curve, rough: number, seed = 91): Layer {
  const dry = seconds(dur);
  // Two rates that do not match keep the flutter from reading as a motor.
  const flutter: Curve = (t) => (1 - rough) + rough * Math.pow(0.5 + 0.5 * Math.sin(t * 176 + 2 * Math.sin(t * 41)), 2);
  yield* tone(dry, 0, dur, times(amp, flutter), (t) => f(t) * (1 + 0.05 * Math.sin(t * 97)), THROAT);
  yield* noise(dry, 0, dur, (t) => amp(t) * flutter(t) * 0.9, flat(1300), 0.5, 'bp', seed);
  const wet = seconds(dur);
  yield* formants(dry, wet, [[(t) => 430 * open(t), 2.2, 1.1], [(t) => 930 * open(t), 3, 0.8], [(t) => 2300 * open(t), 3, 0.42], [flat(170), 1.4, 0.7]]);
  yield* drive(wet, 1.6);
  const s = Math.round(at * 32000);
  for (let i = 0; i < wet.length && s + i < o.length; i++) o[s + i]! += wet[i]!;
}
