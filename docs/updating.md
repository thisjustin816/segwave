# Adding SegWave to a game, and updating it

A game keeps a copy of the SegWave files it uses, pinned to one commit, and its build checks that copy.

## Adding it

`tools/segwave_pin.py` makes the copy. In the game's Git repository, with a clone of SegWave beside it:

```sh
python3 ../segwave/tools/segwave_pin.py new vendor/segwave ../segwave v0.2 LICENSE src/segwave.c src/segwave.h src/segwave_version.h
```

That is the scheduler alone. The pages for [hUGEDriver](hugedriver.md#try-it-on-hugedrivers-own-song) and [the band](guide.md#band) have the same command with their files.

The tool also prints a line for the game's Makefile, the first one below. With these lines, every build checks the copy first, offline, and stops if a file was changed, added, or lost:

```make
SEGWAVE_PIN := the SHA-256 that the tool printed

check-segwave:
	@cat vendor/segwave/segwave_pin.py vendor/segwave/segwave.lock | tr -d '\r' | python3 -I -c "import hashlib, sys; sys.exit(hashlib.sha256(sys.stdin.buffer.read()).hexdigest() != '$(SEGWAVE_PIN)' and 'vendor/segwave: the check or its lock is not the one that SEGWAVE_PIN names')"
	@python3 -I vendor/segwave/segwave_pin.py

$(OBJECTS): | check-segwave
.PHONY: check-segwave
```

`$(OBJECTS)` is the game's own list of object files.

## What is in the copy

`tools/segwave_pin.py new` writes the files and `segwave.lock`, which names the commit and has the SHA-256 of each file. It also puts itself into the copy, so the game's build needs no network and no SegWave checkout.

`PLACE=PATH` puts a file somewhere else, in the copy's folder or in a folder of its own beside it, such as `../hUGEDriver/lib/hUGEDriver.lib`. Those folders are only for the copy. The tool looks at every place before it writes anything. It refuses a path that leads anywhere else, a link, and a folder that already has files in it.

The game's own `segwave_config.h`, songs, and styles belong outside the copy, and are edited in the game. Leave the copied files as they are: a change to one of them goes into SegWave itself, or into a fork of it, and comes to the game with an update.

Name a release, such as `v0.2`, or an exact commit. The lock has the commit either way. The version in `segwave_version.h` isn't enough to go by, because every commit between two releases has the same one.

## What the check finds

The tool prints the SHA-256 of itself and the lock together, for `SEGWAVE_PIN` in the build. The build compares that first, runs the tool, and only then compiles. It stops when a file was changed or is missing, and when the copy's folders have a file that isn't in the lock. The game's own `README.md` beside the lock is the one exception.

This catches drift: an edit in the wrong place, a half-finished update, a lost file, or a lock that no longer fits the build. It doesn't show who made the files, and it can't stop somebody who changes the copy, the lock, and the build together. That takes a review of the change and a comparison with this repository.

## Updating

```sh
git -C ../segwave fetch --tags
python3 vendor/segwave/segwave_pin.py update ../segwave COMMIT
```

`COMMIT` is the new release or commit. Put the new SHA-256 into the build, and test the game. An update replaces only the files that the lock names, and only if the copy passes the check before.

A copy or an update that fails puts everything back. If that fails too, the tool's message says `stopped halfway`: run the same update again with the same commit, or delete what a new copy made and make it again. An update that is killed halfway leaves the folder `.segwave-update` in the copy, the build stops, and the same update run again finishes it. After a new copy that was killed, delete what it made too, and make it again.

## From 0.1 to 0.2

| 0.1 | 0.2 |
| --- | --- |
| `segwave.cue`, `segwave.next`, `segwave.when` | `segwave[0].now`, `segwave[0].next`, `segwave[0].when` |
| `segwave.level`, `segwave.goal` | `segwave[1].now`, `segwave[1].next` |
| `segwave_ask(cue, when)`, `segwave_near(distance)` | `segwave_ask(0, cue, when)`, `segwave_near(1, distance)` |
| `SEGWAVE_CUE`, `SEGWAVE_LEVEL` in what `segwave_step()` returns | `1u << 0`, `1u << 1`, a bit for each part |
| `SEGWAVE_CUE_CHANNEL`, `cues` in a `SegwaveSong` | `SEGWAVE_MELODY_CHANNEL`, `melodies` |

`SEGWAVE_PARTS` is 2 unless `segwave_config.h` sets it, which matches the two that 0.1 had. A song for the hUGEDriver port also has a `fill`, which may be 0. `SEGWAVE_LEAD` set to 0 leaves out the warnings and that field.
