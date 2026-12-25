Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64 and Linux x64.

**No game code, no disc.** On first start, choose your own Grand Theft Auto PAL disc (SLES-00032, CUE/BIN with its eleven tracks). The kit generates the game C from it and builds the game on your machine, then later starts go straight to the game.

## New in 0.4.1

- **HD textures: the thin line beside some cars is gone.** It also showed at the edge of some walls and ground tiles. The fix is in the framework ([psxrecomp #1183](https://github.com/RetroPortingToolKit/psxrecomp/pull/1183)). A pack you made with 0.4.0 stays good: copy it, no need to make it again.

Checked on macOS on the same moments of the three cities, before and after. Without HD textures, nothing changes in this version.

## Since 0.4.0

- **Score at the edge of the wide picture**, with the Widescreen mod; an option puts it back in the original position.
- **HD textures from your own disc**: `tools/gta_hdpack.py` makes a pack four times larger. It is a cleaner version of the original art, not new art, and it is not in the download, because it is made from the game's artwork. How to use it: [HD textures](https://github.com/BenGlut/GrandTheftAutoRecomp#hd-textures).

The other mods (widescreen, analog stick, camera distance, fast loading) are included. All are off by default, and experimental: later missions and cut-scenes are not tested with them.

## Coming from an older version

Unzip 0.4.1 into a new folder and do the first start again with your disc. Then copy your old `build-release/saves` folder into the new `build-release` folder. If you made an HD pack, copy the folder `build-release/mods/texture-packs` too. Keep the old folder until you have seen your saves in the new launcher.

## What you need

CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (on macOS: `brew install cmake ninja python`; on Windows the setup offers to download them). The first build takes about 5 to 10 minutes on an Apple Silicon Mac. No PlayStation BIOS is needed: the free OpenBIOS is included. The [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme) has the steps.

## What is tested

- macOS (Apple Silicon) is tested. The Windows and Linux kits are built and checked by CI but not played yet: reports are welcome.
- Works: boot and intro movie, language selection, menus, player select, the city map, the game's own demos, the first Liberty City mission (walking, entering a car, driving), Vice City and San Andreas (first levels), memory-card saves, the English, French, German and Italian texts, radio (CD audio) and sound effects.
- Not tested yet: later missions, cut-scenes, sessions longer than 30 minutes.
