Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64, Linux x64.

**No game code, no disc.** On first start, choose your own Grand Theft Auto PAL disc (SLES-00032, CUE/BIN with its eleven tracks). The kit builds the game on your machine.

## New in 0.6.2

- **Updating is simpler.** Unzip over your old folder and start the game: it asks for **Generate & rebuild**. Before, the old game started without a word.
- **HD textures:** the French menus are now wholly in HD. A few tiny pictures had kept the original.
- **Setup on macOS with the Python from python.org:** a download could fail without a message, and part of the game ran slower. Corrected.

## Coming from an older version

**From 0.6.1:** close the game and unzip 0.6.2 over your folder. Start `Grand_Theft_Auto`, click **Generate & rebuild** and wait: the whole game is compiled again (two to three minutes on a Mac mini). Saves, settings, mods and the HD pack stay. If you moved the folder after the installation, unzip into a new one instead.

**From an older version, or into a new folder:** start it with your disc, run the game once and quit. Then copy `card1.mcd` and `card2.mcd` from the old folder over the new ones. They are in `saves`, or in `build-release/saves` if you changed settings in the setup window.

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (macOS: `brew install cmake ninja python`; on Windows the setup offers to download them). The first build takes 5 to 10 minutes on an Apple Silicon Mac. No PlayStation BIOS is needed. Steps: [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme).

## What is tested

- **macOS:** update from 0.6.1: same game as a fresh install, player's files unchanged. A save made with 0.6.1 loads. A minute of driving in each city's first level on an M1, HD on, 4x: 49.7 Hz or more (a PAL console: 49.75), no sound gap.
- **Windows and Linux: built, not played yet**, and no update tried there.
- Not tested yet: later missions, cut-scenes, a real controller.
