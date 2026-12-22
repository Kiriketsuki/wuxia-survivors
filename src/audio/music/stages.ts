/** The three stages. Each one is calm at heat 0 and gains drums and voices as the fight grows. */
import type { InstId } from '../instruments.ts';
import { audible, beat, enter, line, midi } from './score.ts';
import type { Bar, Note, Score } from './score.ts';

type Phrase = readonly [string, string, string, string];

/** Notes of the bar played in a fixed order, with a few left out. The order holds for the whole phrase. */
const arpeggio = (i: InstId, b: Bar, notes: readonly number[], step: number, g: number, keep: number): Note[] => {
  const order = Array.from({ length: 8 }, () => b.phrase.int(notes.length));
  const drop = Array.from({ length: 8 }, () => b.phrase.next() > keep);
  return Array.from({ length: Math.round(4 / step) }, (_, k) => k)
    .filter((k) => k % 8 === 0 || !drop[k % 8])
    .map((k) => ({ at: k * step, i, m: notes[order[k % 8]!]!, g: g * (k % 4 === 0 ? 1 : 0.7), d: step * 2.5 }));
};

const names = (s: string): number[] => s.split(' ').map(midi);

const BAMBOO: readonly Phrase[] = [
  ['D5:1.5 F5:.5 G5:1 A5:1', 'C6:1 A5:.5 G5:.5 A5:2', 'G5:1 F5:.5 D5:.5 F5:1 G5:1', 'D5:3 -:1'],
  ['A5:1.5 C6:.5 D6:2', 'C6:.5 A5:.5 G5:1 A5:2', 'F5:1 G5:.5 A5:.5 G5:1 F5:1', 'D5:1 C5:.5 D5:2 -:.5'],
  ['F5:2 G5:.5 F5:.5 D5:1', 'C5:1 D5:1 F5:2', 'G5:1.5 A5:.5 G5:1 F5:1', 'A5:3 -:1'],
  ['-:1 A5:.5 G5:.5 F5:1 D5:1', 'F5:.5 G5:.5 A5:3', '-:1 C6:.5 A5:.5 G5:1 F5:1', 'G5:1 D5:2.5 -:.5'],
  ['D6:1 C6:.5 A5:.5 C6:1 A5:1', 'G5:1 A5:3', 'F5:.5 G5:.5 F5:.5 D5:.5 C5:1 D5:1', 'D5:3 -:1'],
];
const BAMBOO_CHORDS = [names('D4 F4 A4 C5 D5'), names('F4 G4 A4 C5 F5'), names('G4 A4 C5 D5 G5'), names('D4 G4 A4 C5 D5')];
const BAMBOO_BASS = ['D2', 'F2', 'G2', 'A2'].map(midi);

const bamboo: Score = {
  bpm: 88, beats: 4, level: 1.1, loose: 0.008,
  needs: ['qinLow', 'pipa', 'dizi', 'muyu', 'rim'],
  beds: [{ i: 'drone', m: 38, g: (h) => 0.07 + 0.05 * h }, { i: 'air', g: (h) => 0.07 * (1 - 0.6 * h) }],
  bar(b) {
    const k = b.n % 4;
    const h = b.heat;
    const slot = Math.floor(b.n / 4);
    const bass = BAMBOO_BASS[k]!;
    const drums = enter(h, 0.3, 0.5), war = enter(h, 0.55, 0.75), full = enter(h, 0.75, 0.95);
    const song = BAMBOO[b.phrase.int(BAMBOO.length)]!;
    // The flute rests every third phrase, and the first one, so its return is welcome.
    const lead = slot % 3 === 0 ? [] : line('dizi', song[k]!, 0.38 + 0.1 * h);
    const under = slot % 3 === 2 && k % 2 === 0 ? line('xiao', k ? 'G4:4' : 'A4:4', 0.2) : [];
    const last = k === 3;
    return audible([
      { at: 0, i: 'qinLow', m: bass, g: 0.5 }, { at: 1.5, i: 'qinLow', m: bass + 12, g: 0.26 }, { at: 3, i: 'qinLow', m: bass + 7, g: 0.24 * (0.4 + h) },
      ...arpeggio('pipa', b, BAMBOO_CHORDS[k]!, 0.5, 0.24 + 0.06 * h, 0.55 + 0.4 * h),
      ...lead, ...under,
      ...beat('muyu', last ? 'x..o..x...x.x.o.' : 'x..o..x...o.x...', 0.3),
      ...beat('rim', '..o...x...o...x.', 0.22 * enter(h, 0.08, 0.3)),
      ...beat('tanggu', last ? 'X..x..x.X.x.xxxx' : 'X..x..x.X...x.o.', 0.42 * drums),
      ...beat('sha', 'o.x.o.x.o.x.o.xo', 0.24 * drums),
      ...beat('taiko', last ? 'X.....x...X.x.x.' : 'X.....x...X.....', 0.6 * war),
      ...beat('luo', k === 0 && slot % 2 === 0 ? 'x...............' : '', 0.3 * war),
      ...(full ? arpeggio('pipa', b, BAMBOO_CHORDS[k]!.map((m) => m + 12), 0.25, 0.13 * full, 0.8) : []),
    ]);
  },
};

const SNOW: readonly Phrase[] = [
  ['A4:3 C5:1', 'D5:1 C5:1 A4:2', 'G4:2 A4:2', 'E4:3 -:1'],
  ['-:2 E5:2', 'D5:1.5 C5:.5 A4:2', '-:2 G4:1 A4:1', 'A4:3 -:1'],
  ['C5:2 D5:2', 'E5:3 -:1', 'D5:1 C5:1 G4:2', 'A4:3 -:1'],
];
const SNOW_BELLS = names('A4 E5 D5 G4 C5');
const SNOW_DROPS = names('A5 C6 D6 E6 G5 A6');
const SNOW_BASS = ['A2', 'G2', 'D2', 'E2'].map(midi);

const snow: Score = {
  bpm: 66, beats: 4, level: 1.3, loose: 0.018,
  needs: ['bell', 'harm', 'xiao', 'qinLow'],
  beds: [{ i: 'drone', m: 57, g: () => 0.05 }, { i: 'drone', m: 69, g: (h) => 0.022 + 0.012 * h }, { i: 'air', g: (h) => 0.15 - 0.06 * h }],
  bar(b) {
    const k = b.n % 4;
    const h = b.heat;
    const slot = Math.floor(b.n / 4);
    const pulse = enter(h, 0.22, 0.45), war = enter(h, 0.5, 0.7), full = enter(h, 0.72, 0.95);
    const drops = Array.from({ length: 2 + b.rnd.int(2) }, () => ({ at: b.rnd.int(8) * 0.5, i: 'harm' as const, m: b.rnd.pick(SNOW_DROPS), g: b.rnd.range(0.1, 0.2) }));
    const song = SNOW[b.phrase.int(SNOW.length)]!;
    return audible([
      ...(k % 2 === 0 ? [{ at: 0, i: 'bell' as const, m: SNOW_BELLS[b.phrase.int(3)]! - (k ? 5 : 12), g: 0.5 }] : []),
      ...(b.rnd.chance(0.5) ? [{ at: 2.5, i: 'bell' as const, m: b.rnd.pick(SNOW_BELLS), g: 0.17 }] : []),
      ...drops,
      { at: 0, i: 'qinLow', m: SNOW_BASS[k]!, g: 0.34 + 0.12 * h },
      ...(slot % 2 === 1 ? line('xiao', song[k]!, 0.38) : []),
      ...beat('taiko', k === 3 ? 'X..x......x.x...' : 'X..x............', 0.55 * pulse),
      ...beat('rim', 'o..o..x.o..o..x.', 0.24 * pulse),
      ...beat('sha', 'x.o.x.o.x.o.x.oo', 0.24 * war),
      ...beat('tanggu', k === 3 ? '....X..x..x.xxxx' : '....X..x..x.X...', 0.42 * war),
      ...arpeggio('pipa', b, names('A4 C5 E5 G5 A5'), 0.5, 0.26 * war, 0.8),
      ...(full ? arpeggio('pipa', b, names('A5 C6 D6 E6'), 0.25, 0.12 * full, 0.75) : []),
      ...beat('luo', k === 0 ? 'x...............' : '', 0.28 * full),
      ...(full && slot % 2 === 0 ? line('erhu', song[k]!, 0.2 * full) : []),
    ]);
  },
};

/** D with a flattened second. E flat leans on D all the time and gives no rest. */
const RUINS: readonly Phrase[] = [
  ['D4:2 /Eb4:2', 'D4:1 C4:1 A3:2', 'C4:1 D4:1 /Eb4:1 D4:1', 'D4:3 -:1'],
  ['-:1 A4:1.5 G4:.5 Eb4:1', 'D4:3 -:1', '-:1 G4:1 /Eb4:2', 'D4:1 C4:.5 D4:2 -:.5'],
  ['G4:1 A4:2 G4:1', '/Eb4:3 D4:1', 'C4:1.5 D4:.5 A3:2', '-:4'],
];
const RUINS_BASS = ['D2', 'D2', 'Eb2', 'C2'].map(midi);

const ruins: Score = {
  bpm: 72, beats: 4, level: 1.05, loose: 0.012,
  needs: ['qinLow', 'taiko', 'erhu', 'gong'],
  beds: [{ i: 'drone', m: 38, g: () => 0.2 }, { i: 'drone', m: 39.06, g: (h) => 0.05 + 0.03 * h }, { i: 'air', m: 0, g: () => 0.05 }],
  bar(b) {
    const k = b.n % 4;
    const h = b.heat;
    const slot = Math.floor(b.n / 4);
    const pulse = enter(h, 0.15, 0.4), war = enter(h, 0.45, 0.65), full = enter(h, 0.7, 0.95);
    const song = RUINS[b.phrase.int(RUINS.length)]!;
    const who: InstId = slot % 4 === 1 ? 'erhu' : 'xiao';
    const bass = RUINS_BASS[k]!;
    return audible([
      { at: 0, i: 'qinLow', m: bass, g: 0.5 }, { at: 1.5, i: 'qinLow', m: bass, g: 0.24 }, { at: 2.5, i: 'qinLow', m: bass + (k === 2 ? 6 : 7), g: 0.28, slide: -1 },
      ...(slot % 2 === 1 ? line(who, song[k]!, who === 'erhu' ? 0.32 : 0.38, who === 'erhu' ? 12 : 0) : []),
      ...(k === 0 && slot % 2 === 0 ? [{ at: 0, i: 'gong' as const, m: 38, g: 0.42 }] : []),
      ...(b.rnd.chance(0.3) ? [{ at: b.rnd.int(6) * 0.5 + 0.5, i: 'bell' as const, m: b.rnd.pick(names('Eb4 A3 D4')), g: 0.13 }] : []),
      // Three, three and two. The bar limps.
      ...beat('taiko', 'X.....x.........', 0.46),
      ...beat('taiko', k === 3 ? '......o.....X.xx' : '......o.....X...', 0.5 * pulse),
      ...beat('muyu', 'o.....o.....o...', 0.26 * pulse),
      ...beat('tanggu', k % 2 ? 'X..x..x.X..x..xx' : 'X..x..x.x..x..x.', 0.4 * war),
      ...beat('sha', 'x.oox.oox.oox.oo', 0.2 * war),
      ...arpeggio('pipa', b, names('D4 Eb4 G4 A4 C5'), 0.25, 0.22 * war, 0.5),
      ...beat('luo', k === 2 ? 'x.........x.....' : '', 0.26 * full),
      ...beat('taiko', '..x...x..x..x.x.', 0.4 * full),
    ]);
  },
};

export const STAGES = { bamboo, snow, ruins } as const;
