Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64, Linux x64.

**No game code, no disc.** The kit builds the game on your machine from your own PAL disc (SLES-00032, CUE/BIN).

## New in 0.7.2

- **Cars no longer change size as they drive.** A car's width jumped, with or without HD textures. A new switch in Mods, **Steady car size**, on by default, keeps it steady.
- **Windows: long folders work.** The build stopped when the game's folder was long, as after "Extract All" into Downloads. It now builds up to 128 characters and says so past that.

The game is compiled again; the HD pack is that of 0.7.0.

## New in 0.7 (since 0.6)

**DualPass HD textures:** after the clean-up pass, an AI redraws buildings, pavements, people, objects, letters and menus. It needs a graphics card with Vulkan or Metal; without one you get the first pass.

## Coming from an older version

**From 0.6.1 or newer:** close the game, unzip 0.7.2 over your folder, start `Grand_Theft_Auto`, click **Generate & rebuild** and wait. Saves, settings, mods and the HD pack stay.

**From an older version:** install into a new folder, run the game once and quit, then copy `card1.mcd` and `card2.mcd` from the old folder over the new ones (in `saves` or `build-release/saves`).

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer**. First build: 5 to 10 minutes on Apple Silicon. No BIOS needed. Steps: [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme).

## What is tested

- **macOS (Mac mini M6):** update from 0.7.1: saves, settings, mods and the HD pack unchanged. 20 minutes of random play, Liberty City and Vice City, HD on: 49.75 Hz, no sound gap. The player was really moving for TOTAL of them.
- **Windows:** long folders: built in folders of 128 characters and updated over a 0.7.1 build, on Windows 11 (not played). The kit passes the automatic start test.
- **Linux:** built, not played.
- Not tested yet: playing from a long Windows folder, the real second disc, later missions, cut-scenes, a real controller.
