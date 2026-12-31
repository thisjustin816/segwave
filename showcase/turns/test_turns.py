#!/usr/bin/env python3
"""python3 test_turns.py [faults]: the band and a hUGETracker song take turns in one ROM, in Press Any's emulator.

Each player has to sound after the other just as it does when it starts from silence: the same writes to the sound
registers on the same frames, the same wave in the wave channel, and nothing of the last player left. Every start is compared with
the same start from silence, with the same sound effect holding the same channel."""
import random, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tests"))
import ctypes
from gb import Game, lib
lib.sw_io.restype, lib.sw_io.argtypes = ctypes.c_uint8, [ctypes.c_void_p, ctypes.c_uint8]
NOBODY, BAND, SONG, SPARSE = 0, 1, 2, 3
NAMES = {BAND: "band", SONG: "song", SPARSE: "sparse song"}
FRAMES = 500
WAVE = range(0x30, 0x40)


def build(out="obj", defines=""):
    subprocess.run(["make", "-s", f"OUT={out}", f"DEFINES={defines}", "GBDK_HOME=/opt/gbdk/"], cwd=HERE, check=True, capture_output=True)
    return HERE / out / "turns.gb"


class Run:
    def __init__(self, rom, color):
        self.g = Game(rom, color=color, bounce=False)
        while not self.g.get("ready"): self.g.tick()
        self.g.tick(4)
        self.boot = self.g.state()

    def fresh(self): self.g.load(self.boot); self.g.writes()
    def put(self, name, v): self.g.poke(self.g.at(name), v)

    def follow(self, frames, each=None):
        """Per frame: the writes, and the wave channel's memory as the last write left it."""
        rows = []
        for f in range(frames):
            if each: each(f)
            self.g.tick()
            w = [(r, v) for _, r, v, _ in self.g.writes()]
            rows.append((w, bytes(lib.sw_io(self.g.sb, a) for a in WAVE)))
        return rows

    def hold(self, channel, frames):
        """A sound effect takes a channel, plays on it, and writes a wave of its own if it is the wave channel."""
        g = self.g
        self.put("hUGE_mute_mask", 1 << channel); self.put("effect_channel", 1 << channel); self.put("effect", frames)
        if channel == 2:
            g.poke(0xFF1A, 0)
            for a in WAVE: g.poke(0xFF00 + a, 0xF0)
            g.poke(0xFF1A, 0x80); g.poke(0xFF1C, 0x20); g.poke(0xFF1D, 0x00); g.poke(0xFF1E, 0x87)
        else:
            base = (0xFF10, 0xFF15, None, 0xFF1F)[channel]
            if channel == 0: g.poke(base, 0)
            g.poke(base + 1, 0x80); g.poke(base + 2, 0xF3); g.poke(base + 3, 0x40); g.poke(base + 4, 0x86)


LEVELS = {0xFF12: 0, 0xFF17: 1, 0xFF1C: 2, 0xFF21: 3}


def compare(want, got, busy, what):
    heard = False                   # the wave channel's memory matters from its first note
    for f, ((a, wave_a), (b, wave_b)) in enumerate(zip(want, got)):
        heard = heard or any(r == 0xFF1E and v & 0x80 for r, v in b)
        assert a == b, f"{what}: frame {f} after the change writes {[(hex(r), hex(v)) for r, v in b]}, not {[(hex(r), hex(v)) for r, v in a]}"
        assert not heard or wave_a == wave_b, f"{what}: frame {f} has the wave {wave_b.hex()}, not {wave_a.hex()}"
    first = dict(got[0][0])
    for reg, channel in LEVELS.items():
        assert reg in first or channel == busy, f"{what}: the last player still has channel {channel}"
    assert first.get(0xFF25) is not None and first.get(0xFF24) is not None, f"{what}: the mixer is left as it was"


def check(rom, color, tries=20, seed=1):
    run, r, turns = Run(rom, color), random.Random(seed), 0
    control = {}
    for t in range(tries):
        channel = r.choice((None, None, 0, 1, 2, 3)) if t else None
        left = r.randrange(2, 40)
        after = (SONG, BAND, SPARSE, BAND)[t & 3]
        before = r.choice((SONG, SPARSE)) if after == BAND else BAND
        def effect():
            if channel is not None: run.hold(channel, left)
        key = (after, channel, left if channel is not None else 0)
        if key not in control:
            run.fresh(); effect(); run.put("wanted", after); control[key] = run.follow(FRAMES)
        run.fresh()
        run.put("wanted", before)
        n, at = r.choice((r.randrange(5, 120), r.randrange(120, 600))), r.randrange(0, 400)
        asks = {r.randrange(n): (r.choice((0, 1) if before != BAND else (2, 3)), r.randrange(4), r.choice((3, 15, 63))) for _ in range(6)}
        def act(f):
            if f in asks:                                   # leave with changes made and changes waiting
                part, value, when = asks[f]; a = run.g.at("segwave") + 3 * part
                run.g.poke(a + 2, 255); run.g.poke(a + 1, value); run.g.poke(a + 2, when)
            if before == SONG and t & 1 and r.random() < .5 and f == max(0, n - 50): run.put("jingle", 1)      # or during a jingle
        run.follow(n, act)
        for part, value in enumerate((0, 0, 0, 3)):         # what the game asks of the next player
            a = run.g.at("segwave") + 3 * part; run.g.poke(a + 1, value)
        effect(); run.put("wanted", after)
        got = run.follow(FRAMES)
        compare(control[key], got, channel, f"{'Color' if color else 'original'}, try {t}, {NAMES[before]} for {n} frames then {NAMES[after]}, effect on {channel} for {left}")
        turns += 1
    run.g.close()
    return turns


FAULTS = {"FAULT_RING": "the last player's notes ring on", "FAULT_MIXER": "the mixer is left as it was"}

def job(args):
    what, name, color = args
    try:
        if what == "check": return f"{'Color' if color else 'original'}: {check(HERE / name / 'turns.gb', color)} changes of player play as a start from silence"
        check(HERE / name / "turns.gb", color, tries=8)
    except AssertionError as e:
        if what == "fault": return "caught: " + str(e)[:170]
        raise
    raise AssertionError(f"not caught: {name}")


if __name__ == "__main__":
    from multiprocessing import Pool
    build(); jobs = [("check", "obj", color) for color in (True, False)]
    if "faults" in sys.argv:
        for name in FAULTS: build("obj-" + name, "-D" + name); jobs.append(("fault", "obj-" + name, True))
    with Pool(len(jobs)) as pool:
        for line in pool.imap(job, jobs): print(line, flush=True)
