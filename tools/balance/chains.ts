import { findArt } from '../../src/data/arts.ts';
import { MOVE_IDS, MOVES, type MoveId } from '../../src/data/movements.ts';
import { mean, median, quantile, score, tierOf, type Damage } from './dps.ts';
import type { Pool } from './pool.ts';

/** These trade damage for safety, so a lower number is fair. */
export const CONTROL_OPENINGS: ReadonlySet<MoveId> = new Set(['frost', 'taichi', 'drunk', 'quake', 'bell', 'lion']);
export const CONTROL_FLOWS: ReadonlySet<MoveId> = new Set(['wind', 'frost', 'taichi', 'quake', 'bell', 'lion']);
const TIERS = [0, 1, 2, 3];
/** Longer fights for the short lists, because each of their numbers stands alone. */
const LONG = 40;

const pad = (s: string | number, n: number): string => String(s).padStart(n);
const x2 = (v: number): string => v.toFixed(2);

const ratio = (d: Damage, own: Damage): number => score(d, own);

export async function openingReport(pool: Pool, rank = 1): Promise<Damage[]> {
  const list = await pool.bench(MOVE_IDS.map((m) => [m]), LONG, 4, rank, 1);
  const unit = { crowd: median(list.map((d) => d.crowd)), single: median(list.map((d) => d.single)) };
  const rows = MOVE_IDS.map((id, i) => ({ id, d: list[i]!, v: score(list[i]!, unit) }));
  console.log(`\nOPENINGS ALONE, rank ${rank}. Score mixes crowd and single target 70 to 30.`);
  const base = median(rows.filter((r) => tierOf(r.id) === 0).map((r) => r.v));
  for (const t of TIERS) {
    const own = rows.filter((r) => tierOf(r.id) === t).sort((a, b) => b.v - a.v);
    const mid = median(own.map((r) => r.v));
    console.log(`  tier ${t}  median ${x2(mid / base)} of tier 0`);
    for (const r of own) {
      const off = r.v / mid, bad = Math.abs(off - 1) > 0.25 && !(off < 1 && CONTROL_OPENINGS.has(r.id));
      console.log(`    ${r.id.padEnd(8)} crowd ${pad(r.d.crowd.toFixed(0), 5)}  single ${pad(r.d.single.toFixed(1), 6)}  ${pad(x2(off), 5)} of tier${CONTROL_OPENINGS.has(r.id) ? ' (control)' : ''}${bad ? '  <-- outside 25%' : ''}`);
    }
  }
  return list;
}

/** Two-part chains against the opening alone. */
export async function flowReport(pool: Pool, alone: readonly Damage[]): Promise<Damage[]> {
  const pairs = MOVE_IDS.flatMap((o) => MOVE_IDS.map((f): readonly MoveId[] => [o, f]));
  const list = await pool.bench(pairs, LONG, 3);
  console.log('\nFLOWS. Gain over the same opening with no flow, across all 30 openings.');
  for (const [f, id] of MOVE_IDS.entries()) {
    const g = MOVE_IDS.map((o, i) => ({ o, v: ratio(list[i * 30 + f]!, alone[i]!) })).sort((a, b) => a.v - b.v);
    const m = mean(g.map((q) => q.v)), floor = CONTROL_FLOWS.has(id) ? 0.85 : 1;
    const low = g.filter((q) => q.v < floor);
    console.log(`    ${id.padEnd(8)} mean ${x2(m)}${m < 1.25 || m > 1.7 ? ' <--' : '    '}  low ${g[0]!.o} ${x2(g[0]!.v)}, ${g[1]!.o} ${x2(g[1]!.v)}  high ${g[29]!.o} ${x2(g[29]!.v)}, ${g[28]!.o} ${x2(g[28]!.v)}${low.length ? `  below floor: ${low.map((q) => q.o).join(' ')}` : ''}`);
  }
  return list;
}

export async function chainReport(pool: Pool, pairs: readonly Damage[], seconds: number): Promise<void> {
  const chains = pairs.flatMap((_, p) => MOVE_IDS.map((c): readonly MoveId[] => [MOVE_IDS[Math.floor(p / 30)]!, MOVE_IDS[p % 30]!, c]));
  const list = await pool.bench(chains, seconds, 1, 1, 60);
  console.log('\nCLOSES. Gain over the same opening and flow with no close, across all 900 pairs.');
  for (const [c, id] of MOVE_IDS.entries()) {
    const g = pairs.map((d, p) => ratio(list[p * 30 + c]!, d));
    const m = mean(g);
    console.log(`    ${id.padEnd(8)} mean ${x2(m)}${m < 1.2 || m > 1.6 ? ' <--' : '    '}  5% ${x2(quantile(g, 0.05))}  95% ${x2(quantile(g, 0.95))}`);
  }
  spreadReport(chains, list);
}

function spreadReport(chains: readonly (readonly MoveId[])[], list: readonly Damage[]): void {
  const unit = { crowd: median(list.map((d) => d.crowd)), single: median(list.map((d) => d.single)) };
  const rows = chains.map((c, i) => ({ c, v: score(list[i]!, unit), d: list[i]! }));
  const mid = median(rows.map((r) => r.v));
  const all = rows.map((r) => r.v / mid);
  const inside = all.filter((v) => v <= 2.2 && v >= 1 / 2.2).length / all.length;
  console.log(`\nALL ${rows.length} FULL CHAINS against the median chain`);
  console.log(`    inside a factor of 2.2: ${(100 * inside).toFixed(1)}%   above 4: ${all.filter((v) => v > 4).length}   below 0.3: ${all.filter((v) => v < 0.3).length}`);
  console.log(`    lowest ${x2(Math.min(...all))}  5% ${x2(quantile(all, 0.05))}  25% ${x2(quantile(all, 0.25))}  75% ${x2(quantile(all, 0.75))}  95% ${x2(quantile(all, 0.95))}  highest ${x2(Math.max(...all))}`);
  const arts = rows.filter((r) => findArt(r.c)).map((r) => r.v / mid);
  console.log(`    secret arts: median ${x2(median(arts))}, from ${x2(Math.min(...arts))} to ${x2(Math.max(...arts))}`);
  const by = (k: number): string => MOVE_IDS.map((id) => ({ id, v: mean(rows.filter((r) => r.c[k] === id).map((r) => r.v / mid)) })).sort((a, b) => b.v - a.v).map((q) => `${q.id} ${x2(q.v)}`).join('  ');
  console.log(`    mean by opening: ${by(0)}\n    mean by flow: ${by(1)}\n    mean by close: ${by(2)}`);
  rows.sort((a, b) => b.v - a.v);
  const line = (r: (typeof rows)[number]): string => `      ${x2(r.v / mid)}  ${r.c.join(' > ').padEnd(28)} crowd ${pad(r.d.crowd.toFixed(0), 5)}  single ${pad(r.d.single.toFixed(0), 5)}  ${r.c.map((m) => MOVES[m].seal).join('')}${findArt(r.c) ? `  ${findArt(r.c)!.name}` : ''}`;
  console.log(`    strongest 20\n${rows.slice(0, 20).map(line).join('\n')}\n    weakest 20\n${rows.slice(-20).map(line).join('\n')}`);
}
