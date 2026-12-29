Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64, Linux x64.

**No game code, no disc.** The kit builds the game on your machine from your own PAL disc (SLES-00032, CUE/BIN).

## New in 0.7.2

**Cars no longer change size as they drive.** The width of a car jumped from one moment to the next, with or without HD textures. A new switch in Mods, on by default, keeps it steady. The game is built again; the HD pack is that of 0.7.0.

## New in 0.7 (since 0.6)

- **DualPass HD textures:** after our clean-up pass, an AI redraws buildings, pavements, people, objects, letters and menus. Roads and vehicles keep the first pass, so the road stays smooth and a damaged car keeps its look.
- The pack is made again once (a few minutes; the AI, about 50 MB, is downloaded once). It needs a graphics card with Vulkan or Metal; without one you get the first pass. You can turn the AI off in the switch's options.

## Coming from an older version

**From 0.6.1 or newer:** close the game and unzip 0.7.2 over your folder. Start `Grand_Theft_Auto`, click **Generate & rebuild** and wait: the whole game is compiled again (two to three minutes on a Mac mini). Saves, settings, mods and the HD pack stay.

**From an older version:** install into a new folder, run the game once and quit. Then copy `card1.mcd` and `card2.mcd` from the old folder over the new ones. They are in `saves`, or in `build-release/saves` if you changed settings in the setup window.

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (the README says how). First build: 5 to 10 minutes on Apple Silicon. No BIOS needed. Steps: [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme).

## What is tested

- **macOS (Mac mini M6):** fresh install: its HD pack is that of 0.7.0, byte for byte. Update from 0.7.0: saves, settings, mods and the HD pack unchanged, the launcher's Play starts the game, a state saved by 0.7.0 still loads. Then 30 minutes of random play, 15 in Liberty City and 15 in Vice City, HD textures on, the real sound device with the volume at 0, while the Mac mini also did other work: 49.75 Hz, no second under 47.9, no sound gap, everything in HD, memory steady around 360 MB.
- **Windows and Linux: built, not played**, no update tried. The Windows kit passes the automatic start test (no disc there).
- Not tested yet: the real second disc, later missions, cut-scenes, a real controller, a graphics card from another maker than Apple.
