# Changelog

## 0.2 (December 31, 2026)

The first public release, under the MIT license.

- Up to eight parts of the music can change, each at its own boundary. 0.1 had one melody and one layer.
- `segwave_coming` tells of a change a bar ahead, so that a drum fill can lead into it.
- A driver for notes that the game works out, and a band that makes up music as it plays.
- Moments: short tunes over the music, and endings.
- Eight bytes in every ROM that [mark it as made with SegWave](docs/marker.md).
- `tools/segwave_pin.py`, which copies SegWave into a game, pins the version, and checks the copy in every build.
- `ports/hugedriver/check_layout.py`, which stops the build when a hUGEDriver library doesn't fit the port.
- A [showcase cartridge](showcase/README.md).

[From 0.1 to 0.2](docs/updating.md#from-01-to-02) has the names that changed.

The README in the `v0.2` tag has a sample with three parts that leaves out their setting. With the default of two, the third part overwrites other memory. For that sample, set `SEGWAVE_PARTS` to `3u` and `SEGWAVE_FADES` to `4u`, so that the layer fades and the drums don't, as in [the guide](docs/guide.md#scheduler).

## 0.1

A prototype that wasn't published: the scheduler with one melody and one layer, the hUGEDriver port with jingles, and an example.
