/* SegWave's driver: the four sound channels, shared with the game's sound effects, and a clock, for a game that works
 * out its own notes. Include this in the one .c file that plays the music, after gb/gb.h. Everything in it is static, so
 * it is in that file's bank, and a call never leaves it.
 *
 * `busy` is always the channels that an effect has now: SEGWAVE_PULSE1 | SEGWAVE_NOISE and so on. The driver leaves
 * those alone, and starts its held notes again once they are free.
 *
 * Periods are the pulse channels' (2048 - 131072 / Hz). The wave channel sounds an octave below the same number. */
#ifndef SEGWAVE_DRIVER_H
#define SEGWAVE_DRIVER_H
#include <gb/hardware.h>
#include <stdint.h>
#include "segwave_config.h"
#include "segwave_version.h"

#if !defined(SEGWAVE_H) && !defined(SEGWAVE_MOMENTS_ALONE)
/* Lets a tool see in the finished ROM that a game uses SegWave, where neither segwave.c nor segwave_moments.c does. */
const uint8_t segwave_driver_marker[8] = SEGWAVE_MARKER;
#endif

#ifndef SEGWAVE_PULSE1
#define SEGWAVE_PULSE1 1u
#define SEGWAVE_PULSE2 2u
#define SEGWAVE_WAVE 4u
#define SEGWAVE_NOISE 8u
#endif
/* How many frames a drum's body lasts on the wave channel. */
#ifndef SEGWAVE_THUMP_FRAMES
#define SEGWAVE_THUMP_FRAMES 4u
#endif
/* The volume register that silences a channel and leaves its DAC on: switching a DAC off or on pops. */
#define SEGWAVE_MUTE 0x08u

/* The periods that the bass and the held note are sounding, 0 while one is silent or its channel is taken, and the
 * frames left of a drum's body. */
static uint16_t segwave_bass_on;
static uint8_t segwave_thump_left;
#ifdef SEGWAVE_USE_HOLD
static uint16_t segwave_hold_on;
#endif

/* A note on a pulse channel, which its envelope ends. */
static void segwave_strike1(uint16_t period, uint8_t duty, uint8_t envelope) {
    NR10_REG = 0u; NR11_REG = duty; NR12_REG = envelope;
    NR13_REG = (uint8_t)period; NR14_REG = (uint8_t)(0x80u | (period >> 8u));
}
static void segwave_strike2(uint16_t period, uint8_t duty, uint8_t envelope) {
    NR21_REG = duty; NR22_REG = envelope;
    NR23_REG = (uint8_t)period; NR24_REG = (uint8_t)(0x80u | (period >> 8u));
}

static void segwave_stop1(void) { NR12_REG = SEGWAVE_MUTE; NR14_REG = 0x80u; }
static void segwave_stop2(void) { NR22_REG = SEGWAVE_MUTE; NR24_REG = 0x80u; }

static void segwave_noise(uint8_t envelope, uint8_t clock) {
    NR41_REG = 0u; NR42_REG = envelope; NR43_REG = clock; NR44_REG = 0x80u;
}

/* The body of a drum. Noise alone never sounds like a low drum, so it gets a few frames of a low note on the wave
 * channel, which the bass then has back. */
static void segwave_thump(uint16_t period, uint8_t level) {
    NR32_REG = level;
    NR33_REG = (uint8_t)period; NR34_REG = (uint8_t)(0x80u | (period >> 8u));
    segwave_thump_left = SEGWAVE_THUMP_FRAMES;
    segwave_bass_on = 0u;
}

/* The bass, held on the wave channel; call it every frame. Sounding, it moves to a new note by its period alone: a
 * trigger would start the waveform over, which clicks. */
static void segwave_bass(uint16_t period, uint8_t level, uint8_t busy) {
    if (segwave_thump_left || (busy & SEGWAVE_WAVE)) { segwave_bass_on = 0u; return; }
    if (period == segwave_bass_on) return;
    if (segwave_bass_on) { NR33_REG = (uint8_t)period; NR34_REG = (uint8_t)(period >> 8u); }
    else {
        NR32_REG = level;
        NR33_REG = (uint8_t)period; NR34_REG = (uint8_t)(0x80u | (period >> 8u));
    }
    segwave_bass_on = period;
}

#ifdef SEGWAVE_USE_HOLD
/* The same for a note held on pulse 1, where a period of 0 is a rest. */
static void segwave_hold(uint16_t period, uint8_t duty, uint8_t envelope, uint8_t busy) {
    if (busy & SEGWAVE_PULSE1) { segwave_hold_on = 0u; return; }
    if (period == segwave_hold_on) return;
    if (!period) segwave_stop1();
    else if (segwave_hold_on) { NR13_REG = (uint8_t)period; NR14_REG = (uint8_t)(period >> 8u); }
    else segwave_strike1(period, duty, envelope);
    segwave_hold_on = period;
}
#endif

#ifdef SEGWAVE_USE_WAVE
/* Gives the wave channel its sound: 32 steps of 4 bits. A plain rise is a bass that a handheld's speaker still carries.
 * An effect that writes a wave of its own has to put this one back, except under the band, which does that itself. */
static const uint8_t segwave_saw[16u] = {
    0x00u, 0x11u, 0x22u, 0x33u, 0x44u, 0x55u, 0x66u, 0x77u, 0x88u, 0x99u, 0xAAu, 0xBBu, 0xCCu, 0xDDu, 0xEEu, 0xFFu
};
static void segwave_wave(const uint8_t *wave) {
    uint8_t i;
    NR30_REG = 0u;                  /* wave RAM can be written only while the channel is off */
    for (i = 0u; i != 16u; ++i) AUD3WAVE[i] = wave[i];
    NR30_REG = 0x80u;
}
#endif

/* The held notes have been silenced by something else, or have to start over. */
static void segwave_lost(void) {
#if defined(__SDCC) && (defined(SEGWAVE_H) || defined(SEGWAVE_MOMENTS_ALONE))
    /* No code: the linker stops here if the build doesn't have the file that is to bring the marker. */
    __asm
    .globl _segwave_marker
    __endasm;
#endif
    segwave_bass_on = 0u;
#ifdef SEGWAVE_USE_HOLD
    segwave_hold_on = 0u;
#endif
}

static void segwave_silence(uint8_t busy) {
    if (!(busy & SEGWAVE_PULSE1)) segwave_stop1();
    if (!(busy & SEGWAVE_PULSE2)) segwave_stop2();
    if (!(busy & SEGWAVE_WAVE)) NR32_REG = 0u;
    if (!(busy & SEGWAVE_NOISE)) { NR42_REG = SEGWAVE_MUTE; NR44_REG = 0x80u; }
    segwave_lost();
    segwave_thump_left = 0u;
}

/* Once a frame, before that frame's notes: ends a drum's body. */
static void segwave_drums_tick(uint8_t busy) {
    if (segwave_thump_left && !--segwave_thump_left && !(busy & SEGWAVE_WAVE)) NR32_REG = 0u;
}

#ifndef SEGWAVE_NO_CLOCK
/* The clock: the step that plays, and the frame of it. A game may keep the two under names of its own. */
#ifndef SEGWAVE_STEPS
#define SEGWAVE_STEPS 16u           /* to a bar */
#endif
#ifndef SEGWAVE_LONG
#define SEGWAVE_LONG 7u             /* the frames of an even step and of an odd one: a swing where they differ */
#define SEGWAVE_SHORT 5u
#endif
#ifndef SEGWAVE_LATE
#define SEGWAVE_LATE 3u             /* a longer gap than this between two calls leaves out the steps in it */
#endif
#ifndef SEGWAVE_OWN_COUNTERS
static uint8_t segwave_at, segwave_frame;
#endif
#define SEGWAVE_STEP_ENDED 1u
#define SEGWAVE_BAR_ENDED 2u
static uint8_t segwave_advance(void) {
    if (++segwave_frame != ((segwave_at & 1u) ? SEGWAVE_SHORT : SEGWAVE_LONG)) return 0u;
    segwave_frame = 0u;
    if (++segwave_at != SEGWAVE_STEPS) return SEGWAVE_STEP_ENDED;
    segwave_at = 0u;
    return SEGWAVE_BAR_ENDED;
}
#endif

/* The bit of a step in a rhythm: 16 bits, the first step the high one. */
static const uint16_t segwave_bits[16] = {
    0x8000u, 0x4000u, 0x2000u, 0x1000u, 0x0800u, 0x0400u, 0x0200u, 0x0100u,
    0x0080u, 0x0040u, 0x0020u, 0x0010u, 0x0008u, 0x0004u, 0x0002u, 0x0001u
};
#endif
