#pragma bank 1
#include <gb/gb.h>
#include "music.h"
#include "songs.h"
#include "segwave_band.h"

/* The driver's variables that segwave_huge.c doesn't share; check_layout.py keeps them in place. */
#define HUGE_AT(off) ((volatile uint8_t *)&hUGE_mute_mask)[off]
#define HUGE_ROW HUGE_AT(5)
#define HUGE_PATTERNS ((const uint8_t *volatile *)(&hUGE_mute_mask - 10u))
#define SONG_TEMPO 7u
#define KICK_NOTE 30u

/* What plays now. segwave[SEGWAVE_PLACE] can be ahead of it: a song that comes back after a jingle settles every part. */
volatile uint8_t music_place;
volatile uint8_t music_step, music_frame, music_struck, music_fanfare, music_stopped, music_boing;
static uint8_t effect;                  /* frames left of a boing, on pulse 1 */
static uint8_t fresh;                   /* the next frame is the first of a player */
static uint8_t jingle_frame;
static uint8_t silent;                  /* an ending has taken the music's place */

/* ------------------------------------------------ moments, for the marks. The bells are G4 to A5 in C major. */
static const uint16_t bells[] = { 1714u, 1750u, 1783u, 1798u, 1825u, 1849u, 1860u, 1881u, 1899u };
const uint8_t segwave_accents[][SEGWAVE_ACCENT_NOTES] = { { 1u, 2u, 4u, 6u, 6u } };                      /* asks, and gets no answer */
const uint8_t segwave_endings[][SEGWAVE_ENDING_NOTES] = { { 4u, 3u, 1u, SEGWAVE_TIE, 0u, 1u, SEGWAVE_TIE, 3u, SEGWAVE_TIE, SEGWAVE_TIE } };
static const uint16_t ending_bass[] = { 1155u, 0u, 1297u, 1379u, 0u, 1046u };       /* under its six notes: D, F, G, C */
static uint8_t ending_at;

/* ------------------------------------------------ the chase: played straight on SegWave's driver, no song and no band */
static uint8_t chase_at, chase_frame, chase_bar;
/* C minor, two bars each: C, Ab, Bb, G. The bass sounds an octave lower than its period says. */
static const uint16_t chase_roots[4] = { 1046u, 1417u, 1486u, 1379u };
static const uint16_t chase_high[4] = { 1714u, 1732u, 1767u, 1783u };
static const uint16_t chase_run[4][4] = {
    { 1547u, 1627u, 1714u, 1798u }, { 1547u, 1627u, 1732u, 1798u }, { 1602u, 1673u, 1767u, 1825u }, { 1602u, 1714u, 1783u, 1825u }
};
/* The rhythms of each level of danger */
static const uint16_t chase_bass[4] = { 0x8888u, 0x88AAu, 0xAAAAu, 0xBBBBu };
static const uint16_t chase_kick[4] = { 0x0000u, 0x8080u, 0x8888u, 0x8A8Au };
static const uint16_t chase_snare[4] = { 0x0000u, 0x0000u, 0x0808u, 0x0809u };
static const uint16_t chase_hat[4] = { 0x2222u, 0x2222u, 0x2222u, 0x7777u };
static void chase_start(uint8_t busy) {
    segwave_wave(segwave_saw);
    segwave_silence(busy);
    segwave_settle();
    chase_at = chase_frame = chase_bar = 0u;
}

static void chase_tick(uint8_t busy) {
    uint8_t danger, chord;
    uint16_t bit;
    segwave_drums_tick(busy);
    if (!chase_frame) {
        segwave_step((uint8_t)((chase_bar & 3u) << 4u | chase_at));
        danger = segwave[SEGWAVE_DANGER].now;
        bit = segwave_bits[chase_at];
        chord = chase_bar >> 1u;
        if (chase_bass[danger] & bit) music_struck |= SEGWAVE_WAVE;
        if (danger > 1u && !(busy & SEGWAVE_PULSE1) && (danger == 3u || !(chase_at & 1u))) {
            segwave_strike1(chase_run[chord][(danger == 3u ? chase_at : chase_at >> 1u) & 3u], 0x00u, danger == 3u ? 0x71u : 0x51u);
            music_struck |= SEGWAVE_PULSE1;
        }
        if (danger == 3u && !(busy & SEGWAVE_PULSE2) && (0x9092u & bit)) {
            segwave_strike2(chase_run[chord][chase_at & 8u ? 3u : 2u], 0x40u, 0xA3u);
            music_struck |= SEGWAVE_PULSE2;
        } else if (danger != 3u && !(busy & SEGWAVE_PULSE2) && (0x0010u & bit)) {
            segwave_strike2(chase_high[chord], 0x80u, 0x84u);
            music_struck |= SEGWAVE_PULSE2;
        }
        if (chase_kick[danger] & bit && !(busy & SEGWAVE_WAVE)) segwave_thump(1040u, 0x20u);
        if (!(busy & SEGWAVE_NOISE)) {
            if (chase_kick[danger] & bit) { segwave_noise(0x81u, 0x57u); music_struck |= SEGWAVE_NOISE; }
            else if (chase_snare[danger] & bit) segwave_noise(0x92u, 0x33u);
            else if (chase_hat[danger] & bit) segwave_noise(0x41u, 0x10u);
        }
        /* Between two bass notes the string is damped, so that each one is heard; the calm ones ring longer */
        if (!(chase_bass[danger] & bit) && (danger || (chase_at & 3u) == 3u) && !(busy & SEGWAVE_WAVE) && !segwave_thump_left) { NR32_REG = 0u; segwave_bass_on = 0u; }
    }
    if (chase_bass[segwave[SEGWAVE_DANGER].now] & segwave_bits[chase_at]) segwave_bass(chase_roots[chase_bar >> 1u], 0x40u, busy);
    if (++chase_frame == SONG_TEMPO) {
        chase_frame = 0u;
        if (++chase_at == 16u) { chase_at = 0u; chase_bar = (uint8_t)(chase_bar + 1u) & 7u; }
    }
}

/* ------------------------------------------------ taking turns */
static void begin(uint8_t place, uint8_t busy) NONBANKED;

static void clear(uint8_t place, uint8_t busy) BANKED {
    segwave_silence(busy);
    NR51_REG = 0xFFu; NR50_REG = place == PLAY_BAND ? 0x77u : 0x55u;      /* the band plays more softly by itself */
    SEGWAVE_MOMENTS_CLEAR();
    music_fanfare = silent = music_stopped = 0u;
}
static void band_start_(uint8_t busy) BANKED { segwave_band_start(busy); }
static void chase_start_(uint8_t busy) BANKED { chase_start(busy); }

static void begin(uint8_t place, uint8_t busy) NONBANKED {
    music_place = place;
    clear(place, busy);
    if (place < PLAY_CHASE) {
        uint8_t bank = _current_bank;
        SWITCH_ROM(SONG_BANK);
        segwave_huge_start(place == PLAY_LINE ? &line : place == PLAY_NEAR ? &near_ : &marks);
        SWITCH_ROM(bank);
    } else if (place == PLAY_CHASE) chase_start_(busy);
    else band_start_(busy);
}

/* The band and the chase, and what the picture wants to know of them */
static void own_tick(uint8_t place, uint8_t busy) BANKED {
    if (place == PLAY_CHASE) { chase_tick(busy); return; }
    /* A player who isn't there leaves the channel alone. Who is there changes with the bar, like everything else. */
    {
        static uint8_t was;
        uint8_t players = segwave_frame || segwave_at ? segwave[SEGWAVE_PLAYERS].now : segwave[SEGWAVE_PLAYERS].next;
        uint16_t bit = segwave_bits[segwave_at], bass = segwave_bass_on;
        uint8_t first = !segwave_frame, step = segwave_at;
        if (!(players & BASS)) { if (was & BASS && !(busy & SEGWAVE_WAVE)) NR32_REG = 0u; busy |= SEGWAVE_WAVE; }
        if (!(players & CHORDS)) busy |= SEGWAVE_PULSE1;
        if (!(players & TUNE)) busy |= SEGWAVE_PULSE2;
        if (!(players & DRUMMER)) busy |= SEGWAVE_NOISE;
        was = players;
        segwave_band_tick(1u, busy);
        if (!first) return;
        if (segwave_chord && segwave_chord_rhythm & bit) bit = SEGWAVE_PULSE1; else bit = 0u;
        if (segwave_note && segwave_phrase[(uint8_t)(segwave_note - 1u) * 2u] == step) bit |= SEGWAVE_PULSE2;
        if (bass != segwave_bass_on || !step) bit |= SEGWAVE_WAVE;
        if (segwave_kick_rhythm & segwave_bits[step]) bit |= SEGWAVE_NOISE;
        music_struck |= (uint8_t)bit & (uint8_t)~busy;
    }
}

static void song_tick(void) NONBANKED {
    uint8_t bank = _current_bank, i, row;
    const uint8_t *cell;
    SWITCH_ROM(SONG_BANK);
    if (music_fanfare) { music_fanfare = 0u; segwave_huge_jingle(&fanfare_song, FANFARE_FRAMES); jingle_frame = 0u; }
    row = HUGE_ROW;
    segwave_huge_tick();
    if (segwave_huge_left) { i = jingle_frame; if (++jingle_frame == SONG_TEMPO) jingle_frame = 0u; }
    else { i = music_frame; row = music_step; }
    if (!i) {
        for (i = 0u; i != 4u; ++i) {
            cell = HUGE_PATTERNS[i];
            cell += row; cell += row; cell += row;
            if (i != 3u ? (*cell & 0x7Fu) < 72u : (*cell & 0x7Fu) == KICK_NOTE) music_struck |= 1u << i;
        }
    }
    SWITCH_ROM(bank);
}

static uint8_t moment(uint8_t busy) BANKED {
    uint8_t note;
    if (effect && !--effect) { segwave_stop1(); busy &= (uint8_t)~SEGWAVE_PULSE1; NR10_REG = 0u; }
    if (music_boing) {                  /* a noise over the music: nothing else may have its channel */
        effect = 18u;
        busy |= SEGWAVE_PULSE1;
        NR10_REG = 0x25u; NR11_REG = 0x80u; NR12_REG = 0xF2u; NR13_REG = music_boing; NR14_REG = 0x84u;
        music_boing = 0u;
    }
    note = segwave_moment((uint8_t)(effect != 0u));
    /* An ending can be over before its first note, when noises kept a question waiting for too long. The music stops then too. */
    if (segwave_ending >= SEGWAVE_PLAYING && !silent) { segwave_silence(effect ? SEGWAVE_PULSE1 : 0u); silent = 1u; ending_at = 0u; }
    if (segwave_ending == SEGWAVE_ENDED && !music_stopped) { music_stopped = 1u; segwave_silence(effect ? SEGWAVE_PULSE1 : 0u); }
    if (note < SEGWAVE_TIE) {
        if (segwave_ending == SEGWAVE_PLAYING) {
            if (ending_bass[ending_at]) { segwave_bass(ending_bass[ending_at], 0x20u, 0u); music_struck |= SEGWAVE_WAVE; }
            ++ending_at;
            segwave_strike2(bells[note], 0x80u, 0xA5u); music_struck |= SEGWAVE_PULSE2; }
        else { segwave_strike1(bells[note], 0x40u, 0xC2u); music_struck |= SEGWAVE_PULSE1; }
    }
    if (effect || segwave_accent) busy |= SEGWAVE_PULSE1; else busy &= (uint8_t)~SEGWAVE_PULSE1;
    return busy;
}

void music_start(uint8_t place) NONBANKED {
    NR52_REG = 0x80u;
    hUGE_mute_mask = 0u;
    segwave[SEGWAVE_PLACE].next = place;
    begin(place, 0u);
    fresh = 1u;
}

/* The frames of a step: the band swings, the rest is even. */
static uint8_t frames_of(uint8_t step) NONBANKED {
    return music_place != PLAY_BAND ? SONG_TEMPO : (step & 1u) ? SEGWAVE_SHORT : SEGWAVE_LONG;
}

void music_tick(void) NONBANKED {
    uint8_t place = music_place, next = segwave[SEGWAVE_PLACE].next, step = music_step, frame = music_frame, busy;
    busy = moment(hUGE_mute_mask);
    hUGE_mute_mask = busy;
    if (silent) {
        if (music_stopped != 2u) return;        /* until the picture asks for music again */
        fresh = 1u;
        begin(next, busy);
        place = next;
    }
    if (fresh) fresh = step = frame = 0u;
    else if (++frame == frames_of(step)) { frame = 0u; step = (step + 1u) & SEGWAVE_PHRASE; }
    /* The step about to play is on the boundary that a new music waits for, which starts in its place */
    if (next != place && !frame && !(step & segwave[SEGWAVE_PLACE].when)) { begin(next, busy); place = next; step = 0u; }
    music_step = step; music_frame = frame;
    if (place < PLAY_CHASE) song_tick(); else own_tick(place, busy);
}

uint8_t music_wait(uint8_t boundary, uint8_t least) NONBANKED {
    uint8_t step, frame, frames;
    do { step = music_step; frame = music_frame; } while (step != music_step);
    frames = frames_of(step) - frame;
    ++step;
    while (frames < least || step & boundary) { frames += frames_of(step); ++step; }
    return frames;
}
