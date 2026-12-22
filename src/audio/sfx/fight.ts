/** Blows, bodies and steel. These fire most, so they are short and dry. */
import { drive, flat, glide, Noise, noise, perc, ring, swell, times, tone, tremble } from '../dsp.ts';
import type { Curve } from '../dsp.ts';
import { drum, growl, guqin } from '../kit.ts';
import type { Recipe } from './recipe.ts';

/** Edge of a jian. The ratios are those of a free bar, so it reads as steel and not as a bell. */
const steel = (f: number, g: number, d: number) =>
  [[f, g, d], [f * 1.007, g * 0.5, d], [f * 1.52, g * 0.6, d * 0.7], [f * 2.09, g * 0.5, d * 0.5], [f * 2.76, g * 0.3, d * 0.35]] as const;

const slash: Recipe = {
  len: 0.42, level: -17, takes: 2, tail: 0.4,
  *make(o, take) {
    const up = take ? 1.14 : 1;
    // The body of the cut moves up and away again, like a blade that passes the ear.
    yield* noise(o, 0, 0.3, swell(0.055, 0.01, 0.2, 1), glide([0, 1500 * up], [0.07, 5200 * up], [0.26, 1700]), 1.3, 'bp', 3 + take);
    // Silk tears in small steps, so its hiss has a fast flutter.
    const tear: Curve = (t) => 0.55 + 0.45 * Math.sin(t * 760 + 5 * Math.sin(t * 130));
    yield* noise(o, 0.02, 0.24, times(perc(0.03, 0.055, 0.55), tear), flat(6800), 0.8, 'hp', 5 + take);
    yield* ring(o, 0.045, steel(2350 * up, 0.42, 0.085));
  },
};

const thrust: Recipe = {
  len: 0.3, level: -17.5, takes: 2, tail: 0.4,
  *make(o, take) {
    const up = take ? 0.92 : 1;
    // A narrow band that only climbs. The slash is wide and comes back down.
    yield* noise(o, 0, 0.13, swell(0.085, 0, 0.035, 2.4), glide([0, 480 * up], [0.1, 4600 * up]), 6, 'bp', 13 + take);
    yield* tone(o, 0, 0.12, swell(0.08, 0, 0.03, 0.16), glide([0, 320 * up], [0.1, 1900 * up]));
    yield* ring(o, 0.092, steel(3920 * up, 0.42, 0.034));
    yield* noise(o, 0.09, 0.05, perc(0.0008, 0.007, 0.9), flat(3400), 1, 'bp', 15 + take);
  },
};

const heavy: Recipe = {
  len: 0.85, level: -15.5, tail: 0.45,
  *make(o) {
    yield* drum(o, 0, 54, 1, 0.2, 0.9, 21);
    yield* noise(o, 0, 0.7, perc(0.004, 0.15, 1.1), glide([0, 900], [0.3, 190]), 0.7, 'lp', 23);
    yield* noise(o, 0, 0.2, perc(0.002, 0.04, 0.9), glide([0, 2400], [0.12, 600]), 0.8, 'bp', 24);
    const r = new Noise(25);
    // Loose stones land after the blow.
    for (let i = 0; i < 16; i++) {
      const at = 0.05 + 0.5 * Math.pow(r.range(0, 1), 1.5);
      yield* ring(o, at, [[r.range(260, 1250), r.range(0.15, 0.5) * (1 - at), r.range(0.008, 0.024)]]);
    }
    yield* drive(o, 1.5);
  },
};

const palm: Recipe = {
  len: 0.36, level: -17, takes: 2, tail: 0.4,
  *make(o, take) {
    const k = take ? 1.1 : 1;
    yield* tone(o, 0.02, 0.3, perc(0.002, 0.05, 0.8), glide([0, 420 * k], [0.05, 150 * k]));
    yield* noise(o, 0.02, 0.12, perc(0.0015, 0.024, 2), glide([0, 1300 * k], [0.05, 620]), 1, 'bp', 33 + take);
    // The push of air arrives just before the hand.
    yield* noise(o, 0, 0.26, swell(0.03, 0.01, 0.2, 0.7), glide([0, 500], [0.05, 1500], [0.24, 420]), 1.5, 'bp', 35 + take);
  },
};

const blood: Recipe = {
  len: 0.55, level: -17, tail: 0.3,
  *make(o) {
    // It draws in first, then it bursts. Nothing else in the game moves backwards.
    yield* noise(o, 0, 0.17, (t) => 0.8 * Math.pow(Math.min(1, t / 0.15), 3) * (t > 0.15 ? Math.max(0, 1 - (t - 0.15) / 0.02) : 1), glide([0, 500], [0.16, 2100]), 2, 'bp', 41);
    yield* noise(o, 0.16, 0.36, perc(0.004, 0.075, 1.4), glide([0, 1300], [0.2, 230]), 2.2, 'bp', 43);
    const r = new Noise(45);
    for (let i = 0; i < 9; i++) {
      const f = r.range(330, 900);
      yield* tone(o, 0.165 + 0.2 * r.range(0, 1), 0.06, perc(0.004, 0.014, 0.42), glide([0, f * 1.5], [0.04, f * 0.6]));
    }
    yield* tone(o, 0.16, 0.3, perc(0.003, 0.06, 0.6), glide([0, 210], [0.15, 80]));
  },
};

const beast: Recipe = {
  len: 0.44, level: -16, takes: 2, tail: 0.35,
  *make(o, take) {
    const k = take ? 1.12 : 1;
    yield* growl(o, 0, 0.36, glide([0, 210 * k], [0.08, 290 * k], [0.34, 150]), swell(0.025, 0.08, 0.24, 0.6), glide([0, 0.8], [0.08, 1.5], [0.34, 0.9]), 0.7, 51 + take);
    // Three claws, one after the other.
    for (let i = 0; i < 3; i++) {
      yield* noise(o, 0.07 + i * 0.045, 0.1, perc(0.004, 0.02, 1), glide([0, 4300 - i * 700], [0.06, 1500]), 1.4, 'bp', 53 + i + take);
    }
  },
};

const roar: Recipe = {
  len: 1, level: -14, tail: 0.35,
  *make(o) {
    yield* growl(o, 0, 1, glide([0, 82], [0.2, 128], [0.95, 58]), swell(0.09, 0.3, 0.6, 0.8), glide([0, 0.6], [0.22, 1.35], [0.95, 0.6]), 0.6, 61);
    yield* tone(o, 0.02, 0.9, swell(0.1, 0.25, 0.5, 0.15), glide([0, 41], [0.2, 64], [0.9, 32]));
  },
};

const hit: Recipe = {
  len: 0.085, level: -26, takes: 3, tail: 0.4,
  *make(o, take) {
    const k = [1, 1.13, 0.89][take]!;
    yield* noise(o, 0, 0.05, perc(0.0007, 0.009, 1.7), flat(2300 * k), 1.1, 'bp', 71 + take);
    yield* tone(o, 0, 0.07, perc(0.001, 0.014, 0.7), glide([0, 420 * k], [0.03, 210 * k]));
  },
};

const crit: Recipe = {
  len: 0.3, level: -18.5, takes: 2, tail: 0.4,
  *make(o, take) {
    const k = take ? 1.09 : 1;
    yield* noise(o, 0, 0.09, perc(0.0006, 0.014, 1.3), glide([0, 5200], [0.05, 1600]), 0.8, 'bp', 75 + take);
    yield* ring(o, 0.002, steel(1710 * k, 0.36, 0.05));
    yield* tone(o, 0, 0.2, perc(0.001, 0.035, 0.8), glide([0, 420], [0.06, 130]));
    yield* drive(o, 1.4);
  },
};

const kill: Recipe = {
  len: 0.21, level: -24, takes: 3, tail: 0.45,
  *make(o, take) {
    const k = [1, 1.16, 0.86][take]!;
    yield* noise(o, 0, 0.18, perc(0.008, 0.034, 1.2), glide([0, 1500 * k], [0.1, 380]), 0.8, 'lp', 81 + take);
    // Two drops leave the splash.
    yield* tone(o, 0.05, 0.05, perc(0.004, 0.011, 0.3), glide([0, 520 * k], [0.035, 980 * k]));
    yield* tone(o, 0.095, 0.04, perc(0.004, 0.009, 0.2), glide([0, 760 * k], [0.03, 1300 * k]));
  },
};

const hurt: Recipe = {
  len: 0.5, level: -14.5, tail: 0.4,
  *make(o) {
    yield* drum(o, 0, 112, 0.6, 0.07, 0.9, 85);
    // Two strings a half tone apart. The ear reads it as a wound in any mix.
    yield* guqin(o, 0.004, 587.3, 0.9, 0.6, 87);
    yield* guqin(o, 0.004, 622.3, 0.85, 0.6, 89);
    yield* noise(o, 0, 0.2, perc(0.002, 0.03, 0.6), glide([0, 1900], [0.1, 500]), 1.2, 'bp', 86);
    yield* drive(o, 1.6);
  },
};

const dash: Recipe = {
  len: 0.3, level: -20, takes: 2, tail: 0.4,
  *make(o, take) {
    const flap = tremble(38, 0.55, take);
    yield* noise(o, 0, 0.28, times(swell(0.03, 0.02, 0.2, 1), flap), glide([0, 420], [0.06, 1150], [0.26, 480]), 1.1, 'bp', 91 + take);
    yield* noise(o, 0, 0.2, swell(0.02, 0, 0.16, 0.07), flat(6000), 0.7, 'hp', 93 + take);
  },
};

export const FIGHT = { slash, thrust, heavy, palm, blood, beast, roar, hit, crit, kill, hurt, dash } as const;
