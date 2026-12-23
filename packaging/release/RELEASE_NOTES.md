Grand Theft Auto Recompiled: a self-compile kit for macOS (Apple Silicon), Windows x64 and Linux x64.

**No game code, no disc.** On first start, choose your own Grand Theft Auto PAL disc (SLES-00032, CUE/BIN with its eleven tracks). The kit generates the game C from it and builds the game on your machine, then later starts go straight to the game.

- macOS (Apple Silicon) is tested. The Windows and Linux kits are built and checked by CI but not tested with this game yet: reports are welcome.
- No PlayStation BIOS is needed: the free OpenBIOS is included.
- The whole game (`GTA.EXE`) is compiled ahead of time on your machine.

You need CMake, Ninja, a C/C++ compiler and **Python 3.11 or newer** (on macOS: `brew install cmake ninja python`; on Windows the setup offers to download them). The first build takes about 5 to 10 minutes on an Apple Silicon Mac. The [README](https://github.com/BenGlut/GrandTheftAutoRecomp#readme) has the steps.

**First version (0.1.0).** Works: boot and intro movie, language selection, menus, player select, the city map, the game's own demos, the first Liberty City mission (walking, entering a car, driving), Vice City and San Andreas (first levels), memory-card saves, the English, French, German and Italian texts, radio (CD audio) and sound effects.

**Your saves** are in `build-release/saves`, inside the folder you unzipped. (The README inside the 0.1.0 zip says `saves`: that is wrong.)

**Not tested yet:** later missions, cut-scenes, sessions longer than 30 minutes.
