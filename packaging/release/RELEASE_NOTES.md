Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64, Linux x64.

**No game code, no disc.** On first start, choose your own Grand Theft Auto PAL disc (SLES-00032, CUE/BIN with its eleven tracks). The kit builds the game on your machine.

## New in 0.5.0

**HD textures: one switch in the launcher.** Open **Mods** and turn on **HD textures (from your disc)**. The launcher makes the pack from your disc once, in about a minute, with a progress bar and a Cancel button. Then press Play.

- A pack made with 0.4.0 or 0.4.1 is used as it is.
- If the framework's own **HD Texture Packs** switch is on too, the folder chosen there is used instead.
- Needs OpenGL; choose an internal resolution of 4x or more to see it.

The switch comes from Micro Machines V3 Recompiled; its fix for Windows is by [Gregware-p](https://github.com/Gregware-p). The other mods have not changed.

## Coming from an older version

Unzip 0.5.0 into a new folder and do the first start again with your disc. Copy from the old `build-release` folder into the new one:

- `saves`: your memory cards;
- `mods/texture-packs`: your HD pack, if you made one.

Keep the old folder until you see your saves in the new launcher.

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (on macOS: `brew install cmake ninja python`; on Windows the setup offers to download them). The first build takes about 5 to 10 minutes on an Apple Silicon Mac. No PlayStation BIOS is needed. Steps: [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme).

## What is tested

- **macOS (Apple Silicon):** built from the trial zip and the disc. The switch made the 66 pictures in 43 seconds; after a Cancel, the next start of the launcher makes them. Then a short drive in Liberty City: full speed, sound, HD textures.
- **Windows and Linux: built, not played yet.** Automatic tests make and cancel a made-up pack on both. Reports welcome.
- Not tested yet: later missions, cut-scenes, a real controller with the analog stick mod, sessions longer than 30 minutes.
