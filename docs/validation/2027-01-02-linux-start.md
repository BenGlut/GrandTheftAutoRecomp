# Linux build and start validation — 2027-01-02

The public v0.7.2 Linux kit built and reached the Grand Theft Auto main menu on
Ubuntu 24.04.5 x86_64. This validates compilation and startup only.

## Kit and disc identity

- Release: `v0.7.2`, public asset `968608056`, target `main`.
- Archive: `GrandTheftAutoRecomp-0.7.2-linux-x64.zip`, 58,172,368 bytes.
- SHA256: `863c77f4b8b77aef8d70cf6769a6f80850fba5b8f2433ca86b5d220c3dc0afb3`.
  The cached archive matched the published asset digest.
- Kit version: 0.7.2; framework pins: psxrecomp `96d2f9806f`, recomp-ui `c40e9d59d1`.
- Program: `Grand_Theft_Auto`.
- Disc: Europe PAL SLES-00032 (En,Fr,De,It) (EDC), CUE with all eleven BIN tracks.
- Track 01: 93,873,024 bytes; MD5 `497b4a4ab1488456804ba6fdca91828e`,
  matching the kit configuration.

## Observed result

The normal setup completed generation and the native build in 582 seconds, then
reopened `build-release/Grand_Theft_Auto`. The bundled overlay toolchain was active
and the SLES-00032 configuration loaded. The run recorded frame 6340 and two code
files compiled while running, then ended with exit status 0.

The retained startup captures were visually checked: the DMA introduction and the
GTA main menu appeared. The menu showed New Game, Options, Controls, Load Game and
View Credits. This is game output beyond the setup window.

## Limits

No interactive mission, walking or driving was tested. This run establishes no
claim about gameplay, fluency, sound, HD textures, saves or settings. Frame 6340 is
a startup observation, not a performance measurement. No runtime, engine, kit or
version change was needed for this validation.
