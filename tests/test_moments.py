#!/usr/bin/env python3
"""Accents and endings on this computer, against rules written here: python3 tests/test_moments.py"""
import ctypes as C, random, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TIE, REST = 254, 255
NOTES, FRAMES, STEPS, LONG = 3, 5, 6, 4
ACCENTS = [[1, REST, 9], [2, 3, REST], [4, 5, 6], [7, TIE, 8], [REST, 9, 9], [10, 11, 12], [13, 14, 15], [16, 17, 18]]
ENDINGS = [[20, 21, TIE, 22, TIE, REST], [30, TIE, REST, 31, 32, 33], [REST, 40, 41, TIE, TIE, TIE]]


def build(source, long=LONG):
    d = Path(tempfile.mkdtemp())
    (d / "segwave_config.h").write_text(f"#define SEGWAVE_ACCENT_NOTES {NOTES}\n#define SEGWAVE_ACCENT_FRAMES {FRAMES}\n#define SEGWAVE_ENDING_NOTES {STEPS}\n#define SEGWAVE_ENDING_FRAMES {long}\n")
    table = lambda name, rows: f"const uint8_t {name}[][{len(rows[0])}] = {{" + ",".join("{" + ",".join(map(str, r)) + "}" for r in rows) + "};\n"
    (d / "m.c").write_text('#include "m.h"\n' + table("segwave_accents", ACCENTS) + table("segwave_endings", ENDINGS) + "void end(uint8_t a, uint8_t b) { SEGWAVE_ASK_ENDING(a, b); }\nvoid clear(void) { SEGWAVE_MOMENTS_CLEAR(); }\n")
    (d / "m.h").write_text(f'#include "{ROOT / "src/segwave_moments.h"}"\n')
    subprocess.run(["cc", "-shared", "-fPIC", "-Wall", "-Wextra", "-Werror", "-I", d, "-I", ROOT / "src", "-o", d / "s.so", d / "m.c", source], check=True, stderr=subprocess.PIPE, text=True)
    lib = C.CDLL(str(d / "s.so")); lib.segwave_moment.restype = C.c_uint8
    return lib, {n: C.c_uint8.in_dll(lib, f"segwave_{n}") for n in ("events", "accent", "ending", "ending_left")}


class Rules:
    """What should happen, a frame at a time: lists of notes to come, one a frame."""
    def __init__(self): self.events, self.accent, self.ending, self.bit = 0, [], None, 0

    def tick(self, taken):
        if self.ending == "over": return TIE
        if self.ending:
            which, left, notes = self.ending
            left -= 1; self.ending = (which, left, notes)
            if not which or left <= 0: return self.over()
            if notes is not None: return self.last()
        if not taken:
            if self.events:
                n = self.events.bit_length() - 1; self.events, self.bit = 0, 1 << n
                keys = ACCENTS[n]; keys = keys[:keys.index(REST)] if REST in keys else keys
                self.accent = [k for key in keys for k in [key] + [TIE] * (FRAMES - 1)]
                if REST in ACCENTS[n]: self.accent.append(None)
            if self.accent:
                note = self.accent.pop(0)
                if self.accent or note not in (TIE, None): return note      # an ending can begin on the frame an accent is over
        if not self.ending: return TIE
        if self.events or self.accent: return TIE
        self.ending = (self.ending[0], self.ending[1], [k for key in ENDINGS[self.ending[0] - 1] for k in [key] + [TIE] * (LONG - 1)])
        return self.last()

    def last(self):
        notes = self.ending[2]; note = notes.pop(0)
        if not notes: return self.over()
        return note

    def over(self): self.ending, self.events, self.accent = "over", 0, []; return REST

    @property
    def state(self): return 3 if self.ending == "over" else 0 if not self.ending else 1 if self.ending[2] is None else 2


def test(source=ROOT / "src/segwave_moments.c", runs=400, frames=400):
    lib, v = build(source); heard = [0] * 4
    for seed in range(runs):
        r = random.Random(seed); lib.clear(); rules, taken = Rules(), 0
        for f in range(frames):
            if r.random() < .06: x = r.randrange(1, 256) & r.randrange(1, 256); v["events"].value |= x; rules.events |= x
            if r.random() < .05: taken = r.randrange(2)
            if r.random() < .006 and rules.ending is None:
                which, left = r.randrange(4), r.choice((1, 2, 9, 60, 255)); lib.end(which, left); rules.ending = (which, left, None)
            if rules.ending == "over" and r.random() < .05: lib.clear(); rules = Rules()
            got, want = lib.segwave_moment(taken), rules.tick(taken)
            assert got == want, f"run {seed}, frame {f}: key {got}, not {want}"
            assert v["ending"].value == rules.state and v["events"].value == rules.events, (seed, f)
            assert bool(v["accent"].value) == bool(rules.accent) and (not rules.accent or v["accent"].value == rules.bit), (seed, f)
            heard[rules.state] += 1
    assert min(heard) > 500, heard
    return sum(heard)


FAULTS = {
    "the wrong event first": ("for (bit = 0x80u; !(note & bit); bit >>= 1u) --segwave_moment_row;", "for (bit = 1u, segwave_moment_row = 0u; !(note & bit); bit <<= 1u) ++segwave_moment_row;"),
    "events that stay": ("            segwave_events = 0u;\n", ""),
    "an accent over an effect": ("if (!taken) {", "if (taken != 2u) {"),
    "an accent that lets the ending in": ("if (segwave_events || segwave_accent) return SEGWAVE_TIE;", ""),
    "an ending that never gives up": ("|| !--segwave_ending_left)", "|| 0)"),
    "an ending that never ends": ("if (++segwave_moment_note == SEGWAVE_ENDING_NOTES) goto ended;", "if (segwave_moment_note != SEGWAVE_ENDING_NOTES - 1u) ++segwave_moment_note;"),
    "an ending that starts in its middle": ("    segwave_ending = SEGWAVE_PLAYING;\n    segwave_moment_note = segwave_moment_frame = 0u;\n", "    segwave_ending = SEGWAVE_PLAYING;\n    segwave_moment_frame = 0u;\n"),
    "a rest that doesn't end an accent": ("{ segwave_accent = 0u; note = SEGWAVE_TIE; }", "note = SEGWAVE_TIE;"),
}

def short():
    """Notes of one frame would leave out the last one, so the build refuses them; with two frames all of them are heard."""
    try: build(ROOT / "src/segwave_moments.c", 1)
    except subprocess.CalledProcessError as e: assert "SEGWAVE_ENDING_FRAMES has to be 2 or more" in e.stderr
    else: sys.exit("an ending with notes of one frame was not refused")
    lib, v = build(ROOT / "src/segwave_moments.c", 2)
    lib.end(3, 60)
    assert [lib.segwave_moment(0) for _ in range(13)] == [REST, TIE, 40, TIE, 41] + [TIE] * 6 + [REST, TIE], "an ending with notes of two frames"


if __name__ == "__main__":
    short()
    frames = test()
    code = (ROOT / "src/segwave_moments.c").read_text()
    for name, (a, b) in FAULTS.items():
        assert code.count(a) == 1, name
        p = Path(tempfile.mkdtemp()) / "m2.c"; p.write_text(code.replace(a, b))
        try: test(p)
        except AssertionError: continue
        sys.exit(f"the check missed: {name}")
    print(f"moments: {frames} frames of events, effects and endings; {len(FAULTS)} faults put in on purpose, each caught")
