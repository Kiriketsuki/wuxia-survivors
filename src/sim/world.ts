import { TAU, clamp, hypot } from '../core/math.ts';
import { Rng } from '../core/rng.ts';
import type { Hero } from '../data/heroes.ts';
import type { FxId } from '../data/fx.ts';
import type { MoveId, PaletteId } from '../data/movements.ts';
import type { Stage } from '../data/stages.ts';
import type { Stats } from '../data/stats.ts';
import { CLOSES, compile, type Technique } from '../technique/compile.ts';
import { arcsFrom, hurt } from './combat.ts';
import { Director } from './director.ts';
import { bend } from './flows.ts';
import { stepFoes, stepHazards } from './foes.ts';
import { Grid } from './grid.ts';
import { harmonize, harmonyOfCast, harmonyOfKill, HEAVEN_CALM, type Heaven, stepHeaven } from './heaven.ts';
import { Loadout } from './loadout.ts';
import { fillBody, stepBody } from './motion.ts';
import { OPENINGS } from './openings.ts';
import { dropFrom, stepPickups } from './pickups.ts';
import { stepTraces, type Trace } from './traces.ts';
import { elemOf, LAYER_COST, LAYERS, layerForce, layerSize, ownWay, PLAIN, send, wake, type Will } from './will.ts';
import {
  Body, Enemy, MAX_BODIES, MAX_ENEMIES, NULL_SINK,
  type Bolt, type BodyInit, type Cast, type Hazard, type Pickup, type Shot, type Sink,
} from './types.ts';

export interface RunConfig {
  readonly seed: number;
  readonly hero: Hero;
  readonly stage: Stage;
  /** Difficulty step above the first clear. 0 is normal. */
  readonly trial: number;
  readonly known: readonly MoveId[];
  /** Bonuses from the hero and the open meridians. */
  readonly stats: Stats;
}

const HERO_SPEED = 3.7;
const HERO_LIFE = 100;
const DASH_TIME = 0.2;
const DASH_SPEED = 17;
const DASH_WAIT = 3.2;
const BASE_DAMAGE = 10;
export const RUNE_COST = [20, 36, 48] as const;
/** A rune cast hits this many times harder than the same technique on its own. */
const RUNE_FORCE = 5;
/** The ninth layer wakes a guardian. Its blow has this share of the force of the technique. */
const GUARD_FORCE = 0.62;
/** Seconds between the pillar of light and the strike of a drawn technique. */
const CAST_LEAD = 0.2;
/** The Swift flow shortens a wait. A drawn chain has none, so it gives qi back instead. */
const SWIFT_REFUND = 0.38;
const QI_PER_SECOND = 1.9;
const QI_PER_KILL = 0.2;
/** Extra force for a chain that the player has not drawn in the last minute. */
export const FRESH_FORCE = 0.35;
const FRESH_TIME = 60;
/** Seconds between two level-ups at least. A magnet or a burning horde would otherwise stack several card screens. */
const LEVEL_GAP = 8;
/** A new player reads each card, so the first minutes leave more room between them. */
const EARLY_GAP = 13;
const EARLY = 180;

export interface HeroState {
  x: number; y: number; fx: number; fy: number; face: number; r: number;
  hp: number; max: number; shield: number; qi: number; qiMax: number;
  safe: number; dash: number; dashWait: number; dashes: number; dashMax: number;
  moving: boolean; anim: number; hurt: number; ward: number; lives: number;
}

interface Later { t: number; run: () => void }

export class World {
  readonly cfg: RunConfig;
  readonly rng: Rng;
  sink: Sink = NULL_SINK;
  t = 0;
  over: 'win' | 'lose' | null = null;
  /** The boss has fallen. The run is won, and `over` follows when the loot has reached the hero. */
  won = false;
  readonly hero: HeroState;
  stats: Stats;
  readonly loadout: Loadout;
  readonly foes: Enemy[] = [];
  readonly bodies: Body[] = [];
  readonly bolts: Bolt[] = [];
  readonly hazards: Hazard[] = [];
  readonly pickups: Pickup[] = [];
  readonly grid = new Grid();
  readonly director: Director;
  /** Movement input, length 0 to 1. */
  mx = 0;
  my = 0;
  level = 1;
  xp = 0;
  pending = 0;
  private levelT = -LEVEL_GAP;
  kills = 0;
  dealt = 0;
  /** The part of `dealt` that rune casts did. */
  runeDealt = 0;
  pages = 0;
  runes = 0;
  best = 0;
  fury = 0;
  furyT = 0;
  /** Fills with kills and drawn techniques. At 100 the hero can become one with heaven. */
  harmony = 0;
  heaven: Heaven | null = null;
  /** Colour that painted paths left on the ground. */
  readonly traces: Trace[] = [];
  /** The longest chain of strokes that burst from one path in this run. */
  burstsBest = 0;
  /** True lets techniques strike where the hero walks. Otherwise they find the nearest foe. */
  facing = false;
  /** Half size of the visible ground. The game sets it from the screen. */
  viewW = 6;
  viewH = 14;
  /** Techniques used in this run, for the codex. */
  readonly found = new Set<string>();
  readonly damageBy = new Map<string, number>();
  private readonly freshAt = new Map<string, number>();
  private readonly queue: Later[] = [];
  private readonly freeFoes: Enemy[] = [];
  private readonly freeBodies: Body[] = [];
  /** Time of the last hit for each pair of body and foe. */
  readonly last = new Float32Array(MAX_BODIES * MAX_ENEMIES).fill(-Infinity);
  private readonly buf2: Enemy[] = [];
  private readonly stars = new Map<string, number>();
  private readonly minis = new Map<MoveId, Technique>();

  constructor(cfg: RunConfig) {
    this.cfg = cfg;
    this.rng = new Rng(cfg.seed);
    this.stats = cfg.stats;
    for (let i = MAX_ENEMIES - 1; i >= 0; i--) this.freeFoes.push(new Enemy(i));
    for (let i = MAX_BODIES - 1; i >= 0; i--) this.freeBodies.push(new Body(i));
    this.hero = {
      x: 0, y: 0, fx: 1, fy: 0, face: 1, r: 0.36, hp: 1, max: 1, shield: 0, qi: 0, qiMax: 100, safe: 0,
      dash: 0, dashWait: 0, dashes: 1, dashMax: 1, moving: false, anim: 0, hurt: 0, ward: 12, lives: 0,
    };
    this.loadout = new Loadout(this);
    this.refresh();
    this.hero.hp = this.hero.max;
    this.hero.qi = this.hero.qiMax * 0.6;
    this.hero.lives = this.stats.revive;
    this.hero.dashes = this.hero.dashMax;
    this.director = new Director(this);
  }

  /** Works out all numbers again after a card, a swap or the start. */
  refresh(): void {
    const s = (this.stats = this.loadout.sum(this.cfg.stats));
    const h = this.hero;
    const max = HERO_LIFE * (1 + s.hp / 100);
    if (h.max > 1) h.hp += Math.max(0, max - h.max);
    h.max = max;
    h.hp = Math.min(h.hp, max);
    h.qiMax = 100 + s.qiMax;
    h.dashMax = 1 + s.dashN;
    this.loadout.build();
  }

  get need(): number {
    return Math.round(5 + this.level * 4.2 + this.level * this.level * 0.62);
  }

  get maxChain(): number {
    return Math.min(3, 2 + this.stats.chain);
  }

  // ------------------------------------------------------------- step

  step(dt: number): void {
    if (this.over) return;
    this.t += dt;
    this.moveHero(dt);
    this.grid.build(this.foes);
    // One with Heaven slows the world and not the hero.
    const calm = dt * (this.heaven ? HEAVEN_CALM : 1);
    this.director.step(calm);
    if (!this.heaven) this.loadout.step(dt);
    for (let i = 0; i < this.queue.length; i++) {
      const q = this.queue[i]!;
      if ((q.t -= dt) > 0) continue;
      this.queue[i] = this.queue[this.queue.length - 1]!;
      this.queue.pop();
      i--;
      q.run();
    }
    for (let i = 0; i < this.bodies.length; i++) stepBody(this, this.bodies[i]!, dt);
    stepFoes(this, calm);
    stepHazards(this, calm);
    stepHeaven(this, dt);
    stepTraces(this, dt);
    stepPickups(this, dt);
    this.levelUp();
    this.sweep();
  }

  later(t: number, run: () => void): void {
    this.queue.push({ t, run });
  }

  private moveHero(dt: number): void {
    const h = this.hero, s = this.stats;
    const m = Math.min(1, hypot(this.mx, this.my));
    h.moving = m > 0.08;
    if (h.moving) {
      h.fx = this.mx / hypot(this.mx, this.my);
      h.fy = this.my / hypot(this.mx, this.my);
      if (Math.abs(h.fx) > 0.12) h.face = Math.sign(h.fx);
    }
    if (h.dash > 0) {
      h.dash -= dt;
      h.x += h.fx * DASH_SPEED * dt;
      h.y += h.fy * DASH_SPEED * dt;
    } else if (h.moving) {
      const v = HERO_SPEED * (1 + s.speed / 100) * m;
      h.x += h.fx * v * dt;
      h.y += h.fy * v * dt;
      h.anim += dt * v * 0.42;
    }
    h.safe = Math.max(0, h.safe - dt);
    h.hurt = Math.max(0, h.hurt - dt);
    if (h.dashes < h.dashMax && (h.dashWait -= dt) <= 0) {
      h.dashes++;
      h.dashWait = DASH_WAIT * (1 - clamp(s.dashCd / 100, 0, 0.6));
    }
    h.qi = Math.min(h.qiMax, h.qi + dt * QI_PER_SECOND * (1 + s.qiRegen / 100));
    if (s.regen > 0) h.hp = Math.min(h.max, h.hp + dt * s.regen);
    if (s.ward > 0 && (h.ward -= dt) <= 0) {
      h.ward = 12;
      this.shield(0.12);
    }
    if ((this.furyT -= dt) <= 0) this.fury = 0;
  }

  dash(): boolean {
    const h = this.hero;
    if (h.dashes <= 0 || h.dash > 0 || this.over) return false;
    if (h.dashes === h.dashMax) h.dashWait = DASH_WAIT * (1 - clamp(this.stats.dashCd / 100, 0, 0.6));
    h.dashes--;
    h.dash = DASH_TIME;
    h.safe = Math.max(h.safe, DASH_TIME + 0.16);
    const rot = Math.atan2(h.fy, h.fx);
    this.sink.fx('dash', h.x + h.fx * DASH_SPEED * DASH_TIME, h.y + h.fy * DASH_SPEED * DASH_TIME, { rot, layer: 'ground' });
    this.sink.sfx('dash');
    this.sink.buzz(12);
    if (this.stats.dashCut > 0) {
      const tech = compile(['shadow']);
      const s = this.shot(this.newCast(tech, 1.6, false, true), h.x, h.y, rot);
      this.emit(s, { x: h.x, y: h.y, rot, shape: 'line', r: 1, len: 1, lenTo: 4.6, expand: 0.12, life: 0.2, dmg: 1.8, sheet: 'slash', scale: 0.6 });
    }
    return true;
  }

  // ------------------------------------------------------------- casting

  newCast(tech: Technique, power: number, rune: boolean, mini: boolean, layers = 1): Cast {
    const s = this.stats;
    const base = BASE_DAMAGE * (1 + s.atk / 100) * (1 + s[tech.elem] / 100) * tech.mods.dmg * power;
    // Each second layer adds a finishing strike, so a gathered technique also closes with more.
    const procs = tech.close ? CLOSES[tech.close].max + (layers >> 1) : 0;
    return { tech, base, rune, mini, size: layerSize(layers), procs, hits: 0, leeched: 0 };
  }

  /** Size of all strikes of one cast against the numbers in its opening. */
  areaOf(c: Cast): number {
    return (c.mini ? 0.62 : c.tech.mods.area) * (1 + this.stats.area / 100) * (c.rune ? (c.mini ? 1.15 : 1.35) : 1) * c.size;
  }

  sound(open: MoveId): void {
    this.sink.sfx(OPENINGS[open].sfx);
  }

  /** A blow without a body, for strikes that reach the whole field. */
  smite(e: Enemy, c: Cast, power: number): void {
    hurt(this, e, c.base * power, { cast: c, kind: 'crit', pierce: true });
  }

  private shot(cast: Cast, x: number, y: number, aim: number): Shot {
    return { cast, x, y, aim, tx: x + Math.cos(aim) * 3, ty: y + Math.sin(aim) * 3, mult: 1, follow: false };
  }

  /** Casts a technique from the hero. Returns false when no foe is in reach. */
  cast(tech: Technique, power = 1, rune = false, again = false, layers = 1): boolean {
    const h = this.hero, def = OPENINGS[tech.open], m = tech.mods;
    const reach = def.reach * (rune ? 1.5 : 1) * Math.sqrt(m.area) * (m.sky ? 1.6 : 1);
    let foe = def.aim === 'crowd' ? this.crowd(h.x, h.y, reach) : this.nearest(h.x, h.y, reach);
    if (!foe && !rune) return false;
    const ahead = this.facing && !rune;
    const aim = foe && !ahead ? Math.atan2(foe.y - h.y, foe.x - h.x) : Math.atan2(h.fy, h.fx);
    if (ahead) foe = this.nearest(h.x + h.fx * reach * 0.5, h.y + h.fy * reach * 0.5, reach * 0.4);
    const c = this.newCast(tech, power, rune, false, layers);
    this.found.add(tech.key);
    if (m.leech) this.payLife(0.01);
    if (m.ward) this.shield(rune ? 0.09 : 0.03);
    this.sink.sfx(def.sfx, rune ? 1 : 0.55);

    const launch = (x: number, y: number, a: number, tx: number, ty: number, mult: number, follow: boolean): void => {
      const swing = m.chaos ? this.rng.range(-1.1, 1.1) : 0;
      const s: Shot = { cast: c, x: follow ? h.x : x, y: follow ? h.y : y, aim: a + swing, tx, ty, mult, follow };
      if (m.chaos) {
        const d = hypot(tx - s.x, ty - s.y);
        s.tx = s.x + Math.cos(s.aim) * d;
        s.ty = s.y + Math.sin(s.aim) * d;
      }
      def.cast(this, s);
    };
    const volley = (mult: number, follow: boolean): void => {
      if (m.sky) {
        for (let i = 0; i < m.sky; i++) {
          const e = this.randomFoe(this.viewW + 1, this.viewH * 0.75);
          const x = e ? e.x : h.x + this.rng.range(-4, 4), y = e ? e.y : h.y + this.rng.range(-5, 5);
          const a = this.rng.range(0, TAU);
          // A directional strike starts a step before its target, so the foe stands in it.
          const back = def.aim === 'near' ? 1.3 : 0;
          this.later(i * 0.11, () => launch(x - Math.cos(a) * back, y - Math.sin(a) * back, a, x, y, mult * 0.52, false));
        }
        return;
      }
      launch(h.x, h.y, aim, foe ? foe.x : h.x + Math.cos(aim) * 3.5, foe ? foe.y : h.y + Math.sin(aim) * 3.5, mult, follow);
    };
    if (m.triple) for (let i = 0; i < 3; i++) this.later(i * 0.15, () => volley(0.47, true));
    else volley(1, true);
    if (m.echo) {
      const x = h.x, y = h.y;
      const tx = foe ? foe.x : x + Math.cos(aim) * 3.5, ty = foe ? foe.y : y + Math.sin(aim) * 3.5;
      this.later(0.5, () => {
        this.sink.fx('dash', x, y, { rot: aim, palette: 'shadow', layer: 'ground' });
        launch(x, y, aim, tx, ty, 0.72, false);
      });
    }
    if (tech.close === 'mirror' && !again && this.rng.chance(CLOSES.mirror.chance * Math.min(1.8, tech.closeMul))) {
      this.later(0.4, () => {
        this.sink.fx('mirror', h.x, h.y, { scale: 0.5, alpha: 0.7 });
        this.cast(tech, power, rune, true, layers);
      });
    }
    return true;
  }

  /** A finishing strike: a small copy of a movement's own opening. */
  mini(from: Cast, id: MoveId, x: number, y: number, aim: number, power: number): void {
    if (this.bodies.length > MAX_BODIES * 0.82) return;
    let tech = this.minis.get(id);
    if (!tech) this.minis.set(id, (tech = compile([id])));
    const c: Cast = { tech, base: from.base, rune: from.rune, mini: true, size: Math.sqrt(from.size), procs: 0, hits: 0, leeched: 0 };
    const s = this.shot(c, x, y, aim);
    s.tx = x;
    s.ty = y;
    s.mult = power;
    OPENINGS[id].cast(this, s);
  }

  /** Runs a drawn chain. Returns what happened, so the screen can show it. */
  drawn(ids: readonly MoveId[], quality: number, will: Will = PLAIN): { tech: Technique; fresh: boolean } | null {
    const chain = ids.slice(0, this.maxChain);
    if (!chain.length || this.over) return null;
    const layers = clamp(Math.floor(will.layers), 1, LAYERS);
    const cost = RUNE_COST[chain.length - 1]! + (layers - 1) * LAYER_COST;
    const h = this.hero;
    if (h.qi < cost) return null;
    h.qi -= cost;
    const tech = compile(chain, (id) => Math.max(1, this.loadout.rank(id)));
    const lastUse = this.freshAt.get(tech.key);
    const fresh = lastUse === undefined || this.t - lastUse > FRESH_TIME;
    this.freshAt.set(tech.key, this.t);
    // Level growth keeps runes useful late in a run, when automatic techniques have high ranks.
    const growth = 1 + this.level * 0.02;
    const power = RUNE_FORCE * (0.55 + 0.8 * quality) * (1 + this.stats.rune / 100) * (fresh ? 1 + FRESH_FORCE : 1) * growth * layerForce(layers);
    this.runes++;
    harmonize(this, harmonyOfCast(layers, fresh));
    h.safe = Math.max(h.safe, 0.6);
    if (tech.flow === 'leopard') h.qi = Math.min(h.qiMax, h.qi + cost * SWIFT_REFUND);
    this.sink.fx('castburst', h.x, h.y, { palette: 'gold', speed: 1.6, alpha: 0.7, scale: 0.9 + 0.07 * layers });
    this.sink.sfx('cast');
    if (layers >= 5) this.sink.sfx('release');
    this.sink.shake(0.4 + 0.1 * layers);
    this.sink.buzz(30 + 8 * layers);
    // The pillar announces the technique. The strike follows it, so the two do not hide each other.
    this.later(CAST_LEAD, () => {
      const path = will.path;
      if (path) send(this, tech, power, will, path);
      else this.cast(tech, power, true, false, layers);
      if (layers >= LAYERS) wake(this, elemOf(tech), power * GUARD_FORCE, path ?? ownWay(this));
    });
    return { tech, fresh };
  }

  // ------------------------------------------------------------- attack bodies

  emit(s: Shot, b: BodyInit): void {
    const c = s.cast, m = c.tech.mods;
    if (c.mini || b.solo || s.guided) {
      this.place(s, b, 0, 1, 0, 0);
      return;
    }
    this.place(s, b, 0, m.radial ? 0.6 : 1, 0, 0);
    if (m.mirror) this.place(s, b, Math.PI, 0.9, 0, 0);
    if (m.fork) {
      this.place(s, b, 0.62, 0.5, 0, 0.03);
      this.place(s, b, -0.62, 0.5, 0, 0.03);
    }
    if (m.radial) for (let k = 1; k < 5; k++) this.place(s, b, (k * TAU) / 5, 0.42, 0, k * 0.02);
    if (m.multi) for (let k = 1; k <= m.multi; k++) this.place(s, b, this.rng.range(-0.75, 0.75), 0.4, 1.3, k * 0.075);
  }

  /** Puts one attack body on the field. `turned` rotates it round the shot, for flows that copy. */
  place(s: Shot, b: BodyInit, turned: number, mult: number, jitter: number, wait: number, second = false): void {
    const B = this.freeBodies.pop();
    if (!B) return;
    const c = s.cast, m = c.tech.mods, st = this.stats, h = this.hero;
    const area = this.areaOf(c) * (s.size ?? 1);
    const dur = (c.mini ? 0.8 : m.dur) * (1 + st.dur / 100);
    const at = this.turnedSpot(s, b, turned, area);
    B.x = at.x + (jitter ? this.rng.range(-jitter, jitter) : 0);
    B.y = at.y + (jitter ? this.rng.range(-jitter, jitter) : 0);
    B.rot = b.rot + turned;
    fillBody(B, b, c, area, wait);
    B.dmg = c.base * b.dmg * s.mult * mult;
    B.life = b.life * (b.zone ? dur : 1);
    B.speed = (b.speed ?? 0) * (c.mini ? 1 : m.speed) * (1 + st.proj / 100);
    B.follow = !!b.follow && s.follow && !turned;
    if (b.ride) {
      // Swift flows and flight speed also hurry a body that follows a path.
      const k = (c.mini ? 1 : m.speed) * (1 + st.proj / 100);
      B.ride = { ...b.ride, pace: b.ride.pace * k };
      B.life /= k;
      B.delay /= k;
    }
    if (b.orbit) {
      B.orbitR = b.orbit.r * Math.sqrt(area) * (turned ? 1.4 : 1);
      B.orbitA = b.orbit.a + turned;
      B.orbitW = b.orbit.w * (turned ? -0.8 : 1);
    }
    if (!c.mini && (!b.own || (b.orbit && !b.plain))) bend(this, s, b, B, second, dur);
    B.ox = B.x - h.x;
    B.oy = B.y - h.y;
    this.forget(B);
    this.bodies.push(B);
  }

  private turnedSpot(s: Shot, b: BodyInit, turned: number, area: number): { x: number; y: number } {
    if (!turned) return { x: b.x, y: b.y };
    const dx = b.x - s.x, dy = b.y - s.y;
    if (hypot(dx, dy) < 0.6 && b.shape === 'circle' && !b.speed) {
      return { x: s.x + Math.cos(s.aim + turned) * 2.6 * area, y: s.y + Math.sin(s.aim + turned) * 2.6 * area };
    }
    const co = Math.cos(turned), si = Math.sin(turned);
    return { x: s.x + dx * co - dy * si, y: s.y + dx * si + dy * co };
  }

  /** Lets a body hit every foe again. */
  forget(b: Body): void {
    this.last.fill(-Infinity, b.slot * MAX_ENEMIES, (b.slot + 1) * MAX_ENEMIES);
  }

  /** One bamboo spear cluster for the Sprouting flow. */
  sprout(c: Cast, x: number, y: number): void {
    const s = this.shot(c, x, y, 0);
    s.mult = 0.55;
    this.place(s, { x, y, rot: 0, shape: 'circle', r: 1, delay: 0.12, life: 0.1, dmg: 1, knock: 0.3, sheet: 'bamboo', scale: 0.52, upright: true, own: true, plain: true }, 0, 1, 0, 0);
  }

  /** One sound ring for the Resonant flow and the Leaves a Note close. */
  ring(c: Cast, x: number, y: number, r: number, power: number): void {
    const s = this.shot(c, x, y, 0);
    this.place(s, { x, y, rot: 0, shape: 'circle', r: 0.4, rTo: r, expand: 0.22, life: 0.24, dmg: power, knock: 0.5, sheet: null, own: true, plain: true }, 0, 1, 0, 0);
    this.sink.ring(x, y, r, 0.36, c.tech.tint ?? c.tech.palette);
  }

  /** A round burst that belongs to no movement, such as a burning foe that explodes. */
  blast(c: Cast, x: number, y: number, r: number, power: number, sheet: FxId, scale: number, palette: PaletteId, knock = 1): void {
    const s = this.shot(c, x, y, 0);
    this.place(s, { x, y, rot: 0, shape: 'circle', r: r * 0.4, rTo: r, expand: 0.1, delay: 0.03, life: 0.14, dmg: power, knock, sheet, scale, own: true, plain: true, palette }, 0, 1, 0, 0);
  }

  /** Ground that hurts foes for a while: venom and wine. */
  pool(c: Cast, x: number, y: number, r: number, life: number, power: number, palette: PaletteId): void {
    const s = this.shot(c, x, y, 0);
    this.place(s, { x, y, rot: 0, shape: 'circle', r, life, rehit: 0.5, dmg: power, knock: 0, st: { slow: 0.6 }, sheet: 'venom', scale: r * 0.52, loop: true, layer: 'ground', own: true, plain: true, palette }, 0, 1, 0, 0);
  }

  /** Draws foes to one point, then strikes them there. */
  collapse(c: Cast, x: number, y: number, power: number): void {
    const s = this.shot(c, x, y, 0);
    this.place(s, { x, y, rot: 0, shape: 'circle', r: 2.2, life: 0.5, rehit: 9, dmg: power * 0.2, knock: 0, pull: 9, sheet: 'taichi', scale: 0.75, loop: true, layer: 'ground', own: true, plain: true, palette: 'moon' }, 0, 1, 0, 0);
    this.later(0.45, () => this.blast(c, x, y, 2.3, power * 1.6, 'boom', 0.75, 'moon', 1.4));
  }

  /** A sword that circles the hero for the Rallies the Blades close. */
  guard(c: Cast, power: number): void {
    let n = 0;
    for (const b of this.bodies) if (b.on && b.guard) n++;
    if (n >= 7) return;
    const h = this.hero;
    const a = this.rng.range(0, TAU);
    const s = this.shot(c, h.x, h.y, a);
    const before = this.bodies.length;
    this.place(s, { x: h.x, y: h.y, rot: a, shape: 'circle', r: 0.55, life: 6, rehit: 0.5, dmg: power, knock: 0.4, sheet: 'flysword', scale: 0.7, loop: true, own: true, plain: true, palette: 'metal', orbit: { r: 1.9, a, w: 4.2 } }, 0, 1, 0, 0);
    const last = this.bodies[this.bodies.length - 1];
    // The pool can be empty. Then the last body is a stranger.
    if (last && this.bodies.length > before) last.guard = true;
  }

  // ------------------------------------------------------------- helpers for openings

  arcs(s: Shot, x: number, y: number, n: number, power: number): void {
    // The struck foe is skipped, or the lightning would leap straight back.
    const struck = this.nearest(x, y, 1.3) ?? undefined;
    arcsFrom(this, s.cast, x, y, s.cast.mini ? 1 : n, s.cast.base * power * s.mult, struck);
  }

  /** A point on a random foe near the shot, or a random point when the field is empty. */
  scatter(s: Shot, r: number, i: number): { x: number; y: number } {
    if (s.cast.mini) return i === 0 ? { x: s.x, y: s.y } : { x: s.x + this.rng.range(-1.6, 1.6), y: s.y + this.rng.range(-1.6, 1.6) };
    const n = this.grid.near(s.x, s.y, r, this.buf2);
    for (let k = 0; k < 6 && n > 0; k++) {
      const e = this.buf2[this.rng.int(n)]!;
      if (e.on && hypot(e.x - s.x, e.y - s.y) <= r) return { x: e.x, y: e.y };
    }
    const a = this.rng.range(0, TAU), d = r * Math.sqrt(this.rng.next());
    return { x: s.x + Math.cos(a) * d, y: s.y + Math.sin(a) * d };
  }

  nearest(x: number, y: number, r: number, skip?: Enemy): Enemy | null {
    let best: Enemy | null = null;
    for (let R = Math.min(r, 3); ; R = Math.min(r, R * 2)) {
      let bd = R * R;
      const n = this.grid.near(x, y, R, this.buf2);
      for (let i = 0; i < n; i++) {
        const e = this.buf2[i]!;
        const d = (e.x - x) ** 2 + (e.y - y) ** 2;
        if (d < bd && e !== skip) {
          bd = d;
          best = e;
        }
      }
      if (best || R >= r) return best;
    }
  }

  /** The foe with the most neighbours. It checks a sample, which is enough for aim. */
  crowd(x: number, y: number, r: number): Enemy | null {
    const n = this.grid.near(x, y, r, this.buf2);
    let best: Enemy | null = null, score = -1;
    const tries = Math.min(n, 9);
    for (let k = 0; k < tries; k++) {
      const e = this.buf2[(this.rng.int(n) + k) % n]!;
      if (hypot(e.x - x, e.y - y) > r) continue;
      let c = e.boss ? 14 : e.elite ? 5 : 0;
      for (let i = 0; i < n; i += 1 + (n >> 6)) {
        const o = this.buf2[i]!;
        if ((o.x - e.x) ** 2 + (o.y - e.y) ** 2 < 6) c++;
      }
      if (c > score) {
        score = c;
        best = e;
      }
    }
    return best ?? this.nearest(x, y, r);
  }

  randomFoe(w: number, hgt: number): Enemy | null {
    const h = this.hero;
    for (let k = 0; k < 14 && this.foes.length; k++) {
      const e = this.foes[this.rng.int(this.foes.length)]!;
      if (e.on && Math.abs(e.x - h.x) < w && Math.abs(e.y - h.y) < hgt) return e;
    }
    return this.nearest(h.x, h.y, 9);
  }

  newFoe(): Enemy | null {
    const e = this.freeFoes.pop();
    if (!e) return null;
    for (let i = 0; i < MAX_BODIES; i++) this.last[i * MAX_ENEMIES + e.slot] = -Infinity;
    this.foes.push(e);
    return e;
  }

  /** Counts hits for the Sevenfold flow. True on every seventh. */
  seventh(key: string): boolean {
    const n = (this.stars.get(key) ?? 0) + 1;
    this.stars.set(key, n % 7);
    return n >= 7;
  }

  // ------------------------------------------------------------- hero

  heal(v: number, quiet = false): void {
    const h = this.hero;
    const got = Math.min(h.max - h.hp, v * (1 + this.stats.heal / 100));
    if (got <= 0) return;
    h.hp += got;
    if (!quiet && got >= 1) this.sink.number(h.x, h.y, got, 'heal');
  }

  leech(c: Cast, share: number): void {
    // One cast can give back at most 4% of life, or large crowds would make the hero immortal.
    const give = Math.min(share, 0.04 - c.leeched);
    if (give <= 0) return;
    c.leeched += give;
    this.heal(this.hero.max * give, true);
  }

  payLife(share: number): void {
    const h = this.hero;
    h.hp = Math.max(1, h.hp - h.hp * share);
  }

  shield(share: number): void {
    const h = this.hero;
    h.shield = Math.min(h.max * 0.3, h.shield + h.max * share);
  }

  hitHero(raw: number, x: number, y: number): void {
    const h = this.hero, s = this.stats;
    if (h.safe > 0 || this.over) return;
    let d = raw * (100 / (100 + s.armor * 9));
    h.safe = 0.42;
    h.hurt = 0.3;
    this.sink.shake(0.35);
    this.sink.buzz(25);
    this.sink.sfx('hurt');
    if (h.shield > 0) {
      const b = Math.min(h.shield, d);
      h.shield -= b;
      d -= b;
      if (d <= 0) {
        this.sink.number(h.x, h.y, b, 'block');
        return;
      }
    }
    h.hp -= d;
    this.sink.number(h.x, h.y, d, 'hurt');
    if (s.belt > 0) {
      this.sink.ring(h.x, h.y, 3.4, 0.4, 'gold');
      const n = this.grid.near(h.x, h.y, 3.4, this.buf2);
      for (let i = 0; i < n; i++) {
        const e = this.buf2[i]!;
        const a = Math.atan2(e.y - h.y, e.x - h.x);
        if (hypot(e.x - h.x, e.y - h.y) < 3.4 && !e.boss) {
          e.kx += (Math.cos(a) * 9) / e.def.mass;
          e.ky += (Math.sin(a) * 9) / e.def.mass;
        }
      }
    } else {
      const a = Math.atan2(h.y - y, h.x - x);
      h.x += Math.cos(a) * 0.12;
      h.y += Math.sin(a) * 0.12;
    }
    if (h.hp > 0) return;
    if (h.lives > 0) {
      h.lives--;
      h.hp = h.max * 0.5;
      h.safe = 2.5;
      this.sink.fx('castburst', h.x, h.y, { palette: 'moon' });
      this.sink.ring(h.x, h.y, 7, 0.7, 'moon');
      this.sink.say('Returning Breath', '还魂');
      for (const e of this.foes) if (e.on && !e.boss && hypot(e.x - h.x, e.y - h.y) < 7) hurt(this, e, 80 + this.level * 30, { cast: null });
      return;
    }
    h.hp = 0;
    this.finishRun('lose');
  }

  finishRun(how: 'win' | 'lose'): void {
    if (this.over) return;
    this.over = how;
    // Pages that did not reach the winner in time still count.
    if (how === 'win') for (const p of this.pickups) if (p.kind === 'page') this.pages += p.value;
    this.sink.sfx(how);
  }

  gainXp(v: number): void {
    this.xp += v * (1 + this.stats.xp / 100);
  }

  /** Extra insight waits for the next level, so nothing is lost while the gap runs. */
  private levelUp(): void {
    if (this.xp < this.need || this.t - this.levelT < (this.t < EARLY ? EARLY_GAP : LEVEL_GAP)) return;
    this.levelT = this.t;
    this.xp -= this.need;
    this.level++;
    this.pending++;
    this.sink.fx('levelup', this.hero.x, this.hero.y);
    this.sink.sfx('levelup');
  }

  onKill(e: Enemy): void {
    this.kills++;
    this.furyT = 2.5;
    this.fury = Math.min(1, this.fury + 0.05);
    this.hero.qi = Math.min(this.hero.qiMax, this.hero.qi + (e.boss ? 60 : e.elite ? 12 : QI_PER_KILL));
    harmonize(this, harmonyOfKill(e.boss, e.elite));
    dropFrom(this, e);
    this.director.fell(e);
  }

  private sweep(): void {
    for (let i = this.foes.length - 1; i >= 0; i--) {
      const e = this.foes[i]!;
      if (e.on) continue;
      this.foes[i] = this.foes[this.foes.length - 1]!;
      this.foes.pop();
      this.freeFoes.push(e);
    }
    for (let i = this.bodies.length - 1; i >= 0; i--) {
      const b = this.bodies[i]!;
      // The picture may outlast the strike. 1.2 seconds covers the longest sheet.
      if (b.on && !(b.ended && b.fxT > Math.max(b.show, 1.2))) continue;
      b.on = false;
      b.onEnd = null;
      this.bodies[i] = this.bodies[this.bodies.length - 1]!;
      this.bodies.pop();
      this.freeBodies.push(b);
    }
  }
}
