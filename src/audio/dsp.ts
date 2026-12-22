/**
 * Sample level building blocks. Each layer adds into a Float32Array and yields often,
 * so the bank can spread the work over many frames.
 */

/** 32 kHz keeps steel and jade bright, and costs a third less than 48 kHz. */
export const SR = 32000;
export type Layer = Generator<void, void, void>;
export type Curve = (t: number) => number;
export type Mode = 'lp' | 'bp' | 'hp';

/** Samples between two yields. */
const REST = 1023;
/** Samples between two reads of a curve. */
const CTRL = 16;

export const seconds = (s: number): Float32Array<ArrayBuffer> => new Float32Array(Math.ceil(s * SR));

/** Fast repeatable noise. The same seed gives the same sound on each phone. */
export class Noise {
  private s: number;

  constructor(seed: number) {
    this.s = (Math.imul(seed + 1, 0x9e3779b1) >>> 0) || 1;
  }

  /** -1 to 1. */
  next(): number {
    let x = this.s;
    x ^= x << 13;
    x ^= x >>> 17;
    x ^= x << 5;
    this.s = x >>> 0;
    return this.s / 2147483648 - 1;
  }

  range(a: number, b: number): number {
    return a + (b - a) * (this.next() * 0.5 + 0.5);
  }
}

/** Quick rise, then an exponential fall with time constant d. */
export const perc = (a: number, d: number, g = 1): Curve => (t) =>
  t < 0 ? 0 : t < a ? g * Math.sin((t / a) * (Math.PI / 2)) : g * Math.exp((a - t) / d);

/** Slow rise, hold and fall with round corners. */
export const swell = (a: number, hold: number, r: number, g = 1): Curve => (t) => {
  if (t <= 0 || t >= a + hold + r) return 0;
  const k = t < a ? t / a : t < a + hold ? 1 : 1 - (t - a - hold) / r;
  const s = Math.sin((k * Math.PI) / 2);
  return g * s * s;
};

/** Glides through [time, value] points. The glide is exponential, because pitch is. */
export const glide = (...p: readonly (readonly [number, number])[]): Curve => (t) => {
  const first = p[0]!;
  if (t <= first[0]) return first[1];
  for (let i = 1; i < p.length; i++) {
    const [t1, v1] = p[i]!;
    const [t0, v0] = p[i - 1]!;
    if (t < t1) return v0 * Math.pow(v1 / v0, (t - t0) / (t1 - t0));
  }
  return p[p.length - 1]![1];
};

export const flat = (v: number): Curve => () => v;
export const times = (a: Curve, b: Curve): Curve => (t) => a(t) * b(t);
/** A tremble round 1. */
export const tremble = (rate: number, depth: number, phase = 0): Curve => (t) =>
  1 + depth * Math.sin(t * rate * Math.PI * 2 + phase);

/** White noise through a state variable filter with a moving cutoff. */
export function* noise(
  o: Float32Array, at: number, dur: number, amp: Curve, freq: Curve, q: number, mode: Mode, seed: number,
): Layer {
  const rnd = new Noise(seed);
  const start = Math.round(at * SR);
  const n = Math.min(o.length - start, Math.ceil(dur * SR));
  const k = 1 / q;
  let a1 = 0, a2 = 0, a3 = 0, s1 = 0, s2 = 0, g = amp(0), dg = 0;
  for (let i = 0; i < n; i++) {
    if (i % CTRL === 0) {
      const t = i / SR;
      const c = Math.tan(Math.PI * Math.min(0.46, Math.max(20, freq(t)) / SR));
      a1 = 1 / (1 + c * (c + k));
      a2 = c * a1;
      a3 = c * a2;
      dg = (amp(t + CTRL / SR) - g) / CTRL;
    }
    const x = rnd.next();
    const v3 = x - s2;
    const v1 = a1 * s1 + a2 * v3;
    const v2 = s2 + a2 * s1 + a3 * v3;
    s1 = 2 * v1 - s1;
    s2 = 2 * v2 - s2;
    o[start + i]! += g * (mode === 'lp' ? v2 : mode === 'bp' ? v1 * k : x - k * v1 - v2);
    g += dg;
    if ((i & REST) === REST) yield;
  }
}

const TABLE = 2048;
/** One cycle built from harmonic gains. A table costs the same for one harmonic or twenty. */
export const wave = (harmonics: readonly number[]): Float32Array => {
  const w = new Float32Array(TABLE + 1);
  for (let h = 0; h < harmonics.length; h++) {
    const g = harmonics[h]!;
    if (g === 0) continue;
    for (let i = 0; i <= TABLE; i++) w[i]! += g * Math.sin(((h + 1) * i * Math.PI * 2) / TABLE);
  }
  return w;
};
export const SINE = wave([1]);
/** Harmonics that fall like 1 / n^slope. A slope of 1 is a saw. */
export const slope = (n: number, s: number): number[] => Array.from({ length: n }, (_, i) => Math.pow(i + 1, -s));

export function* tone(o: Float32Array, at: number, dur: number, amp: Curve, freq: Curve, w: Float32Array = SINE): Layer {
  const start = Math.round(at * SR);
  const n = Math.min(o.length - start, Math.ceil(dur * SR));
  let p = 0, g = amp(0), dg = 0, dp = 0;
  for (let i = 0; i < n; i++) {
    if (i % CTRL === 0) {
      const t = i / SR;
      dp = (freq(t) * TABLE) / SR;
      dg = (amp(t + CTRL / SR) - g) / CTRL;
    }
    const k = p | 0;
    const a = w[k]!;
    o[start + i]! += g * (a + (w[k + 1]! - a) * (p - k));
    g += dg;
    p += dp;
    while (p >= TABLE) p -= TABLE;
    if ((i & REST) === REST) yield;
  }
}

/** Frequency, gain, decay time constant, and an optional slow rise for gongs that bloom. */
export type Partial4 = readonly [f: number, g: number, d: number, rise?: number];

/** Struck metal, wood or stone. Each partial is a two multiply resonator. */
export function* ring(o: Float32Array, at: number, parts: readonly Partial4[], g = 1): Layer {
  const start = Math.round(at * SR);
  for (const [f, pg, d, rise = 0.0006] of parts) {
    if (f > SR * 0.45) continue;
    const n = Math.min(o.length - start, Math.ceil(d * 7 * SR));
    const r = Math.exp(-1 / (d * SR));
    const w = (Math.PI * 2 * f) / SR;
    const c1 = 2 * r * Math.cos(w), c2 = -r * r;
    const up = 1 - Math.exp(-1 / (rise * SR));
    let y1 = 0, y2 = -Math.sin(w) / r, e = 0;
    for (let i = 0; i < n; i++) {
      const y = c1 * y1 + c2 * y2;
      y2 = y1;
      y1 = y;
      e += (1 - e) * up;
      o[start + i]! += y * e * g * pg;
      if ((i & REST) === REST) yield;
    }
  }
}

export interface Pluck {
  readonly f: number;
  /** Seconds until the string has lost 60 dB. */
  readonly t60: number;
  /** 0 is flesh on silk, 1 is a nail on wire. */
  readonly bright: number;
  /** High loss in the loop, 0 to 0.5. */
  readonly damp: number;
  /** Where the finger plucks, as a fraction of the string. */
  readonly pos: number;
  readonly g: number;
  readonly seed: number;
}

/** Karplus-Strong string. An allpass holds the fraction of the delay, so high notes stay in tune. */
export function* pluck(o: Float32Array, at: number, p: Pluck): Layer {
  const start = Math.round(at * SR);
  const n = o.length - start;
  const total = SR / p.f - p.damp;
  const len = Math.max(2, Math.floor(total - 0.3));
  const d = total - len;
  const c = (1 - d) / (1 + d);
  const line = excite(len, p);
  const rho = Math.pow(10, (-3 * SR) / p.f / (p.t60 * SR));
  let k = 0, prev = 0, x1 = 0, y1 = 0;
  for (let i = 0; i < n; i++) {
    const x = line[k]!;
    o[start + i]! += x * p.g;
    const lossy = rho * ((1 - p.damp) * x + p.damp * prev);
    prev = x;
    const y = c * lossy + x1 - c * y1;
    x1 = lossy;
    y1 = y;
    line[k] = y;
    k = k + 1 === len ? 0 : k + 1;
    if ((i & REST) === REST) yield;
  }
}

/** The shape of the string when the finger lets go: soft noise with a notch at the pluck point. */
const excite = (len: number, p: Pluck): Float32Array => {
  const rnd = new Noise(p.seed);
  const raw = new Float32Array(len);
  const a = 0.06 + 0.94 * p.bright * p.bright;
  let lp = 0;
  // Two laps let the filter settle, so the loop has no step where it closes.
  const src = Float32Array.from(raw, () => rnd.next());
  for (let i = 0; i < len * 2; i++) {
    lp += a * (src[i % len]! - lp);
    raw[i % len] = lp;
  }
  const off = Math.max(1, Math.round(p.pos * len));
  const out = raw.map((v, i) => v - raw[(i + len - off) % len]!);
  const mean = out.reduce((s, v) => s + v, 0) / len;
  const rms = Math.sqrt(out.reduce((s, v) => s + (v - mean) * (v - mean), 0) / len) || 1;
  return out.map((v) => ((v - mean) / rms) * 0.4);
};

/** Reads a dry source and adds band passes of it. This gives a throat to a roar and a body to a string. */
export function* formants(src: Float32Array, o: Float32Array, bands: readonly (readonly [Curve, number, number])[]): Layer {
  for (const [freq, q, g] of bands) {
    const k = 1 / q;
    let a1 = 0, a2 = 0, a3 = 0, s1 = 0, s2 = 0;
    for (let i = 0; i < src.length; i++) {
      if (i % CTRL === 0) {
        const c = Math.tan(Math.PI * Math.min(0.46, freq(i / SR) / SR));
        a1 = 1 / (1 + c * (c + k));
        a2 = c * a1;
        a3 = c * a2;
      }
      const v3 = src[i]! - s2;
      const v1 = a1 * s1 + a2 * v3;
      const v2 = s2 + a2 * s1 + a3 * v3;
      s1 = 2 * v1 - s1;
      s2 = 2 * v2 - s2;
      o[i]! += v1 * k * g;
      if ((i & REST) === REST) yield;
    }
  }
}

/** Warm saturation. It adds overtones to low drums, so a phone speaker can show them. */
export function* drive(o: Float32Array, k: number): Layer {
  for (let i = 0; i < o.length; i++) {
    o[i] = Math.tanh(o[i]! * k);
    if ((i & REST) === REST) yield;
  }
}

const COMBS = [1019, 1171, 1301, 1481] as const;
const PASSES = [347, 113] as const;

/** A small stone hall, baked into the sample. A live convolver would cost too much on a phone. */
export function* space(o: Float32Array, wet: number, t60: number, damp = 0.35): Layer {
  const out = new Float32Array(o.length);
  for (const len of COMBS) {
    const line = new Float32Array(len);
    const fb = Math.pow(10, (-3 * len) / (t60 * SR));
    let k = 0, lp = 0;
    for (let i = 0; i < o.length; i++) {
      const y = line[k]!;
      lp += (1 - damp) * (y - lp);
      line[k] = o[i]! + lp * fb;
      out[i]! += y * 0.25;
      k = k + 1 === len ? 0 : k + 1;
      if ((i & REST) === REST) yield;
    }
  }
  for (const len of PASSES) {
    const line = new Float32Array(len);
    let k = 0;
    for (let i = 0; i < o.length; i++) {
      const d = line[k]!;
      const v = out[i]! + d * 0.5;
      out[i] = d - v * 0.5;
      line[k] = v;
      k = k + 1 === len ? 0 : k + 1;
      if ((i & REST) === REST) yield;
    }
  }
  yield;
  for (let i = 0; i < o.length; i++) o[i]! += out[i]! * wet;
}
