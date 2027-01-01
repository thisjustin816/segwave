# Building and testing SegWave itself

A game needs none of this: GBDK-2020, Python 3.9 or newer, and Git are enough to use SegWave, and GNU Make to build the examples, as in [Getting started](getting-started.md). This page is for a change to SegWave.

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
| Python | 3.12 and 3.13 | The tools and tests. 3.9 is enough for `tools/segwave_pin.py`, its test, and the examples, and 3.8 is too old |
| NumPy | 1.26 and 2.5 | The emulator tests and the showcase's build |
| Git | 2.43 | `tools/segwave_pin.py` |
| GNU Make | 4.3 | Every build |
| ffmpeg | 6.1 | Only the showcase's `tests/film.py` |

The tests have run only on Linux.

## Tests

Some tests run SegWave's C code on the computer. The emulator tests play ROMs in Press Any's emulator, which uses SameBoy 1.0.5, as an original Game Boy and as a Game Boy Color.

- `python3 tests/test_core.py` runs the scheduler on this computer: every distance, step, and order of asks.
- `python3 tests/test_moments.py` runs accents and endings on this computer against a model of the rules.
- `python3 tests/test_band.py` runs the band and the driver on this computer, then in SameBoy on both kinds of Game Boy, and compares every write to the sound registers.
- `python3 tests/test_example.py` drives the hUGEDriver example in SameBoy and compares each run with one where nothing was asked.
- `python3 tests/test_example.py 6.1.3` does the same with the library and header of hUGEDriver's release 6.1.3, and compares every write to the sound registers with the example's own. It downloads the release once into `~/.cache/segwave`, checks its SHA-256, and stops with an error when it can't.
- `python3 tests/test_layout.py` checks that a hUGEDriver with another memory layout stops the build, also when it takes the place of the right one after a build.
- `python3 tests/test_marker.py` checks the marker in 15 builds and against `tests/marker/samples.json`, and compares the builds with the ROMs in `tests/marker/roms`. Given ROMs or folders, it lists the ROMs that have one.
- `python3 tests/test_pin.py` checks that `segwave_pin.py` and the build lines in [Adding it](updating.md#adding-it) refuse every kind of damaged copy, that a refused copy writes nothing, and that an update works. It makes a game in the temporary folder, and fails when a folder above that one is a Git repository. Then give it another one, as in `TMPDIR=/dev/shm python3 tests/test_pin.py`.
- `python3 tests/test_vendor.py` checks hUGEDriver's files, and builds its library again with the RGBDS that `RGBASM` names.
- `tests/checks.py` works with any game that has the scheduler in it. A game describes its driver in a few lines, as `tests/huge_checks.py` does.

The first four also break the code on purpose, in 41 ways, and expect each fault to be caught. The third and fourth do so with the argument `faults`.
