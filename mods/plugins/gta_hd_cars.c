/* HD cars, part of HD Textures (from your disc). The game draws a car as it stands on the disc until it is damaged or a door
 * moves: then it takes the car's picture out of video memory, lays the small changes over it ("deltas": dents, roof, doors)
 * and uploads the result to one of 22 places. Up to 640 results for one car, so tools/gta_hdpack.py cannot make them ahead:
 * the same enlarging runs here (gta_hd_sprite.c, about 1 ms), once for each new picture, just before the game uploads it. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "cpu_state.h"
#include "gpu.h"
#include "gpu_hd_textures.h"
#include "gta_hd_sprite.h"
#include "mod_plugins.h"

enum {
    SITE_NEW = 0x800E9C2Cu,      /* a car gets a place: just before LoadImage(rect in a0, picture in a1), place in *s4 */
    SITE_AGAIN = 0x800E9DA4u,    /* its changes are not the same any more: place in s3 */
    WORD_BOTH = 0x00431021u,     /* addu $v0,$v0,$v1: the rect's y, not used here */
    MANAGER = 0x80018CB0u,       /* pointer to the table of places */
    PLACES_AT = 0x1338,
    PLACES = 22,
    PLACE_SPRITE = 0x14,         /* width, height, u, v (bytes), texture page, palette (halves) */
    HEIGHT = 0x7F,               /* of the height byte; bit 7: a narrow vehicle, drawn at twice its size (0x800E8954) */
    PLACE_USED = 0x1C,           /* 1 while a car has the place */
    PLACE_RECT = 0x20,           /* pointer to the record that knows where the place is in video memory */
    WORDS_MOST = 16 * 128,
    SEEN = 4096                  /* a power of two. The engine keeps at most 64 MB of added pictures (more than 240, whatever is in
                                    them) and drops none: after that, a new state of a car stays original. */
};

static uint32_t s_seen[SEEN];
static uint32_t s_made, s_known, s_refused, s_frames, s_turn, s_doubled, s_other;

/* The engine forgets the added pictures when a pack is loaded: called by gta_hd_textures.cpp. */
void gta_hd_cars_reset(void) {
    memset(s_seen, 0, sizeof s_seen);
    s_made = s_known = s_refused = s_doubled = s_other = 0;
}

/* FNV-1a, only to know a picture again. */
static uint32_t name_of(const uint16_t* words, int count, int w, int h) {
    uint32_t hash = 2166136261u ^ (uint32_t)(w << 8 | h);
    for (int i = 0; i < count; ++i) hash = (hash ^ words[i]) * 16777619u;
    return hash ? hash : 1;
}

/* again: give it even when it was given before, for the pack can have been loaded again since (in-game menu). */
static void give(const uint16_t* words, int width_words, int h, uint32_t place, int again) {
    const int w = psx_mod_read_byte(place + PLACE_SPRITE), kind = psx_mod_read_byte(place + PLACE_SPRITE + 1);
    const uint16_t clut = psx_mod_read_half(place + PLACE_SPRITE + 6);
    const uint32_t x = (clut & 63u) * 16, y = clut >> 6 & 511u;
    if ((kind & HEIGHT) != h || w > width_words * 4 || w <= (width_words - 1) * 4) { ++s_other; return; } /* not the sprite of this place */
    const uint32_t name = name_of(words, width_words * h, w, h);
    uint32_t at = name & (SEEN - 1), tries = 0;
    while (s_seen[at] && s_seen[at] != name && ++tries < SEEN) at = (at + 1) & (SEEN - 1);
    const int known = s_seen[at] == name;
    if (known && !again) { ++s_known; return; }
    if (s_seen[at] && !known) return;
    static uint8_t rgba[16 * 16 * 128 * 4 * 4];
    if (!gta_hd_sprite(words, width_words, w, h, gpu_get_vram() + y * 1024 + x, rgba)) return;
    /* 0xFFFFFFFF: a picture of palette indices, good for every colour of the car. */
    const int there = gpu_hd_textures_add_picture(words, width_words, h, 0xFFFFFFFFu, rgba, (uint32_t)width_words * 16, (uint32_t)h * 4);
    s_seen[at] = name; /* a refused one too: it gets its next try from look_again */
    if (!known) { ++*(there ? &s_made : &s_refused); s_doubled += there && kind > HEIGHT; }
}

static void before_upload(struct CPUState* cpu, uint32_t address) {
    const uint32_t place = address == SITE_NEW ? psx_mod_read_word(cpu->gpr[20]) : cpu->gpr[19];
    const int width_words = psx_mod_read_half(cpu->gpr[4] + 4), h = psx_mod_read_half(cpu->gpr[4] + 6);
    uint16_t words[WORDS_MOST];
    if (width_words < 1 || width_words > 16 || h < 1 || h > 127) return;
    for (int i = 0; i < width_words * h; ++i) words[i] = psx_mod_read_half(cpu->gpr[5] + (uint32_t)i * 2);
    give(words, width_words, h, place, 0);
}

static int in_ram(uint32_t address) { return address >= 0x80010000u && address < 0x80200000u && !(address & 3); }

/* After a saved state is loaded, a damaged car is in video memory without having passed above: look twice a second.
 * One place at a time is given again in any case, about 1 ms. */
static void look_again(void) {
    if (++s_frames % 25 || !psx_mod_game_started()) return;
    const uint32_t manager = psx_mod_read_word(MANAGER);
    if (!in_ram(manager) || !in_ram(manager + PLACES_AT + PLACES * 4)) return;
    s_turn = (s_turn + 1) % PLACES;
    for (int i = 0; i < PLACES; ++i) {
        const uint32_t place = psx_mod_read_word(manager + PLACES_AT + (uint32_t)i * 4);
        if (!in_ram(place) || psx_mod_read_byte(place + PLACE_USED) != 1) continue;
        const uint32_t rect = psx_mod_read_word(place + PLACE_RECT);
        if (!in_ram(rect)) continue;
        const int w = psx_mod_read_byte(place + PLACE_SPRITE), h = psx_mod_read_byte(place + PLACE_SPRITE + 1) & HEIGHT;
        const uint32_t x = (uint32_t)psx_mod_read_half(rect + 0x18) + psx_mod_read_half(rect + 0x3C);
        const uint32_t y = (uint32_t)psx_mod_read_half(rect + 0x1A) + psx_mod_read_half(rect + 0x3E);
        const int width_words = (w + 3) / 4;
        if (w < 1 || w > 64 || h < 1 || h > 127 || x + (uint32_t)width_words > 1024 || y + (uint32_t)h > 512) continue;
        uint16_t words[WORDS_MOST];
        for (int r = 0; r < h; ++r)
            memcpy(words + r * width_words, gpu_get_vram() + (y + (uint32_t)r) * 1024 + x, (size_t)width_words * 2);
        give(words, width_words, h, place, i == (int)s_turn);
    }
}

static int stats(const char* args, char* reply, int cap) {
    (void)args;
    return snprintf(reply, (size_t)cap, "{\"made\":%u,\"known\":%u,\"refused\":%u,\"doubled\":%u,\"other\":%u}", s_made, s_known, s_refused,
                    s_doubled, s_other) > 0;
}

PSX_MOD_CONSTRUCTOR(gta_hd_cars_register) {
    psx_mod_register_instruction_plugin("gta.hd-textures", SITE_NEW, WORD_BOTH, before_upload);
    psx_mod_register_instruction_plugin("gta.hd-textures", SITE_AGAIN, WORD_BOTH, before_upload);
    psx_mod_register_vblank_plugin("gta.hd-textures", look_again);
    psx_mod_register_command("gta_hd_cars", stats);
}
