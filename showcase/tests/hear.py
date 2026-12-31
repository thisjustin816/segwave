"""Plays every change of music in the showcase in Press Any's emulator and listens to it.

    hear.py ROM WORD [dmg] [fault | gap | stuck]

A music that takes over must sound the same whatever played before it: the same sound registers are written with the
same values on the same frames. The word is reached from both sides and at different moments, some of them with a noise
over the change, which may only touch the first pulse channel. The recording must not fall silent for a quarter of a
second, and must not click twice as hard as its notes do. Three faults have to be noticed: `fault` leaves a register as
the last music had it, `gap` cuts the sound away around the change, and `stuck` never changes the music."""
from play import *

FRAMES = 200                    # compared after the change: more than a bar
BAR = 112                       # and in the band, where the ball calls in the first player that it lands on
MUSIC = (0, 0, 1, 3, 2, 4, 0)   # which one each word has, as in place_of in src/main.c


def arrive(rom, color, word, way, wait, noise, fault):
    """The writes of each frame since the music changed, where that is in the recording, and the recording"""
    g = Player(rom, color=color); g.tick(30)
    g.visit((word + (-1 if way == "right" else 1)) % 7, way)
    g.to(80); g.tick(wait); g.to(150 if way == "right" else 12)
    g.record = True; g.writes()
    was, log, at, pressed, left = g.get("music_place"), None, 0, 0, 0
    if fault == "stuck": old = g.at("segwave") + PLACE * 3 + 1
    g.keys = {way}
    for n in range(700):
        g.tick()
        if not left and g.main("going"): left = n; g.keys = set()
        if noise and left and not pressed and n > left + 50: g.keys = {"b"}; pressed = n
        if pressed and n == pressed + 4: g.keys = set()
        if fault == "stuck": g.poke(old, was)
        writes = [(r, v) for _, r, v, _ in g.writes() if 0xFF10 <= r <= 0xFF25]
        if log is None and g.get("music_place") != was:
            log, at = [], sum(map(len, g.audio))
            if fault == "fault": g.poke(0xFF24, 0x11); writes = [w for w in writes if w[0] != 0xFF24]
        if log is not None:
            log.append(writes)
            if len(log) == (BAR if word == 5 else FRAMES): break
    return log, at, g.sound().astype(float).mean(axis=1)


def listen(a, at):
    """The longest hush within half a second of the change, in seconds, and the hardest edge at the change against the
    hardest that the two musics have by themselves"""
    rate = 48000; part = a[max(0, at - rate // 2):at + rate // 2]; win = rate // 100
    loud = np.array([np.sqrt((part[i:i + win] ** 2).mean()) for i in range(0, len(part) - win, win)])
    usual = np.median(loud[loud > 0]) if (loud > 0).any() else np.inf       # all of it silent is one long hush
    hush = longest = 0
    for quiet in loud < usual / 10: hush = hush + 1 if quiet else 0; longest = max(longest, hush)
    edge = np.abs(np.diff(a))
    return longest / 100, edge[max(0, at - 1600):at + 1600].max() / max(edge[at + 4800:].max(), edge[:at - 4800].max(), 1)


if __name__ == "__main__":
    rom, word, color = sys.argv[1], int(sys.argv[2]), "dmg" not in sys.argv
    fault = next((a for a in sys.argv if a in ("fault", "gap", "stuck")), "")
    first, bad = None, 0
    for way in ("right", "left"):
        for wait, noise in ((0, 0), (19, 0), (45, 1), (83, 1)):
            log, at, sound = arrive(rom, color, word, way, wait, noise, fault if first is not None or fault == "stuck" else "")
            before = (word + (-1 if way == "right" else 1)) % 7
            if log is None:
                same = MUSIC[before] == MUSIC[word]; bad += not same
                print(f"{NAMES[word]}: the music of {NAMES[before]} goes on{'' if same else ', and should not'}"); continue
            if fault == "gap": sound[max(0, at - 24000):at + 24000] = 0
            quiet, edge = listen(sound, at)
            if first is None: first = log
            only = lambda l: [[w for w in f if not (noise and w[0] <= 0xFF14)] for f in l]
            differ = [i for i, (a, b) in enumerate(zip(only(first), only(log))) if a != b]
            bad += bool(differ) or not quiet <= 0.25 or not edge <= 2
            print(f"{NAMES[word]:8} going {way:5} after {wait:2} {'with a noise' if noise else '            '} | hush {quiet:.2f} s | edge {edge:.2f} |",
                  f"differs on frame {differ[0]}: {only(first)[differ[0]]} {only(log)[differ[0]]}" if differ else "the same")
    print("PASS" if not bad else f"FAIL {bad}")
    sys.exit(bool(bad))
