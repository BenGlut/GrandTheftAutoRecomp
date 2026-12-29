# Release-kit branch: self-compile setup host on the kit framework (see README "Release kits").
# The main branch uses the newer title.toml layout instead.
cmake_minimum_required(VERSION 3.20)
set(PSXRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/psxrecomp" CACHE PATH "Path to psxrecomp")
if(NOT EXISTS "${PSXRECOMP_ROOT}/runtime/runtime.cmake")
    message(FATAL_ERROR "psxrecomp is missing. Run: git submodule update --init --recursive")
endif()

project(Grand_Theft_Auto LANGUAGES C CXX)

set(PSX_SETUP_WIZARD ON CACHE BOOL
    "First-run setup wizard + Generate & rebuild in the launcher" FORCE)
# The launcher shows a progress view while a mod prepares its content. Our only preparer, gta_hd_textures.cpp, uses no UI,
# GL or main-thread service.
set(PSX_LAUNCHER_MOD_COMMIT_WORKER_SAFE ON CACHE BOOL
    "Run mod preparation on the launcher's worker, with progress" FORCE)
include("${PSXRECOMP_ROOT}/runtime/runtime.cmake")

# A program for players leaves out the engine's diagnostic recorders: they fill memory little by little and read the video memory
# back at each field. Set after runtime.cmake: its release mode wants every BIOS translated already, which a setup kit cannot have.
# For development: -DPSX_BUILD_MODE=quick.
if(NOT PSX_BUILD_MODE AND NOT PSX_DEBUG_TOOLS)
    set(PSX_BUILD_MODE release)
endif()

psxrecomp_add_game_runtime(psx-runtime
    PRELOADED_MODS_DIR "${CMAKE_CURRENT_SOURCE_DIR}/mods/preloaded"
    ENABLE_SETUP_WIZARD
    TCP_DEBUG_RELEASE       # opens no port by itself: only PSX_DEBUG_SERVER=1 or the TCP Debug Server mod, for the tests of a kit
    WINDOW_TITLE "Grand Theft Auto"
    DEFAULT_GAME_CONFIG_PATH "game.toml"
    MAX_PLAYERS 1
    APP_ICON "${CMAKE_CURRENT_SOURCE_DIR}/assets/psxrecomp.ico"
    # Game C comes from the player's own disc (psxrecomp_cli.py generate), never committed.
    # GTA.EXE is the static overlay shard of aot/overlays.json.
    # GAME_OVERLAY_STATIC_C must stay before CODEGEN_SETUP_SOURCES (multi-value).
    GAME_OVERLAY_STATIC_C "${CMAKE_CURRENT_SOURCE_DIR}/generated/overlays_static.c"
    GEN_MARKER "generated/SLES_000.32_dispatch.c"
    GEN_FULL_GLOB "generated/SLES_000.32_full_*.c"
    CODEGEN_SETUP_SOURCES "${CMAKE_CURRENT_SOURCE_DIR}/codegen_setup.c"
)

# This repository's own mods, active only through their packages in mods/preloaded.
target_sources(psx-runtime PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}/mods/plugins/gta_widescreen.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/mods/plugins/gta_fast_loading.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/mods/plugins/gta_camera.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/mods/plugins/gta_analog.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/mods/plugins/gta_smooth.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/mods/plugins/gta_hd_textures.cpp"
    "${CMAKE_CURRENT_SOURCE_DIR}/mods/plugins/gta_hd_cars.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/mods/plugins/gta_hd_sprite.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/mods/plugins/gta_steady_cars.c"
)
# HD pack made from the player's disc: it runs tools/gta_hdpack.py with the Python that builds the game.
find_package(Python3 COMPONENTS Interpreter)
if(NOT Python3_EXECUTABLE)
    set(Python3_EXECUTABLE python3)
endif()
set_source_files_properties("${CMAKE_CURRENT_SOURCE_DIR}/mods/plugins/gta_hd_textures.cpp" PROPERTIES
    COMPILE_DEFINITIONS "GTA_PYTHON=\"${Python3_EXECUTABLE}\";GTA_SOURCE_DIR=\"${CMAKE_CURRENT_SOURCE_DIR}\"")

foreach(_cfg game.toml game_options.toml)
    add_custom_command(TARGET psx-runtime POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "${CMAKE_CURRENT_SOURCE_DIR}/${_cfg}" "$<TARGET_FILE_DIR:psx-runtime>/${_cfg}"
        VERBATIM)
endforeach()
