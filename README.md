<img src="public/art/icon_192.png" width="96" height="96" alt="">

# Wuxia Survivors

A survivors-like for one thumb, in portrait mode, for Android phones and browsers. The world is an ink painting at night. Characters stay plain, and Blender renders every fight effect.

- **30 movements** fill three positions: opening, flow and close. That gives 27,930 techniques, and all of them work.
- **Rune drawing.** Each movement has a one-stroke rune. Time slows, you draw up to three runes, and they fuse into one cast.
- **Meridians.** Runs earn true qi, which opens 100 real acupoints on 12 principal channels and 8 extraordinary vessels.
- 24 secret arts, 5 heroes, 3 stages with bosses, trial steps for later.

## Download

Get the newest [WuxiaSurvivors.apk](https://github.com/Kiriketsuki/wuxia-survivors/releases/latest/download/WuxiaSurvivors.apk) on your phone and open it. Android asks once whether your browser may install apps. The game needs Android 8 or newer and no permission except vibration. A newer version installs over the old one and keeps your progress.

## Play

| Gesture | Action |
|---|---|
| Drag anywhere | Move |
| Short tap | Dash. Nothing can hurt you while you dash. |
| Brush button, then draw | Cast a rune, or a chain of runes |

A keyboard works too: WASD or arrow keys, Space to dash, E to draw with the mouse, Escape to pause.

## Run it

```sh
npm install
npm run dev        # http://localhost:5273
npm run apk        # build/WuxiaSurvivors.apk, signed for side-loading
npm run apk -- --install   # also installs it on a connected phone
```

`npm run apk` needs the Android SDK (`ANDROID_HOME`) and a JDK.

## Check it

```sh
npm run check      # types
npm test           # rules, runes, saves, every technique
npm run e2e        # touch input in a real browser
npm run balance    # damage of openings, flows, closes and all chains, and campaign length
```

## Layout

| Path | Content |
|---|---|
| `src/data` | Movements, secret arts, meridians, heroes, foes, stages, palettes |
| `src/technique` | Turns one to three movements into a technique |
| `src/sim` | The fight. It has no browser code, so tests and bots run it in Node. |
| `src/rune` | Rune shapes and the stroke recogniser |
| `src/render` | WebGL 2 renderer: flipbooks, colour ramps, ground light, bloom |
| `src/meta` | Saves, meridians, rewards |
| `src/app`, `src/ui`, `src/audio` | Game loop and input, screens, synthesised sound |
| `tools/vfx` | The Blender effect kit and one script for each effect |
| `tools/art` | Blender scripts for figures, world, body map, icon and interface art |
| `android` | A small native shell around the web build |

The design, with the brief for each effect, is in [docs/DESIGN.md](docs/DESIGN.md).

## Effects

Blender renders light and cover, not colours. The game adds colour from a ramp, so one dragon can burn gold or run green when a flow of another element changes it.

```sh
python tools/vfx/fx.py dragon          # render, pack, contact sheet in build/vfx/dragon/
python tools/vfx/fx.py dragon --draft  # half size, for timing
python tools/vfx/montage.py            # all effects on one page
node tools/art/manifest.mjs            # after a change to any sheet
```

These need Blender 5.3 and Python with NumPy, SciPy and Pillow. The tool finds Blender through `BLENDER`, the file `tools/vfx/blender.path`, or the search path.

## Release

A push to `main` builds and tests the APK. To publish one, raise `version` in `package.json`, run `npm install --package-lock-only`, commit, and push a tag with the same number:

```sh
git tag v0.1.1 && git push origin v0.1.1
```

The workflow signs with the key in the repository secrets `ANDROID_KEYSTORE_BASE64` and `ANDROID_KEYSTORE_PASSWORD`. Without them it signs with a new key each time, so such a build cannot update an installed game.

## Licence

[MIT](LICENSE), for the code, the art and the sound.

## Credits

Fonts: [Ma Shan Zheng](https://fonts.google.com/specimen/Ma+Shan+Zheng), [Alegreya](https://fonts.google.com/specimen/Alegreya) and [Alegreya Sans](https://fonts.google.com/specimen/Alegreya+Sans), all under the SIL Open Font License. The licence texts are beside the font sources in `tools/`.

Created in [Deva Code](https://github.com/Kiriketsuki/deva-code).
