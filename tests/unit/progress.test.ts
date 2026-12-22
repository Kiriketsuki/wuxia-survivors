import { describe, expect, it } from 'vitest';
import { ARTS } from '../../src/data/arts.ts';
import { HEROES } from '../../src/data/heroes.ts';
import { MOVES, MOVE_IDS, PAGE_COST } from '../../src/data/movements.ts';
import { STAGES } from '../../src/data/stages.ts';
import { VESSELS } from '../../src/data/vessels.ts';
import { TRIAL_MAX, affordable, applyRun, learnMove, openHeroes, pointCost, rewardOf, type RunResult } from '../../src/meta/progress.ts';
import { freshSave, packKey, type Save } from '../../src/meta/save.ts';

const run = (o: Partial<RunResult> = {}): RunResult => ({
  win: false, time: 300, kills: 1500, level: 17, pages: 3, runes: 20, best: 400, found: new Set(['slash']), stage: 'bamboo', trial: 0, ...o,
});

describe('rewards', () => {
  it('pays for the first acupoint after the worst first run', () => {
    const s = freshSave();
    const after = applyRun(s, run(), rewardOf(s, run({ time: 3, kills: 0, level: 1, pages: 0, found: new Set() })));
    expect(affordable(after).length).toBeGreaterThan(0);
  });

  it('pays more for a win, a harder stage and a higher trial step', () => {
    const s = freshSave(), qi = (o: Partial<RunResult>): number => rewardOf(s, run(o)).qi;
    expect(qi({ win: true })).toBeGreaterThan(qi({}));
    expect(qi({ stage: 'snow' })).toBeGreaterThan(qi({}));
    expect(qi({ stage: 'ruins' })).toBeGreaterThan(qi({ stage: 'snow' }));
    expect(qi({ trial: 3 })).toBeGreaterThan(qi({ trial: 2 }));
    expect(rewardOf(s, run({ win: true })).pages).toBeGreaterThan(rewardOf(s, run()).pages);
  });

  it('pays for a new technique and a secret art once', () => {
    const key = ARTS[0]!.parts.join('>'), r = run({ found: new Set(['slash', key]) });
    const s = freshSave(), first = rewardOf(s, r), after = applyRun(s, r, first), second = rewardOf(after, r);
    expect(first.newFound).toEqual(['slash', key]);
    expect(first.newArts).toEqual([key]);
    expect(after.found).toEqual([packKey('slash'), packKey(key)]);
    expect(second.newFound).toEqual([]);
    expect(second.newArts).toEqual([]);
    expect(second.qi).toBeLessThan(first.qi);
  });

  it('opens the next stage and the next trial step after a win', () => {
    let s: Save = freshSave();
    const win = (stage: string, trial: number): void => {
      const r = run({ win: true, stage, trial });
      s = applyRun(s, r, rewardOf(s, r));
    };
    win('bamboo', 0);
    expect(s.trials).toEqual({ bamboo: 1, snow: 0 });
    win('bamboo', 0);
    expect(s.trials['bamboo']).toBe(1);
    for (let i = 0; i < 20; i++) win('bamboo', s.trials['bamboo']!);
    expect(s.trials['bamboo']).toBe(TRIAL_MAX);
    win('snow', 0);
    win('ruins', 0);
    expect(Object.keys(s.trials)).toEqual(STAGES.map((x) => x.id));
    expect(s.wins).toBe(s.runs);
  });

  it('changes nothing for a loss except the totals', () => {
    const s = freshSave(), r = run(), w = rewardOf(s, r), after = applyRun(s, r, w);
    expect(w.newStage).toBeNull();
    expect(w.newTrial).toBeNull();
    expect(after).toMatchObject({ qi: w.qi, pages: 3, runs: 1, wins: 0, kills: 1500, best: 400, runesDrawn: 20, trials: { bamboo: 0 } });
    expect(s).toEqual(freshSave());
  });
});

describe('costs', () => {
  it('makes each point dearer than the one before', () => {
    const v = VESSELS[0]!, p = v.points[0]!;
    const at = (n: number): number => pointCost({ ...freshSave(), open: Array.from({ length: n }, (_, i) => `x${i}`) }, v, p);
    for (let n = 1; n < 100; n++) expect(at(n)).toBeGreaterThan(at(n - 1));
    expect(pointCost(freshSave(), v, v.points[v.points.length - 1]!)).toBeGreaterThan(at(0));
  });

  it('sells a movement once for the price of its tier', () => {
    const s = { ...freshSave(), pages: 20 }, after = learnMove(s, 'dragon')!;
    expect(after.pages).toBe(20 - PAGE_COST[MOVES['dragon'].tier]!);
    expect(after.moves).toContain('dragon');
    expect(learnMove(after, 'dragon')).toBeNull();
    expect(learnMove({ ...s, pages: 3 }, 'rain')).toBeNull();
    expect(learnMove(s, 'slash')).toBeNull();
    expect(MOVE_IDS.reduce((n, id) => n + PAGE_COST[MOVES[id].tier]!, 0)).toBe(188);
  });

  it('brings in each hero at the number of points that the title screen names', () => {
    expect(openHeroes(freshSave()).map((h) => h.id)).toEqual(['shen']);
    const all = { ...freshSave(), open: VESSELS.flatMap((v) => v.points.map((p) => p.code)) };
    expect(openHeroes(all)).toHaveLength(HEROES.length);
  });
});
