import { MOVE_IDS, STARTERS, type MoveId } from '../data/movements.ts';
import { VESSELS } from '../data/vessels.ts';

export interface Settings {
  sfx: number;
  music: number;
  leftHand: boolean;
  shake: boolean;
  numbers: boolean;
  buzz: boolean;
  /** auto lets the game lower sharpness when the phone is slow. */
  quality: 'auto' | 'high' | 'low';
  hints: boolean;
  /** The bright frame of a great blow. Some eyes cannot bear it. */
  flash: boolean;
  /** Techniques strike where the hero walks, and not at the nearest foe. */
  ahead: boolean;
}

export interface Save {
  readonly v: 1;
  qi: number;
  pages: number;
  /** Codes of open acupoints. */
  open: string[];
  moves: MoveId[];
  hero: string;
  stage: string;
  /** Highest trial step that each stage offers. A missing stage is still closed. */
  trials: Record<string, number>;
  /** Chosen trial step. */
  trial: number;
  /** Discovered techniques, packed. See packKey. */
  found: string[];
  arts: string[];
  runs: number;
  wins: number;
  kills: number;
  best: number;
  runesDrawn: number;
  /** Lessons that the player has seen. */
  seen: string[];
  settings: Settings;
}

export const SAVE_KEY = 'wuxia-survivors.save.v1';

export const freshSave = (): Save => ({
  v: 1, qi: 0, pages: 0, open: [], moves: [...STARTERS], hero: 'shen', stage: 'bamboo', trials: { bamboo: 0 }, trial: 0,
  found: [], arts: [], runs: 0, wins: 0, kills: 0, best: 0, runesDrawn: 0, seen: [],
  settings: { sfx: 0.8, music: 0.6, leftHand: false, shake: true, numbers: true, buzz: true, quality: 'auto', hints: true, flash: true, ahead: false },
});

const isObject = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null && !Array.isArray(x);
const strings = (x: unknown): string[] => (Array.isArray(x) ? [...new Set(x.filter((s): s is string => typeof s === 'string'))] : []);
const num = (x: unknown, d: number): number => (typeof x === 'number' && Number.isFinite(x) && x >= 0 ? x : d);

/** Reads any stored value. Unknown or broken fields fall back to a fresh save, so an old file never stops the game. */
export function parseSave(x: unknown): Save {
  const d = freshSave();
  if (!isObject(x)) return d;
  const known = new Set<string>(MOVE_IDS);
  // A code that no vessel has would still count towards the realm.
  const points = new Set(VESSELS.flatMap((v) => v.points.map((p) => p.code)));
  const s = isObject(x['settings']) ? x['settings'] : {};
  const trials: Record<string, number> = { bamboo: 0 };
  if (isObject(x['trials'])) for (const [k, v] of Object.entries(x['trials'])) trials[k] = Math.floor(num(v, 0));
  const flag = (k: keyof Settings): boolean => (typeof s[k] === 'boolean' ? (s[k] as boolean) : (d.settings[k] as boolean));
  return {
    ...d,
    qi: Math.floor(num(x['qi'], 0)),
    pages: Math.floor(num(x['pages'], 0)),
    open: strings(x['open']).filter((c) => points.has(c)),
    moves: [...new Set([...STARTERS, ...strings(x['moves']).filter((m): m is MoveId => known.has(m))])],
    hero: typeof x['hero'] === 'string' ? x['hero'] : d.hero,
    stage: typeof x['stage'] === 'string' && x['stage'] in trials ? x['stage'] : d.stage,
    trials,
    trial: Math.floor(num(x['trial'], 0)),
    found: strings(x['found']),
    arts: strings(x['arts']),
    runs: num(x['runs'], 0),
    wins: num(x['wins'], 0),
    kills: num(x['kills'], 0),
    best: num(x['best'], 0),
    runesDrawn: num(x['runesDrawn'], 0),
    seen: strings(x['seen']),
    settings: {
      sfx: Math.min(1, num(s['sfx'], d.settings.sfx)),
      music: Math.min(1, num(s['music'], d.settings.music)),
      leftHand: flag('leftHand'), shake: flag('shake'), numbers: flag('numbers'), buzz: flag('buzz'), hints: flag('hints'), flash: flag('flash'), ahead: flag('ahead'),
      quality: s['quality'] === 'high' || s['quality'] === 'low' ? s['quality'] : 'auto',
    },
  };
}

/** Two characters for each movement would waste space, because the codex can hold thousands of techniques. */
const CODE = '0123456789abcdefghijklmnopqrst';
export const packKey = (key: string): string => key.split('>').map((m) => CODE[MOVE_IDS.indexOf(m as MoveId)] ?? '').join('');
export const unpackKey = (s: string): MoveId[] => [...s].map((c) => MOVE_IDS[CODE.indexOf(c)]).filter((m): m is MoveId => !!m);

export function loadSave(): Save {
  try {
    return parseSave(JSON.parse(localStorage.getItem(SAVE_KEY) ?? 'null'));
  } catch {
    return freshSave();
  }
}

/** Returns false when the browser refuses storage, so the game can warn the player. */
export function storeSave(s: Save): boolean {
  try {
    localStorage.setItem(SAVE_KEY, JSON.stringify(s));
    return true;
  } catch {
    return false;
  }
}

/** Some hosts forbid storage. The game asks once at the start, so it can warn before anything is lost. */
export function storageWorks(): boolean {
  try {
    localStorage.setItem('wuxia-survivors.probe', '1');
    localStorage.removeItem('wuxia-survivors.probe');
    return true;
  } catch {
    return false;
  }
}

/** Percent coding keeps btoa safe, because it refuses characters outside Latin-1. */
export const exportSave = (s: Save): string => 'WX1.' + btoa(encodeURIComponent(JSON.stringify(s)));

export function importSave(code: string): Save | null {
  try {
    const t = code.trim();
    if (!t.startsWith('WX1.')) return null;
    const x: unknown = JSON.parse(decodeURIComponent(atob(t.slice(4))));
    return isObject(x) && x['v'] === 1 ? parseSave(x) : null;
  } catch {
    return null;
  }
}
