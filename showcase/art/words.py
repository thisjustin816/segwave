"""The words, each drawn by the same line. Numbers are pixels on the 160 by 144 screen."""
from line import Line

BASE = 122      # the middle of the line where it runs along the ground


def letters(l, base, x, up=None):
    """The shapes the words share. A stem stands in front of what it joins, and the ground runs behind the letters."""
    half, edge = l.half, l.edge
    class L: pass
    L.ground = lambda a, b: l.straight(a, base, b, base)
    L.stem = lambda at, top=None: l.straight(at, (top or x) - half, at, base - half - edge, )
    L.up = lambda at, top: l.straight(at, base - half - edge, at, top - half)
    def bowl(at, w, r=None):                      # open at the right, for a, d and g
        r = r or w / 2
        l.path([(at + w, x), (at, x, r), (at, base, r), (at + w, base)])
    def ring(at, w):
        r = w / 2
        l.path([(at + r, base), (at + w, base, r), (at + w, x, r), (at, x, r), (at, base, r), (at + r, base)])
    def arch(at, w, enter, leave, r=None):        # n: the line goes up, over and down again
        r = r or w / 2 - 1
        l.path([(enter, base), (at, base, 9), (at, x, r), (at + w, x, r), (at + w, base, 9), (leave, base)])
    def e(at, w, leave):
        r = w / 2
        l.path([(at + half + 1, (x + base) / 2), (at + w, (x + base) / 2, 1), (at + w, x, r), (at, x, r), (at, base, r), (leave, base)])
    def cup(at, w, leave, r=None):                # the left of a u or a w
        l.path([(at, x - half), (at, base, r or w / 2), (leave, base)])
    L.bowl, L.ring, L.arch, L.e, L.cup = bowl, ring, arch, e, cup
    return L


def title():
    l = Line(160, ink=2, gap=1, edge=1)
    t = letters(l, 52, 16)
    w, r = 28, 14
    t.ground(30, 96)
    l.path([(0, 52), (18 + 28, 52, 9), (18 + 28, 34, 9), (18, 34, 9), (18, 16, 9), (18 + 30, 16)])          # s
    t.e(64, 28, 110)
    t.bowl(110, 28)
    b = letters(l, 126, 90)
    b.ground(20, 160)
    l.path([(138, 16 - l.half), (138, 71, 10), (10, 71, 10), (10, 126, 10), (30, 126)])                     # g runs on into w
    b.cup(29, 19, 44, 8); b.stem(48)
    b.bowl(62, 22); b.stem(84)
    l.path([(97, 90 - l.half), (108, 125, 3), (119, 90 - l.half)])
    b.e(130, 20, 160)
    return l


def who():
    l = Line(160)
    t = letters(l, BASE, 66, 24)
    t.ground(0, 70); t.ground(108, 160)
    t.cup(13, 20, 40, 9); t.cup(34, 20, 60, 9); t.stem(55)
    t.arch(78, 26, 58, 116); t.up(78, 24)
    t.ring(121, 27)
    return l


def near():
    l = Line(160)
    t = letters(l, BASE, 46)
    t.ground(48, 160)
    t.arch(13, 28, 0, 56)
    t.e(55, 26, 90)
    t.bowl(94, 24); t.stem(118)
    l.path([(120, BASE), (135, BASE, 9), (135, 46, 14), (155, 46)])
    return l


def run():
    l = Line(160)
    t = letters(l, BASE, 46)
    t.ground(20, 100)
    l.path([(0, BASE), (16, BASE, 9), (16, 46, 18), (42, 46)])
    t.cup(56, 32, 80, 16); t.stem(88)
    t.arch(110, 34, 90, 160)
    return l


def band():
    l = Line(160)
    t = letters(l, BASE, 66, 24)
    t.ground(0, 80); t.ground(116, 160)
    l.path([(12, BASE), (34, BASE, 12), (34, 66, 12), (12, 66)]); t.up(12, 24)
    t.bowl(50, 23, 12); t.stem(73)
    t.arch(88, 23, 76, 122, 11.5)
    t.bowl(126, 22, 11.5); t.stem(148, 24)
    return l


def on():
    l = Line(160)
    t = letters(l, BASE, 46)
    t.ground(0, 80)
    t.ring(18, 50)
    t.arch(92, 50, 72, 160, 24)
    return l


def marks():
    l = Line(160)
    l.path([(0, 52), (13, 52, 9), (13, 26, 16), (51, 26, 16), (51, 70, 14), (32, 70, 12), (32, 96)])
    l.straight(88, 20, 88, 96)
    return l


DOT = {"title": (146, 60), "marks": (32, BASE)}
WORDS = [title, who, near, run, marks, band, on]
