"""Two moments that the music once got wrong, in Press Any's emulator.

    corners.py ROM [dmg]

An ending that can't begin, because noises hold back the question before it, is over after its time. The music has to
stop then, and to come back when the ball moves. And a fanfare that ends while the line is already on its way to the
band or the chase may not keep their music from starting: whatever the moment, it starts as it does without a fanfare."""
from play import *


def held_back(rom, color):
    g = Player(rom, color=color); g.tick(30); g.visit(4); g.to(MARKS[2] - 40)
    g.poke(g.at("segwave_events"), 1)                                   # a question that the noises keep waiting
    for _ in range(420):
        g.keys = {"b"} if g.frames % 12 < 5 else set()
        if g.ball < MARKS[2] - 3: g.keys |= {"right"}
        if g.get("segwave_ending") == 0: g.poke(g.at("segwave_events"), 1)
        g.tick()
    g.keys = set(); g.tick(40)
    out = [] if g.get("music_stopped") == 1 else [f"the ending is in state {g.get('segwave_ending')} and the music has not stopped"]
    g.record = True; g.tick(60); a = g.sound().astype(float); g.record = False
    if a.std(axis=0).max() > 40: out.append("the full stop sounds")
    g.hold(["a"], 5); g.tick(30); step = g.get("music_step"); g.tick(60)
    if g.get("music_stopped") or g.get("music_step") == step: out.append("the music does not come back")
    return out


def through_a_fanfare(rom, color, way):
    """The first frames of the next music, for fanfares that end at different moments of the way"""
    first, out = None, []
    for early in (None, 175, 160, 150, 140, 130, 120, 110, 100, 90, 60):
        g = Player(rom, color=color); g.tick(30); g.visit(4); g.to(150 if way == "right" else 12); g.tick(20)
        if early is not None: g.poke(g.at("music_fanfare"), 1); g.tick(181 - early)
        g.edge(way); g.writes()
        for n in range(200):
            g.tick(); w = [(r, v) for _, r, v, _ in g.writes() if 0xFF10 <= r <= 0xFF25]
            if g.get("music_place") != 2: break
        else: out.append(f"no new music, with {early} frames of fanfare left"); continue
        log = [w]
        for _ in range(100): g.tick(); log.append([(r, v) for _, r, v, _ in g.writes() if 0xFF10 <= r <= 0xFF25])
        if g.get("music_step") * 7 + g.get("music_frame") not in range(90, 110): out.append(f"it does not start at its beginning, with {early} frames of fanfare left")
        if first is None: first = log
        elif log != first: out.append(f"{early} frames of fanfare left: frame {[a == b for a, b in zip(first, log)].index(False)} differs")
    return out


if __name__ == "__main__":
    color = "dmg" not in sys.argv; bad = 0
    for name, found in (("an ending held back", held_back(sys.argv[1], color)), ("a fanfare on the way to band", through_a_fanfare(sys.argv[1], color, "right")),
                        ("a fanfare on the way to run", through_a_fanfare(sys.argv[1], color, "left"))):
        bad += bool(found); print("FAIL" if found else "PASS", name + ("" if color else " dmg"), "; ".join(found[:3]))
    sys.exit(bool(bad))
