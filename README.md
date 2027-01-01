# SegWave

SegWave changes a Game Boy game's music while it plays. Starting another song when something happens cuts off the one that plays, often in the middle of a bar. With SegWave the song goes on, and a melody, a layer, the drums, or the whole style changes at the next beat, bar, or phrase.

It is for games written in C with [GBDK-2020](https://github.com/gbdk-2020/gbdk-2020). Its core works with any music player that can call it once a step. With two parts it takes 321 bytes of ROM and 7 bytes of RAM, and each further part takes 3 more bytes of RAM.

![Three screens of the showcase cartridge, with the words segwave, who, and near drawn as lines of three stripes, and a ball above each](docs/images/showcase.png)

Hear it: the [showcase cartridge](https://github.com/thisjustin816/segwave/releases/download/v0.2/segwave-showcase.gbc) runs in a Game Boy emulator, and its music answers a bouncing ball.

## What a game can do with it

| In the game | In the music |
| --- | --- |
| A new place, character, or turn of events | Another melody over the same backing from the next phrase, with a drum fill before it when there is time |
| Danger grows | Fuller drums from the next bar |
| The player comes closer to something | A layer gets louder, a level on each beat |
| Something is found, hit, or said | A few notes over the music |
| The level is won or lost | A last phrase, and then silence |

The music has up to eight parts that can change. Each part has a number starting at zero, and the game decides what the numbers mean. The default supports two parts. For the following three-part example, set `#define SEGWAVE_PARTS 3u` and `#define SEGWAVE_FADES 4u` (the bit for `LAYER`) in `segwave_config.h`. Part indices must be less than `SEGWAVE_PARTS`; they are not bounds-checked, and an out-of-range index can overwrite other memory.

```c
enum { MELODY, DRUMS, LAYER };
segwave_ask(MELODY, 2, SEGWAVE_PHRASE);   /* melody 2 from the next phrase */
segwave_ask(DRUMS, 1, SEGWAVE_BAR);       /* fuller drums from the next bar */
segwave_near(LAYER, distance);            /* louder as the number gets smaller */
```

The game says what it wants as often as it likes. SegWave waits for the right moment and tells the code that plays the music. [Getting started](docs/getting-started.md#3-add-the-scheduler-to-a-game) has a whole game around such calls.

The short tunes and the ending come from a part of their own, [Moments](docs/guide.md#moments). Its calls go in `CRITICAL { }`, which [keeps the music's interrupt out](docs/guide.md#interrupts-and-banks) while they write:

```c
enum { FOUND_KEY, FOUND_DOOR };           /* events, from 0 */
enum { STOP, WON };                       /* endings, from 1: 0 only stops the music */
CRITICAL { segwave_events |= 1u << FOUND_KEY; }
CRITICAL { SEGWAVE_ASK_ENDING(WON, 240u); }   /* over within 240 frames */
```

## With a music driver

SegWave's scheduler doesn't replace a music driver such as [hUGEDriver](https://github.com/SuperDisk/hUGEDriver). The driver plays the notes of a song. The scheduler decides when a part of that song changes. The port for hUGEDriver joins the two for songs written in hUGETracker, and a game with its own player calls the scheduler itself. A game that has no music yet can use SegWave's own driver and band.

## Which part to use

| The game has | Use | Start with |
| --- | --- | --- |
| Songs from hUGETracker | Scheduler and hUGEDriver port | [Songs from hUGETracker](docs/hugedriver.md) |
| A music player of its own | Scheduler | [Getting started](docs/getting-started.md#3-add-the-scheduler-to-a-game) |
| Notes that the code works out, and nothing to play them | Scheduler and driver | [Driver](docs/guide.md#driver) |
| No music | Band, which makes up music from a scale, with the scheduler and the driver | [Band](docs/guide.md#band) |
| Any of these, and events or endings | Moments too | [Moments](docs/guide.md#moments) |

One fixed song that never changes needs only a music driver, and none of this.

[Getting started](docs/getting-started.md) goes from hearing it to a first small game in three steps. It needs GBDK-2020, Git, Python 3.9 or newer, and GNU Make.

## Adding it to a game

A game keeps a copy of the files it uses, pinned to one version. `tools/segwave_pin.py` makes the copy and writes `segwave.lock` beside it, with the commit and the SHA-256 of each file. In the game's Git repository, with a clone of SegWave beside it:

```sh
python3 ../segwave/tools/segwave_pin.py new vendor/segwave ../segwave v0.2 LICENSE src/segwave.c src/segwave.h src/segwave_version.h
```

That is the scheduler alone. The pages for [hUGEDriver](docs/hugedriver.md) and [the band](docs/guide.md#band) have the same command with their files.

The tool also prints a line for the game's Makefile. With the lines below, every build checks the copy first, offline, and stops if a file was changed, added, or lost:

```make
SEGWAVE_PIN := the SHA-256 that the tool printed

check-segwave:
	@cat vendor/segwave/segwave_pin.py vendor/segwave/segwave.lock | tr -d '\r' | python3 -I -c "import hashlib, sys; sys.exit(hashlib.sha256(sys.stdin.buffer.read()).hexdigest() != '$(SEGWAVE_PIN)' and 'vendor/segwave: the check or its lock is not the one that SEGWAVE_PIN names')"
	@python3 -I vendor/segwave/segwave_pin.py

$(OBJECTS): | check-segwave
.PHONY: check-segwave
```

`$(OBJECTS)` is the game's own list of object files. [Updating](docs/updating.md) explains the check, how to move to another version, and the changes from 0.1 to 0.2.

## Limits

- It has been tested only in emulators, and never on a console. No game has been released with it.
- It is for C and GBDK-2020. The tests use version 4.5.0, and the two examples pass their tests with 4.2.0, 4.3.0, and 4.4.0 too. There is no version for GB Studio or for a game in assembly.
- The music can have up to eight parts that change, each with values from 0 to 255.
- The hUGEDriver port changes the melody of one channel and the level of one instrument table, and depends on [the driver's version](docs/hugedriver.md#which-hugedriver). It doesn't change the tempo or the key.
- The band can take 2.75 ms in one frame. [Cost](docs/guide.md#cost) has the size and time of each part.
- The tools and tests have run only on Linux, on x86-64.

## More

- [Guide](docs/guide.md): each part, interrupts and banks, sound effects, cost, a checklist, and troubleshooting
- [Showcase cartridge](showcase/README.md): its controls, what each word shows, and its source
- [The marker](docs/marker.md): eight bytes in every ROM with SegWave, for tools that look for it
- [Building and testing SegWave itself](docs/testing.md)

## License

MIT, in [LICENSE](LICENSE). A game may use it, free or sold, and keeps the license text with it. hUGEDriver, in `vendor`, is not SegWave's: its authors dedicated it to the public domain. [THIRD_PARTY.md](THIRD_PARTY.md) lists everything that others made. All the music here is original.

SegWave was written with Claude's help.
