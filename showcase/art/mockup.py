"""The mockup sheet: every word in its own colors, bent the way the music bends it. Not from a ROM."""
import sys
import numpy as np
import words

def hx(s): return np.array([int(s[i:i + 2], 16) // 8 * 255 // 31 for i in (0, 2, 4)])
COLORS = {      # the ground, then an ink for each stripe
    "title": ("f8ecd0", "581848", "d83868", "48a8d8"), "who": ("90d0f0", "581848", "f8f8f8", "c82858"),
    "near": ("105848", "f8e8a0", "88e0b0", "f890a0"), "run": ("d02840", "f8f0d8", "480830", "f8a0a8"),
    "marks": ("f8c838", "481038", "f8f8f8", "d03050"), "band": ("481848", "f890a8", "f8f0d8", "68c0e8"), "on": ("c8a8f0", "401050", "f8f8f8", "208868")}
BALL = {"title": "581848", "who": "581848", "near": "f8f8f8", "run": "480830", "marks": "481038", "band": "f8f0d8", "on": "401050"}

def frame(name, ball, lit=(1, 1, 1), quiet=(), bend=lambda y: (0, y), r=7.5):
    px = getattr(words, name)().px
    ground, *inks = map(hx, COLORS[name])
    pal = np.array([ground] + [ink * a + ground * (1 - a) for ink, a in zip(inks, lit)])
    out = np.zeros((144, 160, 3))
    dull = np.array([ground] + [ink * .22 + ground * .78 for ink in inks])
    for y in range(144):
        dx, sy = bend(y)
        for x in range(160):
            v = px[int(sy), int(np.clip(x - dx, 0, 159))] if 0 <= sy < 144 else 0
            out[y, x] = (dull if any(a <= x < b for a, b in quiet) else pal)[v]
    for bx, by in ball if isinstance(ball, list) else [ball]:
        gy, gx = np.mgrid[0:144, 0:160] + .5
        out[(gx - bx) ** 2 + (gy - by) ** 2 <= r * r] = hx(BALL[name])
    return out.astype(np.uint8)

B = words.BASE
def squash(k): return lambda y: (0, B + (y - B) / k if y <= B else y)
def slant(k): return lambda y: (round((B - y) * k), y)
SHEET = [
    ("title", dict(ball=(152, 44))), ("who", dict(ball=(100, 38), quiet=[(0, 69), (112, 160)])),
    ("near", dict(ball=(60, 88), lit=(.9, .25, .5), bend=squash(.3), r=4)), ("near", dict(ball=(118, 28), r=10)),
    ("run", dict(ball=(134, 26), bend=lambda y: (round((84 - y) * .34), y))), ("marks", dict(ball=(88, 116))),
    ("band", dict(ball=(60, 50))), ("on", dict(ball=(68, 30)))]

if __name__ == "__main__":
    from PIL import Image         # only the sheet needs Pillow
    k, gap = 3, 24
    ims = [Image.fromarray(frame(n, **a)).resize((160 * k, 144 * k), 0) for n, a in SHEET]
    W = Image.new("RGB", (2 * 160 * k + 3 * gap, 4 * 144 * k + 5 * gap), (236, 236, 236))
    for i, im in enumerate(ims): W.paste(im, (gap + i % 2 * (160 * k + gap), gap + i // 2 * (144 * k + gap)))
    W.save(sys.argv[1])
