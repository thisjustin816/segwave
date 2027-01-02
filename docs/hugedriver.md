# Songs from hUGETracker

`ports/hugedriver` puts SegWave's scheduler over a song that [hUGEDriver](https://github.com/SuperDisk/hUGEDriver) plays. hUGEDriver stays as it is and still plays every note. The port changes which patterns and instruments it reads next, so nothing starts over:

- A melody is another set of patterns for one channel.
- A layer is one instrument, with a quieter copy for each level.
- A fill is a pattern for the drums that leads into a change.
- A jingle is a short song that plays once. The first song then comes back where it would have been.

## The game's own hUGEDriver

The port needs `hUGEDriver.h` and either `hUGEDriver.lib` or `hUGEDriver.o` for GBDK. To check the driver your game already uses, start in the folder that contains the [SegWave checkout](getting-started.md#2-build-the-examples). Replace `PATH/hUGEDriver.lib` with the path to your library or object file.

```sh
python3 segwave/ports/hugedriver/check_layout.py PATH/hUGEDriver.lib
```

The check prints nothing on success. After you copy the port into your game, run `vendor/segwave/check_layout.py` with Python 3 before linking, as shown below.

If you need hUGEDriver, use [release 6.1.3](https://github.com/SuperDisk/hUGEDriver/releases/tag/v6.1.3), as the example below does. [Which hUGEDriver](#which-hugedriver) has the versions.

## Try it on hUGEDriver's own song

hUGEDriver's example song has one backing with two melodies over it, one after the other. Here they become two melodies that the game chooses from, and the arpeggio becomes a layer. With GBDK and `segwave` from [step 2 of Getting started](getting-started.md#2-build-the-examples), in the same folder:

```sh
mkdir huge
cd huge
git init
python3 ../segwave/tools/segwave_pin.py new vendor/segwave ../segwave v0.2 LICENSE src/segwave.c src/segwave.h src/segwave_version.h ports/hugedriver/segwave_huge.c ports/hugedriver/segwave_huge.h ports/hugedriver/check_layout.py
curl -LO https://github.com/SuperDisk/hUGEDriver/releases/download/v6.1.3/hUGEDriver-6.1.3.zip
echo "587f108681d49104349d8f9ea4db4be5fbeca70b09d66a3037db767b2e1c2c82  hUGEDriver-6.1.3.zip" | sha256sum -c &&
python3 -m zipfile -e hUGEDriver-6.1.3.zip hUGEDriver
curl -LO https://raw.githubusercontent.com/SuperDisk/hUGEDriver/v6.1.3/gbdk_example/src/sample_song.c
```

The settings:

```c
/* segwave_config.h */
#define SEGWAVE_CALL NONBANKED
#define SEGWAVE_MELODY_CHANNEL 2u       /* the channel that changes, from 0: here the wave channel */
```

What can change in the song. This file includes the tracker's export, so that it can use the tables in it, and the export isn't compiled by itself:

```c
/* music.c */
#include "sample_song.c"
#include "segwave_huge.h"

/* The part of the export that plays: 4 patterns from number 10 on. The length is twice the number of patterns. */
static const unsigned char length = 8;
static const hUGESong_t tune = { 2, &length, order1 + 10, order2 + 10, order3 + 10, order4 + 10,
                                 duty_instruments, wave_instruments, noise_instruments, 0, waves };

/* Melody 1 is the same channel's 4 patterns from number 18 on. Melody 0 is the tune's own. */
static const unsigned char *const *const melodies[] = { order3 + 18 };

/* The pulse instruments up to the last one in use, once for each level. Only the third number of the layer's own
 * instrument differs: its envelope, with 0x08 for silence. */
#define LEVEL(envelope) { { 8, 128, 193, 0, 128 }, { 8, 128, 67, 0, 128 }, { 8, 0, envelope, 0, 128 }, \
                          { 28, 128, 145, 0, 128 }, { 8, 64, 177, 0, 128 }, { 29, 128, 145, 0, 128 } }
static const hUGEDutyInstr_t silent[] = LEVEL(0x08), soft[] = LEVEL(0x10), middle[] = LEVEL(0x20), loud[] = LEVEL(0x40);
static const void *const levels[] = { silent, soft, middle, loud };

/* P7 is the drum pattern that ends with a fill. */
const SegwaveSong theme = { &tune, melodies, levels, P7 };
```

The game:

```c
/* main.c */
#include <gb/gb.h>
#include "segwave_huge.h"

extern const SegwaveSong theme;

void main(void) {
    uint8_t pad = 0u, pressed, melody = 0u, level = 0u;
    NR52_REG = 0x80u; NR51_REG = 0xFFu; NR50_REG = 0x77u;
    CRITICAL { segwave_huge_start(&theme); add_VBL(segwave_huge_tick); }
    for (;;) {
        vsync();
        pressed = pad; pad = joypad(); pressed = pad & ~pressed;
        if (pressed & J_A) { melody ^= 1u; segwave_ask(SEGWAVE_MELODY, melody, SEGWAVE_PHRASE); }
        if (pressed & J_UP && level != 3u) { ++level; segwave_ask(SEGWAVE_LAYER, level, SEGWAVE_BEAT); }
        if (pressed & J_DOWN && level) { --level; segwave_ask(SEGWAVE_LAYER, level, SEGWAVE_BEAT); }
    }
}
```

And the build:

```sh
python3 vendor/segwave/check_layout.py hUGEDriver/gbdk/hUGEDriver.lib
"${GBDK_HOME}bin/lcc" -I. -Ivendor/segwave -IhUGEDriver/include -Wl-lhUGEDriver/gbdk/hUGEDriver.lib -o huge.gb main.c music.c vendor/segwave/segwave.c vendor/segwave/segwave_huge.c
```

In `huge.gb`, A changes the melody when the next pattern begins. The fill leads into it when A is pressed before the pattern's last 16 rows begin. UP and DOWN fade the arpeggio. The screen stays empty.

## The same for another game

| With hUGEDriver alone | With SegWave |
| --- | --- |
| `hUGE_init(&song)` | `segwave_huge_start(&theme)` |
| `hUGE_dosound()` | `segwave_huge_tick()` |
| `hUGE_mute_channel()` for a sound effect | The same |

Replace each call, so that none of the left column's first two is left. The start, like `hUGE_init()`, goes in `CRITICAL { }`.

### The melodies

In hUGETracker, write the song, then write it again below with another melody and the same other channels. One export then has both. `order1 + N` to `order4 + N` are the four channels from pattern row N of the order on, as above. Each melody is as many patterns long as the song.

### The layer

The layer has an instrument that nothing else in the song uses. Its notes are in the song all the time, silent at level 0, and a level is heard from the next one. Leave the effects for volume (`A` and `C`) out of the layer's patterns, because they win over the instrument and can be heard at level 0. `SEGWAVE_LEVEL_TABLE` picks the pulse, wave, or noise instruments. For a pulse or noise instrument the number to change is the envelope, and for a wave instrument it is the volume: 0, 0x60, 0x40, and 0x20 from silent to loud.

### The fill

The fill is heard from its current row. So a pattern whose last 16 rows are the fill fits a change at the end of a pattern, and one with a fill in every 16 rows fits any bar. 0 leaves it out. To change which channel it takes, or which parts it leads into, set `SEGWAVE_FILL_CHANNEL` and `SEGWAVE_FILL_PARTS`.

### Beats, bars, and phrases

A beat, a bar, and a phrase are 4, 16, and 64 rows, and a pattern has 64 rows. The song above has a fast tempo of 2 frames a row, so its phrase is over in about two seconds. For other lengths, set `SEGWAVE_BEAT`, `SEGWAVE_BAR`, and `SEGWAVE_PHRASE`, all three together. Each is a power of two less one, as [the guide](guide.md#the-step) explains: 7 for a beat of 8 rows. The port counts rows within a pattern, so a phrase has at most 64.

Further parts are the game's own. `segwave_step()` runs inside the tick, so the game reads `segwave[part].now` after it.

## Jingles

`CRITICAL { segwave_huge_jingle(&song, frames); }` plays a short song. Set `frames` to one more than the ticks that the song takes, because the last frame plays nothing of it. A song of one pattern at 4 frames a row takes 256 ticks, so the number is 257. The first song keeps counting unheard and comes back on the row it would have reached, with the latest melody and level. It starts again only where a row begins, so after the jingle there can be a silence shorter than one row. Every other part is then in force at once too, without waiting for its boundary. Keep a value that must not skip its wait, such as which music plays next, out of the parts.

The first song's place is right if it has one tempo and plays its order from start to end. The port doesn't follow jumps, breaks, or tempo changes in the patterns.

## Sound effects

A sound effect that has muted a channel with `hUGE_mute_channel()` keeps it through every change. An effect that writes its own wave gives the channel back as usual, and the port makes the driver write the song's wave again. An effect that takes the wave channel and is over between two ticks goes unseen, so it has to call `hUGE_reset_wave()`.

## Songs in another bank

The tick reads the song, so the song's bank has to be mapped while it runs. All of a song's tables go in one bank: here `music.c` starts with `#pragma bank 2`, and `-Wm-yt0x19 -Wm-yo4` in the link command makes a cartridge of four banks. In the game, the interrupt maps that bank and puts the other one back:

```c
static void music(void) NONBANKED {
    uint8_t bank = CURRENT_BANK;
    SWITCH_ROM(2u);
    segwave_huge_tick();
    SWITCH_ROM(bank);
}
```

`segwave_huge_start()` reads the song too, and `segwave_huge_jingle()` the jingle, so each needs that bank mapped while it runs. For a jingle called `won` in bank 3:

```c
static void play_won(void) NONBANKED {
    uint8_t bank = CURRENT_BANK;
    SWITCH_ROM(3u);
    CRITICAL { segwave_huge_jingle(&won, 257u); }
    SWITCH_ROM(bank);
}
```

The ticks then need the jingle's bank while `segwave_huge_left` is over 1, and the song's from the tick on which it is 1. In `music()`, the line that maps the song's bank becomes:

```c
    SWITCH_ROM(segwave_huge_left > 1u ? 3u : 2u);
```

## Which hUGEDriver

The port works with hUGEDriver's release 6.1.3 and with its commit `d6863d2`. The tests run with both, and the same song plays the same with each.

The port reaches the driver's own variables at fixed places in its memory, because the driver doesn't export them. Run `check_layout.py` before linking, in every build: it stops with a message when a library keeps its variables elsewhere.

`vendor/hUGEDriver` in this repository is the copy that SegWave's examples and tests are built with. A game doesn't need it.
