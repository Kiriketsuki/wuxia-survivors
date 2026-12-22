/** Measures how each opening strikes along a painted path. Usage: node tools/balance/paths.ts [layers] */
import { heroOf } from '../../src/data/heroes.ts';
import { MOVE_IDS, STARTERS, type MoveId } from '../../src/data/movements.ts';
import { stageOf } from '../../src/data/stages.ts';
import { zeroStats } from '../../src/data/stats.ts';
import { makePath, straight, type Path } from '../../src/sim/path.ts';
import { World } from '../../src/sim/world.ts';

const DT = 1 / 60;

export interface Trial { hit: number; perFoe: number; peak: number; time: number }

/** A block of foes that never move. `path` null uses the plain cast. */
export function trial(ids: readonly MoveId[], path: Path | null, layers = 1): Trial {
  const w = new World({ seed: 5, hero: heroOf('shen'), stage: stageOf('bamboo'), trial: 0, known: STARTERS, stats: { ...zeroStats(), chain: 1, qiMax: 200 } });
  w.director.step = () => undefined;
  w.loadout.ready = [];
  w.loadout.step = () => undefined;
  w.hero.safe = Infinity;
  const foes = [];
  for (let x = 0; x < 15; x += 1.1) for (let y = -3; y <= 3; y += 1) foes.push(w.director.spawn('bandit', x + 0.6, y)!);
  for (const e of foes) Object.assign(e, { hp: 1e9, max: 1e9, speed: 0, armor: 0, dmg: 0 });
  w.step(DT);
  w.hero.qi = w.hero.qiMax;
  w.drawn(ids, 0.6, { layers, path });
  let peak = 0, last = 0, dealt = 0;
  while (w.t < 9) {
    for (const e of foes) e.kx = e.ky = 0;
    w.step(DT);
    w.hero.x = w.hero.y = 0;
    peak = Math.max(peak, w.bodies.length);
    if (w.dealt > dealt) {
      dealt = w.dealt;
      last = w.t;
    }
  }
  const lost = foes.map((e) => 1e9 - e.hp).filter((d) => d > 0.5);
  return { hit: lost.length, perFoe: lost.reduce((a, b) => a + b, 0) / Math.max(1, lost.length), peak, time: last };
}

if (process.argv[1]?.endsWith('paths.ts')) {
  const layers = Number(process.argv[2] ?? 1);
  const line = straight(0, 0, 0, 13);
  const bend = makePath(Array.from({ length: 40 }, (_, i) => [i * 0.33, Math.sin(i / 5) * 2] as const));
  console.log('opening'.padEnd(10), 'plain: foes each | line: foes each peak time | curve: foes each');
  for (const id of MOVE_IDS) {
    const a = trial([id], null, layers), b = trial([id], line, layers), c = trial([id], bend, layers);
    console.log(id.padEnd(10), String(a.hit).padStart(6), a.perFoe.toFixed(0).padStart(6), '|', String(b.hit).padStart(6), b.perFoe.toFixed(0).padStart(6), String(b.peak).padStart(5), b.time.toFixed(1).padStart(5), '|', String(c.hit).padStart(6), c.perFoe.toFixed(0).padStart(6));
  }
}
