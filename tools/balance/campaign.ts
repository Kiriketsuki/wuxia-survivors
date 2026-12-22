import { Rng } from '../../src/core/rng.ts';
import { MOVES, MOVE_IDS, PAGE_COST } from '../../src/data/movements.ts';
import { STAGES } from '../../src/data/stages.ts';
import { POINT_COUNT } from '../../src/data/vessels.ts';
import { affordable, applyRun, learnMove, openHeroes, openPoint, pointCost, rewardOf, statsOf } from '../../src/meta/progress.ts';
import { freshSave, type Save } from '../../src/meta/save.ts';
import { play, type BotRun } from './bot.ts';

/** A coarse step keeps whole games cheap. Damage does not depend on the step, because hits carry their rest over. */
const DT = 1 / 20;

export interface CampaignOptions {
  readonly seed: number;
  readonly skill?: number;
  readonly draw?: BotRun['draw'];
  readonly maxRuns?: number;
}
export interface RunLine {
  readonly n: number; readonly stage: string; readonly trial: number; readonly win: boolean; readonly time: number; readonly level: number;
  readonly qi: number; readonly pages: number; readonly open: number; readonly moves: number;
}
export interface CampaignResult {
  readonly lines: readonly RunLine[];
  readonly firstPoint: number | null;
  readonly allPoints: number | null;
  readonly allMoves: number | null;
  /** The run that opened each stage. */
  readonly stageAt: Readonly<Record<string, number>>;
  readonly topTrial: number;
}

/** Spends all qi on the cheapest points and all pages on the cheapest movements. */
function spend(s: Save, rng: Rng): Save {
  let out = s;
  for (;;) {
    const open = affordable(out);
    if (!open.length) break;
    const low = Math.min(...open.map(({ v, p }) => pointCost(out, v, p)));
    const pick = rng.pick(open.filter(({ v, p }) => pointCost(out, v, p) === low));
    const next = openPoint(out, pick.v, pick.p);
    if (!next) break;
    out = next;
  }
  for (;;) {
    const left = MOVE_IDS.filter((id) => !out.moves.includes(id));
    if (!left.length) break;
    const low = Math.min(...left.map((id) => PAGE_COST[MOVES[id].tier]!));
    const next = learnMove(out, rng.pick(left.filter((id) => PAGE_COST[MOVES[id].tier] === low)));
    if (!next) break;
    out = next;
  }
  return out;
}

/** Plays the newest stage. When all stages are won, it climbs the trial steps of the last one. */
function nextFight(s: Save): { stage: string; trial: number } {
  const open = STAGES.filter((x) => x.id in s.trials);
  const last = open[open.length - 1]!;
  return { stage: last.id, trial: s.trials[last.id] ?? 0 };
}

/** One whole game by the bot: play, earn, spend, move on. */
export function campaign(o: CampaignOptions): CampaignResult {
  const rng = new Rng(o.seed);
  const lines: RunLine[] = [], stageAt: Record<string, number> = { bamboo: 0 };
  let s = freshSave();
  let firstPoint: number | null = null, allPoints: number | null = null, allMoves: number | null = null;
  let fails = 0;
  for (let n = 1; n <= (o.maxRuns ?? 90); n++) {
    let fight = nextFight(s);
    // After three losses in a row a player steps back once, to earn with a sure win.
    if (fails >= 3 && fight.trial > 0) fight = { stage: fight.stage, trial: fight.trial - 1 };
    const hero = rng.pick(openHeroes(s));
    const r = play({ seed: o.seed * 1000 + n, hero: hero.id, ...fight, known: s.moves, meta: statsOf(s, hero), skill: o.skill ?? 0.75, draw: o.draw, dt: DT });
    fails = r.win || fails >= 3 ? 0 : fails + 1;
    const run = { ...r, ...fight };
    const w = rewardOf(s, run);
    s = spend(applyRun(s, run, w), rng);
    if (w.newStage) stageAt[w.newStage] = n;
    if (firstPoint === null && s.open.length) firstPoint = n;
    if (allPoints === null && s.open.length >= POINT_COUNT) allPoints = n;
    if (allMoves === null && s.moves.length === MOVE_IDS.length) allMoves = n;
    lines.push({ n, ...fight, win: r.win, time: r.time, level: r.level, qi: w.qi, pages: w.pages, open: s.open.length, moves: s.moves.length });
    if (allPoints !== null && allMoves !== null) break;
  }
  return { lines, firstPoint, allPoints, allMoves, stageAt, topTrial: Math.max(...Object.values(s.trials)) };
}
