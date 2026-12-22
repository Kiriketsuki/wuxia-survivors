import { describe, expect, it } from 'vitest';
import { MOVE_IDS, STARTERS } from '../../src/data/movements.ts';
import { exportSave, freshSave, importSave, packKey, parseSave, unpackKey, type Save } from '../../src/meta/save.ts';

const rich = (): Save => ({
  ...freshSave(), qi: 1234, pages: 17, open: ['LU1', 'LU5'], moves: [...STARTERS, 'dragon'], hero: 'bailu', stage: 'snow', trials: { bamboo: 3, snow: 0 }, trial: 2,
  found: ['012', 'a'], arts: ['frost>guqin>mirror'], runs: 9, wins: 4, kills: 40123, best: 912.5, runesDrawn: 77, seen: ['move'],
  settings: { ...freshSave().settings, sfx: 0.3, leftHand: true, quality: 'low' },
});

describe('save', () => {
  it('survives a round trip through JSON and through the export code', () => {
    const s = rich();
    expect(parseSave(JSON.parse(JSON.stringify(s)))).toEqual(s);
    expect(importSave(exportSave(s))).toEqual(s);
    expect(importSave(`  ${exportSave(s)}\n`)).toEqual(s);
  });

  it.each([null, undefined, 5, 'x', [], true, {}])('falls back to a fresh save for %j', (x) => expect(parseSave(x)).toEqual(freshSave()));

  it('repairs broken fields one by one', () => {
    const s = parseSave({
      v: 1, qi: -5, pages: 'many', open: ['LU1', 'LU1', 7, null], moves: ['dragon', 'nonsense', 3], hero: 9, stage: 'moon', trials: { bamboo: 2.9, snow: 'x' },
      trial: NaN, found: 'abc', kills: Infinity, best: null, settings: { sfx: 9, music: -1, leftHand: 'yes', quality: 'ultra' },
    });
    expect(s).toMatchObject({ qi: 0, pages: 0, open: ['LU1'], hero: 'shen', stage: 'bamboo', trials: { bamboo: 2, snow: 0 }, trial: 0, found: [], kills: 0, best: 0 });
    expect(s.moves).toEqual([...STARTERS, 'dragon']);
    expect(s.settings).toEqual({ ...freshSave().settings, sfx: 1 });
  });

  it('keeps the good part of a cut-off save', () => expect(parseSave({ v: 1, qi: 50 })).toEqual({ ...freshSave(), qi: 50 }));

  it.each(['', 'WX1.', 'WX1.!!!', 'WX2.e30=', `WX1.${btoa('[]')}`, `WX1.${btoa('{"v":2}')}`, exportSave(freshSave()).slice(0, -9)])('refuses the code %j', (code) => {
    expect(importSave(code)).toBeNull();
  });

  it('packs and unpacks every movement and any chain', () => {
    expect(new Set(MOVE_IDS.map(packKey)).size).toBe(30);
    for (const a of MOVE_IDS) for (const b of MOVE_IDS) expect(unpackKey(packKey(`${a}>${b}>${a}`))).toEqual([a, b, a]);
    expect(packKey('dragon>wind>thunder')).toHaveLength(3);
    expect(unpackKey('')).toEqual([]);
    expect(unpackKey('Z?')).toEqual([]);
  });
});
