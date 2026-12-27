/* Grand Theft Auto (Europe, SLES-00032): analog stick.
 *
 * Package: mods/preloaded/packages/gta.analog. The game only knows a digital
 * pad: left / right turn the character or the car at a fixed rate, whatever
 * the camera shows. The mod turns the left stick into those presses:
 *
 * - "direction": the front of the character or of the car turns towards the
 *   point of the screen the stick aims at, in reverse too; on foot the
 *   character also walks there.
 * - "steer": left / right as on the console, but proportional: the button is
 *   held for a share of the game frames. On foot, up walks and down backs up.
 *
 * Accelerating, braking and everything else stay on their buttons. Only the pad
 * is changed, never the game's state. In menus, on the map and in the pause menu
 * the stick is the direction buttons.
 *
 * Headings run 0..1023; heading a moves along (sin a, cos a) with x to the
 * right and y down the screen, and "left" increases it. */

#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "cpu_state.h"
#include "mod_plugins.h"

enum {
    SITE_TARGET = 0x800D4354u,      /* camera update; v0 = record of who it follows */
    WORD_TARGET = 0x00002021u,      /* addu a0,zero,zero */
    TARGET_TYPE = 0x8002B5B0u,      /* 0 vehicle, 1 and 2 on foot */
    KEY_TABLE = 0x80044770u,        /* key code of each action in the chosen controls layout */
    IN_GAME_VBLANKS = 12u,          /* no camera update for longer: menu, pause or loading */
    KEY_LEFT = 0, KEY_RIGHT = 1, KEY_FORWARD = 2, KEY_BACK = 3
};

static uint32_t s_vblanks, s_target_vblank;
static uint32_t s_frames;           /* game frames */
static int s_seen, s_vehicle;
static int32_t s_heading, s_rate, s_x, s_y;
static int s_backwards;             /* the vehicle rolls backwards */
static int s_foot_direction = 1, s_vehicle_direction = 1;
static uint32_t s_last_out = 0xFFFFu;
static uint32_t s_turn_frame;       /* on foot: game frame of the current turn decision */
static int s_turn, s_held;          /* on foot: this frame's button and the last one's (1 left, -1 right) */
static int32_t s_debt;              /* on foot, steer: heading still to turn */
static uint32_t s_debt_frame;
static int32_t s_step = 48;         /* on foot: turn of one game frame with the button held */

static int32_t wrap(int32_t a)
{
    return ((a + 512) & 1023) - 512;
}

static void read_target(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    const uint32_t record = cpu->gpr[2];
    const int vehicle = psx_mod_read_word(TARGET_TYPE) == 0u;
    const int32_t heading = psx_mod_read_half(record + 18u) & 1023;
    const int fresh = !s_seen || vehicle != s_vehicle || s_vblanks - s_target_vblank > IN_GAME_VBLANKS;
    s_rate = fresh ? 0 : wrap(heading - s_heading);
    s_heading = heading;
    /* The game's speed has no sign: compare the move (16.16) with the heading. */
    const int32_t x = (int32_t)psx_mod_read_word(record);
    const int32_t y = (int32_t)psx_mod_read_word(record + 4u);
    if (fresh) {
        s_backwards = 0;
    } else {
        const float angle = (float)heading * (3.14159265f / 512.0f);
        const float along = ((float)(x - s_x) * sinf(angle) + (float)(y - s_y) * cosf(angle)) / 65536.0f;
        if (along > 0.25f) s_backwards = 0;
        if (along < -0.25f) s_backwards = 1;
    }
    s_x = x;
    s_y = y;
    s_vehicle = vehicle;
    s_target_vblank = s_vblanks;
    s_seen = 1;
    ++s_frames;
}

/* 1 on `share` (0..256) of the game frames, evenly spread. */
static int pulse(int32_t share)
{
    if (share >= 256) return 1;
    if (share <= 0) return 0;
    return ((s_frames + 1u) * (uint32_t)share >> 8) != (s_frames * (uint32_t)share >> 8);
}

/* Pad bit of an action. The game gives every pad button a fixed key code (its
 * table at 0x8003BEF0); a controls layout assigns the codes to actions. */
static uint32_t key(int index)
{
    switch (psx_mod_read_word(KEY_TABLE + 4u * (uint32_t)index)) {
    case 0x01: return 0x0010u;      /* Up */
    case 0x02: return 0x0040u;      /* Down */
    case 0x03: return 0x0080u;      /* Left */
    case 0x04: return 0x0020u;      /* Right */
    case 0x57: return 0x0100u;      /* L2 */
    case 0x58: return 0x0200u;      /* R2 */
    case 0x5A: return 0x0400u;      /* L1 */
    case 0x59: return 0x0800u;      /* R1 */
    case 0x33: return 0x1000u;      /* Triangle */
    case 0x30: return 0x2000u;      /* Circle */
    case 0x22: return 0x4000u;      /* Cross */
    case 0x2A: return 0x8000u;      /* Square */
    default: return 0u;
    }
}

/* On foot the game reads the buttons once per game frame: a new press turns by
 * 16, one held from the frame before by 16 per vblank of the frame (48 as
 * a rule). Returns the button that brings `error` closest to 0: 1 left, -1 right. */
static int foot_turn(int32_t error)
{
    if (s_held && error * s_held > 0) {
        return error * s_held >= s_step - 8 ? s_held : 0;
    }
    if (s_held) return 0;
    return error > 8 ? 1 : error < -8 ? -1 : 0;
}

/* Outside the city: the player's own buttons, always as a digital pad. The
 * launcher saves its pads as "analog", and the game does not read the buttons of
 * a pad that shows itself as analog, so passing the stock pad through left every
 * menu without an answer. A stock digital pad already has the stick folded in. */
static int menu_pad(const PSXModPadFrame* in, PSXModPadOutput* out)
{
    if (out->type != PSX_MOD_PAD_DIGITAL) {
        if (in->ly < 64u) out->buttons &= ~0x0010u;     /* up */
        if (in->lx > 192u) out->buttons &= ~0x0020u;    /* right */
        if (in->ly > 192u) out->buttons &= ~0x0040u;    /* down */
        if (in->lx < 64u) out->buttons &= ~0x0080u;     /* left */
    }
    out->lx = out->ly = out->rx = out->ry = 0x80;
    out->type = PSX_MOD_PAD_DIGITAL;
    return 1;
}

static int transform(const PSXModPadFrame* in, PSXModPadOutput* out)
{
    const float x = ((float)in->lx - 128.0f) / 127.0f;
    const float y = ((float)in->ly - 128.0f) / 127.0f;
    const float size = sqrtf(x * x + y * y);
    if (!s_seen || s_vblanks - s_target_vblank > IN_GAME_VBLANKS) return menu_pad(in, out);

    if (s_turn_frame != s_frames) {
        s_held = s_frames - s_turn_frame == 1u ? s_turn : 0;
        s_turn_frame = s_frames;
        s_debt -= s_rate;
        if (s_held && s_rate * s_held > 16) s_step = s_rate * s_held;
    }
    s_turn = 0;

    uint32_t press = 0;
    int32_t turn = 0;               /* share of frames, positive = left */
    if (size < 0.25f) {
        s_debt = 0;                 /* the host buttons alone, without the stock stick handling */
    } else if (s_vehicle ? s_vehicle_direction : s_foot_direction) {
        const int32_t aim = (int32_t)lroundf(atan2f(x, y) * (512.0f / 3.14159265f));
        /* Look ahead: turning goes on for a moment after the button. */
        const int32_t error = wrap(aim - s_heading - (s_vehicle ? s_rate * 5 : 0));
        const int32_t distance = error < 0 ? -error : error;
        if (s_vehicle) {
            if (distance > 6) turn = 48 + distance * 4;
        } else {
            s_turn = foot_turn(error);
            if (distance < 160 && size > 0.45f) press |= key(KEY_FORWARD);
        }
        if (error < 0) turn = -turn;    /* vehicle only */
        if (s_vehicle && s_backwards) turn = -turn;     /* the wheels work the other way round */
    } else {
        const float side = x < 0.0f ? -x : x;
        if (side > 0.2f) turn = (int32_t)((side - 0.2f) / 0.75f * 256.0f);
        if (turn > 256) turn = 256;
        if (x > 0.0f) turn = -turn;
        if (!s_vehicle) {
            if (s_debt_frame != s_frames) s_debt += turn * s_step / 256;
            s_debt_frame = s_frames;
            if (s_debt > 96) s_debt = 96;
            if (s_debt < -96) s_debt = -96;
            if (turn == 0) s_debt = 0;
            s_turn = turn >= 256 ? 1 : turn <= -256 ? -1 : foot_turn(s_debt);
        }
        if (!s_vehicle && y < -0.5f) press |= key(KEY_FORWARD);
        if (!s_vehicle && y > 0.5f) press |= key(KEY_BACK);
    }
    if (!s_vehicle) {
        if (s_turn) press |= key(s_turn > 0 ? KEY_LEFT : KEY_RIGHT);
    } else if (pulse(turn < 0 ? -turn : turn)) press |= key(turn > 0 ? KEY_LEFT : KEY_RIGHT);

    out->buttons = in->buttons & ~press & 0xFFFFu;
    out->lx = out->ly = out->rx = out->ry = 0x80;
    out->type = PSX_MOD_PAD_DIGITAL;
    s_last_out = out->buttons;
    return 1;
}

static void analog_vblank(void)
{
    ++s_vblanks;
}

static void read_mode(const char* id, const char* value)
{
    const int direction = strcmp(value, "steer") != 0;
    if (strcmp(id, "foot") == 0) s_foot_direction = direction;
    if (strcmp(id, "vehicle") == 0) s_vehicle_direction = direction;
}

static void analog_activate(void)
{
    static const PSXModPadTransform pad = {
        sizeof(PSXModPadTransform), PSX_MOD_PAD_TYPE_BIT(PSX_MOD_PAD_DIGITAL),
        PSX_MOD_PAD_DIGITAL, transform
    };
    static const char* const ids[] = { "foot", "vehicle" };
    for (int i = 0; i < 2; ++i) {
        char value[16] = "direction";
        psx_mod_current_option_value(ids[i], value, sizeof value);
        read_mode(ids[i], value);
    }
    s_seen = 0;
    psx_mod_set_pad_transform(0, &pad);
}

static int analog_option_changed(const char* option_id, const char* value)
{
    read_mode(option_id, value);
    return 1;
}

static int analog_stats(const char* args, char* out, int cap)
{
    (void)args;
    return snprintf(out, (size_t)cap,
                    "{\"vehicle\":%d,\"heading\":%d,\"rate\":%d,\"backwards\":%d,\"frames\":%u,\"active\":%d,\"out\":%u}",
                    s_vehicle, (int)s_heading, (int)s_rate, s_backwards, s_frames,
                    s_seen && s_vblanks - s_target_vblank <= IN_GAME_VBLANKS, s_last_out) > 0;
}

PSX_MOD_CONSTRUCTOR(gta_analog_register)
{
    psx_mod_register_activation_plugin("gta.analog", analog_activate);
    psx_mod_register_option_changed_plugin("gta.analog", analog_option_changed);
    psx_mod_register_vblank_plugin("gta.analog", analog_vblank);
    psx_mod_register_instruction_plugin("gta.analog", SITE_TARGET, WORD_TARGET, read_target);
    psx_mod_register_command("gta_analog_stats", analog_stats);
}
