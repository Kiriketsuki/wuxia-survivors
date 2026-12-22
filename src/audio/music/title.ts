/** A slow guqin piece on the open strings of the F gong tuning. A xiao answers on the second pass. */
import { audible, line, midi } from './score.ts';
import type { Bar, Note, Score } from './score.ts';

const SONG = [
  '~A4:1.5 G4:.5 ~A4:2', '/D5:1 C5:.5 A4:.5 ~G4:2', 'F4:1 G4:1 A4:.5 G4:.5 F4:1', '~D4:3 -:1',
  'A4:1.5 C5:.5 /D5:2', '/F5:1 D5:.5 C5:.5 ~A4:2', 'G4:1 A4:.5 C5:.5 A4:1 G4:1', '~A4:3 -:1',
  'C4:1 D4:1 ~F4:2', '/G4:1.5 F4:.5 ~D4:2', 'C4:1 D4:.5 C4:.5 ~A3:2', 'C4:1 ~D4:3',
  '~A4:1.5 G4:.5 A4:1 C5:1', '/D5:2 A4:1 G4:1', 'F4:1 G4:.5 F4:.5 D4:1 C4:1', '~D4:4',
];

/** Bass, fifth and upper note of each bar. The right hand rolls them under the song. */
const LOW = [
  'D2 A2 F3', 'G2 D3 G3', 'F2 C3 A3', 'D2 A2 D3', 'D2 A2 F3', 'F2 C3 A3', 'C2 G2 D3', 'A2 D3 A3',
  'F2 C3 F3', 'G2 D3 G3', 'A2 D3 G3', 'D2 A2 D3', 'D2 A2 F3', 'G2 D3 G3', 'F2 C3 F3', 'D2 A2 D3',
].map((s) => s.split(' ').map(midi));

/** The xiao does not double the song. It holds long tones in the gaps. */
const ANSWER: Readonly<Record<number, string>> = {
  1: '-:2 D5:2', 3: '-:1 A4:1 C5:.5 D5:1.5', 5: '-:2 C5:2', 7: '-:1 D5:1 C5:.5 A4:1.5',
  8: 'A4:4', 9: 'D5:3 C5:1', 10: 'A4:2 G4:2', 11: '-:1 F4:1 D4:2', 13: '-:2 F5:1 D5:1', 15: '-:1 A4:1 D5:2',
};

const HARMONICS = 'D5:.5 A5:.5 D6:1 A5:.5 G5:.5 D5:1';

const roll = (n: number, b: Bar): Note[] => {
  const [low, mid, top] = LOW[n]! as [number, number, number];
  const lazy = b.rnd.chance(0.3);
  return [
    { at: 0, i: 'qinLow', m: low, g: 0.6 },
    { at: lazy ? 2 : 1.5, i: 'qinLow', m: mid, g: 0.34 },
    ...(lazy ? [] : [{ at: 2.5, i: 'qin', m: top, g: 0.2 } as const]),
    ...(b.rnd.chance(0.35) ? [{ at: 3.5, i: 'qinLow', m: mid, g: 0.22 } as const] : []),
  ];
};

const intro = (n: number): Note[] => n === 0
  ? [{ at: 0, i: 'qinLow', m: midi('D2'), g: 0.6 }, { at: 0.05, i: 'qinLow', m: midi('A2'), g: 0.4 }, ...line('harm', '-:1 D5:.5 A5:.5 D6:2', 0.42)]
  : [{ at: 0, i: 'qinLow', m: midi('A2'), g: 0.45 }, ...line('harm', 'C6:.5 A5:.5 G5:1 D5:2', 0.4)];

export const title: Score = {
  bpm: 56, beats: 4, level: 1.5, loose: 0.014,
  needs: ['qinLow', 'qin', 'harm'],
  beds: [{ i: 'drone', m: 38, g: () => 0.075 }, { i: 'air', g: () => 0.035 }],
  bar(b) {
    if (b.n < 2) return intro(b.n);
    const n = (b.n - 2) % 16;
    const pass = Math.floor((b.n - 2) / 16);
    const song = line('qin', SONG[n]!, 0.62).map((e) => ({ ...e, g: e.g * b.rnd.range(0.86, 1.08) }));
    // A guqin note rings under the next one, so the song drops the lengths.
    const free = song.map(({ d, ...e }) => (d! >= 1.5 ? e : { ...e, d: d! + 1.2 }));
    const xiao = pass % 2 === 1 && ANSWER[n] ? line('xiao', ANSWER[n], 0.34) : [];
    const stars = n % 4 === 3 && (pass % 2 === 0 || n === 15) ? line('harm', `-:1 ${HARMONICS}`, 0.24).filter((e) => e.at < 4) : [];
    return audible([...roll(n, b), ...free, ...xiao, ...stars]);
  },
};
