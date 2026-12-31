"""Plays a word at random, and checks when the music answers.

    change.py ROM WORD [dmg] [late]

A melody changes at the start of a two-bar line to the letter that the ball last came down on, the harp on a beat, a
level of danger on a half bar, a player or a style of the band at the start of a bar, and none of them at any other
moment. In the last word, which the cartridge plays by itself, the melody changes with the four-bar phrase.
Everywhere, a noise starts within two frames of B. Under ? ! . the question, the fanfare, and the ending start within
two frames of the landing, and their notes come as far apart as they should. `late` looks one frame too late at the
changes, and gives the short tunes one frame less, and has to fail."""
from play import *

#        word: the parts that change there, and the boundary of each
WORDS = {1: {MELODY: 31}, 2: {LAYER: 3}, 3: {DANGER: 7}, 4: {}, 5: {STYLE: 15, PLAYERS: 15}, 6: {MELODY: 63}}
SPOTS = {1: WHO, 2: (20, 50, 80, 110, 140), 3: (30, 80, 130), 4: MARKS, 5: BAND, 6: (43, 117)}
QUESTION, STEP, NOTES = 5, 14, (0, 1, 2, 4, 5, 7)      # frames of a note of the question, and of the ending, and the ending's steps with a note


class Listener(Player):
    """Logs the changes of the music and the starts of its short tunes, frame by frame"""
    late = 0
    def start(self, parts):
        self.parts, self.was, self.seen, self.bad = parts, {p: self.part(p) for p in parts}, [], []
        self.log, self.sung, self.hopped, self.landed = [], None, self.main("hop_at"), {}
        self.writes(); return self

    def tick(self, n=1):
        for _ in range(n):
            super().tick()
            if not hasattr(self, "log"): continue
            self.log.append([(r, v) for _, r, v, _ in self.writes() if 0xFF10 <= r <= 0xFF23])
            hop = self.main("hop_at")
            if hop < self.hopped and self.word == 1:
                near = [i for i, x in enumerate(WHO) if abs(x - self.ball) < 27]
                if near: self.sung = near[0] + 1
            self.hopped = hop
            spot = self.main("spot")                                    # the frame on which each place was last come to
            if spot != self.landed.get("on"): self.landed[spot] = len(self.log) - 1; self.landed["on"] = spot
            for p, boundary in self.parts.items():
                now = self.part(p)
                if now == self.was[p]: continue
                self.was[p] = now; self.seen.append(now)
                if self.late: super().tick()
                step, frame = self.get("music_step"), self.get("music_frame")
                if step & boundary or frame: self.bad.append(f"part {p} turns {now} on step {step}, frame {frame}")
                if self.word == 1 and now != self.sung: self.bad.append(f"voice {now} sings, and the ball came down on {self.sung}")

    def since(self, at, reg, value=None):
        """The frames after `at` that write a register"""
        return [i - at for i in range(at, len(self.log)) if any(r == reg and (value is None or v == value) for r, v in self.log[i])]

    def expect(self, what, right):
        self.seen.append(what)
        if not right: self.bad.append(what)


def notes(g, r):
    """The three short tunes, each asked for by a landing"""
    soon = 2 - 2 * g.late
    for turn in range(3):
        g.to(60); g.tick(r.randrange(40))
        g.to(MARKS[0])                                                  # ?: the first landing there is heard
        while g.main("spot") != 0: g.tick()
        g.tick(40); at = g.landed[0]
        hits = [i for i in g.since(at, 0xFF14) if i < 4 * QUESTION + 3]               # NR14 starts each note of the question
        g.expect(f"? answers in {hits}", len(hits) >= 5 and hits[0] <= soon and [h - hits[0] for h in hits[:5]] == [k * QUESTION for k in range(5)])
        g.to(MARKS[1])
        while g.main("spot") != 1: g.tick()
        at = g.landed[1]; g.tick(3)
        left = g.get("segwave_huge_left", 2)
        g.expect(f"! starts, {left} frames left after 3", left > 0 and bool([i for i in g.since(at, 0xFF14) if i <= soon]))
        while g.get("segwave_huge_left", 2): g.tick()
        g.to(MARKS[2])
        while not g.get("segwave_ending"): g.tick()
        at = len(g.log) - 1
        while g.get("music_stopped") != 1: g.tick()
        end = len(g.log) - 1 - at; g.tick(60)
        hits = g.since(at, 0xFF19)                                       # NR24: the ending's melody; a last one silences it
        first = hits[0] if hits else -1
        g.expect(f". plays at {hits} and stops at {end}", 0 <= first <= soon and [h - first for h in hits if h < end] == [k * STEP for k in NOTES] and end == first + 10 * STEP - 1)
        quiet = [i for i in range(at + end + 1, len(g.log)) if g.log[i]]
        g.expect(f"{len(quiet)} frames write to the sound after the full stop", not quiet)
        g.hold(["a"], 4); g.tick(20)
        g.expect("the music is back", g.get("music_stopped") == 0 and bool(g.since(len(g.log) - 24, 0xFF14)))


if __name__ == "__main__":
    rom, word, color = sys.argv[1], int(sys.argv[2]), "dmg" not in sys.argv
    r = random.Random(word); g = Listener(rom, color=color); g.late = int("late" in sys.argv); g.tick(30)
    g.visit(word); g.start(WORDS[word])
    if word == 6:
        while not g.main("going"): g.tick()             # until it moves on by itself, with a melody of its own for the next word
    elif word == 4: notes(g, r)
    else:
        for n in range(22):
            g.to(r.choice(SPOTS[word])); g.tick(r.randrange(10, 200))
            if word == 5 and r.random() < .6: g.hold([r.choice(("a", "up", "down"))], 4)
            if word == 3 and r.random() < .5: g.hold(["a"], 4)
    if word != 6:
        parts, g.parts = g.parts, {}
        for _ in range(3):                                              # and the noise
            g.tick(r.randrange(20, 60)); at = len(g.log); g.hold(["b"], 4); g.tick(20)
            hits = g.since(at, 0xFF10, 0x25); g.expect(f"B sounds after {hits[:1]}", bool(hits) and hits[0] <= 2 - 2 * g.late)
    enough = len([s for s in g.seen if not isinstance(s, str)]) > (1 if word == 6 else 2) or word == 4
    if "log" in sys.argv: print(*g.seen, sep="\n")
    print(f"{'PASS' if enough and not g.bad else 'FAIL'} {NAMES[word]}{'' if color else ' dmg'}: {len(g.seen)} changes and tunes, {sorted({s for s in g.seen if not isinstance(s, str)})} |", "; ".join(g.bad[:4]))
    sys.exit(bool(g.bad) or not enough)
