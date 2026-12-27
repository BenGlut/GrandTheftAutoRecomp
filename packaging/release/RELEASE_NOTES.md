Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64, Linux x64.

**No game code, no disc.** On first start, choose your own Grand Theft Auto PAL disc (SLES-00032, CUE/BIN with its eleven tracks). The kit builds the game on your machine.

## New in 0.6.1

**Damaged cars are in HD too.** Before, the first dent or open door lost the HD picture.

- **Analog Stick mod corrected.** Since 0.3.0, with this mod on (off by default), the menus ignored the buttons for about a minute, and START did not pause.
- The legal text and the "load game" boxes are in HD too.
- The launcher makes the HD pack again once (about a minute).
- **Less memory:** about 360 MB, level, over ten minutes of driving (Mac mini). With the older versions' diagnostic recorders: up to 843 MB, growing.
- **Playable Replays** is now off by default (Mods). Files already in `saves/replays` can be deleted.

**Known limit.** In the French menus, a few tiny draws keep their original picture.

## Coming from an older version

Unzip 0.6.1 into a new folder, do the first start with your disc, run the game once and quit. Then copy `card1.mcd` and `card2.mcd` from the old folder over the new ones. They are in `saves`, or in `build-release/saves` if you changed settings in the setup window. Keep the old folder until you see your saves.

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (macOS: `brew install cmake ninja python`; on Windows the setup offers to download them). The first build takes 5 to 10 minutes on an Apple Silicon Mac. No PlayStation BIOS is needed. Steps: [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme).

## What is tested

- **macOS (M1):** installed like a new player; HD switch, Cancel, 0.6.0 pack, Play. Driving in each city's first level, HD on, 4x: 49.7 Hz or more (a PAL console: 49.75), no sound gap; the same in Liberty City with every mod on.
- **Windows and Linux: built, not played yet.**
- Not tested yet: later missions, cut-scenes, a real controller.
