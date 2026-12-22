import { hypot } from '../core/math.ts';
import type { Enemy, Pickup, PickupKind } from './types.ts';
import type { World } from './world.ts';

const MOST_ORBS = 240;
const REACH = 1.75;
const BOSS_PAGES = 4;
/** Chance that an elite carries a manual page. It sets how many runs the 30 movements take. */
const ELITE_PAGE = 0.75;

function put(w: World, kind: PickupKind, x: number, y: number, value: number): void {
  const a = w.rng.range(0, 6.28), v = w.rng.range(1.5, 3);
  w.pickups.push({ kind, x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, value, pull: false, age: 0 });
}

/**
 * Too many orbs cost frames, so new insight joins an old orb. An orb that nobody can see moves to the kill.
 * Without that move, insight would pile up behind a hero who keeps running.
 */
function join(w: World, xp: number, x: number, y: number): void {
  const h = w.hero;
  let far: Pickup | null = null, best = -1;
  for (let i = 0; i < 12; i++) {
    const p = w.pickups[w.rng.int(w.pickups.length)]!;
    const d = hypot(p.x - h.x, p.y - h.y);
    if (p.kind === 'xp' && !p.pull && d > best) {
      best = d;
      far = p;
    }
  }
  if (!far) {
    w.gainXp(xp);
    return;
  }
  far.value += xp;
  if (Math.abs(far.x - h.x) > w.viewW || Math.abs(far.y - h.y) > w.viewH) Object.assign(far, { x, y, vx: 0, vy: 0, age: 0 });
}

export function dropFrom(w: World, e: Enemy): void {
  const xp = e.def.xp * (e.elite ? 14 : 1);
  if (w.pickups.length > MOST_ORBS) join(w, xp, e.x, e.y);
  else if (e.elite || e.boss) {
    for (let i = 0; i < 6; i++) put(w, 'xp', e.x, e.y, xp / 6);
  } else put(w, 'xp', e.x, e.y, xp);
  if (e.boss) {
    put(w, 'page', e.x, e.y, BOSS_PAGES);
    return;
  }
  if (e.elite) {
    put(w, 'chest', e.x, e.y, 1);
    if (w.rng.chance(ELITE_PAGE)) put(w, 'page', e.x, e.y, 1);
    return;
  }
  const r = w.rng.next();
  if (r < 0.006) put(w, 'bun', e.x, e.y, 22);
  else if (r < 0.0078) put(w, 'magnet', e.x, e.y, 1);
}

function take(w: World, p: Pickup): void {
  switch (p.kind) {
    case 'xp':
      w.gainXp(p.value);
      w.sink.sfx('pickup', 0.3);
      return;
    case 'bun':
      w.heal(w.hero.max * (p.value / 100));
      w.sink.sfx('heal');
      return;
    case 'page':
      w.pages += p.value;
      w.sink.sfx('chest', 0.8);
      w.sink.say(p.value > 1 ? `${p.value} manual pages` : 'Manual page', '残页');
      return;
    case 'chest':
      w.loadout.openChest();
      return;
    case 'magnet':
      for (const o of w.pickups) if (o.kind === 'xp') o.pull = true;
      w.sink.ring(w.hero.x, w.hero.y, 9, 0.6, 'wood');
      w.sink.sfx('chest', 0.6);
  }
}

export function stepPickups(w: World, dt: number): void {
  const h = w.hero;
  const reach = REACH * (1 + w.stats.pickup / 100);
  for (let i = w.pickups.length - 1; i >= 0; i--) {
    const p = w.pickups[i]!;
    p.age += dt;
    const dx = h.x - p.x, dy = h.y - p.y, d = hypot(dx, dy);
    if (!p.pull && p.age > 0.35 && d < reach) p.pull = true;
    if (p.pull) {
      const v = Math.min(24, 7 + p.age * 5);
      p.x += (dx / (d || 1)) * v * dt;
      p.y += (dy / (d || 1)) * v * dt;
      if (d < 0.5 + v * dt) {
        w.pickups[i] = w.pickups[w.pickups.length - 1]!;
        w.pickups.pop();
        take(w, p);
      }
    } else {
      const k = Math.exp(-7 * dt);
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.vx *= k;
      p.vy *= k;
    }
  }
}
