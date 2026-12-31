/* The styles that come with SegWave's band, one for each scale in segwave_scales.h, and what they are made of. Copy this
 * file to write others: SEGWAVE_STYLES is then the copy's name.
 *
 * A rhythm has a bit a step, the first step the high one. */
#ifndef SEGWAVE_STYLES_H
#define SEGWAVE_STYLES_H

static const uint16_t segwave_chord_pool[] = {
    0x8008u, 0x0808u, 0x2020u, 0x8280u, 0x0A0Au, 0x2208u, 0x8A00u, 0x0202u, 0x8082u, 0x2080u
};
static const uint16_t segwave_kick_pool[] = { 0x8080u, 0x8082u, 0x8888u, 0x8280u, 0x8820u, 0x8002u };
static const uint16_t segwave_snare_pool[] = { 0x0808u, 0x0080u, 0x0008u };
static const uint16_t segwave_hat_pool[] = {
    0xAAAAu, 0x2222u, 0x8888u, 0xA0A0u, 0xAABAu, 0x2A2Au, 0x9999u, 0x9898u
};
/* The melody's phrases, a bar each: up to four notes, each a step and a number of keys above the bass, so that a phrase
 * moves with the harmony. The last four are cadences, which come home to the bass. */
static const uint8_t segwave_phrase_pool[][SEGWAVE_PHRASE_NOTES * 2u] = {
    { 0u, 2u, 6u, 4u, 12u, 3u, SEGWAVE_END, 0u },
    { 0u, 4u, 4u, 5u, 8u, 4u, SEGWAVE_END, 0u },
    { 2u, 4u, 6u, 2u, 8u, 3u, 12u, 2u },
    { 0u, 5u, 10u, 4u, SEGWAVE_END, 0u, SEGWAVE_END, 0u },
    { 4u, 2u, 8u, 3u, 12u, 4u, 14u, 5u },
    { 0u, 3u, 2u, 4u, 8u, 2u, SEGWAVE_END, 0u },
    { 0u, 2u, 8u, 4u, SEGWAVE_END, 0u, SEGWAVE_END, 0u },
    { 2u, 5u, 4u, 4u, 10u, 2u, 12u, 3u },
    { 0u, 4u, 2u, 2u, 4u, 4u, 12u, 5u },
    { 6u, 3u, 12u, 4u, SEGWAVE_END, 0u, SEGWAVE_END, 0u },
    { 0u, 2u, 4u, 3u, 6u, 4u, 10u, 2u },
    { 0u, 6u, 4u, 5u, 8u, 4u, 14u, 3u },
    { 4u, 4u, 10u, 5u, 12u, 4u, SEGWAVE_END, 0u },
    { 0u, 0u, 2u, 2u, 6u, 4u, 8u, 6u },
    { 8u, 4u, 10u, 3u, 12u, 2u, 14u, 3u },
    { 0u, 4u, 6u, 6u, 8u, 5u, SEGWAVE_END, 0u },
    { 0u, 3u, 4u, 2u, 8u, 0u, SEGWAVE_END, 0u },
    { 0u, 1u, 8u, 0u, SEGWAVE_END, 0u, SEGWAVE_END, 0u },
    { 2u, 2u, 4u, 1u, 6u, 0u, SEGWAVE_END, 0u },
    { 4u, 4u, 6u, 2u, 12u, 0u, SEGWAVE_END, 0u }
};
/* Licks, for a style with no chord. Their second number is a key of the scale and not a distance: a lick stays where it is
 * while the bass moves under it. The last two are cadences. */
static const uint8_t segwave_lick_pool[][SEGWAVE_PHRASE_NOTES * 2u] = {
    { 0u, 6u, 4u, 7u, 6u, 8u, 12u, 7u },
    { 2u, 10u, 6u, 11u, 8u, 10u, SEGWAVE_END, 0u },
    { 0u, 8u, 3u, 9u, 4u, 10u, 12u, 8u },
    { 0u, 12u, 8u, 11u, 11u, 10u, SEGWAVE_END, 0u },
    { 4u, 10u, 7u, 9u, 8u, 8u, 12u, 7u },
    { 0u, 7u, 3u, 8u, 8u, 6u, SEGWAVE_END, 0u },
    { 8u, 11u, 11u, 12u, 12u, 11u, SEGWAVE_END, 0u },
    { 0u, 10u, 12u, 11u, SEGWAVE_END, 0u, SEGWAVE_END, 0u },
    { 0u, 9u, 1u, 10u, 8u, 7u, 11u, 8u },
    { 4u, 8u, 8u, 8u, 11u, 7u, SEGWAVE_END, 0u },
    { 0u, 8u, 4u, 7u, 8u, 6u, SEGWAVE_END, 0u },
    { 0u, 10u, 3u, 8u, 4u, 7u, 8u, 6u }
};
/* A style: the kick and the hat of a bar are each one of four, its snare is always the same, its chord is one of
 * chord_count for four bars, and its melody one of phrase_count, with a cadence every fourth bar. Then the noise of its
 * hat, and 1 if its phrases are licks. */
static const SegwaveStyle segwave_styles[] = {
    /* Pentatonic: laid back */
    { { 0u, 0u, 1u, 0u }, { 0u, 0u, 3u, 4u }, 0u, { 0u, 1u, 2u, 3u, 7u, 8u, 9u, 5u }, 8u, { 0u, 1u, 2u, 5u, 6u, 8u, 10u, 12u }, 8u, { 16u, 17u }, 0x10u, 0u },
    /* Major: four to the bar, bright */
    { { 2u, 2u, 2u, 2u }, { 1u, 1u, 1u, 0u }, 0u, { 4u, 1u, 5u, 6u, 3u, 2u, 7u, 9u }, 8u, { 2u, 4u, 7u, 8u, 13u, 15u, 1u, 11u }, 8u, { 18u, 19u }, 0x00u, 0u },
    /* Minor: half time */
    { { 0u, 5u, 0u, 1u }, { 2u, 2u, 3u, 2u }, 1u, { 0u, 2u, 9u, 8u, 0u, 2u, 9u, 7u }, 8u, { 3u, 6u, 9u, 14u, 0u, 5u, 12u, 1u }, 8u, { 17u, 16u }, 0x21u, 0u },
    /* Dorian: pushed along */
    { { 3u, 4u, 3u, 1u }, { 4u, 0u, 4u, 5u }, 0u, { 6u, 3u, 4u, 5u, 8u, 6u, 1u, 7u }, 8u, { 4u, 7u, 10u, 11u, 13u, 14u, 2u, 15u }, 8u, { 19u, 18u }, 0x11u, 0u },
    /* Blues: a shuffle */
    { { 0u, 3u, 0u, 1u }, { 6u, 7u, 6u, 6u }, 0u, { 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u }, 0u, { 0u, 1u, 2u, 3u, 4u, 5u, 6u, 9u }, 8u, { 10u, 11u }, 0x18u, 1u }
};
#endif
