/** Makes a raw render safe to play: no offset, no clicks at the ends, a known loudness. */
import { SR } from './dsp.ts';
import type { Layer } from './dsp.ts';

/** Peak that no sample passes. The room above it is for pitch changes and the resampler. */
const CEILING = 0.92;
const KNEE = 0.62;
/** The ear needs about this long to judge loudness, so shorter sounds read as quieter. */
const WINDOW = Math.round(SR * 0.2);

/** Removes offset and rumble that a phone speaker only turns into heat. */
function* clean(o: Float32Array, hz: number): Layer {
  const a = Math.exp((-2 * Math.PI * hz) / SR);
  let x1 = 0, y1 = 0;
  for (let i = 0; i < o.length; i++) {
    const x = o[i]!;
    y1 = a * (y1 + x - x1);
    x1 = x;
    o[i] = y1;
    if ((i & 2047) === 2047) yield;
  }
}

/** Loudest window in dB. It counts bass less and presence more, close to what a phone speaker does. */
function* loudness(o: Float32Array): Generator<void, number, void> {
  const lo = 1 - Math.exp((-2 * Math.PI * 130) / SR);
  const hi = 1 - Math.exp((-2 * Math.PI * 1500) / SR);
  const pow = new Float32Array(o.length);
  let l1 = 0, l2 = 0, h = 0, sum = 0, best = 0;
  for (let i = 0; i < o.length; i++) {
    l1 += lo * (o[i]! - l1);
    const a = o[i]! - l1;
    l2 += lo * (a - l2);
    const b = a - l2;
    h += hi * (b - h);
    const y = b + (b - h) * 0.58;
    pow[i] = y * y;
    sum += pow[i]! - (i >= WINDOW ? pow[i - WINDOW]! : 0);
    if (sum > best) best = sum;
    if ((i & 2047) === 2047) yield;
  }
  return 10 * Math.log10(best / WINDOW + 1e-12);
}

const soft = (x: number): number => {
  const a = Math.abs(x);
  if (a <= KNEE) return x;
  return Math.sign(x) * (KNEE + (CEILING - KNEE) * Math.tanh((a - KNEE) / (CEILING - KNEE)));
};

/** `level` is the wanted loudness in dB. `tail` is the share of the length that fades to nothing. */
export function* finish(o: Float32Array, level: number, tail: number, loop = false): Layer {
  if (!loop) yield* clean(o, 32);
  const gain = Math.pow(10, (level - (yield* loudness(o))) / 20);
  const n = o.length;
  const head = Math.round(SR * 0.0008);
  const end = Math.round(n * tail);
  for (let i = 0; i < n; i++) {
    let g = gain;
    if (!loop) {
      if (i < head) g *= i / head;
      const left = n - 1 - i;
      if (left < end) g *= Math.pow(Math.sin((left / end) * (Math.PI / 2)), 2);
    }
    o[i] = soft(o[i]! * g);
    if ((i & 2047) === 2047) yield;
  }
}
