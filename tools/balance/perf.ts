import { TAU } from '../../src/core/math.ts';
import { HEROES } from '../../src/data/heroes.ts';
import { MOVE_IDS, type MoveId } from '../../src/data/movements.ts';
import { STAGES } from '../../src/data/stages.ts';
import { zeroStats } from '../../src/data/stats.ts';
import { World } from '../../src/sim/world.ts';

const FOES = 500;
const STEPS = 1800;

/** Five full techniques at rank 5. The first build is a fair one, the second makes as many bodies as it can. */
const BUILDS: Readonly<Record<string, readonly (readonly MoveId[])[]>> = {
  'full build': [['slash', 'wind', 'blood'], ['dragon', 'flame', 'quake'], ['orbit', 'taichi', 'bell'], ['rain', 'thunder', 'lotus'], ['frost', 'guqin', 'mirror']],
  'most bodies': [['dipper', 'plum', 'palms'], ['mirror', 'palms', 'rain'], ['plum', 'plum', 'lotus'], ['dart', 'palms', 'plum'], ['serpent', 'bamboo', 'dragon']],
};

export interface Speed { readonly mean: number; readonly p99: number; readonly foes: number; readonly bodies: number }

export function stepSpeed(chains: readonly (readonly MoveId[])[], steps = STEPS): Speed {
  const w = new World({ seed: 3, hero: HEROES[0]!, stage: STAGES[2]!, trial: 6, known: MOVE_IDS, stats: { ...zeroStats(), slot: 2, area: 40, cdr: 20 } });
  chains.forEach((c, i) => {
    w.loadout.slots[i] = [...c];
    for (const m of c) w.loadout.ranks.set(m, 5);
  });
  w.refresh();
  w.director.step = () => undefined;
  w.hero.safe = Infinity;
  const times: number[] = [];
  let bodies = 0;
  for (let i = 0; i < steps; i++) {
    while (w.foes.length < FOES) {
      const a = w.rng.range(0, TAU), d = w.rng.range(1.5, 11);
      const e = w.director.spawn(i % 3 ? 'jiangshi' : 'cultist', w.hero.x + Math.cos(a) * d * 0.7, w.hero.y + Math.sin(a) * d);
      if (!e) break;
      e.hp = e.max = 900;
    }
    w.mx = Math.cos(w.t);
    w.my = Math.sin(w.t);
    const t0 = performance.now();
    w.step(1 / 60);
    // The first steps run before the engine has compiled the hot loops.
    if (i > steps * 0.2) times.push(performance.now() - t0);
    bodies = Math.max(bodies, w.bodies.length);
  }
  times.sort((a, b) => a - b);
  return { mean: times.reduce((a, b) => a + b, 0) / times.length, p99: times[Math.floor(times.length * 0.99)]!, foes: w.foes.length, bodies };
}

export function perfReport(): void {
  console.log(`\nSPEED with ${FOES} foes on the field. The limit is 1.2 ms a step.`);
  for (const [name, chains] of Object.entries(BUILDS)) {
    const s = stepSpeed(chains);
    console.log(`    ${name.padEnd(12)} mean ${s.mean.toFixed(3)} ms  99% ${s.p99.toFixed(3)} ms  most bodies ${s.bodies}${s.mean > 1.2 ? '  <-- too slow' : ''}`);
  }
}
