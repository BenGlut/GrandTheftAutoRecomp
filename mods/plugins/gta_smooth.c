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
 * is predicted: the third picture is the one the stock game shows. It comes
 * 2 VBlanks (40 ms) before the stock one (measured on the same drive, with the
 * two recordings picture by picture).
 *
 * The step always reads the camera the stock game would give it. Each sprite of
 * the city is a record that lives as long as its object. The draw function gets
 * the record (its address finds the repainted picture of a car), and a copy with
 * the position in between only for the instructions that read the position.
 *
 * The display over the city (score, wanted level, messages) moves its own
 * counters when it is drawn: rolling digits, blinking, the arrow. They are put
 * back after the two added pictures, so they advance once per step.
 *
 * Three draws do not fit in the time of one on the original processor, so the
 * mod opens the title's guest_cycle_scale gate while the city is drawn. */

#include <stdint.h>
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
    SITE_PLACE = 0x800E8944u,       /* sprite draw: picture chosen, position and angle of the record in t9 are read next */
    WORD_PLACE = 0x93020001u,       /* lbu v0,1(t8) */
    SITE_PLACED = 0x800E8984u,      /* they are read */
    WORD_PLACED = 0x24020400u,      /* addiu v0,zero,1024 */
    SITE_HUD = 0x800B95C0u,         /* everything drawn over the city */
    WORD_HUD = 0x8F820B70u,         /* lw v0,2928(gp) */
    SITE_HUD_DONE = 0x800EE840u,
    WORD_HUD_DONE = 0x3C028002u,    /* lui v0,0x8002 */
    SITE_WAIT = 0x8010BA50u,        /* flip: wait (display object, count; -1 = its own count) */
    WORD_WAIT = 0x00801821u,        /* addu v1,a0,zero */
    PAUSED = 0x8001873Cu,           /* not 0: no step, no camera update */
    VBLANKS = 0x8003D61Cu,          /* the game's count of VBlanks */
    VIEW = 0x8002B570u,             /* camera x, y, z, focal scaled to the width, focal */
    VIEW_WORDS = 5,
    STEP_VBLANKS = 3,
    MAX_CAMERA_MOVE = 256,          /* 4 blocks in one step: a cut, not a movement */
    MAX_SPRITE_MOVE = 128,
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
static int s_fast;                  /* the city was drawn: the next turn gets the faster processor */
static uint32_t s_moved;            /* the sprite record being drawn, if a copy is in its place */
static int s_part;                  /* 1..3: the third of the step this picture shows */
static int32_t s_drawn[VIEW_WORDS]; /* the camera the city was just drawn with */
static int s_camera_moved;          /* the camera words are already those of the next picture */
static int s_city;                  /* this turn of the main loop drew the city; 2 = it ended a loaded state's picture */
static int s_loaded;                /* this picture was begun by a loaded state */
static int s_extra;                 /* this picture is one of the two added ones */
static uint32_t s_begun;            /* VBlank at which this step began */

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
    if (s_fast) psx_mod_set_guest_cycle_scale_gate(1);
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
    s_begun = psx_mod_read_word(VBLANKS);
    return 0;
}

static int camera(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    if (cpu->gpr[31] != RA_CAMERA_DRAW) return 0;
    view_read(s_drawn);
    if (!view_still_ours()) {                   /* a state loaded in the middle of a picture: end it like the stock game, 3 VBlanks */
        view_read(s_to);
        s_picture = STEP_VBLANKS - 1;
        s_loaded = 1;
        s_part = STEP_VBLANKS;
        s_begun = psx_mod_read_word(VBLANKS);
    }
    return s_picture < STEP_VBLANKS - 1;
}

static void draw_begins(struct CPUState* cpu, uint32_t address)
{
    (void)cpu; (void)address;
    if (view_still_ours()) {
        s_part = s_picture + 1;
        return;
    }
    int32_t v[VIEW_WORDS];
    view_read(v);
    if (memcmp(v, s_to, sizeof v)) {
        memcpy(s_from, v, sizeof v);
        memcpy(s_to, v, sizeof v);
        s_picture = 0;
    }
    s_part = s_picture + 1;
    for (int i = 0; i < VIEW_WORDS; ++i) s_shown[i] = between(s_from[i], s_to[i], s_part);
    view_write(s_shown);
    s_view_ours = 1;
}

static void camera_done(struct CPUState* cpu, uint32_t address)
{
    (void)cpu; (void)address;
    s_city = s_loaded ? 2 : 1;
    s_loaded = 0;
    if (s_picture == STEP_VBLANKS - 1) {        /* the game just moved the camera for the next step */
        memcpy(s_from, s_to, sizeof s_from);
        view_read(s_to);
        if (far_apart(s_from[0], s_to[0], MAX_CAMERA_MOVE) || far_apart(s_from[1], s_to[1], MAX_CAMERA_MOVE))
            memcpy(s_from, s_to, sizeof s_from);
        s_picture = 0;
    } else {
        /* A step that took long: leave out a picture, and go on from there like the original. Never catch up. */
        const uint32_t next = psx_mod_read_word(VBLANKS) - s_begun + 1u;
        s_picture = s_picture == 0 && next >= STEP_VBLANKS - 1u ? STEP_VBLANKS - 1 : s_picture + 1;
    }
    s_extra = s_picture != 0;
    s_camera_moved = 1;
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

/* All sprites placed in the city pass here: cars, people, objects, and the arrow drawn with the display. */
static void place(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    const uint32_t record = cpu->gpr[25];
    s_moved = 0;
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
    if (s_part == STEP_VBLANKS || !memcmp(&t->from, &t->to, sizeof t->to)) return;
    const int32_t turn = ((t->to.angle - t->from.angle + 512) & 1023) - 512;
    const uint32_t copy = cpu->gpr[29] - 0x800u;        /* free stack, far below; no call before it is read */
    psx_mod_write_half(copy + 6u, (uint16_t)between(t->from.x, t->to.x, s_part));
    psx_mod_write_half(copy + 10u, (uint16_t)between(t->from.y, t->to.y, s_part));
    psx_mod_write_half(copy + 14u, (uint16_t)between(t->from.z, t->to.z, s_part));
    psx_mod_write_half(copy + 22u, (uint16_t)((t->to.angle & ~1023) | ((t->from.angle + between(0, turn, s_part)) & 1023)));
    s_moved = record;
    cpu->gpr[25] = copy;
}

static void placed(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    if (!s_moved || cpu->gpr[25] != cpu->gpr[29] - 0x800u) return;
    cpu->gpr[25] = s_moved;
    s_moved = 0;
}

/* What the display over the city counts when it is drawn (all its writers run in the draw or in the step). */
static const struct { uint32_t address, words; } HUD_COUNTERS[] = {
    { 0x8001918Cu, 29 },            /* blinking, message queue, wanted level */
    { 0x8002B508u, 4 },             /* score: turn of each digit */
    { 0x8002B5C4u, 5 },             /* score: digits shown */
    { 0x80043318u, 12 },            /* arrow, message on screen */
};
enum { HUD_RANGES = sizeof HUD_COUNTERS / sizeof HUD_COUNTERS[0], HUD_WORDS = 29 + 4 + 5 + 12 };
static uint32_t s_hud[HUD_WORDS];

static void hud_begins(struct CPUState* cpu, uint32_t address)
{
    (void)cpu; (void)address;
    if (s_camera_moved) view_write(s_drawn);            /* the arrow stands in the city: same camera */
    if (!s_extra) return;
    uint32_t* w = s_hud;
    for (int r = 0; r < HUD_RANGES; ++r)
        for (uint32_t i = 0; i < HUD_COUNTERS[r].words; ++i) *w++ = psx_mod_read_word(HUD_COUNTERS[r].address + 4u * i);
}

static void hud_done(struct CPUState* cpu, uint32_t address)
{
    (void)cpu; (void)address;
    if (s_camera_moved) view_write(s_shown);
    s_camera_moved = 0;
    if (!s_extra) return;
    s_extra = 0;
    const uint32_t* w = s_hud;
    for (int r = 0; r < HUD_RANGES; ++r)
        for (uint32_t i = 0; i < HUD_COUNTERS[r].words; ++i, ++w) {
            const uint32_t a = HUD_COUNTERS[r].address + 4u * i;
            if (psx_mod_read_word(a) != *w) psx_mod_write_word(a, *w);
        }
}

static void wait_for_vblank(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    const int city = s_city;
    s_city = 0;
    const int stretch = cpu->gpr[5] == 0xFFFFFFFFu && psx_mod_read_word(cpu->gpr[4] + 24u) == STEP_VBLANKS;
    /* The game's VSync gives up after a number of loops, about one VBlank of the
     * original processor: it must wait at the original speed. */
    psx_mod_set_guest_cycle_scale_gate(0);
    s_fast = city && stretch && psx_mod_read_word(PAUSED) == 0;     /* paused: the menu keeps its pace */
    if (!s_fast || city != 1) return;
    cpu->gpr[5] = 1;
}

static void smooth_activate(void)
{
    memset(s_sprites, 0, sizeof s_sprites);
    s_step = 1;
    s_picture = s_view_ours = s_skipped = s_city = s_fast = s_extra = s_loaded = s_camera_moved = 0;
    s_moved = 0;
    psx_mod_set_function_replacement(FN_STEP, step);
    psx_mod_set_function_replacement(FN_CAMERA, camera);
}

PSX_MOD_CONSTRUCTOR(gta_smooth_register)
{
    psx_mod_register_activation_plugin("gta.smooth", smooth_activate);
    psx_mod_register_instruction_plugin("gta.smooth", SITE_DRAW, WORD_DRAW, draw_begins);
    psx_mod_register_instruction_plugin("gta.smooth", SITE_CAMERA_DONE, WORD_CAMERA_DONE, camera_done);
    psx_mod_register_instruction_plugin("gta.smooth", SITE_PLACE, WORD_PLACE, place);
    psx_mod_register_instruction_plugin("gta.smooth", SITE_PLACED, WORD_PLACED, placed);
    psx_mod_register_instruction_plugin("gta.smooth", SITE_HUD, WORD_HUD, hud_begins);
    psx_mod_register_instruction_plugin("gta.smooth", SITE_HUD_DONE, WORD_HUD_DONE, hud_done);
    psx_mod_register_instruction_plugin("gta.smooth", SITE_WAIT, WORD_WAIT, wait_for_vblank);
}
