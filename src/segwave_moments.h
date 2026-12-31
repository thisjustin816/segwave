/* Moments: a few notes over the music when something happens in the game, and a last phrase that ends it. Like the
 * scheduler, this plays nothing itself. It says which note is due, and the game's own code strikes it.
 *
 * The game, from the main loop. Where the music plays from an interrupt, put either in CRITICAL { }:
 *   segwave_events |= 1u << n         event n happened, 0 to 7. When several wait at once, the highest number is heard
 *                                     and the others are dropped, so number them by how much each one matters.
 *   SEGWAVE_ASK_ENDING(which, frames) ends the music with an ending, from 1, once the accents are over; 0 only stops it.
 *                                     It is over after this many frames, 1 to 255, even if it never got to play.
 * Whatever plays the music, once a frame:
 *   segwave_moment(taken)             the key to strike now, SEGWAVE_REST to be silent, or SEGWAVE_TIE for nothing new.
 *                                     taken is not 0 while an effect has the accents' channel: an event then waits, and
 *                                     an accent stops where it is until the channel is free again.
 *   segwave_accent                    the bit of the event whose accent plays, 0 for none: its channel is the accent's
 *   segwave_ending                    SEGWAVE_PLAYING from the ending's first note: the music leaves it the channels.
 *                                     SEGWAVE_ENDED when it is over, which the game's main loop can wait for.
 *
 * The game has the tables, in the bank of the code that calls segwave_moment():
 *   const uint8_t segwave_accents[][SEGWAVE_ACCENT_NOTES]    the keys of each event's accent; SEGWAVE_REST ends one early
 *   const uint8_t segwave_endings[][SEGWAVE_ENDING_NOTES]    the keys of each ending, a step each */
#ifndef SEGWAVE_MOMENTS_H
#define SEGWAVE_MOMENTS_H
#include <stdint.h>
#ifdef __SDCC
#include <gbdk/platform.h>     /* BANKED and NONBANKED */
#endif
#include "segwave_config.h"

/* A game that has this without segwave.c defines SEGWAVE_MOMENTS_ALONE in segwave_config.h, for docs/marker.md. */

/* How many notes an accent and an ending have, and the frames of each, 2 or more for an ending's. */
#ifndef SEGWAVE_ACCENT_NOTES
#define SEGWAVE_ACCENT_NOTES 3u
#endif
#ifndef SEGWAVE_ACCENT_FRAMES
#define SEGWAVE_ACCENT_FRAMES 8u
#endif
#ifndef SEGWAVE_ENDING_NOTES
#define SEGWAVE_ENDING_NOTES 8u
#endif
#ifndef SEGWAVE_ENDING_FRAMES
#define SEGWAVE_ENDING_FRAMES 12u
#endif
#ifndef SEGWAVE_CALL
#define SEGWAVE_CALL
#endif
#define SEGWAVE_TIE 254u
#define SEGWAVE_REST 255u

extern const uint8_t segwave_accents[][SEGWAVE_ACCENT_NOTES];
extern const uint8_t segwave_endings[][SEGWAVE_ENDING_NOTES];

#define SEGWAVE_ENDING 1u       /* asked for */
#define SEGWAVE_PLAYING 2u
#define SEGWAVE_ENDED 3u
extern volatile uint8_t segwave_events, segwave_accent, segwave_ending, segwave_ending_which, segwave_ending_left;
#define SEGWAVE_ASK_ENDING(which, frames) do { \
        segwave_ending_which = (which); segwave_ending_left = (frames); segwave_ending = SEGWAVE_ENDING; \
    } while (0)
/* The music starts over: nothing waits and nothing plays. */
#define SEGWAVE_MOMENTS_CLEAR() do { \
        segwave_events = segwave_accent = segwave_ending = 0u; \
    } while (0)
uint8_t segwave_moment(uint8_t taken) SEGWAVE_CALL;
#endif
