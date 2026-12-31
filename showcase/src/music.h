/* Everything that sounds: the songs, the chase, the band, and the little tunes and effects over them. One of the first
 * three plays at a time, and each hands over to the next on a boundary, so the music never stops. */
#ifndef MUSIC_H
#define MUSIC_H
#include <stdint.h>
#include "segwave.h"
#include "segwave_moments.h"

/* What SEGWAVE_PLACE can be */
#define PLAY_LINE 0u
#define PLAY_NEAR 1u
#define PLAY_MARKS 2u
#define PLAY_CHASE 3u
#define PLAY_BAND 4u

#define BEFORE_THE_NEXT_HALF 7u         /* a boundary for a change of music: twice a bar */
/* The players of the band, in the order of their letters */
#define BASS 1u
#define CHORDS 2u
#define TUNE 4u
#define DRUMMER 8u
#define FOUND 0u                        /* the event that a question mark is */

extern volatile uint8_t music_place;    /* which music plays */
extern volatile uint8_t music_step;     /* the step that plays, 0 to 63 */
extern volatile uint8_t music_frame;    /* and the frame of it */
extern volatile uint8_t music_struck;   /* a bit for each channel that struck a note since the picture last looked */
extern volatile uint8_t music_fanfare;  /* ask for the fanfare */
/* Ask for a noise: the low byte of its first note, 0x80 for the player's own and lower for a fall */
extern volatile uint8_t music_boing;
extern volatile uint8_t music_stopped;  /* the full stop has been played, and nothing sounds */

void music_start(uint8_t place) NONBANKED;
void music_tick(void) NONBANKED;        /* once a frame, from the interrupt */
/* The frames from now to a boundary: when a change asked for now will be heard */
uint8_t music_wait(uint8_t boundary, uint8_t least) NONBANKED;
#endif
