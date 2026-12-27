Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64, Linux x64.

**No game code, no disc.** On first start, choose your own Grand Theft Auto PAL disc (SLES-00032, CUE/BIN with its eleven tracks). The kit builds the game on your machine.

## New in 0.6.1

**HD textures: damaged cars are in HD too.** Until now, a car lost its HD picture at the first dent or open door. The game puts these pictures together while you play, so the HD switch now makes them at that moment.

- The legal text at the start and the empty boxes of the "load game" page are in HD as well.
- The HD pack is made again once, about a minute, the first time you open the launcher with HD textures on. A pack copied from an older version is replaced the same way.
- **Playable Replays** is now off by default (Mods). Files already in `saves/replays` can be deleted.
- Known limit: in the French menus, a few draws keep their original picture.

## Coming from an older version

Unzip 0.6.1 into a new folder, do the first start again with your disc, start the game once and quit. Then copy `card1.mcd` and `card2.mcd` from the old folder over the new ones. They are in `saves`, or in `build-release/saves` if you changed settings in the setup window.

Keep the old folder until you see your saves in the new game.

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (on macOS: `brew install cmake ninja python`; on Windows the setup offers to download them). The first build takes 5 to 10 minutes on an Apple Silicon Mac. No PlayStation BIOS is needed. Steps: [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme).

## What is tested

- **macOS (Apple Silicon):** built from the trial zip and played from the launcher. Mod on: 50 new pictures a second, none left out. Mod off: same pictures and sound as 0.5.0 on a recorded drive. A save made with 0.4.1 loads.
- **Windows and Linux: built, not played yet.** Reports welcome.
- Not tested yet: later missions, cut-scenes, a real controller, sessions longer than 30 minutes.
