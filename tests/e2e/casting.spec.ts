import { expect, type Page, test } from '@playwright/test';
import { clean, open, startRun, Thumb } from './helpers.ts';

const SAVE = {
  v: 1, qi: 100, pages: 0, open: ['LU1', 'LU5', 'LU7', 'LU9', 'LU11', 'HT1', 'HT3', 'HT5'], moves: ['mountain'], hero: 'shen', stage: 'bamboo', trials: { bamboo: 0 },
  runs: 3, runesDrawn: 5, seen: ['move', 'dash', 'rune', 'mix', 'gather', 'path', 'again', 'cross'], settings: { music: 0, sfx: 0 },
};

/** A quiet field with a line of foes above the hero. */
async function field(page: Page): Promise<{ errors: string[]; thumb: Thumb }> {
  const errors = await open(page, SAVE);
  await startRun(page);
  await page.evaluate(() => {
    const w = window.game.world!;
    w.director.step = () => undefined;
    w.loadout.step = () => undefined;
    w.gainXp = () => undefined;
    w.hero.max = w.hero.hp = 1e6;
    w.hero.qi = 100;
    for (let y = 2; y < 11; y++) for (const x of [-0.5, 0.5]) Object.assign(w.director.spawn('bandit', x, -y)!, { speed: 0, hp: 1e6, max: 1e6 });
  });
  await page.waitForTimeout(250);
  return { errors, thumb: new Thumb(page) };
}
const world = (page: Page) => page.evaluate(() => {
  const w = window.game.world!;
  return { qi: w.hero.qi, runes: w.runes, struck: w.foes.filter((e) => e.hp < e.max).length, traces: w.traces.length, x: w.hero.x };
});

test('one gesture: draw, hold, paint the path, let go', async ({ page }) => {
  const { errors, thumb } = await field(page);
  await thumb.brush();
  await thumb.rune('slash');
  await thumb.gathered();
  await expect(page.getByRole('heading', { name: 'Crescent Slash' })).toBeVisible();
  await thumb.paint([[0, -5], [0, -11]]);
  await expect(page.getByText(/foes on the path/)).toBeVisible();
  await page.waitForFunction(() => window.game.casting.gather!.layers >= 5);
  expect((await world(page)).runes, 'nothing leaves before the thumb lifts').toBe(0);
  await thumb.up();
  await page.waitForFunction(() => window.game.world!.traces.length === 1);
  const w = await world(page);
  expect(w.runes).toBe(1);
  expect(w.struck).toBeGreaterThan(14);
  expect(w.qi).toBeLessThan(65);
  clean(errors);
});

test('a long press on the brush repeats the last technique and paints from there', async ({ page }) => {
  const { errors, thumb } = await field(page);
  await thumb.brush();
  await thumb.rune('flame');
  await thumb.up();
  await page.waitForFunction(() => window.game.world!.runes === 1);
  await page.evaluate(() => { window.game.world!.hero.qi = 100; });
  await thumb.down(...(await thumb.middle('.brush')));
  await thumb.gathered();
  await expect(page.getByRole('heading', { name: 'Blazing Palm' })).toBeVisible();
  // Another finger on the field must not pull the path away.
  await page.evaluate(() => window.game.strokeMove(10, 10));
  await thumb.paint([[0, -9]]);
  const tip = await page.evaluate(() => { const g = window.game.casting.gather!, h = window.game.world!.hero; return [g.tip[0] - h.x, g.tip[1] - h.y]; });
  expect(tip[0]).toBeCloseTo(0, 0);
  expect(tip[1]).toBeCloseTo(-9, 0);
  await thumb.up();
  await page.waitForFunction(() => window.game.world!.runes === 2);
  clean(errors);
});

test('a tap on the page writes a rune, and a press on it gathers force at once', async ({ page }) => {
  const { errors, thumb } = await field(page);
  await thumb.brush();
  await thumb.tap(...(await thumb.middle('.rune[data-id=mountain]')));
  await expect(page.getByRole('heading', { name: 'Mountain Palm' })).toBeVisible();
  await thumb.down(...(await thumb.middle('.rune[data-id=quake]')));
  await thumb.gathered();
  await expect(page.getByRole('heading', { name: 'Staggering Mountain Palm' })).toBeVisible();
  await thumb.up();
  await page.waitForFunction(() => window.game.world!.runes === 1);
  clean(errors);
});

test('Back lets the gathered force go and costs nothing', async ({ page }) => {
  const { errors, thumb } = await field(page);
  await thumb.brush();
  await thumb.rune('frost');
  await thumb.gathered();
  await page.waitForTimeout(700);
  await page.evaluate(() => window.dispatchEvent(new Event('hardwareback', { cancelable: true })));
  await expect(page.locator('.gathering')).toBeHidden();
  await thumb.up();
  const w = await world(page);
  expect(w.runes).toBe(0);
  expect(w.qi).toBeGreaterThan(99);
  clean(errors);
});

test('a touch that the system takes casts nothing and costs nothing', async ({ page }) => {
  const { errors, thumb } = await field(page);
  await thumb.brush();
  await thumb.rune('frost');
  await thumb.gathered();
  await page.waitForTimeout(600);
  await thumb.cancel();
  await expect(page.locator('.gathering')).toBeHidden();
  await thumb.down(...(await thumb.middle('.brush')));
  await thumb.gathered();
  await thumb.cancel();
  await expect(page.locator('.gathering')).toBeHidden();
  const w = await world(page);
  expect(w.runes).toBe(0);
  expect(w.qi).toBeGreaterThan(99);
  // The cancelled press must not swallow the next tap.
  await page.evaluate(() => window.dispatchEvent(new Event('hardwareback', { cancelable: true })));
  await expect(page.getByRole('heading', { name: 'Your techniques' })).toBeVisible();
  await page.waitForTimeout(400);
  await thumb.tap(...(await thumb.middle('.pause .btn.main')));
  await expect(page.getByRole('heading', { name: 'Your techniques' })).toBeHidden();
  clean(errors);
});

test('a cast that fills harmony says so', async ({ page }) => {
  const { errors, thumb } = await field(page);
  await page.evaluate(() => { window.game.world!.harmony = 99.9; });
  await thumb.brush();
  await thumb.tap(...(await thumb.middle('.rune[data-id=frost]')));
  await expect(page.getByText('Harmony is full')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Become one with heaven' })).toBeVisible();
  clean(errors);
});

test('gathered force ends with the run', async ({ page }) => {
  const { errors, thumb } = await field(page);
  await thumb.brush();
  await thumb.rune('frost');
  await thumb.gathered();
  await page.evaluate(() => {
    window.game.world!.won = true;
    Object.defineProperty(document, 'hidden', { value: true, configurable: true });
    document.dispatchEvent(new Event('visibilitychange'));
  });
  await expect(page.locator('.outcome')).toBeVisible();
  expect(await page.evaluate(() => window.game.casting.gather)).toBeNull();
  clean(errors);
});

test('lines show how a rune goes on, and the brush finishes it', async ({ page }) => {
  const { errors, thumb } = await field(page);
  await thumb.brush();
  await thumb.down(130, 480);
  await thumb.to(290, 480, 9);
  await expect(page.locator('.end').first()).toBeVisible();
  await thumb.to(222, 610, 9);
  await page.waitForTimeout(80);
  expect(await page.evaluate(() => window.game.casting.pad.guess(['frost', 'slash', 'whirl']))).toBe('frost');
  await thumb.up();
  clean(errors);
});

test('One with Heaven: press the seal, paint in five elements, then walk on', async ({ page }) => {
  const { errors, thumb } = await field(page);
  await expect(page.getByRole('button', { name: 'Become one with heaven' })).toBeHidden();
  await page.evaluate(() => { window.game.world!.harmony = 100; });
  await thumb.tap(...(await thumb.middle('.heaven-seal')));
  await page.waitForFunction(() => window.game.world!.heaven);
  for (let k = 0; k < 5; k++) {
    await thumb.down(120, 120 + k * 60);
    await thumb.to(290, 120 + k * 60, 12);
    await thumb.up();
  }
  const H = await page.evaluate(() => { const h = window.game.world!.heaven!; return { strokes: h.strokes, elems: new Set(h.marks.map((m) => m.elem)).size }; });
  expect(H).toEqual({ strokes: 5, elems: 5 });
  expect((await world(page)).struck).toBeGreaterThan(6);
  await page.evaluate(() => { window.game.world!.heaven!.left = 0.1; });
  await page.waitForFunction(() => !window.game.world!.heaven && window.game.steering, null, { timeout: 8000 });
  const x0 = (await world(page)).x;
  await thumb.down(180, 620);
  await thumb.to(250, 620);
  await page.waitForTimeout(700);
  expect((await world(page)).x).toBeGreaterThan(x0 + 1);
  clean(errors);
});
