import { expect, it } from 'vitest';
import * as SHADERS from '../../src/render/shaders.ts';

/** Many phones run mediump in 16 bits. There the hash passes the largest number and paints NaN over the picture. */
it('every shader with noise runs in high precision', () => {
  const noisy = Object.entries(SHADERS).filter(([, code]) => typeof code === 'string' && code.includes('456.21'));
  expect(noisy.length).toBeGreaterThan(2);
  for (const [name, code] of noisy) expect(code, name).toMatch(/^precision highp float;/);
});
