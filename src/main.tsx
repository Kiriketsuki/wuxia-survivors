import { render } from 'preact';
import './ui/base.css';
import './ui/fight.css';
import './ui/menus.css';
import { Game } from './app/game.ts';
import { setGame } from './app/instance.ts';
import { failure, loading } from './app/store.ts';
import { compile } from './technique/compile.ts';
import { App } from './ui/App.tsx';

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;

function boot(): void {
  let game: Game;
  try {
    game = new Game($<HTMLCanvasElement>('game'), $('touch'));
  } catch (e) {
    loading.value = null;
    failure.value = `This device cannot draw the game. ${e instanceof Error ? e.message : ''}`;
    render(<App />, $('ui'));
    return;
  }
  setGame(game);
  $('ui').textContent = '';
  render(<App />, $('ui'));
  const wake = (): void => game.wake();
  addEventListener('pointerdown', wake, { once: true });
  addEventListener('keydown', wake, { once: true });
  // The Android shell sends this for the Back gesture. A page that ignores it goes to the background.
  addEventListener('hardwareback', (e) => {
    if (game.back()) e.preventDefault();
  });
  game.boot().then(() => (loading.value = null), (e: unknown) => {
    loading.value = null;
    failure.value = `The game files did not load. Check the connection, then start again. (${e instanceof Error ? e.message : 'unknown error'})`;
  });
  if (import.meta.env.DEV || import.meta.env.VITE_TEST) Object.assign(window, { game, compile });
}
boot();
