Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64 and Linux x64.

**No game code, no disc.** On first start, choose your own Grand Theft Auto PAL disc (SLES-00032, CUE/BIN with its eleven tracks). The kit builds the game on your machine; later starts go straight to it.

## New in 0.4.1

**HD textures: the thin line beside some cars is gone**, and the same line at the edge of some walls and ground tiles. The fix is in the framework ([psxrecomp #1183](https://github.com/RetroPortingToolKit/psxrecomp/pull/1183)). Without HD textures, nothing changes in this version.

The mods (widescreen, camera distance, analog stick, fast loading) and the [HD texture tool](https://github.com/BenGlut/GrandTheftAutoRecomp#hd-textures) are the same as in 0.4.0. The mods are off by default, and experimental.

## Coming from an older version

Unzip 0.4.1 into a new folder and do the first start again with your disc. Then copy from the old `build-release` folder into the new one:

- `saves`: your memory cards;
- `mods/texture-packs`: your HD pack, if you made one. It stays good, no need to make it again.

Keep the old folder until you have seen your saves in the new launcher.

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (on macOS: `brew install cmake ninja python`; on Windows the setup offers to download them). The first build takes about 5 to 10 minutes on an Apple Silicon Mac. No PlayStation BIOS is needed. The [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme) has the steps.

## What is tested

- **macOS (Apple Silicon): played.** This kit was built from the disc, then played without mods, and with HD textures in the first level of the three cities: 50 pictures per second, line gone.
- **Windows and Linux: built, not played yet.** The Windows kit also passed an automatic start test. Reports are welcome.
- Not tested yet: later missions, cut-scenes, a real controller with the analog stick mod, sessions longer than 30 minutes.
