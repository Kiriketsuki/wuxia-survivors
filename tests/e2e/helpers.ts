import { expect, type Page } from '@playwright/test';
import type { Game } from '../../src/app/game.ts';
import type { Pt } from '../../src/rune/shapes.ts';

declare global {
  interface Window { game: Game }
}

export const KEY = 'wuxia-survivors.save.v1';

/** Opens the game with an optional save and fails the test on any page error. */
export async function open(page: Page, save: object | null = null): Promise<string[]> {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.addInitScript(([k, s]) => {
    if (s && !localStorage.getItem(k!)) localStorage.setItem(k!, s);
  }, [KEY, save ? JSON.stringify(save) : null] as const);
  await page.goto('/#test');
  await page.waitForFunction(() => window.game && !document.querySelector('.loading'));
  return errors;
}

export async function startRun(page: Page): Promise<void> {
  await page.getByRole('button', { name: 'Set out' }).click();
  await page.getByRole('button', { name: /^Enter/ }).click();
  await page.waitForFunction(() => window.game.world && !document.querySelector('.loading'));
}

/** Draws with a real touch stream, because the game reads pointer events. */
export async function stroke(page: Page, pts: readonly Pt[], box = { x: 110, y: 470, s: 170 }): Promise<void> {
  const cdp = await page.context().newCDPSession(page);
  const at = (p: Pt) => ({ x: box.x + p[0] * box.s, y: box.y + p[1] * box.s });
  const send = (type: 'touchStart' | 'touchMove' | 'touchEnd', p?: Pt) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: p ? [at(p)] : [] });
  await send('touchStart', pts[0]);
  for (let i = 1; i < pts.length; i++) {
    const [a, b] = [pts[i - 1]!, pts[i]!];
    const n = pts.length > 12 ? 1 : 8;
    for (let k = 1; k <= n; k++) await send('touchMove', [a[0] + ((b[0] - a[0]) * k) / n, a[1] + ((b[1] - a[1]) * k) / n]);
  }
  await send('touchEnd');
  await cdp.detach();
}

export const clean = (errors: string[]): void => expect(errors, 'page errors').toEqual([]);
