"""The checks' Port for hUGEDriver, and the jingle's own check."""
from checks import Port as Base, check_schedule

ORDERS, INSTRUMENTS, PATTERNS, SPEED, MUTE, TICK, ROW, ORDER = 1, 9, 19, 27, 29, 31, 34, 35


class Port(Base):
    def __init__(self, g, state):
        super().__init__(g, state)
        self.base = g.at("hUGE_mute_mask") - MUTE

    def d(self, off): return self.g.peek(self.base + off)
    def place(self): return (self.d(ORDER) // 2 * 64 + self.d(ROW)) * self.d(SPEED) + self.d(TICK)
    def starts(self, place): return None if place % self.d(SPEED) else place // self.d(SPEED) % 64


def check_jingle(p, start, frames, tries=range(12)):
    """start(g) makes the game play its jingle, frames long. The song comes back on the row it would have reached.
    Every third is asked for again in its middle, and every third in the wait for the song's row after it."""
    p.g.load(p.state0)
    end = p.d(0) // 2 * 64 * p.d(SPEED) - p.place()         # frames until the song starts over
    control, _ = p.play(max(1400, end + 2 * frames + 200))
    speed, waits = p.d(SPEED), []
    for t in tries:
        at, left = 10 + t * 9 if t % 4 else end - 5 - t, []       # every fourth goes on over the song's end
        again = at + (0, 50, frames)[t % 3]
        def act(f):
            left.append(p.g.get("segwave_huge_left", 2))
            if f in (at, again): start(p.g)
            if f in (at + 3, again + 3): p.g.keys = set()
            if f == at + 20: p.ask(2, 63); p.goal(1)
        track, _ = p.play(again + frames + 60, act)
        assert max(left) in (frames, frames - 1), (max(left), frames)
        ended = next(f for f in range(again + 25, len(left)) if not left[f])
        back = next(f for f in range(ended - 2, len(track)) if all(track[i][0] == control[i][0] for i in range(f, min(f + 9, len(track)))))
        assert all(track[f][0] == control[f][0] for f in range(back, len(track))), (t, back)
        cue, _, _, level, *_ = track[back][1]
        assert (cue, level) == (2, 1), f"try {t}: asked for during the jingle, but {cue}, {level}"
        if t % 3 == 2: assert left[again - 1] < 4 or left[again] < 4, left[again - 2:again + 3]
        waits.append(back - ended + 1)
    assert 0 <= min(waits) <= max(waits) < speed, waits
    return f"{len(waits)} jingles, some asked for twice and some over the song's end, the song back in time {min(waits)} to {max(waits)} frames after each"
