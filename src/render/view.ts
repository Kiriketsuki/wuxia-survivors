import { TAU, clamp, lerp } from '../core/math.ts';
import type { FxId } from '../data/fx.ts';
import type { PaletteId } from '../data/movements.ts';
import type { BurstKind, FxOpts, NumberKind, SfxId, Sink } from '../sim/types.ts';
import type { Rgb } from './ramps.ts';
import type { Goal } from './rites.ts';

export interface FxShot { id: FxId; x: number; y: number; t: number; rot: number; scale: number; palette: PaletteId | null; tint: PaletteId | null; alpha: number; speed: number; ground: boolean; flip: boolean }
export interface RingShot { x: number; y: number; r: number; t: number; dur: number; palette: PaletteId }
export interface BoltShot { pts: number[]; t: number; palette: PaletteId }
export interface NumberShot { x: number; y: number; v: number; kind: NumberKind; t: number; dx: number }
export interface Stain { x: number; y: number; r: number; seed: number; t: number; rot: number }

const MAX_FX = 260;
const MAX_PARTS = 900;
const MAX_NUMBERS = 90;
const MAX_PLAIN = 36;
const MAX_STAINS = 64;

interface Look { kind: number; c: readonly Rgb[]; size: [number, number]; speed: number; up: number; g: number; life: number; add: number; drag: number }
const L = (kind: number, c: readonly Rgb[], size: [number, number], speed: number, up: number, g: number, life: number, add: number, drag = 2.5): Look => ({ kind, c, size, speed, up, g, life, add, drag });
const LOOKS: Readonly<Record<BurstKind, Look>> = {
  spark: L(7, [[1, 0.93, 0.7], [1, 0.75, 0.35]], [0.16, 0.34], 7, 2, 8, 0.4, 1),
  petal: L(8, [[1, 0.62, 0.78], [0.93, 0.4, 0.62]], [0.09, 0.16], 3.4, 2.4, 2, 1.1, 0.2),
  leaf: L(8, [[0.5, 0.85, 0.5], [0.3, 0.62, 0.38]], [0.09, 0.17], 3.2, 2.6, 2.4, 1, 0.2),
  ember: L(6, [[1, 0.6, 0.2], [1, 0.35, 0.1]], [0.05, 0.11], 2, 2.4, -1, 0.9, 1),
  ice: L(8, [[0.8, 0.95, 1], [0.5, 0.8, 1]], [0.08, 0.17], 4, 2.6, 9, 0.6, 0.6),
  ink: L(6, [[0.03, 0.045, 0.05], [0.06, 0.08, 0.085]], [0.1, 0.26], 4, 2.2, 9, 0.55, 0),
  blood: L(6, [[0.72, 0.05, 0.08], [0.4, 0.02, 0.05]], [0.06, 0.15], 4.4, 2.4, 10, 0.6, 0),
  dust: L(6, [[0.45, 0.42, 0.36], [0.33, 0.32, 0.29]], [0.2, 0.46], 1.7, 0.7, 0, 0.7, 0.1),
  mote: L(6, [[1, 0.88, 0.55], [0.75, 1, 0.8]], [0.05, 0.1], 1.4, 1.8, -0.6, 1, 1),
  coin: L(6, [[1, 0.85, 0.4], [1, 0.7, 0.2]], [0.07, 0.12], 3, 3, 9, 0.6, 0.8),
  wine: L(6, [[0.95, 0.6, 0.4], [0.62, 0.2, 0.32]], [0.06, 0.15], 3.6, 3, 10, 0.6, 0.3),
};

/** Holds everything that is only for show. The simulation calls it through Sink. */
export class View implements Sink {
  readonly fxs: FxShot[] = [];
  readonly rings: RingShot[] = [];
  readonly boltsShown: BoltShot[] = [];
  readonly numbers: NumberShot[] = [];
  readonly stains: Stain[] = [];
  /** Golden rings of a lesson. */
  goals: readonly Goal[] = [];
  // Particles: x, y, height, vx, vy, vz, age, life, size, look, colour, turn
  readonly parts = new Float32Array(MAX_PARTS * 12);
  partN = 0;
  readonly looks = Object.values(LOOKS);
  private readonly names = Object.keys(LOOKS) as BurstKind[];
  shakeAmt = 0;
  sx = 0;
  sy = 0;
  punch = 0;
  freeze = 0;
  hurt = 0;
  flash = 0;
  /** 1 turns the next frames into black ink on white paper, as a brush blow does in a comic. */
  impact = 0;
  private time = 0;
  private smallFx = 0;
  onSfx: (id: SfxId, gain: number) => void = () => undefined;
  onSay: (text: string, sub?: string, kind?: 'heaven' | 'warn' | 'chain') => void = () => undefined;
  onBuzz: (ms: number) => void = () => undefined;
  shakeOn = true;
  numbersOn = true;
  flashOn = true;

  reset(): void {
    this.fxs.length = this.rings.length = this.boltsShown.length = this.numbers.length = this.stains.length = 0;
    this.partN = 0;
    this.goals = [];
    this.shakeAmt = this.punch = this.freeze = this.hurt = this.flash = this.impact = 0;
  }

  fx(id: FxId, x: number, y: number, o: FxOpts = {}): void {
    // Hit sparks come in floods. Past a budget they add cost and no information.
    if (id === 'hit' && (this.smallFx += 1) > 9) return;
    if (this.fxs.length >= MAX_FX) this.fxs.shift();
    this.fxs.push({
      id, x, y, t: 0, rot: o.rot ?? 0, scale: o.scale ?? 1, palette: o.palette ?? null, tint: o.tint ?? null, alpha: o.alpha ?? 1, speed: o.speed ?? 1,
      ground: o.layer === 'ground', flip: !!o.flip,
    });
    if (id === 'inkdeath') this.stain(x, y, 0.7 * (o.scale ?? 1));
  }

  /** The light of a cast. A great one also turns the picture into black ink on white paper for a moment. */
  light(power: number, great: boolean): void {
    if (!this.flashOn) return;
    this.flash = power;
    if (great) this.impact = 1;
  }

  stain(x: number, y: number, r: number): void {
    if (this.stains.length >= MAX_STAINS) this.stains.shift();
    this.stains.push({ x, y, r: r * (0.8 + Math.random() * 0.5), seed: Math.random() * 40, t: 0, rot: Math.random() * TAU });
  }

  ring(x: number, y: number, r: number, dur: number, palette: PaletteId): void {
    if (this.rings.length < 60) this.rings.push({ x, y, r, dur, palette, t: 0 });
  }

  burst(kind: BurstKind, x: number, y: number, n: number, power = 1): void {
    const li = this.names.indexOf(kind), k = LOOKS[kind];
    for (let i = 0; i < n && this.partN < MAX_PARTS; i++) {
      const o = this.partN++ * 12, a = Math.random() * TAU, v = k.speed * power * (0.35 + Math.random() * 0.9);
      const p = this.parts;
      p[o] = x;
      p[o + 1] = y;
      p[o + 2] = 0.25 + Math.random() * 0.4;
      p[o + 3] = Math.cos(a) * v;
      p[o + 4] = Math.sin(a) * v;
      p[o + 5] = k.up * (0.4 + Math.random());
      p[o + 6] = 0;
      p[o + 7] = k.life * (0.6 + Math.random() * 0.7);
      p[o + 8] = lerp(k.size[0], k.size[1], Math.random());
      p[o + 9] = li;
      p[o + 10] = Math.random() < 0.5 ? 0 : 1;
      p[o + 11] = Math.random() * TAU;
    }
  }

  bolt(x0: number, y0: number, x1: number, y1: number, palette: PaletteId): void {
    if (this.boltsShown.length > 40) return;
    const n = 8, pts: number[] = [], L0 = Math.hypot(x1 - x0, y1 - y0);
    for (let i = 0; i <= n; i++) {
      const t = i / n, w = Math.sin(t * Math.PI) * L0 * 0.13;
      pts.push(lerp(x0, x1, t) + (Math.random() - 0.5) * 2 * w, lerp(y0, y1, t) + (Math.random() - 0.5) * 2 * w);
    }
    this.boltsShown.push({ pts, t: 0, palette });
  }

  number(x: number, y: number, v: number, kind: NumberKind): void {
    if (!this.numbersOn && kind !== 'hurt' && kind !== 'heal') return;
    if (v < 0.5) return;
    const plain = kind === 'hit' || kind === 'dot';
    let alike = 0;
    for (const q of this.numbers) {
      if (q.kind !== kind) continue;
      alike++;
      // Hits on one spot at one moment read as one number. Side by side they would form a false one.
      if (q.t < 0.12 && Math.abs(q.x - x) < 0.7 && Math.abs(q.y + 0.7 - y) < 0.7) {
        q.v += v;
        return;
      }
    }
    if (plain && alike >= MAX_PLAIN) return;
    if (this.numbers.length >= MAX_NUMBERS) {
      // Ordinary numbers make room for the ones that matter.
      if (plain) return;
      this.numbers.shift();
    }
    this.numbers.push({ x: x + (Math.random() - 0.5) * 0.5, y: y - 0.7, v, kind, t: 0, dx: (Math.random() - 0.5) * 0.9 });
  }

  shake(p: number): void {
    if (this.shakeOn) this.shakeAmt = Math.min(1.4, Math.max(this.shakeAmt, p));
    this.punch = Math.max(this.punch, p * 0.6);
  }

  stop(ms: number): void {
    this.freeze = Math.max(this.freeze, ms / 1000);
  }

  sfx(id: SfxId, gain = 1): void {
    this.onSfx(id, gain);
  }

  say(text: string, sub?: string, kind?: 'heaven' | 'warn' | 'chain'): void {
    this.onSay(text, sub, kind);
  }

  buzz(ms: number): void {
    this.onBuzz(ms);
  }

  /** dt is fight time, so rune mode slows the pictures too. */
  step(dt: number, real: number): void {
    this.time += real;
    this.smallFx = Math.max(0, this.smallFx - dt * 110);
    this.shakeAmt = Math.max(0, this.shakeAmt - real * (1.6 + this.shakeAmt * 3));
    this.punch = Math.max(0, this.punch - real * 4);
    this.hurt = Math.max(0, this.hurt - real * 2.4);
    this.flash = Math.max(0, this.flash - real * 4);
    this.impact = Math.max(0, this.impact - real * 7);
    const s = this.shakeAmt * this.shakeAmt * 0.32;
    this.sx = Math.sin(this.time * 71) * s;
    this.sy = Math.cos(this.time * 57) * s;
    const keep = <T extends { t: number }>(a: T[], life: (v: T) => number): void => {
      let n = 0;
      for (const v of a) {
        v.t += dt;
        if (v.t < life(v)) a[n++] = v;
      }
      a.length = n;
    };
    keep(this.fxs, () => 1.6);
    keep(this.rings, (v) => v.dur);
    keep(this.boltsShown, () => 0.2);
    keep(this.numbers, (v) => (v.kind === 'hit' || v.kind === 'dot' ? 0.6 : 0.95));
    keep(this.stains, () => 14);
    const p = this.parts;
    for (let i = this.partN - 1; i >= 0; i--) {
      const o = i * 12;
      p[o + 6] = p[o + 6]! + dt;
      if (p[o + 6]! >= p[o + 7]!) {
        this.partN--;
        p.copyWithin(o, this.partN * 12, this.partN * 12 + 12);
        continue;
      }
      const k = this.looks[p[o + 9]!]!, d = Math.exp(-k.drag * dt);
      p[o] = p[o]! + p[o + 3]! * dt;
      p[o + 1] = p[o + 1]! + p[o + 4]! * dt;
      p[o + 2] = p[o + 2]! + p[o + 5]! * dt;
      p[o + 3] = p[o + 3]! * d;
      p[o + 4] = p[o + 4]! * d;
      p[o + 5] = p[o + 5]! - k.g * dt;
      p[o + 11] = p[o + 11]! + dt * 5;
      if (p[o + 2]! < 0) {
        p[o + 2] = 0;
        p[o + 5] = 0;
        p[o + 3] = p[o + 3]! * 0.6;
        p[o + 4] = p[o + 4]! * 0.6;
      }
    }
  }

  static numberRise(t: number, life: number): { up: number; a: number; s: number } {
    const k = t / life;
    return { up: 1 - Math.pow(1 - k, 3), a: clamp((1 - k) * 3), s: k < 0.12 ? lerp(1.7, 1, k / 0.12) : 1 };
  }
}
