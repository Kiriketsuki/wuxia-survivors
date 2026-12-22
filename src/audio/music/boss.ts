/** The boss. War drums drive from the first bar, and heat only adds more on top. */
import { audible, beat, enter, line, midi } from './score.ts';
import type { Note, Score } from './score.ts';

const THEME = [
  'D5:1 A4:.5 C5:.5 D5:1 F5:1', 'G5:1.5 F5:.5 D5:2', 'F5:1 D5:.5 C5:.5 A4:1 C5:1', 'D5:3.5 -:.5',
  'A5:1.5 G5:.5 F5:1 G5:1', 'A5:1 C6:1 A5:2', 'G5:.5 A5:.5 G5:.5 F5:.5 D5:1 C5:1', 'D5:3 /Eb5:1',
];
const ROOT = ['D2', 'D2', 'F2', 'G2', 'D2', 'F2', 'C2', 'D2'].map(midi);
/** Steps above the root for each eighth. The octave jumps make the string gallop. */
const GALLOP = [0, 12, 0, 0, 10, 12, 0, 7];
const RIFF = ['D4', 'D4', 'F4', 'D4', 'G4', 'D4', 'A4', 'G4', 'D4', 'D4', 'C5', 'D4', 'A4', 'G4', 'F4', 'C4'].map(midi);

const gallop = (root: number, g: number): Note[] => GALLOP.map((s, k) => ({ at: k * 0.5, i: 'qinLow', m: root + s, g: g * (k % 4 === 0 ? 1 : 0.7), d: 0.42 }));

export const boss: Score = {
  bpm: 140, beats: 4, level: 1, loose: 0.004,
  needs: ['taiko', 'tanggu', 'qinLow', 'pipa', 'rim', 'sha', 'erhu'],
  beds: [{ i: 'drone', m: 38, g: () => 0.09 }],
  bar(b) {
    const k = b.n % 8;
    const part = Math.floor(b.n / 8) % 4;
    const h = b.heat;
    const more = enter(h, 0.2, 0.5), full = enter(h, 0.55, 0.85);
    // Part 0 is drums and strings, 1 and 3 carry the theme, and 2 thins out and then climbs back.
    const thin = part === 2 && k < 4;
    // Short strokes keep the low end clear at this speed.
    const tight = (n: Note): Note => ({ ...n, d: 0.7 });
    const fill = k === 7 || (part === 2 && k === 3);
    const voice = part === 3 ? 'dizi' : 'erhu';
    const theme = part % 2 === 1 ? line(voice, THEME[k]!, voice === 'dizi' ? 0.46 : 0.52) : [];
    return audible([
      ...beat('taiko', fill ? 'X..xX.x.X.xxXxXx' : thin ? 'X.......x.......' : 'X..x..x.X..x..x.', 0.48).map(tight),
      ...(thin ? [] : beat('tanggu', fill ? 'x.xxx.xxxxxxXXXX' : '....X..o....X.xo', 0.46)),
      ...beat('rim', thin ? 'x..x..x.x..x..x.' : 'o.x.o.x.o.x.o.x.', 0.24),
      ...beat('sha', 'x.o.x.o.x.o.x.o.', 0.24 * more),
      ...gallop(ROOT[k]!, 0.36),
      ...theme,
      ...(part % 2 === 1 && full ? line(voice === 'dizi' ? 'erhu' : 'dizi', THEME[k]!, 0.2 * full, voice === 'dizi' ? -12 : 0) : []),
      ...(part === 0 || thin ? [] : RIFF.map((m, s) => ({ at: s * 0.25, i: 'pipa' as const, m, g: (0.2 + 0.1 * more) * (s % 4 === 0 ? 1.3 : 1), d: 0.3 }))),
      ...(k === 0 ? [{ at: 0, i: 'gong' as const, m: 40, g: 0.45 }] : []),
      ...beat('luo', k % 2 ? '....x.......x.x.' : '....x.......x...', 0.26 * more),
      ...beat('taiko', '..xx..xx..xx..xx', 0.24 * full).map(tight),
    ]);
  },
};
