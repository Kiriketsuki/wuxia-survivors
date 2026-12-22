// Balance report. Usage: npm run balance [-- part ...]
// Parts: openings, ranks, flows, chains, runs, campaign, perf. With no part it prints everything except ranks and perf.
import { chainReport, flowReport, openingReport } from './chains.ts';
import { perfReport } from './perf.ts';
import { Pool } from './pool.ts';
import { campaignReport, gameReport, ladderReport } from './runs.ts';

const PARTS = ['openings', 'ranks', 'flows', 'chains', 'runs', 'campaign', 'perf'];
const EXTRA = ['ranks', 'perf'];
const asked = process.argv.slice(2);
const wrong = asked.filter((a) => !PARTS.includes(a));
if (wrong.length) {
  console.error(`Unknown part: ${wrong.join(', ')}. Use one of: ${PARTS.join(', ')}.`);
  process.exit(1);
}
const on = (part) => (asked.length ? asked.includes(part) : !EXTRA.includes(part));

// Speed is measured before the threads start, or they would slow it down.
if (on('perf')) perfReport();

const t0 = performance.now();
const clock = () => console.log(`  [${((performance.now() - t0) / 1000).toFixed(1)} s]`);
const pool = new Pool();
try {
  if (on('openings') || on('flows') || on('chains')) {
    const alone = await openingReport(pool);
    clock();
    if (on('flows') || on('chains')) {
      const pairs = await flowReport(pool, alone);
      clock();
      if (on('chains')) await chainReport(pool, pairs, 10);
    }
    clock();
  }
  if (on('ranks')) await openingReport(pool, 5);
  // One part alone gets a larger sample.
  if (on('runs') && on('campaign')) await gameReport(pool, 20, 6);
  else if (on('runs')) await ladderReport(pool, 60);
  else if (on('campaign')) await campaignReport(pool, 10);
  clock();
} finally {
  await pool.close();
}
