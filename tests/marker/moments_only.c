/* SegWave's moments, alone or with its driver or scheduler, under notes of the game's own. */
#include <gb/gb.h>
#include "segwave_moments.h"
#ifdef WITH_SCHEDULER
#include "segwave.h"
#endif
#ifdef WITH_DRIVER
#include "segwave_driver.h"
#endif

const uint8_t segwave_accents[][SEGWAVE_ACCENT_NOTES] = { { 1u, 2u, 3u } };
const uint8_t segwave_endings[][SEGWAVE_ENDING_NOTES] = { { 1u, 2u, 3u, 4u, SEGWAVE_REST, SEGWAVE_REST, SEGWAVE_REST, SEGWAVE_REST } };

void main(void) {
    uint8_t note;
    segwave_events = 1u;
    SEGWAVE_ASK_ENDING(1u, 200u);
    for (;;) {
        vsync();
        note = segwave_moment(0u);
#ifdef WITH_SCHEDULER
        segwave_step(0u);
#endif
#ifdef WITH_DRIVER
        segwave_advance();
#endif
        if (note < SEGWAVE_TIE) NR13_REG = note;
    }
}
