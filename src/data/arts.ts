import type { MoveId } from './movements.ts';

/** Secret arts: exact chains with a name of their own and extra force. */
export interface SecretArt {
  readonly name: string;
  readonly cn: string;
  readonly parts: readonly [MoveId, MoveId, MoveId];
  readonly hint: string;
}

const A = (name: string, cn: string, a: MoveId, b: MoveId, c: MoveId, hint: string): SecretArt => ({ name, cn, parts: [a, b, c], hint });

export const ARTS: readonly SecretArt[] = [
  A('Storm Dragon Crosses the Sky', '风雷龙行', 'dragon', 'wind', 'thunder', 'A dragon needs weather.'),
  A('Five Peaks Kneel', '五岳伏魔', 'mountain', 'quake', 'lion', 'Stone falls, stone splits, stone speaks.'),
  A('Ten Thousand Swords Bow', '万剑来朝', 'rain', 'orbit', 'dipper', 'Swords from the sky turn to the north.'),
  A('Moonlit Frost Song', '霜月琴心', 'frost', 'guqin', 'mirror', 'Cold strings under a double moon.'),
  A('Red Lotus Fire', '红莲业火', 'flame', 'lotus', 'blood', 'Fire flowers, and someone pays.'),
  A('Heaven and Earth Turn', '天地回旋', 'taichi', 'wind', 'whirl', 'The circle, the gale, the wheel.'),
  A('Ten Steps, One Kill', '十步一杀', 'shadow', 'leopard', 'thrust', 'Dark, quick, and at the throat.'),
  A('Diamond Body', '金刚伏魔', 'bell', 'lion', 'mountain', 'A bell with a roar inside, under a peak.'),
  A('Plum in the Snow', '踏雪寻梅', 'plum', 'rain', 'frost', 'The blossom that falls as winter falls.'),
  A('Black Tortoise Coils', '玄武盘踞', 'serpent', 'frost', 'taichi', 'The snake of the cold north returns to the circle.'),
  A('Dragon and Tiger Meet', '龙虎风云', 'tiger', 'dragon', 'quake', 'White claw, golden scale, broken ground.'),
  A('Crane Song Beyond the Clouds', '鹤鸣九霄', 'crane', 'guqin', 'wind', 'White wings, a string, the open air.'),
  A('Eight Immortals Drink', '醉八仙', 'drunk', 'flame', 'palms', 'Wine, a spark, and too many hands.'),
  A('Nine Heavens Tribulation', '九天雷劫', 'thunder', 'dipper', 'rain', 'Lightning counts to seven, then the sky falls.'),
  A('Thousand Hands, One Heart', '千手一心', 'palms', 'mirror', 'mountain', 'Many palms, their twins, and the last great one.'),
  A('Flower in the Mirror', '镜花水月', 'mirror', 'plum', 'frost', 'Glass, petals, still water.'),
  A('Sword Array of Yin and Yang', '两仪剑阵', 'orbit', 'taichi', 'bell', 'Circling steel that draws in and guards.'),
  A('Blood Lotus Devours', '血莲噬心', 'blood', 'serpent', 'lotus', 'Paid in red, coiled in green, opened in pink.'),
  A('Bamboo Sea in a Storm', '竹海听涛', 'bamboo', 'wind', 'slash', 'The grove, the gale, the cut.'),
  A('Autumn Wind Sweeps the Leaves', '秋风扫叶', 'whirl', 'wind', 'dart', 'Spin, blow, scatter.'),
  A('Sky Full of Flowers', '漫天花雨', 'dart', 'palms', 'plum', 'Too many darts, all in bloom.'),
  A('Last Song of Guangling', '广陵绝响', 'guqin', 'shadow', 'thrust', 'A song, its ghost, and a blade.'),
  A('Thunder Wakes the Mountain', '雷动山河', 'lion', 'quake', 'thunder', 'A roar that shakes the ground until the sky answers.'),
  A('The Ladle Turns', '斗转星移', 'dipper', 'frost', 'dragon', 'Cold stars that wake something golden.'),
];

const byKey = new Map(ARTS.map((a) => [a.parts.join('>'), a]));
export const findArt = (parts: readonly MoveId[]): SecretArt | undefined => byKey.get(parts.join('>'));
