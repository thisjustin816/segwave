# Third-party parts

The MIT license in `LICENSE` covers what was written for SegWave. It doesn't cover the parts below, which keep their own terms.

## In this repository

| Part | Where | Terms |
| --- | --- | --- |
| [hUGEDriver](https://github.com/SuperDisk/hUGEDriver) at commit `d6863d2` | `vendor/hUGEDriver`, except `README.md`, `build.sh`, and `SHA256SUMS` | "hUGETracker and hUGEDriver are dedicated to the public domain", says its README |
| [hardware.inc](https://github.com/gbdev/hardware.inc) 4.7.1, as hUGEDriver ships it | `vendor/hUGEDriver/include` | CC0 1.0, in its repository's `LICENSE`. The credits at the top of the file name its authors |
| GBDK-2020 4.5.0's library, linked into the ROMs | `tests/marker/roms` | GPL version 2 with an exception for programs that link it, in GBDK's `licenses/LICENSE_GPLV2_LE` |

`tests/test_marker.py` recognizes hUGEDriver in a ROM by two byte patterns that [gbtoolsid](https://github.com/bbbbbr/gbtoolsid) uses. gbtoolsid is in the public domain.

## Not in this repository

The emulator tests build [Press Any](https://github.com/thisjustin816/press-any)'s emulator (Apache 2.0) and the [SameBoy](https://github.com/LIJI32/SameBoy) inside it (Expat license) from a checkout named in `SEGWAVE_PRESS_ANY`. Nothing of either is included, and neither are SameBoy's boot ROMs, which the tests build from its source.

## Music and art

The tunes in `example`, the showcase's songs, and the band's styles, rhythms, and phrases were written for SegWave. No recordings and no other game's music are in them.

The showcase's words and pictures were made for it too. The scripts in `showcase/art` draw them, without a font or a picture from anywhere else.
