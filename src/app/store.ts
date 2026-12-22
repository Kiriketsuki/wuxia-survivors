import { computed, signal } from '@preact/signals';
import type { Elem, MoveId } from '../data/movements.ts';
import { loadSave, type Save, storageWorks, storeSave } from '../meta/save.ts';
import type { Reward, RunResult } from '../meta/progress.ts';
import type { Grade } from '../rune/recognize.ts';
import type { Card } from '../sim/loadout.ts';

export type Screen = 'title' | 'setout' | 'meridians' | 'codex' | 'practice' | 'settings' | 'run';
export type Phase = 'fight' | 'draw' | 'cards' | 'pause' | 'over';

export interface TechView { readonly parts: readonly MoveId[]; readonly cool: number; readonly name: string }
export interface Hud {
  readonly hp: number; readonly max: number; readonly shield: number; readonly qi: number; readonly qiMax: number;
  readonly level: number; readonly xp: number; readonly time: number; readonly left: number; readonly kills: number;
  readonly dashes: number; readonly dashMax: number; readonly techs: readonly TechView[];
  readonly boss: { readonly name: string; readonly hp: number } | null;
}
export interface Drawn { readonly id: MoveId; readonly score: number; readonly grade: Grade }
export interface Banner { readonly text: string; readonly sub: string; readonly tone: 'plain' | 'art' | 'warn' | 'rune'; readonly key: number; readonly note?: string }
export interface Outcome { readonly result: RunResult; readonly reward: Reward }

export const screen = signal<Screen>('title');
export const phase = signal<Phase>('fight');
export const save = signal<Save>(loadSave());
export const storageOk = signal(storageWorks());
/** One line on the title page, such as the pay of a run that the phone cut short. */
export const notice = signal<string | null>(null);
export const hud = signal<Hud>({ hp: 1, max: 1, shield: 0, qi: 0, qiMax: 100, level: 1, xp: 0, time: 0, left: 0, kills: 0, dashes: 1, dashMax: 1, techs: [], boss: null });
export const banner = signal<Banner | null>(null);
export const hint = signal<string | null>(null);
export const chain = signal<readonly Drawn[]>([]);
/** Runes that still fit the stroke under the thumb, best first. */
export const guess = signal<readonly MoveId[]>([]);
export const missed = signal(0);
export const castIn = signal(0);
export const known = signal<readonly MoveId[]>([]);
export const maxChain = signal(2);
export const cards = signal<readonly Card[]>([]);
export const rerolls = signal(0);
/** Pages inside a panel. They live here, because the Back gesture must be able to leave them. */
export const pauseView = signal<'main' | 'settings' | 'leave'>('main');
export const placing = signal<MoveId | null>(null);
/** Counts changes of the loadout, because the world is not reactive. */
export const loadoutRev = signal(0);
/** The chain on the bench of the practice hall. */
export const bench = signal<readonly MoveId[]>([]);
export const outcome = signal<Outcome | null>(null);
export const loading = signal<number | null>(0);
export const failure = signal<string | null>(null);

export const settings = computed(() => save.value.settings);

export function setSave(s: Save): void {
  save.value = s;
  storageOk.value = storeSave(s);
}

export const patchSettings = (p: Partial<Save['settings']>): void => setSave({ ...save.value, settings: { ...save.value.settings, ...p } });

export const ELEM_COLOUR: Readonly<Record<Elem, string>> = {
  metal: '#5d6f96', wood: '#2f7d55', water: '#2a6ca3', fire: '#b3401f', earth: '#94692a',
};
