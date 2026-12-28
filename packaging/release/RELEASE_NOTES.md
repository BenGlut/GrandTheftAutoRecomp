Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64, Linux x64.

**No game code, no disc.** The kit builds the game on your machine from your own PAL disc (SLES-00032, CUE/BIN).

## New in 0.7.1

A framework update. No new setting and no new picture: the HD pack is that of 0.7.0.

## New in 0.7 (since 0.6)

- **DualPass HD textures:** after our clean-up pass, an AI redraws buildings, pavements, people, objects, letters and menus. Roads and vehicles keep the first pass, so the road stays smooth and a damaged car keeps its look.
- The pack is made again once (a few minutes; the AI, about 50 MB, is downloaded once). It needs a graphics card with Vulkan or Metal; without one you get the first pass. You can turn the AI off in the switch's options.

## Coming from an older version

**From 0.6.1 or newer:** close the game and unzip 0.7.1 over your folder. Start `Grand_Theft_Auto`, click **Generate & rebuild** and wait: the whole game is compiled again (two to three minutes on a Mac mini). Saves, settings, mods and the HD pack stay.

**From an older version:** install into a new folder, run the game once and quit. Then copy `card1.mcd` and `card2.mcd` from the old folder over the new ones. They are in `saves`, or in `build-release/saves` if you changed settings in the setup window.

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (the README says how). First build: 5 to 10 minutes on Apple Silicon. No BIOS needed. Steps: [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme).

## What is tested

- **macOS (Mac mini M6):** fresh install, then update from 0.6.3: saves and settings unchanged, an old save state still loads, the new HD pack is made when the launcher starts. A scripted play draws 11.4 million pictures, all in HD. A minute of driving in each of the three cities, and one with all mods: 49.7 Hz, no sound gap (the real sound device, volume at 0). Then 30 minutes of random play, 15 in Liberty City and 15 in Vice City, while the Mac mini also did other work: 49.75 Hz, no second under 48.6, no sound gap, everything in HD, memory steady around 365 MB. Turning the AI off keeps a pack already made with both passes; to get the first pass alone, delete `mods/texture-packs/SLES-00032-dualpass` first. The AI was already downloaded on the test machine: its download is not tried.
- **Windows and Linux: built, not played**, no update tried. The Windows kit passes the automatic start test (no disc there).
- Not tested yet: the real second disc, later missions, cut-scenes, a real controller, a graphics card from another maker than Apple.
