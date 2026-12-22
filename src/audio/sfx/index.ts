import type { SfxId } from '../../sim/types.ts';
import { ELEMENTS } from './elements.ts';
import { FIGHT } from './fight.ts';
import { MOMENTS } from './moments.ts';
import type { Recipe } from './recipe.ts';

export type { Recipe } from './recipe.ts';
/** The compiler fails here when the simulation gains a sound that has no recipe. */
export const RECIPES: Readonly<Record<SfxId, Recipe>> = { ...FIGHT, ...ELEMENTS, ...MOMENTS };
