# Guide

[Getting started](getting-started.md) has a whole game with the scheduler in it. This page is for what comes after that: what each part does, where its calls go, and what to check.

The scheduler doesn't replace a music driver. The driver plays the notes of a song, and the scheduler decides when a part of that song changes. [The hUGEDriver port](hugedriver.md) joins the two for songs from hUGETracker, and a game with its own player calls the scheduler itself. The driver and the band are for a game that has nothing to play its notes, or no music yet. One fixed song that never changes needs only a music driver, and none of this.

- [Scheduler](#scheduler)
- [Driver](#driver)
- [Band](#band)
- [Moments](#moments)
- [Interrupts and banks](#interrupts-and-banks)
- [Sound effects](#sound-effects)
- [Cost](#cost)
- [Compatibility](#compatibility)
- [Checklist for a game](#checklist-for-a-game)
- [Troubleshooting](#troubleshooting)

## Scheduler

Files: `src/segwave.c`, `src/segwave.h`, `src/segwave_version.h`

The music has up to eight parts that can change, such as the melody, the volume of a layer, how busy the drums are, or the key. Each has a number starting at zero, and the game decides what the numbers mean. `SEGWAVE_PARTS` says how many there are, 2 unless it is set. A part's number has to be less than that. SegWave doesn't check it, and a higher one can overwrite other memory.

```c
/* segwave_config.h */
#define SEGWAVE_PARTS 3u        /* numbers 0, 1, and 2 */
#define SEGWAVE_FADES 4u        /* the bit for LAYER, which moves one level at a time. The others jump */
```

```c
enum { MELODY, DRUMS, LAYER };

segwave_ask(MELODY, 2u, SEGWAVE_PHRASE);    /* melody 2 from the next phrase */
segwave_ask(DRUMS, 1u, SEGWAVE_BAR);        /* fuller drums from the next bar */
segwave_near(LAYER, distance);              /* louder as the number gets smaller */
```

- Each part waits for its own boundary: `SEGWAVE_STEP`, `SEGWAVE_BEAT`, `SEGWAVE_BAR`, or `SEGWAVE_PHRASE`. Several can wait at once. When a part is asked for more than once before then, the last ask counts, with its value and its boundary.
- A part whose bit is in `SEGWAVE_FADES` goes up or down by one at each boundary until it is there. Without the setting, that is part 1.
- `segwave_near(part, distance)` turns a number from 0 to 255 into a level from 0 to 3. The edges are 72, 48, and 24, and the level drops again only 8 past an edge, so a value that wavers there doesn't make the layer flicker. The number can be a distance or anything else, such as the health that is left. `SEGWAVE_LOUDEST`, `SEGWAVE_EDGES`, and `SEGWAVE_MARGIN` change these numbers, and `SEGWAVE_FADE` the boundary, which is the beat.
- `segwave_coming` has a bit for each part that changes when the current bar ends, so that a drum fill can lead into it. It is set as the bar begins. An ask that comes later than that still changes on time, with no warning and so without a fill. `SEGWAVE_LEAD` sets another length in steps, a power of two, or 0 for no warnings.

### The step

Whatever plays the music calls `segwave_step(position)` once at the start of each step, before the step's notes:

```c
uint8_t changed = segwave_step((uint8_t)((bar & 3u) << 4u | step));
if (changed & (1u << MELODY)) melody = melodies[segwave[MELODY].now];
```

The position counts the steps of a phrase from 0. With the usual settings a beat is four steps, a bar 16, and a phrase 64, and each setting is that number less one: 3, 15, and 63. They have to be powers of two less one. A song with 12 steps to a bar can count something else that comes in such numbers, such as its bars, and call `segwave_step()` once for each.

Call it on steps that pass unheard too, as while a screen loads. Otherwise a change that was due there waits for the next boundary. When the music starts from silence, call `segwave_settle()` first. It puts the latest values in force at once.

## Driver

File: `src/segwave_driver.h`, for a game that works out its own notes and wants ready-made ways to play them

Include it in the one `.c` file that plays the music, after `gb/gb.h`. It has pulse notes, a bass and a held note that move to a new pitch without a click, a drum body on the wave channel under the noise, and a clock with swing.

```c
static void music(void) {                                           /* once a frame */
    segwave_drums_tick(busy);
    if (!segwave_frame) {                                           /* a step begins */
        uint8_t changed = segwave_step((uint8_t)((bar & 3u) << 4u | segwave_at));
        if (kicks & segwave_bits[segwave_at]) {                     /* the step's notes, where no effect has the channel */
            if (!(busy & SEGWAVE_WAVE)) segwave_thump(1040u, 0x40u);
            if (!(busy & SEGWAVE_NOISE)) segwave_noise(0x61u, 0x67u);
        }
    }
    segwave_bass(bass, 0x60u, busy);                                /* every frame, with the note that it holds */
    if (segwave_advance() == SEGWAVE_BAR_ENDED) ++bar;
}
```

`busy` says which channels a sound effect has now. `segwave_thump()` and `segwave_noise()` don't take it, and neither do `segwave_strike1()` and `segwave_strike2()` for the pulse channels, so the game looks before it calls them. [Sound effects](#sound-effects) has the whole list.

The clock counts calls and knows nothing of the time between them, so a missed call makes the music late. Call `music()` from an interrupt, or from a main loop once for each frame that has passed. Only the band's tick takes a number of frames and catches up by itself.

An even step lasts 7 frames and an odd one 5, which swings. `SEGWAVE_LONG` and `SEGWAVE_SHORT` change that. The bass and the drum body need a wave in the wave channel first: define `SEGWAVE_USE_WAVE` in `segwave_config.h` and call `segwave_wave(segwave_saw)` once. `SEGWAVE_USE_HOLD` adds the held note on pulse 1. A game with a clock of its own defines `SEGWAVE_NO_CLOCK`.

## Band

Files: `src/segwave_band.h`, `src/segwave_scales.h`, `src/segwave_styles.h`, and those of the scheduler and the driver, for a game with no written songs

```c
/* main.c */
#include <gb/gb.h>
#include "segwave_band.h"

static volatile uint8_t effect;         /* the frames left of a sound effect on pulse 2 */

static void music(void) {
    uint8_t busy = 0u;
    if (effect && !--effect) segwave_stop2();
    if (effect) busy = SEGWAVE_PULSE2;
    segwave_band_tick(1u, busy);
}

void main(void) {
    uint8_t pad = 0u, before;
    NR52_REG = 0x80u; NR51_REG = 0xFFu; NR50_REG = 0x77u;
    CRITICAL { segwave_band_start(0u); add_VBL(music); }
    for (;;) {
        vsync();
        before = pad; pad = joypad();
        segwave_ask(SEGWAVE_VOICES, pad & J_A ? 3u : 1u, SEGWAVE_BAR);      /* all the voices while A is held */
        if (pad & ~before & J_B) CRITICAL {
            effect = 24u;
            NR21_REG = 0x80u; NR22_REG = 0xF3u; NR23_REG = 0x00u; NR24_REG = 0x87u;
        }
    }
}
```

To build it beside the `segwave` folder from [Getting started](getting-started.md#2-build-the-examples):

```sh
mkdir band
cd band
git init
python3 ../segwave/tools/segwave_pin.py new vendor/segwave ../segwave v0.2 LICENSE src/segwave.c src/segwave.h src/segwave_version.h src/segwave_driver.h src/segwave_band.h src/segwave_scales.h src/segwave_styles.h
echo '#define SEGWAVE_CALL NONBANKED' > segwave_config.h
# save the listing above as main.c, and then:
"${GBDK_HOME}bin/lcc" -I. -Ivendor/segwave -o band.gb main.c vendor/segwave/segwave.c
```

It plays a bass and drums. While A is held, the chords join at the next bar and the melody one bar later. B plays a sound effect on the melody's channel, and the melody comes back after it.

The band draws chords, a melody, a bass line, and drums four bars at a time, so the music varies for a long time. The numbers behind it come around again after 816 bars, about 22 minutes, unless the game changes the style, and `SEGWAVE_RANDOM()` can bring in other ones. The same seed plays the same music.

- Two of the scheduler's parts steer it. `SEGWAVE_STYLE`, part 0, is the style: 0 pentatonic, 1 major, 2 minor, 3 Dorian, 4 blues. `SEGWAVE_VOICES`, part 1, is how many voices play: 0 is the bass alone, and then the drums, the chords, and the melody join.
- A snare roll leads into a new style when there is time for it.
- The first number that `segwave_band_tick()` takes is the frames since the last call. From an interrupt it is 1. From a main loop, count the frames, and the band keeps its tempo when one comes late.
- A game can bring its own styles, scales, and sounds. The numbers of the styles are SegWave's own, so a game with another list keeps a table from one to the other. It can also set `SEGWAVE_BAND_PARTS` and call the functions that the band is made of, for example to let the player play the melody.

## Moments

Files: `src/segwave_moments.c` and `src/segwave_moments.h`, with any driver

Moments play a few notes over the music when something happens, and a last phrase that ends it. Like the scheduler, they strike no note themselves. They say which one is due.

```c
enum { FOUND_KEY, FOUND_DOOR };                      /* events, from 0 */
enum { STOP, WON };                                  /* endings, from 1: 0 only stops the music */

CRITICAL { segwave_events |= 1u << FOUND_KEY; }      /* an accent, when its channel is free */
CRITICAL { SEGWAVE_ASK_ENDING(WON, 240u); }          /* the last phrase, over within 240 frames */
```

The main loop does that. `CRITICAL` keeps the music's interrupt out while the two lines write, as [the table below](#interrupts-and-banks) says. The game also has the notes, in two tables, and strikes them in the code that plays the music. Here that is the band, and a sound effect may take pulse 1, which is the accents' channel too:

```c
static const uint16_t keys[] = { 1798u, 1849u, 1881u, 1923u };      /* C5, E5, G5, and C6, which the tables count from 0 */
const uint8_t segwave_accents[][SEGWAVE_ACCENT_NOTES] = { { 0u, 2u, SEGWAVE_REST }, { 1u, 2u, 3u } };
const uint8_t segwave_endings[][SEGWAVE_ENDING_NOTES] = { { 3u, 2u, 1u, SEGWAVE_TIE, 0u, SEGWAVE_TIE, SEGWAVE_REST, SEGWAVE_REST } };

static volatile uint8_t effect;                                     /* the frames left of a sound effect on pulse 1 */

static void music(void) {                                           /* once a frame */
    uint8_t note, was = segwave_ending, busy = 0u;
    if (effect && !--effect) segwave_stop1();
    if (effect) busy = SEGWAVE_PULSE1;
    note = segwave_moment(busy & SEGWAVE_PULSE1);
    if (segwave_ending != was) segwave_silence(busy);               /* the last phrase begins, or is over */
    if (!(busy & SEGWAVE_PULSE1)) {
        if (note < SEGWAVE_TIE) segwave_strike1(keys[note], 0x40u, 0x84u);
        else if (note == SEGWAVE_REST) segwave_stop1();             /* SEGWAVE_TIE is nothing new */
    }
    if (segwave_accent) busy |= SEGWAVE_PULSE1;                     /* the music leaves the accent its channel */
    if (segwave_ending < SEGWAVE_PLAYING) segwave_band_tick(1u, busy);      /* and stops for the last phrase */
}
```

With another player, its tick takes the place of the band's in the last line. [The band's example](../example/band/src/main.c) is a whole game with both tables.

- When several events wait at once, the one with the highest number is heard and the others are dropped.
- While a sound effect has the accents' channel, an event waits for it, and an accent that was playing goes on afterward.
- In the table of accents, `SEGWAVE_REST` ends one early. Nothing silences an accent's last note, so its envelope has to fade, as 0x84 does.
- An ending waits for the accents before it. It doesn't wait for a sound effect, and a note that comes due under one isn't heard.
- The game gives an ending a limit in frames, so it is over in time even if it never got to play. `segwave_ending` then reads `SEGWAVE_ENDED`, and the music stays silent until the game calls `SEGWAVE_MOMENTS_CLEAR()` and starts its player again, both in one `CRITICAL { }`.
- The number of notes and their length are settings. An ending's notes last 2 frames or more.
- A game that uses moments without the scheduler defines `SEGWAVE_MOMENTS_ALONE` in `segwave_config.h`, for [the marker](marker.md).

## Interrupts and banks

| Call | Where |
| --- | --- |
| `segwave_ask()`, `segwave_near()` | The main loop, at any time. They are safe while the music plays from an interrupt, and turn no interrupts off. |
| Several asks that have to be heard together | The main loop, in one `CRITICAL { }`. |
| `segwave_step()` and every tick | The code that plays the music, in the VBlank or timer interrupt or in the main loop, but only in one of them. |
| `segwave_settle()` and every start | Before the interrupt is added, or in `CRITICAL { }`. |
| `segwave_events \|=`, `SEGWAVE_ASK_ENDING()` | The main loop, in `CRITICAL { }`. |

An interrupt can come while any bank is mapped. So code that plays music from an interrupt belongs in the fixed bank, with its tables, or has to map their bank and put the other one back, as [this handler](hugedriver.md#songs-in-another-bank) does. A ROM of 32 KB has no other banks, and none of this applies.

`#define SEGWAVE_CALL NONBANKED` in `segwave_config.h` puts SegWave's functions in the fixed bank, where any bank can call them. To keep the scheduler in the bank of a player that runs in the main loop, leave the setting out and compile `segwave.c` for that bank. The rest of the game then uses the macro `SEGWAVE_ASK()`, which does what `segwave_ask()` does without a call.

`segwave_driver.h` and `segwave_band.h` are all `static`. They and their tables are in the bank of the file that includes them.

## Sound effects

`busy` says which channels a sound effect has now: `SEGWAVE_PULSE1`, `SEGWAVE_PULSE2`, `SEGWAVE_WAVE`, and `SEGWAVE_NOISE`, added together, or 0 for none.

| Call | What it does |
| --- | --- |
| `segwave_band_start()`, `segwave_band_tick()`, `segwave_silence()`, `segwave_drums_tick()`, `segwave_bass()`, `segwave_hold()` | Takes `busy`, and leaves those channels alone |
| `segwave_strike1()`, `segwave_stop1()` | Writes to pulse 1 at once |
| `segwave_strike2()`, `segwave_stop2()` | Writes to pulse 2 at once |
| `segwave_thump()`, `segwave_wave()` | Writes to the wave channel at once |
| `segwave_noise()` | Writes to the noise channel at once |

When the music calls one that writes at once, the game first checks that `busy` doesn't have that channel. The band does that by itself. Held notes start again when a channel is free, and other notes come back with the next one. The scheduler doesn't touch the sound at all.

An effect on a pulse or noise channel ends with its channel silent, as the one above does with `segwave_stop2()`.

An effect can write its own wave to the wave channel, and the band puts its wave back afterward. The band notices an effect when a tick finds it on the channel. An effect that takes the channel and gives it back between two ticks goes unnoticed, so it has to set `segwave_wave_lost` to 1 after writing its wave. With the driver alone, the game calls `segwave_wave()` again itself. With hUGEDriver, see [its page](hugedriver.md#sound-effects).

## Cost

| | ROM | RAM |
| --- | ---: | ---: |
| Scheduler, two parts | 321 bytes | 7 bytes |
| Each further part of the scheduler | 0 | 3 bytes |
| Driver, everything in it | 465 bytes | 7 bytes |
| Moments | 282 bytes | 8 bytes |
| Band, with the driver | 2,424 bytes | 30 bytes |
| hUGEDriver port | 731 bytes | 11 bytes |

The band and the port need the scheduler too. Measured in [Press Any](https://github.com/thisjustin816/press-any)'s emulator at the original Game Boy's speed, where a frame has 16.7 ms:

| | On average | At most |
| --- | ---: | ---: |
| The scheduler and the port in `example`, without hUGEDriver's own time | 0.09 ms | 0.66 ms |
| Band | 0.30 ms | 2.75 ms |
| `example/band`: the band with moments and the notes that it plays for them | 0.42 ms | 2.96 ms |
| Moments while nothing happens | 0.04 ms | |

The band takes longest in the frame that draws the next 16 bars. That is longer than the 1.1 ms in which the screen can be written to, so in a VBlank interrupt it comes after the game's own writes.

## Compatibility

| | Works with |
| --- | --- |
| Language | C. There is no version for GB Studio or for a game in assembly. |
| GBDK-2020 | 4.5.0, which every test uses. The two examples pass their tests with 4.2.0, 4.3.0, and 4.4.0 too. |
| Tools and examples | Linux on x86-64, with Python 3.9 or newer, Git, and GNU Make. |
| Consoles | The original Game Boy and the Game Boy Color. The tests play the examples as both in Press Any's emulator, which uses SameBoy 1.0.5. |
| Music | Up to eight parts that change, each with values from 0 to 255. |
| hUGEDriver | One melody channel and the level of one instrument table, with [a library that fits the port](hugedriver.md#which-hugedriver). The port doesn't change the tempo or the key. |

## Checklist for a game

1. The copy in `vendor/segwave` is from one fixed version, and [the build checks it](updating.md#adding-it).
2. Every file is compiled with the same `segwave_config.h`, which is outside the copy.
3. `SEGWAVE_PARTS` counts every part that the game asks for, and `SEGWAVE_FADES` has a bit for each that fades.
4. In a ROM over 32 KB, `SEGWAVE_CALL` and the bank of every table that the music reads are settled.
5. The sound is on before the music starts: `NR52_REG = 0x80u`, then `NR51_REG` and `NR50_REG`.
6. One place calls the step or the tick, once, and nothing else still calls the old driver's.
7. Every sound effect tells the music which channels it has, and gives them back silent.
8. No value is larger than what the game has for it: a melody, a level, or a style.
9. In the finished game, listen to an ask just after a bar begins and just before it ends, several asks at once, an effect over a change, a change while a screen loads, a pause, and a new start after an ending.
10. `LICENSE` stays in the copy, and its text goes with the game, for example in the credits or the file beside the ROM.

## Troubleshooting

| What happens | Why, and what to do |
| --- | --- |
| `segwave_config.h: No such file or directory` | The game has to have that file, though it may be empty. Its folder has to be in the compiler's `-I` paths. |
| `gbdkbin/lcc: not found` | `GBDK_HOME` needs the slash at its end. |
| `Undefined Global '_segwave_step'` or `'_segwave_settle'` | `segwave.c` isn't in the build. |
| `Undefined Global '_segwave_marker'` | Moments need `segwave.c` in the build. Without the scheduler, define `SEGWAVE_MOMENTS_ALONE` in `segwave_config.h`. |
| `Multiple definition of _segwave_marker` | `SEGWAVE_MOMENTS_ALONE` is defined, but `segwave.c` is in the build too. |
| `this hUGEDriver keeps its variables elsewhere` | The port needs [another hUGEDriver library](hugedriver.md#which-hugedriver). |
| `not SegWave 8baaadd: segwave.c was changed` or `isn't in segwave.lock` | The copy was edited, or the game's own file is in its folder. [Updating](updating.md) explains the check. |
| No sound | The sound is off: see 5 above. Or the emulator is muted. |
| A variable changes by itself, or the ROM crashes, after a part was added | The part's number isn't less than `SEGWAVE_PARTS`. |
| A change never comes | `segwave_step()` isn't called, its position never reaches the boundary, or the main loop asks for the old value again each frame. |
| Changes come at the wrong place in the music | The position has to be 0 where the phrase begins. |
| A change comes without a fill | The ask came after the bar before the change had begun. Ask earlier, or make `SEGWAVE_LEAD` shorter. |
| A value climbs one by one where it should jump, or jumps where it should fade | `SEGWAVE_FADES` has the wrong bits. Without it, part 1 fades. |
| Music cuts a sound effect off | The tick wasn't given the effect's channel, or the game called `segwave_strike1()` or another call that writes at once: see [Sound effects](#sound-effects). |
| The bass sounds wrong after an effect | The effect left its own wave behind: see [Sound effects](#sound-effects). |
| It works as a 32 KB ROM and crashes as a larger one | The music's code or a table isn't mapped when the interrupt comes: see [Interrupts and banks](#interrupts-and-banks). |
