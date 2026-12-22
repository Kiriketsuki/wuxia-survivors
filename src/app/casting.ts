import { clamp, hypot, lerp } from '../core/math.ts';
import { MOVES, type MoveId } from '../data/movements.ts';
import type { GatherLook } from '../render/rites.ts';
import type { View } from '../render/view.ts';
import { FORMS } from '../sim/forms.ts';
import { distance, lengthOf, makePath, type Path, type Spot, trim } from '../sim/path.ts';
import { type Strand, strands } from '../sim/strands.ts';
import { chainOf } from '../sim/traces.ts';
import { elemOf, inkLength, LAYER_COST, LAYERS } from '../sim/will.ts';
import { RUNE_COST, type World } from '../sim/world.ts';
import { compile, type Technique } from '../technique/compile.ts';
import { RunePad } from './draw.ts';
import { sound } from './sound.ts';
import * as S from './store.ts';

/** What the casting needs from the game. */
export interface CastHost {
  readonly world: World | null;
  readonly practice: boolean;
  readonly view: View;
  /** CSS pixels for one world unit. */
  readonly unit: number;
  readonly squash: number;
  buzz(ms: number): void;
  tell(text: string, seconds?: number): void;
  /** Ends the touch that steers. */
  letGo(): void;
  /** Gives the stick back to a thumb that still rests on the glass. */
  takeUp(): void;
  onCast(out: { tech: Technique; fresh: boolean }, how: Throw): void;
}

/** How the player made a cast. */
export interface Throw {
  readonly ids: readonly MoveId[];
  readonly layers: number;
  readonly painted: boolean;
  /** Drawn by hand, picked from the page, or repeated with a long press on the brush. */
  readonly how: 'drawn' | 'picked' | 'again';
}

/** A thumb that holds still this long after a rune starts to gather force. */
const HOLD = 0.24;
/** The stroke may also be the start of a longer rune. Then the player gets time to look at the lines and go on. */
const HOLD_UNSURE = 0.46;
/** A rest this short already marks the end of a rune, when the thumb then drags on. */
const PAUSE = 0.09;
const HOLD_SLOP = 5;
const LAYER_TIME = 0.27;
/** The thumb moves a short way, and the brush tip on the ground moves this much farther. */
const GAIN = 2.1;
/** A shorter line is no path. Then the technique finds its own target. */
const MIN_PATH = 1.6;
const SLOW = 0.05;
const GATHER_SPEED = 0.16;
/** Time to look for the next rune. The world stands almost still, so a long wait is cheap. */
const CAST_WAIT = 3;
/** A player who still learns reads first. */
const CALM_WAIT = 9;
const FULL_WAIT = 0.9;
const OPEN_LIMIT = 14;
const REPEAT_QUALITY = 0.45;
const PICK_SCORE = 0.52;
const REFRESH = 0.07;
const GATHER_LIMIT = 14;

interface Gather {
  readonly ids: readonly MoveId[];
  readonly quality: number;
  readonly tech: Technique;
  readonly max: number;
  layers: number;
  t: number;
  px: number;
  py: number;
  tip: [number, number];
  readonly raw: Spot[];
  path: Path | null;
  lines: readonly Strand[];
  stale: boolean;
  /** Old strokes on the ground that the path would set off. */
  chain: number;
  look: number;
  /** The thumb started on the brush button. */
  readonly fromBrush: boolean;
}

/** Everything between the press of the brush and the strike: runes, gathered force and the painted path. */
export class Casting {
  readonly pad = new RunePad();
  gather: Gather | null = null;
  /** Speed of the world while the player casts. */
  speed = SLOW;
  private readonly host: CastHost;
  private waited = 0;
  private still = 0;
  private restX = 0;
  private restY = 0;
  private under: MoveId | null = null;
  private brush: { t: number; x: number; y: number; far: number } | null = null;
  private last: readonly MoveId[] = [];
  private peekT = 0;

  constructor(host: CastHost) {
    this.host = host;
  }

  reset(): void {
    this.last = [];
    this.drop();
  }

  /** Forgets the runes and the gathered force. It costs no qi. */
  private drop(): void {
    for (const e of this.host.world?.foes ?? []) e.aimed = false;
    for (const t of this.host.world?.traces ?? []) t.called = false;
    this.pad.clear();
    this.gather = null;
    this.brush = null;
    this.speed = SLOW;
    this.still = this.waited = 0;
    S.chain.value = [];
    S.guides.value = [];
    S.gather.value = null;
    S.castIn.value = 0;
    S.holding.value = null;
  }

  /** Rune mode is open. */
  get open(): boolean {
    return S.phase.value === 'draw';
  }

  private get maxChain(): number {
    return this.host.practice ? 3 : this.host.world!.maxChain;
  }

  private affordable(): number {
    const qi = this.host.world?.hero.qi ?? 0;
    return Math.min(this.maxChain, RUNE_COST.filter((c) => c <= qi).length);
  }

  /** Qi that the gathered force has already taken from the display. The world takes it when the technique leaves. */
  get spent(): number {
    const g = this.gather;
    return g ? RUNE_COST[g.ids.length - 1]! + (g.layers - 1) * LAYER_COST : 0;
  }

  /** The chain that a long press on the brush repeats. */
  get again(): readonly MoveId[] {
    const w = this.host.world;
    if (!w) return [];
    const ids = this.last.length ? this.last : w.loadout.ready[0]?.tech.parts ?? [w.cfg.hero.start];
    return ids.slice(0, Math.max(1, this.affordable()));
  }

  // ------------------------------------------------------------- the brush button

  brushDown(x: number, y: number): void {
    if (S.phase.value === 'draw') {
      if (this.gather) this.close();
      else if (this.pad.runes.length) this.castNow();
      else this.close();
      return;
    }
    if (this.start()) this.brush = { t: 0, x, y, far: 0 };
  }

  brushMove(x: number, y: number): void {
    const b = this.brush;
    if (!b) return;
    b.far = Math.max(b.far, hypot(x - b.x, y - b.y));
    b.x = x;
    b.y = y;
    if (this.gather) this.aim(x, y);
    else if (b.far > 16) this.repeat();
  }

  brushUp(): void {
    if (!this.brush) return;
    this.brush = null;
    if (this.gather?.fromBrush) this.release();
  }

  /** The system took the touch from the button. The force goes back and costs nothing. */
  brushCancel(): void {
    if (!this.brush) return;
    this.brush = null;
    if (this.gather?.fromBrush) this.close();
  }

  private repeat(): void {
    const b = this.brush!;
    this.collect(this.again, REPEAT_QUALITY, b.x, b.y, true);
  }

  // ------------------------------------------------------------- rune mode

  /** Opens rune mode. Returns false when the hero has no qi for a rune. */
  start(): boolean {
    const w = this.host.world;
    if (!w || S.phase.value !== 'fight' || w.over) return false;
    if (w.hero.qi < RUNE_COST[0]) {
      sound.play('runeFail');
      this.host.tell('Not enough qi. It returns with time and with kills.');
      return false;
    }
    this.host.letGo();
    this.drop();
    S.missed.value = 0;
    S.maxChain.value = this.maxChain;
    S.phase.value = 'draw';
    sound.play('runeOpen');
    this.host.buzz(15);
    return true;
  }

  close(): void {
    if (S.phase.value !== 'draw') return;
    this.drop();
    S.phase.value = 'fight';
    this.host.takeUp();
  }

  /** Takes back the last rune of the chain. */
  undo(): void {
    if (S.phase.value !== 'draw' || this.gather || !this.pad.undo()) return;
    S.chain.value = [...this.pad.runes];
    S.castIn.value = 0;
    sound.play('back');
  }

  strokeStart(x: number, y: number): boolean {
    if (this.gather) return false;
    this.still = 0;
    this.restX = x;
    this.restY = y;
    this.under = runeAt(x, y);
    S.castIn.value = 0;
    if (this.pad.runes.length >= this.affordable()) {
      // The chain is full, so a touch can only mean that the player wants to gather force.
      this.pad.idle = 0;
      this.collectPad(x, y);
      return true;
    }
    this.pad.begin(x, y);
    return true;
  }

  strokeMove(x: number, y: number): void {
    if (this.gather) {
      // The thumb that pressed the brush owns the path. Another finger must not pull it away.
      if (!this.gather.fromBrush) this.aim(x, y);
      return;
    }
    if (hypot(x - this.restX, y - this.restY) > HOLD_SLOP) {
      if (this.still > PAUSE && this.pad.large) this.pad.pause();
      this.still = 0;
      S.holding.value = null;
      this.restX = x;
      this.restY = y;
    }
    this.pad.move(x, y);
  }

  strokeEnd(): void {
    if (this.gather && !this.gather.fromBrush) {
      this.release();
      return;
    }
    if (!this.pad.down) return;
    S.holding.value = null;
    S.guides.value = [];
    const r = this.pad.end(S.known.value);
    if (r === 'small') {
      if (this.under) this.pick(this.under);
      return;
    }
    if (r === 'unknown') this.miss();
    else this.landed(r);
  }

  strokeCancel(): void {
    if (this.gather && !this.gather.fromBrush) {
      this.close();
      return;
    }
    this.pad.cancel();
    S.holding.value = null;
    S.guides.value = [];
  }

  private miss(): void {
    S.missed.value++;
    sound.play('runeFail');
    this.host.buzz(30);
  }

  private landed(r: S.Drawn): void {
    S.chain.value = [...this.pad.runes];
    sound.note(this.pad.runes.length - 1, r.score);
    sound.play('runeOk', 0.7);
    this.host.buzz(r.grade === 'perfect' ? 28 : 16);
  }

  /** A tap on a rune of the page writes it. A drawn one is stronger. */
  private pick(id: MoveId): void {
    this.landed(this.pad.add(id, PICK_SCORE, this.restX, this.restY));
  }

  // ------------------------------------------------------------- gathered force

  private collectPad(x: number, y: number): void {
    this.collect(this.pad.runes.map((r) => r.id), this.pad.quality(), x, y, false);
  }

  private collect(ids: readonly MoveId[], quality: number, x: number, y: number, fromBrush: boolean): void {
    const w = this.host.world;
    if (!w || !ids.length || this.gather) return;
    const cost = RUNE_COST[ids.length - 1]!;
    if (w.hero.qi < cost) return;
    const tech = compile(ids, (id) => Math.max(1, w.loadout.rank(id)));
    const max = Math.min(LAYERS, 1 + Math.floor((w.hero.qi - cost) / LAYER_COST));
    const at: [number, number] = [w.hero.x, w.hero.y];
    this.gather = { ids, quality, tech, max, layers: 1, t: 0, px: x, py: y, tip: at, raw: [[...at]], path: null, lines: [], stale: false, chain: 0, look: 0, fromBrush };
    S.guides.value = [];
    S.holding.value = null;
    this.show();
    sound.play('layer', 0.8);
    this.host.buzz(24);
  }

  /** The thumb moves, and the brush tip on the ground follows it farther. So a short reach covers the whole field. */
  private aim(x: number, y: number): void {
    const g = this.gather, w = this.host.world;
    if (!g || !w) return;
    const k = GAIN / this.host.unit, W = w.viewW - 0.4, H = w.viewH - 0.8;
    g.tip[0] = clamp(g.tip[0] + (x - g.px) * k, w.hero.x - W, w.hero.x + W);
    g.tip[1] = clamp(g.tip[1] + ((y - g.py) * k) / this.host.squash, w.hero.y - H, w.hero.y + H);
    g.px = x;
    g.py = y;
    const end = g.raw[g.raw.length - 1]!;
    if (hypot(g.tip[0] - end[0], g.tip[1] - end[1]) < 0.25) return;
    g.raw.push([g.tip[0], g.tip[1]]);
    trim(g.raw, inkLength(g.layers));
    g.stale = true;
  }

  private release(): void {
    const g = this.gather!, w = this.host.world!;
    const painted = !!this.pathOf(g);
    const out = w.drawn(g.ids, g.quality, { layers: g.layers, path: g.path });
    this.finish(out, { ids: g.ids, layers: g.layers, painted, how: g.fromBrush ? 'again' : this.hand });
  }

  /** Casts at once, without gathered force. The technique finds its own target. */
  castNow(): void {
    const ids = this.pad.runes.map((r) => r.id);
    this.finish(this.host.world!.drawn(ids, this.pad.quality()), { ids, layers: 1, painted: false, how: this.hand });
  }

  private get hand(): Throw['how'] {
    return this.pad.runes.every((r) => r.score === PICK_SCORE) ? 'picked' : 'drawn';
  }

  private finish(out: { tech: Technique; fresh: boolean } | null, how: Throw): void {
    if (out) this.last = how.ids;
    this.close();
    if (out) this.host.onCast(out, how);
  }

  private pathOf(g: Gather): Path | null {
    g.path = lengthOf(g.raw) >= MIN_PATH ? makePath(g.raw) : null;
    return g.path;
  }

  private show(caught = 0): void {
    const g = this.gather!;
    S.gather.value = { ids: g.ids, layers: g.layers, max: g.max, name: g.tech.name, cn: g.tech.cn, art: !!g.tech.art, elem: MOVES[g.ids[0]!].elem, painted: !!g.path, caught, chain: g.chain };
  }

  // ------------------------------------------------------------- time

  step(real: number): void {
    const p = this.pad;
    p.step(real);
    if (this.gather) {
      this.stepGather(this.gather, real);
      return;
    }
    if (this.brush && (this.brush.t += real) >= HOLD) {
      this.repeat();
      return;
    }
    if (p.down) {
      this.stepStroke(real);
      return;
    }
    this.waited += real;
    if (p.runes.length) {
      const wait = p.runes.length >= this.affordable() ? FULL_WAIT : this.host.practice ? CALM_WAIT : CAST_WAIT;
      S.castIn.value = clamp(p.idle / wait);
      if (p.idle >= wait) this.castNow();
    } else if (this.waited > OPEN_LIMIT) this.close();
  }

  private stepStroke(real: number): void {
    const p = this.pad;
    this.still += real;
    if ((this.peekT -= real) <= 0) {
      this.peekT = 0.05;
      S.guides.value = p.foresee(S.known.value);
      const cut = p.split(S.known.value);
      if (cut) {
        const x = this.restX, y = this.restY;
        this.landed(cut.rune);
        this.collectPad(cut.x, cut.y);
        this.aim(x, y);
        return;
      }
    }
    const hold = !p.large || p.sure ? HOLD : HOLD_UNSURE;
    const ready = this.still > 0.08 && (p.large || !!this.under || p.runes.length > 0);
    if (!ready) S.holding.value = null;
    else S.holding.value = { x: this.restX, y: this.restY, k: clamp(this.still / hold), id: S.holding.value?.id ?? (p.large ? p.guess(S.known.value) : this.under) };
    if (this.still < hold) return;
    this.still = -Infinity;
    this.settle();
  }

  /** The thumb rests. The stroke becomes its rune, and force starts to gather. */
  private settle(): void {
    const p = this.pad, x = this.restX, y = this.restY;
    S.holding.value = null;
    if (!p.large) {
      p.cancel();
      if (this.under) this.pick(this.under);
      if (p.runes.length) this.collectPad(x, y);
      else p.begin(x, y);
      return;
    }
    const r = p.settle(S.known.value);
    // An unclear stroke stays under the thumb, so the player can go on with it.
    if (!r) return;
    this.landed(r);
    this.collectPad(x, y);
  }

  private stepGather(g: Gather, real: number): void {
    const w = this.host.world!;
    g.t += real;
    const want = Math.min(g.max, 1 + Math.floor(g.t / LAYER_TIME));
    if (want > g.layers) {
      g.layers = want;
      g.stale = true;
      this.host.buzz(want >= LAYERS ? 60 : 8 + want * 2);
      sound.layer(want);
      const pal = g.tech.palette;
      w.sink.ring(w.hero.x, w.hero.y, 1.6 + want * 0.5, 0.05, pal);
      if (want % 3 === 0) this.host.view.punch = 0.5 + want * 0.05;
      this.show(S.gather.value?.caught);
    }
    this.speed = lerp(SLOW, GATHER_SPEED, (g.layers - 1) / (LAYERS - 1));
    if ((g.look -= real) <= 0) {
      g.look = REFRESH;
      this.preview(g, w);
    }
    if (g.t > GATHER_LIMIT) this.release();
  }

  /** Works out the lines that the flow makes of the painted path, and the foes on them. */
  private preview(g: Gather, w: World): void {
    if (g.stale) {
      this.pathOf(g);
      g.lines = g.path ? strands(w, g.tech.mods, g.path) : [];
      g.stale = false;
      const elem = elemOf(g.tech), hot = new Set(g.lines.flatMap((l) => chainOf(w, l.path, elem)));
      for (const t of w.traces) t.called = hot.has(t);
      g.chain = hot.size;
    }
    const reach = this.reachOf(g, w);
    let n = 0;
    for (const e of w.foes) {
      e.aimed = e.on && g.lines.some((l) => distance(l.path, e.x, e.y) < reach + e.r);
      if (e.aimed) n++;
    }
    const now = S.gather.value;
    if (now && (now.caught !== n || now.painted !== !!g.path || now.chain !== g.chain)) this.show(n);
  }

  /** What the screen shows of the gathered force. */
  look(w: World): GatherLook | null {
    const g = this.gather;
    if (!g) return null;
    const next = g.layers < g.max ? clamp(g.t / LAYER_TIME - (g.layers - 1)) : 0;
    return { layers: g.layers + next, palette: g.tech.palette, elem: g.tech.elem, lines: g.lines, reach: this.reachOf(g, w), steps: stepsOf(g.tech), tip: g.tip };
  }

  /** Half width of the ground that the technique will strike beside its path. */
  reachOf(g: Gather, w: World): number {
    return FORMS[g.tech.open].reach * w.areaOf({ tech: g.tech, base: 0, rune: true, mini: false, size: 1 + 0.045 * (g.layers - 1), procs: 0, hits: 0, leeched: 0 });
  }
}

/** World units between two strikes at plain size, or 0 for a technique that travels the path itself. */
const stepsOf = (t: Technique): number => FORMS[t.open].gap * (FORMS[t.open].steps ? 0 : 1);

/** The rune of the page under a point. The page itself takes no touches, because strokes start anywhere. */
function runeAt(x: number, y: number): MoveId | null {
  for (const el of document.querySelectorAll<HTMLElement>('.rune-page .rune')) {
    const r = el.getBoundingClientRect();
    if (x >= r.left && x <= r.right && y >= r.top && y <= r.bottom) return (el.dataset['id'] as MoveId | undefined) ?? null;
  }
  return null;
}
