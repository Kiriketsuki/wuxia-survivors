import { computed, signal } from '@preact/signals';
import type { Elem, MoveId } from '../data/movements.ts';
import { loadSave, type Save, storageWorks, storeSave } from '../meta/save.ts';
import type { Reward, RunResult } from '../meta/progress.ts';
import type { Grade } from '../rune/recognize.ts';
import type { Card } from '../sim/loadout.ts';
import type { Ghost } from './lessons.ts';

export type Screen = 'title' | 'setout' | 'meridians' | 'codex' | 'practice' | 'settings' | 'run' | 'lessons' | 'lesson';
export type Phase = 'fight' | 'draw' | 'heaven' | 'cards' | 'pause' | 'over';

export interface TechView { readonly parts: readonly MoveId[]; readonly cool: number; readonly name: string }
export interface Hud {
  readonly hp: number; readonly max: number; readonly shield: number; readonly qi: number; readonly qiMax: number;
  readonly level: number; readonly xp: number; readonly time: number; readonly left: number; readonly kills: number;
  readonly dashes: number; readonly dashMax: number; readonly techs: readonly TechView[];
  readonly boss: { readonly name: string; readonly hp: number } | null;
  /** 0 to 1. At 1 the hero can become one with heaven. */
  readonly harmony: number;
  /** Share of the time that is left, or null outside of that state. */
  readonly heaven: { readonly left: number; readonly strokes: number } | null;
}
export interface Drawn { readonly id: MoveId; readonly score: number; readonly grade: Grade }
export interface Banner { readonly text: string; readonly sub: string; readonly tone: 'plain' | 'art' | 'warn' | 'rune' | 'guardian' | 'heaven' | 'chain'; readonly key: number; readonly note?: string }
export interface Outcome { readonly result: RunResult; readonly reward: Reward }

export const screen = signal<Screen>('title');
export const phase = signal<Phase>('fight');
export const save = signal<Save>(loadSave());
export const storageOk = signal(storageWorks());
/** One line on the title page, such as the pay of a run that the phone cut short. */
export const notice = signal<string | null>(null);
export const hud = signal<Hud>({ hp: 1, max: 1, shield: 0, qi: 0, qiMax: 100, level: 1, xp: 0, time: 0, left: 0, kills: 0, dashes: 1, dashMax: 1, techs: [], boss: null, harmony: 0, heaven: null });
export const banner = signal<Banner | null>(null);
export const hint = signal<string | null>(null);
export const chain = signal<readonly Drawn[]>([]);
/** Runes that the stroke under the thumb may become, best first, with the screen point where each one ends. */
export interface GuideView { readonly id: MoveId; readonly x: number; readonly y: number; readonly fit: number; readonly done: number }
export const guides = signal<readonly GuideView[]>([]);
/** The thumb rests. At k = 1 the stroke becomes the rune `id` and force starts to gather. */
export const holding = signal<{ readonly x: number; readonly y: number; readonly k: number; readonly id: MoveId | null } | null>(null);
/** The technique that gathers force right now. */
export interface GatherView {
  readonly ids: readonly MoveId[]; readonly layers: number; readonly max: number; readonly name: string; readonly cn: string; readonly art: boolean; readonly elem: Elem;
  readonly painted: boolean;
  /** Foes on the painted path. */
  readonly caught: number;
  /** Old strokes that the path would set off. */
  readonly chain: number;
}
export const gather = signal<GatherView | null>(null);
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
/** The lesson that runs now, as the screen shows it. */
export interface LessonView {
  readonly id: string; readonly name: string; readonly cn: string; readonly step: number; readonly of: number; readonly say: string; readonly ghost?: Ghost;
  /** A short word after a step that went well. */
  readonly praise: string;
  readonly finished: boolean;
}
export const lesson = signal<LessonView | null>(null);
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
