/** One sample per instrument. The band repitches it, so a whole orchestra costs a few megabytes. */
import { drive, flat, glide, noise, perc, ring, seconds, space, swell, tone } from './dsp.ts';
import type { Layer } from './dsp.ts';
import { finish } from './finish.ts';
import { bronze, dizi, drum, erhu, gong, guqin, hz, pipa, wood, xiao } from './kit.ts';

export type InstId =
  | 'qinLow' | 'qin' | 'harm' | 'pipa' | 'xiao' | 'dizi' | 'erhu' | 'bell' | 'gong' | 'luo'
  | 'taiko' | 'tanggu' | 'rim' | 'muyu' | 'sha' | 'drone' | 'air';

export interface Instrument {
  readonly len: number;
  /** Note of the sample. Drums and noise have none. */
  readonly midi?: number;
  readonly tail: number;
  readonly loop?: boolean;
  readonly level: number;
  readonly make: (o: Float32Array) => Layer;
}

/** A held note. The band closes it early with its own envelope. */
const HELD = 1.9;
const LOOP = 4;

/** Copies the start over the end, so noise can loop with no seam. */
function* seamless(o: Float32Array, make: (long: Float32Array) => Layer): Layer {
  const lap = 0.8;
  const long = seconds(LOOP + lap);
  yield* make(long);
  const n = o.length;
  const m = long.length - n;
  for (let i = 0; i < n; i++) {
    const k = i < m ? i / m : 1;
    // Equal power, because the two ends do not match in phase.
    o[i] = long[i]! * Math.sin((k * Math.PI) / 2) + (i < m ? long[n + i]! * Math.cos((k * Math.PI) / 2) : 0);
    if ((i & 1023) === 1023) yield;
  }
}

function* droneLoop(o: Float32Array): Layer {
  // Each partial fits a whole number of cycles in the loop. Pairs a quarter hertz apart beat once each lap.
  const base = Math.round(hz(38) * LOOP) / LOOP;
  const parts = [[1, 0.3], [2, 0.6], [3, 0.42], [4, 0.3], [5, 0.1], [6, 0.2], [8, 0.13], [9, 0.07]] as const;
  for (const [r, g] of parts) {
    yield* tone(o, 0, LOOP, flat(g), flat(base * r));
    yield* tone(o, 0, LOOP, flat(g * 0.6), flat(base * r + (r % 2 ? 0.25 : 0.5)));
  }
}

export const INSTRUMENTS: Readonly<Record<InstId, Instrument>> = {
  qinLow: { len: 2.6, midi: 43, tail: 0.5, level: -20, *make(o) { yield* guqin(o, 0, hz(43), 1, 4.5, 501); yield* space(o, 0.2, 1.1); } },
  qin: { len: 2.3, midi: 62, tail: 0.5, level: -20, *make(o) { yield* guqin(o, 0, hz(62), 1, 3.2, 503); yield* space(o, 0.24, 1.1); } },
  /** Fanyin: the finger only touches the string, and a glassy overtone sings. */
  harm: {
    len: 1.5, midi: 81, tail: 0.5, level: -21,
    *make(o) {
      yield* ring(o, 0, [[hz(81), 1, 0.42, 0.002], [hz(81) * 2.001, 0.24, 0.24], [hz(81) * 3.004, 0.09, 0.12], [hz(69), 0.1, 0.12]], 0.7);
      yield* noise(o, 0, 0.04, perc(0.001, 0.005, 0.2), flat(2400), 1, 'bp', 505);
      yield* space(o, 0.35, 1.2);
    },
  },
  pipa: { len: 1.1, midi: 69, tail: 0.5, level: -20, *make(o) { yield* pipa(o, 0, hz(69), 1, 1.2, 507); yield* space(o, 0.14, 0.6); } },
  xiao: { len: HELD, midi: 69, tail: 0.12, level: -20, *make(o) { yield* xiao(o, 0, HELD, hz(69), swell(0.11, HELD - 0.42, 0.3), 0.55, 509); } },
  dizi: { len: HELD, midi: 77, tail: 0.12, level: -20, *make(o) { yield* dizi(o, 0, HELD, hz(77), swell(0.045, HELD - 0.3, 0.24), 511); } },
  erhu: { len: HELD, midi: 69, tail: 0.12, level: -20, *make(o) { yield* erhu(o, HELD, hz(69), swell(0.13, HELD - 0.44, 0.3)); } },
  bell: { len: 2.3, midi: 69, tail: 0.6, level: -20, *make(o) { yield* bronze(o, 0, hz(69), 1, 1, 0.12, 513); } },
  gong: { len: 2.5, midi: 40, tail: 0.6, level: -20, *make(o) { yield* gong(o, 0, 82, 1, 1.1, 515); yield* noise(o, 0, 0.1, perc(0.002, 0.02, 0.5), flat(240), 0.8, 'lp', 517); } },
  /** The small opera gong. Its pitch bends up after the stroke. */
  luo: {
    len: 0.75, tail: 0.5, level: -20,
    *make(o) {
      const bend = glide([0, 610], [0.14, 700], [0.7, 712]);
      yield* tone(o, 0, 0.75, perc(0.002, 0.15, 0.8), bend);
      yield* tone(o, 0, 0.6, perc(0.002, 0.1, 0.5), (t) => bend(t) * 1.483);
      yield* tone(o, 0, 0.5, perc(0.002, 0.07, 0.4), (t) => bend(t) * 2.31);
      yield* tone(o, 0, 0.4, perc(0.002, 0.05, 0.3), (t) => bend(t) * 3.67);
      yield* noise(o, 0, 0.2, perc(0.001, 0.03, 0.3), flat(4200), 1, 'bp', 519);
    },
  },
  // The drums sit on D, so they carry the root of every track.
  taiko: { len: 1, tail: 0.5, level: -17, *make(o) { yield* drum(o, 0, 73.4, 1, 0.2, 0.8, 521); yield* drive(o, 1.5); yield* space(o, 0.2, 0.9); } },
  tanggu: { len: 0.45, tail: 0.5, level: -19, *make(o) { yield* drum(o, 0, 146.8, 1, 0.09, 0.8, 523); yield* drive(o, 1.2); yield* space(o, 0.12, 0.5); } },
  rim: { len: 0.09, tail: 0.4, level: -21, *make(o) { yield* wood(o, 0, 1180, 1, 0.009, 525); } },
  muyu: { len: 0.25, tail: 0.4, level: -21, *make(o) { yield* wood(o, 0, 494, 1, 0.03, 527); yield* space(o, 0.12, 0.4); } },
  sha: { len: 0.11, tail: 0.4, level: -23, *make(o) { yield* noise(o, 0, 0.1, perc(0.006, 0.018), flat(6200), 0.8, 'hp', 529); } },
  drone: { len: LOOP, midi: 38, tail: 0, loop: true, level: -20, *make(o) { yield* droneLoop(o); } },
  air: {
    len: LOOP, tail: 0, loop: true, level: -20,
    *make(o) {
      yield* seamless(o, function* (long) {
        const gust = (t: number): number => 0.7 + 0.3 * Math.sin((t * Math.PI * 2) / LOOP);
        yield* noise(long, 0, LOOP + 1, gust, (t) => 520 + 170 * Math.sin((t * Math.PI * 4) / LOOP), 1.5, 'bp', 531);
        yield* noise(long, 0, LOOP + 1, (t) => 0.35 * gust(t + 1), flat(2300), 1.2, 'bp', 533);
      });
    },
  },
};

export function* renderInstrument(id: InstId, put: (o: Float32Array<ArrayBuffer>) => void): Layer {
  const i = INSTRUMENTS[id];
  const o = seconds(i.len);
  yield* i.make(o);
  yield* finish(o, i.level, i.tail, i.loop);
  put(o);
}
