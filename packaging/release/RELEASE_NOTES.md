Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64, Linux x64.

**No game code, no disc.** The kit builds the game on your machine from your own PAL disc (SLES-00032, CUE/BIN).

## New in 0.6.3

- **The other European pressing** (no "(EDC)" in its Redump name): with that disc 0.6.2 still stopped at **Generate & rebuild**. Repaired.
- Tried with a simulated second disc only; we do not own the real one. Nothing else changes.

## Coming from an older version

**From 0.6.1 or 0.6.2:** close the game and unzip 0.6.3 over your folder. Start `Grand_Theft_Auto`, click **Generate & rebuild** and wait: the whole game is compiled again (two to three minutes on a Mac mini). Saves, settings, mods and the HD pack stay.

**From an older version:** install into a new folder, run the game once and quit. Then copy `card1.mcd` and `card2.mcd` from the old folder over the new ones. They are in `saves`, or in `build-release/saves` if you changed settings in the setup window.

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (the README says how). First build: 5 to 10 minutes on Apple Silicon. No BIOS needed. Steps: [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme).

## What is tested

- **macOS:** with the "(EDC)" disc the compiled-ahead game code is byte for byte that of 0.6.2. With the simulated second disc, setup compiles the game ahead and a minute of driving runs at 49.7 Hz. Update from 0.6.2: saves and settings unchanged.
- **Windows and Linux: built, not played**, no update tried.
- Not tested yet: the real second disc, later missions, cut-scenes, a real controller.
