import { INNER, INNER_MAX, type InnerArt } from '../data/inner.ts';
import { MOVES, type MoveId } from '../data/movements.ts';
import { addStats, type Stats } from '../data/stats.ts';
import { RANK_MAX, compile, type Technique } from '../technique/compile.ts';
import { OPENINGS } from './openings.ts';
import type { World } from './world.ts';

export const START_SLOTS = 3;
export const CHAIN = 3;

export type Card =
  | { readonly kind: 'learn'; readonly id: MoveId }
  | { readonly kind: 'rank'; readonly id: MoveId; readonly to: number }
  | { readonly kind: 'inner'; readonly art: InnerArt; readonly to: number }
  | { readonly kind: 'rest' };

interface Ready { tech: Technique; wait: number; full: number; slot: number }

/** Where a movement sits: technique index and position. */
export type Seat = readonly [slot: number, pos: number];

/** The movements that the hero holds in this run and how they are arranged. */
export class Loadout {
  private readonly w: World;
  readonly slots: MoveId[][] = [];
  readonly ranks = new Map<MoveId, number>();
  readonly inner = new Map<string, number>();
  ready: Ready[] = [];
  private readonly rested = new Map<MoveId, { share: number; t: number }>();
  rerolls = 1;

  constructor(w: World) {
    this.w = w;
    const n = this.maxSlots;
    for (let i = 0; i < n; i++) this.slots.push([]);
    const start = w.cfg.hero.start;
    this.slots[0]!.push(start);
    this.ranks.set(start, 1);
    this.rerolls += w.cfg.stats.reroll;
    const more = w.rng.shuffle(w.cfg.known.filter((m) => m !== start)).slice(0, w.cfg.stats.startMove);
    more.forEach((m, i) => {
      this.slots[(i + 1) % n]!.push(m);
      this.ranks.set(m, 1);
    });
  }

  get maxSlots(): number {
    return START_SLOTS + this.w.cfg.stats.slot;
  }

  rank(id: MoveId): number {
    return this.ranks.get(id) ?? 0;
  }

  sum(base: Stats): Stats {
    let s = base;
    for (const a of INNER) s = addStats(s, a.per, this.inner.get(a.id) ?? 0);
    return s;
  }

  /** The wait that an opening still had when it was last in use, less the time since then. */
  private restOf(open: MoveId, full: number): number | undefined {
    const r = this.rested.get(open);
    return r && Math.max(0, r.share - (this.w.t - r.t) / full);
  }

  /** Compiles the arranged techniques. Waiting times carry over, so a swap gives no free cast. */
  build(): void {
    const share = (r: Ready): number => r.wait / Math.max(r.full, 0.01);
    for (const r of this.ready) this.rested.set(r.tech.open, { share: share(r), t: this.w.t });
    const bySlot = new Map(this.ready.map((r) => [r.slot, share(r)]));
    const cdr = 1 - Math.min(0.6, this.w.stats.cdr / 100);
    this.ready = this.slots.flatMap((s, slot) => {
      if (!s.length) return [];
      const tech = compile(s, (id) => this.rank(id));
      const full = OPENINGS[tech.open].cd * tech.mods.cd * cdr;
      return [{ tech, full, slot, wait: full * (this.restOf(tech.open, full) ?? bySlot.get(slot) ?? 0.35) }];
    });
  }

  step(dt: number): void {
    for (const r of this.ready) {
      if ((r.wait -= dt) > 0) continue;
      r.wait = this.w.cast(r.tech) ? r.full : 0.12;
    }
  }

  /** The Runs Down the Wind close: a kill shortens the wait. A drawn chain has none, so it hastens all that is held. */
  hasten(key: string, share: number): void {
    const own = this.ready.filter((r) => r.tech.key === key);
    for (const r of own.length ? own : this.ready) r.wait -= r.full * share;
  }

  // ------------------------------------------------------------- arrange

  /** Seats where a new movement fits: the end of each open chain. */
  openSeats(): number[] {
    return this.slots.map((s, i) => (s.length < CHAIN ? i : -1)).filter((i) => i >= 0);
  }

  learn(id: MoveId, slot: number): void {
    const s = this.slots[slot];
    if (!s || s.length >= CHAIN || this.ranks.has(id)) return;
    s.push(id);
    this.ranks.set(id, 1);
    this.w.refresh();
  }

  /** Swaps two movements, or moves one to the end of another chain. */
  swap(a: Seat, b: Seat): void {
    const A = this.slots[a[0]], B = this.slots[b[0]];
    const x = A?.[a[1]], y = B?.[b[1]];
    if (!A || !B || !x) return;
    if (y) {
      A[a[1]] = y;
      B[b[1]] = x;
    } else {
      if (A !== B && B.length >= CHAIN) return;
      A.splice(a[1], 1);
      B.push(x);
    }
    this.w.refresh();
  }

  // ------------------------------------------------------------- cards

  offer(n = 3): Card[] {
    const w = this.w, out: Card[] = [];
    const room = this.openSeats().length > 0;
    const fresh = room ? w.cfg.known.filter((m) => !this.ranks.has(m)) : [];
    const grow = [...this.ranks].filter(([, r]) => r < RANK_MAX).map(([id]) => id);
    const held = this.ranks.size;
    const arts = INNER.filter((a) => (this.inner.get(a.id) ?? 0) < INNER_MAX && (this.inner.has(a.id) || this.inner.size < 6));
    for (let guard = 0; out.length < n && guard < 60; guard++) {
      const r = w.rng.next();
      // Early levels favour new movements, because mixing needs parts.
      const pNew = held < 4 ? 0.7 : held < 7 ? 0.42 : 0.28;
      let c: Card | null = null;
      if (r < pNew && fresh.length) c = { kind: 'learn', id: w.rng.pick(fresh) };
      else if (r < pNew + 0.36 && grow.length) {
        const id = w.rng.pick(grow);
        c = { kind: 'rank', id, to: this.rank(id) + 1 };
      } else if (arts.length) {
        const art = w.rng.pick(arts);
        c = { kind: 'inner', art, to: (this.inner.get(art.id) ?? 0) + 1 };
      }
      if (c && !out.some((o) => cardKey(o) === cardKey(c))) out.push(c);
    }
    while (out.length < n) out.push({ kind: 'rest' });
    return out;
  }

  /** Takes a card. A new movement needs the technique that receives it. */
  take(c: Card, slot = 0): void {
    switch (c.kind) {
      case 'learn':
        this.learn(c.id, slot);
        break;
      case 'rank':
        this.ranks.set(c.id, Math.min(RANK_MAX, this.rank(c.id) + 1));
        break;
      case 'inner':
        this.inner.set(c.art.id, c.to);
        break;
      case 'rest':
        this.w.heal(this.w.hero.max * 0.3);
        break;
    }
    this.w.refresh();
  }

  /** An elite's chest raises one held movement. */
  openChest(): void {
    const w = this.w;
    const grow = [...this.ranks].filter(([, r]) => r < RANK_MAX).map(([id]) => id);
    w.sink.sfx('chest');
    w.sink.fx('levelup', w.hero.x, w.hero.y);
    if (!grow.length) {
      w.heal(w.hero.max * 0.3);
      return;
    }
    const id = w.rng.pick(grow);
    this.ranks.set(id, this.rank(id) + 1);
    w.refresh();
    w.sink.say(`${MOVES[id].name} rises to rank ${this.rank(id)}`, MOVES[id].seal);
  }
}

export const cardKey = (c: Card): string => (c.kind === 'rest' ? 'rest' : c.kind === 'inner' ? `i:${c.art.id}` : `m:${c.id}`);
