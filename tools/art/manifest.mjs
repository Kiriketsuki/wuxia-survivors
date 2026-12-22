// Joins the JSON of all effect sheets into one file, so the game needs one request.
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const dir = fileURLToPath(new URL('../../public/fx/', import.meta.url));
const list = readdirSync(dir)
  .filter((f) => f.endsWith('.json') && f !== 'manifest.json')
  .sort()
  .map((f) => JSON.parse(readFileSync(dir + f, 'utf8')));
writeFileSync(dir + 'manifest.json', JSON.stringify(list) + '\n');
const mb = (list.reduce((s, x) => s + x.cols * x.w * x.rows * x.h * 2 * 1.31, 0) / 1048576).toFixed(0);
const big = list.filter((x) => Math.max(x.cols * x.w, x.rows * x.h * (x.cover ? 2 : 1)) > 4096).map((x) => x.id);
console.log(`${list.length} sheets, ${mb} MB of texture memory at full detail${big.length ? `, too large for some phones: ${big.join(', ')}` : ''}`);
