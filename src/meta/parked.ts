import type { RunResult } from './progress.ts';

/**
 * The state of a live run, kept beside the save. Android can end the app at any moment,
 * and a graphics driver can drop its context. The next start then pays out what the run had earned.
 */
const KEY = 'wuxia-survivors.run.v1';

export function parkRun(r: RunResult): void {
  try {
    localStorage.setItem(KEY, JSON.stringify({ ...r, found: [...r.found] }));
  } catch {
    // Without storage there is no save either. The title page says so.
  }
}

export function clearRun(): void {
  try {
    localStorage.removeItem(KEY);
  } catch {
    // Nothing was stored.
  }
}

const num = (x: unknown): number => (typeof x === 'number' && Number.isFinite(x) && x >= 0 ? x : 0);

/** Reads and removes the parked run, so it can pay only once. */
export function takeRun(): RunResult | null {
  let raw: string | null = null;
  try {
    raw = localStorage.getItem(KEY);
    if (raw) localStorage.removeItem(KEY);
    const x = JSON.parse(raw ?? 'null') as Record<string, unknown> | null;
    if (!x || typeof x !== 'object' || typeof x['stage'] !== 'string') return null;
    const found = Array.isArray(x['found']) ? x['found'].filter((k): k is string => typeof k === 'string') : [];
    return {
      win: false, stage: x['stage'], found: new Set(found), time: num(x['time']), kills: num(x['kills']), level: num(x['level']), pages: num(x['pages']),
      runes: num(x['runes']), runeShare: num(x['runeShare']), best: num(x['best']), trial: num(x['trial']),
    };
  } catch {
    return null;
  }
}
