# NOTES — Grand Theft Auto (Europe) recompilation

Working log for the psxrecomp port of **Grand Theft Auto (Europe) (En,Fr,De,It)**, SLES-00032
(DMA Design / BMG Interactive, 1997). Facts here were read from the user's own disc; no disc
bytes are committed.

## Disc

Redump-style multi-track BIN/CUE, 11 tracks:

| Track | Type | Size | Notes |
|---|---|---|---|
| 01 | MODE2/2352 data | 93,873,024 B (39,912 sectors) | ISO 9660 file system |
| 02-11 | CD audio | 11-117 MB each | Radio stations; also listed in the ISO as `MUSIC/*.WAV` |

Track 01 digests (also in `game.toml [prepare_disc]`): MD5 `497b4a4ab1488456804ba6fdca91828e`,
SHA-1 `1ed30c16b3278af68a0ebcc76abbafbf0b5b3761`, CRC32 `4bd3d587`.
The other European pressing (no "(EDC)" in its Redump name, also accepted since 0.6.3): same size, same boot program and TOC
fingerprint, MD5 `ec46c789e9db39d1b47f8e2633154a61`, SHA-1 `41eb01a659b69d806d9a592b35cf82a4e2907d44`, CRC32 `37532070`
(from a user's report and a public catalog; we do not own that disc).
Netplay disc fingerprint (11 tracks): `d4260c86…d80d5522` (full value in `game.toml`).

### File system (Track 01, sorted by LBA)

| LBA | Size | File | Format |
|---|---|---|---|
| 23 | 72 | `SYSTEM.CNF` | `BOOT = cdrom:\SLES_000.32;1`, TCB 4, EVENT 10, STACK 0x801FFFF0 |
| 24 | 309,248 | `SLES_000.32` | PS-X EXE, **loader** (see below) |
| 175 | 1,161,216 | `GTA.EXE` | PS-X EXE, **the game** |
| 742-3477 | 0.8 KB-1.6 MB | `*.VSR` (12 files) | DMA "VSR3" resource containers (below) |
| 3915-37069 | 4-30 MB | `FULL.STR`, `CREDITS.STR`, `CUT0..5.STR` | MDEC movies (sector header `0x80010160`) |
| 40062-279144 | 9-101 MB | `MUSIC/*.WAV` | ISO entries that point **into the CD-DA tracks** 02-11 (no data of their own in Track 01) |

`MUSIC/`: MENU, HIPHOP, FUNK, CHART, DANCE, ROCK, COUNTRY, AMBIENCE, POLICE15, TECHNO (the
radio stations, played as CD audio). The runtime must play CD-DA from tracks 02-11.

### Executables

| File | Load (t_addr) | t_size | Entry PC | Role |
|---|---|---|---|---|
| `SLES_000.32` | 0x80180000 | 0x4B000 | 0x801C29FC | Boot loader. Linked with PsyQ libcd (CdSearchFile/CdRead, 1996-12 build); references only `\GTA.EXE;1`. Loads GTA.EXE and starts it. |
| `GTA.EXE` | 0x80010000 | 0x11B000 | 0x80118CDC | The whole game: frontend, cities, missions, FMV (`\FULL.STR`, `\CUT%d.STR`, `\CREDITS.STR`), every `.VSR`. |

Both headers say "Sony Computer Entertainment Inc. for Europe area"; gp = 0, stack 0x801FFFF0.
GTA.EXE ends at 0x8012B000, below the loader (0x80180000): the two images do not overlap, so
the loader can read GTA.EXE straight to its final address.

How the loader starts the game (disassembly of SLES_000.32): `0x801C287C(path="\\GTA.EXE;1",
exec*)` finds the file (CdSearchFile), reads its 2 KB PS-X header, copies the 0x3C-byte exec
block from header offset 0x10, CdReads the image to t_addr; then `EnterCriticalSection`
(syscall 1) and `0x801C3834` = BIOS A0h:43h `Exec(exec, 1, 0)` with stack 0x801FFFF0.

Consequence for psxrecomp: the scaffold recompiles only the boot EXE (`SLES_000.32`, 2,543
functions). GTA.EXE is "overlay" code from the runtime's point of view, so:
- `aot/overlays.json` (method `psx_exe`, one record, `static_output`) compiles it ahead of time:
  41,928 audited static variants in 3 files (one is 160 MB of C); `title.toml [build]
  static_overlays = true` links them;
- `[runtime] overlay_region_floor = "0x10000"` (the default floor is the boot EXE text end,
  0x801CB000; same case as Gran Turismo's secondary EXEs).

### VSR resource containers

Every `.VSR` starts with the tag `3RSV` ("VSR3" stored little-endian) and a u32 size = file
size - 8, then a header and little-endian four-character chunk tags read backwards in a hex
dump: `OFFS`, `DIRC`, `VSRN`, `STRT`, `FONT`, `DATA`, `LIST`, `INT `. Files:

| File | Size | Probable content |
|---|---|---|
| `NYC.VSR`, `MIAMI.VSR`, `SANB.VSR` | 0.88-0.94 MB | The three cities (Liberty City, Vice City, San Andreas) |
| `MISSION.VSR` | 949 KB | Mission scripts / data |
| `FRONTEND.VSR`, `LOADING.VSR` | 0.41-0.43 MB | Menus, loading screens |
| `AUDIO.VSR` | 1.58 MB | Sound bank |
| `PALETTES.VSR` | 330 KB | Palettes |
| `GAMEFONT.VSR`, `FNT_8X8.VSR` | 48 KB, 9 KB | Fonts |
| `DEMO.VSR` | 3 KB | Attract-mode demo data |
| `GTAMOG.VSR` | 864 B | Unknown (small table) |

Not yet checked: whether any VSR carries executable code (no PS-X EXE magic in them).

## Framework

- psxrecomp upstream master `76458d96` (2026-12-20); recomp-ui master `e27061e`.
- Project created with the current upstream entry `tools/title.py add` (title.toml +
  `cmake/PsxTitle.cmake`; generated C lives in `build/generated/game`, never committed). The
  older `setup_project.sh` scaffold named in GETTING_STARTED.md is retired upstream.
- Work folder outside the repo: `~/Documents/GTARecomp` (logs/, tools/, analysis/ with extracted
  disc files — never committed).

## Build (macOS arm64)

`python3 psxrecomp/tools/title.py build --project-root . --mode quick --cmake-arg=-DCMAKE_BUILD_TYPE=Release --jobs 3 --disc <cue>`
(dev mode with optimized code: keeps the TCP debug server). Generate + AOT + build: about 5 min,
peak 4.7 GB (clang on the 160 MB AOT shard). `--mode release` drops the debug server.
OpenBIOS only; the SCPH1001 backend is skipped (no retail BIOS image), which is fine.

## Testing with the debug server

Port **4371** (`--debug-port 4371`): Micro Machines V3 sessions on this Mac use 4370.
Work-folder tools (`~/Documents/GTARecomp/tools`): `run_game.sh`, `dbg.py`, `press.sh`,
`burst.py`, `pshot.sh`, `vram_dump.py` + `vram_png.py`, `png_stats.py`.

- In the 512-pixel-wide front end (language select, menu), the debug `screenshot` command
  returns only the clear colour (0x0421) under OpenGL while the window shows the screen
  correctly. Use `present_shot` (the composed present surface) there. In 320-wide gameplay
  `screenshot` works. The software renderer (`--renderer software`) shows both correctly.
  To report upstream (debug tooling, not a game problem).
- Pad words (active low): Cross 0xBFFF, Square 0x7FFF, Triangle 0xEFFF, Circle 0xDFFF,
  Start 0xFFF7, Up 0xFFEF, Down 0xFFBF, Left 0xFF7F, Right 0xFFDF.
- During the first game after a build the engine compiles two overlays (0x00002000 and 0x0011E000) into
  `build-release/cache`. Before and after that, a few sound effects differ slightly on the same recorded
  drive (35 dB under the whole; the pictures are the same). It is the same in 0.5.0 and 0.6.0. Compare two
  builds in the same state: both before their first game, or both after it.
- Asking the debug server for a value every few ms misses changes: it counted 47 new pictures a second where
  there were 50. Count with the write trace (`wtrace_add`, `wtrace_dump`) on the word of the last flip,
  0x8003C55C.

## Boot path (verified 2026-12-20)

1. OpenBIOS -> SLES_000.32 -> Exec GTA.EXE (frame ~91).
2. DMA Design / BMG intro movie (FULL.STR, MDEC), skippable with Start.
3. Language select (flags; 512x256 PAL, double buffer at (256,0) / (128,256)).
4. Main menu: New Game, Options, Controls, Load Game, View Credits. Idle -> attract demos.
5. New Game -> player select (Travis) -> USA map -> Liberty City "1: Gangsta Bang" ->
   loading screen -> gameplay (320x256, buffers (256,0) / (576,0)).
6. In game (layout One): Cross walks and accelerates, Square enters and leaves a car, R1 brakes
   (checked 2026-12-23); traffic, pedestrians, district banner ("Southwest Park"), "BUSTED!" in a demo.
7. Audio: CD-DA radio (`cd_in` tap audible) and SPU output audible, 0 underruns.
8. Speed: ~50 frames/s (PAL), VSync wait is ~37% of guest time in gameplay.

## Camera, view and widescreen (GTA.EXE)

The city is projected in software (a divide per vertex): the game never uses the GTE.

- **View record** at 0x8002B558, written by `0x80081B5C(width, height)`: +0 / +4 screen centre
  (160, height / 2), +8 / +12 width and height (320, 256), +16 / +20 the same in 16.16,
  +24 / +28 / +32 camera X / Y / Z, +36 scaled focal, +40 focal. `0x800D4234(x, y, z, focal)` writes
  the camera part each frame (from the camera update 0x800D4F60). World unit: 64 per block; the
  camera rises and the focal drops as the player speeds up.
- **Game frame** 0x800EE6BC: background quad, city draw 0x80079850, camera update, then
  0x80079DC8 computes the blocks for the next frame. Its records (renderer 0x80026A34 + 36,
  40 bytes per height level, 7 levels) hold the screen-centre blocks, block size, screen origin
  and block counts. The projected vertex grid holds 64 x 64 blocks.
- **Visible world rectangle** `0x800D4138`: x0 / x1 / y0 / y1 at 0x8002B544..0x8002B550, half width at
  0x8002B554. Traffic and pedestrian spawning and object activity use it with margins of
  64 to 640 units.
- **Face rejects**: 0x800E73AC, 0x800E7564, 0x800E771C, 0x800E7960 drop a face whose corners are all
  left of 0 or right of 320.
- **Primitive buffers**: two objects through the pointer at 0x80018F34 ({index, object, object});
  each has base / used / capacity (29400 bytes) / count at +376, set once per level by
  `0x8010C110(context, buffer, bytes)`. A full buffer makes the allocator 0x8010B59C return 0; callers do
  not check, and faces go missing.
- **Object list**: pointers in the scratchpad (256 at most, no check): at most 100 seen in 16:9
  with the camera forced to its highest point over Liberty City.
- **Camera limits**: `0x800D4C20` clamps height to 16..716 and focal to 60..500. To force a zoom in tests,
  write the height offset at 0x8002B4AC (negative = higher) and the focal offset at 0x8002B4A8.

`gta.widescreen` (`mods/plugins/gta_widescreen.c`, sites in `game.toml`) widens the block range, the
world rectangle and the face rejects by the framework's native-wide reveal. In 16:9 the highest
camera fills 96% of a stock packet buffer in San Andreas and needs twice its size in Liberty City,
so the mod moves both buffers to 256 KiB each at 0x80200000 (it asks for the framework's 8 MB RAM).

In-game display (all of it drawn by 0x800B95C4): score block 0x800B7530, whose right edge is the view width - 10,
kept in s5; weapon and ammunition 0x800B720C, pickups 0x800B6D84, counters 0x800B7050 and 0x800B712C, pager
0x800B8F60 (all from x = 10); messages 0x800B7D24 and wanted level 0x800B80B0 (centred); briefing 0x800B843C.
They share the sprite draw 0x800E8F14, the text draw 0x800B5920 and the scrolling text 0x800B5974. The mod's
`hud` option moves s5 at 0x800B75EC, and x at the entry of the shared draws when the return address is one
of the left-hand callers. The view width itself cannot be used: it also centres the messages.

`gta.camera` changes only the height passed to `0x800D4234` (hook at 0x800D4FC4, height at sp+24), so the
game's own zoom logic keeps its stock numbers; it uses the same larger packet buffers.
The opening zoom of a level starts at focal 80, where a high camera would show more blocks than the 64 x 64 grid
holds, so the mod caps the raised height by the focal (56 blocks across, plus the game's margin).

## Player, controls and loading (GTA.EXE)

- **Followed target**: type at 0x8002B5B0 (0 vehicle, 1 and 2 on foot), index at 0x8002B5B4. `0x800808D0` returns
  its record (character 0x800409E8, car 0x800403F0): X +0, Y +4 (16.16), Z +8, speed +16 (never negative, even
  in reverse), heading +18 (0..1023). Heading a moves along (sin a, cos a), y down the screen; left increases it.
- **Buttons**: each pad button has a fixed key code (table around 0x8003BEF0: pad mask, code, 10 bytes per entry).
  The chosen layout is copied to 0x80044770: 11 codes (left, right, forward, backward, ...). The five
  layouts are at 0x8002648C, 56 bytes apart. Key events go through a queue at 0x80034840.
- **Turning is digital**: only the sign counts. On foot a new press turns by 16, then a held button by 16 per
  vblank. The game reads the buttons once per game frame (about 3 vblanks); a press shorter than that
  can be lost.
- **Loading** is bound by the CD drive: first level 865 frames stock, 338 at 4x, 241 at 16x. Instant
  delays gain nothing more and made the game run too fast for a moment, so the mod stops at 16x.

`gta.analog` turns the stick into button presses (the framework's pad transform); it never writes the game's
state. It is active only while a target is followed, so menus and pause keep the stock stick handling.
To test it without a controller, use `set_input` with `"layer":"host"`: in the release build type this
works only with `--headless`.

## Textures and the HD pack

- **.VSR archives** (`3RSV`; entry count at +0x18, 40-byte entries from +0x38: offset, size, name, index, type, ...,
  width, height, bits). The data starts 8 bytes after the offset. Type 25 is a texture page (256 wide, 4 or 8 bits
  per texel), 27 a palette page (256 colours per row), 26 an index of 12-byte records: w, h, u, v (0 = 256), page
  entry, palette entry, first colour, flags; page 65535 is an empty glyph. Names are in the `TRTS` block.
  AUDIO, DEMO, FNT_8X8, MISSION and PALETTES have no index; GTAMOG has another layout.
- Pages are uploaded to VRAM whole and unchanged, so the CRC-32 of the page on the disc is the hash the framework's
  HD texture loader looks for: `<name>-texture-replacements/HHHHHHHH-index.png` next to a `Hashes.ini`.
  Index images (red = palette index) follow every palette, so car and clothing colours keep working.
- `tools/gta_hdpack.py` writes such a pack from the player's disc: each rectangle of the index alone, 4 times
  larger, with a Mitchell filter in colour space that goes back to the palette. Tiles are first undithered
  (average with neighbours of nearly the same colour); sprites and letters get one Scale2x pass first.
  Scale2x alone turned the dithered road markings into rows of diamonds.
- Lone transparent texels in solid tiles are filled: once the rest is smooth, grass showed black dots.
- Known flaw, in the framework: a sprite whose rectangle starts at row 0 of its page (some cars) can show a thin line
  on that side. `hd_texel` in gpu_gl_renderer.c averages several points per pixel; one just above row 0 wraps
  to row 255, then is clamped to the last row of the sprite. Fixed by [psxrecomp #1183](https://github.com/RetroPortingToolKit/psxrecomp/pull/1183),
  proposed upstream. Tested here on 2026-12-25: nine saved moments in the three cities, same frames with and without
  the fix. Only lines 1 to 2 pixels wide at the edges of cars, walls and ground tiles change; without a pack nothing changes.
  The framework on `main` does not have it yet; the release kits do since 0.4.1.
- The small black dots on the left of the round street objects in San Andreas are in the original art, not a flaw.
- Measured on 2026-12-24 and 25, OpenGL at 4x, first level of the three cities: 66 pages, 99.9% of textured
  draws replaced, about 50 frames/s, 264 MiB decoded (the loader preloads up to 512 MiB), 320 to 540 MB of
  process memory (highest with widescreen and the far camera).
- In tests, turning `hd_textures replacements` off and on again forgets the uploads already tracked: take
  the HD picture first.

- **Dithering stays at the engine's default.** The game never sets GP0(E1h) bit 9, so the console's pattern is never
  drawn and the three `[video] dithering` modes give the same picture. Read on 2026-12-30 (`gpu_state`, HD on): 0 of 60
  reads in each of the front end, standing and walking in Liberty City, and its pause menu.

## Log

- 2026-12-20: disc inventoried; project scaffolded with `title.py add`; AOT profile for GTA.EXE;
  boots to gameplay in Liberty City (OpenGL), walking and driving tested.
- 2026-12-21: README GIF and screenshots captured at 1080p internal resolution (present_shot
  burst; the debug server no longer has pause/step, so captures are resampled by guest frame).
- 2026-12-24: analog stick, camera distance and fast loading mods written and tested in Liberty City.
- 2026-12-24: widescreen mod written and tested in the first level of the three cities.
- 2026-12-23: control table corrected from the game's Controls menu (layouts One to Five) and
  tested in game: Square enters and leaves a car, R1 brakes (Cross + R1 holds the car nearly
  still, Cross + R2 does not). Earlier notes said otherwise.

## Open questions

- Tested 2026-12-24: Vice City / San Andreas (first levels), memory-card saves, the four languages.
  Later missions: not tested. Renaming the player `TURF` opens every level (built-in code), handy
  for tests.
- Tried 2026-12-29 (by script, addresses of SLES-00032): score `0x8002B49C`; chosen level `0x80025F48` (0..5, also the
  number in `CUT%d.STR`), city `0x80025F44`, opened levels `0x80025F90` (`0x0FC0` = all six, the bits `TURF` sets).
  The next screen is word +120 of the object at `0x800186F8`: 7 asks for the cut-scene (player `0x800E1A48`).
  Open: what the mission engine sets when a level is won. A score of 1000000 only opens the call to the last meeting.
- Two places for the cards of a kit, whatever its version: `saves/` beside the program (the built game
  writes `../saves` in its settings), or `build-release/saves` when the setup window saved a `settings.toml`,
  which the setup program copies as it is (`dir = "saves"` then counts from `build-release`).
