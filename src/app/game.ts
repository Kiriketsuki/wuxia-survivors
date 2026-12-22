import { clamp, damp } from '../core/math.ts';
import { findArt } from '../data/arts.ts';
import { heroOf } from '../data/heroes.ts';
import { MOVES, MOVE_IDS, type MoveId } from '../data/movements.ts';
import { stageOf, type Stage } from '../data/stages.ts';
import { zeroStats } from '../data/stats.ts';
import { clearRun, parkRun, takeRun } from '../meta/parked.ts';
import { applyRun, rewardOf, statsOf, type RunResult } from '../meta/progress.ts';
import { Assets } from '../render/assets.ts';
import { Renderer, SQUASH } from '../render/renderer.ts';
import { View } from '../render/view.ts';
import type { Card, Seat } from '../sim/loadout.ts';
import { ascend, dip, finale, HARMONY_FULL, HEAVEN_TIME, lift, paint } from '../sim/heaven.ts';
import type { SfxId } from '../sim/types.ts';
import { GUARDIANS, LAYERS } from '../sim/will.ts';
import { RUNE_COST, World } from '../sim/world.ts';
import { compile, nameOf, type Technique } from '../technique/compile.ts';
import { type CastHost, Casting, type Throw } from './casting.ts';
import { Input, type InputTarget } from './input.ts';
import { lessonOf } from './lessons.ts';
import { School } from './school.ts';
import { BOSS_SHEETS, CORE_SHEETS, GUARDIAN_SHEETS, sheetsOf } from './sheets.ts';
import { sound } from './sound.ts';
import type { Track } from '../audio/audio.ts';
import * as S from './store.ts';

const HUD_EVERY = 0.09;
const PRACTICE_FOES = 16;
const PARK_EVERY = 12;

/** From this layer on, a strike shows one frame of black ink on white paper. */
const IMPACT_FROM = 6;

export class Game implements InputTarget, CastHost {
  readonly view = new View();
  readonly casting: Casting;
  readonly input: Input;
  readonly squash = SQUASH;
  private readonly R: Renderer;
  private assets!: Assets;
  world: World | null = null;
  private readonly memory: number;
  /** No waves, no cards and no pay: the practice hall and the lessons. */
  practice = false;
  school: School | null = null;
  private stage: Stage = stageOf('bamboo');
  private last = 0;
  private time = 0;
  private speed = 1;
  private ink = 0;
  /** The point under the thumb while the hero is one with heaven. */
  private brushAt: [number, number] | null = null;
  private hudT = 0;
  private cardWait = 0;
  private overWait = 0;
  private bannerKey = 0;
  private bannerT = 0;
  private seenArts = new Set<string>();
  private demo: readonly MoveId[] = [];
  private demoT = 0;
  /** The moment when harmony became full. */
  private fullAt = -9;
  private hintT = 0;
  private hintId: string | null = null;
  private parkT = PARK_EVERY;
  /** Rises with each start and each cancel, so a slow load cannot open a run that nobody waits for. */
  private startId = 0;
  private starting = false;
  private track: Track | null = null;

  constructor(canvas: HTMLCanvasElement, touch: HTMLElement) {
    this.R = new Renderer(canvas, (gl) => (this.assets = new Assets(gl)));
    const mem = (navigator as { deviceMemory?: number }).deviceMemory ?? 8;
    this.memory = mem;
    this.assets.detail = this.wantedDetail();
    this.casting = new Casting(this);
    this.input = new Input(touch, this);
    this.view.onSfx = (id, g) => sound.play(id, g);
    this.view.onSay = (t, s, kind) => {
      if (kind === 'heaven') this.fullAt = this.time;
      this.say(t, s ?? '', kind ?? (t === 'Surrounded' ? 'warn' : 'plain'));
    };
    this.view.onBuzz = (ms) => this.buzz(ms);
    canvas.addEventListener('webglcontextlost', (e) => {
      e.preventDefault();
      this.park();
      this.pause();
    });
    // The driver dropped every texture. A reload is the only clean way back. The next start pays the parked run.
    canvas.addEventListener('webglcontextrestored', () => location.reload());
    addEventListener('resize', () => this.resize());
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        this.park();
        this.pause();
        sound.suspend();
      } else sound.resume();
    });
  }

  async boot(): Promise<void> {
    await document.fonts.load('800 40px "Alegreya Sans"').catch(() => undefined);
    this.R.makeFont();
    await this.assets.start();
    this.resize();
    this.applySettings();
    this.payParked();
    this.preload();
    requestAnimationFrame((t) => this.tick(t));
  }

  private wantedDetail(): number {
    const m = this.memory;
    return S.settings.value.quality === 'low' || m <= 3 ? 0.5 : m <= 4 ? 0.62 : m <= 6 ? 0.8 : 1;
  }

  // ------------------------------------------------------------- a run that the phone cuts short

  private result(w: World): RunResult {
    return {
      win: w.over === 'win', time: w.t, kills: w.kills, level: w.level, pages: w.pages, runes: w.runes, runeShare: w.dealt > 0 ? w.runeDealt / w.dealt : 0,
      best: w.best, found: w.found, stage: this.stage.id, trial: w.cfg.trial,
    };
  }

  private park(): void {
    const w = this.world;
    if (!w || this.practice || S.screen.value !== 'run' || S.phase.value === 'over') return;
    // A run that is already won or lost needs no parking. It pays at once.
    if (w.won) w.finishRun('win');
    if (w.over) this.settle();
    else parkRun(this.result(w));
  }

  private payParked(): void {
    const r = takeRun();
    if (!r) return;
    const reward = rewardOf(S.save.value, r);
    S.setSave(applyRun(S.save.value, r, reward));
    S.notice.value = `Your last run was cut short. You keep ${reward.qi} true qi${reward.pages ? ` and ${reward.pages} pages` : ''}.`;
  }

  /** Loads sheets in the background, so the start button rarely has to wait. */
  private preload(): void {
    void this.assets.need([...CORE_SHEETS, ...sheetsOf(S.save.value.moves)]);
  }

  applySettings(): void {
    const s = S.settings.value;
    this.view.shakeOn = s.shake;
    this.view.numbersOn = s.numbers;
    this.view.flashOn = s.flash;
    if (this.world) this.world.facing = s.ahead;
    sound.volumes(s.sfx, s.music);
    this.R.autoRes = s.quality === 'auto';
    this.R.maxRes = s.quality === 'low' ? 1.25 : 2.6;
    if (s.quality !== 'auto') this.R.scaleDown = 1;
    this.R.bloom = s.quality !== 'low' && this.R.scaleDown >= 0.7;
    // New sheets need a moment, so they never change under a running fight.
    if (!this.world && this.assets.redetail(this.wantedDetail())) this.preload();
    this.resize();
  }

  private resize(): void {
    this.R.resize(innerWidth, innerHeight);
    if (this.world) {
      this.world.viewW = this.R.viewW;
      this.world.viewH = this.R.viewH;
    }
  }

  private music(track: Track | null): void {
    if (track === this.track) return;
    this.track = track;
    sound.music(track);
  }

  buzz(ms: number): void {
    if (S.settings.value.buzz) navigator.vibrate?.(ms);
  }

  /** The first touch may start sound. Browsers forbid it earlier. */
  wake(): void {
    sound.unlock();
    if (!this.world) this.music('title');
  }

  click(id: SfxId = 'select'): void {
    sound.unlock();
    sound.play(id);
    this.buzz(8);
  }

  // ------------------------------------------------------------- runs

  async start(mode: 'run' | 'practice' | 'lesson' = 'run', lesson = ''): Promise<void> {
    const save = S.save.value, practice = mode !== 'run', teach = mode === 'lesson';
    // The texts of the lessons speak of a sword, so they always use the first hero.
    const hero = heroOf(teach ? 'shen' : save.hero);
    const stage = practice ? stageOf('bamboo') : stageOf(save.stage);
    const moves = teach ? lessonOf(lesson).known : save.moves;
    const mine = ++this.startId;
    this.starting = true;
    S.notice.value = null;
    S.loading.value = 0;
    const want = new Set([...CORE_SHEETS, ...sheetsOf(moves)]);
    let n = 0;
    // The results page keeps the finished world, so a new picture setting takes hold here at the latest.
    if (!this.world || this.world.over) this.assets.redetail(this.wantedDetail());
    try {
      await Promise.all([
        this.assets.need(want, () => {
          // Sheets go on loading after a cancel. They must not bring the loading page back.
          if (mine === this.startId) S.loading.value = ++n / want.size;
        }),
        this.R.stage(stage.id, stage.props),
      ]);
    } catch (e) {
      if (mine !== this.startId) return;
      this.starting = false;
      S.loading.value = null;
      S.failure.value = `The stage did not load. Check that the game files are complete, then start again. (${e instanceof Error ? e.message : 'unknown error'})`;
      return;
    }
    if (mine !== this.startId) return;
    this.starting = false;
    S.loading.value = null;
    if (document.hidden) return;
    this.stage = stage;
    this.practice = practice;
    const seed = (Math.random() * 2 ** 31) | 0;
    const w = new World({ seed, hero, stage, trial: practice ? 0 : Math.min(save.trial, save.trials[stage.id] ?? 0), known: moves, stats: teach ? { ...zeroStats(), chain: 1 } : statsOf(save, hero) });
    this.world = w;
    w.facing = S.settings.value.ahead;
    w.sink = this.view;
    this.view.reset();
    this.school = null;
    S.lesson.value = null;
    this.casting.reset();
    this.R.snap(0, 0);
    this.R.freshPace();
    this.resize();
    this.speed = 1;
    this.ink = 0;
    this.cardWait = this.overWait = 0;
    this.seenArts = new Set(save.arts);
    S.known.value = practice ? MOVE_IDS.filter((m) => moves.includes(m)) : moves;
    S.maxChain.value = practice ? 3 : w.maxChain;
    S.banner.value = null;
    S.hint.value = null;
    S.outcome.value = null;
    S.phase.value = 'fight';
    S.loadoutRev.value++;
    this.R.lift = mode === 'practice' ? 0.42 : 0;
    if (teach) {
      S.screen.value = 'lesson';
      this.school = new School(w, this.casting, this.view, lesson);
    } else if (practice) {
      this.setPractice(w);
      S.screen.value = 'practice';
    } else {
      S.screen.value = 'run';
      this.say(stage.name, stage.cn);
      void this.assets.need([...GUARDIAN_SHEETS, ...BOSS_SHEETS]);
    }
    if (mode === 'practice') this.show(S.bench.value);
    if (practice) void this.assets.need(GUARDIAN_SHEETS);
    this.music(practice ? 'title' : stage.id);
    sound.intensity(0);
    this.pushHud();
  }

  private setPractice(w: World): void {
    // The hall teaches full chains, also to a player who cannot chain three runes yet.
    w.cfg.stats.chain = Math.max(1, w.cfg.stats.chain);
    w.refresh();
    w.loadout.ready = [];
    w.director.step = () => {
      w.hero.safe = 1;
      w.hero.hp = w.hero.max;
      w.hero.qi = w.hero.qiMax;
      w.pending = 0;
      for (let i = w.foes.length; i < PRACTICE_FOES; i++) {
        const a = Math.random() * 6.28, r = 2.4 + Math.random() * 3.4;
        const e = w.director.spawn(i % 5 === 0 ? 'brute' : i % 3 === 0 ? 'jiangshi' : 'bandit', w.hero.x + Math.cos(a) * r, w.hero.y + Math.sin(a) * r);
        if (e) {
          e.speed = 0.25;
          e.hp = e.max = e.max * 4;
        }
      }
    };
  }

  /** The practice hall repeats this technique. */
  show(parts: readonly MoveId[]): void {
    S.bench.value = parts;
    this.demo = parts;
    this.demoT = 0.15;
    void this.assets.need(sheetsOf(parts));
  }

  leave(): void {
    if (this.world && !this.practice) {
      // The hero may have died in the very moment of the press. That run counts too.
      this.world.over ??= 'lose';
      this.settle();
      return;
    }
    this.toTitle();
  }

  toTitle(to: S.Screen = 'title'): void {
    this.world = null;
    this.practice = false;
    this.school = null;
    S.lesson.value = null;
    this.input.release();
    S.screen.value = to;
    S.phase.value = 'fight';
    S.outcome.value = null;
    S.banner.value = null;
    this.music('title');
    sound.hush(0);
    this.applySettings();
    this.preload();
  }

  private settle(): void {
    const w = this.world;
    if (!w) return;
    this.casting.close();
    const result = this.result(w);
    const reward = rewardOf(S.save.value, result);
    S.setSave(applyRun(S.save.value, result, reward));
    clearRun();
    S.outcome.value = { result, reward };
    S.phase.value = 'over';
    this.input.release();
    this.music(null);
  }

  // ------------------------------------------------------------- phases

  pause(): void {
    if (!this.world || this.practice || S.screen.value !== 'run') return;
    this.casting.close();
    this.leaveHeaven();
    if (S.phase.value !== 'fight' || this.world.over) return;
    this.input.release();
    S.pauseView.value = 'main';
    S.phase.value = 'pause';
    S.loadoutRev.value++;
  }

  resume(): void {
    if (S.phase.value !== 'pause') return;
    S.phase.value = 'fight';
    this.speed = 0.1;
  }

  /** Android Back and Escape. Returns true when the game used it. */
  back(): boolean {
    const sc = S.screen.value, ph = S.phase.value;
    if (this.starting) {
      // Cancels the load. The awaiting start() sees a new id and stops.
      this.startId++;
      this.starting = false;
      S.loading.value = null;
      if (this.world?.over) this.toTitle();
      return true;
    }
    if (sc === 'run') {
      if (ph === 'fight') this.pause();
      else if (ph === 'draw') this.casting.close();
      else if (ph === 'heaven') this.world?.heaven && finale(this.world, this.world.heaven);
      else if (ph === 'cards') S.placing.value = null;
      else if (ph === 'pause' && S.pauseView.value !== 'main') S.pauseView.value = 'main';
      else if (ph === 'pause') this.resume();
      else if (ph === 'over') this.toTitle();
      return true;
    }
    if (sc === 'practice' || sc === 'lesson') {
      if (ph === 'draw') this.casting.close();
      else this.toTitle(sc === 'lesson' ? 'lessons' : 'title');
      return true;
    }
    if (sc !== 'title') {
      S.screen.value = 'title';
      return true;
    }
    return false;
  }

  private openCards(): void {
    const w = this.world!;
    w.pending--;
    this.input.release();
    S.cards.value = w.loadout.offer(3);
    S.rerolls.value = w.loadout.rerolls;
    S.placing.value = null;
    S.phase.value = 'cards';
    S.loadoutRev.value++;
  }

  reroll(): void {
    const l = this.world?.loadout;
    if (!l || l.rerolls <= 0) return;
    l.rerolls--;
    S.rerolls.value = l.rerolls;
    S.cards.value = l.offer(3);
  }

  pick(c: Card, slot = 0): void {
    const w = this.world;
    if (!w || S.phase.value !== 'cards') return;
    w.loadout.take(c, slot);
    this.announceArts();
    S.loadoutRev.value++;
    if (w.pending > 0) {
      this.openCards();
      return;
    }
    w.hero.safe = Math.max(w.hero.safe, 0.7);
    S.phase.value = 'fight';
    this.speed = 0.15;
  }

  swap(a: Seat, b: Seat): void {
    this.world?.loadout.swap(a, b);
    this.announceArts();
    S.loadoutRev.value++;
  }

  /** A loadout that forms a secret art says so at once, before its first cast. */
  private announceArts(): void {
    for (const r of this.world?.loadout.ready ?? []) {
      if (r.tech.art && !this.seenArts.has(r.tech.key)) {
        this.seenArts.add(r.tech.key);
        this.say(r.tech.art.name, r.tech.art.cn, 'art', 'Secret art');
        sound.play('meridian');
      }
    }
  }

  // ------------------------------------------------------------- casting

  get unit(): number {
    return this.R.unit;
  }

  /** The rune that a new player traces first. */
  get lessonRune(): MoveId | undefined {
    if (this.school) return this.school.rune;
    return S.save.value.runesDrawn === 0 && !this.world?.runes && !this.casting.pad.runes.length ? this.world?.cfg.hero.start : undefined;
  }

  letGo(): void {
    this.input.release();
  }

  takeUp(): void {
    this.input.resend();
  }

  /** A technique has left the hero. */
  onCast(out: { tech: Technique; fresh: boolean }, how: Throw): void {
    const { ids, layers, painted } = how, t = out.tech, v = this.view, big = layers >= IMPACT_FROM;
    this.school?.onCast(how);
    this.speed = 0.35;
    // Cards must not cover a great blow while it still runs.
    if (big) this.cardWait = -1.7;
    v.punch = 1;
    v.light(t.art ? 1 : 0.5 + 0.05 * layers, big);
    if (t.art) v.shake(1.2);
    const firstArt = t.art && !this.seenArts.has(t.key);
    if (firstArt) this.seenArts.add(t.key);
    const g = GUARDIANS[t.elem];
    // The banner of the cast would hide the message that harmony is full, so it carries it.
    const full = this.time - this.fullAt < 0.2 ? '. Harmony is full' : '';
    const note = layers >= LAYERS ? `${g.name} answers${full}` : full ? 'Harmony is full' : firstArt ? 'Secret art discovered' : t.art ? 'Secret art' : out.fresh && ids.length > 1 ? 'Fresh form, more force' : undefined;
    this.say(t.name, layers >= LAYERS ? g.cn : t.cn, layers >= LAYERS ? 'guardian' : t.art ? 'art' : 'rune', note);
    this.learned('rune');
    if (layers >= 4) this.learned('gather');
    if (painted) this.learned('path');
    if (how.how === 'again') this.learned('again');
  }

  // ------------------------------------------------------------- One with Heaven

  /** The golden seal beside the brush. */
  ascend(): void {
    const w = this.world;
    if (!w || (S.phase.value !== 'fight' && S.phase.value !== 'draw')) return;
    this.casting.close();
    if (!ascend(w)) return;
    this.input.release();
    this.brushAt = null;
    S.phase.value = 'heaven';
    this.view.light(1, true);
    this.buzz(80);
    this.say('One with Heaven', '天人合一', 'heaven');
    this.learned('heaven');
  }

  private leaveHeaven(): void {
    if (S.phase.value !== 'heaven') return;
    if (this.world?.heaven && !this.world.heaven.done) finale(this.world, this.world.heaven);
    this.brushAt = null;
    S.phase.value = 'fight';
    this.speed = 0.4;
    this.input.resend();
  }

  private stepHeaven(w: World): void {
    if (!w.heaven || w.over) this.leaveHeaven();
    else if (w.heaven.done) {
      this.brushAt = null;
      if (w.heaven.left < -1.1) this.leaveHeaven();
    } else if (this.brushAt) {
      const [x, y] = this.R.toWorld(...this.brushAt);
      paint(w, x, y);
    }
  }

  // ------------------------------------------------------------- input

  get steering(): boolean {
    return S.phase.value === 'fight' && !!this.world;
  }

  /** The thumb draws and does not steer. */
  get drawing(): boolean {
    return S.phase.value === 'draw' || S.phase.value === 'heaven';
  }

  steer(x: number, y: number): void {
    if (!this.world) return;
    this.world.mx = S.phase.value === 'fight' ? x : 0;
    this.world.my = S.phase.value === 'fight' ? y : 0;
  }

  tap(): void {
    if (S.phase.value === 'fight') this.world?.dash();
  }

  strokeStart(x: number, y: number): boolean {
    if (S.phase.value !== 'heaven') return this.casting.strokeStart(x, y);
    this.brushAt = [x, y];
    dip(this.world!, ...this.R.toWorld(x, y));
    this.buzz(10);
    return true;
  }

  strokeMove(x: number, y: number): void {
    if (S.phase.value === 'heaven') this.brushAt = [x, y];
    else this.casting.strokeMove(x, y);
  }

  strokeEnd(): void {
    if (S.phase.value !== 'heaven') {
      this.casting.strokeEnd();
      return;
    }
    this.brushAt = null;
    if (this.world) lift(this.world);
  }

  strokeCancel(): void {
    this.brushAt = null;
    if (S.phase.value === 'heaven' && this.world) lift(this.world);
    this.casting.strokeCancel();
  }

  key(name: 'draw' | 'pause' | 'heaven'): void {
    if (name === 'pause') this.back();
    else if (name === 'heaven') this.ascend();
    else {
      // A key has no place on the screen, so it opens rune mode without the long press.
      this.casting.brushDown(0, 0);
      this.casting.brushUp();
    }
  }

  // ------------------------------------------------------------- loop

  private tick(now: number): void {
    requestAnimationFrame((t) => this.tick(t));
    const raw = this.last ? now - this.last : 16;
    this.last = now;
    const w = this.world;
    if (!w) return;
    const real = Math.min(raw / 1000, 0.05);
    this.time += real;
    if (S.phase.value === 'fight' && w.t > 2) this.R.pace(raw);
    const ph = S.phase.value;
    const g = ph === 'draw' ? this.casting.gather : null;
    const goal = ph === 'fight' || ph === 'heaven' ? 1 : ph === 'draw' ? this.casting.speed : ph === 'over' && !w.over ? 1 : 0;
    this.speed = damp(this.speed, goal, ph === 'fight' ? 7 : 14, real);
    if (ph === 'pause' || ph === 'cards') this.speed = 0;
    this.ink = damp(this.ink, g ? 0.42 : ph === 'draw' ? 1 : 0, 10, real);
    const v = this.view;
    this.R.zoomTo = g ? 1 + 0.02 * g.layers : ph === 'heaven' ? 1.1 : 1;
    let dt = real * (this.speed < 0.01 ? 0 : this.speed);
    if (v.freeze > 0) {
      v.freeze -= real;
      dt *= 0.05;
    }
    if (dt > 0 && !w.over) {
      w.step(dt);
      if (S.screen.value === 'practice') this.stepPractice(w, dt);
    }
    this.school?.tick(real);
    const settle = w.over ? real : dt;
    v.step(settle, real);
    if (ph === 'draw' && w.over) {
      this.input.release();
      this.casting.close();
    } else if (ph === 'draw') this.casting.step(real);
    if (ph === 'heaven') this.stepHeaven(w);
    if (ph === 'fight') this.afterStep(w, real);
    this.stepWords(w, real);
    const gather = this.casting.look(w), pad = this.casting.pad;
    this.R.frame(w, v, {
      ink: this.ink, time: this.time, dt: real, heroId: w.cfg.hero.id, paper: w.heaven && !w.heaven.done ? 1 : 0, gather,
      strokes: S.phase.value !== 'draw' ? [] : gather ? pad.sink(real, ...this.R.toScreen(w.hero.x, w.hero.y)) : pad.strokes(),
    });
    if ((this.hudT -= real) <= 0) {
      this.hudT = HUD_EVERY;
      this.pushHud();
    }
    // The fade never reaches zero by itself, and the drone would play on.
    sound.hush(this.ink < 0.02 ? 0 : this.ink);
  }

  private afterStep(w: World, real: number): void {
    if (w.over) {
      if ((this.overWait += real) > (w.over === 'win' ? 1.4 : 1.1)) this.settle();
      return;
    }
    // Between the fall of the boss and the win, a card would only stand in the way.
    if (this.practice || w.won) return;
    if (w.pending > 0) {
      if ((this.cardWait += real) > 0.42) {
        this.cardWait = 0;
        this.openCards();
      }
    } else this.cardWait = 0;
  }

  private stepPractice(w: World, dt: number): void {
    w.pending = 0;
    if (!this.demo.length || S.phase.value !== 'fight') return;
    if ((this.demoT -= dt) <= 0) {
      this.demoT = 1.9;
      w.cast(compile(this.demo), 1, false);
    }
  }

  // ------------------------------------------------------------- words

  say(text: string, sub: string, tone: S.Banner['tone'] = 'plain', note?: string): void {
    S.banner.value = { text, sub, tone, key: ++this.bannerKey, ...(note ? { note } : {}) };
    this.bannerT = tone === 'art' || tone === 'guardian' || tone === 'heaven' ? 2.6 : 1.7;
  }

  /** A short line near the thumb. */
  tell(text: string, seconds = 3.2): void {
    S.hint.value = text;
    this.hintT = seconds;
    // A message is not a lesson. teach() names the lesson after this call.
    this.hintId = null;
  }

  private stepWords(w: World, real: number): void {
    if (S.banner.value && (this.bannerT -= real) <= 0) S.banner.value = null;
    // Cards and panels cover the hint, so its time runs only in the fight.
    if (S.phase.value !== 'fight') return;
    if (S.hint.value && (this.hintT -= real) <= 0) {
      S.hint.value = null;
      if (this.hintId) this.learned(this.hintId);
      this.hintId = null;
    }
    if (this.practice || !S.settings.value.hints) return;
    if (w.hero.dash > 0) this.learned('dash');
    if (w.runes > 0) this.learned('rune');
    if (w.burstsBest > 0) this.learned('cross');
    if (!S.hint.value) this.teach(w);
  }

  /** A lesson counts as seen when it had its full time, or when the player has done the thing. */
  private learned(id: string): void {
    if (S.save.value.seen.includes(id)) return;
    S.setSave({ ...S.save.value, seen: [...S.save.value.seen, id] });
    if (this.hintId === id) {
      S.hint.value = null;
      this.hintId = null;
    }
  }

  private teach(w: World): void {
    const lessons: readonly (readonly [string, boolean, string, number])[] = [
      ['move', w.t > 0.6, 'Drag anywhere to move. Your techniques strike on their own.', 5],
      ['dash', w.t > 9, 'Tap to dash. Nothing can hurt you while you dash.', 6],
      ['rune', w.t > 18 && w.hero.qi >= RUNE_COST[0], 'Press the brush, then draw a rune. Two runes in a row fuse.', 9],
      ['heaven', w.harmony >= HARMONY_FULL, 'Press the golden seal to become one with heaven. Then paint over your foes.', 9],
      ['gather', w.t > 34 && w.runes > 0 && w.hero.qi >= RUNE_COST[0] + 14, 'Keep your thumb down after a rune, and it gathers force. Let go to strike.', 9],
      ['path', w.t > 50 && w.runes > 1, 'While you hold, drag to paint the path of your technique.', 8],
      ['again', w.t > 70 && w.runes > 2, 'A long press on the brush repeats your last technique.', 8],
      ['cross', w.traces.length > 0, 'A painted path stays on the ground. Cross it with another element, and it bursts.', 9],
      ['mix', w.loadout.ranks.size >= 3 && w.t > 60, 'Pause to change the order of your movements. Every order is a new technique.', 7],
    ];
    const next = lessons.find(([id, when]) => when && !S.save.value.seen.includes(id));
    if (!next) return;
    this.tell(next[2], next[3]);
    this.hintId = next[0];
  }

  private pushHud(): void {
    const w = this.world;
    if (!w) return;
    const h = w.hero, b = w.director.boss, H = w.heaven;
    S.hud.value = {
      hp: Math.max(0, h.hp), max: h.max, shield: h.shield, qi: Math.max(0, h.qi - this.casting.spent), qiMax: h.qiMax, level: w.level, xp: clamp(w.xp / w.need), time: w.t,
      left: Math.max(0, this.stage.minutes * 60 - w.t), kills: w.kills, dashes: h.dashes, dashMax: h.dashMax,
      techs: w.loadout.ready.map((r) => ({ parts: r.tech.parts, cool: clamp(r.wait / Math.max(0.01, r.full)), name: r.tech.name })),
      boss: b ? { name: b.def.name, hp: clamp(b.hp / b.max) } : null,
      harmony: w.harmony / HARMONY_FULL,
      heaven: H && !H.done ? { left: clamp(H.left / HEAVEN_TIME), strokes: H.strokes } : null,
    };
    if (this.practice) return;
    this.view.hurt = Math.max(this.view.hurt, h.hp / h.max < 0.28 ? 0.4 : 0, h.hurt > 0 ? 0.55 : 0);
    sound.intensity(clamp(w.foes.length / 160 + (b ? 0.5 : 0) + w.t / 1500));
    if (b) this.music('boss');
    if (w.t > 1) this.preloadHeld(w);
    if ((this.parkT -= HUD_EVERY) <= 0) {
      this.parkT = PARK_EVERY;
      this.park();
    }
  }

  /** Chests can raise movements whose sheets are not loaded yet on a weak phone. */
  private preloadHeld(w: World): void {
    void this.assets.need(sheetsOf([...w.loadout.ranks.keys()]));
  }

  /** What a chain would be called. The rune screen shows it while the player draws. */
  static preview(ids: readonly MoveId[]): { name: string; cn: string; art: boolean; text: string } {
    const roles = ['open', 'flow', 'close'] as const;
    const last = ids[ids.length - 1];
    return { ...nameOf(ids), art: !!findArt(ids), text: last ? MOVES[last][roles[ids.length - 1]!].text : '' };
  }
}
