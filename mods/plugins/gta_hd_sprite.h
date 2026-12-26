#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* words: a 4-bit texture as the game uploads it, width_words x h. Its sprite is w x h texels, at the left.
 * rgba: room for width_words * 16 x h * 4 texels, palette index in red. Returns 0 when the size is out of range. */
int gta_hd_sprite(const uint16_t* words, int width_words, int w, int h, const uint16_t colours[16], uint8_t* rgba);
#ifdef __cplusplus
}
#endif
