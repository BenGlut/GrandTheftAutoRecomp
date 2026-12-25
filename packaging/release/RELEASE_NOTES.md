Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64, Linux x64.

**No game code, no disc.** On first start, choose your own Grand Theft Auto PAL disc (SLES-00032, CUE/BIN with its eleven tracks). The kit builds the game on your machine.

## New in 0.6.0

**50 pictures a second, a mod that is off by default.** On the PlayStation the city shows about 17 new pictures a second. With **50 pictures a second** turned on in **Mods**, the game draws two more between them: the camera, cars and people move in smaller steps. The game keeps its speed.

- It works in the city. Menus, the map and the movies do not change.
- It needs a faster computer: about half as much processor again (measured on an Apple M1).
- If the game slows down, turn **VSync** off in the video settings.

The other mods, and the game without mods, have not changed.

## Coming from an older version

Unzip 0.6.0 into a new folder, do the first start again with your disc and quit the game. Then copy from the old folder:

- `card1.mcd` and `card2.mcd` into the new `saves`. The old ones are in `saves`, or in `build-release/saves` up to 0.4.0;
- your HD pack, `build-release/mods/texture-packs`, to the same place.

Keep the old folder until you see your saves in the new game.

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (on macOS: `brew install cmake ninja python`; on Windows the setup offers to download them). The first build takes about 5 to 10 minutes on an Apple Silicon Mac. No PlayStation BIOS is needed. Steps: [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme).

## What is tested

- **macOS (Apple Silicon):** built from the trial zip and the disc. The switch made the 66 pictures in 43 seconds; after a Cancel, the next start of the launcher makes them. Then Liberty City: full speed, sound, HD textures.
- **Windows and Linux: built, not played yet.** Automatic tests make and cancel a made-up pack on both. Reports welcome.
- Not tested yet: later missions, cut-scenes, a real controller with the analog stick mod, sessions longer than 30 minutes.
