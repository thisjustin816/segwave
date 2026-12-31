/* The band and a hUGETracker song take turns in one ROM. The test writes to these variables; nothing is drawn. */
#include <gb/gb.h>
#include "songs.h"
#include "segwave_band.h"

#define NOBODY 0u
#define BAND 1u
#define SONG 2u
#define SPARSE 3u           /* a song that opens with two channels at rest */
static const SegwaveSong sparse = { &win, 0, 0, 0 };
volatile uint8_t player, wanted, effect, effect_channel, jingle, ready;

/* Everything a new player has to find as it would at power-on, except what a sound effect holds. */
static void hand_over(void) {
    uint8_t busy = hUGE_mute_mask;
#ifndef FAULT_RING
    segwave_silence(busy);
#endif
#ifndef FAULT_MIXER
    NR51_REG = 0xFFu; NR50_REG = 0x77u;
#endif
    if (wanted == BAND) { segwave_seed = 0x5Au; segwave_band_start(busy); }
    else segwave_huge_start(wanted == SONG ? &theme : &sparse);
    player = wanted;
}

static void music(void) {
    if (effect && !--effect) { hUGE_mute_mask = 0u; segwave_silence((uint8_t)~effect_channel); }
    if (wanted != player) hand_over();
    if (jingle && player == SONG) { jingle = 0u; segwave_huge_jingle(&win, WIN_FRAMES); }
    if (player == BAND) segwave_band_tick(1u, hUGE_mute_mask);
    else if (player) segwave_huge_tick();
}

void main(void) {
    NR52_REG = 0x80u; NR51_REG = 0xFFu; NR50_REG = 0x77u;
    segwave_ask(SEGWAVE_VOICES, 3u, SEGWAVE_BAR);
    CRITICAL { add_VBL(music); }
    ready = 1u;
    for (;;) vsync();
}
