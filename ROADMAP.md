# Roadmap

State of the Grand Theft Auto (Europe, SLES-00032) port and what comes next. Technical details
are in [NOTES.md](NOTES.md).

## Works (0.1, 2026-12-20, macOS arm64, OpenGL)

- Disc check, generation of the boot program, ahead-of-time compilation of `GTA.EXE` (the whole
  game) from the original disc; native build in about 5 minutes.
- Boot, intro movie (MDEC), language selection, main menu, player select, USA map, loading
  screens, attract-mode demos.
- Liberty City, mission 1: walking, entering a car, driving, traffic and pedestrians.
- Vice City and San Andreas, first level of each: walking, taking a car, driving (2026-12-24).
- Memory card: save from the map, quit, restart, Load Game; name and scores come back.
- Save after play, from the screen that follows a level, then restart and load: Liberty City and Vice City (2026-12-29;
  the score and the access to Vice City set by the test script).
- The six end cut-scenes (`CUT0..5.STR`) show and move when a test script asks for them (2026-12-29; no level won, not
  watched to the end, sound not checked).
- English, French, German and Italian menus and first mission text.
- 30 minutes of random play in Liberty City at 50 Hz with stable memory (330-420 MB).
- The released macOS kit installed through its setup window, up to the running game.
- Radio (CD audio tracks 2-11) and sound effects; full speed (50 Hz PAL), no audio underruns.
- Plain upstream psxrecomp and recomp-ui: no framework fork or patch needed.

- Widescreen mod `gta.widescreen` (16:9 or fit to window, off by default): the three cities, on foot
  and driving, up to the highest camera; pause, menus and loading screens (2026-12-24). Score at the right edge, weapon,
  ammunition, pickups, key, counters and pager at the left edge, messages centred; with the other mods and HD
  textures too (2026-12-25; the left-hand parts were forced on in memory, not earned in play).
- Comfort mods, off by default, tested in the first level of Liberty City, then opened in Vice City and
  San Andreas together with widescreen (2026-12-24):
  `gta.analog` (left stick, by direction or proportional), `gta.camera` (125 to 200% distance),
  `gta.fast-loading` (first level in about 5 s instead of 17).
- HD textures: `tools/gta_hdpack.py` makes a pack 4 times larger from the player's disc, shown under OpenGL.
  Since v0.5.0 a switch in the launcher runs it. Menus, map, loading and the first level of the three cities, on foot
  (2026-12-24).

- 50 pictures a second (`gta.smooth`, off by default, in the v0.6.0 kits): 50 new pictures a second in the city; with
  the mod off, the same pictures and sound as v0.5.0 on a recorded drive (2026-12-26).

## Not tested yet

- Completing missions, winning a level, the second level of each city, the cut-scenes as they come in play, credits.
- Sessions longer than 30 minutes.
- Playing on Windows (the 0.7.1 kit was built on a Windows 11 PC and starts up to the language choice) and on Linux (the
  kit is built and checked by CI only).

## Known issues

- Debug tooling only: in the 512-pixel-wide front end, the debug server's `screenshot` command
  returns the clear colour under OpenGL although the window is correct. `present_shot` works.
  To report upstream.

- HD textures, when building from source: a thin line can show beside some cars; see NOTES. Fixed by
  [psxrecomp #1183](https://github.com/RetroPortingToolKit/psxrecomp/pull/1183) (merged on 2026-12-25).

- On the Load / Save Game screens, "No Memory Card present" shows for a moment while the cards are
  read (about 15 seconds), then both cards appear and work. Not known if the console does the same.

## Next steps

1. **Coverage**: complete a few missions in each city, reach the second levels, cut-scenes and
   credits. Fix what breaks in config, mods or the
   framework (with an upstream PR), never in generated code.
2. **Upstream**: report the debug `screenshot` issue. (Listed in psxrecomp's README games table
   since [#1152](https://github.com/RetroPortingToolKit/psxrecomp/pull/1152).)
3. **Widescreen**: done as the mod `gta.widescreen` (see NOTES). Shipped in v0.2.0.
   Score, weapon and pager at the edges of the wide picture since v0.4.0.
4. **Quality of life mods**: camera distance, fast loading and analog stick are done (v0.3.0). Left:
   play longer with them in Vice City, San Andreas and later missions, and test real controllers.
5. **Packaging**: done since v0.1.0. Self-compile kits (no game code) for macOS, Windows and Linux
   are built by CI from the `release` branch when a `vX.Y.Z` tag is pushed. The macOS kit was
   installed from the disc and played; the Windows kit was built and started on a Windows 11 PC; the Windows and Linux kits
   still need a player's test.
6. **Other releases**: The North American and Japanese releases would need their own disc
   identities and AOT profiles.
