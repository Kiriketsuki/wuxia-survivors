import { describe, expect, it } from 'vitest';
import { INNER, INNER_MAX } from '../../src/data/inner.ts';
import { MOVE_IDS, STARTERS } from '../../src/data/movements.ts';
import { CHAIN, START_SLOTS, cardKey, type Card } from '../../src/sim/loadout.ts';
import { RANK_MAX } from '../../src/technique/compile.ts';
import { DT, world } from './helpers/field.ts';

const all = (w: ReturnType<typeof world>): string[] => w.loadout.slots.flat();

describe('loadout', () => {
  it('starts with the movement of the hero, and with more when the meridians give them', () => {
    expect(world().loadout.slots).toEqual([['slash'], [], []]);
    const w = world({ stats: { slot: 1, startMove: 2, reroll: 1 } });
    expect(w.loadout.slots).toHaveLength(START_SLOTS + 1);
    expect(all(w)).toHaveLength(3);
    expect(w.loadout.rerolls).toBe(2);
  });

  it('learns a movement once and only where a chain has room', () => {
    const l = world().loadout;
    l.learn('dart', 0);
    l.learn('dart', 1);
    l.learn('plum', 0);
    l.learn('frost', 0);
    l.learn('frost', 9);
    expect(l.slots).toEqual([['slash', 'dart', 'plum'], [], []]);
    expect(l.rank('frost')).toBe(0);
    expect(l.openSeats()).toEqual([1, 2]);
    expect(l.ready.map((r) => r.tech.key)).toEqual(['slash>dart>plum']);
  });

  it('swaps two movements and moves one into an open chain', () => {
    const l = world().loadout;
    l.learn('dart', 0);
    l.learn('plum', 1);
    l.swap([0, 0], [1, 0]);
    expect(l.slots).toEqual([['plum', 'dart'], ['slash'], []]);
    l.swap([0, 0], [2, 0]);
    expect(l.slots).toEqual([['dart'], ['slash'], ['plum']]);
    l.swap([0, 0], [0, 1]);
    l.swap([5, 0], [0, 0]);
    expect(l.slots).toEqual([['dart'], ['slash'], ['plum']]);
  });

  it('refuses a move into a full chain', () => {
    const l = world().loadout;
    for (const m of ['dart', 'plum'] as const) l.learn(m, 0);
    l.learn('frost', 1);
    l.swap([1, 0], [0, 3]);
    expect(l.slots).toEqual([['slash', 'dart', 'plum'], ['frost'], []]);
  });

  it('gives no free cast for a swap', () => {
    const w = world();
    w.loadout.learn('dart', 1);
    const wait = w.loadout.ready[0]!.wait;
    w.loadout.swap([0, 0], [1, 0]);
    expect(w.loadout.ready.find((r) => r.tech.open === 'slash')!.wait).toBeCloseTo(wait);
  });

  it('raises ranks to the limit and no further', () => {
    const l = world().loadout;
    for (let i = 0; i < 9; i++) l.take({ kind: 'rank', id: 'slash', to: 2 });
    expect(l.rank('slash')).toBe(RANK_MAX);
    for (let i = 0; i < 20; i++) l.openChest();
    expect(l.rank('slash')).toBe(RANK_MAX);
  });

  it('adds inner arts to the bonuses', () => {
    const w = world(), art = INNER.find((a) => a.id === 'intent')!;
    const before = w.stats.atk;
    w.loadout.take({ kind: 'inner', art, to: 2 });
    expect(w.stats.atk).toBe(before + art.per.atk! * 2);
  });

  it('offers three different cards that the hero can take, through a whole run', () => {
    for (let seed = 1; seed <= 12; seed++) {
      const w = world({ seed, known: seed % 2 ? STARTERS : MOVE_IDS, stats: { slot: seed % 3 } }), l = w.loadout;
      for (let n = 0; n < 130; n++) {
        const cards = l.offer(3);
        expect(cards).toHaveLength(3);
        const real = cards.filter((c) => c.kind !== 'rest');
        expect(new Set(real.map(cardKey)).size).toBe(real.length);
        for (const c of real) check(w, c);
        l.take(cards[n % 3]!, l.openSeats()[0] ?? 0);
        expect(l.inner.size).toBeLessThanOrEqual(6);
      }
      expect(new Set(all(w)).size).toBe(all(w).length);
      expect(l.slots.every((s) => s.length <= CHAIN)).toBe(true);
    }
  });

  it('falls back to rest when nothing is left', () => {
    const w = world({ known: ['slash'] }), l = w.loadout;
    l.ranks.set('slash', RANK_MAX);
    for (const a of INNER.slice(0, 6)) l.inner.set(a.id, INNER_MAX);
    expect(l.offer(3).every((c) => c.kind === 'rest')).toBe(true);
    w.refresh();
    w.hero.hp = 10;
    l.take({ kind: 'rest' });
    expect(w.hero.hp).toBeCloseTo(10 + w.hero.max * 0.3);
  });

  it('casts only when a foe is near', () => {
    const w = world();
    w.director.step = () => undefined;
    for (let i = 0; i < 90; i++) w.step(DT);
    expect(w.found.size).toBe(0);
    w.director.spawn('brute', 2, 0);
    for (let i = 0; i < 90; i++) w.step(DT);
    expect([...w.found]).toEqual(['slash']);
  });
});

function check(w: ReturnType<typeof world>, c: Card): void {
  const l = w.loadout;
  if (c.kind === 'learn') {
    expect(w.cfg.known).toContain(c.id);
    expect(l.rank(c.id)).toBe(0);
    expect(l.openSeats().length).toBeGreaterThan(0);
  } else if (c.kind === 'rank') {
    expect(c.to).toBe(l.rank(c.id) + 1);
    expect(c.to).toBeLessThanOrEqual(RANK_MAX);
  } else if (c.kind === 'inner') expect(c.to).toBeLessThanOrEqual(INNER_MAX);
}
