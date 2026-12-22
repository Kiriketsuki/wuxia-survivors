import { expect, type Page, test } from '@playwright/test';
import { LESSON_QI } from '../../src/app/lessons.ts';
import { clean, KEY, open, Thumb } from './helpers.ts';

const QUIET = { v: 1, seen: [], settings: { music: 0, sfx: 0 } };
const step = (page: Page, n: number) => page.waitForFunction((n) => { const s = window.game.school as unknown as { at: number; rest: number } | null; return s?.at === n && s.rest <= 0; }, n, { timeout: 20_000 });
const finished = (page: Page) => expect(page.locator('.lesson-end')).toBeVisible({ timeout: 25_000 });

async function lesson(page: Page, name: RegExp): Promise<{ errors: string[]; thumb: Thumb }> {
  const errors = await open(page, QUIET);
  await page.getByRole('button', { name: /Lessons$/ }).click();
  await page.getByRole('button', { name }).click();
  await step(page, 0);
  await page.waitForTimeout(250);
  return { errors, thumb: new Thumb(page) };
}

test('a new player begins with the footwork lesson, and it pays once', async ({ page }) => {
  const errors = await open(page), thumb = new Thumb(page);
  await page.getByRole('button', { name: 'Begin your training' }).click();
  await step(page, 0);
  for (let ring = 0; ring < 3; ring++) {
    await thumb.down(200, 620);
    for (let i = 0; i < 120; i++) {
      const way = await page.evaluate((ring) => {
        const g = window.game.view.goals[ring], h = window.game.world!.hero;
        return g && !g.done ? [g.x - h.x, g.y - h.y] : null;
      }, ring);
      if (!way) break;
      const l = Math.hypot(way[0]!, way[1]!) || 1;
      await thumb.to(200 + (way[0]! / l) * 50, 620 + (way[1]! / l) * 50, 1);
      await page.waitForTimeout(30);
    }
    await thumb.up();
  }
  await step(page, 1);
  for (let i = 0; i < 12 && (await page.evaluate(() => window.game.school!.dashes)) < 2; i++) {
    await thumb.tap(200, 600);
    await page.waitForTimeout(700);
  }
  await step(page, 2);
  await page.evaluate(() => window.game.world!.foes.forEach((e) => (e.on = false)));
  await finished(page);
  const qi = () => page.evaluate((k) => (JSON.parse(localStorage.getItem(k)!) as { qi: number }).qi, KEY);
  expect(await qi()).toBe(LESSON_QI);
  await page.getByRole('button', { name: /^Next/ }).click();
  await expect(page.getByText(/Press the brush in the corner/)).toBeVisible();
  await page.getByRole('button', { name: 'Leave the lesson' }).click();
  await expect(page.getByRole('heading', { name: 'Lessons' })).toBeVisible();
  expect(await qi()).toBe(LESSON_QI);
  clean(errors);
});

test('the first rune: trace it, follow the lines, tap one', async ({ page }) => {
  const { errors, thumb } = await lesson(page, /The first rune/);
  await thumb.brush();
  await step(page, 1);
  await thumb.rune('whirl');
  await thumb.up();
  await step(page, 2);
  await thumb.brush();
  await thumb.rune('frost');
  await thumb.up();
  await step(page, 3);
  await thumb.brush();
  await thumb.tap(...(await thumb.middle('.rune[data-id=slash]')));
  await finished(page);
  clean(errors);
});

test('gathering force goes back a step when the thumb lifts too early', async ({ page }) => {
  const { errors, thumb } = await lesson(page, /Gather force/);
  await thumb.brush();
  await thumb.rune('slash');
  await step(page, 1);
  await thumb.up();
  await step(page, 0);
  await thumb.brush();
  await thumb.rune('slash');
  await step(page, 2);
  await thumb.up();
  await step(page, 3);
  await thumb.brush();
  await thumb.rune('frost');
  await page.waitForFunction(() => (window.game.casting.gather?.layers ?? 0) >= 9);
  await thumb.up();
  await finished(page);
  clean(errors);
});

test('the path lesson: one line through three rings, then the long press', async ({ page }) => {
  const { errors, thumb } = await lesson(page, /Show it the way/);
  await thumb.brush();
  await thumb.rune('slash');
  await thumb.gathered();
  await thumb.paint([[1, -2], [2, -4]]);
  await step(page, 1);
  await thumb.up();
  await page.waitForTimeout(500);
  const line = [[-2.6, -3.4], [2.4, -5.6], [-1.4, -8.4], [-2, -9]] as const;
  await thumb.brush();
  await thumb.rune('slash');
  await thumb.gathered();
  await page.waitForFunction(() => window.game.casting.gather!.layers >= 5);
  await thumb.paint(line);
  await thumb.up();
  await step(page, 2);
  await thumb.down(...(await thumb.middle('.brush')));
  await thumb.gathered();
  await thumb.paint(line);
  await thumb.up();
  await finished(page);
  clean(errors);
});

test('the cross lesson: a stroke stays and another element sets off a chain', async ({ page }) => {
  const { errors, thumb } = await lesson(page, /Cross the strokes/);
  const send = async (id: 'flame' | 'frost', pts: readonly (readonly [number, number])[]): Promise<void> => {
    await page.waitForFunction(() => window.game.steering);
    await thumb.brush();
    await thumb.rune(id);
    await thumb.gathered();
    await thumb.paint(pts);
    await thumb.up();
  };
  // The wrong element leaves a stroke too, but the lesson waits for the red one.
  await send('frost', [[-4, 4]]);
  await page.waitForFunction(() => window.game.world!.traces.length === 1);
  await page.waitForTimeout(300);
  expect(await page.evaluate(() => (window.game.school as unknown as { at: number }).at)).toBe(0);
  await send('flame', [[-3, -3], [4, -3]]);
  await step(page, 1);
  await send('frost', [[0, -7]]);
  await step(page, 2);
  await page.evaluate(() => { window.game.world!.traces.length = 0; });
  await send('flame', [[-3, -3], [4, -3]]);
  await page.waitForFunction(() => window.game.world!.traces.length === 1);
  await send('flame', [[3, -1], [3, -6]]);
  await page.waitForFunction(() => window.game.world!.traces.length === 2);
  await send('frost', [[-1, -7]]);
  await finished(page);
  clean(errors);
});

test('the chain and arrange lessons', async ({ page }) => {
  const { errors, thumb } = await lesson(page, /Fuse the runes/);
  await thumb.brush();
  await thumb.rune('slash');
  await thumb.up();
  await thumb.rune('plum');
  await thumb.up();
  await step(page, 1);
  await thumb.down(...(await thumb.middle('.brush')));
  await thumb.gathered();
  await thumb.paint([[3, -3]]);
  await thumb.up();
  await step(page, 2);
  await thumb.brush();
  for (const id of ['flame', 'quake', 'frost'] as const) {
    await thumb.rune(id);
    await thumb.up();
  }
  await finished(page);
  await page.getByRole('button', { name: /^Next: Build/ }).click();
  await step(page, 0);
  // Leaving the page with nothing arranged brings it back, or the lesson could never end.
  await page.getByRole('button', { name: 'Back to the fight' }).click();
  await expect(page.getByRole('heading', { name: 'Your techniques' })).toBeHidden();
  await expect(page.getByRole('heading', { name: 'Your techniques' })).toBeVisible();
  await page.getByRole('button', { name: /Technique 2, Opening: Frost Palm/ }).click();
  await page.getByRole('button', { name: /Technique 1, Flow: empty/ }).click();
  await page.getByRole('button', { name: 'Back to the fight' }).click();
  await finished(page);
  clean(errors);
});

test('the heaven lesson ends with the painting', async ({ page }) => {
  const { errors, thumb } = await lesson(page, /One with Heaven/);
  await thumb.tap(...(await thumb.middle('.heaven-seal')));
  await step(page, 1);
  for (let k = 0; k < 5; k++) {
    await thumb.down(80, 360 + k * 50);
    await thumb.to(320, 380 + k * 50, 10);
    await thumb.up();
  }
  await step(page, 2);
  await finished(page);
  await page.getByRole('button', { name: 'Set out' }).click();
  await expect(page.getByRole('button', { name: /^Enter/ })).toBeVisible();
  clean(errors);
});

test('the paper look ends with the lesson', async ({ page }) => {
  const { errors, thumb } = await lesson(page, /One with Heaven/);
  await thumb.tap(...(await thumb.middle('.heaven-seal')));
  await step(page, 1);
  await page.waitForTimeout(400);
  const paper = () => page.evaluate(() => { const r = (window.game as unknown as { R: { paper: number; zoom: number } }).R; return [r.paper, r.zoom]; });
  expect((await paper())[0]).toBeGreaterThan(0.9);
  await page.evaluate(() => window.dispatchEvent(new Event('hardwareback', { cancelable: true })));
  const [sheet, zoom] = await page.evaluate(async () => {
    await window.game.start('lesson', 'steps');
    const r = (window.game as unknown as { R: { paper: number; zoom: number } }).R;
    return [r.paper, r.zoom];
  });
  expect(sheet).toBeLessThan(0.05);
  expect(zoom).toBeLessThan(1.03);
  clean(errors);
});

test('Back leaves a lesson, and the handbook opens', async ({ page }) => {
  const { errors } = await lesson(page, /Footwork/);
  await page.evaluate(() => window.dispatchEvent(new Event('hardwareback', { cancelable: true })));
  await expect(page.getByRole('heading', { name: 'Lessons' })).toBeVisible();
  await page.getByText('The five elements').click();
  await expect(page.getByRole('img', { name: /Wood feeds fire/ })).toBeVisible();
  await page.evaluate(() => window.dispatchEvent(new Event('hardwareback', { cancelable: true })));
  await expect(page.getByRole('button', { name: 'Begin your training' })).toBeVisible();
  clean(errors);
});
