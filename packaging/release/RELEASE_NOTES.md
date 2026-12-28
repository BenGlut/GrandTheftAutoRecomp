Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64, Linux x64.

**No game code, no disc.** The kit builds the game on your machine from your own PAL disc (SLES-00032, CUE/BIN).

## New in 0.6.2

- **Accepts the other European pressing of the disc** (no "(EDC)" in its Redump name): setup refused it at **Generate & rebuild**. We could not play it ourselves.
- **Updating is simpler.** Unzip over your old folder and start the game: it asks for **Generate & rebuild**.
- **HD textures:** the French menus are now wholly in HD.
- Also corrected: with the Python from python.org, part of the game ran slower on macOS; a short sound gap in a first play.

## Coming from an older version

**From 0.6.1:** close the game and unzip 0.6.2 over your folder. Start `Grand_Theft_Auto`, click **Generate & rebuild** and wait: the whole game is compiled again (two to three minutes on a Mac mini). Saves, settings, mods and the HD pack stay. If you moved the folder after the installation, unzip into a new one instead.

**From an older version:** install into a new folder, run the game once and quit. Then copy `card1.mcd` and `card2.mcd` from the old folder over the new ones. They are in `saves`, or in `build-release/saves` if you changed settings in the setup window.

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (the README says how). First build: 5 to 10 minutes on Apple Silicon. No BIOS needed. Steps: [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme).

## What is tested

- **macOS:** update from 0.6.1: same game as a fresh install, player's files unchanged. A save made with 0.6.1 loads. A minute of driving in each city's first level on an M1, HD on, 4x: 49.7 Hz or more (a PAL console: 49.75), no sound gap.
- **Windows and Linux: built, not played**, no update tried.
- Not tested yet: later missions, cut-scenes, a real controller.
