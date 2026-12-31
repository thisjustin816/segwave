#include <gbdk/platform.h>
#include "segwave_huge.h"

/* The driver exports two of its variables. The others keep fixed places before and after them: hUGEDriver.asm,
 * "Playback variables" at commit d6863d2. Another version may keep them elsewhere: check_layout.py stops a build with one. */
typedef struct {
    uint8_t order_count;
    const unsigned char *const *orders[4];
    const void *instruments[3];
    const void *routines, *waves;
    const unsigned char *patterns[4];
    uint8_t ticks_per_row, wave, mute, counter, tick, row_break, next_order, row, order;
} Driver;
#define DRIVER ((volatile Driver *)(&hUGE_mute_mask - 29u))

volatile uint16_t segwave_huge_left;
static const SegwaveSong *playing;
static uint8_t tick, row, order;        /* where the song is while a jingle is heard */
static uint8_t tempo, length;           /* the song's own, kept here because the jingle may be in another bank */
static uint8_t muted;                   /* the channels effects had at the last tick */
static uint8_t away;                    /* a jingle, or the wait for the song's next row after it */

#define MELODY (1u << SEGWAVE_MELODY)
#define LAYER (1u << SEGWAVE_LAYER)

static void apply(uint8_t changed) NONBANKED {
    const unsigned char *const *lane;
    uint8_t melody = segwave[SEGWAVE_MELODY].now;
    if (changed & MELODY && playing->melodies) {
        lane = melody ? playing->melodies[melody - 1u] : (const unsigned char *const *)
            (SEGWAVE_MELODY_CHANNEL == 0u ? playing->song->order1 : SEGWAVE_MELODY_CHANNEL == 1u ? playing->song->order2 :
             SEGWAVE_MELODY_CHANNEL == 2u ? playing->song->order3 : playing->song->order4);
        DRIVER->orders[SEGWAVE_MELODY_CHANNEL] = lane;
        DRIVER->patterns[SEGWAVE_MELODY_CHANNEL] = lane[DRIVER->order >> 1];
    }
    if (changed & LAYER && playing->levels) DRIVER->instruments[SEGWAVE_LEVEL_TABLE] = playing->levels[segwave[SEGWAVE_LAYER].now];
}

/* The driver holds the last note until another comes. The new melody may open with a rest, so end the old one's here,
 * unless a sound effect has the channel. Volume 0 with the envelope rising leaves the DAC on, so nothing clicks. */
static void hush(void) NONBANKED {
    if (hUGE_mute_mask & 1u << SEGWAVE_MELODY_CHANNEL) return;
#if SEGWAVE_MELODY_CHANNEL == 0
    NR12_REG = 0x08u; NR14_REG = 0x80u;
#elif SEGWAVE_MELODY_CHANNEL == 1
    NR22_REG = 0x08u; NR24_REG = 0x80u;
#elif SEGWAVE_MELODY_CHANNEL == 2
    NR32_REG = 0u;
#else
    NR42_REG = 0x08u; NR44_REG = 0x80u;
#endif
}

static void init(const hUGESong_t *song) NONBANKED {
    uint8_t mute = hUGE_mute_mask;
    hUGE_init(song);
    hUGE_mute_mask = mute;      /* a sound effect goes on over a new song */
}

void segwave_huge_start(const SegwaveSong *song) NONBANKED {
    playing = song;
    tempo = song->song->tempo;
    length = *song->song->order_cnt;
    segwave_huge_left = away = 0u;
    init(song->song);
    segwave_settle();
    apply(MELODY | LAYER);
}

void segwave_huge_jingle(const hUGESong_t *jingle, uint16_t frames) NONBANKED {
    if (!away) { tick = DRIVER->tick; row = DRIVER->row; order = DRIVER->order; }
    segwave_huge_left = frames;
    away = 1u;
    init(jingle);
}

static void silence(void) NONBANKED {
    uint8_t mute = hUGE_mute_mask;
    if (!(mute & 1u)) { NR12_REG = 0x08u; NR14_REG = 0x80u; }
    if (!(mute & 2u)) { NR22_REG = 0x08u; NR24_REG = 0x80u; }
    if (!(mute & 4u)) NR32_REG = 0u;
    if (!(mute & 8u)) { NR42_REG = 0x08u; NR44_REG = 0x80u; }
}

/* One frame of the song nobody hears. Returns 1 while the jingle plays, 2 while nothing does and 0 once the song is back,
 * which is on its next row after the jingle. */
static uint8_t behind(void) NONBANKED {
    uint8_t i;
    if (segwave_huge_left && !--segwave_huge_left) silence();
    if (segwave_huge_left || tick) {
        if (++tick == tempo) {
            tick = 0u;
            if (++row == 64u) { row = 0u; order += 2u; if (order == length) order = 0u; }
        }
        return segwave_huge_left ? 1u : 2u;
    }
    init(playing->song);
    DRIVER->order = order;
    DRIVER->row = row;
    for (i = 0u; i != 4u; ++i) DRIVER->patterns[i] = DRIVER->orders[i][order >> 1];
    segwave_settle();
    apply(MELODY | LAYER);
    return 0u;
}

void segwave_huge_tick(void) NONBANKED {
    uint8_t changed;
    /* The driver copies a wave only when the instrument's differs from the last one it copied. An effect that had the
     * wave channel may have written its own over it since. */
    if (muted & ~hUGE_mute_mask & 4u) hUGE_reset_wave();
    muted = hUGE_mute_mask;
    if (away) {
        away = behind();
        if (away == 2u) return;
    } else if (!DRIVER->tick) {
#if SEGWAVE_LEAD
        uint8_t fill = segwave_coming & SEGWAVE_FILL_PARTS;
#endif
        changed = segwave_step(DRIVER->row);
        if (changed) {
            if (changed & MELODY && playing->melodies) hush();
            apply(changed);
        }
#if SEGWAVE_LEAD
        if (playing->fill) {
            if (segwave_coming & SEGWAVE_FILL_PARTS) DRIVER->patterns[SEGWAVE_FILL_CHANNEL] = playing->fill;
            else if (fill) DRIVER->patterns[SEGWAVE_FILL_CHANNEL] = DRIVER->orders[SEGWAVE_FILL_CHANNEL][DRIVER->order >> 1];
        }
#endif
    }
    hUGE_dosound();
}
