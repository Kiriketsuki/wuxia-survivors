import { Rng } from '../../src/core/rng.ts';
import { heroOf } from '../../src/data/heroes.ts';
import { MOVES, MOVE_IDS, STARTERS, type MoveId } from '../../src/data/movements.ts';
import { affordable, openPoint, pointCost, statsOf } from '../../src/meta/progress.ts';
import { freshSave, type Save } from '../../src/meta/save.ts';
import type { BotResult, BotRun } from './bot.ts';
import type { CampaignOptions, CampaignResult } from './campaign.ts';
import { mean, median, quantile } from './dps.ts';
import type { Pool } from './pool.ts';
import type { Job } from './worker.ts';

/** A save with n points, opened in cheapest order with random ties, so no single path decides the result. */
export function saveWith(points: number, moves: number, seed: number): Save {
  const rng = new Rng(seed);
  let s: Save = { ...freshSave(), qi: 1e9 };
  while (s.open.length < points) {
    const list = affordable(s);
    if (!list.length) break;
    const low = Math.min(...list.map(({ v, p }) => pointCost(s, v, p)));
    const { v, p } = rng.pick(list.filter((x) => pointCost(s, x.v, x.p) === low));
    s = openPoint(s, v, p)!;
  }
  const extra = rng.shuffle(MOVE_IDS.filter((m) => MOVES[m].tier > 0)).sort((a, b) => MOVES[a].tier - MOVES[b].tier);
  const known: MoveId[] = [...STARTERS, ...extra].slice(0, moves);
  return { ...s, moves: known };
}

export interface Setup {
  readonly name: string; readonly stage: string; readonly trial?: number; readonly points: number; readonly moves: number;
  readonly skill?: number; readonly draw?: BotRun['draw']; readonly gather?: boolean; readonly hero?: string; readonly want?: string;
}

export const LADDER: readonly Setup[] = [
  { name: 'stage 1, new player', stage: 'bamboo', points: 0, moves: 8, want: '30 to 45%' },
  { name: 'stage 1, plain runes', stage: 'bamboo', points: 0, moves: 8, gather: false },
  { name: 'stage 1, never draws', stage: 'bamboo', points: 0, moves: 8, draw: 'never', want: 'clearly less' },
  { name: 'stage 1, draws well', stage: 'bamboo', points: 0, moves: 8, draw: 'well', want: 'clearly more, runes 20 to 35%' },
  { name: 'stage 1, 20 points', stage: 'bamboo', points: 20, moves: 12, want: '75%' },
  { name: 'stage 2, 25 points', stage: 'snow', points: 25, moves: 14, want: '40%' },
  { name: 'stage 2, never draws', stage: 'snow', points: 25, moves: 14, draw: 'never' },
  { name: 'stage 2, draws well', stage: 'snow', points: 25, moves: 14, draw: 'well' },
  { name: 'stage 3, 50 points', stage: 'ruins', points: 50, moves: 22, want: '40%' },
  { name: 'stage 3, never draws', stage: 'ruins', points: 50, moves: 22, draw: 'never' },
  { name: 'stage 3, draws well', stage: 'ruins', points: 50, moves: 22, draw: 'well' },
  ...[1, 3, 5, 6, 7].map((trial): Setup => ({ name: `trial ${trial}, full build`, stage: 'ruins', trial, points: 100, moves: 30, want: trial === 6 ? 'the edge' : undefined })),
];

export function jobsFor(c: Setup, n: number): BotRun[] {
  return Array.from({ length: n }, (_, i): BotRun => {
    const s = saveWith(c.points, c.moves, i + 1);
    const hero = c.hero ?? 'shen';
    return { seed: 101 + i * 37, hero, stage: c.stage, trial: c.trial ?? 0, known: s.moves, meta: statsOf(s, heroOf(hero)), skill: c.skill ?? 0.75, draw: c.draw, gather: c.gather };
  });
}

const gaps = (r: BotResult): number[] => r.levelAt.slice(1).map((t, i) => t - r.levelAt[i]!);

function line(c: Setup, rs: readonly BotResult[]): string {
  const wins = rs.filter((r) => r.win), lost = rs.filter((r) => !r.win);
  const boss = wins.flatMap((r) => (r.bossTime === null ? [] : [r.bossTime]));
  const late = lost.filter((r) => r.time > 240).length;
  const all = rs.flatMap(gaps);
  const at = (v: readonly number[], q: number): string => (v.length ? quantile(v, q).toFixed(0) : '-');
  return [
    `    ${c.name.padEnd(22)} won ${String(Math.round((100 * wins.length) / rs.length)).padStart(3)}%${c.want ? ` (want ${c.want})` : ''}`,
    `        level ${median(rs.map((r) => r.level)).toFixed(0)} (won ${wins.length ? median(wins.map((r) => r.level)).toFixed(0) : '-'})  deaths at ${at(lost.map((r) => r.time), 0.1)}/${at(lost.map((r) => r.time), 0.5)}/${at(lost.map((r) => r.time), 0.9)} s, ${lost.length ? Math.round((100 * late) / lost.length) : 0}% after minute 4  boss ${at(boss, 0.1)}/${at(boss, 0.5)}/${at(boss, 0.9)} s`,
    `        level gap mean ${mean(all).toFixed(1)} s, 5% ${at(all, 0.05)}, shortest ${Math.min(...all).toFixed(1)}  runes ${(100 * mean(rs.map((r) => r.runeShare))).toFixed(0)}% of damage, ${mean(rs.map((r) => r.runes)).toFixed(0)} casts  kills ${median(rs.map((r) => r.kills))}  pages ${mean(rs.map((r) => r.pages)).toFixed(1)}  peak ${median(rs.map((r) => r.foesPeak))}  ${mean(rs.map((r) => r.msPerStep)).toFixed(3)} ms a step`,
  ].join('\n');
}

export async function ladderReport(pool: Pool, n: number, list: readonly Setup[] = LADDER): Promise<void> {
  printLadder(await pool.play(list.flatMap((c) => jobsFor(c, n))), n, list);
}

/** Runs and campaigns share one queue. A whole game is one long job, so it starts first and the short runs fill the other threads. */
export async function gameReport(pool: Pool, n: number, games: number): Promise<void> {
  const long = campaignJobs(games).map((options): Job => ({ kind: 'campaign', options }));
  const short = LADDER.flatMap((c) => jobsFor(c, n)).map((run): Job => ({ kind: 'play', run }));
  const done = await pool.run([...long, ...short]);
  printLadder(done.slice(games) as BotResult[], n, LADDER);
  printCampaigns(done.slice(0, games) as CampaignResult[]);
}

function printLadder(flat: readonly BotResult[], n: number, list: readonly Setup[]): void {
  console.log(`\nRUNS by a bot at skill 0.75, ${n} for each line, so a win rate can be off by ${Math.round(100 / Math.sqrt(n))} points. Three numbers with slashes are the 10%, 50% and 90% marks.`);
  list.forEach((c, i) => console.log(line(c, flat.slice(i * n, (i + 1) * n))));
}

const campaignJobs = (n: number): CampaignOptions[] => Array.from({ length: n }, (_, i) => ({ seed: i + 1 }));

export async function campaignReport(pool: Pool, n: number): Promise<void> {
  printCampaigns(await pool.campaigns(campaignJobs(n)));
}

function printCampaigns(list: readonly CampaignResult[]): void {
  const show = (v: readonly (number | null)[]): string => v.map((x) => x ?? '>90').join(' ');
  console.log(`\nCAMPAIGNS, ${list.length} whole games. Each number is the run when it happened.`);
  console.log(`    first point: ${show(list.map((c) => c.firstPoint))}\n    stage 2: ${show(list.map((c) => c.stageAt['snow'] ?? null))}\n    stage 3: ${show(list.map((c) => c.stageAt['ruins'] ?? null))}`);
  console.log(`    all 30 movements: ${show(list.map((c) => c.allMoves))}\n    all 100 points: ${show(list.map((c) => c.allPoints))}\n    highest trial step open: ${show(list.map((c) => c.topTrial))}`);
  console.log('    game 1, run by run');
  for (const l of list[0]!.lines) if (l.n <= 5 || l.n % 5 === 0) console.log(`      ${String(l.n).padStart(3)}  ${l.stage.padEnd(6)} ${l.trial}  ${l.win ? 'won ' : 'lost'} at ${l.time} s, level ${l.level}, +${l.qi} qi, +${l.pages} pages. ${l.open} points, ${l.moves} movements`);
}
