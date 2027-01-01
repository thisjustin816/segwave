# Showcase cartridge

A cartridge for the original Game Boy and the Game Boy Color that plays with everything SegWave does. One line of three stripes runs through it and draws a word for each kind of change in the music. The stripes are the two pulse channels and the wave channel, and they light up when their channel strikes a note. The kick drum shakes the word.

The player is the ball. It hops on the beat whatever happens, so whatever it lands on is answered in time.

| Button | |
| --- | --- |
| LEFT, RIGHT | Steer the ball. Over the edge of the screen lies the next word, and the last one leads back to the first. |
| A or START | The next hop is a high one. |
| B | A noise over the music. |
| UP, DOWN | Change the style of the band. |

After 40 seconds without a button the cartridge plays itself, with the same moves a player has.

| Word | What the ball does there | Part of SegWave | Music |
| --- | --- | --- | --- |
| segwave | It hops along the name. | hUGEDriver port | A song from `music/make_songs.py` |
| who | The letter it lands on sings its own melody from the next two-bar line. A drum fill leads into it when there is a bar's warning. | Scheduler: a value at a boundary, and the warning before it | The same song |
| near | The closer it comes to the middle, the more the word grows and the more of a harp joins in. | Scheduler: `segwave_near()`, a level a beat | A slower song |
| run | A ring chases it. The word leans and the bass, drums, and arpeggio fill up as the ring closes in. A high hop goes over it. | Scheduler and the driver alone, with no song | The chase in `src/music.c` |
| ? ! . | It is the dot. Under the first mark it asks a question, and under the second it sets off a fanfare. Where it stops after them, it is a full stop and the music ends, until it moves again. | Moments, and the port's jingle | A march |
| band | Each letter is a player: bass, chords, melody, drums. A landing calls one in, and a landing from a high hop sends one out. | Band, with its styles, and the busy mask of its channels | Made up as it plays |
| on | The cartridge plays itself, one word after the other. | All of it | The first song, with its melodies in turn |

The music changes over on a half bar when the line reaches the next word. The songs, the chase, and the band take turns on the same four channels in one ROM.

## Build

`make GBDK_HOME=/opt/gbdk/` with GBDK-2020 4.5 and Python 3 with NumPy writes `build/segwave-showcase.gbc`. `art/build.py` draws the line and cuts it into tiles, and `music/make_songs.py` writes the songs. Only `art/mockup.py`, which draws a sheet of all the words, needs Pillow too.

## Tests

`python3 tests/all.py build/segwave-showcase.gbc` runs all of them on both consoles in Press Any's emulator, as the tests in `../tests` do. It also runs each one with a fault planted in it, which has to be found. Run alone, each takes the ROM first and `dmg` for the original Game Boy. The setup is on [the page about testing](../docs/testing.md#setup-for-the-tests).

A check that passed on the same ROM isn't run again. After a change to Press Any, SameBoy, clang, or RGBDS, empty `~/.cache/segwave` and run `python3 tests/all.py build/segwave-showcase.gbc again` in this folder, which runs the 82 checks and the 13 planted faults again.

- `python3 tests/look.py ROM WORD [left]` plays a word and compares each whole frame with the picture worked out from the drawing. With `any=SEED` in place of the word, somebody presses anything at any moment.
- `python3 tests/sound.py ROM` listens to the cartridge play itself. No hush may be longer than a third of a second, except at the full stop, where nothing may sound.
- `python3 tests/hear.py ROM WORD` reaches a word from both sides at different moments, some with a noise over the change. The new music has to write the same sound registers on the same frames each time.
- `python3 tests/change.py ROM WORD` plays a word at random and checks that each change comes on its boundary, and the noise, question, fanfare, and ending within two frames of what asked for them.
- `python3 tests/corners.py ROM` holds back an ending with noises, and leaves in the middle of a fanfare.
- `python3 tests/film.py ROM OUT.mp4` films somebody who plays through every word, with the sound and the buttons. It needs ffmpeg.

The cartridge has run only in the emulator, never on a console.

`turns/` is the test cartridge that showed a hUGETracker song and the band can take turns in one ROM.
