<h1 align="center">Grand Theft Auto Recompiled</h1>

<p align="center">
  <b>The 1997 PlayStation original, running as a native program on your computer.</b><br>
  Liberty City, Vice City and San Andreas from above, at a steady 50 Hz. Built from <i>your own</i> disc.
</p>

<p align="center">
  <img src="docs/screenshots/gameplay.gif" alt="One of the game's own demos, recompiled: on foot, a car blows up at a junction, then a street full of burning cars" width="640">
</p>

> [!IMPORTANT]
> **You need your own copy of the game.** This project contains no game code or data. The game
> is recompiled on your computer from your own disc image.

> [!NOTE]
> **Early version (0.1).** The game boots, menus work and the first mission is playable (on foot
> and driving). There is no ready-made download yet: build it from source (below). See
> [status](#status) for what is tested.

## Contents

- [What you need](#what-you-need)
- [Build and play](#build-and-play)
- [Screenshots](#screenshots)
- [Controls](#controls)
- [Troubleshooting](#troubleshooting)
- [Status](#status) and [roadmap](ROADMAP.md)
- For developers: [how it works](#how-it-works), [framework](#framework),
  [repository layout](#repository-layout)
- [Credits](#credits), [license](#license) and [legal](#legal)

## What you need

| | |
|---|---|
| **The game** | *Grand Theft Auto* for PlayStation, **European release** (En, Fr, De, It), serial **SLES-00032**, as a BIN/CUE image of your own disc: one `.cue` and its eleven `.bin` tracks (track 1 is data, tracks 2-11 are the radio stations as CD audio). Keep all tracks next to the `.cue`. |
| **A computer** | macOS on Apple Silicon (tested). Linux and Windows should work as for other psxrecomp games but are not tested with this game yet. |
| **Build tools** | Git, Python 3.11 or newer, CMake, Ninja and a C/C++ compiler (Apple clang on macOS). |
| **Disk and memory** | About 3 GB of free disk space. The build peaks at about 5 GB of memory. |

Other releases of the game (North America, Japan, re-releases) have different files and are not
supported yet: the tools refuse a disc whose data track does not match.

No PlayStation BIOS is needed: the game runs on the bundled open-source OpenBIOS.

## Build and play

### 1. Install the build tools (once)

**macOS** — in Terminal (the second line needs [Homebrew](https://brew.sh)):

```bash
xcode-select --install
```

```bash
brew install cmake ninja python
```

**Linux** — install `git`, `cmake`, `ninja`, `python3` and `gcc`/`g++` (or `clang`) from your
package manager.

### 2. Get the source

```bash
git clone --recursive https://github.com/BenGlut/GrandTheftAutoRecomp.git
```

```bash
cd GrandTheftAutoRecomp
```

`--recursive` matters: the framework pulls its shared cores as nested submodules. If you cloned
without it, run `git submodule update --init --recursive`.

### 3. Build the game from your disc

Replace the path with your own `.cue` file (keep the quotes):

```bash
python3 psxrecomp/tools/title.py build --project-root . --mode release --disc "/path/to/Grand Theft Auto (Europe) (En,Fr,De,It) (EDC).cue"
```

This checks your disc, recompiles the boot program and the game (`GTA.EXE`) to C, compiles
everything natively and writes the game to `build/release/`. It takes about 5 to 10 minutes on an
Apple Silicon Mac. On a machine with 8 GB of memory, add `--jobs 2`.

### 4. Play

```bash
./build/release/Grand_Theft_Auto --disc "/path/to/Grand Theft Auto (Europe) (En,Fr,De,It) (EDC).cue"
```

The launcher opens: press **Play**. Settings (resolution, window, controller mapping) are in the
launcher and in the in-game menu.

## Screenshots

| | |
|:---:|:---:|
| <img src="docs/screenshots/front-end.jpg" alt="The main menu"> | <img src="docs/screenshots/player-select.jpg" alt="Player select with mission scores"> |
| <img src="docs/screenshots/usa-map.jpg" alt="The map of the USA with Liberty City selected"> | <img src="docs/screenshots/liberty-city.jpg" alt="Driving through Liberty City"> |
| <img src="docs/screenshots/demo-explosion.jpg" alt="A car explodes at a road junction"> | <img src="docs/screenshots/demo-shootout.jpg" alt="Cars burning on a street"> |

<p align="center"><sub>Captured from the recompiled game: 1080p internal resolution, 4:3. The bottom row and the animation at the top come from the game's attract-mode demos.</sub></p>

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

## Troubleshooting

<details>
<summary><b>The disc is refused ("disc verify fail")</b></summary>

Only the European release (SLES-00032) is supported. Use a clean BIN/CUE image of your disc with
all eleven tracks; a single-track image, a CHD or a modified image will not match.
</details>

<details>
<summary><b>CMake or Ninja is not found</b></summary>

Step 1 is not done yet, or the tools are not on your `PATH`. Check that `cmake --version`,
`ninja --version` and `python3 --version` work in the same terminal.
</details>

<details>
<summary><b>"mips-recomp-core" or another submodule is missing</b></summary>

The clone was made without `--recursive`. Run `git submodule update --init --recursive` and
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
| Speed | Full speed (50 Hz PAL); the whole game is compiled ahead of time |
| Vice City, San Andreas, later missions, saving to a memory card | Not tested yet |
| Windows, Linux | Not tested yet |
| Ready-made downloads | None yet |

Next steps (widescreen, mods, packaging) are in the [roadmap](ROADMAP.md).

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

This game needs no framework changes so far: it runs on plain upstream psxrecomp.

## Repository layout

| Path | Contents |
|---|---|
| `game.toml` | Disc identity (data-track digests), boot executable, runtime settings |
| `title.toml` | Title data for the shared build entry (`psxrecomp/tools/title.py`) |
| `aot/overlays.json` | Ahead-of-time profile: compiles `GTA.EXE` from the disc |
| `seeds/ghidra_funcs.txt` | Function seeds for the boot executable |
| `mods/preloaded/` | Mod packages shown in the launcher |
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
  and [Micro Maniacs Recompiled](https://github.com/BenGlut/MicroManRecomp).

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
