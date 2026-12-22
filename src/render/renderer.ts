import { clamp, damp, lerp, short, smooth } from '../core/math.ts';
import { FX_UPRIGHT } from '../data/fx.ts';
import type { PaletteId } from '../data/movements.ts';
import type { World } from '../sim/world.ts';
import type { Enemy, NumberKind } from '../sim/types.ts';
import type { Assets, Sheet, SpriteInfo } from './assets.ts';
import { Batch, type GL, type Target, freeTarget, program, sampling, target } from './gl.ts';
import { type Ink, PALETTES, Ramps, type Rgb, rgb } from './ramps.ts';
import { bodyWorm, gatherItems, type GatherLook, gatherMarks, goalMarks, heavenItems, type Pen, traceItems } from './rites.ts';
import { COPY_FS, FINAL_FS, FX_FS, FX_VS, GROUND_FS, SCREEN_VS, SHAPE_FS, SHAPE_VS, SPRITE_FS, SPRITE_VS } from './shaders.ts';
import type { View } from './view.ts';

/** The phone shows this many world units across. */
const VIEW_UNITS = 12.4;
export const SQUASH = 0.8;
/** Below 48 frames a second the picture loses sharpness. Above 57 it may win some back. */
const SLOW_MS = 21;
const FAST_MS = 17.5;
const MIN_SCALE = 0.55;

export interface FrameOpts {
  /** 0 to 1. Rune mode turns the world to ink. */
  ink: number;
  /** Seconds of real time since the start. */
  time: number;
  dt: number;
  heroId: string;
  /** Rune strokes in screen pixels, drawn above everything. */
  strokes: readonly Stroke[];
  /** The technique that gathers force right now. */
  gather: GatherLook | null;
  /** 1 turns the night into a painting on bright paper. */
  paper: number;
}
export interface Stroke { readonly pts: readonly (readonly [number, number])[]; readonly heat: number; readonly fade: number; readonly colour: Rgb }

interface FxItem { sheet: Sheet; layer: number; x: number; y: number; w: number; h: number; rot: number; mode: number; f: number; next: number; mix: number; alpha: number; ink: Ink; gain: number }
interface Actor { y: number; kind: number; ref: number }

const NUMBER_LOOK: Readonly<Record<NumberKind, { c: Rgb; s: number }>> = {
  hit: { c: [0.96, 0.95, 0.9], s: 0.36 },
  crit: { c: [1, 0.79, 0.27], s: 0.58 },
  star: { c: [0.72, 0.92, 1], s: 0.7 },
  dot: { c: [0.8, 0.86, 0.76], s: 0.29 },
  heal: { c: [0.5, 0.95, 0.6], s: 0.46 },
  hurt: { c: [1, 0.36, 0.28], s: 0.56 },
  block: { c: [1, 0.86, 0.45], s: 0.42 },
};
const GLYPHS = '0123456789.KM+-';
const FROZEN: Rgb = [0.55, 0.85, 1], WHITE: Rgb = [1, 1, 1], SICK: Rgb = [0.55, 0.85, 0.2], HOT: Rgb = [1, 0.45, 0.12], CUT: Rgb = [0.9, 0.18, 0.18], GOLDEN: Rgb = [1, 0.86, 0.4];

/** Sheets draw in the order of their names. The tail of a dragon belongs under its body, the giant under everything, and the painted path above the circles. */
const EARLY: Partial<Record<Sheet['id'], string>> = { dragontail: 'dragona', giant: ' ', phoenix: 'zz', inkstroke: 'zzz' };
const orderOf = (id: Sheet['id']): string => EARLY[id] ?? id;

const fract = (n: number): number => n - Math.floor(n);
const cellHash = (x: number, y: number, k: number): number => fract(Math.sin(x * 127.1 + y * 311.7 + k * 74.7) * 43758.5453);

export class Renderer implements Pen {
  readonly gl: GL;
  readonly ramps: Ramps;
  private readonly assets: Assets;
  private readonly fx; private readonly sprite; private readonly shape; private readonly ground; private readonly copy; private readonly final;
  private readonly fxB: Batch;
  private readonly spB: Batch;
  private readonly shB: Batch;
  private scene: Target | null = null;
  private half: Target | null = null;
  private glow: Target | null = null;
  private readonly float: boolean;
  private font!: WebGLTexture;
  private readonly glyphs = new Map<string, { u: number; w: number }>();
  private fontH = 1;
  /** Internal pixels for each CSS pixel. */
  private res = 1;
  private cssW = 1;
  private cssH = 1;
  private slow = 16;
  private since = 0;
  private slowAtCut = 0;
  private useless = 0;
  private raises = 0;
  private settled = false;
  /** Lowered when frames take too long. */
  scaleDown = 1;
  bloom = true;
  maxRes = 2;
  autoRes = true;
  cx = 0;
  cy = 0;
  unit = 32;
  private halfW = 6;
  private halfH = 13;
  private baseW = 6;
  private baseH = 13;
  /** Above 1 the camera moves back and shows more of the field. */
  zoomTo = 1;
  private zoom = 1;
  private paper = 0;
  private readonly items: FxItem[] = [];
  private itemN = 0;
  private readonly actors: Actor[] = [];
  private stageProps: readonly string[] = [];
  private tile: WebGLTexture | null = null;
  mood: Rgb = [1, 1, 1];
  private paved = false;
  /** Moves the hero up on the screen, as a share of half the height. The practice hall covers the lower part. */
  lift = 0;

  constructor(canvas: HTMLCanvasElement, assets: (gl: GL) => Assets) {
    const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: false });
    if (!gl) throw new Error('This device does not offer WebGL 2.');
    this.gl = gl;
    this.float = !!gl.getExtension('EXT_color_buffer_float') || !!gl.getExtension('EXT_color_buffer_half_float');
    this.assets = assets(gl);
    this.ramps = new Ramps(gl);
    this.fx = program(gl, FX_VS, FX_FS);
    this.sprite = program(gl, SPRITE_VS, SPRITE_FS);
    this.shape = program(gl, SHAPE_VS, SHAPE_FS);
    this.ground = program(gl, SCREEN_VS, GROUND_FS);
    this.copy = program(gl, SCREEN_VS, COPY_FS);
    this.final = program(gl, SCREEN_VS, FINAL_FS);
    this.fxB = new Batch(gl, 16, 900);
    this.spB = new Batch(gl, 20, 2200);
    this.shB = new Batch(gl, 16, 3400);
    for (let i = 0; i < 900; i++) this.items.push({} as FxItem);
    this.makeFont();
  }

  /** Damage numbers use the display font, drawn once into a texture. */
  makeFont(): void {
    const c = document.createElement('canvas');
    const px = 72, pad = 9;
    const g = c.getContext('2d')!;
    const font = `800 ${px}px "Alegreya Sans", system-ui, sans-serif`;
    g.font = font;
    let x = pad;
    const place: [string, number, number][] = [];
    for (const ch of GLYPHS) {
      const w = Math.ceil(g.measureText(ch).width);
      place.push([ch, x, w]);
      x += w + pad * 2;
    }
    c.width = x;
    c.height = px + pad * 2;
    g.font = font;
    g.textBaseline = 'middle';
    g.lineJoin = 'round';
    for (const [ch, at] of place) {
      g.lineWidth = 11;
      g.strokeStyle = 'rgba(6,10,11,0.92)';
      g.strokeText(ch, at, c.height / 2 + 3);
      g.fillStyle = '#fff';
      g.fillText(ch, at, c.height / 2 + 3);
    }
    const gl = this.gl;
    this.font = gl.createTexture()!;
    gl.bindTexture(gl.TEXTURE_2D, this.font);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, c);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    sampling(gl, { mip: true });
    for (const [ch, at, w] of place) this.glyphs.set(ch, { u: (at - pad) / c.width, w: (w + pad * 2) / c.width });
    this.fontH = c.height / c.width;
  }

  resize(w: number, h: number): void {
    this.cssW = w;
    this.cssH = h;
    const dpr = Math.min(window.devicePixelRatio || 1, this.maxRes);
    // 1080 wide is as sharp as the sheets, so more pixels would only cost heat.
    this.res = Math.min(dpr, 1080 / Math.min(w, h)) * this.scaleDown;
    const W = Math.max(2, Math.round(w * this.res)), H = Math.max(2, Math.round(h * this.res));
    const cv = this.gl.canvas as HTMLCanvasElement;
    if (cv.width !== W || cv.height !== H || !this.scene) {
      cv.width = W;
      cv.height = H;
      const gl = this.gl;
      for (const t of [this.scene, this.half, this.glow]) freeTarget(gl, t);
      this.scene = target(gl, W, H, this.float && this.bloom);
      this.half = target(gl, W >> 2, H >> 2, false);
      this.glow = target(gl, W >> 2, H >> 2, false);
    }
    this.unit = Math.min(w / VIEW_UNITS, h / 21);
    this.baseW = this.halfW = w / this.unit / 2;
    this.baseH = this.halfH = h / this.unit / 2;
  }

  get viewW(): number { return this.baseW; }
  get viewH(): number { return this.baseH / SQUASH; }
  sheet(id: Sheet['id']): Sheet | undefined { return this.assets.sheets.get(id); }
  ink(p: PaletteId, tint: PaletteId | null = null): Ink { return this.ramps.ink(p, tint); }

  /**
   * Watches frame times and trades sharpness for speed when the phone falls behind.
   * It also goes back up, and it gives up when sharpness is not what costs the time.
   */
  pace(ms: number): void {
    if (!this.autoRes || this.settled) return;
    // One long pause, such as a sheet that loads, says nothing about the speed of the phone.
    this.slow = lerp(this.slow, Math.min(ms, 50), 0.03);
    this.since += Math.min(ms, 50);
    if (this.since < 2500) return;
    if (this.slow > SLOW_MS && this.scaleDown > MIN_SCALE) {
      const helped = this.slowAtCut === 0 || this.slow < this.slowAtCut * 0.94;
      if (!helped && ++this.useless >= 2) {
        // A 30 Hz battery mode or a busy processor. A blurred picture would not make it faster.
        this.settled = true;
        this.rescale(1);
        return;
      }
      this.slowAtCut = this.slow;
      this.rescale(Math.max(MIN_SCALE, this.scaleDown - 0.12));
    } else if (this.slow < FAST_MS && this.scaleDown < 1 && this.since > 9000 && this.raises < 3) {
      this.raises++;
      this.slowAtCut = 0;
      this.rescale(Math.min(1, this.scaleDown + 0.12));
    }
  }

  private rescale(k: number): void {
    this.scaleDown = k;
    this.bloom = k >= 0.7;
    this.since = 0;
    this.slow = 16;
    this.resize(this.cssW, this.cssH);
  }

  /** Each run gives the automatic picture a new chance. */
  freshPace(): void {
    this.settled = false;
    this.since = this.useless = this.raises = this.slowAtCut = 0;
    this.slow = 16;
  }

  async stage(id: string, props: readonly string[]): Promise<void> {
    this.tile = await this.assets.ground(id);
    this.stageProps = props;
    this.paved = id === 'ruins';
    this.mood = id === 'snow' ? [0.98, 1.03, 1.1] : id === 'ruins' ? [1.1, 0.97, 0.95] : [1, 1.02, 1];
  }

  /** A new field starts at once, without the look of the last one. */
  snap(x: number, y: number): void {
    this.paper = 0;
    this.zoom = this.zoomTo = 1;
    this.cx = x;
    this.cy = y + (this.lift * this.halfH) / SQUASH;
  }

  private bind(p: { p: WebGLProgram; u: (n: string) => WebGLUniformLocation | null }, v: View): void {
    const gl = this.gl;
    gl.useProgram(p.p);
    const z = 1 - v.punch * 0.045;
    gl.uniform4f(p.u('uCam'), this.cx, this.cy, this.halfW * z, this.halfH * z);
    gl.uniform2f(p.u('uShake'), v.sx, v.sy);
  }

  private tex(unit: number, t: WebGLTexture, loc: WebGLUniformLocation | null): void {
    const gl = this.gl;
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.uniform1i(loc, unit);
  }

  // ------------------------------------------------------------- writers

  mark(x: number, y: number, hw: number, hh: number, rot: number, lift: number, kind: number, up: number, c: Rgb, a: number, p0 = 0, p1 = 0, p2 = 0, add = 0): void {
    const o = this.shB.next();
    if (o < 0) return;
    const d = this.shB.data;
    d[o] = x; d[o + 1] = y; d[o + 2] = hw; d[o + 3] = hh;
    d[o + 4] = rot; d[o + 5] = lift; d[o + 6] = kind; d[o + 7] = up;
    d[o + 8] = c[0]; d[o + 9] = c[1]; d[o + 10] = c[2]; d[o + 11] = a;
    d[o + 12] = p0; d[o + 13] = p1; d[o + 14] = p2; d[o + 15] = add;
  }

  private put(x: number, y: number, w: number, h: number, ax: number, ay: number, lift: number, tex: number, u: number, v: number, uw: number, vh: number, t: Rgb, amt: number, alpha: number, lean = 0, add = 0): void {
    const o = this.spB.next();
    if (o < 0) return;
    const d = this.spB.data;
    d[o] = x; d[o + 1] = y; d[o + 2] = w; d[o + 3] = h;
    d[o + 4] = ax; d[o + 5] = ay; d[o + 6] = lift; d[o + 7] = tex;
    d[o + 8] = u; d[o + 9] = v; d[o + 10] = uw; d[o + 11] = vh;
    d[o + 12] = t[0]; d[o + 13] = t[1]; d[o + 14] = t[2]; d[o + 15] = amt;
    d[o + 16] = alpha; d[o + 17] = lean; d[o + 18] = add; d[o + 19] = 0;
  }

  private seen(x: number, y: number, r: number): boolean {
    return Math.abs(x - this.cx) < this.halfW + r && Math.abs(y - this.cy) * SQUASH < this.halfH + r;
  }

  flip(sheet: Sheet | undefined, layer: number, x: number, y: number, rot: number, scale: number, time: number, dur: number, loop: boolean, flip: boolean, alpha: number, ink: Ink, gain: number): void {
    if (!sheet?.tex || time < 0 || this.itemN >= this.items.length) return;
    const w = sheet.span * scale, h = (w * sheet.h) / sheet.w;
    if (!this.seen(x, y, Math.max(w, h))) return;
    let f: number, next: number;
    if (loop) {
      f = (time * sheet.fps) % sheet.n;
      next = (Math.floor(f) + 1) % sheet.n;
    } else {
      f = (time / dur) * (sheet.n - 1);
      if (f >= sheet.n - 1) return;
      next = Math.floor(f) + 1;
    }
    const i = this.items[this.itemN++]!;
    const upright = sheet.view === 'tilt';
    i.sheet = sheet; i.layer = layer; i.x = x; i.y = y; i.w = w; i.h = h; i.rot = upright ? 0 : rot; i.mode = (upright ? 1 : 0) + (flip !== (FX_UPRIGHT.has(sheet.id) && Math.cos(rot) < 0) ? 2 : 0);
    i.f = Math.floor(f); i.next = next; i.mix = f - Math.floor(f); i.alpha = alpha; i.ink = ink; i.gain = gain;
  }

  /** Layer 0 lies on the ground, 1 stands above the figures, 2 holds enemy bolts above everything. */
  private drawFx(layer: number, w: World): void {
    const gl = this.gl, b = this.fxB;
    const list = this.items.slice(0, this.itemN).filter((i) => i.layer === layer);
    if (!list.length) return;
    list.sort((a, c) => (orderOf(a.sheet.id) < orderOf(c.sheet.id) ? -1 : orderOf(a.sheet.id) > orderOf(c.sheet.id) ? 1 : 0));
    b.n = 0;
    const runs: { sheet: Sheet; from: number; n: number }[] = [];
    for (const i of list) {
      const o = b.next();
      if (o < 0) break;
      const d = b.data, s = i.sheet;
      d[o] = i.x; d[o + 1] = i.y; d[o + 2] = i.w; d[o + 3] = i.h;
      d[o + 4] = i.rot; d[o + 5] = i.mode; d[o + 6] = s.anchor[0]; d[o + 7] = s.anchor[1];
      d[o + 8] = (i.f % s.cols) * s.cu; d[o + 9] = Math.floor(i.f / s.cols) * s.cv;
      d[o + 10] = (i.next % s.cols) * s.cu; d[o + 11] = Math.floor(i.next / s.cols) * s.cv;
      d[o + 12] = i.mix; d[o + 13] = i.alpha; d[o + 14] = i.ink.row; d[o + 15] = i.gain;
      const last = runs[runs.length - 1];
      if (last && last.sheet === s) last.n++;
      else runs.push({ sheet: s, from: b.n - 1, n: 1 });
    }
    b.upload();
    gl.uniform4f(this.fx.u('uHero'), w.hero.x, w.hero.y, 1.5, layer === 1 ? 0.38 : 1);
    this.tex(1, this.ramps.tex, this.fx.u('uRamp'));
    gl.uniform1f(this.fx.u('uRows'), this.ramps.rows);
    for (const r of runs) {
      this.tex(0, r.sheet.tex!, this.fx.u('uSheet'));
      gl.uniform2f(this.fx.u('uCell'), r.sheet.cu, r.sheet.cv);
      b.draw(r.from, r.n);
    }
  }

  private flushShapes(v: View, blend: 'over' | 'light' = 'over'): void {
    if (!this.shB.n) return;
    const gl = this.gl;
    this.bind(this.shape, v);
    // Light multiplies the ground, so it shows the brush texture instead of a flat glow.
    if (blend === 'light') gl.blendFunc(gl.DST_COLOR, gl.ONE);
    else gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    this.shB.upload();
    this.shB.draw();
    this.shB.n = 0;
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  }

  // ------------------------------------------------------------- frame

  frame(w: World, v: View, o: FrameOpts): void {
    const gl = this.gl;
    if (gl.isContextLost() || !this.scene || !this.tile) return;
    const h = w.hero;
    const k = 9;
    this.zoom = damp(this.zoom, this.zoomTo, 5, o.dt);
    this.halfW = this.baseW * this.zoom;
    this.halfH = this.baseH * this.zoom;
    this.paper = damp(this.paper, o.paper, o.paper ? 16 : 5, o.dt);
    this.cx = damp(this.cx, h.x + h.fx * (h.moving ? 0.55 : 0), k, o.dt);
    this.cy = damp(this.cy, h.y + h.fy * (h.moving ? 0.55 : 0) + (this.lift * this.halfH) / SQUASH, k, o.dt);
    this.collect(w, v, o);

    gl.bindFramebuffer(gl.FRAMEBUFFER, this.scene.fb);
    gl.viewport(0, 0, this.scene.w, this.scene.h);
    gl.disable(gl.BLEND);
    this.bind(this.ground, v);
    this.tex(0, this.tile, this.ground.u('uTile'));
    gl.uniform3f(this.ground.u('uMood'), ...this.mood);
    gl.uniform1f(this.ground.u('uPaved'), this.paved ? 1 : 0);
    gl.bindVertexArray(null);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.BLEND);

    this.lights(w, v);
    this.flushShapes(v, 'light');
    this.underfoot(w, v, o);
    this.flushShapes(v);
    this.bind(this.fx, v);
    this.drawFx(0, w);
    this.shadows(w);
    this.orbs(w, o.time);
    this.flushShapes(v);
    this.drawActors(w, v, o);
    this.bind(this.fx, v);
    this.drawFx(1, w);
    this.sparks(w, v);
    if (o.gather) gatherMarks(this, w, o.gather, o.time);
    this.flushShapes(v);
    this.warnings(w, v, o);
    this.drawNumbers(v);
    this.post(v, o);
    if (o.strokes.length) this.drawStrokes(v, o);
  }

  /** Draws again what decides over life and death: the hero, danger marks and enemy bolts. */
  private warnings(w: World, v: View, o: FrameOpts): void {
    this.dangerMarks(w, true);
    this.flushShapes(v);
    this.spB.n = 0;
    this.heroSprite(w, this.assets.chars, o, 0.97);
    this.spB.upload();
    this.bind(this.sprite, v);
    this.spriteTextures();
    this.spB.draw();
    if (!w.bolts.length) return;
    for (const b of w.bolts) this.mark(b.x, b.y, 0.93, 0.61, Math.atan2(b.vy, b.vx), 0, 0, 0, [0.02, 0.01, 0.01], 1.2);
    this.flushShapes(v);
    this.bind(this.fx, v);
    this.drawFx(2, w);
    for (const b of w.bolts) this.mark(b.x, b.y, 0.2, 0.2, 0, 0, 6, 0, [1, 0.96, 0.88], 1.1, 0, 0, 0, 0.6);
    this.flushShapes(v);
  }

  private dangerMarks(w: World, edgeOnly: boolean): void {
    const red = rgb(PALETTES.danger.light), sick = rgb(PALETTES.poison.light);
    const a = edgeOnly ? 1.1 : 0.85, e = edgeOnly ? 1 : 0;
    for (const z of w.hazards) {
      const c = z.palette === 'poison' ? sick : red;
      if (z.t >= z.warn) {
        // A pool shows its true border for as long as it hurts.
        if (edgeOnly && z.linger > 0) this.mark(z.x, z.y, z.r, z.r, 0, 0, 3, 0, c, 0.5, 1, 1);
        continue;
      }
      const k = z.t / z.warn;
      // On fire and gold, red alone disappears. A dark rim below it keeps the border readable.
      if (edgeOnly && z.shape === 'circle') this.mark(z.x, z.y, z.r * 1.05, z.r * 1.05, 0, 0, 3, 0, [0.03, 0.01, 0.01], 1, k, 1);
      if (z.shape === 'circle') this.mark(z.x, z.y, z.r, z.r, 0, 0, 3, 0, c, a, k, e);
      else this.mark(z.x + (Math.cos(z.rot) * z.len) / 2, z.y + (Math.sin(z.rot) * z.len) / 2, z.len / 2, z.r, z.rot, 0, 4, 0, c, a, k, e);
    }
  }

  private collect(w: World, v: View, o: FrameOpts): void {
    this.itemN = 0;
    const S = this.assets.sheets;
    // The formation circle turns in real time while the world stands still.
    if (o.ink > 0.02) this.flip(S.get('runecircle'), 0, w.hero.x, w.hero.y, 0, 0.8 + 0.2 * o.ink, o.time, 1, true, false, o.ink, this.ramps.ink('gold'), 1.15);
    if (w.traces.length) traceItems(this, w.traces, o.time);
    if (o.gather) gatherItems(this, w, o.gather, o.time);
    if (w.heaven) heavenItems(this, w, w.heaven, o.time);
    const def = (s: Sheet | undefined): PaletteId => s?.palette ?? 'metal';
    for (const f of v.fxs) {
      const s = S.get(f.id);
      this.flip(s, f.ground ? 0 : 1, f.x, f.y, f.rot, f.scale, f.t * f.speed, s?.dur ?? 1, false, f.flip, f.alpha, this.ramps.ink(f.palette ?? def(s), f.tint), 1);
    }
    for (const b of w.bodies) {
      if (!b.on || !b.sheet || b.fxT < 0) continue;
      const s = S.get(b.sheet);
      if (!s) continue;
      const c = b.cast, ink = b.palette ? this.ramps.ink(b.palette) : this.ramps.ink(c.tech.palette, c.mini ? null : c.tech.tint);
      if (b.worm) {
        bodyWorm(this, b, ink);
        continue;
      }
      let alpha = 1;
      if (b.loop) alpha = Math.min(1, b.fxT / 0.1 + 0.2) * (b.delay > 0 && !b.proj ? 0.5 : 1) * clamp((b.life - b.age) / 0.22);
      const grow = b.grow ? 0.7 + 1.05 * clamp(b.age / b.life) : 1;
      // Many copies on one spot would burn out to white, so finishing strikes stay a little dimmer.
      this.flip(s, b.layer === 'ground' ? 0 : 1, b.x, b.y, b.rot, b.scale * grow, b.fxT, b.show > 0 ? b.show : s.dur, b.loop, b.flip, alpha * (c.mini ? 0.85 : 1) * (b.sheet === 'bell' ? 0.7 : 1), ink, c.rune && !c.mini ? 1.2 : 1);
    }
    const aura = S.get('aura');
    const danger = this.ramps.ink('danger');
    let flames = 0;
    for (const e of w.foes) {
      if (!e.on) continue;
      if (e.elite || e.boss) this.flip(aura, 0, e.x, e.y, 0, e.boss ? 1.5 : 0.8, w.t, 1, true, false, 0.9, danger, 1);
      if (e.burn > 0 && flames++ < 46) this.flip(S.get('burn'), 1, e.x, e.y + 0.05, 0, 0.75 + e.r * 0.7, w.t + e.slot * 0.07, 1, true, false, 0.8, this.ramps.ink('fire'), 1);
    }
    const shard = S.get('shard');
    for (const b of w.bolts) this.flip(shard, 2, b.x, b.y, Math.atan2(b.vy, b.vx), 0.95, b.age, 1, true, false, 1, this.ramps.ink(b.palette), 1.25);
    for (const z of w.hazards) {
      if (z.linger > 0 && z.t > z.warn) this.flip(S.get('venom'), 0, z.x, z.y, 0, z.r * 0.7, z.t, 1, true, false, 0.8 * clamp((z.warn + z.linger - z.t) * 2), this.ramps.ink(z.palette === 'poison' ? 'poison' : 'blood'), 1);
    }
  }

  private lights(w: World, v: View): void {
    // Lights multiply the ground. Many copies of one effect share its light, or they would burn a white disc.
    const copies = new Map<Sheet, number>();
    for (let i = 0; i < this.itemN; i++) {
      const it = this.items[i]!;
      if (it.w >= 1.5) copies.set(it.sheet, (copies.get(it.sheet) ?? 0) + 1);
    }
    let n = 0;
    for (let i = 0; i < this.itemN && n < 54; i++) {
      const it = this.items[i]!;
      if (it.w < 1.5) continue;
      n++;
      const s = it.sheet, up = it.mode % 2 === 1;
      const ox = (0.5 - s.anchor[0]) * it.w, k = s.loop ? 0.55 : Math.pow(1 - it.f / s.n, 1.4);
      const x = up ? it.x : it.x + Math.cos(it.rot) * ox, y = up ? it.y : it.y + Math.sin(it.rot) * ox;
      const r = Math.max(it.w, it.h) * (up ? 0.55 : 0.62);
      this.mark(x, y, r, r, 0, 0, 5, 0, it.ink.light, (1.5 * k * it.alpha) / copies.get(s)!, 0, 0, 0, 1);
    }
    const h = w.hero;
    this.mark(h.x, h.y, 4.2, 4.2, 0, 0, 5, 0, [0.75, 0.86, 0.9], 0.55, 0, 0, 0, 1);
    if (v.flash > 0) this.mark(h.x, h.y, 14, 14, 0, 0, 5, 0, [1, 0.9, 0.6], v.flash, 0, 0, 0, 1);
  }

  private underfoot(w: World, v: View, o: FrameOpts): void {
    for (const s of v.stains) {
      if (this.seen(s.x, s.y, 2)) this.mark(s.x, s.y, s.r * 1.25, s.r * 1.25, s.rot, 0, 9, 0, [0.03, 0.045, 0.05], 0.62 * clamp((14 - s.t) / 5) * smooth(0, 0.18, s.t), s.seed);
    }
    this.dangerMarks(w, false);
    if (v.goals.length) goalMarks(this, v.goals, o.time);
    for (const r of v.rings) {
      const k = r.t / r.dur, c = rgb(PALETTES[r.palette].light), R = r.r * (0.25 + 0.75 * (1 - Math.pow(1 - k, 2.2)));
      this.mark(r.x, r.y, R * 1.12, R * 1.12, 0, 0, 2, 0, c, (1 - k) * 1.1, 0.88, 0.1, 0, 0.9);
    }
  }

  private shadows(w: World): void {
    const c: Rgb = [0.01, 0.02, 0.025];
    const h = w.hero;
    this.mark(h.x, h.y, 0.52, 0.46, 0, 0, 0, 0, c, 0.62);
    for (const e of w.foes) if (e.on && this.seen(e.x, e.y, 2)) this.mark(e.x, e.y, e.r * 1.35, e.r * 1.15, 0, 0, 0, 0, c, 0.55);
    for (const p of w.pickups) if (p.kind !== 'xp' && this.seen(p.x, p.y, 1)) this.mark(p.x, p.y, 0.4, 0.36, 0, 0, 0, 0, c, 0.5);
  }

  private orbs(w: World, time: number): void {
    const jade: Rgb = [0.42, 0.92, 0.68], blue: Rgb = [0.45, 0.78, 1], gold: Rgb = [1, 0.8, 0.36];
    for (const p of w.pickups) {
      if (!this.seen(p.x, p.y, 1)) continue;
      const bob = Math.sin(time * 4 + p.x * 3) * 0.05;
      if (p.kind === 'xp') {
        const s = p.value > 12 ? 0.42 : p.value > 3 ? 0.34 : 0.25;
        this.mark(p.x, p.y, s, s, 0, 0.12 + bob, 1, 1, p.value > 12 ? gold : p.value > 3 ? blue : jade, 0.95, 0, 0, 0, 0.8);
      } else {
        const c = p.kind === 'bun' ? ([1, 0.92, 0.82] as Rgb) : p.kind === 'magnet' ? jade : gold;
        const a = Math.sin(time * 3) * 0.15;
        this.mark(p.x, p.y, 0.85, 0.85, 0, 0.3, 6, 1, c, 0.4, 0, 0, 0, 1);
        if (p.kind === 'bun') this.mark(p.x, p.y, 0.3, 0.25, 0, 0.28 + bob, 0, 1, c, 1.6);
        else if (p.kind === 'magnet') this.mark(p.x, p.y, 0.36, 0.36, time * 2, 0.32 + bob, 12, 1, c, 1);
        else this.mark(p.x, p.y, p.kind === 'chest' ? 0.34 : 0.22, 0.26, a, 0.32 + bob, 10, 1, c, 1, 1);
      }
    }
  }

  private frameUv(s: SpriteInfo, frame: number, atlas: { w: number; h: number }, face: number): [number, number, number, number] {
    const x = s.x + (frame % s.n) * s.w;
    // Half a pixel of inset keeps neighbours out of the filter.
    const u = (x + 0.5) / atlas.w, uw = (s.w - 1) / atlas.w;
    return [face < 0 ? u + uw : u, (s.y + 0.5) / atlas.h, face < 0 ? -uw : uw, (s.h - 1) / atlas.h];
  }

  private drawActors(w: World, v: View, o: FrameOpts): void {
    const A = this.actors, h = w.hero;
    A.length = 0;
    w.foes.forEach((e, i) => e.on && this.seen(e.x, e.y, 3) && A.push({ y: e.y, kind: 1, ref: i }));
    A.push({ y: h.y, kind: 0, ref: 0 });
    const cell = 4.6;
    const x0 = Math.floor((this.cx - this.halfW - 3) / cell), x1 = Math.ceil((this.cx + this.halfW + 3) / cell);
    const y0 = Math.floor((this.cy - this.halfH / SQUASH - 2) / cell), y1 = Math.ceil((this.cy + this.halfH / SQUASH + 6) / cell);
    const props: { x: number; y: number; id: string }[] = [];
    for (let gx = x0; gx <= x1; gx++) {
      for (let gy = y0; gy <= y1; gy++) {
        if (cellHash(gx, gy, 1) > 0.3 || (Math.abs(gx) < 1 && Math.abs(gy) < 1)) continue;
        const x = (gx + 0.15 + cellHash(gx, gy, 2) * 0.7) * cell, y = (gy + 0.15 + cellHash(gx, gy, 3) * 0.7) * cell;
        const id = this.stageProps[Math.floor(cellHash(gx, gy, 4) * this.stageProps.length)];
        if (!id) continue;
        A.push({ y, kind: 2, ref: props.length });
        // The moon shadow is baked in, so a prop is never mirrored.
        props.push({ x, y, id });
      }
    }
    A.sort((a, b) => a.y - b.y);
    this.spB.n = 0;
    const C = this.assets.chars, P = this.assets.props;
    for (const a of A) {
      if (a.kind === 1) this.foe(w.foes[a.ref]!, C);
      else if (a.kind === 2) {
        const p = props[a.ref]!, s = P.sprites[p.id];
        if (!s) continue;
        const sh = (s.span * s.h) / s.w;
        // A tall prop fades when the hero stands behind it.
        const hide = h.y < p.y && h.y > p.y - sh * 1.1 && Math.abs(h.x - p.x) < s.span * 0.42;
        this.put(p.x, p.y, s.span, sh, s.anchor[0], s.anchor[1], 0, 1, ...this.frameUv(s, 0, P, 1), WHITE, 0, hide ? 0.4 : 1);
      } else this.heroSprite(w, C, o);
    }
    const gl = this.gl;
    this.spB.upload();
    this.bind(this.sprite, v);
    this.spriteTextures();
    this.spB.draw();
    void gl;
  }

  private spriteTextures(): void {
    this.tex(0, this.assets.chars.tex, this.sprite.u('uT0'));
    this.tex(1, this.assets.props.tex, this.sprite.u('uT1'));
    this.tex(2, this.font, this.sprite.u('uT2'));
  }

  private foe(e: Enemy, C: Assets['chars']): void {
    const s = C.sprites[e.def.id];
    if (!s) return;
    const still = e.freeze > 0 || e.stun > 0;
    const f = Math.floor((e.anim * s.n) / 1.05) % s.n;
    let t = WHITE, k = 0;
    if (e.aimed) { t = GOLDEN; k = 0.55; }
    else if (e.flash > 0) k = 0.75;
    else if (e.freeze > 0) { t = FROZEN; k = 0.6; }
    else if (e.poison > 0) { t = SICK; k = 0.28; }
    else if (e.bleed > 0) { t = CUT; k = 0.24; }
    else if (e.chill > 0) { t = FROZEN; k = 0.26; }
    else if (e.burn > 0) { t = HOT; k = 0.2; }
    else if (e.state === 1 && !e.boss) { t = HOT; k = 0.35; }
    const w = s.span * e.scale, pop = e.born < 0.25 ? e.born * 4 : 1;
    const lean = still ? Math.sin(e.born * 60) * 0.02 : clamp(e.kx * 0.02, -0.25, 0.25);
    this.put(e.x, e.y, w, (w * s.h) / s.w, e.face < 0 ? 1 - s.anchor[0] : s.anchor[0], s.anchor[1], 0, 0, ...this.frameUv(s, f, C, e.face), t, k, pop, lean);
  }

  private heroSprite(w: World, C: Assets['chars'], o: FrameOpts, alpha = 1): void {
    const h = w.hero, s = C.sprites[o.heroId];
    if (!s) return;
    const f = h.moving || h.dash > 0 ? Math.floor(h.anim * s.n * 0.95) % s.n : 0;
    const breathe = h.moving ? 0 : Math.sin(o.time * 2.4) * 0.02;
    const W = s.span, H = (W * s.h) / s.w;
    // Gathered force lifts the hero off the ground.
    const rise = o.gather ? 0.07 * o.gather.layers + 0.05 * Math.sin(o.time * 5) : w.heaven && !w.heaven.done ? 0.7 + 0.08 * Math.sin(o.time * 4) : 0;
    const ax = h.face < 0 ? 1 - s.anchor[0] : s.anchor[0];
    const uv = this.frameUv(s, f, C, h.face);
    if (h.dash > 0 && alpha === 1) {
      for (let i = 3; i > 0; i--) this.put(h.x - h.fx * i * 0.55, h.y - h.fy * i * 0.55, W, H, ax, s.anchor[1], 0, 0, ...uv, [0.6, 0.85, 1], 0.85, 0.4 - i * 0.1, h.fx * 0.12);
    }
    const blink = h.safe > 0 && h.dash <= 0 && h.hurt > 0 ? 0.55 + 0.45 * Math.sin(o.time * 50) : 1;
    this.put(h.x, h.y, W, H * (1 + breathe), ax, s.anchor[1], rise, 0, ...uv, h.hurt > 0 ? [1, 0.3, 0.25] : WHITE, h.hurt > 0 ? h.hurt * 2 : 0, blink * alpha, h.moving ? h.fx * 0.05 : 0);
  }

  private sparks(w: World, v: View): void {
    const p = v.parts;
    for (let i = 0; i < v.partN; i++) {
      const o = i * 12, look = v.looks[p[o + 9]!]!;
      const k = p[o + 6]! / p[o + 7]!, c = look.c[p[o + 10]!]!, s = p[o + 8]!, a = clamp((1 - k) * 2);
      if (look.kind === 7) {
        const rot = Math.atan2(p[o + 4]! * SQUASH - p[o + 5]!, p[o + 3]!);
        this.mark(p[o]!, p[o + 1]!, s, 0.035, rot, p[o + 2]!, 7, 1, c, a, 0, 0, 0, look.add);
      } else this.mark(p[o]!, p[o + 1]!, s, look.kind === 8 ? s * 0.62 : s, look.kind === 8 ? p[o + 11]! : 0, p[o + 2]!, look.kind, 1, c, a, 0, 0, 0, look.add);
    }
    for (const b of v.boltsShown) {
      const c = rgb(PALETTES[b.palette].light), a = 1 - b.t / 0.2;
      this.path(b.pts, 0.3, 0.13 + a * 0.08, c, a * 1.2);
    }
    const h = w.hero;
    if (h.shield > 0) {
      const k = clamp(h.shield / (h.max * 0.3));
      this.mark(h.x, h.y, 0.95, 1.1, 0, 0.62, 2, 1, [1, 0.84, 0.42], 0.25 + k * 0.5, 0.84, 0.12, 0, 0.9);
    }
    for (const e of w.foes) {
      if (!e.on || !e.elite) continue;
      const up = 2.5 * e.scale * 0.8;
      this.mark(e.x, e.y, 0.72, 0.075, 0, up, 10, 1, [0.05, 0.07, 0.07], 0.8, 1);
      this.mark(e.x, e.y, 0.68, 0.045, 0, up, 10, 1, [0.92, 0.3, 0.22], 1, clamp(e.hp / e.max));
    }
  }

  /** A glowing line through world points [x, y, x, y, ...]. */
  private path(pts: readonly number[], lift: number, width: number, c: Rgb, a: number): void {
    for (let i = 2; i < pts.length; i += 2) {
      const x0 = pts[i - 2]!, y0 = pts[i - 1]! * SQUASH, x1 = pts[i]!, y1 = pts[i + 1]! * SQUASH;
      const L = Math.hypot(x1 - x0, y1 - y0);
      this.mark((x0 + x1) / 2, (y0 + y1) / 2 / SQUASH, L / 2 + width * 0.35, width, Math.atan2(y1 - y0, x1 - x0), lift, 11, 1, c, a, 0, 0, 0, 1);
    }
  }

  private drawNumbers(v: View): void {
    if (!v.numbers.length) return;
    this.spB.n = 0;
    for (const q of v.numbers) {
      if (!this.seen(q.x, q.y, 1)) continue;
      const L = NUMBER_LOOK[q.kind], life = q.kind === 'hit' || q.kind === 'dot' ? 0.6 : 0.95;
      const k = q.t / life, up = (1 - Math.pow(1 - k, 3)) * (q.kind === 'crit' || q.kind === 'star' ? 1.15 : 0.8);
      const pop = k < 0.14 ? lerp(1.75, 1, k / 0.14) : 1, a = clamp((1 - k) * 3);
      const size = L.s * pop * 1.35, str = (q.kind === 'heal' ? '+' : '') + short(q.v);
      let total = 0;
      for (const ch of str) total += (this.glyphs.get(ch)?.w ?? 0) - 0.0;
      const px = size / this.fontH, squeeze = 0.8;
      let x = q.x + q.dx * k - (total * px * squeeze) / 2;
      for (const ch of str) {
        const g = this.glyphs.get(ch);
        if (!g) continue;
        this.put(x, q.y, g.w * px, size, 0, 0.5, 0.35 + up, 2, g.u, 0, g.w, 1, L.c, 0, a);
        // Tint multiplies here, so the dark outline stays dark.
        const o = (this.spB.n - 1) * this.spB.size;
        this.spB.data[o + 12] = L.c[0]; this.spB.data[o + 13] = L.c[1]; this.spB.data[o + 14] = L.c[2]; this.spB.data[o + 19] = 1;
        x += g.w * px * squeeze;
      }
    }
    this.spB.upload();
    this.bind(this.sprite, v);
    this.spriteTextures();
    this.spB.draw();
  }

  private post(v: View, o: FrameOpts): void {
    const gl = this.gl, S = this.scene!;
    gl.disable(gl.BLEND);
    gl.bindVertexArray(null);
    if (this.bloom) {
      const H = this.half!, G = this.glow!;
      gl.useProgram(this.copy.p);
      gl.viewport(0, 0, H.w, H.h);
      const pass = (from: WebGLTexture, to: Target, mode: number, px: number, py: number): void => {
        gl.bindFramebuffer(gl.FRAMEBUFFER, to.fb);
        this.tex(0, from, this.copy.u('uSrc'));
        gl.uniform1f(this.copy.u('uMode'), mode);
        gl.uniform2f(this.copy.u('uPx'), px, py);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      };
      pass(S.tex, H, 0, 1 / S.w, 1 / S.h);
      pass(H.tex, G, 1, 1.4 / H.w, 1.4 / H.h);
      pass(G.tex, H, 1, 3.2 / H.w, 3.2 / H.h);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, S.w, S.h);
    const f = this.final;
    gl.useProgram(f.p);
    this.tex(0, S.tex, f.u('uScene'));
    this.tex(1, this.half!.tex, f.u('uBloom'));
    gl.uniform1f(f.u('uGlow'), this.bloom ? 0.62 : 0);
    gl.uniform1f(f.u('uInk'), o.ink);
    gl.uniform1f(f.u('uHurt'), v.hurt);
    gl.uniform1f(f.u('uAspect'), S.w / S.h);
    gl.uniform3f(f.u('uFlash'), v.flash * 0.25, v.flash * 0.2, v.flash * 0.1);
    gl.uniform1f(f.u('uPaper'), this.paper < 0.004 ? 0 : this.paper);
    gl.uniform1f(f.u('uImpact'), v.impact > 0.4 ? 1 : v.impact / 0.4);
    gl.uniform2f(f.u('uGrain'), this.cx * 0.031, this.cy * 0.025);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.BLEND);
  }

  /** Rune strokes. They go straight to the screen, above the dark ink world. */
  private drawStrokes(v: View, o: FrameOpts): void {
    this.shB.n = 0;
    const calm = { ...v, sx: 0, sy: 0, punch: 0 } as View;
    for (const s of o.strokes) {
      const pts: number[] = [];
      for (const [x, y] of s.pts) pts.push(this.cx + (x / this.cssW * 2 - 1) * this.halfW, this.cy + ((y / this.cssH * 2 - 1) * this.halfH) / SQUASH);
      if (pts.length < 4) continue;
      this.path(pts, 0, 0.34 * s.heat, s.colour, 0.3 * s.fade);
      this.path(pts, 0, 0.15 * s.heat, s.colour, 0.95 * s.fade);
    }
    this.flushShapes(calm);
  }

  toScreen(x: number, y: number): [number, number] {
    return [(((x - this.cx) / this.halfW + 1) / 2) * this.cssW, ((((y - this.cy) * SQUASH) / this.halfH + 1) / 2) * this.cssH];
  }

  /** Screen pixels to world units on the ground. */
  toWorld(x: number, y: number): [number, number] {
    return [this.cx + (x / this.cssW * 2 - 1) * this.halfW, this.cy + ((y / this.cssH * 2 - 1) * this.halfH) / SQUASH];
  }
}
