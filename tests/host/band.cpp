/* The band on the computer. Lines of input: a frame, then s STYLE WHEN, v VOICES WHEN, b BUSY, or g GAP (that many frames
 * pass before the next call), or w (an effect had the wave channel between two ticks). The last line is a frame and q. */
#include "gb/hardware.h"
#include <stdlib.h>
#include "segwave.c"
#include "segwave_band.h"
unsigned host_frame;

int main(int count, char **given) {
    unsigned at, a, b, busy = 0;
    char what;
    segwave_ask(SEGWAVE_VOICES, 3, SEGWAVE_BAR);
    if (count > 1) busy = atoi(given[1]);        /* the channels an effect has when the band starts */
    segwave_band_start(busy);
    host_frame = 1;
    while (scanf("%u %c", &at, &what) == 2) {
        while (host_frame <= at) {
            segwave_band_tick(1, busy);
            printf("%u now %u %u %u %u %u %u\n", host_frame, segwave[0].now, segwave[1].now, segwave_bar, segwave_at, segwave_frame, segwave_coming);
            ++host_frame;
        }
        if (what == 'q') return 0;
        if (what == 'w') { segwave_wave_lost = 1; continue; }
        if (scanf("%u", &a) != 1) return 1;
        if (what == 'b') { busy = a; continue; }
        if (what == 'g') { host_frame += a - 1; segwave_band_tick(a, busy); ++host_frame; continue; }
        if (scanf("%u", &b) != 1) return 1;
        segwave_ask(what == 's' ? SEGWAVE_STYLE : SEGWAVE_VOICES, a, b);
    }
    return 1;
}
