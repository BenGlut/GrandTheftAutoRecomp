/* One 16-colour sprite, 4 times larger: the "sprites and letters" way of tools/gta_hdpack.py (scale2x with a colour
 * tolerance, then a smooth 2x that goes back to the palette), with the same bytes as a result. For the pictures the game
 * puts together while it runs, which no pack made ahead can hold. tools/test_hd_sprite.py compares the two. */
#include "gta_hd_sprite.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>

#ifdef __clang__
#pragma STDC FP_CONTRACT OFF /* the tool's arithmetic: no fused multiply-add */
#endif

#define MAX_W 64
#define MAX_H 128
#define MEMO (1u << 17) /* more than the texels of the largest sprite's result */

typedef struct { double r, g, b, c; } Colour;
typedef struct { uint64_t key; uint8_t best; } Memo;

static double mitchell(double x) {
    const double b = 1.0 / 3, c = b;
    x = fabs(x);
    if (x < 1)
        return ((12 - 9 * b - 6 * c) * pow(x, 3) + (-18 + 12 * b + 6 * c) * x * x + 6 - 2 * b) / 6;
    if (x < 2)
        return ((-b - 6 * c) * pow(x, 3) + (6 * b + 30 * c) * x * x + (-12 * b - 48 * c) * x + 8 * b + 24 * c) / 6;
    return 0.0;
}

static int alike(uint16_t a, uint16_t b) {
    if ((a == 0) != (b == 0)) return 0;
    const int r = a & 31, g = a >> 5 & 31, u = a >> 10 & 31, s = b & 31, h = b >> 5 & 31, v = b >> 10 & 31;
    const double la = .299 * r + .587 * g + .114 * u, lb = .299 * s + .587 * h + .114 * v;
    return fabs(la - lb) * 2 + (double)(abs((r - g) - (s - h)) + abs((u - g) - (v - h))) / 2 <= 3.0;
}

static int clamp(int v, int top) { return v < 0 ? 0 : v > top ? top : v; }

int gta_hd_sprite(const uint16_t* words, int width_words, int w, int h, const uint16_t colours[16], uint8_t* rgba) {
    if (w < 1 || h < 1 || w > MAX_W || h > MAX_H || width_words * 4 < w) return 0;
    const int wide = w * 2, high = h * 2, line = width_words * 16; /* line: texels in a row of the result */
    uint8_t* twice = malloc((size_t)wide * high);
    Colour* rows = malloc(sizeof(Colour) * wide * 2 * high);
    uint16_t* around = malloc(sizeof(uint16_t) * wide);
    Memo* memo = malloc(sizeof(Memo) * MEMO);
    if (!twice || !rows || !around || !memo) { free(twice); free(rows); free(around); free(memo); return 0; }
    memset(memo, 0xff, sizeof(Memo) * MEMO);
#define TEXEL(x, y) (words[(y) * width_words + ((x) >> 2)] >> (((x) & 3) * 4) & 15)
    uint8_t opaque[16], near[16][16];
    Colour rgb[16];
    int clear = 0;
    for (int i = 15; i >= 0; --i) {
        const uint16_t v = colours[i];
        opaque[i] = v != 0;
        if (!v) clear = i;
        rgb[i] = (Colour){v & 31, v >> 5 & 31, v >> 10 & 31, v ? 1.0 : 0.0};
        for (int j = 0; j < 16; ++j) near[i][j] = i == j || alike(v, colours[j]);
    }
    /* What the game leaves around the sprite: simply enlarged. */
    for (int y = 0; y < h * 4; ++y)
        for (int x = 0; x < line; ++x) {
            const int v = TEXEL(x >> 2, y >> 2);
            uint8_t* p = rgba + ((size_t)y * line + x) * 4;
            p[0] = (uint8_t)v; p[1] = p[2] = 0; p[3] = v ? 255 : 0;
        }
    /* scale2x: staircases become diagonals. */
    for (int y = 0; y < h; ++y)
        for (int x = 0; x < w; ++x) {
            const int e = TEXEL(x, y), b = y ? TEXEL(x, y - 1) : e, k = y < h - 1 ? TEXEL(x, y + 1) : e;
            const int d = x ? TEXEL(x - 1, y) : e, f = x < w - 1 ? TEXEL(x + 1, y) : e;
            const int turn = b != k && d != f && !near[b][k] && !near[d][f];
            uint8_t* p = twice + (size_t)y * 2 * wide + x * 2;
            p[0] = (uint8_t)(turn && near[d][b] ? d : e);
            p[1] = (uint8_t)(turn && near[b][f] ? f : e);
            p[wide] = (uint8_t)(turn && near[d][k] ? d : e);
            p[wide + 1] = (uint8_t)(turn && near[k][f] ? f : e);
        }
    /* Interpolate the colours, then take the palette entry that is closest. */
    int first[2];
    double weight[2][4];
    for (int i = 0; i < 2; ++i) {
        const double at = (i + .5) / 2 - .5;
        first[i] = (int)floor(at) - 1;
        for (int j = 0; j < 4; ++j) weight[i][j] = mitchell(at - first[i] - j);
    }
    for (int y = 0; y < high; ++y)
        for (int x = 0; x < wide; ++x)
            for (int i = 0; i < 2; ++i) {
                Colour sum = {0, 0, 0, 0};
                for (int j = 0; j < 4; ++j) {
                    const Colour* q = &rgb[twice[y * wide + clamp(x + first[i] + j, wide - 1)]];
                    const double k = weight[i][j] * q->c;
                    sum.r += q->r * k; sum.g += q->g * k; sum.b += q->b * k; sum.c += k;
                }
                rows[(size_t)y * wide * 2 + x * 2 + i] = sum;
            }
    for (int y = 0; y < high; ++y) {
        for (int x = 0; x < wide; ++x) {
            around[x] = 0;
            for (int t = -1; t < 2; ++t)
                for (int s = -1; s < 2; ++s) {
                    if (x + s < 0 || x + s >= wide) continue;
                    const int v = twice[clamp(y + t, high - 1) * wide + x + s];
                    if (opaque[v]) around[x] |= (uint16_t)(1u << v);
                }
        }
        for (int i = 0; i < 2; ++i) {
            const Colour* r[4];
            for (int j = 0; j < 4; ++j) r[j] = rows + (size_t)clamp(y + first[i] + j, high - 1) * wide * 2;
            const double *k = weight[i];
            uint8_t* out = rgba + (size_t)(y * 2 + i) * line * 4;
            for (int x = 0; x < wide * 2; ++x, out += 4) {
                const Colour *a = r[0] + x, *b = r[1] + x, *c = r[2] + x, *d = r[3] + x;
                const uint16_t mine = around[x / 2];
                const double cover = a->c * k[0] + b->c * k[1] + c->c * k[2] + d->c * k[3];
                int best = clear;
                if (!(cover < .5) && mine) {
                    const double red = (a->r * k[0] + b->r * k[1] + c->r * k[2] + d->r * k[3]) / cover;
                    const double green = (a->g * k[0] + b->g * k[1] + c->g * k[2] + d->g * k[3]) / cover;
                    const double blue = (a->b * k[0] + b->b * k[1] + c->b * k[2] + d->b * k[3]) / cover;
                    const uint64_t key = (uint64_t)(uint16_t)(int)(red * 2) << 32 | (uint64_t)(uint8_t)(int)(green * 2) << 24 |
                                         (uint64_t)(uint8_t)(int)(blue * 2) << 16 | mine;
                    uint32_t at = (uint32_t)((key * 0x9E3779B97F4A7C15u) >> 47) & (MEMO - 1);
                    while (memo[at].key != key && memo[at].key != ~(uint64_t)0) at = (at + 1) & (MEMO - 1);
                    if (memo[at].key != key) { /* the first texel of a kind decides for the others, as in the tool */
                        double least = 1e9;
                        for (int n = 0; n < 16; ++n) {
                            if (!opaque[n]) continue;
                            const double dr = rgb[n].r - red, dg = rgb[n].g - green, db = rgb[n].b - blue;
                            double off = .299 * (dr * dr) + .587 * (dg * dg) + .114 * (db * db);
                            if (!(mine >> n & 1)) off = off * 3 + .15;
                            if (off < least) { least = off; best = n; }
                        }
                        memo[at].key = key;
                        memo[at].best = (uint8_t)best;
                    }
                    best = memo[at].best;
                }
                out[0] = (uint8_t)best; out[1] = out[2] = 0; out[3] = opaque[best] ? 255 : 0;
            }
        }
    }
#undef TEXEL
    free(twice); free(rows); free(around); free(memo);
    return 1;
}
