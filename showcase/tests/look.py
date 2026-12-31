"""Plays the showcase in Press Any's emulator and compares each whole frame with the picture it ought to be.

    look.py ROM WORD [dmg] [left] [fault | blank]    the way into a word, everything it answers, and the way out
    look.py ROM any=SEED [dmg]                       a player who presses anything, short, long, twice, and at any moment

The picture is worked out from the strip that art/build.py drew, the place of every line, the ball, and the ring. Each
of a word's inks has to have one color over all of the screen, and one that differs from the ground's. `fault` moves
one line by a pixel and `blank` takes the picture's colors away, and both have to be noticed.

It prints the frames where a part of the picture was not loaded in time, the frames that showed the picture of the
frame before again, and how late VBlank's writes ended."""
import random
import sys
from play import *

COLUMNS, BLANK = 224, None


class Show(Player):
    """The showcase, with the strip as the ROM holds it."""
    def __init__(self, rom, **k):
        super().__init__(rom, **k)
        self.rom_bytes = Path(rom).read_bytes()
        self.lists, self.map, self.tiles = (self.data(n, s) for n, s in (("art_lists", 4000), ("art_map", COLUMNS * 18), ("art_tiles", 558 * 16)))
        starts, always = self.data("art_starts", COLUMNS * 2), self.data("art_always", 40)
        held = self.pairs(always)
        self.want = []
        for c in range(COLUMNS):
            here = dict(held); here.update(self.pairs(self.lists[starts[2 * c] | starts[2 * c + 1] << 8:]))
            self.want.append([here[self.map[c * 18 + r]] for r in range(18)])
        self.again, self.count, self.spoilt, self.strange, self.page, self.fault = 0, 0, [], [], None, ""
        tiles = np.frombuffer(self.tiles, np.uint8).reshape(-1, 8, 2)
        bits = lambda t: np.unpackbits(t[..., 0:1], axis=-1) + 2 * np.unpackbits(t[..., 1:2], axis=-1)
        pixels = bits(tiles)
        self.strip = np.concatenate([np.concatenate([pixels[t] for t in column]) for column in self.want], axis=1)      # 144 x 1792
        plain = [here_slot for here_slot in self.data("art_plain", 18)]
        ground = np.concatenate([pixels[held[s]] for s in plain])
        self.strip = np.concatenate([self.strip, np.zeros((16, 1792), np.uint8), np.tile(ground[112:], (1, COLUMNS))])    # and the straight line
        self.plain = np.tile(np.concatenate([ground, self.strip[144:160, :8], ground[112:]]), (1, COLUMNS))
        self.shapes = bits(np.frombuffer(self.data("art_ball", 320), np.uint8).reshape(-1, 8, 2)).reshape(-1, 16, 8)

    def data(self, name, size):
        a = self.sym["_" + name]; at = (a >> 16) * 0x4000 + (a & 0x3FFF)
        return self.rom_bytes[at:at + size]

    @staticmethod
    def pairs(b): return {b[1 + 3 * i]: b[2 + 3 * i] | b[3 + 3 * i] << 8 for i in range(b[0])}

    def wrong(self):
        """The cells of the screen that do not hold the strip's tile, by column and row"""
        page = self.peek(0xFFE0) << 8
        near = self.at("main.camera"); near = self.peek(near) | self.peek(near + 1) << 8
        cells = set()
        for y in range(1, 144):                 # what each line shows of the strip
            x, row = self.peek(page + y - 1), (y + self.peek(page + 256 + y - 1)) % 256 >> 3
            x += min((min((near - x - 256 * w) % 1792, (x + 256 * w - near) % 1792), 256 * w) for w in range(7))[1]
            if row < 18: cells |= {((x + i & ~7) // 8 % COLUMNS, row) for i in (*range(0, 160, 8), 159)}
        bad = []
        for c, r in sorted(cells):
            slot = self.peek(0x9800 + r * 32 + (c & 31)); at = (0x8000 if slot & 128 else 0x9000) + slot * 16
            t = self.want[c][r] * 16
            if bytes(self.peek(at + k) for k in range(16)) != self.tiles[t:t + 16]: bad.append((c, r))
        return bad

    def odd(self):
        """The lines of the last frame that are not as they ought to be"""
        page = self.peek(0xFFE0) << 8; shown = self.screen().astype(np.uint32); shown = shown[..., 0] << 16 | shown[..., 1] << 8 | shown[..., 2]
        if self.fault == "blank": shown[:] = shown[0, 0]
        pair = (page >> 8) - 0xD0 >> 1
        sx = np.array([self.peek(self.at("screen.first_x") + pair)] + [self.peek(page + y) for y in range(143)])
        sy = np.array([self.peek(self.at("screen.first_y") + pair)] + [self.peek(page + 256 + y) for y in range(143)])
        if self.fault == "fault": sx[70] += 1; sx[125] += 1
        near = self.at("main.camera"); near = self.peek(near) | self.peek(near + 1) << 8
        sx = sx + 256 * np.argmin([[min((near - x - 256 * w) % 1792, (x + 256 * w - near) % 1792) for x in sx] for w in range(7)], axis=0)
        x = (sx[:, None] + np.arange(160)) % 1792; row = ((sy + np.arange(144)) % 256)[:, None]
        assert row.max() < self.strip.shape[0], "a line shows what lies under the strip"
        ink, column = self.strip[row, x], x // 8
        ball = np.zeros((144, 160), int)
        for i in range(4):                      # the ball, and the ring that chases it
            y0, x0, tile = self.peek(0xFE00 + 4 * i) - 16, self.peek(0xFE01 + 4 * i) - 8, self.peek(0xFE02 + 4 * i)
            for dy, dx in zip(*np.nonzero(self.shapes[tile >> 1])):
                if 0 <= y0 + dy < 144 and 0 <= x0 + dx < 160: ball[y0 + dy, x0 + dx] = 4000 + int(self.shapes[tile >> 1][dy, dx])
        band = (column >= 160) & (column < 180)
        gone = np.array([band.any() and not self.alike(shown, ink, (column == c) & (ball == 0)) for c in range(COLUMNS)]) if band.any() else np.zeros(COLUMNS, bool)
        ink = np.where(band & gone[column], self.plain[row, x], ink)
        word = np.where((column >= 26) & (column < 180), column, 256 + (column + 6) % COLUMNS // 32)      # letters that can be dim or gone, each column by itself
        key = np.where(ball, ball, word * 4 + ink)
        bad, most = np.zeros((144, 160), bool), {}
        for k in np.unique(key):
            here = key == k; colors, count = np.unique(shown[here], return_counts=True)
            if len(colors) > 1: bad |= here & (shown != colors[count.argmax()])
            most[k] = colors[count.argmax()]
        for k in most:                          # and one that can be seen
            for ground in [most[k - k % 4]] if k < 4000 and k - k % 4 in most else [most[g] for g in np.unique(word[ball > 0] * 4) if g in most] if k >= 4000 else []:
                if (k % 4 or k >= 4000) and most[k] == ground: bad |= key == k
        return [int(y) for y in np.nonzero(bad.any(axis=1))[0]]

    @staticmethod
    def alike(shown, ink, where):
        """Each ink of the word has a color of its own there, and none has the ground's"""
        seen = [np.unique(shown[where & (ink == k)]) for k in range(4)]
        return all(len(s) < 2 for s in seen) and not any(len(s) and len(seen[0]) and s[0] == seen[0][0] for s in seen[1:])

    def go(self, n, look=True):
        for _ in range(n):
            super().tick(); self.count += 1
            page = self.peek(0xFFE0)
            self.again += page == self.page; self.page = page
            if look:
                bad = self.wrong()
                bad = [b for b in bad if not 160 <= b[0] < 180]          # letters of `band` that are not there yet
                odd = self.odd()
                if odd: self.strange.append((self.count, self.peek(self.at("main.word")), odd))
                if bad: self.spoilt.append((self.count, self.peek(self.at("main.word")), bad))


    def tick(self, n=1):
        if self.looks: self.go(n)
        else: super().tick(n)
    looks = False

    def plays(self, word, dmg=False):
        """Everything that a word answers"""
        if word == 1:
            for x in WHO[1], WHO[2], WHO[0], WHO[1]: self.to(x); self.tick(130)
        elif word == 2:
            for x in 50, 80, 110, 140, 80, 20: self.to(x); self.tick(50)
        elif word == 3:
            self.tick(300); self.hold("a", 5); self.to(130); self.to(30); self.tick(200)
        elif word == 4:
            self.to(MARKS[0]); self.tick(80); self.hold("a", 4); self.tick(60); self.to(MARKS[1]); self.tick(200); self.to(MARKS[2]); self.tick(230); self.hold("a", 4); self.tick(60)
        elif word == 5:
            for x in BAND: self.to(x); self.tick(90)
            self.hold("up", 4); self.tick(100); self.hold("a", 4); self.tick(170); self.to(BAND[0]); self.hold("a", 4); self.tick(170)
        for _ in range(2): self.hold("b", 4); self.tick(30); self.hold("a", 4); self.tick(50)


if __name__ == "__main__":
    dmg = "dmg" in sys.argv; g = Show(sys.argv[1], color=not dmg)
    g.tick(60); fault = [a for a in sys.argv if a in ("fault", "blank")]
    seed = [a[4:] for a in sys.argv if a[:4] == "any="]
    if seed:
        g.looks = True
        r = random.Random(int(seed[0])); words = set()
        for _ in range(r.randrange(7)): g.looks = False; g.leave("right", 5); g.looks = True
        while g.count < 3000:
            key = r.choice(("right", "right", "left", "left", "a", "a", "up", "down", "b", "start"))
            for _ in range(r.choice((1, 1, 1, 2))): g.keys = {key}; g.go(r.choice((1, 2, 5, 8, 20, 60, 90))); g.keys = set(); g.go(r.choice((1, 2, 4)))
            g.go(r.choice((0, 0, 3, 9, 30, 70))); words.add(g.word)
        name = f"player {seed[0]} in {sorted(words)}"
    else:
        word, way = int(sys.argv[2]), "left" if "left" in sys.argv else "right"
        g.visit((word + (1 if way == "left" else -1)) % 7, way); g.looks = True; g.fault = "".join(fault)
        g.leave(way); assert g.word == word
        g.plays(word); g.leave(way, 10)
        name = f"{way} to {NAMES[word]} and on"
    bad = len(g.spoilt) + len(g.strange)
    print(f"{'FAIL' if bad else 'PASS'} {name}{' dmg' if dmg else ''}: {g.count} frames | missing tiles {len(g.spoilt)} {g.spoilt[:1]} | odd pictures {len(g.strange)} {[(c, w, o[:3], len(o)) for c, w, o in g.strange[:4]]} | shown twice {g.again} | VBlank's writes took {g.get('late')} lines at most | lowest stack {g.low():X}")
    sys.exit(bool(bad))
