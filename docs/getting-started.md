# Getting started

Three steps, each of which ends with something to hear. The first needs only an emulator. The other two need [GBDK-2020](https://github.com/gbdk-2020/gbdk-2020/releases), Git, Python 3.9 or newer, and, for the examples, GNU Make.

## 1. Hear it

Download [segwave-showcase.gbc](https://github.com/thisjustin816/segwave/releases/download/v0.2/segwave-showcase.gbc) and open it in a Game Boy emulator. LEFT and RIGHT steer the ball, and the edge of the screen leads to the next word.

- In `who`, each letter has its own melody. Land on another letter: the melody changes at the next two-bar line, and the rest of the song plays on. A drum fill leads into it when the ball lands early enough, before the last bar begins.
- In `near`, a harp joins in as the ball comes closer to the middle of the word.

[The showcase's page](../showcase/README.md) describes the other words.

## 2. Build the examples

On 64-bit Linux for Intel and AMD processors (x86-64), with `curl`, `tar`, Git, GNU Make, and Python 3.9 or newer, in an empty folder:

```sh
curl -LO https://github.com/gbdk-2020/gbdk-2020/releases/download/4.5.0/gbdk-linux64.tar.gz
tar -xzf gbdk-linux64.tar.gz
export GBDK_HOME="$PWD/gbdk/"
git clone --branch v0.2 https://github.com/thisjustin816/segwave
make -C segwave/example
make -C segwave/example/band
```

`GBDK_HOME` needs the slash at its end. With GBDK already installed, leave out the first two lines and set `GBDK_HOME` to its folder. Git says that the clone has a detached HEAD, which is right for a fixed version.

The code in that clone is the release's, and so is its README, which is older than these pages and has a sample that overwrites memory with the default settings. Read [the current pages](https://github.com/thisjustin816/segwave#readme) instead.

The two ROMs are `segwave/example/build/segwave.gb` and `segwave/example/band/build/band.gb`. Each lists its buttons on the screen.

| In `segwave.gb` | |
| --- | --- |
| LEFT, RIGHT | Walk to the harp (`#`), which gets louder. |
| A | Another melody from the next bar. |
| SELECT | Another melody from the next four-bar phrase. A drum fill leads into it when SELECT is pressed before the phrase's last bar begins. |
| B | A jingle. The song comes back where it would have been. |
| START | A sound effect over the music. |

| In `band.gb` | |
| --- | --- |
| UP, DOWN | Bring the voices in and out at the next bar. |
| A, B | Another style, at the next phrase or at the next bar. |
| LEFT, RIGHT | Two events, with a few notes each. |
| SELECT | End the music with a last phrase, or start it again. |
| START | A sound effect over the music. |

## 3. Add the scheduler to a game

This is a whole game with its own music player, kept as small as possible. SegWave only decides when the tune and the accompaniment change. In the folder from step 2:

```sh
mkdir mygame
cd mygame
git init
python3 ../segwave/tools/segwave_pin.py new vendor/segwave ../segwave v0.2 LICENSE src/segwave.c src/segwave.h src/segwave_version.h
```

That copies SegWave into the game and writes down which version it is. The printed `SEGWAVE_PIN` is for [the build's own check](../README.md#adding-it-to-a-game), which can wait.

Save the game's settings for SegWave as `segwave_config.h`:

```c
/* segwave_config.h */
#define SEGWAVE_PARTS 2u            /* TUNE and CHORD in main.c */
#define SEGWAVE_FADES 2u            /* a bit for each part that fades: here CHORD, 1u << 1 */
#define SEGWAVE_CALL NONBANKED      /* SegWave stays in the fixed bank */
```

And the game as `main.c`:

```c
/* main.c */
#include <gb/gb.h>
#include "segwave.h"

#define TUNE 0u         /* which of the two tunes plays */
#define CHORD 1u        /* how loud the accompaniment is, 0 to 3 */
#define SPEED 8u        /* frames in a step */

/* Two tunes of 16 steps: pulse periods, 2048 - 131072 / Hz, and 0 for no new note. */
static const uint16_t tunes[2][16] = {
    { 1798u, 0u, 1849u, 0u, 1881u, 0u, 1849u, 0u, 1899u, 0u, 1881u, 0u, 1849u, 0u, 1825u, 0u },     /* C5 E5 G5 E5 A5 G5 E5 D5 */
    { 1923u, 1899u, 1881u, 0u, 1849u, 0u, 1881u, 0u, 1899u, 1881u, 1849u, 0u, 1825u, 0u, 1798u, 0u } /* C6 A5 G5 E5 G5 A5 G5 E5 D5 C5 */
};
static const uint16_t chord[4] = { 1547u, 1650u, 1714u, 1650u };        /* C4 E4 G4 E4 */
static const uint8_t volume[4] = { 0x08u, 0x21u, 0x51u, 0x81u };        /* an envelope for each level of CHORD, silent first */

/* The game's own player, once a frame. */
static void music(void) {
    static uint8_t step, frame;         /* step counts four bars of 16, 0 to 63 */
    uint16_t period;
    if (frame) { if (++frame == SPEED) frame = 0u; return; }
    frame = 1u;
    segwave_step(step);                 /* before the step's notes */
    period = tunes[segwave[TUNE].now][step & 15u];
    if (period) { NR21_REG = 0x80u; NR22_REG = 0xA3u; NR23_REG = (uint8_t)period; NR24_REG = (uint8_t)(0x80u | (period >> 8u)); }
    if (!(step & 1u)) {
        period = chord[(step >> 1u) & 3u];
        NR10_REG = 0u; NR11_REG = 0x40u; NR12_REG = volume[segwave[CHORD].now];
        NR13_REG = (uint8_t)period; NR14_REG = (uint8_t)(0x80u | (period >> 8u));
    }
    step = (step + 1u) & 63u;
}

void main(void) {
    uint8_t held;
    NR52_REG = 0x80u; NR51_REG = 0xFFu; NR50_REG = 0x77u;       /* sound on, before any note */
    CRITICAL { add_VBL(music); }
    for (;;) {
        vsync();
        held = joypad();
        segwave_ask(TUNE, held & J_A ? 1u : 0u, SEGWAVE_BAR);
        segwave_ask(CHORD, held & J_UP ? 3u : 0u, SEGWAVE_BEAT);
    }
}
```

Build it:

```sh
"${GBDK_HOME}bin/lcc" -I. -Ivendor/segwave -o mygame.gb main.c vendor/segwave/segwave.c
```

Open `mygame.gb`. The screen stays empty. A tune plays alone. Hold UP: the accompaniment fades in, a level on each beat, and fades out again after the button is let go. Hold A: the other tune takes over when the next bar begins, and never in the middle of one.

Every game with SegWave has the same four pieces:

1. `segwave_config.h` says how many parts the music has. They are numbered from zero, so the last number is one less than `SEGWAVE_PARTS`. A higher one overwrites other memory, and nothing warns about it.
2. The main loop says what it wants with `segwave_ask()`, as often as it likes. Asking again for the same value at the same boundary changes nothing. Another value or another boundary replaces the one that waits.
3. The player calls `segwave_step()` once at the start of each step, before the step's notes, with the step's number in the phrase. That number is how SegWave knows where the beats, bars, and phrases are.
4. The player reads `segwave[part].now`, or looks at the bits that `segwave_step()` returns to see which parts just changed.

## Next

- A game with songs from hUGETracker: [hUGEDriver](hugedriver.md)
- A game without any music yet, effects, interrupts, banks, events, and endings: [the guide](guide.md)
- Something doesn't work: [troubleshooting](guide.md#troubleshooting)
