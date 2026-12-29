/* Cars, people and objects keep a steady size.
 *
 * The routine that draws them (0x800E88AC) works out the four corners of each sprite with a fraction of a console dot, then
 * keeps the whole dots only, each corner for itself. As the camera or the sprite moves by a hair, one side steps a dot and the
 * other does not: at a higher internal resolution this is seen as a car that grows and shrinks while it drives.
 *
 * The game's own values are left alone. Just before it asks for the drawing command, the eight products that still hold the
 * fractions are read from the registers; once the four corners are written, the renderer is given the fraction of each one,
 * through the precision shadow the engine keeps for projected vertices. Only the drawing reads it.
 *
 * The same idea as our Grand Theft Auto 2 port (sprite_precision.c there), here through two instruction hooks: the
 * fractions exist in registers only. */
#include <stdint.h>
#include <stdio.h>

#include "cpu_state.h"
#include "mod_plugins.h"
#include "pgxp.h"

extern void gte_geometry_correction_set(int enabled);
extern int gte_geometry_correction_enabled(void);

enum {
    SITE_CORNERS = 0x800E8D18u, /* jal: the packet is asked for; the products of the four corners are all still in registers */
    WORD_CORNERS = 0x0C042D67u,
    SITE_WRITTEN = 0x800E8D44u, /* the eight halfwords of the corners are in the packet at s0 */
    WORD_WRITTEN = 0x8FB80050u  /* lw t8,80(sp) */
};

static int32_t s_x[4], s_y[4]; /* corners of the sprite being drawn, 16.16, as the game computed them */
static int s_known;
static volatile int s_off;     /* for comparisons: {"cmd":"mod_cmd","name":"steady_cars","args":"0"} */

/* A screen coordinate is (product >> 16) + centre; the low half of the product is what the game drops. */
static int32_t exact(uint32_t product, uint32_t centre)
{
    return (int32_t)((centre << 16) + product);
}

static void corners(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    const uint32_t cx = cpu->gpr[7], cy = cpu->gpr[6]; /* a3, a2 */
    s_x[0] = exact(cpu->gpr[16], cx); s_y[0] = exact(cpu->gpr[8], cy);  /* s0, t0 */
    s_x[1] = exact(cpu->gpr[11], cx); s_y[1] = exact(cpu->gpr[12], cy); /* t3, t4 */
    s_x[2] = exact(cpu->gpr[10], cx); s_y[2] = exact(cpu->gpr[3], cy);  /* t2, v1 */
    s_x[3] = exact(cpu->gpr[13], cx); s_y[3] = exact(cpu->gpr[14], cy); /* t5, t6 */
    s_known = 1;
}

static void written(struct CPUState* cpu, uint32_t address)
{
    (void)address;
    const uint32_t packet = cpu->gpr[16]; /* s0 */
    if (!s_known || s_off || packet == 0) return;
    s_known = 0;
    if (!gte_geometry_correction_enabled()) gte_geometry_correction_set(1);
    if (!pgxp_enabled()) pgxp_set_enabled(1);
    pgxp_set_tolerance(1.0f); /* a fraction is less than one dot; the engine's 0.5 would drop half of them */
    for (uint32_t v = 0; v < 4u; v++) {
        const uint32_t at = packet + 8u + 8u * v, word = psx_mod_read_word(at);
        /* Refine only the point this word was cut from. */
        if ((uint16_t)(s_x[v] >> 16) != (uint16_t)word || (uint16_t)(s_y[v] >> 16) != (uint16_t)(word >> 16)) continue;
        pgxp_gte_push_sxy(s_x[v], s_y[v], 0, word);
        pgxp_store_gte_reg(at, 14);
    }
}

static int switch_command(const char* args, char* reply, int cap)
{
    if (args && (args[0] == '0' || args[0] == '1')) s_off = args[0] == '0';
    snprintf(reply, (size_t)cap, "%s", s_off ? "off" : "on");
    return 0;
}

static void steady_activate(void)
{
    s_known = 0;
}

PSX_MOD_CONSTRUCTOR(gta_steady_cars_register)
{
    (void)psx_mod_register_command("steady_cars", switch_command);
    psx_mod_register_activation_plugin("gta.steady-cars", steady_activate);
    psx_mod_register_instruction_plugin("gta.steady-cars", SITE_CORNERS, WORD_CORNERS, corners);
    psx_mod_register_instruction_plugin("gta.steady-cars", SITE_WRITTEN, WORD_WRITTEN, written);
}
