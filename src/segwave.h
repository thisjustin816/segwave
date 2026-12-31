/* SegWave decides when music changes. This part plays nothing itself. A game has a few parts of its music that can
 * change, such as which melody plays, how loud a layer is, or how busy the drums are, and gives each a number from 0.
 *
 * The game says what it wants, from the main loop, as often as it likes:
 *   segwave_ask(part, value, when)   this part takes this value at the next beat, bar or phrase. The latest ask wins.
 *   segwave_near(part, distance)     this part's level follows a number: the smaller it is, the louder.
 * Whatever plays the music asks what is true now:
 *   segwave_step(position)           a step is about to play. The answer has a bit for each part that just changed.
 *   segwave[part].now                its value
 *   segwave_coming                   a bit for each part that changes when this bar ends, so that a fill can lead into it
 *   segwave_settle()                 the music is starting from silence, so nothing has to wait.
 */
#ifndef SEGWAVE_H
#define SEGWAVE_H
#include <stdint.h>
#ifdef __SDCC
#include <gbdk/platform.h>     /* BANKED and NONBANKED */
#endif
/* The game's own settings, one file so that every file is built with the same ones. It may be empty. */
#include "segwave_config.h"

#include "segwave_version.h"

/* How many parts there are, 8 at most. */
#ifndef SEGWAVE_PARTS
#define SEGWAVE_PARTS 2u
#endif
/* A bit for each part that moves one value at a time to the one asked for, as a layer that fades. The others jump. */
#ifndef SEGWAVE_FADES
#define SEGWAVE_FADES 2u
#endif

/* Where a part may change: the bits of the step's position that must be 0. Bars of 16 steps and phrases of four bars,
 * unless the game sets its own; each is a power of two, less one. A position may count anything that comes in such
 * numbers: a song with 12 steps to a bar can count its beats, or its bars. */
#ifndef SEGWAVE_BEAT
#define SEGWAVE_BEAT 3u
#define SEGWAVE_BAR 15u
#define SEGWAVE_PHRASE 63u
#endif
#define SEGWAVE_STEP 0u
/* How long before a change segwave_coming tells of it, in the same count: a power of two, 0 for never. An ask that
 * comes later than that still changes on time, with no warning. */
#ifndef SEGWAVE_LEAD
#define SEGWAVE_LEAD (SEGWAVE_BAR + 1u)
#endif

/* What segwave_near uses: where its parts change, their loudest level (0 is silent), the distance under which each
 * level from 1 up is heard, farthest first, and how far past that edge the distance goes before the level drops. */
#ifndef SEGWAVE_FADE
#define SEGWAVE_FADE SEGWAVE_BEAT
#endif
#ifndef SEGWAVE_LOUDEST
#define SEGWAVE_LOUDEST 3u
#endif
#ifndef SEGWAVE_EDGES
#define SEGWAVE_EDGES 72u, 48u, 24u
#endif
#ifndef SEGWAVE_MARGIN
#define SEGWAVE_MARGIN 8u
#endif
/* How a call reaches the module: BANKED, NONBANKED or nothing. */
#ifndef SEGWAVE_CALL
#define SEGWAVE_CALL
#endif

typedef struct {
    uint8_t now;        /* playing */
    uint8_t next;       /* asked for last; the same as now when nothing waits */
    uint8_t when;       /* the boundary next waits for */
} SegwavePart;
extern volatile SegwavePart segwave[SEGWAVE_PARTS];
#if SEGWAVE_LEAD
extern volatile uint8_t segwave_coming;
#endif
/* Lets a tool see in the finished ROM that a game uses SegWave. */
extern const uint8_t segwave_marker[8];

/* Asks for several parts are heard together if no step can run between them: put them in CRITICAL { } when the music
 * plays from an interrupt. SEGWAVE_ASK does the same with no call, from any bank, and is the smaller where the part is a
 * constant. A game that uses nothing else can define SEGWAVE_NO_ASK, which leaves the function out.
 *
 * The step may run in an interrupt between any two of its lines. SEGWAVE_ANY is met only where every boundary is, so
 * whichever value the step finds there may change there. */
#define SEGWAVE_ANY 0xFFu
#define SEGWAVE_ASK(part, value, boundary) do { \
        segwave[part].when = SEGWAVE_ANY; segwave[part].next = (value); segwave[part].when = (boundary); \
    } while (0)
#ifndef SEGWAVE_NO_ASK
void segwave_ask(uint8_t part, uint8_t value, uint8_t when) SEGWAVE_CALL;
#endif
#ifndef SEGWAVE_NO_NEAR
void segwave_near(uint8_t part, uint8_t distance) SEGWAVE_CALL;
#endif
uint8_t segwave_step(uint8_t position) SEGWAVE_CALL;
void segwave_settle(void) SEGWAVE_CALL;
#endif
