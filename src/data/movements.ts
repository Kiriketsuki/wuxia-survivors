/** The 30 movements. Each one can open a technique, change it, or close it. */

export const MOVE_IDS = [
  'thrust', 'slash', 'rain', 'orbit', 'dart', 'tiger',
  'plum', 'bamboo', 'serpent', 'crane', 'wind', 'lotus',
  'frost', 'taichi', 'mirror', 'guqin', 'shadow', 'drunk',
  'flame', 'dragon', 'thunder', 'blood', 'leopard', 'palms',
  'mountain', 'quake', 'bell', 'lion', 'dipper', 'whirl',
] as const;
export type MoveId = (typeof MOVE_IDS)[number];

export type Elem = 'metal' | 'wood' | 'water' | 'fire' | 'earth';
export const ELEMS: readonly Elem[] = ['wood', 'fire', 'earth', 'metal', 'water'];
export const ELEM_CN: Readonly<Record<Elem, string>> = { metal: '金', wood: '木', water: '水', fire: '火', earth: '土' };

export type PaletteId =
  | 'metal' | 'wood' | 'water' | 'fire' | 'earth' | 'gold' | 'thunder' | 'blood' | 'poison'
  | 'plum' | 'lotus' | 'moon' | 'wine' | 'shadow' | 'ink' | 'danger';

export interface Part {
  /** Word that this part adds to the technique name. */
  readonly en: string;
  readonly cn: string;
  /** What the player reads on a card. */
  readonly text: string;
}

export interface Movement {
  readonly id: MoveId;
  readonly name: string;
  /** One character. It is the icon of the movement. */
  readonly seal: string;
  readonly elem: Elem;
  readonly palette: PaletteId;
  /** 0 is known from the start. Higher tiers cost more manual pages. */
  readonly tier: 0 | 1 | 2 | 3;
  readonly open: Part;
  readonly flow: Part;
  readonly close: Part;
}

type Row = readonly [
  MoveId, string, string, Elem, PaletteId, 0 | 1 | 2 | 3,
  readonly [string, string, string], readonly [string, string, string], readonly [string, string, string],
];

const ROWS: readonly Row[] = [
  ['thrust', 'Piercing Thrust', '刺', 'metal', 'metal', 0,
    ['Piercing Sword', '贯虹', 'A lance of sword qi runs through every foe in a line.'],
    ['Piercing', '穿云', 'It passes through everything, ignores armour and reaches further.'],
    ['Seals the Throat', '封喉', 'Foes left with little life die at once.']],
  ['slash', 'Crescent Slash', '斩', 'metal', 'metal', 0,
    ['Crescent Moon', '残月', 'A wide arc of steel cuts the foes in front.'],
    ['Crossing', '交斩', 'Two lighter copies cross it at an angle.'],
    ['Parts the River', '断水', 'It ends with a crescent cut at the nearest foe.']],
  ['rain', 'Sword Rain', '雨', 'metal', 'metal', 1,
    ['Sword Rain', '剑雨', 'Great swords fall on foes around you.'],
    ['Falling', '天降', 'It strikes three foes anywhere in sight, from above.'],
    ['Calls the Rain', '唤雨', 'Hits can call a falling sword on the foe.']],
  ['orbit', 'Flying Swords', '御', 'metal', 'metal', 1,
    ['Flying Swords', '御剑', 'Three swords circle you and cut what comes near.'],
    ['Circling', '环身', 'It turns round you instead of flying away.'],
    ['Rallies the Blades', '归鞘', 'Kills can add a sword that circles you for a while.']],
  ['dart', 'Willow Leaf Darts', '镖', 'metal', 'metal', 0,
    ['Willow Darts', '柳叶', 'Quick darts turn in flight to find their mark.'],
    ['Seeking', '追魂', 'It hunts the nearest foe.'],
    ['Scatters Leaves', '飞叶', 'It ends by throwing three seeking darts.']],
  ['tiger', 'Tiger Claw', '虎', 'metal', 'gold', 2,
    ['White Tiger', '白虎', 'Claws tear one spot open and make foes bleed.'],
    ['Threefold', '三叠', 'It strikes three times in quick order.'],
    ['Rends the Flesh', '裂爪', 'Hits leave bleeding wounds that stack.']],
  ['plum', 'Plum Blossom Burst', '梅', 'wood', 'plum', 0,
    ['Plum Blossom', '梅花', 'A blossom bursts round you and throws five petals.'],
    ['Five Petal', '五瓣', 'It opens in five directions at once.'],
    ['Scatters Petals', '落英', 'Hits can burst into sharp petals.']],
  ['bamboo', 'Bamboo Spears', '竹', 'wood', 'wood', 1,
    ['Bamboo Grove', '翠竹', 'Spears of bamboo march out of the ground.'],
    ['Sprouting', '破土', 'Bamboo shoots up along its path.'],
    ['Raises the Grove', '成林', 'It ends with a stand of bamboo spears.']],
  ['serpent', 'Serpent Strike', '蛇', 'wood', 'poison', 1,
    ['Jade Serpent', '碧蛇', 'Two spirit snakes hunt foes and poison them.'],
    ['Coiling', '盘蛇', 'It weaves from side to side and poisons.'],
    ['Breathes Venom', '吐毒', 'Kills leave a cloud of venom.']],
  ['crane', 'Crane Wings', '鹤', 'wood', 'moon', 2,
    ['White Crane', '白鹤', 'Two cranes sweep out and fly back to you.'],
    ['Returning', '回翔', 'It comes back and strikes a second time.'],
    ['Drops a Feather', '落羽', 'It ends with a crane that heals you a little.']],
  ['wind', 'Riding Wind', '风', 'wood', 'wood', 1,
    ['Long Wind', '长风', 'A twister wanders through the crowd.'],
    ['Howling', '狂风', 'It grows wider, lasts longer and pushes foes.'],
    ['Stirs the Storm', '起澜', 'It ends with a small twister.']],
  ['lotus', 'Lotus Bloom', '莲', 'wood', 'lotus', 2,
    ['Green Lotus', '青莲', 'A lotus opens under your foes, then bursts.'],
    ['Blooming', '绽放', 'It starts small and swells in size and force.'],
    ['Opens the Lotus', '生莲', 'It ends with a lotus that bursts.']],
  ['frost', 'Frost Palm', '寒', 'water', 'water', 0,
    ['Frost Palm', '寒冰', 'A ring of ice bursts from you and chills foes.'],
    ['Frozen', '凝霜', 'It chills. Three chills freeze a foe solid.'],
    ['Shatters Jade', '碎玉', 'Chilled foes shatter into ice when they die.']],
  ['taichi', 'Supreme Circle', '极', 'water', 'moon', 3,
    ['Supreme Circle', '太极', 'A vortex of yin and yang holds foes, then snaps shut.'],
    ['Drawing', '纳川', 'It pulls foes in.'],
    ['Returns to Origin', '归元', 'It ends by drawing foes into one point.']],
  ['mirror', 'Mirror Moon', '镜', 'water', 'moon', 3,
    ['Mirror Moon', '镜月', 'A moon mirror shatters into eight shards.'],
    ['Mirrored', '双影', 'A twin of it strikes behind you.'],
    ['Rises Again', '再临', 'The whole technique can cast a second time.']],
  ['guqin', 'Seven String Wave', '琴', 'water', 'water', 1,
    ['Seven Strings', '七弦', 'Three waves of sound roll forward.'],
    ['Resonant', '回响', 'It rings with small waves as it moves.'],
    ['Leaves a Note', '余音', 'It ends with rings of sound.']],
  ['shadow', 'Shadow Step', '影', 'water', 'shadow', 1,
    ['Night Shadow', '夜影', 'Your shadow cuts a line through the crowd, then cuts back.'],
    ['Echoing', '残影', 'An afterimage repeats it a moment later.'],
    ['Kills from the Dark', '暗杀', 'Kills send a shadow at another foe.']],
  ['drunk', 'Drunken Gourd', '醉', 'water', 'wine', 2,
    ['Drunken Immortal', '醉仙', 'A thrown gourd bursts into wine that slows and stings.'],
    ['Reeling', '醉步', 'It flies anywhere it likes. Damage swings from weak to savage.'],
    ['Spills the Wine', '倾酒', 'It ends with a pool of wine that slows foes.']],
  ['flame', 'Blazing Palm', '炎', 'fire', 'fire', 0,
    ['Blazing Palm', '烈焰', 'A palm of fire fills the space in front of you.'],
    ['Burning', '焚心', 'It sets foes on fire.'],
    ['Lights the Plain', '燎原', 'Hits burn. Burning foes explode when they die.']],
  ['dragon', 'Rising Dragon', '龙', 'fire', 'gold', 3,
    ['Dragon', '升龙', 'A golden dragon tears across the field.'],
    ['Surging', '游龙', 'It gains force with each foe it strikes.'],
    ['Wakes the Dragon', '摆尾', 'It ends by loosing a small dragon.']],
  ['thunder', 'Thunder Finger', '雷', 'fire', 'thunder', 2,
    ['Thunder Finger', '惊雷', 'Lightning strikes a foe and leaps to three more.'],
    ['Chaining', '连霆', 'Hits leap to two foes nearby.'],
    ['Calls Down Thunder', '天罚', 'Hits can call lightning.']],
  ['blood', 'Blood Art', '血', 'fire', 'blood', 2,
    ['Blood Blade', '血刃', 'You pay life for two crossing cuts that give life back.'],
    ['Blood Fed', '饮血', 'Far more damage. It costs a little life and heals on hits.'],
    ['Takes Its Price', '夺命', 'Kills burst in blood and heal you.']],
  ['leopard', 'Leopard Rush', '豹', 'fire', 'fire', 1,
    ['Leopard', '疾豹', 'A spirit leopard pounces and strikes three times.'],
    ['Swift', '疾影', 'It comes back much sooner and moves faster.'],
    ['Runs Down the Wind', '追风', 'Each kill shortens the wait for this technique.']],
  ['palms', 'Thousand Palms', '千', 'fire', 'gold', 2,
    ['Thousand Palms', '千掌', 'A storm of palm strikes hits five times.'],
    ['Manifold', '千重', 'Three more copies scatter around it.'],
    ['Strikes Without End', '连环', 'It ends with five palm strikes.']],
  ['mountain', 'Mountain Palm', '山', 'earth', 'gold', 3,
    ['Mountain Palm', '镇岳', 'A giant palm falls from heaven on the thickest crowd.'],
    ['Crushing', '撼岳', 'Huge and heavy. It hits harder but comes slower.'],
    ['Fells the Peak', '崩山', 'It ends with a falling palm.']],
  ['quake', 'Earthshaker', '震', 'earth', 'earth', 0,
    ['Earthshaker', '震地', 'A stomp cracks the ground and staggers foes.'],
    ['Staggering', '裂地', 'It stuns what it hits.'],
    ['Splits the Earth', '地裂', 'It ends with a stunning shock through the ground.']],
  ['bell', 'Golden Bell', '钟', 'earth', 'gold', 2,
    ['Golden Bell', '金钟', 'A bell shields you, burns what touches it, then bursts.'],
    ['Warding', '护体', 'Each cast shields you. It breaks enemy bolts.'],
    ['Rings the Bell', '钟鸣', 'It ends with a shield and a ring that pushes foes.']],
  ['lion', 'Lion Roar', '狮', 'earth', 'gold', 1,
    ['Lion Roar', '狮吼', 'Three rings of sound throw foes back and weaken them.'],
    ['Routing', '惊魂', 'Foes it hits fly back, flee and take more damage.'],
    ['Shakes the Sky', '震天', 'It ends with a roar that throws foes back.']],
  ['dipper', 'Seven Stars', '斗', 'earth', 'moon', 3,
    ['Seven Stars', '七星', 'Seven stars fall in the shape of the northern ladle.'],
    ['Sevenfold', '北斗', 'Every seventh hit lands with the weight of a star.'],
    ['Drops a Star', '星陨', 'Hits mark foes. The seventh mark calls a star.']],
  ['whirl', 'Whirling Kick', '旋', 'earth', 'earth', 0,
    ['Whirlwind', '旋风', 'A full spin strikes everything around you twice.'],
    ['Spiralling', '回旋', 'It winds outward and strikes more often.'],
    ['Turns the Wheel', '轮转', 'It ends with a spinning ring of blades.']],
];

const part = ([en, cn, text]: readonly [string, string, string]): Part => ({ en, cn, text });

export const MOVES: Readonly<Record<MoveId, Movement>> = Object.fromEntries(
  ROWS.map(([id, name, seal, elem, palette, tier, o, f, c]) => [
    id, { id, name, seal, elem, palette, tier, open: part(o), flow: part(f), close: part(c) },
  ]),
) as unknown as Record<MoveId, Movement>;

export const STARTERS: readonly MoveId[] = MOVE_IDS.filter((id) => MOVES[id].tier === 0);
/** Manual pages that each tier costs. */
export const PAGE_COST: readonly number[] = [0, 4, 9, 16];

const FEEDS: Readonly<Record<Elem, Elem>> = { wood: 'fire', fire: 'earth', earth: 'metal', metal: 'water', water: 'wood' };
const BREAKS: Readonly<Record<Elem, Elem>> = { wood: 'earth', earth: 'water', water: 'fire', fire: 'metal', metal: 'wood' };

export type Bond = 'feeds' | 'breaks' | 'same' | 'none';
/** How the element of one movement acts on the next. */
export const bond = (a: Elem, b: Elem): Bond =>
  a === b ? 'same' : FEEDS[a] === b ? 'feeds' : BREAKS[a] === b ? 'breaks' : 'none';
