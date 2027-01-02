# SegWave

SegWave lets a Game Boy game change its music without stopping it. The player walks toward a waterfall, and a harp fades in. Danger comes closer, and the drums fill up at the next bar. The song underneath plays on.

It is for games written in C with [GBDK-2020](https://github.com/gbdk-2020/gbdk-2020) whose music should follow what the player does.

![Three screens of the showcase cartridge, with the words segwave, who, and near drawn as lines of three stripes, and a ball above each](docs/images/showcase.png)

To hear it, open the [showcase cartridge](https://github.com/thisjustin816/segwave/releases/download/v0.2/segwave-showcase.gbc) in a Game Boy emulator and steer the ball with LEFT and RIGHT. Each word changes the music in its own way.

## Why music is hard to change

Switching to another song interrupts the one that plays, often in the middle of a bar. Bringing in layers and cues on the beat takes extra game code: it has to count the steps, hold each change until the bar or phrase ends, and stay off a channel while a sound effect has it. SegWave is that code, ready to add to a game.

## What a game can do with it

| In the game | In the music |
| --- | --- |
| The player enters a new place or meets someone | Another melody over the same backing from the next phrase, after a drum fill when there is time |
| Danger grows | Fuller drums from the next bar |
| The player comes closer to something | Another instrument fades in, a level on each beat |
| Something is found, hit, or said | A few notes over the music |
| The level is won or lost | A last phrase, and then silence |

The game asks at any moment, and SegWave waits for the beat:

```c
segwave_ask(DRUMS, 1, SEGWAVE_BAR);   /* fuller drums from the next bar */
segwave_near(HARP, distance);         /* louder as the player comes closer */
```

The scheduler behind these two calls plays no notes and doesn't depend on a driver. The game's music code calls it at the start of each step and says which step it is. Alone, with two parts of the music that change, the scheduler takes 321 bytes of ROM and 7 bytes of RAM. [Cost](docs/guide.md#cost) has the other pieces.

## Try it

On Linux, with GBDK-2020, Git, GNU Make, and Python 3.9 or newer:

```sh
git clone --branch v0.2 https://github.com/thisjustin816/segwave
make -C segwave/example GBDK_HOME=/opt/gbdk/
```

`GBDK_HOME` is GBDK's folder, with a slash at the end. Open `segwave/example/build/segwave.gb` in an emulator, and hold RIGHT to walk to the harp. Press SELECT for another melody at the next phrase.

Use the library and examples from v0.2. Its README has older instructions. Follow [Getting started on main](https://github.com/thisjustin816/segwave/blob/main/docs/getting-started.md) to build a first game in under 50 lines.

## Choose a starting point

| The game has | Start with |
| --- | --- |
| Songs from hUGETracker | [The hUGEDriver port](docs/hugedriver.md) |
| Its own music player, or another driver | [The scheduler](docs/getting-started.md#3-add-the-scheduler-to-a-game) |
| Notes worked out in code, and nothing to play them | [SegWave's driver](docs/guide.md#driver) |
| No music yet | [The band](docs/guide.md#band), which makes up music as it plays |

[Moments](docs/guide.md#moments) add the short tunes and endings to any of these. There is no version for GB Studio or for games in assembly: see [Compatibility](docs/guide.md#compatibility).

## Documentation

- [Guide](docs/guide.md): each part, sound effects, banks, cost, and troubleshooting
- [Adding SegWave to a game, and updating it](docs/updating.md)
- [Showcase cartridge](showcase/README.md)
- [Recognizing SegWave in a ROM](docs/marker.md)
- [Building and testing SegWave itself](docs/testing.md)
- [Changelog](CHANGELOG.md)

## License

[MIT](LICENSE). A game may use SegWave, free or sold, and keeps the license text with it. [THIRD_PARTY.md](THIRD_PARTY.md) lists what others made, such as hUGEDriver.

SegWave was written with Claude's help.
