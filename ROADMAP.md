# Roadmap

State of the Grand Theft Auto (Europe, SLES-00032) port and what comes next. Technical details
are in [NOTES.md](NOTES.md).

## Works (0.1, 2026-12-20, macOS arm64, OpenGL)

- Disc check, generation of the boot program, ahead-of-time compilation of `GTA.EXE` (the whole
  game) from the original disc; native build in about 5 minutes.
- Boot, intro movie (MDEC), language selection, main menu, player select, USA map, loading
  screens, attract-mode demos.
- Liberty City, mission 1: walking, entering a car, driving, traffic and pedestrians.
- Radio (CD audio tracks 2-11) and sound effects; full speed (50 Hz PAL), no audio underruns.
- Plain upstream psxrecomp and recomp-ui: no framework fork or patch needed.

## Not tested yet

- Vice City and San Andreas, later missions, cut-scenes (`CUT0..5.STR`) and credits.
- Memory-card saves (Load Game, saving at a phone).
- French, German and Italian.
- Long sessions (stability over an hour of play).
- Windows and Linux builds.

## Known issues

- Debug tooling only: in the 512-pixel-wide front end, the debug server's `screenshot` command
  returns the clear colour under OpenGL although the window is correct. `present_shot` works.
  To report upstream.

## Next steps

1. **Coverage**: play through all three cities and a few missions each; save and load a memory
   card; check every language; long-session test. Fix what breaks in config, mods or the
   framework (with an upstream PR), never in generated code.
2. **Upstream**: report the debug `screenshot` issue. (Listed in psxrecomp's README games table
   since [#1152](https://github.com/RetroPortingToolKit/psxrecomp/pull/1152).)
3. **Widescreen**: GTA is a top-down 2D/3D hybrid. Find where the game sets its view width and
   culling (map blocks drawn around the camera) and widen both, as a mod package
   (`gta.widescreen`), following Micro Machines V3's approach (`mmv3.widescreen`).
4. **Quality of life mods**: camera zoom options, faster loading, controller layouts (analog
   stick for driving), as C plugins with function overrides under `mods/plugins/` and packages
   under `mods/preloaded/packages/`.
5. **Packaging**: done in v0.1.0. Self-compile kits (no game code) for macOS, Windows and Linux
   are built by CI from the `release` branch when a `vX.Y.Z` tag is pushed. The macOS kit was
   installed from the disc and played; the Windows and Linux kits still need a player's test.
6. **Other releases**: The North American and Japanese releases would need their own disc
   identities and AOT profiles.
