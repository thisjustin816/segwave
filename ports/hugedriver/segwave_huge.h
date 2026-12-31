/* SegWave on hUGEDriver (https://github.com/SuperDisk/hUGEDriver, public domain), unmodified.
 *
 * Call segwave_huge_tick() where the game called hUGE_dosound(), with the song's bank mapped. One of SegWave's parts is
 * the melody: a set of patterns for one channel that takes the place of the song's own. One is a layer's level: a set of
 * instruments. Both are read by the driver at its next row, so a change never retriggers a note and never moves the
 * beat. A song may also have a fill, a pattern that takes over the drums while a change is coming. Further parts are
 * the game's own to act on. */
#ifndef SEGWAVE_HUGE_H
#define SEGWAVE_HUGE_H
#include "hUGEDriver.h"
#include "segwave.h"

/* Which parts they are, the channel a melody replaces, 0 to 3, the instruments a level replaces: 0 for the pulses', 1 for
 * the wave channel's, 2 for the noise channel's; and the channel of the fill and the parts that it leads into. */
#ifndef SEGWAVE_MELODY
#define SEGWAVE_MELODY 0u
#endif
#ifndef SEGWAVE_LAYER
#define SEGWAVE_LAYER 1u
#endif
#ifndef SEGWAVE_MELODY_CHANNEL
#define SEGWAVE_MELODY_CHANNEL 1u
#endif
#ifndef SEGWAVE_LEVEL_TABLE
#define SEGWAVE_LEVEL_TABLE 0u
#endif
#ifndef SEGWAVE_FILL_CHANNEL
#define SEGWAVE_FILL_CHANNEL 3u
#endif
#ifndef SEGWAVE_FILL_PARTS
#define SEGWAVE_FILL_PARTS (1u << SEGWAVE_MELODY)
#endif

typedef struct {
    const hUGESong_t *song;
    /* The channel's order for each melody, as long as the song's. Melody 0 is the song's own, so the first is 1's.
     * 0 for a song without others, where an ask changes nothing that is heard. */
    const unsigned char *const *const *melodies;
    /* The instruments for each level, 0 to SEGWAVE_LOUDEST. Give the layer's own a quieter envelope in each, and 0x08
     * for silence, and leave the rest alike. 0 for a song without a layer. */
    const void *const *levels;
#if SEGWAVE_LEAD
    /* A pattern of 64 rows that is heard from its own current row for as long as a change is coming, or 0. */
    const unsigned char *fill;
#endif
} SegwaveSong;

/* Both start music at once, with interrupts off or from the interrupt itself, and with the song's bank mapped. */
void segwave_huge_start(const SegwaveSong *song) NONBANKED;
/* A song that plays once for a number of frames. The one before it keeps counting unheard and comes back in time, on
 * the row it would have reached. Everything asked for meanwhile is in force when it does. The jingle may be in another
 * bank: map its bank for the tick while segwave_huge_left is over 1, and the song's from the tick it is 1. */
void segwave_huge_jingle(const hUGESong_t *jingle, uint16_t frames) NONBANKED;
/* A sound effect with a wave of its own gives the channel back as it found it, by clearing its bit in hUGE_mute_mask; the
 * song's wave comes with its next note. One that takes the channel and is done with it between two ticks goes unseen, so it
 * has to call hUGE_reset_wave() too. */
void segwave_huge_tick(void) NONBANKED;
/* The frames left of a jingle, 0 for none. */
extern volatile uint16_t segwave_huge_left;
#endif
