/* Grand Theft Auto (Europe, SLES-00032): camera distance.
 *
 * Package: mods/preloaded/packages/gta.camera. The camera update 0x800D4F60
 * computes a position, clamps it, then passes it to 0x800D4234, which stores it
 * for the renderer. The hook sits between the two: it raises the height only
 * in the value that is stored, so the game's own follow, speed zoom and
 * smoothing work on their stock numbers. The game derives the drawn blocks and
 * the active area of the city from the stored camera.
 *
 * A higher camera draws more faces than the two stock packet buffers (29400
 * bytes each) can hold, and a full buffer loses faces. Like gta.widescreen,
 * the mod moves them to 256 KiB each in expanded RAM; both mods write the same
 * values, so they work together. */

#include <stdint.h>
#include <stdlib.h>

#include "cpu_state.h"
#include "mod_plugins.h"
#include "psx_memory.h"

enum {
    SITE_CAMERA = 0x800D4FC4u,      /* before `jal 0x800D4234`; height at sp+24, focal at sp+28 */
    WORD_CAMERA = 0x8FA40010u,      /* lw a0,16(sp) */
    SITE_BUFFERS = 0x8010C110u,     /* (context, buffer, bytes): one half per frame */
    WORD_BUFFERS = 0x27BDFFD8u,     /* addiu sp,sp,-40 */
    WIDE_BUFFER = 0x80200000u,
    WIDE_BUFFER_BYTES = 0x80000u,
    GROUND_DEPTH = 384,             /* ground below camera height 0 */
    MAX_HEIGHT = 716,               /* the game's own upper limit */
    SCREEN_WIDTH = 320,
    BLOCK_SIZE = 64,
    MAX_BLOCKS = 56                 /* the projected grid holds 64, some are margin */
};

static int32_t s_percent = 100;     /* distance to the ground, 100 = stock */
static int32_t s_current = 100;     /* eased towards s_percent */

static int32_t parse_percent(const char* value)
{
    const long p = strtol(value, 0, 10);
    return p >= 100 && p <= 250 ? (int32_t)p : 100;
}

static void raise_camera(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    if (s_current < s_percent) ++s_current;
    if (s_current > s_percent) --s_current;
    if (s_current == 100) return;
    const uint32_t slot = cpu->gpr[29] + 24u;
    const int32_t height = (int32_t)psx_mod_read_word(slot);
    if (height < 0 || height >= MAX_HEIGHT) return;
    int32_t raised = (height + GROUND_DEPTH) * s_current / 100 - GROUND_DEPTH;
    if (raised > MAX_HEIGHT) raised = MAX_HEIGHT;
    /* A short focal (the opening zoom of a level) already shows many blocks. */
    const int32_t focal = (int32_t)psx_mod_read_word(slot + 4u);
    if (focal <= 0) return;
    const int32_t limit = MAX_BLOCKS * BLOCK_SIZE * focal / SCREEN_WIDTH - GROUND_DEPTH;
    if (raised > limit) raised = limit;
    if (raised > height) psx_mod_write_word(slot, (uint32_t)raised);
}

static void enlarge_packet_buffers(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    if (!psx_ram_8mb_active()) return;
    cpu->gpr[5] = WIDE_BUFFER;
    cpu->gpr[6] = WIDE_BUFFER_BYTES;
}

static void camera_activate(void)
{
    char value[16] = "150";
    psx_mod_current_option_value("distance", value, sizeof value);
    s_percent = s_current = parse_percent(value);
    psx_mod_set_main_ram_8mb(1);
}

static int camera_option_changed(const char* option_id, const char* value)
{
    (void)option_id;
    s_percent = parse_percent(value);
    return 1;
}

PSX_MOD_CONSTRUCTOR(gta_camera_register)
{
    psx_mod_register_activation_plugin("gta.camera", camera_activate);
    psx_mod_register_option_changed_plugin("gta.camera", camera_option_changed);
    psx_mod_register_instruction_plugin("gta.camera", SITE_CAMERA, WORD_CAMERA, raise_camera);
    psx_mod_register_instruction_plugin("gta.camera", SITE_BUFFERS, WORD_BUFFERS, enlarge_packet_buffers);
}
