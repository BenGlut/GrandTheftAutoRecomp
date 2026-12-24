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
include("${PSXRECOMP_ROOT}/runtime/runtime.cmake")

psxrecomp_add_game_runtime(psx-runtime
    PRELOADED_MODS_DIR "${CMAKE_CURRENT_SOURCE_DIR}/mods/preloaded"
    ENABLE_SETUP_WIZARD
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
)

foreach(_cfg game.toml game_options.toml)
    add_custom_command(TARGET psx-runtime POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "${CMAKE_CURRENT_SOURCE_DIR}/${_cfg}" "$<TARGET_FILE_DIR:psx-runtime>/${_cfg}"
        VERBATIM)
endforeach()
