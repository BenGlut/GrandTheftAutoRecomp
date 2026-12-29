# Changelog

Newest first. Versions follow `0.MINOR.PATCH`: MINOR for something new for the player, PATCH for corrections only.

## 0.7.2 - 2026-12-30

### Fixed

- Cars keep their size as they move. The game works out the four corners of each sprite with fractions of a dot and then cuts them
  off, so one side stepped a dot and the other did not: a car's width jumped by 1.1 console dot while it drove (0.45 at most now, on
  the same kind of drive). The picture now keeps the fractions (mod Steady car size, on by default; only the drawing changes:
  `mods/plugins/gta_steady_cars.c`). People and objects go through the same routine; only a car was measured.
- Windows: the game builds from a long folder. It stopped past 70 characters; the limit is now 128, and past it the setup window
  says so instead of failing on a line about CMake. Compiler variables left on the computer (`CFLAGS`...) no longer stop the
  build, and a failed build names its first error.

### Changed

- Newer framework, the same branch (see `framework_pins.txt`). The game is built again; the HD pack is kept.

## 0.7.1 - 2026-12-28

### Changed

- Newer framework, the same branch (see `framework_pins.txt`): with HD textures on, a burst of large flat shapes no longer delays
  pictures (found in another game, not seen in this one); a CD drive answer and the build of the game are corrected.
  The pictures of the HD pack are those of 0.7.0.

## 0.7.0 - 2026-12-28

### Changed

- HD textures are now **DualPass HD**: after our clean-up pass, an AI (Real-ESRGAN) redraws buildings, pavements, people,
  objects, letters and menus. Roads and vehicles keep the first pass: the AI made the road surface wavy, and the game draws
  a damaged car while it runs, so a hit car would change its style. Road tiles are recognised by the tint of each city's
  road, measured on its own map.
- The switch is now **DualPass HD textures (from your disc)**, with an option to leave the AI out. The pack is made again
  once, in `mods/texture-packs/SLES-00032-dualpass`: a few minutes, and Real-ESRGAN (about 50 MB) is downloaded once. It
  needs a graphics card with Vulkan or Metal; without one, or without a network, you get the first pass. The old folder
  `mods/texture-packs/SLES-00032` is no longer used: you can delete it.
- Newer framework, the same branch: see `framework_pins.txt`.

## 0.6.3 - 2026-12-28

### Fixed

- The other European pressing of the disc (no "(EDC)" in its Redump name): 0.6.2 accepted the disc, then **Generate & rebuild** still
  stopped with an error, because `aot/overlays.json`, which compiles the game ahead, named only the "(EDC)" disc. It now names both
  (`disc_set`). Tried with a simulated second disc (our data track with four bytes changed in one sector); the real one is still not
  tried. Nothing changes with the "(EDC)" disc.

## 0.6.2 - 2026-12-28

### Fixed

- Accepts the other European pressing of the disc, the one whose Redump name has no "(EDC)". Setup refused it at Generate & rebuild
  ("disc digests not in prepare_disc.known_*", issue 1). Same program and same track list as the "(EDC)" one; we do not own that
  disc and could not play it ourselves.
- Newer framework: a short gap in the sound in a first play on macOS, a game folder moved or copied then built again, and saves deleted
  when the CMake generator changed.
- Updating: a new version unzipped over an older folder now says so and asks for Generate & rebuild (`codegen_setup.c`). Before, the old
  game still started and nothing said it. Saves, settings, mods and the HD pack stay. The update compiles everything again, whatever the
  dates of the files are.
- Setup on macOS with a Python from python.org: this Python has no root certificates, so a download failed, only a log said it, and a part
  of the game's code ran interpreted, slower. The engine now finds the system's certificates.
- HD textures: every drawing of the French menus has its HD picture (a few tiny ones kept the original). They cross two uploads of one texture
  page, and the engine now puts the two pictures together. Counted on the menus, load game, credits page and player: all of them.

### Changed

- Newer framework, the same branch: see `framework_pins.txt`.

## 0.6.1 - 2026-12-27

### Fixed

- Analog Stick mod (off by default): the menus answer from the start, and START pauses the game in the city. Since 0.3.0, with this mod on
  and the launcher's usual settings, the menus ignored the buttons for about the first minute: the mod let an analog pad through where
  the game reads only a digital one (`mods/plugins/gta_analog.c`). Measured in 0.6.0; the older versions carry the same code.
- HD textures: a damaged car, and a car with an open door, keep their HD picture. The game puts these pictures together while it
  runs, so no pack made ahead can hold them: `mods/plugins/gta_hd_cars.c` makes them at that moment, with the method of the pack tool
  (`tools/test_hd_sprite.py` compares the two, byte by byte).
- HD textures: the legal text of the start and the empty boxes of the "load game" page are in the pack.
- Memory: the player's program no longer carries the engine's diagnostic recorders (`PSX_BUILD_MODE=release` in `CMakeLists.txt`).
  Two drives of ten minutes on a Mac mini: 358 and 396 MB at the start, 360 and 361 MB at the end, level from the fourth minute. The same
  source with the recorders: about 740 MB at the start, 843 MB at the end and still growing (561 MB in the other drive, after a sudden fall
  that macOS probably made).
- Speed: without these recorders the game keeps its pace with every mod on. Fifteen seconds of driving in Liberty City on an M1 MacBook, HD
  textures at 4x: 49.7 to 49.8 Hz and no sound gap (four runs); the same source with the recorders: 30.5 and 33.5 Hz, 17 to 20 gaps.

### Changed

- The HD pack is made again once, about a minute, when the launcher opens with HD textures on.
- The framework's Playable Replays are off by default (Mods). Files already in `saves/replays` can be deleted.
- Newer framework: the engine branch our games share (`kit-common`), see `framework_pins.txt`.

## 0.6.0 - 2026-12-26

### Added

- 50 pictures a second in the city: a mod, off by default. The game draws two more pictures between its steps; its speed does not change.

## 0.5.0 - 2026-12-25

### Added

- HD textures: a switch in the launcher's Mods page makes the pack from the player's own disc, with a progress bar and a Cancel button
  (from Micro Machines V3 Recompiled; its fix for Windows is by Gregware-p). Packs made with 0.4.0 and 0.4.1 stay good.
- `tools/assets/selftest_launcher.py`: tests the tool the way the launcher starts it, without game data, on Linux and Windows.

## 0.4.1 - 2026-12-25

### Fixed

- HD textures: the thin line beside some cars, and at the edge of some walls and ground tiles, is gone
  ([psxrecomp #1183](https://github.com/RetroPortingToolKit/psxrecomp/pull/1183)). An HD pack made with 0.4.0 stays good.

## 0.4.0 - 2026-12-25

### Added

- Widescreen mod: the score moves to the right edge of the wide picture, the weapon, pickups, counters and pager to the left edge.
  An option puts them back in the original place.
- HD textures: `tools/gta_hdpack.py` makes a pack four times larger from the player's own disc.

### Known issues

- With HD textures, a thin line can show beside some cars. Fixed in 0.4.1.

## 0.3.0 - 2026-12-24

### Added

- Three mods, off by default: Analog Stick, Camera Distance (125%, 150% or 200%) and Fast Loading (the first level in about 5 seconds
  instead of 17).

## 0.2.0 - 2026-12-24

### Added

- Widescreen mod, off by default: more of the city on both sides, in 16:9 or to fit the window.

### Fixed

- The README in the kit gives the right place for the saves: `build-release/saves`.

## 0.1.0 - 2026-12-23

### Added

- The game as a kit for macOS (Apple Silicon), Windows x64 and Linux x64: it is built on the player's computer from their own disc.
- Boot, menus, the first level of the three cities, memory-card saves, radio, four languages. The free OpenBIOS is included.

### Known issues, all versions

- Windows and Linux are built and checked automatically, not played.
- Later missions, cut-scenes and sessions longer than 30 minutes are not tested.
