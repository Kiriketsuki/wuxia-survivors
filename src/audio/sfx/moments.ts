/** Menus, runes and the big moments. Every pitch sits in D yu, so it agrees with the music under it. */
import { drive, flat, glide, noise, perc, ring, space, swell, times, tone, tremble } from '../dsp.ts';
import { bronze, dizi, drum, gong, growl, guqin, hz, jade, pipa, wood, xiao } from '../kit.ts';
import type { Recipe } from './recipe.ts';

const pickup: Recipe = {
  len: 0.09, level: -20.5, tail: 0.5,
  *make(o) {
    yield* jade(o, 0, hz(86), 1, 0.02);
  },
};

const select: Recipe = {
  len: 0.16, level: -20, tail: 0.4,
  *make(o) {
    yield* wood(o, 0, 880, 0.8, 0.012, 303);
    yield* pipa(o, 0.004, hz(81), 0.4, 0.22, 305);
  },
};

const back: Recipe = {
  len: 0.18, level: -21, tail: 0.4,
  *make(o) {
    yield* wood(o, 0, 587, 0.8, 0.014, 307);
    yield* wood(o, 0.06, 392, 0.8, 0.018, 309);
  },
};

const runeOpen: Recipe = {
  len: 1, level: -17, tail: 0.4,
  *make(o) {
    // The world breathes in, a wet brush lands on paper, and a far gong hums.
    yield* noise(o, 0, 0.5, swell(0.36, 0.02, 0.1, 1), glide([0, 420], [0.38, 1700], [0.5, 1200]), 1.6, 'bp', 311);
    yield* noise(o, 0.4, 0.22, times(swell(0.03, 0.02, 0.15, 0.5), tremble(61, 0.5)), glide([0, 3400], [0.2, 1900]), 1.2, 'bp', 313);
    yield* ring(o, 0.1, [[hz(50), 0.24, 0.4, 0.12], [hz(57), 0.26, 0.4, 0.16], [hz(62) * 1.01, 0.2, 0.3, 0.2]]);
  },
};

const runeOk: Recipe = {
  len: 0.75, level: -14.5, tail: 0.5,
  *make(o) {
    yield* pipa(o, 0, hz(74), 0.7, 0.9, 321);
    yield* pipa(o, 0.075, hz(81), 0.85, 1, 323);
    yield* jade(o, 0.08, hz(93), 0.45, 0.16);
    yield* space(o, 0.22, 0.6);
  },
};

const runeFail: Recipe = {
  len: 0.42, level: -17, tail: 0.4,
  *make(o) {
    // A finger stops the string: it buzzes, sinks and dies.
    yield* guqin(o, 0, hz(51), 1, 0.28, 331);
    yield* guqin(o, 0.09, hz(50) * 0.985, 0.9, 0.24, 333);
    yield* noise(o, 0, 0.2, times(perc(0.002, 0.04, 0.5), tremble(75, 0.9)), flat(620), 1.6, 'bp', 335);
    yield* tone(o, 0.09, 0.2, perc(0.003, 0.04, 0.5), glide([0, 170], [0.12, 84]));
  },
};

const cast: Recipe = {
  len: 1.7, level: -8, tail: 0.5,
  *make(o) {
    // One short breath in, then drum, breath and bell on the same instant.
    yield* noise(o, 0, 0.1, (t) => 0.7 * Math.pow(Math.min(1, t / 0.085), 2) * (t > 0.085 ? 0 : 1), glide([0, 900], [0.09, 3800]), 1.6, 'bp', 341);
    yield* drum(o, 0.085, 58, 1.25, 0.26, 0.9, 343);
    yield* drum(o, 0.085, 97, 0.6, 0.13, 0.7, 345);
    yield* noise(o, 0.085, 0.9, perc(0.012, 0.17, 1.5), glide([0, 4200], [0.5, 900]), 0.8, 'bp', 347);
    yield* bronze(o, 0.088, hz(62), 0.85, 0.6, 0.5, 349);
    yield* jade(o, 0.09, hz(86), 0.6, 0.35);
    yield* jade(o, 0.15, hz(93), 0.26, 0.3);
    yield* space(o, 0.3, 1.2);
    yield* drive(o, 1.15);
  },
};

const layer: Recipe = {
  len: 0.6, level: -15, tail: 0.5,
  *make(o) {
    // Force settles into the ground: a soft deep drum with a breath that is drawn in.
    yield* drum(o, 0, 62, 0.9, 0.2, 0.35, 501);
    yield* noise(o, 0, 0.42, swell(0.3, 0.02, 0.1, 0.5), glide([0, 500], [0.34, 2600]), 1.8, 'bp', 503);
    yield* ring(o, 0.01, [[hz(50), 0.2, 0.3, 0.02], [hz(57), 0.12, 0.26, 0.03]]);
  },
};

const release: Recipe = {
  len: 1.8, level: -7.5, tail: 0.5,
  *make(o) {
    // All the gathered air leaves at once. The deep fall under it gives the blow its weight on headphones.
    yield* tone(o, 0, 0.9, perc(0.004, 0.26, 1.3), glide([0, 118], [0.5, 36]));
    yield* drum(o, 0, 49, 1.3, 0.34, 1, 511);
    yield* drum(o, 0.05, 74, 0.7, 0.16, 0.8, 513);
    yield* noise(o, 0, 1.3, perc(0.004, 0.3, 1.5), glide([0, 6200], [0.25, 2400], [1.2, 320]), 0.7, 'lp', 515);
    yield* noise(o, 0.03, 0.8, times(perc(0.01, 0.2, 0.7), tremble(27, 0.5)), glide([0, 2200], [0.7, 700]), 1.2, 'bp', 517);
    yield* bronze(o, 0.01, hz(50), 0.6, 0.7, 0.4, 519);
    yield* space(o, 0.34, 1.4);
    yield* drive(o, 1.35);
  },
};

const guardian: Recipe = {
  len: 2.6, level: -8.5, tail: 0.45,
  *make(o) {
    // Something very large draws breath, speaks one word, and the bells of a far temple answer.
    yield* noise(o, 0, 0.5, swell(0.42, 0.03, 0.06, 0.8), glide([0, 200], [0.45, 1600]), 1.4, 'bp', 521);
    const voice = swell(0.12, 0.7, 0.9, 0.55);
    yield* growl(o, 0.34, 1.9, glide([0, hz(38)], [0.25, hz(45)], [1.6, hz(38)]), voice, glide([0, 0.4], [0.3, 1], [1.7, 0.3]), 0.2, 523);
    yield* growl(o, 0.36, 1.8, glide([0, hz(45)], [0.3, hz(50)], [1.6, hz(45)]), (t) => voice(t) * 0.5, flat(0.8), 0.16, 525);
    yield* drum(o, 0.36, 47, 1.3, 0.36, 1, 527);
    yield* gong(o, 0.38, 98, 0.9, 0.9, 529);
    for (const [i, m] of [74, 81, 86].entries()) yield* bronze(o, 0.62 + i * 0.16, hz(m), 0.3, 0.7, 0.15, 531 + i);
    yield* space(o, 0.36, 1.5);
    yield* drive(o, 1.25);
  },
};

const heaven: Recipe = {
  len: 3, level: -9.5, tail: 0.5,
  *make(o) {
    // The world falls silent, then a wide open fifth rises through strings, flutes and bells.
    yield* gong(o, 0, 74, 0.8, 1, 541);
    const run = [50, 57, 62, 69, 74, 81, 86];
    for (let i = 0; i < run.length; i++) yield* guqin(o, 0.1 + i * 0.07, hz(run[i]!), 0.5 + i * 0.04, 2.2, 543 + i);
    yield* xiao(o, 0.4, 2.3, hz(74), swell(0.4, 0.9, 1, 0.4), 0.5, 551);
    yield* xiao(o, 0.55, 2.1, hz(81), swell(0.5, 0.8, 0.8, 0.32), 0.5, 553);
    yield* noise(o, 0, 2.2, swell(0.7, 0.2, 1.1, 0.24), glide([0, 900], [0.8, 5200], [2, 2600]), 1.3, 'bp', 555);
    yield* bronze(o, 0.6, hz(62), 0.7, 0.8, 0.2, 557);
    yield* jade(o, 0.7, hz(98), 0.3, 0.4);
    yield* space(o, 0.4, 1.6);
  },
};

const levelup: Recipe = {
  len: 1.5, level: -10.5, tail: 0.5,
  *make(o) {
    const run = [62, 65, 67, 69, 74];
    for (let i = 0; i < run.length; i++) yield* pipa(o, i * 0.068, hz(run[i]! + 12), 0.5 + i * 0.07, 1.4, 351 + i);
    yield* xiao(o, 0.24, 1.2, hz(81), swell(0.09, 0.2, 0.85, 0.3), 0.7, 357);
    yield* bronze(o, 0.3, hz(74), 0.5, 0.42, 0.2, 359);
    yield* noise(o, 0, 0.7, swell(0.3, 0, 0.35, 0.22), glide([0, 1500], [0.35, 6500]), 1.4, 'bp', 361);
    yield* space(o, 0.28, 1);
  },
};

const bossWarn: Recipe = {
  len: 2, level: -11, tail: 0.45,
  *make(o) {
    yield* drum(o, 0, 52, 1.1, 0.26, 0.8, 371);
    yield* drum(o, 0.27, 52, 1.2, 0.28, 0.9, 373);
    yield* gong(o, 0.275, 86, 1.3, 0.8, 375);
    // A low horn leans on the flattened second and will not resolve.
    const horn = swell(0.35, 0.5, 0.8, 0.3);
    yield* growl(o, 0.3, 1.8, glide([0, hz(37)], [0.5, hz(38)], [1.7, hz(38)]), horn, glide([0, 0.6], [0.6, 1], [1.7, 0.6]), 0.12, 377);
    yield* growl(o, 0.3, 1.8, flat(hz(51)), (t) => horn(t) * 0.45, flat(0.9), 0.1, 379);
    yield* drive(o, 1.3);
  },
};

const bossDown: Recipe = {
  len: 1.9, level: -12.5, tail: 0.5,
  *make(o) {
    yield* drum(o, 0, 47, 1.3, 0.34, 1, 381);
    yield* gong(o, 0.01, 122, 0.7, 0.7, 383);
    yield* noise(o, 0, 1.1, perc(0.006, 0.24, 1.2), glide([0, 2600], [0.8, 180]), 0.7, 'lp', 385);
    // The spirit leaves: jade falls, then one clean fifth.
    const fall = [98, 93, 91, 86, 81, 79, 74];
    for (let i = 0; i < fall.length; i++) yield* jade(o, 0.25 + i * 0.09, hz(fall[i]!), 0.5, 0.16);
    yield* bronze(o, 0.92, hz(62), 0.45, 0.6, 0.1, 387);
    yield* space(o, 0.3, 1.2);
    yield* drive(o, 1.2);
  },
};

const acupoint: Recipe = {
  len: 0.9, level: -14, tail: 0.5,
  *make(o) {
    // A soft pop, then a warm tone that opens overtone by overtone.
    yield* tone(o, 0, 0.1, perc(0.003, 0.018, 0.9), glide([0, 240], [0.05, 720]));
    for (let i = 0; i < 6; i++) yield* ring(o, 0.03 + i * 0.045, [[hz(62) * (i + 1), 0.42 / (1 + i * 0.35), 0.24 - i * 0.02, 0.012]]);
    yield* space(o, 0.25, 0.8);
  },
};

const meridian: Recipe = {
  len: 1.7, level: -12, tail: 0.45,
  *make(o) {
    // Qi runs the whole channel: two octaves of strings, a wave of air, and the bell at the end.
    const run = [50, 53, 55, 57, 60, 62, 65, 67, 69, 72, 74];
    for (let i = 0; i < run.length; i++) yield* guqin(o, i * 0.062, hz(run[i]!), 0.35 + i * 0.035, 1.6, 401 + i);
    yield* noise(o, 0, 1.1, swell(0.65, 0.05, 0.35, 0.7), glide([0, 240], [0.7, 2600], [1.05, 1700]), 3, 'bp', 421);
    yield* bronze(o, 0.7, hz(74), 0.7, 0.5, 0.25, 423);
    yield* jade(o, 0.72, hz(98), 0.2, 0.3);
    yield* space(o, 0.3, 1.1);
  },
};

const win: Recipe = {
  len: 2.5, level: -10, tail: 0.4,
  *make(o) {
    const horn = (at: number, dur: number, m: number, g: number) => dizi(o, at, dur, hz(m), swell(0.025, dur - 0.13, 0.1, g), 430 + m);
    const beats = [0, 0.18, 0.36, 0.72];
    for (let i = 0; i < 4; i++) yield* drum(o, beats[i]!, i === 3 ? 58 : 84, i === 3 ? 1.1 : 0.6, i === 3 ? 0.28 : 0.1, 0.7, 431 + i);
    yield* horn(0, 0.17, 69, 0.3);
    yield* horn(0.18, 0.17, 72, 0.3);
    yield* horn(0.36, 0.35, 74, 0.32);
    yield* horn(0.72, 1.35, 81, 0.34);
    for (const [i, m] of [62, 69, 74, 81].entries()) yield* pipa(o, 0.72 + i * 0.03, hz(m), 0.55, 1.8, 441 + i);
    yield* gong(o, 0.72, 147, 0.7, 0.8, 445);
    yield* bronze(o, 0.725, hz(62), 0.5, 0.7, 0.2, 447);
    yield* space(o, 0.26, 1.2);
    yield* drive(o, 1.1);
  },
};

const lose: Recipe = {
  len: 2.4, level: -13, tail: 0.45,
  *make(o) {
    const fall = [[0, 57], [0.42, 55], [0.9, 51], [1.4, 50]] as const;
    for (const [at, m] of fall) yield* guqin(o, at, hz(m), 0.9, 2.2, 451 + m);
    yield* bronze(o, 1.4, hz(50), 0.7, 0.9, 0.3, 459);
    yield* noise(o, 0.2, 2.3, swell(1.1, 0.1, 1, 0.22), glide([0, 700], [1.2, 420], [2.3, 260]), 2.4, 'bp', 461);
    yield* space(o, 0.35, 1.4);
  },
};

const chest: Recipe = {
  len: 0.95, level: -14, tail: 0.45,
  *make(o) {
    yield* wood(o, 0, 260, 1.2, 0.03, 471);
    yield* wood(o, 0.09, 330, 0.9, 0.024, 473);
    const spill = [81, 84, 86, 91, 93, 96, 98];
    for (let i = 0; i < spill.length; i++) yield* jade(o, 0.17 + i * 0.042, hz(spill[i]!), 0.4 + i * 0.03, 0.1);
    yield* space(o, 0.2, 0.7);
  },
};

const heal: Recipe = {
  len: 1, level: -15, tail: 0.4,
  *make(o) {
    yield* xiao(o, 0, 0.55, hz(69), swell(0.09, 0.12, 0.33, 0.6), 0.45, 481);
    yield* xiao(o, 0.2, 0.78, hz(74), swell(0.12, 0.15, 0.5, 0.6), 0.45, 483);
    yield* ring(o, 0.2, [[hz(86), 0.12, 0.2, 0.03]]);
    yield* space(o, 0.25, 0.9);
  },
};

export const MOMENTS = {
  pickup, select, back, runeOpen, runeOk, runeFail, cast, layer, release, guardian, heaven, levelup, bossWarn, bossDown, acupoint, meridian, win, lose, chest, heal,
} as const;
