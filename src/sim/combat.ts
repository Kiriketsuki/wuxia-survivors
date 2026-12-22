import { clamp, hypot } from '../core/math.ts';
import { CLOSES } from '../technique/compile.ts';
import type { Body, Cast, Enemy, NumberKind, Status } from './types.ts';
import type { World } from './world.ts';

const CRIT_BASE = 0.05;
const CRIT_FORCE = 1.6;
const CHILLS_TO_FREEZE = 3;
/** Share of a painted strike that a boss takes. */
const BOSS_RESISTS = 0.2;

interface Blow {
  readonly cast: Cast | null;
  readonly kind?: NumberKind;
  readonly kx?: number;
  readonly ky?: number;
  readonly pierce?: boolean;
  readonly dot?: boolean;
}

function afflict(w: World, e: Enemy, st: Status, base: number, by: Cast): void {
  const wounds = e.burn + e.poison + e.bleed;
  const tough = e.boss;
  if (st.chill) {
    e.chill += st.chill;
    e.chillT = 3;
    if (e.chill >= CHILLS_TO_FREEZE) {
      e.chill = 1;
      if (!tough) {
        if (e.freeze <= 0) w.sink.burst('ice', e.x, e.y, 5);
        e.freeze = Math.max(e.freeze, e.elite ? 0.6 : 1.3);
      }
    }
  }
  if (st.burn) {
    e.burn = Math.max(e.burn, base * 0.38);
    e.burnT = 3;
  }
  if (st.poison) {
    // The cap follows the new hit. A weak one adds nothing to a strong wound, and never lowers it.
    e.poison = Math.max(e.poison, Math.min(e.poison + base * 0.2, base * 0.8));
    e.poisonT = 4;
  }
  if (st.bleed) {
    e.bleed = Math.max(e.bleed, Math.min(e.bleed + base * 0.24, base * 1.2));
    e.bleedT = 4;
  }
  // Only a hit that makes the wounds worse takes the credit for them.
  if (e.burn + e.poison + e.bleed > wounds) e.dotBy = by;
  if (st.stun && !tough) e.stun = Math.max(e.stun, st.stun * (e.elite ? 0.5 : 1));
  if (st.weak) e.weak = Math.max(e.weak, st.weak);
  if (st.slow) e.slow = Math.max(e.slow, st.slow);
}

/** One attack body touches one foe. */
export function strike(w: World, b: Body, e: Enemy): void {
  const c = b.cast, m = c.tech.mods, s = w.stats, own = !c.mini && !b.plain;
  let d = b.dmg;
  c.hits++;
  if (b.grow) d *= 0.95 + 0.95 * clamp(b.age / b.life);
  let kind: NumberKind = 'hit';
  if (own) {
    if (m.chaos) d *= w.rng.range(0.6, 2.6);
    if (m.surge) d *= 1 + Math.min(1.2, (c.hits - 1) * 0.09);
    if (m.star && w.seventh(c.tech.key)) {
      d *= 4.2;
      kind = 'star';
      w.sink.fx('star', e.x, e.y, { scale: 0.75 });
    }
  }
  if (s.opener && e.hp >= e.max) d *= 1 + s.opener / 100;
  if (s.fury) d *= 1 + (w.fury * s.fury) / 100;
  if (w.rng.chance(CRIT_BASE + s.crit / 100 + b.crit + (own ? m.crit : 0))) {
    d *= CRIT_FORCE + s.critDmg / 100;
    if (kind === 'hit') kind = 'crit';
  }
  const a = b.shape === 'circle' && !b.speed ? Math.atan2(e.y - b.y, e.x - b.x) : b.rot;
  const push = (b.knock * 4.2) / e.def.mass;

  if (b.st) afflict(w, e, b.st, c.base, c);
  if (own) {
    if (m.chill) afflict(w, e, { chill: 1 }, c.base, c);
    if (m.burn) afflict(w, e, { burn: 1 }, c.base * 1.5, c);
    if (m.poison) afflict(w, e, { poison: 1 }, c.base, c);
    if (m.stun) afflict(w, e, { stun: 0.55 }, c.base, c);
    if (m.fear) {
      afflict(w, e, { weak: 3 }, c.base, c);
      if (!e.boss) e.fear = Math.max(e.fear, 1);
    }
    if (m.leech) w.leech(c, 0.003);
    if (m.chain) arcsFrom(w, c, e.x, e.y, m.chain, d * 0.34, e);
    onHit(w, c, e);
  }
  w.sink.sfx(kind === 'hit' ? 'hit' : 'crit', 0.5);
  if (kind !== 'hit') {
    w.sink.fx(kind === 'crit' ? 'crit' : 'hit', e.x, e.y, { rot: a, scale: e.boss ? 1.2 : 0.8 });
    if (kind === 'star') w.sink.stop(30);
  } else w.sink.fx('hit', e.x, e.y, { rot: a, palette: c.tech.palette, scale: 0.9 });
  hurt(w, e, d, { cast: c, kind, kx: Math.cos(a) * push, ky: Math.sin(a) * push, pierce: own && m.pierceAll > 0 });
}

/** Takes life from a foe. Returns true when it dies. */
export function hurt(w: World, e: Enemy, raw: number, o: Blow): boolean {
  if (!e.on) return false;
  let d = raw;
  if (e.weak > 0) d *= 1.2;
  if (e.freeze > 0) d *= 1.25;
  if (!o.pierce && !o.dot) d = Math.max(d * 0.25, d - e.armor);
  const c = o.cast;
  if (c?.heaven && e.boss) d *= BOSS_RESISTS;
  if (c?.tech.close === 'thrust' && !c.mini && !o.dot) {
    const line = CLOSES.thrust.power * Math.min(1.7, c.tech.closeMul);
    const left = (e.hp - d) / e.max;
    if (e.boss) {
      if (left < 0.3) d *= 1.3;
    } else if (left > 0 && left < (e.elite ? line * 0.6 : line)) {
      d = e.hp + 1;
      w.sink.fx('crit', e.x, e.y, { palette: 'metal' });
    }
  }
  const real = Math.min(d, e.hp);
  e.hp -= d;
  w.dealt += real;
  if (d > w.best) w.best = d;
  if (c) {
    if (c.rune) w.runeDealt += real;
    w.damageBy.set(c.tech.key, (w.damageBy.get(c.tech.key) ?? 0) + real);
    if (!c.mini) e.last = c;
  }
  if (!o.dot) e.flash = 0.09;
  if (o.kx && !e.boss) {
    e.kx += o.kx;
    e.ky += o.ky ?? 0;
  }
  w.sink.number(e.x, e.y, d, o.kind ?? (o.dot ? 'dot' : 'hit'));
  if (e.hp > 0) return false;
  fell(w, e, c && !c.mini ? c : e.last);
  return true;
}

function fell(w: World, e: Enemy, c: Cast | null): void {
  e.on = false;
  const { x, y } = e;
  w.sink.fx('inkdeath', x, y, { scale: e.boss ? 2.6 : e.elite ? 1.5 : 0.85 + e.r * 0.35 });
  w.sink.burst('ink', x, y, e.boss ? 40 : 4);
  w.sink.sfx(e.boss ? 'bossDown' : 'kill', 0.6);
  if (e.boss) {
    w.sink.shake(1.4);
    w.sink.stop(180);
  } else if (e.elite) {
    w.sink.shake(0.6);
    w.sink.stop(60);
  }
  // The explosion belongs to the cast that lit the foe. Its strikes are counted, or one spark would clear the field.
  const lit = e.igniteBy;
  if (e.ignite > 0 && e.burnT > 0 && lit && lit.procs > 0) {
    lit.procs--;
    w.blast(lit, x, y, 1.9, e.ignite / lit.base, 'boom', 0.62, 'fire');
  }
  w.onKill(e);
  if (c?.tech.close) onKill(w, c, e);
}

const proc = (w: World, c: Cast): number => {
  const close = c.tech.close;
  if (!close || c.procs <= 0) return 0;
  const def = CLOSES[close];
  if (!w.rng.chance(def.chance)) return 0;
  c.procs--;
  return def.power * c.tech.closeMul;
};

function onHit(w: World, c: Cast, e: Enemy): void {
  switch (c.tech.close) {
    case 'tiger':
      afflict(w, e, { bleed: 1 }, c.base * CLOSES.tiger.power * c.tech.closeMul * 4, c);
      return;
    case 'flame':
      afflict(w, e, { burn: 1 }, c.base * c.tech.closeMul, c);
      e.ignite = Math.max(e.ignite, c.base * CLOSES.flame.power * c.tech.closeMul);
      e.igniteBy = c;
      return;
    case 'frost':
      afflict(w, e, { chill: 1 }, c.base, c);
      return;
    case 'dipper':
      if (++e.marks >= 7) {
        e.marks = 0;
        w.mini(c, 'dipper', e.x, e.y, 0, CLOSES.dipper.power * c.tech.closeMul * 0.5);
      }
      return;
    case 'rain':
    case 'plum':
    case 'thunder': {
      const p = proc(w, c);
      if (p) w.mini(c, c.tech.close, e.x, e.y, w.rng.range(0, 6.28), p);
      return;
    }
    default:
  }
}

function onKill(w: World, c: Cast, e: Enemy): void {
  const close = c.tech.close;
  if (!close || CLOSES[close].on !== 'kill') return;
  if (close === 'frost' && e.chillT <= 0 && e.freeze <= 0) return;
  const p = proc(w, c);
  if (!p) return;
  const { x, y } = e;
  switch (close) {
    case 'frost':
      w.mini(c, 'frost', x, y, 0, p);
      return;
    case 'serpent':
      w.pool(c, x, y, 1.6, 3.6, p, 'poison');
      return;
    case 'shadow': {
      const t = w.nearest(x, y, 7, e);
      if (t) w.mini(c, 'shadow', x, y, Math.atan2(t.y - y, t.x - x), p);
      return;
    }
    case 'blood':
      w.heal(1 * c.tech.closeMul, true);
      w.blast(c, x, y, 1.9, p * 1.9, 'blood', 0.5, 'blood');
      return;
    case 'orbit':
      w.guard(c, p);
      return;
    case 'leopard':
      w.loadout.hasten(c.tech.key, p);
      w.sink.fx('dash', w.hero.x, w.hero.y, { palette: 'fire', scale: 0.55, layer: 'ground', rot: Math.atan2(w.hero.fy, w.hero.fx) });
      return;
    default:
  }
}

/** An attack body has run its course. Finishing strikes that wait for the end start here. */
export function finish(w: World, b: Body, x: number, y: number): void {
  const c = b.cast, close = c.tech.close;
  if (!close || CLOSES[close].on !== 'end') return;
  const p = proc(w, c);
  if (!p) return;
  const e = w.nearest(x, y, 8);
  const a = e ? Math.atan2(e.y - y, e.x - x) : b.rot;
  switch (close) {
    case 'taichi':
      w.collapse(c, x, y, p);
      return;
    case 'guqin':
      for (let i = 0; i < 3; i++) w.later(i * 0.2, () => w.ring(c, x, y, 1.9 + i * 0.5, p * 1.3));
      return;
    case 'crane':
      w.heal(w.hero.max * 0.008 * c.tech.closeMul, true);
      w.mini(c, 'crane', x, y, a, p);
      return;
    case 'bell':
      w.shield(0.025 * c.tech.closeMul);
      w.blast(c, x, y, 2.6, p * 2, 'bellbreak', 0.7, 'gold', 2);
      return;
    case 'palms':
      for (let i = 0; i < 5; i++) {
        w.later(i * 0.07, () => {
          const px = x + w.rng.range(-1.5, 1.5), py = y + w.rng.range(-1.5, 1.5);
          w.blast(c, px, py, 1.15, p * 0.75, 'palmshot', 0.75, 'gold');
        });
      }
      return;
    default:
      w.mini(c, close, x, y, a, p);
  }
}

/** Lightning that walks from foe to foe. */
export function arcsFrom(w: World, c: Cast, x: number, y: number, n: number, dmg: number, skip?: Enemy): void {
  let px = x, py = y, d = dmg;
  const seen = new Set<Enemy>(skip ? [skip] : []);
  const out: Enemy[] = [];
  for (let i = 0; i < n; i++) {
    const k = w.grid.near(px, py, 3.4, out);
    let best: Enemy | null = null, bd = 3.4;
    for (let j = 0; j < k; j++) {
      const e = out[j]!;
      const dist = hypot(e.x - px, e.y - py);
      if (dist < bd && dist > 0.1 && !seen.has(e)) {
        bd = dist;
        best = e;
      }
    }
    if (!best) return;
    seen.add(best);
    w.sink.bolt(px, py, best.x, best.y, c.tech.open === 'thunder' ? 'thunder' : c.tech.tint ?? 'thunder');
    px = best.x;
    py = best.y;
    hurt(w, best, d, { cast: c, dot: true });
    d *= 0.85;
  }
}

/** Damage over time and the end of every status. */
export function tickStatus(w: World, e: Enemy, dt: number): void {
  if (e.chillT > 0 && (e.chillT -= dt) <= 0) e.chill = 0;
  if (e.burnT > 0 && (e.burnT -= dt) <= 0) e.burn = 0;
  if (e.poisonT > 0 && (e.poisonT -= dt) <= 0) e.poison = 0;
  if (e.bleedT > 0 && (e.bleedT -= dt) <= 0) e.bleed = 0;
  e.weak = Math.max(0, e.weak - dt);
  e.slow = Math.max(0, e.slow - dt);
  const rate = e.burn + e.poison + e.bleed;
  if (rate <= 0) return;
  e.dotT += dt;
  if (e.dotT < 0.5) return;
  e.dotT -= 0.5;
  if (e.bleed > 0 && w.rng.chance(0.5)) w.sink.burst('blood', e.x, e.y, 2, 0.6);
  hurt(w, e, rate * 0.5, { cast: e.dotBy ?? e.last, dot: true });
}
