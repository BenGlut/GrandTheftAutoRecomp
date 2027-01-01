<h1 align="center">Grand Theft Auto Recompiled</h1>

<p align="center">
  <b>The 1997 PlayStation original, running as a native program on your computer.</b><br>
  Liberty City, Vice City and San Andreas from above, at the original speed. Built from <i>your own</i> disc.
</p>

<p align="center">
  <a href="https://benglut.github.io/Recomp-Playstation-Games-PSX/games/gta/"><img src="docs/readme/site.svg" width="460" alt="Visit the game page: videos, features and install guide"></a>
</p>

<p align="center">
  <a href="https://benglut.github.io/Recomp-Playstation-Games-PSX/games/gta/install/macos/"><img src="docs/readme/macos.svg" height="44" alt="Install on macOS"></a>
  <a href="https://benglut.github.io/Recomp-Playstation-Games-PSX/games/gta/install/windows/"><img src="docs/readme/windows.svg" height="44" alt="Install on Windows"></a>
  <a href="https://benglut.github.io/Recomp-Playstation-Games-PSX/games/gta/install/linux/"><img src="docs/readme/linux.svg" height="44" alt="Install on Linux"></a>
  <a href="https://discord.gg/Ad9BwSzctP"><img src="docs/readme/discord.svg" height="44" alt="Join the Discord"></a>
</p>

<p align="center">
  <a href="https://github.com/BenGlut/GrandTheftAutoRecomp/releases/latest"><img src="https://img.shields.io/github/v/release/BenGlut/GrandTheftAutoRecomp?label=version&color=c49a10" alt="Latest version"></a>
  <a href="https://github.com/BenGlut/GrandTheftAutoRecomp/releases"><img src="https://img.shields.io/github/downloads/BenGlut/GrandTheftAutoRecomp/total?color=555" alt="Downloads"></a>
</p>

<p align="center">
  <img src="docs/readme/hero.webp" alt="A drive through Liberty City. A line moves across the picture: original textures on its left, HD textures on its right" width="880">
</p>

<p align="center"><sub>Recorded from this port at 50 pictures a second, widescreen and 50 pictures mods on. Left of the line: the original textures. Right: the <b>HD textures of 0.6</b> (the first pass), from your own disc.</sub></p>

<div align="center">

| <img src="docs/readme/widescreen.svg" width="36" height="36" alt=""> | <img src="docs/readme/camera.svg" width="36" height="36" alt=""> | <img src="docs/readme/controls.svg" width="36" height="36" alt=""> | <img src="docs/readme/loading.svg" width="36" height="36" alt=""> | <img src="docs/readme/hd.svg" width="36" height="36" alt=""> |
|:---:|:---:|:---:|:---:|:---:|
| **16:9** | **Higher camera** | **Analog stick** | **Fast loading** | **HD textures** |

**Languages in the game:** 🇬🇧 English · 🇫🇷 French · 🇩🇪 German · 🇮🇹 Italian

**The disc you need:** `Grand Theft Auto (Europe) (En,Fr,De,It) (EDC)`, reference SLES-00032. The reference is printed on the disc and on its box.

</div>

<p align="center">
  The guide in your language:
  <a href="https://benglut.github.io/Recomp-Playstation-Games-PSX/games/gta/">English</a> ·
  <a href="https://benglut.github.io/Recomp-Playstation-Games-PSX/fr/games/gta/">Français</a> ·
  <a href="https://benglut.github.io/Recomp-Playstation-Games-PSX/de/games/gta/">Deutsch</a> ·
  <a href="https://benglut.github.io/Recomp-Playstation-Games-PSX/es/games/gta/">Español</a> ·
  <a href="https://benglut.github.io/Recomp-Playstation-Games-PSX/it/games/gta/">Italiano</a> ·
  <a href="https://benglut.github.io/Recomp-Playstation-Games-PSX/pt/games/gta/">Português</a> ·
  <a href="https://benglut.github.io/Recomp-Playstation-Games-PSX/pl/games/gta/">Polski</a> ·
  <a href="https://benglut.github.io/Recomp-Playstation-Games-PSX/ru/games/gta/">Русский</a> ·
  <a href="https://benglut.github.io/Recomp-Playstation-Games-PSX/zh/games/gta/">中文</a> ·
  <a href="https://benglut.github.io/Recomp-Playstation-Games-PSX/ja/games/gta/">日本語</a>
</p>

> [!IMPORTANT]
> **You need your own copy of the game.** This project contains no game code or data. The game
> is recompiled on your computer from your own disc image.

> [!NOTE]
> **Early version.** The game boots, menus work and the first mission is playable (on foot
> and driving). See [status](#status) for what is tested.

## Contents

- [Play in four steps](#play-in-four-steps)
- [Screenshots](#screenshots)
- [Controls](#controls)
- [Mods](#mods): widescreen, camera distance, analog stick, fast loading, 50 pictures a second, HD textures
- [Troubleshooting](#troubleshooting)
- [Status](#status) and [roadmap](ROADMAP.md)
- For developers: [building from source](#building-from-source), [how it works](#how-it-works),
  [framework](#framework), [repository layout](#repository-layout)
- [Credits](#credits), [license](#license) and [legal](#legal)

## Play in four steps

### 1. Download the game for your system

| <img src="https://img.shields.io/badge/-macOS-000000?style=flat-square&logo=apple&logoColor=white" alt="macOS"> | <img src="https://img.shields.io/badge/-Windows-0078D6?style=flat-square&logo=windows&logoColor=white" alt="Windows"> | <img src="https://img.shields.io/badge/-Linux-FCC624?style=flat-square&logo=linux&logoColor=black" alt="Linux"> |
|:---:|:---:|:---:|
| Apple Silicon (M1 or newer), macOS 13+ | Windows 10 / 11, 64-bit | x64 |
| `…-macos-arm64.zip` | `…-windows-x64.zip` | `…-linux-x64.zip` |
| **Tested** | Built on a Windows 11 PC, its first minutes played by a script | v0.7.2 built and reached the main menu on Ubuntu 24.04.5; gameplay not tested |

All three are on the **[latest release page](https://github.com/BenGlut/GrandTheftAutoRecomp/releases/latest)**
(about 50 to 55 MB). Unzip it into a folder of its own, for example `Documents/Grand Theft Auto`.

### 2. Have your disc image ready

You need the **European (PAL) disc, SLES-00032** (En, Fr, De, It), as a **CUE + BIN** image: one
`.cue` and its eleven `.bin` tracks (track 1 is data, tracks 2-11 are the radio stations). Keep
them all side by side. To make one from your own disc, use
[redumper](https://github.com/superg/redumper) with a CD drive. Other releases of the game
(North America, Japan, re-releases) are not supported yet. Both European pressings are accepted since 0.6.3 (with and
without "(EDC)" in the Redump name); the game has been played with the "(EDC)" one.

### 3. Install the build tools (once)

The game is compiled on your computer, so it needs a C compiler and a few tools.

| System | What to do |
|---|---|
| **macOS** | Open **Terminal** and run the two lines below. The first one opens an Apple installer: click *Install*. The second needs [Homebrew](https://brew.sh). |
| **Windows** | Nothing: on the first start, the setup offers to download a portable toolchain (CMake, Clang, Python) for you. |
| **Linux** | A compiler, CMake, Ninja, Python 3.11 or newer and some libraries: the Ubuntu 24.04 command below installs them. On another system, install the same packages under the names they have there. |

```bash
xcode-select --install
```

```bash
brew install cmake ninja python
```

**Ubuntu 24.04** (tried on a fresh one with the kit of Micro Machines V3: installed, built and started):

```bash
sudo apt install build-essential cmake ninja-build pkg-config python3 zlib1g-dev \
  libgl1-mesa-dev libopengl0 libx11-dev libxext-dev libxrandr-dev libxcursor-dev \
  libxfixes-dev libxi-dev libxss-dev libxtst-dev libxkbcommon-dev libwayland-dev \
  wayland-protocols libdecor-0-dev libasound2-dev libpulse-dev libudev-dev
```

### 4. Start the game and let it build itself

1. In the folder you unzipped, open **`Grand_Theft_Auto`** (`Grand_Theft_Auto.exe` on Windows).
2. The **First-run setup** opens:
   - **PlayStation BIOS**: leave it as it is. The free OpenBIOS is included; no BIOS file needed.
   - **Disc image**: click **Browse Disc** and choose your `.cue` file.
   - Click **Generate & rebuild…**
3. Wait while the game is built: about **5 to 10 minutes** on an Apple Silicon Mac, with
   up to about 5 GB of memory in use, so close heavy programs first. The launcher then restarts by itself.
4. Click **Confirm BIOS and Disc**, then **▶ PLAY**. From then on, opening `Grand_Theft_Auto`
   goes straight to the launcher.

Your saves are the memory cards `card1.mcd` and `card2.mcd`, inside the folder you unzipped: in **`saves`**,
or in **`build-release/saves`** if you changed settings in the setup window.

**A new version:** from 0.6.1 on, close the game and unzip the new version over your folder. Start `Grand_Theft_Auto`: it says
which version the folder holds. Click **Generate & rebuild…**: the whole game is compiled again (two to three minutes on a Mac mini).
Saves, settings, mods and the HD pack stay. This was tried on macOS, not yet on Windows or Linux.

Coming from a version before 0.6.1: unzip into a new folder, run the setup with
your disc, start the game once and quit. Then copy your two old card files over the new ones, in the folder where the new version
made them. Keep the old folder until you have seen your saves in the new version.

> [!TIP]
> **macOS says the app "cannot be opened" or "is damaged"?** The download is not signed by
> Apple. In Terminal, run this once on the folder you unzipped (adjust the path), then open
> the game again:
> ```bash
> xattr -dr com.apple.quarantine ~/Documents/"Grand Theft Auto"
> ```

## Screenshots

| | |
|:---:|:---:|
| <img src="docs/screenshots/front-end.jpg" alt="The main menu"> | <img src="docs/screenshots/player-select.jpg" alt="Player select with mission scores"> |
| <img src="docs/screenshots/usa-map.jpg" alt="The map of the USA with Liberty City selected"> | <img src="docs/screenshots/liberty-city.jpg" alt="Driving through Liberty City"> |
| <img src="docs/screenshots/demo-explosion.jpg" alt="A car explodes at a road junction"> | <img src="docs/screenshots/demo-shootout.jpg" alt="Cars burning on a street"> |

<p align="center">
  <img src="docs/screenshots/widescreen-vice-city.jpg" alt="Vice City in 16:9 with the widescreen mod and HD textures: more street on both sides, score at the right edge" width="860">
</p>

<p align="center"><sub>Captured from the recompiled game: 1080p internal resolution, 4:3; the wide picture has the widescreen mod on. The bottom row and the animation at the top come from the game's attract-mode demos.</sub></p>

## Controls

The game keeps the original PlayStation controls. With a keyboard, the launcher's default
mapping applies (see its Controls page); any controller SDL knows works too.

| PlayStation | Action (layout One, the default) |
|---|---|
| D-pad left / right | Turn left / right |
| Cross | Forwards: walk, accelerate |
| Triangle | Backwards: step back, reverse |
| Square | Enter / leave a vehicle |
| Circle | Attack / fire |
| R1 | Brake |
| R2 | Special |
| L1 / L2 | Next / previous weapon |
| Select | Repeat the last message |
| Start | Pause |

The game's own **Controls** menu shows this layout and lets you choose among five.

With a controller, the left stick works as a D-pad. For real analog control, turn on the
[analog stick mod](#analog-stick).

## Mods

Seven mods made for this game are in the launcher's **Mods** page. All are off by default except **Steady car size**,
which only changes the drawing: the game itself plays as on the console. Turn on the ones you want, then start the game.
They work together.
Five of them are marked experimental: later missions and cut-scenes are not tested with them yet.

| | Mod | What it does | Included since |
|---|---|---|---|
| <img src="docs/readme/i-widescreen.svg" width="24" height="24" alt=""> | [Widescreen](#widescreen) | More of the city on both sides | v0.2.0 |
| <img src="docs/readme/i-camera.svg" width="24" height="24" alt=""> | [Camera distance](#camera-distance) | The camera looks from higher up | v0.3.0 |
| <img src="docs/readme/i-controls.svg" width="24" height="24" alt=""> | [Analog stick](#analog-stick) | Go where the left stick points, or steer in proportion | v0.3.0 |
| <img src="docs/readme/i-loading.svg" width="24" height="24" alt=""> | [Fast loading](#fast-loading) | Levels load in about 5 seconds instead of 17 | v0.3.0 |
| <img src="docs/readme/hd.svg" width="24" height="24" alt=""> | [HD textures](#hd-textures) | Textures four times larger, made from your disc | v0.4.0, one switch since v0.5.0, DualPass HD since v0.7.0 |
| | [50 pictures a second](#50-pictures-a-second) | Smoother movement in the city | v0.6.0 |
| | [Steady car size](#steady-car-size) | Cars no longer grow and shrink as they move. On by default | v0.7.2 |

### Widescreen

**Grand Theft Auto Widescreen** shows more of the city on both sides; nothing is stretched.

- Aspect ratio: `16:9`, or `Fit to window`.
- Cars and pedestrians appear and leave outside the wider view, so the active part of the city
  is a little larger than on the console.
- Score and weapon: `At the screen's edges` (the default) moves the score, lives, weapon, pickups and pager to
  the sides of the wide picture; `Original 4:3 position` leaves them where the console draws them. (Since v0.4.0.)
- Messages and the pause menu stay in the centre. Menus, the map, loading screens and movies stay 4:3.
- Ultra-wide windows are not tested yet.

### Camera distance

**Grand Theft Auto Camera Distance** moves the camera further from the street: `125%`, `150%` (the
default) or `200%`. The camera still rises when you drive fast, up to the game's own highest point.

### Analog stick

**Grand Theft Auto Analog Stick** gives the left stick its own control. Choose one for walking and one for driving:

- **Where the stick points** (the default): push the stick towards a point of the screen. On foot you
  turn and walk there. In a vehicle the front turns there, in reverse too; accelerating and braking stay
  on their buttons.
- **Left and right**: as on the console, but the further you push, the faster you turn. On foot, up
  walks and down steps back.

The buttons and the D-pad do not change, the game's five control layouts all work, and the menus work as before.

### Fast loading

**Grand Theft Auto Fast Loading** speeds up the emulated CD drive: `4x`, `8x` or `16x` (the default). The
game itself, its movies and its music keep their normal speed.

### 50 pictures a second

On the PlayStation the game runs at 50 Hz, but the city shows only about 17 new pictures a second. **Grand Theft Auto 50
Pictures a Second** draws two more between them: the camera, cars and people move in smaller steps. The added pictures are
drawn by the game itself. The game keeps its speed, and buttons are read as often as before.

- It works in the city, on foot and in vehicles. Menus, the map and the movies do not change.
- It needs a faster computer: about half as much processor again as without it (measured on an Apple M1).
- If the game slows down, turn **VSync** off in the launcher's video settings: a 60 Hz screen can hold the pictures back.

### Steady car size

The game works out the four corners of each car with fractions of a dot, then cuts the fractions off. One side of the
car then steps a dot and the other does not, so its width jumps while you drive. This mod keeps the fractions for the
drawing only; the game's own numbers do not change. It is **on by default**: turn it off to see the pictures as the
console draws them.

Measured on macOS, on one straight drive at 4x with the same kit: the largest jump in a car's width was 0.67 console dot
with the mod off and 0.45 with it on. In 0.7.1, on another drive, it was 1.1. Only a car was measured.

### HD textures

**DualPass HD** makes a texture pack, four times larger, **from your own disc**, in two passes. The first one, made for
this game, rounds the outlines and removes the dithering. The second one, an AI ([Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN)),
redraws buildings, pavements, people, objects, letters and menus, and its result is brought back to the game's own colours.
**Roads and vehicles keep the first pass**: the AI made the road surface wavy, and the game draws a damaged car while it
runs, so a hit car would change its style. The pack cannot be downloaded, because it is made from the game's artwork:
keep it on your computer.

<p align="center">
  <img src="docs/screenshots/hd-textures.jpg" alt="The same street in Vice City: original textures on the left, HD textures on the right" width="860">
  <br><i>Original textures on the left, HD textures on the right (the same moment, both at 6x resolution).</i>
</p>

1. In the launcher's **Mods** page, turn on **DualPass HD textures (from your disc)**. The pack is made at once, with a
   progress bar: a few minutes, once. The AI (about 50 MB) is downloaded once. **Cancel** stops it and leaves nothing
   behind; the switch stays on, so the next start of the launcher makes the pack.
2. In the launcher's settings, set **Internal resolution** to 4x or more: at the original resolution the
   difference is hard to see. The renderer must be OpenGL (the default).
3. Press Play.

The AI needs a graphics card with Vulkan (Windows, Linux) or Metal (macOS). Without one, or without a network, the pack
has the first pass only. The switch has two options: **Pass 2: AI** (turn it off to get the first pass only, in under a
minute, with nothing to download; a pack already made with both passes is kept, so delete its folder first) and the
**graphics card** to use when there are several.

Damaged cars and open doors are not in the pack: the game puts these pictures together while it runs, and this switch
makes them in HD at that moment. The pack is in `build-release/mods/texture-packs/SLES-00032-dualpass`; a pack made by
another tool in that folder is never touched. Older versions used `SLES-00032`: you can delete that folder. The switch
uses the Python that built the game.
If you turn on the framework's own **HD Texture Packs** switch as well, the folder chosen there is used instead.

<details>
<summary>Make the pack from a terminal instead</summary>

```bash
python3 tools/gta_hdpack.py --ai
```

On Windows, type `python` instead of `python3`. Leave `--ai` out for the first pass only. Running it again makes the pack
again. When building from source, give the disc and the folder: `python3 tools/gta_hdpack.py "path/to/game.cue" --ai
--out <folder of the executable>/mods/texture-packs/SLES-00032-dualpass`.

</details>

## Troubleshooting

<details>
<summary><b>The disc is refused ("disc verify fail")</b></summary>

Only the European release (SLES-00032) is supported. Use a clean BIN/CUE image of your disc with
all eleven tracks; a single-track image, a CHD or a modified image will not match.
</details>

<details>
<summary><b>CMake or Ninja is not found</b></summary>

Step 3 is not done yet, or the tools are not on your `PATH`. Check that `cmake --version`,
`ninja --version` and `python3 --version` work in the same terminal. Python must be 3.11 or newer:
the one that ships with macOS is too old, hence `python` in the `brew install` line.
</details>

<details>
<summary><b>"mips-recomp-core" or another submodule is missing</b></summary>

When building from source: the clone was made without `--recursive`. Run `git submodule update --init --recursive` and
build again.
</details>

<details>
<summary><b>No music</b></summary>

The radio stations are CD audio tracks 2-11. Make sure every `.bin` track named in your `.cue`
is present.
</details>

<details>
<summary><b>Still stuck?</b></summary>

Open an [issue](https://github.com/BenGlut/GrandTheftAutoRecomp/issues) with your system, the
command you ran and the last lines it printed.
</details>

## Status

Tested on macOS 26 (Apple Silicon), OpenGL renderer:

| Area | State |
|---|---|
| Boot, DMA Design / BMG intro movie (MDEC) | Works |
| Language selection, main menu, player select, city map | Works |
| Attract-mode demos | Work |
| Liberty City, mission 1: walking, entering a car, driving, traffic, pedestrians | Works |
| Radio (CD audio) and sound effects | Work, no audio underruns |
| Speed | The pace of a PAL console (49.7 to 49.8 Hz), no sound gap: measured over a minute of driving in the first level of each of the three cities, HD textures on, 4x, on a MacBook with an M1 (0.6.1) and on a Mac mini (0.7.0). The city draws about 17 new pictures a second, as on the PlayStation, or 50 with the [50 pictures a second](#50-pictures-a-second) mod. The whole game is compiled ahead of time |
| Vice City and San Andreas, first level of each: walking, taking a car, driving | Works |
| Memory card: save, quit, restart, load (name and scores come back) | Works |
| Memory card after play: "Save current" on the screen that follows a level, restart, load, in Liberty City and in Vice City (0.7.0, Mac mini; the score and the access to Vice City were set by the test script) | Works |
| The end cut-scenes of the six levels (`CUT0..5.STR`), asked for by a test script, no level won (0.7.0, Mac mini) | Each one shows and moves; not watched to the end, sound not checked |
| English, French, German, Italian: menus and first mission text | Work |
| Stability | 30 minutes of random play in Liberty City: 50 Hz throughout, memory stable |
| Winning a level, later missions, credits | Not tested yet |
| Widescreen mod (16:9), first level of the three cities | Works, off by default |
| Camera distance, analog stick and fast loading mods: played in Liberty City, first level of the two other cities opened with all four mods on | Work, off by default. The stick was tested with a simulated controller |
| Windows: the 0.7.1 kit built on a Windows 11 PC (Core i5-6500, 15 minutes), then the logos, the opening films, the language choice, a new game in the city and walking in the street, driven by a script | Works. No mission, sound, save or HD textures tested there |
| Linux: public v0.7.2 kit, Ubuntu 24.04.5 x86_64, European SLES-00032 disc | Built in 582 seconds and reached the GTA main menu; frame 6340 recorded. No interactive play, sound, speed, HD textures, saves or settings tested. [Validation](docs/validation/2027-01-02-linux-start.md) |
| Downloads | Self-compile kits for macOS, Windows and Linux (no game code inside) |

Next steps (more testing, other releases) are in the [roadmap](ROADMAP.md).

## Building from source

Install Git, Python 3.11 or newer, CMake, Ninja and a C/C++ compiler:

**macOS** — in Terminal (the second line needs [Homebrew](https://brew.sh)):

```bash
xcode-select --install
```

```bash
brew install cmake ninja python
```

**Linux** — install `git`, `cmake`, `ninja`, `python3` and `gcc`/`g++` (or `clang`) from your
package manager.

Get the source:

```bash
git clone --recursive https://github.com/BenGlut/GrandTheftAutoRecomp.git
```

```bash
cd GrandTheftAutoRecomp
```

`--recursive` matters: the framework pulls its shared cores as nested submodules. If you cloned
without it, run `git submodule update --init --recursive`.

Build the game from your disc (about 3 GB of disk space, 5 GB of memory at the peak).

Replace the path with your own `.cue` file (keep the quotes):

```bash
python3 psxrecomp/tools/title.py build --project-root . --mode release --disc "/path/to/Grand Theft Auto (Europe) (En,Fr,De,It) (EDC).cue"
```

This checks your disc, recompiles the boot program and the game (`GTA.EXE`) to C, compiles
everything natively and writes the game to `build/release/`. It takes about 5 to 10 minutes on an
Apple Silicon Mac. On a machine with 8 GB of memory, add `--jobs 2`.

Play:

```bash
./build/release/Grand_Theft_Auto --disc "/path/to/Grand Theft Auto (Europe) (En,Fr,De,It) (EDC).cue"
```

The launcher opens: press **Play**. Settings (resolution, window, controller mapping) are in the
launcher and in the in-game menu.

## How it works

[psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp) is a static recompiler: it
translates the game's MIPS machine code to C ahead of time and compiles it into a native
program, which runs against a re-implementation of the PlayStation hardware (GPU, sound, CD-ROM,
controllers) and an open-source BIOS.

The disc holds two programs ([NOTES.md](NOTES.md) has the details):

- `SLES_000.32`, the boot program at 0x80180000: a small loader that reads `GTA.EXE` from the
  disc and starts it with the BIOS `Exec` call;
- `GTA.EXE`, the whole game, loaded at 0x80010000 (1.1 MB of code and data).

The loader is the project's main executable. `GTA.EXE` is compiled ahead of time from the disc
through the profile in [`aot/overlays.json`](aot/overlays.json) (method `psx_exe`), so the game
runs natively from the first frame. `game.toml` lowers the overlay region to 0x10000 so the
runtime treats `GTA.EXE` as loaded code.

## Framework

| Component | Pin |
|---|---|
| [psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp) | upstream `master` (see [framework_pins.txt](framework_pins.txt)) |
| [recomp-ui](https://github.com/RetroPortingToolKit/recomp-ui) | upstream `master` |

`main` runs on plain upstream psxrecomp, which has our correction for HD textures since
[psxrecomp #1183](https://github.com/RetroPortingToolKit/psxrecomp/pull/1183). HD pictures of damaged cars are in the release kits only: they need
one more function of the engine.

**Release kits** are built from the [`release`](https://github.com/BenGlut/GrandTheftAutoRecomp/tree/release) branch,
whose submodule points to
[BenGlut/psxrecomp, branch `kit-common`](https://github.com/BenGlut/psxrecomp/tree/kit-common), the engine our games share.
Upstream psxrecomp retired self-compile kits on 2026-12-05 (players now get a compiled game,
which would ship game code), so this branch keeps the part that builds them. It is shared
with [Micro Machines V3 Recompiled](https://github.com/BenGlut/MicroMachinesV3Recomp).

## Repository layout

| Path | Contents |
|---|---|
| `game.toml` | Disc identity (data-track digests), boot executable, runtime settings |
| `title.toml` | Title data for the shared build entry (`psxrecomp/tools/title.py`) |
| `aot/overlays.json` | Ahead-of-time profile: compiles `GTA.EXE` from the disc |
| `seeds/ghidra_funcs.txt` | Function seeds for the boot executable |
| `mods/preloaded/` | Mod packages shown in the launcher |
| `mods/plugins/` | Code of this repository's own mods (widescreen, camera, analog stick, fast loading, 50 pictures a second, HD switch) |
| `tools/gta_hdpack.py` | Makes the HD texture pack from the player's disc (the launcher runs it) |
| `tools/dualpass.py`, `tools/dualpass_dml.py` | The two passes, shared by our games (DirectML on Windows: by Gregware-p's way) |
| `packaging/` | Release recipe for psxrecomp's shared packager |
| `NOTES.md` | Disc inventory and technical notes |
| `ROADMAP.md` | What works, what is next |
| `framework_pins.txt` | Exact framework commits |
| `psxrecomp/`, `recomp-ui/` | Framework submodules |

Generated C (`build/generated/`), the AOT work area (`.cache/`), disc images and saves are
gitignored.

## Credits

- The original game: DMA Design, published by BMG Interactive, 1997.
- The framework: [psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp) and the launcher
  interface [recomp-ui](https://github.com/RetroPortingToolKit/recomp-ui), both by
  RetroPortingToolKit.
- The bundled BIOS: OpenBIOS (MIT), from the [PCSX-Redux](https://github.com/grumpycoders/pcsx-redux) project.
- Sister projects: [Micro Machines V3 Recompiled](https://github.com/BenGlut/MicroMachinesV3Recomp)
  and [Micro Maniacs Recompiled](https://github.com/BenGlut/MicroManRecomp). The HD
  texture tool follows the method worked out for Micro Machines V3.
- The HD textures switch comes from [Micro Machines V3 Recompiled](https://github.com/BenGlut/MicroMachinesV3Recomp),
  with the Windows fix by [Gregware-p](https://github.com/Gregware-p).

## License

The code in this repository is licensed under the
[PolyForm Noncommercial License 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0)
(see [LICENSE](LICENSE)), the same license as the [psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp)
framework it builds on. You may use, modify and share it for any noncommercial purpose; selling it
or using it commercially is not allowed. The license covers only the code written for this project:
it grants no rights to the original game, its assets or its trademarks.

## Legal

- You must own the original game.
- Disc images, BIOS dumps and saves are gitignored and must never be committed.
- The recompiled game C (`build/generated/`) and `.cache/` (bytes read from the disc) are **not**
  committed: they are derived from the copyrighted disc. This repository holds only
  configuration, notes and the framework pins.
- The runtime uses the bundled MIT OpenBIOS; no retail BIOS is needed or redistributed.
- This is a fan project, not affiliated with or endorsed by Rockstar Games, Take-Two Interactive
  or DMA Design. Grand Theft Auto is a trademark of its respective owner.

<!-- retcomm-readme-raid -->
---

<p align="center">
  <sub><b>R.A.I.D. — Retro AI Development</b> · a Discord for AI-assisted retro reverse-engineering, decomp &amp; recomp</sub>
</p>

<p align="center">
  <a href="https://discord.gg/Ad9BwSzctP"><img src=".github/raid-discord.png" alt="Join the Retro AI Development (R.A.I.D.) Discord" width="200"></a>
</p>
<!-- /retcomm-readme-raid -->
