/* Grand Theft Auto (Europe, SLES-00032): faster loading.
 *
 * Package: mods/preloaded/packages/gta.fast-loading. The level load is bound by
 * the emulated CD drive. Shorter sector delays bring the first level from 17 s
 * to about 5 s, with the game itself at normal speed. The framework leaves
 * movies and CD audio at their authentic timing. */

#include <stdlib.h>

#include "mod_plugins.h"

static void fast_loading_activate(void)
{
    char value[16] = "16";
    psx_mod_current_option_value("speed", value, sizeof value);
    const long speed = strtol(value, 0, 10);
    psx_mod_set_disc_speed(speed >= 2 && speed <= 16 ? (uint32_t)speed : 16u, 0u);
}

PSX_MOD_CONSTRUCTOR(gta_fast_loading_register)
{
    psx_mod_register_activation_plugin("gta.fast-loading", fast_loading_activate);
}
