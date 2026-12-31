"""Draws words with one line of three stripes, a stripe for each of the Game Boy's three channels that play notes.

A path is a list of straight pieces and arcs. A pixel belongs to the piece it is square to, and its distance from the
middle says which stripe it is in, so a stripe keeps its place around every turn. Later paths pass over earlier ones."""
import math
import numpy as np


class Line:
    """x goes right and y down, in pixels, for the middle of the line. Stripes are `ink` wide with `gap` between."""
    def __init__(self, width, height=144, ink=3, gap=1, edge=2):
        self.px = np.zeros((height, width), np.uint8)
        self.ink, self.gap, self.edge = ink, gap, edge
        self.half = (3 * ink + 2 * gap) / 2
        middle = 0.5 if (3 * ink + 2 * gap) % 2 == 0 else 0.0      # a point is the middle of a pixel, or the corner of one
        self.gy, self.gx = np.mgrid[0:height, 0:width] + middle

    def _paint(self, off, inside, border=True):
        if border: self.px[inside & (abs(off) < self.half + self.edge)] = 0
        s = off + self.half
        for i in range(3):
            a = i * (self.ink + self.gap)
            self.px[inside & (s >= a) & (s < a + self.ink)] = i + 1

    def straight(self, x0, y0, x1, y1, border=True):
        n = math.hypot(x1 - x0, y1 - y0)
        if n < 1e-6: return
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        rx, ry = self.gx - x0, self.gy - y0
        along, off = rx * ux + ry * uy, rx * -uy + ry * ux        # off: right of the way it goes is more
        self._paint(off, (along >= -0.01) & (along <= n + 0.01), border)

    def arc(self, cx, cy, r, a0, a1, border=True):
        """From angle a0 to a1 in degrees, 0 at the right and 90 at the top; more is counterclockwise."""
        rx, ry = self.gx - cx, cy - self.gy
        d, a = np.hypot(rx, ry), np.degrees(np.arctan2(ry, rx))
        lo, hi = min(a0, a1), max(a0, a1)
        inside = (a - lo) % 360 <= hi - lo + 1e-6
        self._paint((d - r) * (1 if a1 > a0 else -1), inside, border)

    def path(self, points, r=8, border=True):
        """A polyline whose corners are rounded: points are (x, y) or (x, y, radius)."""
        pts = [(p[0], p[1], p[2] if len(p) > 2 else r) for p in points]
        at = pts[0][:2]
        for i in range(1, len(pts)):
            x, y, rad = pts[i]
            if i == len(pts) - 1: self.straight(*at, x, y, border); break
            nx, ny, _ = pts[i + 1]
            a, b = math.atan2(-(y - at[1]), x - at[0]), math.atan2(-(ny - y), nx - x)
            turn = (b - a + math.pi) % (2 * math.pi) - math.pi
            if abs(turn) < 1e-3: self.straight(*at, x, y, border); at = (x, y); continue
            cut = rad * math.tan(abs(turn) / 2)
            p = (x - math.cos(a) * cut, y + math.sin(a) * cut)
            q = (x + math.cos(b) * cut, y - math.sin(b) * cut)
            side = 1 if turn > 0 else -1
            cx, cy = p[0] - math.sin(a) * rad * side, p[1] - math.cos(a) * rad * side
            self.straight(*at, *p, border)
            start = math.degrees(a) - 90 * side
            self.arc(cx, cy, rad, start, start + math.degrees(turn), border)
            at = q
