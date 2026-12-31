"""The buttons of the showcase for the other tests: a player who can leave a word, and go to a place in it."""
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))
from gb import *

NAMES = "segwave who near run marks band on".split()
WHO, MARKS, BAND = (42, 96, 134), (32, 88, 134), (29, 61, 99, 132)      # where a ball lands to be heard, as in src/main.c
MELODY, LAYER, STYLE, VOICES, DANGER, PLACE, PLAYERS = range(7)


class Player(Game):
    def main(self, name, size=1): return sum(self.peek(self.at("main." + name) + i) << 8 * i for i in range(size))
    def part(self, which): return self.get("segwave", 1, which * 3)
    @property
    def word(self): return self.main("word")
    @property
    def ball(self): return self.main("ball_x")

    def idle_off(self):
        """It may not start to play by itself in the middle of a test."""
        self.poke(self.at("main.idle"), 0); self.poke(self.at("main.idle") + 1, 0)

    def hold(self, keys, n): self.keys = set(keys); self.tick(n); self.keys = set()

    def to(self, x, most=200):
        """Steers the ball to a place, and lets go there"""
        for _ in range(most):
            if abs(self.ball - x) < 4: break
            self.keys = {"right"} if self.ball < x else {"left"}; self.tick()
        self.keys = set()
        return abs(self.ball - x) < 4

    def edge(self, way):
        """Holds a direction until the line moves on, and says which word it goes to"""
        was = self.word; self.keys = {way}
        for _ in range(700):
            self.tick()
            if self.word != was: break
        self.keys = set()
        want = (was + (1 if way == "right" else -1)) % 7
        assert self.word == want, f"{way} from {NAMES[was]} leads to {NAMES[self.word]} and not to {NAMES[want]}"
        return want

    def leave(self, way, after=60):
        """To the next word, until it stands"""
        self.edge(way)
        while self.main("going") or self.main("lies"): self.tick()
        self.tick(after)

    def visit(self, word, way="right"):
        while self.word != word: self.leave(way, 10); self.idle_off()

    def landings(self, n, look=None):
        """Waits for the ball to come down n times. Gives the frames"""
        out = []
        while len(out) < n:
            was = self.main("hop_at"); self.tick()
            if look: look()
            if self.main("hop_at") < was: out.append(self.frames)
        return out
