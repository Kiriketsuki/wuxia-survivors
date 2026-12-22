import { type CDPSession, expect, type Page } from '@playwright/test';
import type { Game } from '../../src/app/game.ts';
import type { MoveId } from '../../src/data/movements.ts';
import { type Pt, RUNES } from '../../src/rune/shapes.ts';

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
  // A new player sees "Set out without lessons" in its place.
  await page.getByRole('button', { name: /^Set out/ }).click();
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

/** One real thumb on the glass. It stays down between calls, as a gesture needs. */
export class Thumb {
  private readonly page: Page;
  private cdp: CDPSession | null = null;
  x = 0;
  y = 0;

  constructor(page: Page) {
    this.page = page;
  }

  private async send(type: 'touchStart' | 'touchMove' | 'touchEnd' | 'touchCancel'): Promise<void> {
    this.cdp ??= await this.page.context().newCDPSession(this.page);
    await this.cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' || type === 'touchCancel' ? [] : [{ x: this.x, y: this.y }] });
  }

  async down(x: number, y: number): Promise<void> {
    Object.assign(this, { x, y });
    await this.send('touchStart');
  }

  async to(x: number, y: number, steps = 10): Promise<void> {
    const x0 = this.x, y0 = this.y;
    for (let k = 1; k <= steps; k++) {
      Object.assign(this, { x: x0 + ((x - x0) * k) / steps, y: y0 + ((y - y0) * k) / steps });
      await this.send('touchMove');
    }
  }

  up(): Promise<void> {
    return this.send('touchEnd');
  }

  /** The system takes the touch, as it does for a Back swipe or a call. */
  cancel(): Promise<void> {
    return this.send('touchCancel');
  }

  async tap(x: number, y: number): Promise<void> {
    await this.down(x, y);
    await this.page.waitForTimeout(40);
    await this.up();
  }

  /** Draws a rune and leaves the thumb on its last point. */
  async rune(id: MoveId, box = { x: 120, y: 480, s: 160 }): Promise<void> {
    const pts = RUNES[id].pts.map(([a, b]) => [box.x + a * box.s, box.y + b * box.s] as const);
    await this.down(...pts[0]!);
    for (const p of pts.slice(1)) await this.to(...p, pts.length > 12 ? 1 : 8);
  }

  async middle(selector: string): Promise<[number, number]> {
    const b = (await this.page.locator(selector).first().boundingBox())!;
    return [b.x + b.width / 2, b.y + b.height / 2];
  }

  /** Opens rune mode with a short press. */
  async brush(): Promise<void> {
    await this.tap(...(await this.middle('.brush')));
    await this.page.waitForFunction(() => window.game.casting.open);
  }

  gathered(): Promise<unknown> {
    return this.page.waitForFunction(() => window.game.casting.gather);
  }

  /** Paints through ground points. They count from the hero, in world units. */
  async paint(pts: readonly Pt[]): Promise<void> {
    const px = (await this.page.evaluate(() => window.game.unit)) / 2.1;
    const x = this.x, y = this.y;
    for (const [a, b] of pts) await this.to(x + a * px, y + b * 0.8 * px, 14);
    await this.page.waitForTimeout(120);
  }
}

export const clean = (errors: string[]): void => expect(errors, 'page errors').toEqual([]);
