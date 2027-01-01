# SegWave

SegWave is a lightweight adaptive music package for Game Boy games written in C with GBDK-2020. Its scheduler works with any music driver. It responds to a game's events and states, makes each change on a beat, bar, or phrase, and brings layers in and out while the music keeps playing.

The package has five parts, and a game takes the ones it needs:

| Part | Files | What it does |
| --- | --- | --- |
| Scheduler | `src/segwave.c`, `src/segwave.h` | Decides when each part of the music changes. Plays nothing itself. |
| Driver | `src/segwave_driver.h` | Plays notes, a held bass, and drums on the four sound channels, shares them with sound effects, and keeps the beat. |
| Moments | `src/segwave_moments.c`, `src/segwave_moments.h` | Plays a few notes for a game's events and a last phrase to end on, and says when it is over. Any code can strike the notes. |
| Band | `src/segwave_band.h` | Makes up music from a scale, for a game with no written songs. |
| hUGEDriver port | `ports/hugedriver` | Runs the scheduler over songs written in hUGETracker. |

It has run only in emulators so far, in the two examples here and in test builds of games. No game has been released with it.

## Scheduler

The music has up to eight parts that can change, such as the melody, the volume of a layer, how busy the drums are, or the key. Each part has a number starting at zero, and the game decides what the numbers mean. The default supports two parts. For the following three-part example, set `#define SEGWAVE_PARTS 3u` and `#define SEGWAVE_FADES 4u` (the bit for `LAYER`) in `segwave_config.h`. Part indices must be less than `SEGWAVE_PARTS`; they are not bounds-checked, and an out-of-range index can overwrite other memory.

```c
enum { MELODY, DRUMS, LAYER };
segwave_ask(MELODY, 2, SEGWAVE_PHRASE);   /* melody 2 from the next phrase */
segwave_ask(DRUMS, 1, SEGWAVE_BAR);       /* fuller drums from the next bar */
segwave_near(LAYER, distance);            /* louder as the number gets smaller */
```

- Every part waits for its own boundary, and several can wait at once. When a part is asked for more than once before then, the last value plays.
- `segwave_coming` tells which parts change when the current bar ends, so that a drum fill can lead into the change. An ask that comes during that bar still changes on time, with no warning. The length of the warning is a setting.
- A part can jump to its new value or move there one level at a time, a level at each boundary, as a layer that fades does.
- `segwave_near()` turns a number from 0 to 255 into a level. The level drops again only once the number is a little past the edge, so a value that wavers there doesn't make the layer flicker.

Whatever plays the music asks what is true at the start of each step, before the step's notes:

```c
uint8_t changed = segwave_step(((bar & 3u) << 4u) | step);
if (changed & (1u << MELODY)) melody = melodies[segwave[MELODY].now];
```

Ask on steps that pass unheard too, as while a screen loads. When the music starts from silence, call `segwave_settle()` first, which puts the latest values in force at once. The functions for the main loop are safe while the music plays from an interrupt, and none of them turns interrupts off.

The number of parts and the length of a beat, bar, and phrase are settings. The game puts its settings in a file named `segwave_config.h`, which may be empty.

## Driver

Include `segwave_driver.h` in the one file that plays the music. It has pulse notes, a bass and a held note that move to a new pitch without a click, a drum body on the wave channel under the noise, and a clock with swing. When a frame comes late, the clock keeps the beat.

Each call takes the channels that a sound effect has at the moment. The driver leaves those alone and picks its held notes up again when they are free. A game with a clock of its own can leave SegWave's out.

## Band

```c
segwave_band_start(0);                       /* once, with the sound on */
segwave_band_tick(1, effect_channels);       /* every frame */
```

The band draws chords, a melody, a bass line, and drums four bars at a time, so the music varies for a long time. The numbers behind it come around again after 816 bars, about 22 minutes, unless the game changes the style, and `SEGWAVE_RANDOM()` can bring in other ones. It has five styles: pentatonic, major, minor, Dorian, and blues. Two of the scheduler's parts steer it, the style and the number of voices, and a snare roll leads into a new style. The same seed plays the same music.

An effect can write its own wave to the wave channel, and the band puts its wave back afterward. The band notices an effect when a tick finds it on the channel. An effect that takes the channel and gives it back between two ticks goes unnoticed, so it has to set `segwave_wave_lost` to 1 after writing its wave.

A game can bring its own styles, scales, and sounds. The numbers of the styles are SegWave's own, so a game with another list keeps a table from one to the other. It can also set `SEGWAVE_BAND_PARTS` and call the functions that the band is made of, for example to let the player play the melody.

## Moments

```c
CRITICAL { segwave_events |= 1u << FOUND_KEY; }      /* an accent, when its channel is free */
CRITICAL { SEGWAVE_ASK_ENDING(WON, 240); }           /* the last phrase, over within 240 frames */

uint8_t note = segwave_moment(effect_channels & SEGWAVE_PULSE1);     /* every frame, by the code that plays */
if (note < SEGWAVE_TIE) segwave_strike1(keys[note], 0x40, 0x82);
```

- When several events wait at once, the one with the highest number is heard and the others are dropped.
- While a sound effect has the accents' channel, an event waits for it, and an accent that was playing goes on afterward.
- An ending waits for the accents before it. The game gives it a limit in frames, so it is over in time even if it never got to play, and `segwave_ending` then reads `SEGWAVE_ENDED`.

The game decides what its events are and writes the notes. Moments, like the scheduler, sound the same with any driver.

The notes of an accent and of an ending have a length each, set in `segwave_config.h`. An ending's has to be 2 frames or more. A game that uses moments without the scheduler defines `SEGWAVE_MOMENTS_ALONE` there, for the marker.

## hUGEDriver port

The port runs over an unmodified [hUGEDriver](https://github.com/SuperDisk/hUGEDriver) at commit `d6863d2`.

1. Add `src/segwave.c` and `ports/hugedriver/segwave_huge.c` to the build.
2. Describe a song with a `SegwaveSong`: the song, the patterns of each melody, the instruments for each level of a layer, and a pattern for the fill. A melody replaces one channel and is as long as the song. A level swaps the pulse instruments, or by a setting the wave or noise ones, and is heard from the next note.
3. Call `segwave_huge_start()` for `hUGE_init()` and `segwave_huge_tick()` for `hUGE_dosound()`.

`segwave_huge_jingle()` plays a short song once. The song under it keeps counting unheard and comes back on the row it would have reached, with the latest melody and level. Every other part is then in force at once too, without waiting for its boundary, so keep a value that must not skip its wait, such as which music plays next, out of the parts. The count is right for a song with one tempo that plays its order from start to end: the count doesn't follow jumps, breaks, or tempo changes in the patterns. A sound effect that has muted a channel keeps it through a change. One that writes its own wave and is over between two ticks has to call `hUGE_reset_wave()`.

The port reaches the driver's own variables at fixed places in its memory, because the driver doesn't export them. `python3 ports/hugedriver/check_layout.py hUGEDriver.lib` stops a build whose driver keeps them elsewhere, so run it before linking, as `example/Makefile` does.

## Cost

| | ROM | RAM |
| --- | ---: | ---: |
| Scheduler, two parts | 321 bytes | 7 bytes |
| Each further part of the scheduler | 0 | 3 bytes |
| Driver, everything in it | 465 bytes | 7 bytes |
| Moments | 282 bytes | 8 bytes |
| Band, with the driver | 2,424 bytes | 30 bytes |
| hUGEDriver port | 731 bytes | 11 bytes |

The band also needs the scheduler. At the original Game Boy's speed it takes 0.30 ms of a 16.7 ms frame on average, and 2.75 ms at most, in the frame that draws the next 16 bars. That is longer than the 1.1 ms in which the screen can be written to, so in a VBlank interrupt it comes after the game's own writes. Moments take 0.04 ms while nothing happens. The band's example, with moments and the notes that it plays for them, takes 0.42 ms on average and 2.96 ms at most. In the hUGEDriver example, the scheduler and the port take 0.09 ms on average and 0.66 ms at most, on top of the driver's own time.

## Adding it to a game

A game keeps a copy of the files it uses, pinned to one commit. `tools/segwave_pin.py` makes the copy and writes `segwave.lock` beside it, with the commit and the SHA-256 of each file:

```sh
python3 ../segwave/tools/segwave_pin.py new vendor/segwave ../segwave COMMIT LICENSE src/segwave.c src/segwave.h src/segwave_version.h
```

`PLACE=PATH` puts a file somewhere else, in the copy's folder or in a folder of its own beside it, such as `../hUGEDriver/lib/hUGEDriver.lib`. Those folders are only for the copy. The tool looks at every place before it writes anything. It refuses a path that leads anywhere else, a link, and a folder that already has files in it.

The tool goes into the copy too, and prints the SHA-256 of itself and the lock together. Put that into the build, which compares it first, runs the tool, and only then compiles:

```make
SEGWAVE_PIN := the SHA-256 that the tool printed

check-segwave:
	@cat vendor/segwave/segwave_pin.py vendor/segwave/segwave.lock | tr -d '\r' | python3 -I -c "import hashlib, sys; sys.exit(hashlib.sha256(sys.stdin.buffer.read()).hexdigest() != '$(SEGWAVE_PIN)' and 'vendor/segwave: the check or its lock is not the one that SEGWAVE_PIN names')"
	@python3 -I vendor/segwave/segwave_pin.py

$(OBJECTS): | check-segwave
.PHONY: check-segwave
```

This needs no network. It stops the build when a file was changed or is missing, and when the copy's folders have a file that isn't in the lock. The game's own `README.md` beside the lock is the one exception. To move to another version, run the tool in the copy with `update ../segwave COMMIT`, put the new SHA-256 into the build, and test the game. An update replaces only the files that the lock names, and only if the copy passes the check before.

A copy or an update that fails puts everything back. An update that is killed halfway leaves the folder `.segwave-update` in the copy, the build stops, and the same update run again finishes it. After a new copy that was killed, delete what it made and start over.

All of this catches drift: an edit in the wrong place, a half-finished update, a lost file, or a lock that no longer fits the build. It doesn't show who made the files, and it can't stop somebody who changes the copy, the lock, and the build together. That takes a review of the change and a comparison with this repository.

Make every change to these files in SegWave itself. The game's own `segwave_config.h`, songs, and styles belong outside the copy. Pin the exact commit, not the version, because several commits have the same version until there is a release.

Put the scheduler in the bank of the code that plays the music, or in the fixed bank by setting `SEGWAVE_CALL` to `NONBANKED`. When the main loop runs in another bank, `SEGWAVE_ASK()` does what `segwave_ask()` does without a call.

### From 0.1 to 0.2

| 0.1 | 0.2 |
| --- | --- |
| `segwave.cue`, `segwave.next`, `segwave.when` | `segwave[0].now`, `segwave[0].next`, `segwave[0].when` |
| `segwave.level`, `segwave.goal` | `segwave[1].now`, `segwave[1].next` |
| `segwave_ask(cue, when)`, `segwave_near(distance)` | `segwave_ask(0, cue, when)`, `segwave_near(1, distance)` |
| `SEGWAVE_CUE`, `SEGWAVE_LEVEL` in what `segwave_step()` returns | `1u << 0`, `1u << 1`, a bit for each part |
| `SEGWAVE_CUE_CHANNEL`, `cues` in a `SegwaveSong` | `SEGWAVE_MELODY_CHANNEL`, `melodies` |

`SEGWAVE_PARTS` is 2 unless `segwave_config.h` sets it, which matches the two that 0.1 had. A song for the hUGEDriver port also has a `fill`, which may be 0. `SEGWAVE_LEAD` set to 0 leaves out the warnings and that field.

Every ROM with SegWave has eight bytes that name it and its version. [docs/marker.md](docs/marker.md) has the format, for tools that look for it.

## Examples

Both build a ROM for the original Game Boy and the Color, and all their music is original.

- `make -C example GBDK_HOME=/opt/gbdk/` uses the hUGEDriver port. A changes the melody at the next bar, SELECT changes it at the next phrase (after a fill when there is enough lead time), left and right walk to a harp that is the layer, B plays a jingle, and START plays a sound effect.
- `make -C example/band GBDK_HOME=/opt/gbdk/` uses the band. Up and down bring its voices in and out, A changes the style at the next phrase, B changes it at the next bar, and START plays a sound effect. Left and right are two events, and SELECT ends the music with a last phrase or starts it again.

[showcase/README.md](showcase/README.md) describes a third ROM: a cartridge to play, where the music follows a bouncing ball.

## Setup for the tests

These steps start in an empty folder on Ubuntu 24.04:

```sh
sudo apt update
sudo apt install git make gcc g++ clang python3 python3-numpy curl xz-utils
curl -LO https://github.com/gbdk-2020/gbdk-2020/releases/download/4.5.0/gbdk-linux64.tar.gz
sudo tar -C /opt -xzf gbdk-linux64.tar.gz
curl -LO https://github.com/gbdev/rgbds/releases/download/v0.7.0/rgbds-0.7.0-linux-x86_64.tar.xz
mkdir rgbds
tar -C rgbds -xJf rgbds-0.7.0-linux-x86_64.tar.xz
git clone https://github.com/thisjustin816/press-any
git -C press-any checkout 9528bea05cb3fcab203c0bbbb4139404d5a60b35
git -C press-any submodule update --init Packages/EmulatorKit/Dependencies/SameBoy
git clone https://github.com/thisjustin816/segwave

export GBDK_HOME=/opt/gbdk/
export RGBASM="$PWD/rgbds/rgbasm"
export PATH="$PWD/rgbds:$PATH"
export SEGWAVE_PRESS_ANY="$PWD/press-any"

cd segwave
make -C example
make -C example/band
```

- `GBDK_HOME` needs the slash at its end.
- `tests/test_example.py` and `tests/test_band.py` play the ROMs of the two examples and read the `.noi` files beside them. They don't build them.
- `tests/test_vendor.py` checks hUGEDriver's files without `RGBASM`, but then stops with an error, because it can't build the library again.
- The first emulator test builds the emulator and SameBoy's boot ROMs, and keeps them in `~/.cache/segwave`. Delete that folder after a change to Press Any, SameBoy, clang, or RGBDS, because the tests don't notice one.

| Tool | Tested versions | Used for |
| --- | --- | --- |
| [GBDK-2020](https://github.com/gbdk-2020/gbdk-2020/releases/tag/4.5.0) | 4.5.0 | Every build. Another version gives other ROMs than the ones in `tests/marker/roms` |
| [RGBDS](https://github.com/gbdev/rgbds/releases/tag/v0.7.0) | 0.7.0 | hUGEDriver's library, which needs this version, and SameBoy's boot ROMs, for which 0.9.0 works too |
| [Press Any](https://github.com/thisjustin816/press-any) with its SameBoy submodule, 1.0.5 | commit `9528bea` | The emulator tests |
| clang | 18.1 | Building the emulator |
| GCC, as `cc` and `g++` | 13.3 | The tests that run SegWave on this computer |
| Python | 3.12 and 3.13 | The tools and tests |
| NumPy | 1.26 and 2.5 | The emulator tests and the showcase's build |
| Git | 2.43 | `tools/segwave_pin.py` |
| GNU Make | 4.3 | Every build |
| ffmpeg | 6.1 | Only the showcase's `tests/film.py` |

The tests have run only on Linux.

## Tests

- `python3 tests/test_core.py` runs the scheduler on this computer: every distance, step, and order of asks.
- `python3 tests/test_moments.py` runs accents and endings on this computer against a model of the rules.
- `python3 tests/test_band.py` runs the band and the driver on this computer, then in SameBoy on both kinds of Game Boy, and compares every write to the sound registers.
- `python3 tests/test_example.py` drives the hUGEDriver example in SameBoy and compares each run with one where nothing was asked.
- `python3 tests/test_layout.py` checks that a hUGEDriver with another memory layout stops the build, also when it takes the place of the right one after a build.
- `python3 tests/test_marker.py` checks the marker in 15 builds and against `tests/marker/samples.json`, and compares the builds with the ROMs in `tests/marker/roms`. Given ROMs or folders, it lists the ROMs that have one.
- `python3 tests/test_pin.py` checks that `segwave_pin.py` and the build lines above refuse every kind of damaged copy, that a refused copy writes nothing, and that an update works.
- `python3 tests/test_vendor.py` checks hUGEDriver's files, and builds its library again with the RGBDS that `RGBASM` names.
- `tests/checks.py` works with any game that has the scheduler in it. A game describes its driver in a few lines, as `tests/huge_checks.py` does.

The first four also break the code on purpose, in 41 ways, and expect each fault to be caught. The third and fourth do so with the argument `faults`.

## License

MIT, in [LICENSE](LICENSE). hUGEDriver, in `vendor`, is not SegWave's: its authors dedicated it to the public domain. [THIRD_PARTY.md](THIRD_PARTY.md) lists everything that others made.

SegWave was written with Claude's help.
