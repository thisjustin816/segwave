/* hUGEDriver without SegWave. */
#include <gb/gb.h>
#include "songs.h"

void main(void) {
    NR52_REG = 0x80u; NR51_REG = 0xFFu; NR50_REG = 0x77u;
    hUGE_init(&win);
    for (;;) { vsync(); hUGE_dosound(); }
}
