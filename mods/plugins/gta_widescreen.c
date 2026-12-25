/* Grand Theft Auto (Europe, SLES-00032) widescreen as a trusted static plugin.
 *
 * Package: mods/preloaded/packages/gta.widescreen. Activation selects the host
 * display aspect; the framework's native-wide path renders the wider view.
 *
 * The game projects the city in software (no GTE). Three things stop the
 * picture at the 4:3 edges, all in GTA.EXE:
 *
 * 1. Block range. 0x80079DC8 derives how many map blocks each height layer
 *    draws from the view record at 0x8002B558; its width is the 16.16 word at
 *    +16 (0x8002B568, 320 << 16). Only this function reads that word: the HUD
 *    uses the plain width at +8. The draw function's hook widens it by the
 *    reveal on both sides. The projection centre (160) does not move, so the
 *    extra blocks appear symmetrically.
 * 2. Visible world rectangle. 0x800D4138 stores the ground area on screen
 *    (x0 0x8002B544, x1 0x8002B548, in world units, half width at 0x8002B554).
 *    Traffic, pedestrian spawning and object activity all use it. The hook
 *    right after the call widens x0 and x1 by the same share as the picture,
 *    so nothing appears or vanishes inside the revealed bands.
 * 3. Per-face rejects against x = 0 and x = 320: [widescreen.cull] in game.toml.
 *
 * More blocks need more GPU packets. The game's two packet buffers hold 29400
 * bytes each and a full buffer loses faces; 16:9 at the highest camera fills
 * 96%. The hook at the entry of 0x8010C110 (buffer setup, once per level) moves
 * them to 256 KiB each in expanded RAM, above the game's own 2 MiB.
 *
 * The HUD is drawn in 320-pixel coordinates by 0x800B95C4. With the option
 * "hud" on "edges", the score block (score, lives, multiplier; 0x800B7530) moves
 * right by the reveal, and the parts at the left edge (weapon and ammunition,
 * pickups, key, pager) move left by it. Messages, the briefing and the wanted
 * level are centred and stay.
 *
 * At 4:3 the reveal is 0 and the game's own values stay in place. */

#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "cpu_state.h"
#include "mod_plugins.h"
#include "psx_memory.h"

enum {
    SITE_DRAW = 0x800EE7C8u,        /* city draw function, before its arguments */
    WORD_DRAW = 0x3C118003u,        /* lui s1,0x8003 */
    SITE_VIEW_RECT = 0x800D4294u,   /* return of `jal 0x800D4138` */
    WORD_VIEW_RECT = 0x8FBF0010u,   /* lw ra,16(sp) */
    SITE_BUFFERS = 0x8010C110u,     /* (context, buffer, bytes): one half per frame */
    WORD_BUFFERS = 0x27BDFFD8u,     /* addiu sp,sp,-40 */
    SITE_SCORE = 0x800B75ECu,       /* score block, s5 = its right edge */
    WORD_SCORE = 0x3C028003u,       /* lui v0,0x8003 */
    SITE_SPRITE = 0x800E8F14u,      /* (sheet, sprite, {s16 x, y}): draws one HUD sprite */
    WORD_SPRITE = 0x27BDFFC8u,      /* addiu sp,sp,-56 */
    SITE_TEXT = 0x800B5920u,        /* (text, x, y, font, colour) */
    WORD_TEXT = 0x27BDFFE0u,        /* addiu sp,sp,-32 */
    SITE_SCROLL = 0x800B5974u,      /* (text, font, x, y, ...): scrolling text */
    WORD_SCROLL = 0x27BDFFA0u,      /* addiu sp,sp,-96 */
    WIDE_BUFFER = 0x80200000u,
    WIDE_BUFFER_BYTES = 0x80000u,
    VIEW_X0 = 0x8002B544u,
    VIEW_X1 = 0x8002B548u,
    VIEW_HALF_WIDTH = 0x8002B554u,
    VIEW_WIDTH = 0x8002B560u,       /* 320 */
    VIEW_WIDTH_FP = 0x8002B568u,    /* 320 << 16 */
    CAMERA_X = 0x8002B570u,
    CAMERA_Z = 0x8002B578u,
    FOCAL = 0x8002B580u,
    GROUND_DEPTH = 384,             /* ground below camera height 0 */
    BLOCK_SIZE = 64,
    MAX_BLOCKS = 56                 /* the projected grid holds 64, some are margin */
};

static uint32_t s_vblanks;       /* vblanks since activation */
static uint32_t s_draw_vblank;   /* s_vblanks at the last city frame */
static int s_draw_seen;
static uint32_t s_draws;         /* city frames */
static int s_buffers;            /* packet buffers moved to expanded RAM */
static uint32_t s_rects;         /* view rectangles widened */
static int s_hud_edges;          /* option: HUD at the edges of the wide picture */

static void widen_block_range(struct CPUState* cpu, uint32_t address)
{
    (void)cpu; (void)address;
    s_draw_vblank = s_vblanks;
    s_draw_seen = 1;
    ++s_draws;
    const uint32_t width = psx_mod_read_word(VIEW_WIDTH);
    if (width != 320u) return;
    const int32_t m = psx_mod_widescreen_view_x_margin();
    int32_t wide = 320 + 2 * (m > 0 ? m : 0);
    /* Very wide windows with the highest camera: stay inside the block grid. */
    const int32_t depth = (int32_t)psx_mod_read_word(CAMERA_Z) + GROUND_DEPTH;
    const int32_t focal = (int32_t)psx_mod_read_word(FOCAL);
    if (depth > 0 && depth < 4096 && focal > 0 && focal < 4096) {
        const int32_t limit = MAX_BLOCKS * BLOCK_SIZE * focal / depth;
        if (wide > limit) wide = limit > 320 ? limit : 320;
    }
    psx_mod_write_word(VIEW_WIDTH_FP, (uint32_t)wide << 16);
}

static void widen_view_rect(struct CPUState* cpu, uint32_t address)
{
    (void)cpu; (void)address;
    const int32_t m = psx_mod_widescreen_view_x_margin();
    if (m <= 0) return;
    const int32_t camera = (int32_t)psx_mod_read_word(CAMERA_X);
    const int32_t half = (int32_t)psx_mod_read_word(VIEW_HALF_WIDTH);
    if (half <= 0 || half > 8192) return;
    const int32_t wide = half + (half * m + 159) / 160;
    psx_mod_write_word(VIEW_X0, (uint32_t)(camera - wide > 0 ? camera - wide : 0));
    psx_mod_write_word(VIEW_X1, (uint32_t)(camera + wide > 0 ? camera + wide : 0));
    ++s_rects;
}

static void enlarge_packet_buffers(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    if (!psx_ram_8mb_active()) return;
    cpu->gpr[5] = WIDE_BUFFER;
    cpu->gpr[6] = WIDE_BUFFER_BYTES;
    s_buffers = 1;
}

static uint32_t hud_shift(void)
{
    const int32_t m = s_hud_edges ? psx_mod_widescreen_view_x_margin() : 0;
    return m > 0 ? (uint32_t)m : 0u;
}

static void move_score(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    cpu->gpr[21] += hud_shift();
}

/* The sprite and text functions are shared with the centred parts of the HUD:
 * the return address tells which part is being drawn. */
static void move_left_sprite(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    switch (cpu->gpr[31]) {
    case 0x800B744Cu:                                       /* weapon */
    case 0x800B6E1Cu: case 0x800B6ED8u: case 0x800B6FE0u:   /* pickups, key */
    case 0x800B8FE4u:                                       /* pager */
        psx_mod_write_half(cpu->gpr[6], (uint16_t)(psx_mod_read_half(cpu->gpr[6]) - hud_shift()));
        break;
    default:
        break;
    }
}

static void move_left_text(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    switch (cpu->gpr[31]) {
    case 0x800B74B8u:                                       /* ammunition */
    case 0x800B6F60u: case 0x800B70D0u: case 0x800B71ACu:   /* counters */
        cpu->gpr[5] -= hud_shift();
        break;
    default:
        break;
    }
}

static void move_pager_text(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    if (cpu->gpr[31] == 0x800B9008u) cpu->gpr[6] -= hud_shift();
}

/* Native-wide only while the city is being drawn; menus, the map, loading
 * screens and movies stay 4:3. The game never uses the GTE, so the framework
 * cannot tell a city frame from a menu on its own. */
static int city_scene(void)
{
    return s_draw_seen && s_vblanks - s_draw_vblank <= 4u;
}

static void widescreen_vblank(void)
{
    ++s_vblanks;
}

static void widescreen_activate(void)
{
    char value[16] = "16:9";
    psx_mod_current_option_value("aspect", value, sizeof value);
    s_draw_seen = 0;
    s_buffers = 0;
    s_hud_edges = 1;
    char hud[16] = "edges";
    psx_mod_current_option_value("hud", hud, sizeof hud);
    if (strcmp(hud, "center") == 0) s_hud_edges = 0;
    psx_mod_set_main_ram_8mb(1);
    psx_mod_set_fixed_display_aspect(16, 9);
    psx_mod_set_world_scene_predicate(city_scene);
    if (strcmp(value, "fit") == 0)
        psx_mod_set_adaptive_display_aspect(0, 0);
}

static int widescreen_stats(const char* args, char* out, int cap)
{
    (void)args;
    return snprintf(out, (size_t)cap,
                    "{\"margin\":%d,\"city\":%d,\"draws\":%u,\"rects\":%u,\"x0\":%d,\"x1\":%d,\"camera\":%d,\"half\":%d,\"buffers\":%d}",
                    (int)psx_mod_widescreen_view_x_margin(), city_scene(), s_draws, s_rects,
                    (int)psx_mod_read_word(VIEW_X0), (int)psx_mod_read_word(VIEW_X1),
                    (int)psx_mod_read_word(CAMERA_X), (int)psx_mod_read_word(VIEW_HALF_WIDTH),
                    s_buffers) > 0;
}

PSX_MOD_CONSTRUCTOR(gta_widescreen_register)
{
    psx_mod_register_activation_plugin("gta.widescreen", widescreen_activate);
    psx_mod_register_vblank_plugin("gta.widescreen", widescreen_vblank);
    psx_mod_register_instruction_plugin("gta.widescreen", SITE_DRAW, WORD_DRAW, widen_block_range);
    psx_mod_register_instruction_plugin("gta.widescreen", SITE_VIEW_RECT, WORD_VIEW_RECT, widen_view_rect);
    psx_mod_register_instruction_plugin("gta.widescreen", SITE_BUFFERS, WORD_BUFFERS, enlarge_packet_buffers);
    psx_mod_register_instruction_plugin("gta.widescreen", SITE_SCORE, WORD_SCORE, move_score);
    psx_mod_register_instruction_plugin("gta.widescreen", SITE_SPRITE, WORD_SPRITE, move_left_sprite);
    psx_mod_register_instruction_plugin("gta.widescreen", SITE_TEXT, WORD_TEXT, move_left_text);
    psx_mod_register_instruction_plugin("gta.widescreen", SITE_SCROLL, WORD_SCROLL, move_pager_text);
    psx_mod_register_command("gta_widescreen_stats", widescreen_stats);
}
