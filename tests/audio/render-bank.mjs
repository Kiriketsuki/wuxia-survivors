// Renders every one-shot and instrument in Node and writes WAV files: node tests/audio/render-bank.mjs [out folder]
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { SR } from '../../src/audio/dsp.ts';
import { INSTRUMENTS, renderInstrument } from '../../src/audio/instruments.ts';
import { renderSfx } from '../../src/audio/render.ts';
import { RECIPES } from '../../src/audio/sfx/index.ts';
import { wav } from './wav.mjs';

const out = process.argv[2] ?? 'build/audio/bank';
mkdirSync(out, { recursive: true });
let total = 0, slowest = 0, samples = 0;
const run = (name, layer) => {
  const t0 = performance.now();
  for (;;) {
    const a = performance.now();
    if (layer.next().done) break;
    slowest = Math.max(slowest, performance.now() - a);
  }
  const ms = performance.now() - t0;
  total += ms;
  return ms;
};
const cost = [];
for (const [id, r] of Object.entries(RECIPES)) {
  for (let k = 0; k < (r.takes ?? 1); k++) {
    const ms = run(id, renderSfx(id, k, (o) => { samples += o.length; writeFileSync(join(out, `sfx_${id}_${k}.wav`), wav([o], SR)); }));
    cost.push([`${id}_${k}`, ms]);
  }
}
const sfxSamples = samples;
for (const id of Object.keys(INSTRUMENTS)) {
  cost.push([id, run(id, renderInstrument(id, (o) => { samples += o.length; writeFileSync(join(out, `inst_${id}.wav`), wav([o], SR)); }))]);
}
cost.sort((a, b) => b[1] - a[1]);
console.log(`render ${total.toFixed(0)} ms, longest step ${slowest.toFixed(2)} ms, effects ${(sfxSamples / SR).toFixed(1)} s, all ${(samples / SR).toFixed(1)} s, ${(samples * 4 / 1e6).toFixed(1)} MB`);
console.log('slowest:', cost.slice(0, 8).map(([n, ms]) => `${n} ${ms.toFixed(0)}`).join(', '));
