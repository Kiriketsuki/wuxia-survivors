import { TAU } from '../core/math.ts';
import { ENEMIES, type EnemyId } from '../data/enemies.ts';
import type { Wave } from '../data/stages.ts';
import type { Enemy } from './types.ts';
import type { World } from './world.ts';

const ELITE_EVERY = 62;
const TRIAL_HP = 1.46;
/** A boss gains less than the crowd, because a longer duel is dull and not harder. */
const TRIAL_BOSS = 1.15;
const TRIAL_DMG = 1.13;
/** Boss life against the table, so that a good build needs 25 to 70 seconds. */
const BOSS_LIFE = 5;
const RAMP = 5;
const RAMP_FROM = 0.35;

/** Decides which foes arrive, when, and how strong they are. */
export class Director {
  private readonly w: World;
  private owed = 0;
  private eliteAt = 48;
  private horde = 105;
  boss: Enemy | null = null;
  bossCame = false;

  constructor(w: World) {
    this.w = w;
  }

  private wave(): Wave {
    const m = this.w.t / 60;
    let out = this.w.cfg.stage.waves[0]!;
    for (const v of this.w.cfg.stage.waves) if (m >= v.at) out = v;
    return out;
  }

  /** Life that the stage and the trial step add, in full. */
  private get weight(): number {
    return this.w.cfg.stage.hard * Math.pow(TRIAL_HP, this.w.cfg.trial);
  }

  /**
   * Life of foes grows with the minute. Every run starts at level 1, so a hard stage begins with a part of its weight
   * and carries all of it from RAMP minutes on.
   */
  hpScale(): number {
    const m = this.w.t / 60;
    return (1 + 0.22 * m + 0.16 * m * m) * Math.pow(this.weight, Math.min(1, RAMP_FROM + ((1 - RAMP_FROM) * m) / RAMP));
  }

  dmgScale(): number {
    const m = this.w.t / 60, c = this.w.cfg;
    return (1 + 0.075 * m) * Math.pow(c.stage.hard, 0.55) * Math.pow(TRIAL_DMG, c.trial);
  }

  /** A point just outside the screen. */
  edge(): { x: number; y: number } {
    const { hero: h, rng, viewW, viewH } = this.w;
    const W = viewW + 1.3, H = viewH + 1.3;
    // The phone is tall, so an even spread would send most foes from the sides. This favours all edges alike.
    if (rng.chance(0.5)) return { x: h.x + rng.sign() * W, y: h.y + rng.range(-H, H) * 0.75 };
    return { x: h.x + rng.range(-W, W), y: h.y + rng.sign() * H * rng.range(0.72, 1) };
  }

  step(dt: number): void {
    const w = this.w, end = w.cfg.stage.minutes * 60;
    if (this.bossCame) {
      if (!this.boss) return;
      if (w.foes.length < 40) this.flow(dt, 5, 40);
      return;
    }
    if (w.t >= end) {
      this.bossCame = true;
      this.bringBoss();
      return;
    }
    const v = this.wave();
    this.flow(dt, v.rate, v.crowd);
    if (w.t > this.eliteAt) {
      this.eliteAt += ELITE_EVERY;
      const kinds = Object.keys(v.mix) as EnemyId[];
      const p = this.edge();
      this.spawn(w.rng.pick(kinds), p.x, p.y, true);
      w.sink.sfx('bossWarn', 0.5);
    }
    if (w.t > this.horde) {
      this.horde += 88;
      this.ring();
    }
  }

  private flow(dt: number, rate: number, crowd: number): void {
    const w = this.w;
    if (w.foes.length >= crowd) return;
    this.owed += dt * rate * (w.foes.length < crowd * 0.4 ? 1.8 : 1);
    const v = this.wave();
    const kinds = Object.keys(v.mix) as EnemyId[];
    while (this.owed >= 1) {
      this.owed--;
      const id = w.rng.weighted(kinds, (k) => v.mix[k] ?? 0);
      const p = this.edge();
      // Weak foes come in small packs, which gives wide techniques something to hit.
      const n = id === 'bandit' || id === 'runner' || id === 'jiangshi' || id === 'cultist' ? 1 + w.rng.int(3) : 1;
      for (let i = 0; i < n && w.foes.length < crowd + 6; i++) this.spawn(id, p.x + w.rng.range(-0.9, 0.9), p.y + w.rng.range(-0.9, 0.9));
      this.owed -= (n - 1) * 0.7;
    }
  }

  /** A closing ring of weak foes. */
  private ring(): void {
    const w = this.w, n = 18 + Math.floor(w.t / 22);
    const id: EnemyId = w.cfg.stage.id === 'snow' ? 'jiangshi' : w.cfg.stage.id === 'ruins' ? 'cultist' : 'bandit';
    for (let i = 0; i < n; i++) {
      const a = (i * TAU) / n;
      this.spawn(id, w.hero.x + Math.cos(a) * 7.4, w.hero.y + Math.sin(a) * 8.6);
    }
    w.sink.say('Surrounded', '四面楚歌');
  }

  private bringBoss(): void {
    const w = this.w, h = w.hero;
    for (const e of w.foes) if (!e.elite && w.rng.chance(0.6)) e.on = false;
    const e = this.spawn(w.cfg.stage.boss, h.x, h.y - Math.min(w.viewH * 0.55, 7.5));
    if (!e) return;
    this.boss = e;
    e.boss = true;
    e.cd = 1.6;
    w.sink.say(e.def.name, e.def.cn);
    w.sink.sfx('bossWarn');
    w.sink.shake(0.8);
  }

  spawn(id: EnemyId, x: number, y: number, elite = false): Enemy | null {
    const w = this.w, def = ENEMIES[id];
    const e = w.newFoe();
    if (!e) return null;
    const boss = def.ai === 'boss';
    e.on = true;
    e.def = def;
    e.x = x;
    e.y = y;
    e.kx = e.ky = 0;
    e.elite = elite;
    e.boss = boss;
    // Boss life follows the stage, not the minute, because the boss always comes at the same time.
    e.max = e.hp = def.hp * (boss ? w.cfg.stage.hard * Math.pow(TRIAL_BOSS, w.cfg.trial) * BOSS_LIFE : this.hpScale() * (elite ? 15 : 1));
    e.dmg = def.dmg * this.dmgScale() * (elite ? 1.4 : 1);
    e.armor = def.armor;
    e.scale = elite ? 1.45 : 1;
    e.r = def.r * e.scale;
    e.speed = def.speed * w.rng.range(0.9, 1.1) * (elite ? 1.08 : 1);
    e.face = 1;
    e.anim = w.rng.next();
    e.flash = e.born = e.chill = e.chillT = e.freeze = e.stun = e.fear = e.weak = e.slow = 0;
    e.burn = e.burnT = e.poison = e.poisonT = e.bleed = e.bleedT = e.dotT = e.marks = e.ignite = 0;
    e.dotBy = null;
    e.aimed = false;
    e.last = e.igniteBy = null;
    e.state = e.stateT = e.ax = e.ay = e.seq = e.anger = 0;
    e.cd = w.rng.range(0.6, 2.2);
    return e;
  }

  /** Called when a foe dies. */
  fell(e: Enemy): void {
    const w = this.w;
    if (e.def.id === 'cultist' && w.hazards.length < 14 && w.rng.chance(0.5)) {
      w.hazards.push({ shape: 'circle', x: e.x, y: e.y, r: 1.05, len: 0, rot: 0, warn: 0.5, t: 0, dmg: e.dmg * 0.6, linger: 2.6, tick: 0, sheet: null, scale: 0.55, palette: 'poison', hit: false });
    }
    if (e.boss) {
      this.boss = null;
      w.won = true;
      for (const o of w.foes) if (o.on && o !== e) o.on = false;
      w.bolts.length = 0;
      w.hazards.length = 0;
      // Blood pools that the boss already called still land. They must not turn a won run into a loss.
      w.hero.safe = Math.max(w.hero.safe, 3);
      // Everything on the ground flies to the winner, first of all the boss's pages.
      for (const p of w.pickups) p.pull = true;
      w.later(1.6, () => w.finishRun('win'));
    }
  }
}
