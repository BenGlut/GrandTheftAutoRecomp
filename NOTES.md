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

Consequence for psxrecomp: the scaffold recompiles only the boot EXE (`SLES_000.32`). GTA.EXE is
"overlay" code from the runtime's point of view and needs:
- an AOT profile (`aot/overlays.json`, method `psx_exe`, `static_output`) so it is compiled
  ahead of time, like Micro Machines V3's chained EXEs;
- `overlay_region_floor = "0x10000"` in `[runtime]` if the default floor (boot EXE text end)
  keeps 0x80010000 out of the overlay region (same case as Gran Turismo's secondary EXEs).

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

## Log

- 2026-12-20: disc inventoried; project scaffolded with `title.py add`.

## Open questions

- How exactly does SLES_000.32 start GTA.EXE (BIOS `Exec`/`LoadExec`, or its own CdRead + jump)?
  Decides whether the runtime sees a fresh EXE load or plain RAM writes.
- Language selection: menu in GTA.EXE, or chosen by the loader?
