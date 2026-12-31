/* SegWave's example, for the original Game Boy and the Color. The band plays on; the harp in it gets louder as you walk
 * to it with left and right, A changes the melody at the next bar and SELECT at the
 * next phrase, after a drum fill, B plays a jingle, and START an effect. */
#include <gb/gb.h>
#include <gb/cgb.h>
#include <gbdk/console.h>
#include <stdio.h>
#include "songs.h"

#define HARP 152u
static const char *const names[] = { "MAIN   ", "MARCH  ", "SKIP   ", "SLOW   " };
static volatile uint8_t effect;
uint8_t x = 8u, melody;

static void music(void) NONBANKED {
    if (effect && !--effect) hUGE_mute_channel(HT_CH2, HT_CH_PLAY);
    segwave_huge_tick();
}

static void beep(void) {
    CRITICAL {
        hUGE_mute_channel(HT_CH2, HT_CH_MUTE);
        effect = 24u;
        NR21_REG = 0x80u; NR22_REG = 0xF3u; NR23_REG = 0x00u; NR24_REG = 0x87u;
    }
}

void main(void) {
    uint8_t pad = 0u, pressed, was;
    NR52_REG = 0x80u; NR51_REG = 0xFFu; NR50_REG = 0x77u;
    if (_cpu == CGB_TYPE) set_default_palette();                       // a Color starts with every color white
    printf("SEGWAVE\n\nLEFT RIGHT  WALK\nA  NEXT MELODY\nSELECT  WITH A FILL\nB  JINGLE\nSTART  EFFECT");
    gotoxy(19u, 12u); setchar('#');
    CRITICAL { segwave_huge_start(&theme); add_VBL(music); }
    for (;;) {
        gotoxy(x >> 3u, 12u); setchar(' ');
        was = pad; pad = joypad(); pressed = pad & ~was;
        if (pad & J_RIGHT && x != HARP - 8u) ++x;
        if (pad & J_LEFT && x) --x;
        gotoxy(x >> 3u, 12u); setchar('@');
        segwave_near(SEGWAVE_LAYER, HARP - x);
        if (pressed & (J_A | J_SELECT)) {
            melody = (melody + 1u) & 3u;
            segwave_ask(SEGWAVE_MELODY, melody, pressed & J_A ? SEGWAVE_BAR : SEGWAVE_PHRASE);
        }
        if (pressed & J_B) CRITICAL { segwave_huge_jingle(&win, WIN_FRAMES); }
        if (pressed & J_START) beep();
        gotoxy(0u, 8u); printf("MELODY %s %s\nHARP %d", names[segwave[SEGWAVE_MELODY].now], segwave_coming ? "FILL" : "    ", segwave[SEGWAVE_LAYER].now);
        vsync();
    }
}
