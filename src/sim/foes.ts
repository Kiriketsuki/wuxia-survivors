import { TAU, damp, hypot } from '../core/math.ts';
import { ENEMIES } from '../data/enemies.ts';
import type { FxId } from '../data/fx.ts';
import type { PaletteId } from '../data/movements.ts';
import { stepBoss } from './bosses.ts';
import { tickStatus } from './combat.ts';
import type { Enemy, Hazard } from './types.ts';
import type { World } from './world.ts';

const near: Enemy[] = [];
/** These sheets lie on the ground. Above the figures they would hide the hero at the moment he must move. */
const FLAT: ReadonlySet<FxId> = new Set<FxId>(['quake', 'frost', 'blood', 'whirl']);

export function warnCircle(w: World, x: number, y: number, r: number, warn: number, dmg: number, sheet: FxId | null = 'boom', o: Partial<Hazard> = {}): void {
  w.hazards.push({ shape: 'circle', x, y, r, len: 0, rot: 0, warn, t: 0, dmg, linger: 0, tick: 0, sheet, scale: r / 2.9, palette: 'danger' as PaletteId, hit: false, ...o });
}

export function warnLine(w: World, x: number, y: number, rot: number, len: number, r: number, warn: number, dmg: number, sheet: FxId | null = null): void {
  w.hazards.push({ shape: 'line', x, y, r, len, rot, warn, t: 0, dmg, linger: 0, tick: 0, sheet, scale: len / 8, palette: 'danger', hit: false });
}

export function shoot(w: World, x: number, y: number, a: number, speed: number, dmg: number, r = 0.24): void {
  if (w.bolts.length > 260) return;
  w.bolts.push({ x, y, vx: Math.cos(a) * speed, vy: Math.sin(a) * speed, r, dmg, life: 5, age: 0, palette: 'danger' });
}

/** Moves one common foe. Returns its wish speed along the line to the hero. */
function think(w: World, e: Enemy, dt: number, d: number, ang: number): { v: number; a: number } {
  const h = w.hero;
  e.cd -= dt;
  switch (e.def.ai) {
    case 'shoot': {
      if (e.state === 1) {
        if ((e.stateT -= dt) <= 0) {
          e.state = 0;
          e.cd = w.rng.range(2.6, 3.8);
          shoot(w, e.x, e.y - 0.2, Math.atan2(h.y - e.y, h.x - e.x), 5.2, e.dmg * 1.1);
        }
        return { v: 0, a: ang };
      }
      if (d < 7 && e.cd <= 0) {
        e.state = 1;
        e.stateT = 0.55;
        return { v: 0, a: ang };
      }
      return d > 5.6 ? { v: 1, a: ang } : d < 3.6 ? { v: -0.7, a: ang } : { v: 0.4, a: ang + 1.5 * (e.slot % 2 ? 1 : -1) };
    }
    case 'lunge':
    case 'charge': {
      const spear = e.def.ai === 'charge';
      const range = spear ? 5.4 : 4;
      if (e.state === 0 && d < range && e.cd <= 0) {
        e.state = 1;
        e.stateT = spear ? 0.7 : 0.48;
        e.ax = Math.cos(ang);
        e.ay = Math.sin(ang);
        w.hazards.push({ shape: 'line', x: e.x, y: e.y, r: 0.42, len: spear ? 5.6 : 4, rot: ang, warn: e.stateT, t: 0, dmg: 0, linger: 0, tick: 0, sheet: null, scale: 1, palette: 'danger', hit: false });
      }
      if (e.state === 1) {
        if ((e.stateT -= dt) <= 0) {
          e.state = 2;
          e.stateT = spear ? 0.62 : 0.34;
        }
        return { v: 0, a: ang };
      }
      if (e.state === 2) {
        const v = spear ? 8.6 : 11.5;
        e.x += e.ax * v * dt;
        e.y += e.ay * v * dt;
        if ((e.stateT -= dt) <= 0) {
          e.state = 0;
          e.cd = w.rng.range(2.6, 4);
        }
        return { v: 0, a: ang };
      }
      return { v: 1, a: ang };
    }
    case 'hop': {
      e.stateT += dt;
      const k = (e.stateT + e.slot * 0.13) % 0.86;
      return { v: k < 0.43 ? 1.95 : 0, a: ang };
    }
    default:
      return { v: 1, a: ang };
  }
}

export function stepFoes(w: World, dt: number): void {
  const h = w.hero;
  const farX = w.viewW + 6, farY = w.viewH + 7;
  for (const e of w.foes) {
    if (!e.on) continue;
    tickStatus(w, e, dt);
    if (!e.on) continue;
    e.born += dt;
    e.flash = Math.max(0, e.flash - dt);
    const dx = h.x - e.x, dy = h.y - e.y, d = hypot(dx, dy) || 1e-6;
    const ang = Math.atan2(dy, dx);
    const held = e.freeze > 0 || e.stun > 0;
    e.freeze = Math.max(0, e.freeze - dt);
    e.stun = Math.max(0, e.stun - dt);

    let vx = 0, vy = 0;
    if (!held) {
      if (e.fear > 0) {
        e.fear -= dt;
        vx = (-dx / d) * e.speed * 1.1;
        vy = (-dy / d) * e.speed * 1.1;
      } else {
        const go = e.boss ? stepBoss(w, e, dt, d, ang) : think(w, e, dt, d, ang);
        const drag = Math.max(e.boss ? 0.8 : 0.4, 1 - e.chill * (e.boss ? 0.06 : 0.2)) * (e.slow > 0 ? (e.boss ? 0.85 : 0.6) : 1);
        vx = Math.cos(go.a) * go.v * e.speed * drag;
        vy = Math.sin(go.a) * go.v * e.speed * drag;
      }
      if (Math.abs(dx) > 0.2) e.face = Math.sign(dx);
      e.anim += dt * hypot(vx, vy) * 0.62;
    }
    e.x += (vx + e.kx) * dt;
    e.y += (vy + e.ky) * dt;
    e.kx = damp(e.kx, 0, 9, dt);
    e.ky = damp(e.ky, 0, 9, dt);

    // Foes push each other apart, so a crowd reads as a crowd and not as one sprite. Slow time slows the push too.
    const give = Math.min(0.42, 25.2 * dt);
    const n = w.grid.near(e.x, e.y, e.r + 0.65, near);
    for (let i = 0; i < n; i++) {
      const o = near[i]!;
      if (o === e || o.slot < e.slot) continue;
      const ox = o.x - e.x, oy = o.y - e.y, min = (e.r + o.r) * 0.92, q = ox * ox + oy * oy;
      if (q >= min * min || q < 1e-6) continue;
      const l = Math.sqrt(q), push = (min - l) * give, a = e.boss ? 0 : o.boss ? 1 : 0.5;
      e.x -= (ox / l) * push * a * 2;
      e.y -= (oy / l) * push * a * 2;
      o.x += (ox / l) * push * (1 - a) * 2;
      o.y += (oy / l) * push * (1 - a) * 2;
    }
    if (d < e.r + h.r && !held && e.born > 0.25 && h.dash <= 0) w.hitHero(e.dmg, e.x, e.y);

    // A foe that falls behind returns at the far edge, so running away does not empty the field.
    if (!e.boss && (Math.abs(e.x - h.x) > farX || Math.abs(e.y - h.y) > farY)) {
      if (e.elite) {
        e.x += dx * 0.4;
        e.y += dy * 0.4;
      } else {
        const p = w.director.edge();
        e.x = p.x;
        e.y = p.y;
      }
    }
  }

  for (let i = w.bolts.length - 1; i >= 0; i--) {
    const b = w.bolts[i]!;
    b.age += dt;
    b.x += b.vx * dt;
    b.y += b.vy * dt;
    if (b.life > 0 && hypot(b.x - h.x, b.y - h.y) < b.r + h.r * 0.8 && h.safe <= 0) {
      w.hitHero(b.dmg, b.x, b.y);
      b.life = 0;
    }
    if ((b.life -= dt) <= 0) {
      w.bolts[i] = w.bolts[w.bolts.length - 1]!;
      w.bolts.pop();
    }
  }
}

export function inHazard(z: Hazard, x: number, y: number, r: number): boolean {
  const dx = x - z.x, dy = y - z.y;
  if (z.shape === 'circle') return hypot(dx, dy) < z.r + r;
  const c = Math.cos(z.rot), s = Math.sin(z.rot);
  const u = dx * c + dy * s;
  return u > -r && u < z.len + r && Math.abs(-dx * s + dy * c) < z.r + r;
}

export function stepHazards(w: World, dt: number): void {
  const h = w.hero;
  for (let i = w.hazards.length - 1; i >= 0; i--) {
    const z = w.hazards[i]!;
    z.t += dt;
    if (z.t >= z.warn) {
      if (!z.hit) {
        z.hit = true;
        if (z.sheet) w.sink.fx(z.sheet, z.x, z.y, { rot: z.rot, scale: z.scale, palette: z.palette, layer: FLAT.has(z.sheet) ? 'ground' : 'over' });
        if (z.dmg > 0 && z.r > 1.4) {
          w.sink.shake(0.35);
          w.sink.sfx('heavy', 0.5);
        }
        if (z.dmg > 0 && z.linger <= 0 && inHazard(z, h.x, h.y, h.r * 0.5)) w.hitHero(z.dmg, z.x, z.y);
      } else if (z.linger > 0 && (z.tick -= dt) <= 0) {
        z.tick = 0.5;
        if (inHazard(z, h.x, h.y, 0)) w.hitHero(z.dmg, z.x, z.y);
      }
      if (z.t > z.warn + z.linger) {
        w.hazards[i] = w.hazards[w.hazards.length - 1]!;
        w.hazards.pop();
      }
    }
  }
}

/** A ring of bolts, for bosses. */
export function boltRing(w: World, x: number, y: number, n: number, a0: number, speed: number, dmg: number): void {
  for (let i = 0; i < n; i++) shoot(w, x, y, a0 + (i * TAU) / n, speed, dmg, 0.28);
}

export const hpOf = (id: keyof typeof ENEMIES): number => ENEMIES[id].hp;
