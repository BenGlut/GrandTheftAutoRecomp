/* Grand Theft Auto (Europe, SLES-00032): 50 pictures a second.
 *
 * Package: mods/preloaded/packages/gta.smooth. In play the game stores 3 in its
 * display object (0x80068180) and every flip waits VSync(3): one logic step and
 * one picture per 3 VBlanks, 16.7 a second. All movement is counted per step,
 * so a shorter wait alone would make the whole city run faster.
 *
 * This mod keeps the steps and adds pictures: the game's own draw function runs
 * 3 times per step, one VBlank each. The step function runs before the first
 * only. The camera and the sprites of the city (cars, people, objects) are
 * drawn at 1/3, 2/3 and 3/3 of the way between their two last steps. Nothing
 * is predicted: the third picture is the one the stock game shows, so the
 * picture is 2 VBlanks (40 ms) later than stock.
 *
 * The step always reads the camera the stock game would give it. Each sprite of
 * the city is a record that lives as long as its object; a copy with the
 * position in between goes to the draw function, the record is not changed.
 *
 * Three draws do not fit in the time of one on the original processor, so the
 * mod opens the title's guest_cycle_scale gate while the city is drawn. */

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "cpu_state.h"
#include "mod_plugins.h"

enum {
    FN_STEP = 0x80069160u,          /* one step of the game's logic; returns 1 */
    FN_CAMERA = 0x800D4F60u,        /* camera update, called by the draw function after the city */
    RA_CAMERA_DRAW = 0x800EE82Cu,   /* its return address there */
    SITE_DRAW = 0x800EE7C8u,        /* draw function, before the city (also gta.widescreen) */
    WORD_DRAW = 0x3C118003u,        /* lui s1,0x8003 */
    SITE_CAMERA_DONE = 0x800EE82Cu, /* after the camera update; not reached while the game is paused */
    WORD_CAMERA_DONE = 0x02402021u, /* addu a0,s2,zero */
    SITE_SPRITE = 0x8007FA9Cu,      /* city sprite loop: record in a1, before the sprite draw */
    WORD_SPRITE = 0x02603021u,      /* addu a2,s3,zero */
    SITE_HUD = 0x800B95C0u,         /* everything drawn over the city */
    WORD_HUD = 0x8F820B70u,         /* lw v0,2928(gp) */
    SITE_HUD_DONE = 0x800EE840u,
    WORD_HUD_DONE = 0x3C028002u,    /* lui v0,0x8002 */
    SITE_WAIT = 0x8010BA50u,        /* flip: wait (display object, count; -1 = its own count) */
    WORD_WAIT = 0x00801821u,        /* addu v1,a0,zero */
    PAUSED = 0x8001873Cu,           /* not 0: no step, no camera update */
    VIEW = 0x8002B570u,             /* camera x, y, z, focal scaled to the width, focal */
    VIEW_WORDS = 5,
    STEP_VBLANKS = 3,
    MAX_CAMERA_MOVE = 256,          /* 4 blocks in one step: a cut, not a movement */
    MAX_SPRITE_MOVE = 128,
    SPRITE_WORDS = 10,
    SPRITE_SLOTS = 4096             /* power of two */
};

typedef struct Pose { int16_t x, y, z; uint16_t angle; } Pose;
typedef struct SpriteTrack { uint32_t record, step; Pose from, to; } SpriteTrack;

static SpriteTrack s_sprites[SPRITE_SLOTS];
static int32_t s_from[VIEW_WORDS], s_to[VIEW_WORDS], s_shown[VIEW_WORDS];
static uint32_t s_step = 1;         /* number of logic steps */
static int s_picture;               /* 0..2: the picture of this step to draw next */
static int s_view_ours;             /* the camera words hold s_shown, the game's own are in s_to */
static int s_skipped;               /* calls of the step function answered since the last real one */
static int s_city;                  /* this turn of the main loop drew the city */
static uint32_t s_count[4];         /* steps, pictures, sprites in between, cuts */

static int32_t between(int32_t a, int32_t b, int n)
{
    const int32_t d = (b - a) * n;  /* rounded down: the same for the camera and for what it follows */
    return a + (d >= 0 ? d / STEP_VBLANKS : -((-d + STEP_VBLANKS - 1) / STEP_VBLANKS));
}

static void view_read(int32_t* v)
{
    for (int i = 0; i < VIEW_WORDS; ++i) v[i] = (int32_t)psx_mod_read_word(VIEW + 4u * i);
}

static void view_write(const int32_t* v)
{
    for (int i = 0; i < VIEW_WORDS; ++i) psx_mod_write_word(VIEW + 4u * i, (uint32_t)v[i]);
}

static int far_apart(int32_t a, int32_t b, int32_t limit)
{
    return a - b > limit || b - a > limit;
}

/* A loaded state or a new level changed the camera behind our back: start again from it. */
static int view_still_ours(void)
{
    int32_t v[VIEW_WORDS];
    view_read(v);
    /* the draw function adds a small shake to x and y */
    return s_view_ours && v[2] == s_shown[2] && v[4] == s_shown[4] &&
           !far_apart(v[0], s_shown[0], 32) && !far_apart(v[1], s_shown[1], 32);
}

static int step(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    if (psx_mod_read_word(PAUSED) != 0) return 0;       /* the step function does nothing: hold the picture */
    if (s_picture != 0 && s_skipped < STEP_VBLANKS - 1) {
        ++s_skipped;
        cpu->gpr[2] = 1;
        return 1;
    }
    if (view_still_ours()) view_write(s_to);
    s_view_ours = 0;
    s_picture = s_skipped = 0;
    ++s_step;
    ++s_count[0];
    return 0;
}

static int camera(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    return cpu->gpr[31] == RA_CAMERA_DRAW && s_picture < STEP_VBLANKS - 1;
}

static void draw_begins(struct CPUState* cpu, uint32_t address)
{
    (void)cpu; (void)address;
    if (view_still_ours()) return;
    int32_t v[VIEW_WORDS];
    view_read(v);
    if (memcmp(v, s_to, sizeof v)) {
        memcpy(s_from, v, sizeof v);
        memcpy(s_to, v, sizeof v);
        s_picture = 0;
    }
    for (int i = 0; i < VIEW_WORDS; ++i) s_shown[i] = between(s_from[i], s_to[i], s_picture + 1);
    view_write(s_shown);
    s_view_ours = 1;
}

static void camera_done(struct CPUState* cpu, uint32_t address)
{
    (void)cpu; (void)address;
    ++s_count[1];
    s_city = 1;
    if (s_picture == STEP_VBLANKS - 1) {        /* the game just moved the camera for the next step */
        memcpy(s_from, s_to, sizeof s_from);
        view_read(s_to);
        if (far_apart(s_from[0], s_to[0], MAX_CAMERA_MOVE) || far_apart(s_from[1], s_to[1], MAX_CAMERA_MOVE)) {
            memcpy(s_from, s_to, sizeof s_from);
            ++s_count[3];
        }
        s_picture = 0;
    } else {
        ++s_picture;
    }
    for (int i = 0; i < VIEW_WORDS; ++i) s_shown[i] = between(s_from[i], s_to[i], s_picture + 1);
    view_write(s_shown);                        /* the visible blocks are computed from it next */
    s_view_ours = 1;
}

static Pose pose_read(uint32_t record)
{
    Pose p;
    p.x = (int16_t)psx_mod_read_half(record + 6u);
    p.y = (int16_t)psx_mod_read_half(record + 10u);
    p.z = (int16_t)psx_mod_read_half(record + 14u);
    p.angle = psx_mod_read_half(record + 22u);
    return p;
}

static void sprite(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    const uint32_t record = cpu->gpr[5];
    SpriteTrack* t = 0;
    uint32_t slot = (record >> 2) * 2654435761u >> 20;
    for (int i = 0; i < 16; ++i, slot = (slot + 1) & (SPRITE_SLOTS - 1)) {
        SpriteTrack* c = &s_sprites[slot];
        if (c->record == record) { t = c; break; }
        if (!t && (c->record == 0 || s_step - c->step > 2)) t = c;
    }
    if (!t) return;
    const Pose now = pose_read(record);
    if (t->record != record || s_step - t->step > 1) {
        t->record = record;
        t->from = t->to = now;
    } else if (t->step != s_step) {
        t->from = t->to;
        t->to = now;
        if (far_apart(t->from.x, now.x, MAX_SPRITE_MOVE) || far_apart(t->from.y, now.y, MAX_SPRITE_MOVE))
            t->from = now;
    }
    t->step = s_step;
    const int n = s_picture + 1;
    if (n == STEP_VBLANKS || !memcmp(&t->from, &t->to, sizeof t->to)) return;
    const uint32_t copy = cpu->gpr[29] - 0x800u;        /* free stack, far below the draw's own frames */
    for (uint32_t i = 0; i < SPRITE_WORDS; ++i)
        psx_mod_write_word(copy + 4u * i, psx_mod_read_word(record + 4u * i));
    const int32_t turn = ((t->to.angle - t->from.angle + 512) & 1023) - 512;
    const uint16_t angle = (uint16_t)((t->to.angle & ~1023) | ((t->from.angle + between(0, turn, n)) & 1023));
    psx_mod_write_half(copy + 6u, (uint16_t)between(t->from.x, t->to.x, n));
    psx_mod_write_half(copy + 10u, (uint16_t)between(t->from.y, t->to.y, n));
    psx_mod_write_half(copy + 14u, (uint16_t)between(t->from.z, t->to.z, n));
    psx_mod_write_half(copy + 22u, angle);
    cpu->gpr[5] = copy;
    ++s_count[2];
}

/* DEVELOPMENT: which words does the display over the city change? */
enum { DIFF_BASE = 0x80010000u, DIFF_WORDS = 0x40000 / 4 };
static uint32_t s_before[DIFF_WORDS];
static uint16_t s_changed[DIFF_WORDS];
static int s_watch;

static void hud_begins(struct CPUState* cpu, uint32_t address)
{
    (void)cpu; (void)address;
    if (!s_watch) return;
    for (uint32_t i = 0; i < DIFF_WORDS; ++i) s_before[i] = psx_mod_read_word(DIFF_BASE + 4u * i);
}

static void hud_done(struct CPUState* cpu, uint32_t address)
{
    (void)cpu; (void)address;
    if (!s_watch) return;
    for (uint32_t i = 0; i < DIFF_WORDS; ++i)
        if (s_before[i] != psx_mod_read_word(DIFF_BASE + 4u * i)) ++s_changed[i];
}

static void wait_for_vblank(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    const int city = s_city;
    s_city = 0;
    const int stretch = cpu->gpr[5] == 0xFFFFFFFFu && psx_mod_read_word(cpu->gpr[4] + 24u) == STEP_VBLANKS;
    psx_mod_set_guest_cycle_scale_gate(city && stretch);
    if (city && stretch) cpu->gpr[5] = 1;
}

static int smooth_stats(const char* args, char* reply, int cap)
{
    if (args && !strcmp(args, "watch")) s_watch = 1;
    int n = snprintf(reply, (size_t)cap, "{\"steps\":%u,\"pictures\":%u,\"sprites\":%u,\"cuts\":%u,\"scale\":%u,\"hud\":[",
                     s_count[0], s_count[1], s_count[2], s_count[3], psx_mod_guest_cycle_scale());
    int first = 1;
    if (args && !strncmp(args, "hud", 3))
        for (uint32_t i = (uint32_t)strtoul(args + 3, 0, 0); i < DIFF_WORDS && n < cap - 40; ++i)
            if (s_changed[i]) {
                n += snprintf(reply + n, (size_t)(cap - n), "%s[\"%08X\",%u]", first ? "" : ",", DIFF_BASE + 4u * i, s_changed[i]);
                first = 0;
            }
    snprintf(reply + n, (size_t)(cap - n), "]}");
    return 0;
}

static void smooth_activate(void)
{
    memset(s_sprites, 0, sizeof s_sprites);
    memset(s_count, 0, sizeof s_count);
    s_step = 1;
    s_picture = s_view_ours = s_skipped = s_city = 0;
    psx_mod_set_function_replacement(FN_STEP, step);
    psx_mod_set_function_replacement(FN_CAMERA, camera);
}

PSX_MOD_CONSTRUCTOR(gta_smooth_register)
{
    psx_mod_register_activation_plugin("gta.smooth", smooth_activate);
    psx_mod_register_instruction_plugin("gta.smooth", SITE_DRAW, WORD_DRAW, draw_begins);
    psx_mod_register_instruction_plugin("gta.smooth", SITE_CAMERA_DONE, WORD_CAMERA_DONE, camera_done);
    psx_mod_register_instruction_plugin("gta.smooth", SITE_SPRITE, WORD_SPRITE, sprite);
    psx_mod_register_instruction_plugin("gta.smooth", SITE_HUD, WORD_HUD, hud_begins);
    psx_mod_register_instruction_plugin("gta.smooth", SITE_HUD_DONE, WORD_HUD_DONE, hud_done);
    psx_mod_register_instruction_plugin("gta.smooth", SITE_WAIT, WORD_WAIT, wait_for_vblank);
    psx_mod_register_command("gta_smooth_stats", smooth_stats);
}
