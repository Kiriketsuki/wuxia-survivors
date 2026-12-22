# Wuxia Survivors design

A survivors-like for one thumb in portrait mode on Android. The hero attacks alone. The player moves, builds techniques from movements, and draws runes to cast.

## Pillars

1. **Mix movements.** 30 movements combine into techniques of up to three parts. Every order gives a different technique.
2. **Draw, hold, paint, let go.** Each movement has a one-stroke rune. One gesture draws it, gathers force and paints the path of the strike.
3. **Open meridians.** Runs earn true qi. True qi opens acupoints on 12 principal meridians and 8 extraordinary vessels.
4. **Spectacle in the effects.** Characters stay plain. Blender renders every fight effect.

## Controls, one thumb

| Gesture | Action |
|---|---|
| Drag anywhere | Move. The stick appears under the thumb. |
| Short tap | Lightness dash in the facing direction. It gives a moment of safety. |
| Brush button, bottom corner | Time slows. Draw one to three runes, or tap them on the page. Tap the last seal to take it back. |
| Hold still after a rune | The rune locks and force gathers. The thumb now owns a brush tip on the ground. |
| Drag while holding | The tip moves 2.1 times as far as the thumb and paints the path. |
| Lift | The technique leaves. Without a path it finds its own target. |
| Long press on the brush button | Repeats the last chain. The same thumb paints the path. |
| Golden seal above the brush | One with Heaven |

All menus put their main buttons in the lower half of the screen. Settings can move the brush button to the left corner.

## Techniques

A technique has three positions.

| Position | Chinese | Meaning |
|---|---|---|
| Opening | 起 | The delivery. It decides the shape of the attack. |
| Flow | 承 | The change. It bends, splits, speeds up or multiplies the opening. |
| Close | 合 | The finish. It decides what happens on a hit, a kill or at the end. |

Any movement can fill any position, so 30 movements give 27,000 full techniques.

The five elements decide harmony. Wood feeds fire, fire feeds earth, earth feeds metal, metal feeds water, water feeds wood. A step along this cycle adds power. Wood breaks earth, earth breaks water, water breaks fire, fire breaks metal, metal breaks wood. A step along that cycle adds critical force.

Each opening gives one more strike at rank 3 and at rank 5. A new flow or close must have a rule for shots, strikes and zones (`src/sim/flows.ts`), and one for Flying Swords, which already circle the hero.

## Runes

The recogniser compares strokes in order and keeps their rotation. All 30 shapes together reach 98% with normal hand noise. A test guards 97%, so check a new shape against the others first.

Nobody has to know the shapes. `src/rune/guide.ts` foresees how an unfinished stroke may go on and draws the rest of up to four runes from the thumb. After a third of a stroke the right rune is always among them. The idea is OctoPocus by Bau and Mackay, 2008.

- A thumb that rests 0.24 seconds locks the rune. When a longer rune starts in the same way, it takes 0.46 seconds, and a label shows what would lock.
- When most of a rune is there and nothing else fits, the brush finishes it.
- A thumb that rests for a moment and drags on at once also counts. The part up to the rest is the rune, and the part after it is the path.
- A tap on the page writes a rune with a low score, so it is weaker than a drawn one.

## Force

A drawn chain costs 20, 36 or 48 qi. Each layer after the first adds 6 qi, 4.5% size and more damage. The ninth layer hits 3.2 times as hard as the first and costs twice the qi of a full chain. A cast from the first layer hits about five times as hard as the same technique on its own. Clean strokes, a chain that was not drawn in the last minute, and the level of the hero add to that.

At the ninth layer the element of the opening wakes its guardian.

| Element | Guardian | Blow |
|---|---|---|
| Wood | Azure Dragon | A long dragon bends along the path, draws foes in and heals the hero |
| Fire | Vermilion Bird | A bird of fire flies the path and leaves explosions |
| Earth | Golden Giant | Three giant palms fall along the path |
| Metal | River of Swords | Sixty swords stream along the path, and a great one falls at its end |
| Water | Black Tide | A wave pushes foes along the path and freezes them |

## Painted paths

`src/sim/forms.ts` says how each of the 30 openings follows a path. Most of them repeat their strike along it. Others travel it: swords, darts, cranes, the twister, the vortex, the bell and the dragon.

`src/sim/strands.ts` turns the painted path into the lines that the technique takes, and the screen shows the same lines while the player still paints. So a flow has a second rule here, next to its rule for plain casts.

| Flow | What it does to the path |
|---|---|
| Five Petal | Five paths in a star round the hero |
| Circling | Three paths, one after the other, round the hero |
| Crossing | Two lighter paths fork off |
| Mirrored | A second path on the other side of the hero |
| Manifold | Three thinner paths beside it |
| Falling | Three tracks that land at once |
| Threefold, Echoing, Returning | The path runs again, as an afterimage or backwards |
| Coiling, Spiralling, Reeling | It weaves, winds in loops or staggers |
| Blooming | Strikes grow from start to end |
| Seeking | It bends towards foes beside it |

A path longer than 9 units spreads its force, and circles on one spot count less each time.

## Strokes that stay

A painted path keeps its colour on the ground for 14 seconds, up to six at once. When a path of another element comes within 1.25 units, the stroke bursts from the crossing to both ends, and each stroke that touches it follows. The feeding cycle adds 50% damage, the breaking cycle adds critical force. While the player paints, strokes that would burst glow.

## One with Heaven

Kills and casts fill harmony, about once in 70 seconds. The hero then paints for seven seconds. Foes keep 12% of their speed, and the renderer shows the night as ink on rice paper. Each stroke takes the next element of the feeding cycle. When the time is over, all marks burst, and a full circle of five strokes adds a blow to the whole field. A boss takes a fifth of this damage.

Runes and painting do 30 to 45% of all damage in the hands of a middling bot.

## Lessons

`src/app/lessons.ts` holds the lessons as data: what the master says, which gesture the ghost thumb shows, how the field looks and when a step is done. `src/app/school.ts` runs them. A new player starts with the first one. Each pays 25 true qi once.

## Progression

| Step | Source | Gives |
|---|---|---|
| Inside a run | Insight orbs | Movements, ranks and inner arts |
| True qi | Every run, also a lost one | Acupoints. Each open point makes the next one dearer. |
| Manual pages | Elites, bosses and wins | New movements |
| Realms | 8, 20, 36, 56, 78 and 100 open points | Longer rune chains, more technique slots, rerolls |
| Heroes | 6, 14, 26 and 40 open points | Five heroes, one for each element |
| Trials | A win on the highest step | Harder foes and more true qi |

Targets, measured with `npm run balance` and a bot of middling skill: a new save wins stage 1 in 40 to 50% of runs, and in about 30% without gathered force. All 100 points take 45 to 60 runs. A boss fight lasts 25 to 70 seconds, and a boss loses patience after 75.

## What must stay visible

The player's own effects fill the screen late in a run. The renderer draws four things again on top of them: the hero, the borders of danger marks, enemy bolts, and numbers. Effects thin out over the hero.

## Movements

| # | id | Name | Seal | Element | Family | Main effect | Extra effect |
|---|---|---|---|---|---|---|---|
| 1 | thrust | Piercing Thrust | 刺 | metal | sword | thrust | |
| 2 | slash | Crescent Slash | 斩 | metal | sword | slash | |
| 3 | rain | Sword Rain | 雨 | metal | sword | swordfall | |
| 4 | orbit | Flying Swords | 御 | metal | sword | flysword | |
| 5 | dart | Willow Leaf Darts | 镖 | metal | sword | dart | |
| 6 | tiger | Tiger Claw | 虎 | metal | beast | tiger | |
| 7 | plum | Plum Blossom Burst | 梅 | wood | nature | plum | petal |
| 8 | bamboo | Bamboo Spears | 竹 | wood | nature | bamboo | |
| 9 | serpent | Serpent Strike | 蛇 | wood | beast | serpent | venom |
| 10 | crane | Crane Wings | 鹤 | wood | beast | crane | |
| 11 | wind | Riding Wind | 风 | wood | step | tornado | |
| 12 | lotus | Lotus Bloom | 莲 | wood | nature | lotus | |
| 13 | frost | Frost Palm | 寒 | water | palm | frost | |
| 14 | taichi | Supreme Circle | 极 | water | palm | taichi | |
| 15 | mirror | Mirror Moon | 镜 | water | qi | mirror | |
| 16 | guqin | Seven String Wave | 琴 | water | nature | guqin | |
| 17 | shadow | Shadow Step | 影 | water | step | shadow | |
| 18 | drunk | Drunken Gourd | 醉 | water | step | wine | gourd |
| 19 | flame | Blazing Palm | 炎 | fire | palm | flame | |
| 20 | dragon | Rising Dragon | 龙 | fire | beast | dragon | |
| 21 | thunder | Thunder Finger | 雷 | fire | qi | thunder | |
| 22 | blood | Blood Art | 血 | fire | qi | blood | |
| 23 | leopard | Leopard Rush | 豹 | fire | beast | leopard | |
| 24 | palms | Thousand Palms | 千 | fire | palm | palms | palmshot |
| 25 | mountain | Mountain Palm | 山 | earth | palm | mountain | |
| 26 | quake | Earthshaker | 震 | earth | step | quake | |
| 27 | bell | Golden Bell | 钟 | earth | qi | bell | bellbreak |
| 28 | lion | Lion Roar | 狮 | earth | qi | roar | |
| 29 | dipper | Seven Stars | 斗 | earth | nature | star | |
| 30 | whirl | Whirling Kick | 旋 | earth | step | whirl | |

## Art direction: ink and light

The world is an ink painting at night. The ground is dark, green-grey and quiet, about RGB 50, 60, 60. Characters are small, plain and readable.

Fight effects are strokes of a brush that catch fire with qi. Each effect mixes two things.

- **Ink.** Dark, dry brush strokes with split bristles give the effect a body.
- **Light.** A white hot core, a clear mid colour and a thin haze give it power.

The world unit is about one metre. A hero is 1.7 units tall. The phone shows 12 units across. The camera looks down at 53 degrees, so a ground circle squashes to 0.8 of its height.

## Effect pipeline

`tools/vfx/wx.py` is the kit. `tools/vfx/fx.py <id>` renders one effect in Blender, packs it to `public/fx/<id>.webp`, and writes a contact sheet to `build/vfx/<id>/sheet.png`. The contact sheet uses the same colour formula as the game.

- `view="top"` looks straight down. The game rotates these effects to the aim direction and squashes them onto the ground. Use it for anything that has a direction.
- `view="tilt"` uses the game camera. The game never rotates these. Use it for anything that stands up from the ground.
- `anchor` sets the camera, so it is the origin of the scene. `place` in META moves the point that the game puts on the target, when the picture reads better off its origin.
- A one-shot effect starts fast, peaks in the first third, and ends at nothing.
- A loop has no visible seam. `t` never reaches 1 in a loop, so any motion must repeat with period 1.

The reference is `tools/vfx/effects/slash.py`.

## Sprite sheets

Characters, props and grounds are colour images, not energy sheets. `tools/art/` holds their Blender scripts. They land in `public/art/` with a JSON map.

```json
{ "image": "chars.webp", "w": 2048, "h": 1536,
  "sprites": { "shen": { "x": 0, "y": 0, "w": 160, "h": 176, "n": 8, "fps": 12, "span": 2.6, "anchor": [0.5, 0.12] } } }
```

Frames of one sprite sit side by side in one row from x. `span` is the frame width in world units. `anchor` is the ground contact point as a fraction from the bottom left.

## Effect list

The table holds the packed values. Size is width x height in pixels. Span is the width in world units. Anchor is the point that sits on the hero or the target, as a fraction from the bottom left.

### Metal

| id | view | size | frames | span | anchor | palette | Brief |
|---|---|---|---|---|---|---|---|
| thrust | top | 512x192 | 18 | 9 | .1,.5 | metal | A lance of sword qi stabs along +x. Needle core, ribbons that corkscrew round the axis, two or three cone shock rings, an ink stroke below, a burst at the tip. |
| swordfall | tilt | 256x384 | 22 | 3.6 | .5,.16 | metal | A great jian of light falls from above and buries its tip. Impact ring, ground cracks, the sword stands and hums, then breaks into rising motes. |
| flysword | top | 256x96 | 12 loop | 3.2 | .62,.5 | metal | A flying jian that points to +x with a bright edge and a long streaming qi wake behind it. |
| dart | top | 192x64 | 8 loop | 2.2 | .7,.5 | metal | A slim willow leaf dart that points to +x. Spinning glint, thin twin trail. |
| tiger | top | 384x384 | 20 | 7 | .5,.5 | gold | The White Tiger strikes. Four parallel claw rips tear across, jagged and deep, with a flash of a spirit tiger face or paw behind them. |

### Wood

| id | view | size | frames | span | anchor | palette | Brief |
|---|---|---|---|---|---|---|---|
| plum | top | 384x384 | 26 | 7.4 | .5,.5 | plum | A plum blossom of five round petals bursts open. Petals whirl outwards and thin to nothing. Stamen sparks, a soft ring. |
| petal | top | 96x96 | 12 loop | 1.3 | .5,.5 | plum | One small five-petal blossom that spins as a projectile. |
| bamboo | tilt | 320x384 | 28 | 6.1 | .5,.22 | wood | A cluster of seven to nine cut bamboo spears erupts, jointed and sharp, with leaves. They glow, then split into splinters. |
| serpent | top | 384x160 | 16 loop | 5.5 | .7,.5 | poison | A spirit snake slithers towards +x. Scaled body, clear head with fangs, venom drips and mist. |
| venom | top | 256x256 | 16 loop | 4 | .5,.5 | poison | A low rolling poison cloud with slow bubbles. Dark body, sickly light. |
| crane | top | 320x320 | 16 loop | 5.85 | .55,.5 | moon | A spirit crane seen from above flies to +x. Long neck, great feathered wings that beat, trailing feathers. |
| tornado | tilt | 256x384 | 16 loop | 4.65 | .5,.12 | wood | A twister of wind ribbons, narrow at the ground and wide at the top, with leaves and dust. |
| lotus | tilt | 384x384 | 32 | 7.2 | .5,.42 | lotus | A lotus of light opens three layers of petals, holds one beat, then detonates in a ring with loose petals. |

### Water

| id | view | size | frames | span | anchor | palette | Brief |
|---|---|---|---|---|---|---|---|
| frost | top | 384x384 | 26 | 8.4 | .5,.5 | water | An ice nova. Crystal spikes race outwards, frost ferns spread between them, a cold ring passes, shards fly. |
| taichi | top | 384x384 | 24 loop | 6.7 | .5,.5 | moon | A yin yang vortex makes one full turn. One half is ink, one half is light. Flowing brush ribbons and the eight trigrams circle it. |
| mirror | tilt | 320x320 | 26 | 5.7 | .5,.4 | moon | A full moon mirror rises, a crack runs across it, and it shatters into bright shards. |
| guqin | top | 384x384 | 22 | 8.4 | .14,.5 | water | Seven strings of light snap taut and ring. Fan-shaped sound waves roll to +x with fine ripples. |
| shadow | top | 512x192 | 18 | 8 | .12,.5 | shadow | A black ink dash to +x. Three or four fading afterimages of a running swordsman, torn edges, violet rim. |
| wine | tilt | 320x320 | 26 | 5.8 | .5,.4 | wine | A gourd bursts on the ground. A crown of wine leaps up, droplets arc out, a shining puddle spreads. |
| gourd | top | 96x96 | 12 loop | 1.4 | .5,.5 | wine | A tumbling two-bulb gourd with a red cord that sheds drops. |

### Fire

| id | view | size | frames | span | anchor | palette | Brief |
|---|---|---|---|---|---|---|---|
| flame | top | 448x384 | 24 | 9.4 | .08,.5 | fire | A palm strike throws a cone of fire to +x. The front reads as five fingers for a moment. Curling flame tongues, embers, black smoke edges. |
| dragon | top | 640x320 | 30 | 14 | .06,.5 | gold | The hero effect. A Chinese dragon of golden fire bursts from the hand and flies to +x in a corkscrew. Horned head, open jaws, whiskers, mane, scaled body, claws. It dissolves into embers from the tail. |
| thunder | tilt | 256x448 | 18 | 4 | .5,.12 | thunder | Lightning strikes from the sky. A thick main bolt, forks, a ground flash with crawling arcs, one flicker. |
| blood | top | 384x384 | 24 | 7.8 | .3,.5 | blood | Two crimson crescents cross. Heavy liquid edges, droplets, a swirl of dark mist that pulls back to the centre. |
| leopard | top | 512x320 | 20 | 9.4 | .08,.5 | fire | A spirit leopard pounces to +x at great speed. Long body, rosette spots, speed lines, three fast slashes at the end. |
| palms | top | 448x320 | 26 | 8.4 | .06,.5 | gold | A storm of about fourteen palm prints of light flies to +x in a cone. Each has clear fingers and a small shock ring. |
| palmshot | top | 192x160 | 10 loop | 3 | .6,.5 | gold | One palm of qi flies to +x with an open hand and a streaming wake. |

### Earth

| id | view | size | frames | span | anchor | palette | Brief |
|---|---|---|---|---|---|---|---|
| mountain | tilt | 448x512 | 32 | 8 | .5,.3 | gold | The second hero effect. A giant golden palm falls from heaven and slams the ground. Crater ring, dust wall, rocks, and a palm print that glows and cools. |
| quake | top | 448x448 | 26 | 9 | .5,.5 | earth | A stomp. Glowing cracks race out in branching lines, slabs lift and drop, a dust ring rolls. |
| bell | tilt | 320x384 | 24 loop | 5.5 | .5,.2 | gold | A clear golden temple bell turns slowly round the hero. Raised bands, rows of brush characters, a bright rim. The hero must stay visible inside. |
| bellbreak | tilt | 384x384 | 20 | 7.6 | .5,.3 | gold | The same bell bursts into plates of light and a ring. |
| roar | top | 448x448 | 24 | 9 | .5,.5 | gold | A guardian lion face flashes with an open mouth. Three thick sound rings roll out with dust and rays. |
| star | tilt | 256x448 | 22 | 3.6 | .5,.14 | moon | A star falls on a straight beam. Four-point flare, ring, dust of light. |
| whirl | top | 384x384 | 22 | 7 | .5,.5 | earth | A full circle whirling kick. Spiral wind blades, a clear leading edge, dust pulled round. |

### Core

| id | view | size | frames | span | anchor | palette | Brief |
|---|---|---|---|---|---|---|---|
| hit | top | 160x160 | 10 | 2.2 | .5,.5 | metal | A small sharp hit. Star of needles, tiny ring. |
| crit | top | 256x256 | 14 | 4 | .5,.5 | gold | A heavy hit. Crossed cuts, ink splash, thick needles. |
| inkdeath | tilt | 192x192 | 16 | 3.2 | .5,.3 | ink | An enemy bursts into black ink. Splash crown, drops, a stain that fades. Little light. |
| boom | top | 320x320 | 22 | 6.6 | .5,.5 | fire | A round qi explosion. Flash, shock ring, curling smoke, embers. |
| runecircle | top | 512x512 | 32 loop | 8.4 | .5,.5 | gold | A formation circle on the ground. Eight trigrams, a ring of brush characters, two rings that turn opposite ways, fine lines. |
| castburst | tilt | 384x512 | 26 | 7.4 | .5,.2 | gold | The moment a rune becomes a technique. A pillar of light, rising brush strokes, a ring on the ground. |
| levelup | tilt | 256x448 | 26 | 4.2 | .5,.14 | gold | Two ribbons of qi spiral up round the hero with motes. |
| dash | top | 320x160 | 14 | 5 | .75,.5 | moon | A lightness dash to +x. Wind streaks, ink wisps, a small ring at the start. |
| aura | top | 256x256 | 24 loop | 4.1 | .5,.5 | danger | A slow turning ring of brush strokes below an elite enemy. |
| acupoint | top | 256x256 | 24 | 4.2 | .5,.5 | gold | A meridian point opens. A dot flares, rings pass, threads of qi spread like roots. |
| burn | tilt | 96x128 | 12 loop | 1.6 | .5,.15 | fire | Small flames that lick up round a burning enemy. |
| gather | top | 416x416 | 24 loop | 8.4 | .5,.5 | gold | Qi rushes in from all sides in winding streams while force gathers. |
| inkstroke | top | 176x128 | 12 loop | 2.7 | .5,.5 | gold | One chunk of a wide glowing brush stroke. Many of them make a painted path. |
| dragonhead | top | 384x336 | 14 loop | 6 | .42,.4 | gold | Head of the dragon that bends along a path. The neck ends at the anchor. |
| dragonbody | top | 176x176 | 12 loop | 2.5 | .5,.46 | gold | One ring of its body. The next ring covers its front, as roof tiles do. |
| dragontail | top | 256x144 | 12 loop | 4.1 | .86,.5 | gold | The taper that ends in a brush of flame. |
| phoenix | top | 512x448 | 16 loop | 10.2 | .6,.5 | fire | The Vermilion Bird, seen from above, with five burning tail plumes. |
| wave | top | 448x480 | 16 loop | 9.5 | .62,.5 | water | The Black Tide. A bowed crest with claws of foam and ink in its wake. |
| giant | tilt | 512x456 | 24 | 10.8 | .5,.185 | gold | The Golden Giant with fourteen arms and a burning wheel. He drives one palm down. |
| shard | top | 96x64 | 8 loop | 1.6 | .6,.5 | danger | An enemy bolt that flies to +x. Dangerous, dark centre, bright rim. |
