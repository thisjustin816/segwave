/* SegWave's band: music for a game with no written songs. It draws chords, a melody, a bass line and drums from a scale,
 * four bars at a time. Left alone, it repeats after 816 bars, about 22 minutes. Include it in the one .c file that plays
 * the music; it is all static, and brings segwave_driver.h with it.
 *
 * There is a style for each scale in segwave_scales.h. A bar has 16 steps, and a note is a key of the scale and not a
 * pitch, so a phrase fits any of them. A game can bring its own styles and scales.
 *
 * segwave_band_tick() is the whole band. A game that needs its own rules, such as a melody the player plays, can set
 * SEGWAVE_BAND_PARTS and call the parts it is made of. */
#ifndef SEGWAVE_BAND_H
#define SEGWAVE_BAND_H
#include "segwave_config.h"
#ifndef SEGWAVE_BAND_PARTS
#define SEGWAVE_USE_WAVE
#include "segwave.h"
#endif
#include "segwave_driver.h"

#if !defined(SEGWAVE_KEY) || !defined(SEGWAVE_BAND_PARTS)
static uint8_t segwave_scale;
#endif
/* Where keys come from: a key's period, and the key of the bass in one of 16 bars. The game may have its own, both of
 * them for the whole band, where segwave_scale is the style that plays. */
#ifndef SEGWAVE_KEY
#include "segwave_scales.h"
#define SEGWAVE_KEY(key) segwave_keys[segwave_scale][key]
#define SEGWAVE_ROOT(bar) (uint8_t)(segwave_c4[segwave_scale] + segwave_bass_lines[segwave_scale][bar])
#endif
/* A random byte. The seed is any number but 0, and the same seed plays the same music. */
#ifndef SEGWAVE_RANDOM
static uint8_t segwave_seed = 0x5Au;
#define SEGWAVE_RANDOM() (segwave_seed = segwave_shuffle(segwave_seed))
#endif
/* The sounds. The chord and the melody fade by themselves, and the bass is at half level. */
#ifndef SEGWAVE_STRIKE
#define SEGWAVE_STRIKE 0x55u
#endif
#ifndef SEGWAVE_CHORD_DUTY
#define SEGWAVE_CHORD_DUTY 0x80u
#define SEGWAVE_MELODY_DUTY 0x40u
#endif
#ifndef SEGWAVE_BASS_LEVEL
#define SEGWAVE_BASS_LEVEL 0x60u
#endif
/* The drums, soft: a thump of 65 Hz under a low noise, a mid hiss and a high tick. */
#ifndef SEGWAVE_KICK_PERIOD
#define SEGWAVE_KICK_PERIOD 1040u
#define SEGWAVE_KICK_LEVEL 0x40u
#define SEGWAVE_KICK 0x61u, 0x67u
#define SEGWAVE_SNARE 0x62u, 0x33u
#define SEGWAVE_HAT 0x41u
#endif

/* A style: what a bar can be made of, as indices into the pools of rhythms and phrases in segwave_styles.h, where they are
 * explained. A game that wants music of its own names a file like that one as SEGWAVE_STYLES. */
#define SEGWAVE_PHRASE_NOTES 4u
#define SEGWAVE_END 0xFFu
typedef struct {
    uint8_t kicks[4u], hats[4u], snare, chords[8u], chord_count, phrases[8u], phrase_count, cadences[2u], hat_noise, licks;
} SegwaveStyle;
#ifndef SEGWAVE_STYLES
#define SEGWAVE_STYLES "segwave_styles.h"
#endif
#include SEGWAVE_STYLES

/* The bar that plays: its style's drums, the periods of its chord (0 for none) and bass, the bass as a key, its rhythms,
 * and its phrase with the note that comes next. */
static const SegwaveStyle *segwave_drums = &segwave_styles[0];
static uint16_t segwave_chord, segwave_bass_note;
static uint16_t segwave_chord_rhythm, segwave_kick_rhythm, segwave_hat_rhythm;
static uint8_t segwave_root;
static const uint8_t *segwave_phrase;           /* 0 for a bar without a melody */
static uint8_t segwave_note, segwave_licks;
static uint8_t segwave_plan[4u];                /* the phrases that four bars play in turn */

/* An 8-bit Galois LFSR: 255 states, never 0. */
static uint8_t segwave_shuffle(uint8_t seed) { return (uint8_t)((seed >> 1u) ^ ((seed & 1u) ? 0xB8u : 0u)); }

/* n modulo count, for counts up to 128. The library's division takes over half a millisecond. */
static uint8_t segwave_wrap(uint8_t n, uint8_t count) {
    uint8_t r = 0u, i = 8u;
    do {
        r = (uint8_t)((r << 1u) | (n >> 7u));
        n = (uint8_t)(n << 1u);
        if (r >= count) r = (uint8_t)(r - count);
    } while (--i);
    return r;
}

/* The phrase of a style's share, from its first note. */
static const uint8_t *segwave_phrase_at(uint8_t at, uint8_t licks) { return licks ? segwave_lick_pool[at] : segwave_phrase_pool[at]; }

/* A bar's harmony: its bass, and the chord's voice, the third above it. */
static void segwave_harmony(uint8_t root, uint8_t licks) {
    segwave_root = root;
    segwave_bass_note = SEGWAVE_KEY(root);
    segwave_chord = licks ? 0u : SEGWAVE_KEY((uint8_t)(root + 2u));
    segwave_licks = licks;
    segwave_note = 0u;
}

/* A bar's phrase. Every 16 bars three phrases and a cadence are drawn, for the four bars of each phrase. */
static void segwave_melody(uint8_t bar, const SegwaveStyle *style) {
    if (!bar) {
        segwave_plan[0] = segwave_wrap(SEGWAVE_RANDOM(), style->phrase_count);
        segwave_plan[1] = segwave_wrap(SEGWAVE_RANDOM(), style->phrase_count);
        segwave_plan[2] = segwave_wrap(SEGWAVE_RANDOM(), style->phrase_count);
        segwave_plan[3] = (uint8_t)(SEGWAVE_RANDOM() & 1u);
    }
    /* The plan was drawn for the style that played then, so it wraps to this one's share. */
    segwave_phrase = segwave_phrase_at((bar & 3u) == 3u ? style->cadences[segwave_plan[3]]
        : style->phrases[segwave_wrap(segwave_plan[bar & 3u], style->phrase_count)], style->licks);
}

/* A bar's rhythms: new drums every bar, and a new one for the chord every four. */
static void segwave_groove(uint8_t bar) {
    if (!(bar & 3u)) {
        uint8_t r = SEGWAVE_RANDOM();
        segwave_chord_rhythm = segwave_drums->chord_count ? segwave_chord_pool[segwave_drums->chords[segwave_wrap(r, segwave_drums->chord_count)]] : 0u;
    }
    segwave_kick_rhythm = segwave_kick_pool[segwave_drums->kicks[SEGWAVE_RANDOM() & 3u]];
    segwave_hat_rhythm = segwave_hat_pool[segwave_drums->hats[SEGWAVE_RANDOM() & 3u]];
}

/* Whether the melody has a note on a step. One that was due in a step nobody played is left out. */
static uint8_t segwave_note_due(uint8_t step) {
    if (!segwave_phrase) return 0u;
    while (segwave_note != SEGWAVE_PHRASE_NOTES && segwave_phrase[segwave_note * 2u] < step) ++segwave_note;
    return (uint8_t)(segwave_note != SEGWAVE_PHRASE_NOTES && segwave_phrase[segwave_note * 2u] == step);
}

/* That note, as a key. */
static uint8_t segwave_note_key(void) {
    uint8_t key = segwave_phrase[segwave_note * 2u + 1u];
    return segwave_licks ? key : (uint8_t)(segwave_root + key);
}

/* A step's drum: the first of kick, snare and hat that it has. */
static void segwave_drum_step(uint16_t bit, uint8_t busy, uint8_t snare) {
    uint8_t kick = (segwave_kick_rhythm & bit) != 0u;
    if (kick && !(busy & SEGWAVE_WAVE)) segwave_thump(SEGWAVE_KICK_PERIOD, SEGWAVE_KICK_LEVEL);
    if (busy & SEGWAVE_NOISE) return;
    if (kick) segwave_noise(SEGWAVE_KICK);
    else if (snare && (segwave_snare_pool[segwave_drums->snare] & bit)) segwave_noise(SEGWAVE_SNARE);
    else if (segwave_hat_rhythm & bit) segwave_noise(SEGWAVE_HAT, segwave_drums->hat_noise);
}

#ifndef SEGWAVE_BAND_PARTS
/* The band as it comes. Two of SegWave's parts steer it: the style, and how many of the voices play. */
#ifndef SEGWAVE_STYLE
#define SEGWAVE_STYLE 0u
#define SEGWAVE_VOICES 1u       /* 0 is the bass alone; then the drums, the chord and the melody join */
#endif
static uint8_t segwave_bar;     /* 0 to 15 */
/* The wave channel has another wave, which the band replaces once the channel is free. It sees that for itself when a
 * tick finds an effect on the channel. A game has to set this to 1 when it writes a wave that no tick can have seen: an
 * effect that takes the channel and gives it back between two ticks, or a wave written with the channel never taken. */
volatile uint8_t segwave_wave_lost;

static void segwave_band_step(uint8_t busy) {
    uint16_t bit = segwave_bits[segwave_at];
    uint8_t voices = segwave[SEGWAVE_VOICES].now;
    if (voices > 1u && segwave_chord && (segwave_chord_rhythm & bit) && !(busy & SEGWAVE_PULSE1))
        segwave_strike1(segwave_chord, SEGWAVE_CHORD_DUTY, SEGWAVE_STRIKE);
    if (segwave_note_due(segwave_at)) {
        if (voices > 2u && !(busy & SEGWAVE_PULSE2)) segwave_strike2(SEGWAVE_KEY(segwave_note_key()), SEGWAVE_MELODY_DUTY, SEGWAVE_STRIKE);
        ++segwave_note;
    }
    if (!voices) return;
#if SEGWAVE_LEAD
    /* The last half of a bar before a new style: a snare roll that grows. */
    if (segwave_coming & (1u << SEGWAVE_STYLE) && segwave_at & 8u) {
        if (!(busy & SEGWAVE_NOISE)) segwave_noise((uint8_t)(((segwave_at & 7u) + 1u) << 4u | 1u), 0x33u);
        return;
    }
#endif
    segwave_drum_step(bit, busy, 1u);
}

/* A step begins. A new style is heard from the next bar's start, and opens with the first bar of its bass line. */
static void segwave_band_begin(void) {
    segwave_step((uint8_t)((segwave_bar & 3u) << 4u | segwave_at));
    if (segwave_at) return;
    if (segwave_scale != segwave[SEGWAVE_STYLE].now) {
        segwave_scale = segwave[SEGWAVE_STYLE].now;
        segwave_bar = 0u;
    }
    segwave_drums = &segwave_styles[segwave_scale];
    segwave_harmony(SEGWAVE_ROOT(segwave_bar), segwave_drums->licks);
    segwave_melody(segwave_bar, segwave_drums);
    segwave_groove(segwave_bar);
}

/* Starts the band from its first bar, with the values asked for last. The sound has to be on. */
static void segwave_band_start(uint8_t busy) {
    segwave_wave_lost = 1u;
    segwave_silence(busy);
    segwave_settle();
    segwave_at = segwave_frame = segwave_bar = 0u;
}

/* Call it from the main loop or an interrupt, with the frames since the last call. A call that comes late keeps the beat:
 * a step it passed is played at once if it is less than SEGWAVE_LATE frames old, and left out if it is older. */
static void segwave_band_tick(uint8_t frames, uint8_t busy) {
    uint8_t late = frames <= SEGWAVE_LATE;
    if (busy & SEGWAVE_WAVE) segwave_wave_lost = 1u;
    else if (segwave_wave_lost) {
        segwave_wave_lost = 0u;
        segwave_wave(segwave_saw);
        segwave_bass_on = segwave_thump_left = 0u;
    }
    while (frames) {
        --frames;
        segwave_drums_tick(busy);
        if (!segwave_frame) {
            segwave_band_begin();
            if (late || !frames) segwave_band_step(busy);
        }
        if (segwave_advance() == SEGWAVE_BAR_ENDED) segwave_bar = (uint8_t)((segwave_bar + 1u) & 15u);
    }
    segwave_bass(segwave_bass_note, SEGWAVE_BASS_LEVEL, busy);
}
#endif
#endif
