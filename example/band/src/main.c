/* SegWave's band, with no song and no other driver. UP and DOWN bring its voices in and out, a bar at a time, A changes
 * the style at the next phrase, after a drum fill, B at the next bar, and START plays an effect over the music. LEFT and RIGHT are two
 * events with an accent each, and SELECT ends the music with a last phrase, or starts it over. */
#include <gb/gb.h>
#include <gb/cgb.h>
#include <gbdk/console.h>
#include <stdio.h>
#include "segwave_band.h"
#include "segwave_moments.h"

static const char *const styles[] = { "PENTATONIC", "MAJOR     ", "MINOR     ", "DORIAN    ", "BLUES     " };
static const char *const voices[] = { "BASS  ", "DRUMS ", "CHORD ", "MELODY" };
/* Keys of the scale, from its fifth key up */
const uint8_t segwave_accents[][SEGWAVE_ACCENT_NOTES] = { { 0u, 2u, SEGWAVE_REST }, { 0u, 2u, 4u } };
const uint8_t segwave_endings[][SEGWAVE_ENDING_NOTES] = { { 4u, 3u, 2u, SEGWAVE_TIE, 0u, SEGWAVE_TIE, SEGWAVE_TIE, SEGWAVE_REST } };
static volatile uint8_t effect;
uint8_t style, voice;

static void music(void) {
    uint8_t note, busy, was = segwave_ending;
    if (effect && !--effect) segwave_stop2();
    busy = effect ? SEGWAVE_PULSE2 : 0u;
    note = segwave_moment(0u);
    if (segwave_ending != was && segwave_ending != SEGWAVE_ENDING) segwave_silence(busy);   // the ending begins, or is over
    if (note < SEGWAVE_TIE) segwave_strike1(SEGWAVE_KEY(segwave_c4[segwave_scale] + 4u + note), 0x40u, 0x84u);
    if (segwave_accent) busy |= SEGWAVE_PULSE1;
    if (segwave_ending < SEGWAVE_PLAYING) segwave_band_tick(1u, busy);
}

static void beep(void) {
    CRITICAL {
        effect = 24u;
        NR21_REG = 0x80u; NR22_REG = 0xF3u; NR23_REG = 0x00u; NR24_REG = 0x87u;
    }
}

void main(void) {
    uint8_t pad = 0u, pressed, was;
    NR52_REG = 0x80u; NR51_REG = 0xFFu; NR50_REG = 0x77u;
    if (_cpu == CGB_TYPE) set_default_palette();                       // a Color starts with every color white
    printf("SEGWAVE BAND\n\nUP DOWN  VOICES\nA  STYLE AT A PHRASE\nB  STYLE AT A BAR\nSTART  EFFECT\nLEFT RIGHT  EVENTS\nSELECT  END OR START");
    segwave_ask(SEGWAVE_VOICES, voice = 3u, SEGWAVE_BAR);
    CRITICAL { segwave_band_start(0u); add_VBL(music); }
    for (;;) {
        was = pad; pad = joypad(); pressed = pad & ~was;
        if (pressed & J_UP && voice != 3u) segwave_ask(SEGWAVE_VOICES, ++voice, SEGWAVE_BAR);
        if (pressed & J_DOWN && voice) segwave_ask(SEGWAVE_VOICES, --voice, SEGWAVE_BAR);
        if (pressed & (J_A | J_B)) {
            style = style == 4u ? 0u : style + 1u;
            segwave_ask(SEGWAVE_STYLE, style, pressed & J_A ? SEGWAVE_PHRASE : SEGWAVE_BAR);
        }
        if (pressed & J_START) beep();
        if (pressed & J_LEFT) CRITICAL { segwave_events |= 1u; }
        if (pressed & J_RIGHT) CRITICAL { segwave_events |= 2u; }
        if (pressed & J_SELECT) CRITICAL {
            if (segwave_ending != SEGWAVE_ENDED) SEGWAVE_ASK_ENDING(1u, 180u);
            else { SEGWAVE_MOMENTS_CLEAR(); segwave_band_start(effect ? SEGWAVE_PULSE2 : 0u); }
        }
        gotoxy(0u, 11u);
        printf("%s %s\n%s", styles[segwave[SEGWAVE_STYLE].now], segwave_coming & (1u << SEGWAVE_STYLE) ? "FILL" : "    ", voices[segwave[SEGWAVE_VOICES].now]);
        vsync();
    }
}
