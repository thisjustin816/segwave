/* SegWave's driver alone, for a game that has its own way to time changes. */
#include <gb/gb.h>
#include "segwave_driver.h"

void main(void) {
    NR52_REG = 0x80u; NR51_REG = 0xFFu; NR50_REG = 0x77u;
    for (;;) {
        vsync();
        segwave_drums_tick(0u);
        if (!segwave_frame && !(segwave_at & 3u)) segwave_thump(1040u, 0x40u);
        segwave_bass(1546u, 0x60u, 0u);
        segwave_advance();
    }
}
