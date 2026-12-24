Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64 and Linux x64.

**No game code, no disc.** On first start, choose your own Grand Theft Auto PAL disc (SLES-00032, CUE/BIN with its eleven tracks). The kit generates the game C from it and builds the game on your machine, then later starts go straight to the game.

## New in 0.3.0

Three new mods, off by default. Turn on the ones you want in the launcher's **Mods** page; they work together and with the widescreen mod.

- **Analog Stick**: the left stick gets its own control. Walk and turn your car towards the point the stick aims at, or keep left / right steering that follows how far you push. You choose separately for walking and driving. The buttons and the D-pad do not change.
- **Camera Distance**: see more of the city around you, at 125%, 150% or 200% of the original distance.
- **Fast Loading**: the first level loads in about 5 seconds instead of 17. The game, its movies and its music keep their normal speed.

The mods are experimental. The three new ones were tested on macOS in the first level of Liberty City; the stick was tested with a simulated controller. Later missions and cut-scenes are not tested with them.

## Coming from an older version

Unzip 0.3.0 into a new folder and do the first start again with your disc. Then copy your old `build-release/saves` folder into the new `build-release` folder. Keep the old folder until you have seen your saves in the new launcher.

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (on macOS: `brew install cmake ninja python`; on Windows the setup offers to download them). The first build takes about 5 to 10 minutes on an Apple Silicon Mac. No PlayStation BIOS is needed: the free OpenBIOS is included. The [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme) has the steps.

## What is tested

- macOS (Apple Silicon) is tested. The Windows and Linux kits are built and checked by CI but not played yet: reports are welcome.
- Works: boot and intro movie, language selection, menus, player select, the city map, the game's own demos, the first Liberty City mission (walking, entering a car, driving), Vice City and San Andreas (first levels), memory-card saves, the English, French, German and Italian texts, radio (CD audio) and sound effects.
- Not tested yet: later missions, cut-scenes, sessions longer than 30 minutes.
