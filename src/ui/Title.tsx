import { useState } from 'preact/hooks';
import { game } from '../app/instance.ts';
import { notice, save, screen, setSave, storageOk } from '../app/store.ts';
import { heroOf, HEROES } from '../data/heroes.ts';
import { MOVES, MOVE_IDS, PAGE_COST } from '../data/movements.ts';
import { STAGES, stageOf } from '../data/stages.ts';
import { affordable, heroOpen, realmOf } from '../meta/progress.ts';
import { LESSONS } from '../app/lessons.ts';
import { Btn, Figure, Head, IconBtn, Purse, Seal } from './bits.tsx';
import { lessonDone } from './Lessons.tsx';

const Gate = ({ cn, name, note, to }: { cn: string; name: string; note?: string; to: () => void }) => (
  <button type="button" class="gate" onClick={() => { game.click(); to(); }}><b lang="zh-Hans">{cn}</b><span>{name}</span>{note && <small>{note}</small>}</button>
);

export function Title() {
  const s = save.value, ready = affordable(s).length, realm = realmOf(s.open.length);
  const learn = MOVE_IDS.filter((m) => !s.moves.includes(m) && PAGE_COST[MOVES[m].tier]! <= s.pages).length;
  const lessons = LESSONS.filter((l) => !lessonDone(l.id)).length;
  // A new player starts with the lessons. They can still go straight to the fight.
  const novice = s.runs === 0 && lessons === LESSONS.length;
  return (
    <main class="title">
      <div class="sky" aria-hidden="true"><img class="far" src="art/title.webp" alt="" /><img class="near" src="art/title_fg.webp" alt="" /></div>
      <div class="title-top">{s.runs > 0 ? <p><b lang="zh-Hans">{realm.cn}</b>{realm.name}</p> : <span />}<div>{s.runs > 0 && <Purse qi={s.qi} pages={s.pages} />}<IconBtn id="gear" label="Settings" onClick={() => (screen.value = 'settings')} /></div></div>
      <h1><img src="art/ui/logo.webp" alt="" /><span>Wuxia Survivors</span></h1>
      <div class="title-end">
        {notice.value && <p class="notice" role="status">{notice.value}</p>}
        {!storageOk.value && <p class="notice warn">This browser does not keep your progress. <button type="button" onClick={() => (screen.value = 'settings')}>Copy a save code</button></p>}
        {novice ? <><Btn kind="main" class="go" onClick={() => void game.start('lesson', LESSONS[0]!.id)}>Begin your training</Btn><Btn kind="quiet" onClick={() => (screen.value = 'setout')}>Set out without lessons</Btn></>
          : <Btn kind="main" class="go" onClick={() => (screen.value = 'setout')}>Set out</Btn>}
        <nav class="gates">
          <Gate cn="学" name="Lessons" {...(lessons && !novice ? { note: `${lessons} new` } : {})} to={() => (screen.value = 'lessons')} />
          <Gate cn="脉" name="Meridians" {...(ready ? { note: ready === 1 ? '1 point ready' : `${ready} points ready` } : {})} to={() => (screen.value = 'meridians')} />
          <Gate cn="招" name="Movements" {...(learn ? { note: `${learn} to learn` } : {})} to={() => (screen.value = 'codex')} />
          <Gate cn="练" name="Practice" to={() => void game.start('practice')} />
        </nav>
      </div>
    </main>
  );
}

export function SetOut() {
  const s = save.value;
  const [look, setLook] = useState(s.hero);
  const h = heroOf(look), open = heroOpen(s, h);
  const stage = stageOf(s.stage), top = s.trials[stage.id] ?? 0, trial = Math.min(s.trial, top);
  return (
    <main class="screen setout">
      <Head title="Set out" cn="出发" onBack={() => (screen.value = 'title')} />
      <div class="set-body">
      <div class="heroes" role="radiogroup" aria-label="Hero">
        {HEROES.map((x) => {
          const ok = heroOpen(s, x);
          return (
            <button type="button" role="radio" aria-checked={x.id === look} key={x.id} class={`hero${x.id === look ? ' now' : ''}${ok ? '' : ' shut'}`} onClick={() => { game.click(); setLook(x.id); if (ok) setSave({ ...save.value, hero: x.id }); }}>
              <Figure id={x.id} height={104} walk={x.id === look} /><span>{x.name}</span>
            </button>
          );
        })}
      </div>
      <section class="hero-about">
        <h2>{h.name} <em lang="zh-Hans">{h.cn}</em></h2>
        <p>{h.title}. {h.text}</p>
        {open ? <p class="starts"><Seal id={h.start} size={34} /> Starts with {MOVES[h.start].name}</p> : <p class="starts shut">Joins you at {h.needs} open acupoints. You have {s.open.length}.</p>}
      </section>
      <div class="roads" role="radiogroup" aria-label="Stage">
        {STAGES.map((x, i) => {
          const ok = x.id in s.trials;
          return (
            <button type="button" role="radio" aria-checked={x.id === stage.id} key={x.id} disabled={!ok} class={`road ${x.id}${x.id === stage.id ? ' now' : ''}`} onClick={() => { game.click(); setSave({ ...save.value, stage: x.id, trial: save.value.trials[x.id] ?? 0 }); }}>
              <b lang="zh-Hans">{x.cn}</b><span>{x.name}<small>{ok ? x.text : `Win ${STAGES[i - 1]!.name} to open this road.`}</small></span>
            </button>
          );
        })}
      </div>
      </div>
      <div class="set-end">
        {top > 0 && (
          <div class="trial"><span>Trial {trial}<small>{trial ? 'Harder foes, more true qi' : 'The normal road'}</small></span>
            <button type="button" aria-label="Easier" disabled={trial <= 0} onClick={() => { game.click(); setSave({ ...save.value, trial: trial - 1 }); }}>−</button>
            <button type="button" aria-label="Harder" disabled={trial >= top} onClick={() => { game.click(); setSave({ ...save.value, trial: trial + 1 }); }}>+</button>
          </div>
        )}
        <Btn kind="main" class="go" disabled={!open} onClick={() => void game.start()}>{open ? `Enter ${stage.name}` : `${h.name} has not joined yet`}</Btn>
      </div>
    </main>
  );
}
