/* HD Textures (from your disc): before the game starts, make the texture pack
 * with tools/gta_hdpack.py from the disc the player selected, then load
 * it. The launcher shows the progress and a Cancel button; a pack that is up to
 * date costs one small file read.
 *
 * The pack always comes from its own folder, whatever folder the player chose
 * in psx.enhancement.hd-textures. With both switches on, that one is activated
 * after this one and its folder is used.
 *
 * Taken from Micro Machines V3 (BenGlut/MicroMachinesV3Recomp, 0.11.1,
 * mmv3_hd_textures.cpp), without its second pass.
 *
 * The step runs on the launcher's worker thread: SDL's process and IOStream
 * calls used here are documented as safe from any thread. */
#include <SDL3/SDL.h>

#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <map>
#include <string>
#include <vector>

#include "gpu_hd_textures.h"
#include "mod_packages.h"
#include "mod_plugins.h"
#include "psx_path_utf8.h"

extern "C" void gta_hd_cars_reset(void); /* gta_hd_cars.c */

namespace fs = std::filesystem;
using namespace PSXRecompV4;

/* Set by the build; without them the tool is looked for beside the game, with the usual Python names. */
#ifndef GTA_PYTHON
#define GTA_PYTHON "python3"
#endif
#ifndef GTA_SOURCE_DIR
#define GTA_SOURCE_DIR ""
#endif

namespace {

constexpr const char* kTool = "gta_hdpack.py";
constexpr int kToolVersion = 2; /* VERSION in gta_hdpack.py */

/* Kept for activate(), which gets no context. */
fs::path pack_dir;

const fs::path& pack_folder(const ModPrepareContext& context) {
    return pack_dir = context.application_dir / "mods" / "texture-packs" / "SLES-00032";
}

/* Hashes.ini is written last, so a pack without it was cut short: make it again. A pack that another tool made is never
 * touched. The packs of 0.4.0 and 0.4.1 have no version line: they are version 1. */
bool up_to_date(const fs::path& dir) {
    std::error_code ec;
    const fs::path images = dir / "gta-texture-replacements";
    if (!fs::is_directory(images, ec) || fs::is_empty(images, ec)) return false;
    std::ifstream file(dir / "Hashes.ini");
    if (!file) return false;
    bool ours = false;
    int version = 1;
    std::string line;
    while (std::getline(file, line) && !line.empty() && line[0] == ';') {
        if (line.find("made by gta_hdpack.py") != std::string::npos) ours = true;
        const size_t at = line.find("version=");
        if (at != std::string::npos) version = std::atoi(line.c_str() + at + 8);
    }
    return !ours || version == kToolVersion;
}

fs::path find_tool(const fs::path& app) {
    std::error_code ec;
    for (const fs::path& dir : {app / ".." / "tools", app / "tools", fs::u8path(GTA_SOURCE_DIR) / "tools"})
        if (fs::is_regular_file(dir / kTool, ec)) return dir / kTool;
    return {};
}

SDL_Process* start(const std::vector<std::string>& args) {
    std::vector<const char*> argv;
    for (const std::string& arg : args) argv.push_back(arg.c_str());
    argv.push_back(nullptr);
    const SDL_PropertiesID props = SDL_CreateProperties();
    SDL_SetPointerProperty(props, SDL_PROP_PROCESS_CREATE_ARGS_POINTER, argv.data());
    SDL_SetNumberProperty(props, SDL_PROP_PROCESS_CREATE_STDIN_NUMBER, SDL_PROCESS_STDIO_APP);
    SDL_SetNumberProperty(props, SDL_PROP_PROCESS_CREATE_STDOUT_NUMBER, SDL_PROCESS_STDIO_APP);
    SDL_SetBooleanProperty(props, SDL_PROP_PROCESS_CREATE_STDERR_TO_STDOUT_BOOLEAN, true);
#ifdef _WIN32
    /* No console window. Elsewhere this flag would lose the exit code. */
    SDL_SetBooleanProperty(props, SDL_PROP_PROCESS_CREATE_BACKGROUND_BOOLEAN, true);
#endif
    SDL_Process* process = SDL_CreateProcessWithProperties(props);
    SDL_DestroyProperties(props);
    return process;
}

/* The Python that built the game, then the usual names. */
SDL_Process* start_tool(std::vector<std::string> args) {
    std::vector<std::string> pythons;
    if (const char* env = std::getenv("RETCOMM_PYTHON")) pythons.push_back(env);
    pythons.insert(pythons.end(), {GTA_PYTHON, "python3", "python"});
    for (const std::string& python : pythons) {
        args[0] = python;
        if (SDL_Process* process = start(args)) return process;
    }
    return nullptr;
}

/* Closing the tool's stdin asks it to stop: it ends its own helpers and removes
 * its unfinished files. Kill it only if it does not answer. */
void stop(SDL_Process* process) {
    if (SDL_IOStream* in = SDL_GetProcessInput(process)) SDL_CloseIO(in);
    for (int i = 0; i < 50; ++i) {
        if (SDL_WaitProcess(process, false, nullptr)) return;
        SDL_Delay(100);
    }
    SDL_KillProcess(process, true);
    SDL_WaitProcess(process, true, nullptr);
}

bool run_tool(SDL_Process* process, const ModPrepareProgress& progress, std::string& reason) {
    SDL_IOStream* out = SDL_GetProcessOutput(process);
    float fraction = -1.0f;
    std::string text = "Starting", line, last;
    for (;;) {
        char buffer[512];
        const size_t size = out ? SDL_ReadIO(out, buffer, sizeof buffer) : 0;
        for (size_t i = 0; i < size; ++i) {
            if (buffer[i] != '\n') { line += buffer[i]; continue; }
            if (!line.empty() && line.back() == '\r') line.pop_back();
            const size_t space = line.find(' ');
            if (line[0] == '@' && space != std::string::npos) {
                fraction = (float)std::atof(line.c_str() + 1);
                text = line.substr(space + 1);
            } else if (!line.empty()) {
                last = line;
                std::fprintf(stderr, "gta_hdpack: %s\n", line.c_str());
            }
            line.clear();
        }
        if (!progress(fraction, text)) {
            stop(process);
            reason = "Canceled. Press Play to try again, or turn HD Textures off.";
            return false;
        }
        if (size) continue;
        if (SDL_GetIOStatus(out) != SDL_IO_STATUS_NOT_READY && SDL_WaitProcess(process, false, nullptr)) {
            /* The tool's last step; SDL gives no exit code for a background process. */
            if (fraction >= 1.0f) return true;
            reason = "The HD pack could not be made: " + (last.empty() ? "the tool stopped" : last) +
                     "\nTurn HD Textures off to play without it.";
            return false;
        }
        SDL_Delay(50);
    }
}

bool prepare(const ModPrepareContext& context, std::map<std::string, fs::path>&, std::string& reason) {
    const fs::path pack = pack_folder(context);
    if (up_to_date(pack)) return true;
    if (!context.progress) { /* no launcher: never hold the start without a progress view */
        std::fprintf(stderr, "gta.hd-textures: the pack is not ready; start once from the launcher to make it\n");
        return true;
    }
    const fs::path tool = find_tool(context.application_dir);
    if (tool.empty()) {
        reason = "tools/gta_hdpack.py is missing. Turn HD Textures off to play without it.";
        return false;
    }
    SDL_Process* process = start_tool({"", "-I", "-B", psx_path::utf8(tool), psx_path::utf8(context.disc_path),
                                       "--out", psx_path::utf8(pack), "--launcher"});
    if (!process) {
        reason = "Python 3 was not found. Install it, or turn HD Textures off to play without it.";
        return false;
    }
    const bool ok = run_tool(process, context.progress, reason);
    SDL_DestroyProcess(process);
    return ok;
}

bool cached(const ModPrepareContext& context, std::map<std::string, fs::path>&, std::string& reason) {
    if (up_to_date(pack_folder(context))) return true;
    reason = "the HD pack is not ready";
    return false;
}

void activate() {
    char error[512] = "";
    gta_hd_cars_reset();
    if (pack_dir.empty() || !up_to_date(pack_dir)) return;
    const std::string root = psx_path::utf8(pack_dir);
    if (gpu_hd_textures_configure(root.c_str(), 1, 0, error, sizeof error))
        std::fprintf(stdout, "gta.hd-textures: %s\n", root.c_str());
    else
        std::fprintf(stderr, "gta.hd-textures: %s\n", error);
}

const bool registered = mod_register_media_preparer("gta.hd-textures", prepare, cached) &&
                        psx_mod_register_activation_plugin("gta.hd-textures", activate);

} // namespace
