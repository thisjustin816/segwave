/* Every kind of music in this cartridge has parts of its own, so a value asked of one never reaches another. */
#ifndef SEGWAVE_CONFIG_H
#define SEGWAVE_CONFIG_H
#define SEGWAVE_PARTS 7u
#define SEGWAVE_MELODY 0u       /* the song's melody */
#define SEGWAVE_LAYER 1u        /* how near the harp is */
#define SEGWAVE_STYLE 2u        /* the band's style */
#define SEGWAVE_VOICES 3u       /* how many voices the band has: always all of them */
#define SEGWAVE_DANGER 4u       /* how much of the chase plays */
#define SEGWAVE_PLACE 5u        /* which music plays at all */
#define SEGWAVE_PLAYERS 6u      /* a bit for each player of the band who is there */
#define SEGWAVE_FADES (1u << SEGWAVE_LAYER | 1u << SEGWAVE_DANGER)
#define SEGWAVE_CALL NONBANKED
/* How near each level of the harp is, on a road of 0 to 255 */
#define SEGWAVE_EDGES 190u, 120u, 50u
#define SEGWAVE_MARGIN 10u
/* All of it runs at 14 frames for two steps, and the band swings them. */
#define SEGWAVE_LONG 8u
#define SEGWAVE_SHORT 6u
#define SEGWAVE_ACCENT_NOTES 5u
#define SEGWAVE_ACCENT_FRAMES 5u
#define SEGWAVE_ENDING_NOTES 10u
#define SEGWAVE_ENDING_FRAMES 14u
#endif
