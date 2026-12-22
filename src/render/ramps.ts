import type { PaletteId } from '../data/movements.ts';
import raw from '../data/palettes.json';
import { type GL, texture } from './gl.ts';

type Stop = [number, string];
interface Palette { glow: Stop[]; body: Stop[]; light: string }
export const PALETTES = raw as unknown as Record<PaletteId, Palette>;

export type Rgb = readonly [number, number, number];
export const rgb = (hex: string): Rgb => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255) as unknown as Rgb;

const MAX_ROWS = 160;
/** Below this energy the flow's colour begins to show. */
const TINT_FROM = 0.64;
const TINT_OVER = 0.3;

function sample(stops: Stop[], x: number): Rgb {
  for (let i = 1; i < stops.length; i++) {
    const [b, cb] = stops[i]!;
    if (x <= b) {
      const [a, ca] = stops[i - 1]!;
      const t = (x - a) / (b - a), p = rgb(ca), q = rgb(cb);
      return [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t];
    }
  }
  return rgb(stops[stops.length - 1]![1]);
}

/** What one effect needs: its ramp row and the light that it throws on the ground. */
export interface Ink { readonly row: number; readonly light: Rgb }

/** Colour ramps in one texture, two rows for each palette. Mixed palettes get rows when first used. */
export class Ramps {
  readonly tex: WebGLTexture;
  readonly rows = MAX_ROWS * 2;
  private readonly gl: GL;
  private readonly index = new Map<string, number>();
  private readonly lights = new Map<string, Rgb>();
  private readonly inks = new Map<string, Ink>();
  private n = 0;

  constructor(gl: GL) {
    this.gl = gl;
    this.tex = texture(gl, 256, this.rows, null);
    for (const k of Object.keys(PALETTES) as PaletteId[]) this.row(k);
  }

  row(p: PaletteId, tint: PaletteId | null = null): number {
    const key = tint && tint !== p ? `${p}+${tint}` : p;
    const have = this.index.get(key);
    if (have !== undefined) return have;
    if (this.n >= MAX_ROWS) return this.index.get(p) ?? 0;
    const i = this.n++;
    this.index.set(key, i);
    const px = new Uint8Array(256 * 2 * 4);
    const A = PALETTES[p], B = tint ? PALETTES[tint] : A;
    (['glow', 'body'] as const).forEach((part, r) => {
      for (let x = 0; x < 256; x++) {
        const v = x / 255;
        const a = sample(A[part], v), b = sample(B[part], v);
        // The flow owns the haze and the ink edges, and the opening keeps its mid tones and its core.
        // An average of both would turn fire with frost into beige.
        const k = tint ? 0.9 * Math.min(1, Math.max(0, (TINT_FROM - v) / TINT_OVER)) : 0;
        for (let c = 0; c < 3; c++) px[(r * 256 + x) * 4 + c] = Math.round(255 * (a[c]! + (b[c]! - a[c]!) * k));
        px[(r * 256 + x) * 4 + 3] = 255;
      }
    });
    const gl = this.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.tex);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, i * 2, 256, 2, gl.RGBA, gl.UNSIGNED_BYTE, px);
    return i;
  }

  ink(p: PaletteId, tint: PaletteId | null = null): Ink {
    const key = `${p}+${tint ?? ''}`;
    let k = this.inks.get(key);
    if (!k) this.inks.set(key, (k = { row: this.row(p, tint), light: this.light(p, tint) }));
    return k;
  }

  light(p: PaletteId, tint: PaletteId | null = null): Rgb {
    const key = `${p}+${tint ?? ''}`;
    let c = this.lights.get(key);
    if (!c) {
      const a = rgb(PALETTES[p].light), b = tint ? rgb(PALETTES[tint].light) : a;
      c = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2];
      this.lights.set(key, c);
    }
    return c;
  }
}
