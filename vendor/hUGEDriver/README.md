# hUGEDriver

The music driver from https://github.com/SuperDisk/hUGEDriver at commit `d6863d29472e1e2fa75e75c3c826cda7e70b0c8e`. hUGEDriver is dedicated to the public domain.

SegWave's examples and tests are built with this copy, without a download and with the same result every time. A game [brings its own hUGEDriver](../../docs/hugedriver.md#the-games-own-hugedriver).

`hUGEDriver.asm`, `include`, and `tools` are its files, unchanged. `lib/hUGEDriver.lib` is not part of hUGEDriver: it is the driver built from those files, for GBDK's fixed bank, so that the examples need no RGBDS.

`build.sh` makes the library with RGBDS 0.7.0 and GBDK-2020 4.5.0:

```sh
RGBASM=/path/to/rgbds-0.7.0/rgbasm GBDK_HOME=/opt/gbdk/ sh build.sh
```

hUGEDriver's own `tools/rgb2sdas.py` turns RGBDS's object into GBDK's format, and GBDK's `sdar` puts it in the library, with no date in it so that every build gives the same bytes. A newer RGBDS writes objects that the converter doesn't read.
