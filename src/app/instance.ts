import type { Game } from './game.ts';

/** The running game. Screens call it, and main.tsx sets it once before they mount. */
export let game: Game;
export const setGame = (g: Game): void => {
  game = g;
};
