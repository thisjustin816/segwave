/* SegWave under a driver of the game's own: no hUGEDriver in the ROM. */
#include <gb/gb.h>
#include "segwave.h"

void main(void) {
    uint8_t step = 0u;
    segwave_ask(0u, 1u, SEGWAVE_BAR);
    for (;;) {
        vsync();
        if (segwave_step(step) & 1u) NR23_REG = segwave[0].now;
        step = (step + 1u) & 63u;
    }
}
