#include "segwave_moments.h"

#if SEGWAVE_ENDING_FRAMES < 2
#error "SEGWAVE_ENDING_FRAMES has to be 2 or more: the ending is over on its last note's last frame"
#endif

#ifdef SEGWAVE_MOMENTS_ALONE
/* docs/marker.md: what segwave.c would bring. */
#include "segwave_version.h"
const uint8_t segwave_marker[8] = SEGWAVE_MARKER;
#endif

volatile uint8_t segwave_events, segwave_accent, segwave_ending, segwave_ending_which, segwave_ending_left;
/* Where the accent or the ending is; they never play together. */
static uint8_t segwave_moment_row, segwave_moment_note, segwave_moment_frame;

uint8_t segwave_moment(uint8_t taken) SEGWAVE_CALL {
    uint8_t note, bit;
#if defined(__SDCC) && !defined(SEGWAVE_MOMENTS_ALONE)
    /* No code: the linker stops here if the build doesn't have segwave.c, which brings the marker. */
    __asm
    .globl _segwave_marker
    __endasm;
#endif
    if (segwave_ending) {
        if (segwave_ending == SEGWAVE_ENDED) return SEGWAVE_TIE;
        if (!segwave_ending_which || !segwave_ending_left || !--segwave_ending_left) goto ended;
        if (segwave_ending == SEGWAVE_PLAYING) goto ending;
    }
    note = segwave_events;
    if (!taken) {
        if (note) {
            segwave_events = 0u;
            segwave_moment_row = 7u;
            for (bit = 0x80u; !(note & bit); bit >>= 1u) --segwave_moment_row;
            segwave_accent = bit;
            segwave_moment_note = segwave_moment_frame = 0u;
        }
        if (segwave_accent) {
            note = SEGWAVE_TIE;
            if (!segwave_moment_frame) {
                note = segwave_accents[segwave_moment_row][segwave_moment_note];
                if (note == SEGWAVE_REST) { segwave_accent = 0u; note = SEGWAVE_TIE; }
            }
            if (++segwave_moment_frame == SEGWAVE_ACCENT_FRAMES) {
                segwave_moment_frame = 0u;
                if (++segwave_moment_note == SEGWAVE_ACCENT_NOTES) segwave_accent = 0u;
            }
            if (segwave_accent || note != SEGWAVE_TIE) return note;
        }
    }
    if (!segwave_ending) return SEGWAVE_TIE;
    if (segwave_events || segwave_accent) return SEGWAVE_TIE;
    segwave_ending = SEGWAVE_PLAYING;
    segwave_moment_note = segwave_moment_frame = 0u;
ending:
    note = segwave_moment_frame ? SEGWAVE_TIE : segwave_endings[segwave_ending_which - 1u][segwave_moment_note];
    if (++segwave_moment_frame == SEGWAVE_ENDING_FRAMES) {
        segwave_moment_frame = 0u;
        if (++segwave_moment_note == SEGWAVE_ENDING_NOTES) goto ended;
    }
    return note;
ended:
    segwave_ending = SEGWAVE_ENDED;
    segwave_events = segwave_accent = 0u;
    return SEGWAVE_REST;
}
