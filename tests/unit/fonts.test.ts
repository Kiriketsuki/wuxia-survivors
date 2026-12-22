import { readdirSync, readFileSync } from 'node:fs';
import { expect, it } from 'vitest';

/** The brush font itself has no shape for these two. The system font shows them. */
const KNOWN_GAPS = new Set(['臑', '髎']);

it('the brush font holds every Chinese character that the game shows', () => {
  const root = new URL('../../', import.meta.url);
  const have = new Set(readFileSync(new URL('tools/art/fonts/brush-chars.txt', root), 'utf8'));
  const missing = new Set<string>();
  for (const f of readdirSync(new URL('src/', root), { recursive: true, encoding: 'utf8' })) {
    if (!/\.(ts|tsx|json|css)$/.test(f)) continue;
    for (const c of readFileSync(new URL(`src/${f.replaceAll('\\', '/')}`, root), 'utf8').match(/[\u3400-\u9fff]/g) ?? []) if (!have.has(c) && !KNOWN_GAPS.has(c)) missing.add(c);
  }
  expect([...missing], 'run python tools/art/fonts.py').toEqual([]);
});
