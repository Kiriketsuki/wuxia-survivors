import { expect, test } from '@playwright/test';
import { RUNES } from '../../src/rune/shapes.ts';
import { clean, KEY, open, startRun, stroke } from './helpers.ts';

const RICH = {
  v: 1, qi: 900, pages: 30, open: ['LU1', 'LU5', 'LU7', 'LU9'], moves: ['dragon', 'wind', 'thunder', 'mountain'], hero: 'shen', stage: 'bamboo',
  trials: { bamboo: 1 }, trial: 0, runs: 4, seen: ['move', 'dash', 'rune', 'mix'], settings: { music: 0, sfx: 0 },
};

test('a new player starts a run, moves with one thumb and dashes', async ({ page }) => {
  const errors = await open(page);
  await startRun(page);
  await expect(page.getByText('Drag anywhere to move')).toBeVisible();
  const before = await page.evaluate(() => ({ ...window.game.world!.hero }));
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: 200, y: 600 }] });
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: 260, y: 600 }] });
  await page.waitForTimeout(700);
  const during = await page.evaluate(() => window.game.world!.hero.x);
  expect(during).toBeGreaterThan(before.x + 1);
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  await page.waitForTimeout(150);
  await page.touchscreen.tap(200, 600);
  await page.waitForFunction(() => window.game.world!.hero.dashes === 0);
  clean(errors);
});

test('drawn runes fuse into a named technique and spend qi', async ({ page }) => {
  const errors = await open(page, { ...RICH, open: ['LU1', 'LU5', 'LU7', 'LU9', 'LU11', 'HT1', 'HT3', 'HT5'] });
  await startRun(page);
  await page.evaluate(() => {
    const w = window.game.world!;
    w.hero.qi = 100;
    w.hero.max = w.hero.hp = 1e6;
    for (let i = 0; i < 12; i++) w.director.spawn('bandit', w.hero.x + 3 * Math.cos(i), w.hero.y + 3 * Math.sin(i));
  });
  await page.getByRole('button', { name: 'Draw a rune' }).click();
  for (const id of ['dragon', 'wind', 'thunder'] as const) {
    await stroke(page, RUNES[id].pts);
    await page.waitForTimeout(60);
  }
  await expect(page.getByText('Storm Dragon Crosses the Sky')).toBeVisible();
  // The pillar of light comes first, and the strike follows it.
  await page.waitForFunction(() => window.game.world!.found.has('dragon>wind>thunder'));
  expect(await page.evaluate(() => window.game.world!.hero.qi)).toBeLessThan(70);
  clean(errors);
});

test('a level gives a movement, and the player places it in a technique', async ({ page }) => {
  const errors = await open(page, RICH);
  await startRun(page);
  await page.evaluate(() => {
    const w = window.game.world!;
    w.hero.max = w.hero.hp = 1e6;
    w.loadout.offer = () => [{ kind: 'learn', id: 'wind' }, { kind: 'learn', id: 'dragon' }, { kind: 'rest' }];
    w.pending = 1;
  });
  await expect(page.getByRole('heading', { name: 'Level 1' })).toBeVisible();
  await page.waitForTimeout(320);
  await page.getByRole('button', { name: /Riding Wind/ }).dblclick();
  await expect(page.getByRole('heading', { name: 'Where does Riding Wind go?' }), 'the second tap must not choose the place').toBeVisible();
  await page.waitForTimeout(320);
  await page.getByRole('button', { name: /Howling Crescent Moon/ }).click();
  await page.waitForFunction(() => window.game.world!.loadout.slots[0]!.join() === 'slash,wind');
  await page.getByRole('button', { name: 'Pause' }).click();
  await page.getByRole('button', { name: /Technique 1, Opening: Crescent Slash/ }).click();
  await page.getByRole('button', { name: /Technique 1, Flow: Riding Wind/ }).click();
  await expect(page.getByRole('heading', { name: 'Crossing Long Wind' })).toBeVisible();
  await page.getByRole('button', { name: 'Back to the fight' }).click();
  await expect(page.getByRole('button', { name: 'Draw a rune' })).toBeVisible();
  clean(errors);
});

test('death pays out, and true qi opens an acupoint that stays open', async ({ page }) => {
  const errors = await open(page, RICH);
  await startRun(page);
  await page.evaluate(() => {
    const w = window.game.world!;
    w.kills = 400;
    w.t = 200;
    w.hero.safe = 0;
    w.hero.lives = 0;
    w.hitHero(1e7, 0, 0);
  });
  await expect(page.getByText('You fall. The jianghu waits.')).toBeVisible({ timeout: 10_000 });
  await page.getByRole('button', { name: 'Open your meridians' }).click();
  await expect(page.getByText('You fall. The jianghu waits.'), 'a tap from the fight must not skip the results').toBeVisible();
  await page.waitForTimeout(750);
  await page.getByRole('button', { name: 'Open your meridians' }).click();
  await expect(page.getByText('4 of 100 points')).toBeVisible();
  await page.getByRole('button', { name: /^Open for/ }).click();
  await expect(page.getByText('5 of 100 points')).toBeVisible();
  const kept = await page.evaluate((k) => JSON.parse(localStorage.getItem(k)!) as { open: string[]; runs: number }, KEY);
  expect(kept.open).toHaveLength(5);
  expect(kept.runs).toBe(5);
  await page.reload();
  await page.waitForFunction(() => window.game && !document.querySelector('.loading'));
  await page.getByRole('button', { name: /Meridians/ }).click();
  await expect(page.getByText('5 of 100 points')).toBeVisible();
  clean(errors);
});

test('pages teach a movement, and the practice hall shows a chain', async ({ page }) => {
  const errors = await open(page, RICH);
  await page.getByRole('button', { name: /Movements/ }).click();
  await page.getByRole('button', { name: 'Golden Bell, not learned' }).click();
  await page.getByRole('button', { name: /^Learn for/ }).click();
  await page.waitForTimeout(450);
  await page.getByRole('button', { name: 'Practise it' }).click();
  await expect(page.getByRole('heading', { name: 'Practice hall' })).toBeVisible();
  await page.locator('.bench').getByRole('button', { name: 'Lotus Bloom' }).count();
  await page.locator('.bench').getByRole('button', { name: 'Riding Wind' }).click();
  await expect(page.getByRole('heading', { name: 'Howling Golden Bell' })).toBeVisible();
  await page.waitForFunction(() => window.game.world!.bodies.length > 0);
  clean(errors);
});

test('the Back gesture pauses, resumes and leaves menus', async ({ page }) => {
  const errors = await open(page, RICH);
  const back = () => page.evaluate(() => !window.dispatchEvent(new Event('hardwareback', { cancelable: true })));
  expect(await back(), 'the title lets the app go to the background').toBe(false);
  await page.getByRole('button', { name: 'Settings' }).click();
  expect(await back()).toBe(true);
  await expect(page.getByRole('button', { name: 'Set out' })).toBeVisible();
  await startRun(page);
  await page.waitForTimeout(400);
  expect(await back()).toBe(true);
  await expect(page.getByRole('heading', { name: 'Your techniques' })).toBeVisible();
  await page.getByRole('button', { name: 'Leave run' }).click();
  expect(await back(), 'Back leaves the question, not the pause').toBe(true);
  await expect(page.getByRole('heading', { name: 'Your techniques' })).toBeVisible();
  expect(await back()).toBe(true);
  await expect(page.getByRole('heading', { name: 'Your techniques' })).toBeHidden();
  clean(errors);
});

test('a broken save never stops the game', async ({ page }) => {
  await page.addInitScript((k) => localStorage.setItem(k, '{"v":1,"moves":"x","open":[1,2'), KEY);
  const errors = await open(page);
  await expect(page.getByRole('button', { name: 'Set out' })).toBeVisible();
  clean(errors);
});
