Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64 and Linux x64.

**No game code, no disc.** On first start, choose your own Grand Theft Auto PAL disc (SLES-00032, CUE/BIN with its eleven tracks). The kit generates the game C from it and builds the game on your machine, then later starts go straight to the game.

## New in 0.2.0

- **Widescreen**: the new mod *Grand Theft Auto Widescreen* shows more of the city on both sides, and nothing is stretched. It is off by default: turn it on in the launcher's **Mods** page, then choose `16:9` or `Fit to window`. Score, messages and the pause menu stay in the centre; menus, the map and loading screens stay 4:3.
- The README in the kit now gives the right place for your saves: `build-release/saves`.

The widescreen mod is experimental. It was played in 16:9 in the first level of Liberty City, Vice City and San Andreas on macOS. Ultra-wide windows, later missions and cut-scenes are not tested with it.

## Coming from 0.1.0

Unzip 0.2.0 into a new folder and do the first start again with your disc. Then copy your old `build-release/saves` folder into the new `build-release` folder. Keep the old folder until you have seen your saves in the new launcher.

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (on macOS: `brew install cmake ninja python`; on Windows the setup offers to download them). The first build takes about 5 to 10 minutes on an Apple Silicon Mac. No PlayStation BIOS is needed: the free OpenBIOS is included. The [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme) has the steps.

## What is tested

- macOS (Apple Silicon) is tested. The Windows and Linux kits are built and checked by CI but not played yet: reports are welcome.
- Works: boot and intro movie, language selection, menus, player select, the city map, the game's own demos, the first Liberty City mission (walking, entering a car, driving), Vice City and San Andreas (first levels), memory-card saves, the English, French, German and Italian texts, radio (CD audio) and sound effects.
- Not tested yet: later missions, cut-scenes, sessions longer than 30 minutes.
