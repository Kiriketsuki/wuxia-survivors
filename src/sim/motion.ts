import { clamp, damp, easeOut, hypot, turn as turnBy } from '../core/math.ts';
import { FX_HIT } from '../data/fx.ts';
import { finish, strike } from './combat.ts';
import { along, type Place } from './path.ts';
import { type Body, type BodyInit, type Cast, type Enemy, MAX_ENEMIES } from './types.ts';
import type { World } from './world.ts';

const near: Enemy[] = [];
const touched: Enemy[] = [];

/** Sheets lead their strike by this much when FX_HIT names no time. */
const LEAD = 0.05;

/** The picture starts late enough for its own strike frame to meet the damage. */
const pictureWait = (b: BodyInit): number => Math.max(0, (b.delay ?? 0) - ((b.sheet && FX_HIT[b.sheet]) ?? (b.loop ? 0 : LEAD)));

/** Copies a description into a pooled body. World.place adds what depends on the hero. */
export function fillBody(B: Body, b: BodyInit, c: Cast, area: number, wait: number): void {
  const m = c.tech.mods;
  B.on = true;
  B.ended = B.guard = false;
  B.cast = c;
  B.shape = b.shape;
  B.r0 = B.r = b.r * area;
  B.r1 = (b.rTo ?? b.r) * area;
  B.len0 = B.len = (b.len ?? 0) * area;
  B.len1 = (b.lenTo ?? b.len ?? 0) * area;
  B.arc = b.arc ?? 0;
  B.expand = b.expand ?? 0;
  B.delay = (b.delay ?? 0) + wait;
  B.rehit = b.rehit ?? Infinity;
  B.pierce = m.pierceAll && !c.mini ? 9999 : b.pierce ?? 9999;
  B.knock = (b.knock ?? 0.8) * (c.mini ? 0.8 : m.knock);
  B.crit = b.crit ?? 0;
  B.turn = b.turn ?? 0;
  B.wander = b.wander ?? 0;
  B.pull = b.pull ?? 0;
  B.boom = b.boomerang ? 1 : 0;
  B.age = B.trailT = B.orbitR = B.show = 0;
  B.spin = B.snake = B.spiral = B.grow = B.drift = B.pulse = B.trail = 0;
  B.pulseT = 0.3;
  B.proj = !!b.speed && !b.zone;
  B.breaks = !c.mini && m.ward > 0;
  B.plain = !!b.plain;
  B.st = b.st ?? null;
  B.onEnd = b.onEnd ?? null;
  B.ride = b.ride ?? null;
  B.worm = b.worm ?? null;
  B.rideS = 0;
  B.hub = false;
  B.sheet = b.sheet ?? null;
  B.palette = b.palette ?? null;
  B.scale = (b.scale ?? 1) * area;
  B.fxT = -wait - pictureWait(b);
  B.loop = !!b.loop;
  B.upright = !!b.upright;
  B.layer = b.layer ?? 'over';
  B.flip = !!b.flip;
}

export function stepBody(w: World, b: Body, dt: number): void {
  if (!b.on) return;
  const h = w.hero;
  b.fxT += dt;
  if (b.follow) {
    b.x = h.x + b.ox;
    b.y = h.y + b.oy;
  }
  if (b.ride) travel(b, b.delay > 0 ? 0 : dt);
  if (b.orbitR > 0) {
    b.orbitA += b.orbitW * dt;
    const R = circleRadius(w, b, dt);
    b.x = (b.hub ? b.hubX : h.x) + Math.cos(b.orbitA) * R;
    b.y = (b.hub ? b.hubY : h.y) + Math.sin(b.orbitA) * R;
    if (!b.upright && b.shape === 'circle') b.rot = b.orbitA + (Math.sign(b.orbitW) * Math.PI) / 2;
  }
  if (b.delay > 0) {
    b.delay -= dt;
    return;
  }
  if (b.ended) return;
  b.age += dt;
  if (b.age >= b.life) {
    end(w, b);
    return;
  }
  const k = b.age / b.life;
  if (!b.ride) move(w, b, dt, k);
  const e = b.expand > 0 ? easeOut(b.age / b.expand, 2) : 1;
  b.r = (b.r0 + (b.r1 - b.r0) * e) * (b.grow ? 0.7 + 1.05 * k : 1);
  b.len = b.len0 + (b.len1 - b.len0) * e;
  sideEffects(w, b, dt);
  if (b.dmg > 0) collide(w, b);
}

const spot: Place = { x: 0, y: 0, rot: 0 };

/** Carries the body, or the middle of its circle, along the drawn path. */
function travel(b: Body, dt: number): void {
  const r = b.ride!;
  b.rideS += r.pace * dt;
  const s = b.rideS;
  along(r.path, s, spot);
  const side = (r.side ?? 0) + (r.sway ? Math.sin(s * 1.4 + b.slot * 1.7) * r.sway : 0);
  const x = spot.x + Math.sin(spot.rot) * side, y = spot.y - Math.cos(spot.rot) * side;
  if (b.orbitR > 0) {
    b.hub = true;
    b.hubX = x;
    b.hubY = y;
  } else {
    b.x = x;
    b.y = y;
    if (!b.upright) b.rot = spot.rot;
  }
  // The head of a long body waits at the end until its tail has arrived.
  if (s < r.path.len + (b.worm ? b.worm.n * b.worm.gap * b.scale : 0)) return;
  if (r.after === 'end') b.age = b.life;
  b.ride = null;
}

/** Seeking swords reach for the nearest foe, coiling ones weave, and spiralling ones wind outward. */
function circleRadius(w: World, b: Body, dt: number): number {
  if (b.drift) {
    const e = w.nearest(w.hero.x, w.hero.y, 6);
    b.orbitR = damp(b.orbitR, e ? clamp(hypot(e.x - w.hero.x, e.y - w.hero.y), 1.4, 5.4) : b.orbitR, 3, dt);
  }
  if (b.snake) return b.orbitR + Math.sin(b.age * 6) * 0.8;
  if (b.spiral) return b.orbitR * (0.75 + 0.9 * clamp(b.age / b.life));
  return b.orbitR;
}

function sideEffects(w: World, b: Body, dt: number): void {
  if (b.pull > 0) drag(w, b, dt);
  if (b.pulse && (b.pulseT -= dt) <= 0) {
    b.pulseT = 0.5;
    w.ring(b.cast, b.x, b.y, 1.9, 0.42);
  }
  if (b.trail > 0 && (b.trailT -= dt * Math.max(2.5, b.speed)) <= 0) {
    b.trailT = 1.7;
    b.trail--;
    w.sprout(b.cast, b.x, b.y);
  }
  if (b.breaks) breakBolts(w, b);
}

function move(w: World, b: Body, dt: number, k: number): void {
  if (b.spin) b.rot += b.spin * dt;
  if (b.wander) b.rot += (w.rng.next() - 0.5) * b.wander * 8 * dt;
  if (b.orbitR <= 0 && (b.drift || (b.turn && b.speed))) hunt(w, b, dt);
  if (!b.speed) return;
  if (b.spiral) b.rot += (5.4 / (1 + b.age * 2.2)) * dt;
  if (b.boom && k > (b.boom === 2 ? 0.32 : 0.45)) turnHome(w, b, dt);
  let vx = Math.cos(b.rot) * b.speed, vy = Math.sin(b.rot) * b.speed;
  if (b.snake) {
    const side = Math.cos(b.age * 9) * (b.speed * 0.75 + 1.2);
    vx += -Math.sin(b.rot) * side;
    vy += Math.cos(b.rot) * side;
  }
  b.x += vx * dt;
  b.y += vy * dt;
}

/** Shots turn towards the nearest foe. Strikes and zones drift to it. */
function hunt(w: World, b: Body, dt: number): void {
  const e = w.nearest(b.x, b.y, 7);
  if (!e) return;
  const a = Math.atan2(e.y - b.y, e.x - b.x);
  if (b.speed) b.rot += clamp(turnBy(b.rot, a), -b.turn * dt, b.turn * dt);
  else if (hypot(e.x - b.x, e.y - b.y) > 0.3) {
    b.x += Math.cos(a) * b.drift * dt;
    b.y += Math.sin(a) * b.drift * dt;
  }
}

function turnHome(w: World, b: Body, dt: number): void {
  const h = w.hero, a = Math.atan2(h.y - b.y, h.x - b.x);
  b.rot += clamp(turnBy(b.rot, a), -11 * dt, 11 * dt);
  if (Math.abs(turnBy(b.rot, a)) < 0.25) {
    b.rot = a;
    if (hypot(h.x - b.x, h.y - b.y) < 0.8) {
      if (b.boom === 2) {
        // The Returning flow on a crane sends it out one more time.
        b.boom = 1;
        b.age = 0;
        b.rot += Math.PI * 0.8;
      } else b.age = b.life;
      // Every foe can be hit again on the way back.
      w.forget(b);
    }
  }
  if (b.rehit === Infinity) b.rehit = 0.5;
}

function drag(w: World, b: Body, dt: number): void {
  const R = b.r + 2.2, n = w.grid.near(b.x, b.y, R, near);
  for (let i = 0; i < n; i++) {
    const e = near[i]!;
    const dx = b.x - e.x, dy = b.y - e.y, d = hypot(dx, dy);
    if (d > R || d < 0.25) continue;
    const v = Math.min(d, (b.pull * dt) / Math.max(1, e.def.mass * 0.7));
    e.x += (dx / d) * v;
    e.y += (dy / d) * v;
  }
}

function breakBolts(w: World, b: Body): void {
  for (const o of w.bolts) {
    if (o.life <= 0 || !touches(b, o.x, o.y, o.r + 0.15)) continue;
    o.life = 0;
    w.sink.fx('hit', o.x, o.y, { palette: 'gold' });
  }
}

export function touches(b: Body, x: number, y: number, r: number): boolean {
  const dx = x - b.x, dy = y - b.y;
  if (b.shape === 'circle') return dx * dx + dy * dy < (b.r + r) * (b.r + r);
  const c = Math.cos(b.rot), s = Math.sin(b.rot);
  const u = dx * c + dy * s, v = Math.abs(-dx * s + dy * c);
  if (b.shape === 'line') return u > -r && u < b.len + r && v < b.r + r;
  const d = hypot(dx, dy);
  if (d > b.r + r) return false;
  if (d < r + 0.45) return true;
  return Math.abs(Math.atan2(-dx * s + dy * c, u)) < b.arc + Math.asin(Math.min(1, r / d));
}

function collide(w: World, b: Body): void {
  const line = b.shape === 'line', half = line ? b.len * 0.5 : 0;
  const n = w.grid.near(b.x + Math.cos(b.rot) * half, b.y + Math.sin(b.rot) * half, half + b.r + 1, touched);
  for (let i = 0; i < n; i++) {
    const e = touched[i]!;
    if (!e.on || !touches(b, e.x, e.y, e.r)) continue;
    const key = b.slot * MAX_ENEMIES + e.slot, since = w.t - w.last[key]!;
    if (since < b.rehit) continue;
    // The rest of a frame counts towards the next hit. Without this, rapid strikes lose hits at a low frame rate.
    w.last[key] = since < b.rehit * 1.9 ? w.last[key]! + b.rehit : w.t;
    strike(w, b, e);
    if (--b.pierce > 0) continue;
    end(w, b);
    // A spent shot disappears. A strike keeps playing its picture.
    if (b.proj) b.on = false;
    return;
  }
}

function end(w: World, b: Body): void {
  if (b.ended) return;
  b.ended = true;
  if (b.proj || b.loop) b.on = false;
  const tip = b.shape === 'line' ? b.len * 0.85 : b.shape === 'sector' ? b.r * 0.7 : 0;
  const x = b.x + Math.cos(b.rot) * tip, y = b.y + Math.sin(b.rot) * tip;
  b.onEnd?.(x, y);
  if (!b.cast.mini && !b.plain && b.dmg > 0) finish(w, b, x, y);
}
