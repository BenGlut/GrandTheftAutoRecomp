Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64 and Linux x64.

**No game code, no disc.** On first start, choose your own Grand Theft Auto PAL disc (SLES-00032, CUE/BIN with its eleven tracks). The kit generates the game C from it and builds the game on your machine, then later starts go straight to the game.

## New in 0.4.0

- **Score at the edge of the wide picture**: with the Widescreen mod, the score and lives move to the right edge, and the weapon, pickups, counters and pager to the left edge. Messages stay in the centre. An option in the mod puts everything back in the original 4:3 position.
- **HD textures from your own disc**: a small tool, `tools/gta_hdpack.py`, makes a texture pack four times larger from your disc: smoother streets, buildings, cars, letters and menus. It is a cleaner version of the original art, not new art, and it is not in the download, because it is made from the game's artwork. How to use it: [HD textures](https://github.com/BenGlut/GrandTheftAutoRecomp#hd-textures) in the README.

Both were tested on macOS in the first level of the three cities, at full speed. Known flaw: with HD textures, a very thin line can show beside some cars and the street phones.

The mods of 0.2.0 and 0.3.0 (widescreen, analog stick, camera distance, fast loading) are included. All are off by default, and experimental: later missions and cut-scenes are not tested with them.

## Coming from an older version

Unzip 0.4.0 into a new folder and do the first start again with your disc. Then copy your old `build-release/saves` folder into the new `build-release` folder. Keep the old folder until you have seen your saves in the new launcher.

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (on macOS: `brew install cmake ninja python`; on Windows the setup offers to download them). The first build takes about 5 to 10 minutes on an Apple Silicon Mac. No PlayStation BIOS is needed: the free OpenBIOS is included. The [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme) has the steps.

## What is tested

- macOS (Apple Silicon) is tested. The Windows and Linux kits are built and checked by CI but not played yet: reports are welcome.
- Works: boot and intro movie, language selection, menus, player select, the city map, the game's own demos, the first Liberty City mission (walking, entering a car, driving), Vice City and San Andreas (first levels), memory-card saves, the English, French, German and Italian texts, radio (CD audio) and sound effects.
- Not tested yet: later missions, cut-scenes, sessions longer than 30 minutes.
