import { game } from '../app/instance.ts';
import { LESSON_QI, lessonKey, LESSONS, type Ghost } from '../app/lessons.ts';
import { School } from '../app/school.ts';
import { lesson, phase, save, screen, settings } from '../app/store.ts';
import { ELEM_CN, ELEMS, type Elem } from '../data/movements.ts';
import { GUARDIANS } from '../sim/will.ts';
import { Btn, Head, Icon } from './bits.tsx';

export const lessonDone = (id: string): boolean => save.value.seen.includes(lessonKey(id));

/** A thumb that shows the gesture on the field. */
function GhostThumb({ kind }: { kind: Ghost }) {
  const left = settings.value.leftHand;
  return (
    <div class={`ghost g-${kind}${left ? ' left' : ''}`} aria-hidden="true">
      {(kind === 'paint' || kind === 'again' || kind === 'strokes') && (
        <svg viewBox="0 0 412 892" preserveAspectRatio="xMidYMax slice"><path pathLength={1} d={kind === 'strokes' ? 'M70 560C150 470 250 610 350 500' : 'M206 440C150 380 290 320 200 240C170 210 220 150 250 130'} /></svg>
      )}
      <i /><b />
    </div>
  );
}

/** What the master says, over the field. In rune mode the page of runes shows the words instead. */
export function LessonPanel() {
  const l = lesson.value;
  if (!l) return null;
  if (l.finished) {
    const next = School.after(l.id);
    return (
      <div class="panel low lesson-end">
        <strong lang="zh-Hans">{l.cn}</strong>
        <h2>{l.name}</h2>
        <p class="lead">{l.praise}</p>
        {next ? <Btn kind="main" onClick={() => void game.start('lesson', next.id)}>Next: {next.name}</Btn> : <Btn kind="main" onClick={() => game.toTitle('setout')}>Set out</Btn>}
        <Btn kind="quiet" sfx="back" onClick={() => game.toTitle('lessons')}>All lessons</Btn>
      </div>
    );
  }
  if (phase.value !== 'fight' && phase.value !== 'heaven') return null;
  return (
    <>
      <div class={`teacher${l.praise ? ' good' : ''}`} role="status">
        <b lang="zh-Hans">师</b>
        <div><p key={l.praise || l.say}>{l.praise || l.say}</p><small>{l.name}, step {l.step} of {l.of}</small></div>
      </div>
      {l.ghost && !l.praise && <GhostThumb kind={l.ghost} key={l.ghost + l.step} />}
    </>
  );
}

/** Two rings of arrows: elements that feed each other run round the edge, elements that break each other cross the middle. */
function Cycles() {
  const at = (i: number, r: number): [number, number] => [100 + Math.sin((i * 2 * Math.PI) / 5) * r, 100 - Math.cos((i * 2 * Math.PI) / 5) * r];
  const line = (a: number, b: number): string => {
    const [x0, y0] = at(a, 72), [x1, y1] = at(b, 72), d = Math.hypot(x1 - x0, y1 - y0), k = 21 / d;
    return `M${x0 + (x1 - x0) * k} ${y0 + (y1 - y0) * k}L${x1 - (x1 - x0) * k} ${y1 - (y1 - y0) * k}`;
  };
  return (
    <svg class="cycles" viewBox="0 0 200 200" role="img" aria-label="Wood feeds fire, fire feeds earth, earth feeds metal, metal feeds water, water feeds wood. Each element breaks the one after the next.">
      <defs>{['feeds', 'breaks'].map((k) => <marker key={k} id={`tip-${k}`} class={k} viewBox="0 0 6 6" refX="5" refY="3" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L6 3L0 6z" /></marker>)}</defs>
      {ELEMS.map((_, i) => <path key={`f${i}`} class="feeds" d={line(i, (i + 1) % 5)} marker-end="url(#tip-feeds)" />)}
      {ELEMS.map((_, i) => <path key={`b${i}`} class="breaks" d={line(i, (i + 2) % 5)} marker-end="url(#tip-breaks)" />)}
      {ELEMS.map((e, i) => { const [x, y] = at(i, 72); return <g key={e} class={e}><circle cx={x} cy={y} r="17" /><text x={x} y={y + 1} lang="zh-Hans">{ELEM_CN[e]}</text></g>; })}
    </svg>
  );
}

const WORD: Readonly<Record<Elem, string>> = { wood: 'Wood', fire: 'Fire', earth: 'Earth', metal: 'Metal', water: 'Water' };

function Handbook() {
  return (
    <div class="handbook">
      <h2>Handbook</h2>
      <details><summary>Controls</summary>
        <ul>
          <li><b>Drag</b> to walk, <b>tap</b> to dash.</li>
          <li><b>Press the brush</b>, then draw a rune or tap one. Lift for the next rune.</li>
          <li><b>Hold</b> at the end of a rune to gather force. <b>Drag</b> to paint the path. <b>Let go</b> to strike.</li>
          <li><b>Long press on the brush</b> repeats your last technique. Drag from there to aim it.</li>
          <li><b>Golden seal</b> above the brush: become one with heaven.</li>
        </ul>
      </details>
      <details><summary>Opening, flow and close</summary>
        <p>The first movement is the opening. It decides what your strike looks like. The second is the flow, and it changes how the opening moves: it may split, come back or circle you. The third is the close. It adds something at the end, such as a last blow or a pool of venom.</p>
        <p>The same three movements in another order make another technique, so it pays to swap them around on the pause page.</p>
      </details>
      <details><summary>The five elements</summary>
        <Cycles />
        <p>Follow the <b class="feeds">green arrows</b> from one movement to the next for more damage. Follow the <b class="breaks">white arrows</b> for more critical hits.</p>
      </details>
      <details><summary>Force and guardians</summary>
        <p>Each layer costs a little qi and adds damage and size. At the ninth layer the element of your first rune decides which guardian joins the strike.</p>
        <ul>{ELEMS.map((e) => <li key={e}><b>{WORD[e]}</b> {GUARDIANS[e].name} <em lang="zh-Hans">{GUARDIANS[e].cn}</em></li>)}</ul>
      </details>
      <details><summary>Qi, meridians and realms</summary>
        <p>Every run earns true qi, also a run that you lose. Spend it on the body map to open acupoints. Each one gives a small bonus for good, and enough of them raise your realm. A higher realm lets you chain three runes and hold more techniques.</p>
        <p>Elites and bosses drop manual pages. Pages teach new movements on the Movements page.</p>
      </details>
    </div>
  );
}

export function Lessons() {
  const left = LESSONS.filter((l) => !lessonDone(l.id)).length;
  return (
    <main class="screen lessons">
      <Head title="Lessons" cn="学" onBack={() => (screen.value = 'title')} />
      <div class="scroll">
        <p class="lead">{left ? `Each lesson takes about a minute. The first time, it pays ${LESSON_QI} true qi.` : 'You have learned them all. Come back whenever you like.'}</p>
        <ol class="lesson-list">
          {LESSONS.map((l, i) => {
            const ok = lessonDone(l.id), next = !ok && LESSONS.slice(0, i).every((x) => lessonDone(x.id));
            return (
              <li key={l.id}>
                <button type="button" class={`lesson-row${ok ? ' ok' : ''}${next ? ' next' : ''}`} onClick={() => { game.click(); void game.start('lesson', l.id); }}>
                  <b lang="zh-Hans">{l.cn}</b><span>{l.name}<small>{l.text}</small></span>{ok && <Icon id="check" size={26} />}
                </button>
              </li>
            );
          })}
        </ol>
        <Handbook />
      </div>
    </main>
  );
}
