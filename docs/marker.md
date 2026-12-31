# The marker

Every ROM built with SegWave 0.2 or later has these eight bytes in it:

| Offset | Bytes | Meaning |
| ---: | --- | --- |
| 0 | `D3 53 EB 57 FC ED` | SegWave |
| 6 | one byte | major version, 0 to 255 |
| 7 | one byte | minor version, 0 to 255 |

SegWave 0.2 is `D3 53 EB 57 FC ED 00 02`. It is the first version with a marker.

## Finding it

1. Look for the first six bytes in the whole ROM file, at any offset. The marker can be in any bank and has no alignment, but a bank's end never splits it.
2. The first place where all eight bytes fit in the file is the match. If the file ends before the version, there is no marker.
3. The version is `major.minor` in decimal: `00 02` is 0.2 and `0C FF` is 12.255. A version that the tool doesn't know is still SegWave. If the format ever has to change, the first six bytes will change with it.
4. A ROM normally has one marker. More of them, as in a compilation of several games, mean nothing beyond SegWave: the first in the file counts.

The marker says that SegWave is linked into the ROM. It doesn't say which driver plays the music, or that the music ever changes. Report SegWave beside the driver, never instead of it: a ROM with SegWave and hUGEDriver has both signatures. A ROM can have the marker and no driver that the tool knows.

A build without the marker may still have SegWave in it, from an earlier copy or from a game that removed the marker.

## Why these bytes

`D3`, `EB`, `FC` and `ED` are four of the eleven opcodes that the Game Boy's processor doesn't have, so compiled code won't run through them. `53` and `57` are S and W. The six bytes don't make a readable word. In random data, a ROM of 8 MB, the largest there is, would match about once in 34 million ROMs.

The marker is a constant in `src/segwave.c`. A game that uses only the driver, without that file, gets it from `src/segwave_driver.h`, and one that has the moments without that file defines `SEGWAVE_MOMENTS_ALONE` in `segwave_config.h`. A build that has none of the three stops at the linker, and so does one that would have two. It isn't `static`, so the compiler has to keep it although nothing reads it. It takes 8 bytes of ROM, in the bank that SegWave's code is in, and no RAM or time.

## Samples

`tests/marker/samples.json` has 22 ROMs in short form: nine with a marker and thirteen near misses. Each is `size` bytes of `fill`, with each `put`'s `hex` laid over it at `at`. `offset` and `version` are what a tool should find, or null.

`tests/marker/roms` has 15 real ROMs, 11 with the marker and four without, for tools that can't build their own. `roms.json` gives each one's offset, version, and SHA-256, and whether hUGEDriver is in it. They were built with GBDK-2020 4.5.0 and cover the hUGEDriver port, the scheduler alone, the driver alone, the moments alone, with the driver, and with the scheduler, the band, builds optimized for size and for speed, SegWave in bank 2 and from a library, and hUGEDriver without SegWave.

`python3 tests/test_marker.py` checks the samples against the finder in that file, builds the 15 ROMs again, checks the marker in each, and compares them with the ones here byte for byte.
