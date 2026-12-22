import { expect, type Page, test } from '@playwright/test';
import { RUNES } from '../../src/rune/shapes.ts';
import { clean, KEY, open, startRun, stroke } from './helpers.ts';

/** Each test here guards a defect that a review proved in the first complete build. */
const SAVE = {
  v: 1, qi: 100, pages: 0, open: [], moves: ['dragon'], hero: 'shen', stage: 'bamboo', trials: { bamboo: 0 }, runs: 3, runesDrawn: 5,
  seen: ['move', 'dash', 'rune', 'mix'], settings: { music: 0, sfx: 0 },
};
const saved = (page: Page) => page.evaluate((k) => JSON.parse(localStorage.getItem(k)!) as { qi: number; runs: number; pages: number; seen: string[] }, KEY);
const phase = (page: Page) => page.evaluate(() => ({ drawing: window.game.drawing }));
const calm = (page: Page) => page.evaluate(() => {
  const w = window.game.world!;
  w.hero.max = w.hero.hp = 1e6;
  w.hero.qi = 100;
  w.gainXp = () => undefined;
});

test('a run that the phone cuts short still pays at the next start', async ({ page }) => {
  await open(page, SAVE);
  await startRun(page);
  await page.evaluate(() => {
    const w = window.game.world!;
    w.kills = 900;
    w.t = 300;
    w.pages = 2;
    Object.defineProperty(document, 'hidden', { value: true, configurable: true });
    document.dispatchEvent(new Event('visibilitychange'));
  });
  await page.reload();
  await page.waitForFunction(() => window.game && !document.querySelector('.loading'));
  await expect(page.getByText(/Your last run was cut short/)).toBeVisible();
  const s = await saved(page);
  expect(s.runs).toBe(4);
  expect(s.qi).toBeGreaterThan(150);
  expect(s.pages).toBe(2);
  await page.reload();
  await page.waitForFunction(() => window.game && !document.querySelector('.loading'));
  expect((await saved(page)).runs, 'it pays only once').toBe(4);
});

test('the brush answers a second finger while the first one steers', async ({ page }) => {
  const errors = await open(page, SAVE);
  await startRun(page);
  await calm(page);
  await page.waitForTimeout(200);
  const box = (await page.getByRole('button', { name: 'Draw a rune' }).boundingBox())!;
  const brush = { x: box.x + box.width / 2, y: box.y + box.height / 2, id: 2 };
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: 120, y: 620, id: 1 }] });
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: 170, y: 620, id: 1 }] });
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: 170, y: 620, id: 1 }, brush] });
  expect((await phase(page)).drawing).toBe(true);
  clean(errors);
});

test('a thumb that lands after the last rune steers at once', async ({ page }) => {
  const errors = await open(page, SAVE);
  await startRun(page);
  await calm(page);
  await page.waitForTimeout(150);
  await page.getByRole('button', { name: 'Draw a rune' }).click();
  await stroke(page, RUNES.slash.pts);
  await stroke(page, RUNES.dart.pts);
  await page.waitForTimeout(120);
  const x0 = await page.evaluate(() => window.game.world!.hero.x);
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: 180, y: 600 }] });
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: 245, y: 600 }] });
  await page.waitForTimeout(1500);
  expect(await page.evaluate(() => window.game.world!.hero.x)).toBeGreaterThan(x0 + 1.5);
  clean(errors);
});

test('a rune can be taken back before the cast', async ({ page }) => {
  const errors = await open(page, SAVE);
  await startRun(page);
  await calm(page);
  await page.waitForTimeout(150);
  await page.getByRole('button', { name: 'Draw a rune' }).click();
  await stroke(page, RUNES.slash.pts);
  await expect(page.getByRole('heading', { name: 'Crescent Slash' })).toBeVisible();
  await page.getByRole('button', { name: 'Take back Crescent Slash' }).click();
  await expect(page.getByRole('heading', { name: 'Crescent Slash' })).toBeHidden();
  expect(await page.evaluate(() => window.game.world!.runes)).toBe(0);
  clean(errors);
});

test('death in rune mode ends the run', async ({ page }) => {
  const errors = await open(page, SAVE);
  await startRun(page);
  await page.waitForTimeout(150);
  await page.evaluate(() => { window.game.world!.hero.qi = 100; });
  await page.getByRole('button', { name: 'Draw a rune' }).click();
  await page.evaluate(() => {
    const w = window.game.world!;
    w.hero.safe = 0;
    w.hitHero(1e7, 0, 0);
  });
  await expect(page.getByText('You fall. The jianghu waits.')).toBeVisible({ timeout: 4000 });
  clean(errors);
});

test('a lesson that a card screen covers comes back', async ({ page }) => {
  const errors = await open(page, { ...SAVE, runs: 0, seen: ['move'] });
  await startRun(page);
  await page.evaluate(() => {
    const w = window.game.world!;
    w.hero.max = w.hero.hp = 1e6;
    w.t = 9.5;
  });
  await expect(page.getByText(/Tap to dash/)).toBeVisible();
  await page.evaluate(() => { window.game.world!.pending = 1; });
  await expect(page.locator('.cards')).toBeVisible();
  await page.waitForTimeout(400);
  expect((await saved(page)).seen).not.toContain('dash');
  await page.locator('.card').first().click();
  await page.waitForTimeout(350);
  if (await page.locator('.card').count()) await page.locator('.card').first().click();
  await expect(page.getByText(/Tap to dash/)).toBeVisible();
  await page.touchscreen.tap(200, 600);
  await expect(page.getByText(/Tap to dash/)).toBeHidden();
  expect((await saved(page)).seen).toContain('dash');
  clean(errors);
});

test('pause and placement pages scroll on a small phone', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 640 });
  const errors = await open(page, SAVE);
  await startRun(page);
  await page.evaluate(() => {
    const l = window.game.world!.loadout;
    l.slots.push([]);
    const moves = ['thrust', 'dart', 'plum', 'frost', 'flame', 'quake', 'whirl', 'dragon', 'rain', 'orbit', 'tiger'] as const;
    moves.forEach((m) => l.learn(m, l.openSeats()[0]!));
  });
  await page.waitForTimeout(150);
  await page.getByRole('button', { name: 'Pause' }).click();
  const box = await page.locator('.panel').evaluate((e) => ({ top: e.querySelector('h2')!.getBoundingClientRect().top, more: e.scrollHeight > e.clientHeight, at: e.scrollTop }));
  expect(box.top + box.at).toBeGreaterThanOrEqual(0);
  clean(errors);
});

test('Back during loading leaves no loading page behind', async ({ page }) => {
  await page.route('**/fx/*.webp', async (route) => {
    await new Promise((r) => setTimeout(r, 250));
    await route.continue();
  });
  const errors = await open(page, SAVE);
  await page.getByRole('button', { name: 'Set out' }).click();
  await page.getByRole('button', { name: /^Enter/ }).click();
  await expect(page.locator('.loading')).toBeVisible();
  await page.evaluate(() => window.dispatchEvent(new Event('hardwareback', { cancelable: true })));
  await expect(page.locator('.loading')).toBeHidden();
  await page.waitForTimeout(2500);
  await expect(page.locator('.loading')).toBeHidden();
  expect(await page.evaluate(() => window.game.world)).toBeNull();
  clean(errors);
});

test('leaving pays even when the hero fell in the moment of the pause', async ({ page }) => {
  await open(page, SAVE);
  await startRun(page);
  await page.waitForTimeout(150);
  await page.evaluate(() => {
    const w = window.game.world!;
    w.kills = 900;
    w.t = 400;
  });
  await page.getByRole('button', { name: 'Pause' }).click();
  await page.evaluate(() => { window.game.world!.over = 'lose'; });
  await page.getByRole('button', { name: 'Leave run' }).click();
  await page.getByRole('button', { name: 'Leave the run' }).click();
  await expect(page.getByText('You fall. The jianghu waits.')).toBeVisible();
  expect((await saved(page)).runs).toBe(4);
});

test('a resting thumb steers again after the other hand used the brush', async ({ page }) => {
  const errors = await open(page, SAVE);
  await startRun(page);
  await calm(page);
  await page.waitForTimeout(200);
  const cdp = await page.context().newCDPSession(page);
  const thumb = { x: 160, y: 600, id: 1 };
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [thumb] });
  // The thumb is a real touch. DevTools cannot lift one finger of two, so the other hand presses with an event.
  const press = () => page.evaluate(() => document.querySelector('.brush')!.dispatchEvent(new PointerEvent('pointerdown', { pointerId: 9, pointerType: 'touch', bubbles: true, cancelable: true })));
  await press();
  expect((await phase(page)).drawing).toBe(true);
  await press();
  expect((await phase(page)).drawing).toBe(false);
  const x0 = await page.evaluate(() => window.game.world!.hero.x);
  for (let i = 1; i <= 12; i++) {
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ ...thumb, x: thumb.x + i * 6 }] });
    await page.waitForTimeout(60);
  }
  expect(await page.evaluate(() => window.game.world!.hero.x)).toBeGreaterThan(x0 + 1);
  clean(errors);
});

test('the brush in the practice hall does not press what appears below it', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 640 });
  const errors = await open(page, SAVE);
  await page.getByRole('button', { name: /Practice/ }).click();
  await page.getByRole('button', { name: 'Practise runes' }).click();
  const box = (await page.getByRole('button', { name: 'Close' }).boundingBox())!;
  await page.touchscreen.tap(box.x + box.width / 2, box.y + box.height / 2 + 22);
  await page.waitForTimeout(500);
  expect((await phase(page)).drawing).toBe(false);
  clean(errors);
});

test('a tap that arrives with the cards does not spend the reroll', async ({ page }) => {
  const errors = await open(page, SAVE);
  await startRun(page);
  await calm(page);
  const other = page.getByRole('button', { name: /Other cards/ });
  // Playwright waits for the entry animation, so this tap comes from the page itself, in the first frame.
  await page.evaluate(async () => {
    window.game.world!.pending = 1;
    while (!document.querySelector('.cards')) await new Promise(requestAnimationFrame);
    document.querySelector<HTMLElement>('.cards .btn.quiet')!.click();
  });
  expect(await page.evaluate(() => window.game.world!.loadout.rerolls)).toBe(1);
  await page.waitForTimeout(350);
  await other.click();
  expect(await page.evaluate(() => window.game.world!.loadout.rerolls)).toBe(0);
  clean(errors);
});

test('a win counts when the phone cuts it right after the boss falls', async ({ page }) => {
  await open(page, SAVE);
  await startRun(page);
  await calm(page);
  await page.evaluate(() => {
    const w = window.game.world!;
    const boss = w.director.spawn('boss_chief', w.hero.x + 5, w.hero.y)!;
    w.director.boss = boss;
    boss.on = false;
    w.onKill(boss);
    Object.defineProperty(document, 'hidden', { value: true, configurable: true });
    document.dispatchEvent(new Event('visibilitychange'));
  });
  const s = await page.evaluate((k) => JSON.parse(localStorage.getItem(k)!) as { wins: number; pages: number; trials: Record<string, number> }, KEY);
  expect(s.wins).toBe(1);
  expect(s.pages).toBeGreaterThanOrEqual(6);
  expect(s.trials).toEqual({ bamboo: 1, snow: 0 });
});
