#!/usr/bin/env python3
"""The band, on the computer and in its example's ROM: python3 tests/test_band.py [host|dmg|cgb|faults]

The harmony it is held to is written here as note names, and not read from the band's tables."""
import os, random, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM = ROOT / "example/band/build/band.gb"
NOTE = {n: i for i, n in enumerate("C Db D Eb E F Gb G Ab A Bb B".split())}
SCALES = ["C D E G A", "C D E F G A B", "C D Eb F G Ab Bb", "C D Eb F G A Bb", "C Eb F Gb G Bb"]
BASS = ["C G A E C G D G A E C D C G D C", "C E F G A F C G F G E A F G C C",
        "C Bb Ab G C F Ab Bb Ab Eb F G C Bb G C", "C F C Bb C F G F Eb F C Bb C F Bb C",
        "C F C C F F C C G F C G C F G C"]
BLUES = 4
LONG, SHORT = 7, 5


def note(period):
    """A pulse period's note, as semitones above C, and it has to be in tune."""
    import math
    exact = 12 * math.log2(131072 / (2048 - period) / 261.6256)
    assert abs(exact - round(exact)) < .2, f"period {period} is out of tune"
    return round(exact)


def build(root=ROOT):
    out = Path(tempfile.mkdtemp()) / "band"
    subprocess.run(["g++", "-w", f"-I{root}/tests/host", f"-I{root}/src", str(root / "tests/host/band.cpp"), "-o", str(out)], check=True)
    return out


def run(program, frames, commands=(), busy=0):
    """{frame: [(register, value)]} and {frame: [style, voices, bar, step, frame of it, coming]}"""
    text = "".join(f"{f} {c}\n" for f, c in sorted(commands)) + f"{frames} q\n"
    lines = subprocess.run([program, str(busy)], input=text, capture_output=True, text=True, check=True).stdout.split("\n")
    writes, now = {}, {}
    for line in filter(None, lines):
        f, what, *rest = line.split()
        if what == "now": now[int(f)] = [int(x) for x in rest]
        else: writes.setdefault(int(f), []).append((int(what, 16), int(rest[0])))
    return writes, now


def struck(writes, high, low):
    """The periods a channel was given with a trigger, by frame."""
    out, period = {}, 0
    for f in sorted(writes):
        for r, v in writes[f]:
            if r == low: period = period & 0x700 | v
            if r == high:
                period = period & 0xFF | (v & 7) << 8
                if v & 0x80 and period: out[f] = period
    return out


def harmony(program):
    """Every style for 128 bars: the right scale, bass line, thirds, cadences, and beat."""
    seen = set()
    for style in range(5):
        frames, first = 96 * 128, 97
        w, now = run(program, frames, [(0, f"s {style} 0")])
        scale, line = {NOTE[n] for n in SCALES[style].split()}, [NOTE[n] for n in BASS[style].split()]
        starts = [f for f in now if now[f][4] == 1 or f == 1]
        # state is read after the tick, so a frame number of 1 is a step's first frame
        steps = [f for f in sorted(now) if now[f][4] == 1]
        assert {b - a for a, b in zip(steps, steps[1:])} == {LONG, SHORT} and all(b - a == (SHORT if now[a][3] & 1 else LONG) for a, b in zip(steps, steps[1:])), "the swing"
        bar_of = {f: ((f - 1) // 96) for f in now}
        w[0] = []
        chord = {f: p for f, p in struck(w, 0xFF14, 0xFF13).items() if f}
        melody = {f: p for f, p in struck(w, 0xFF19, 0xFF18).items() if f}
        bass, period = {}, 0
        for f in sorted(w):
            for r, v in w[f]:
                if r == 0xFF1D: period = period & 0x700 | v
                if r == 0xFF1E: period = period & 0xFF | (v & 7) << 8
            if period and period != 1040 or f % 96 == 60: bass[(f - 1) // 96] = note(period)
        for bar in range(1, 127): assert bass[bar] % 12 == line[bar % 16], (style, bar, bass[bar])
        for f, p in {**chord, **melody}.items(): assert note(p) % 12 in scale, (style, f, p)
        assert bool(chord) == (style != BLUES)
        for f, p in chord.items():
            gap = (note(p) - line[bar_of[f] % 16]) % 12
            keys = sorted(scale); at = keys.index(line[bar_of[f] % 16])
            assert (keys[at] + gap) % 12 == keys[(at + 2) % len(keys)], (style, f)
            assert not now[f][3] & 1, "a chord off the eighths"
        if style != BLUES:
            for bar in range(3, 127, 4):
                last = max(f for f in melody if bar_of[f] == bar)
                assert note(melody[last]) % 12 == line[bar % 16], f"style {style} bar {bar}: the cadence doesn't come home"
        kicks = [f for f in w if (0xFF1D, 16) in w[f] and (0xFF1E, 0x84) in w[f]]
        assert kicks and all(not now[f][3] & 1 for f in kicks), "a kick off the eighths"
        blocks = {tuple((f - s, *x) for f in range(s, s + 1536) for x in w.get(f, ())) for s in range(1, frames, 1536)}
        assert len(blocks) == 8, "it loops"
        tunes = {tuple((f - s, melody[f]) for f in range(s, s + 1536) if f in melody) for s in range(1, frames, 1536)}
        assert len(tunes) > 5, "the melody loops"
        seen |= blocks
    assert len(seen) == 40
    return "five styles of 128 bars, all in their scale, on their bass line and in time, and none repeats"


def schedule(program, seeds=range(8), frames=12000):
    """Random asks for styles and voices: each on its boundary, a fill only before a style, silent voices silent."""
    styles = fills = 0
    for seed in seeds:
        r = random.Random(seed); asks, f = [], 20
        while f < frames - 100:
            asks.append((f, *((("s", r.randrange(5)) if r.random() < .5 else ("v", r.randrange(4)))), r.choice((3, 15, 63))))
            f += r.choice((1, 10, 60, 300, 900))
        w, now = run(program, frames, [(f, f"{k} {v} {when}") for f, k, v, when in asks])
        playing, want = {"s": 0, "v": 3}, {"s": (0, 0), "v": (3, 0)}
        position = sounding = 0
        at = {}
        for f, k, v, when in asks: at.setdefault(f + 1, []).append((k, v, when))
        for f in range(1, frames):
            for k, v, when in at.get(f, ()): want[k] = (v, when)
            if now[f][4] == 1:
                before = dict(playing)
                position = (now[f - 1][2] & 3) * 16 + now[f - 1][3] if f > 1 else 0
                for k in "sv":
                    v, when = want[k]
                    if playing[k] != v and not position & when: playing[k] = v if k == "s" else playing[k] + (1 if v > playing[k] else -1)
                if playing["s"] != before["s"]: styles += 1
                if not now[f][3]:
                    if playing["s"] != sounding: assert now[f][2] == 0, f"seed {seed} frame {f}: a new style starts in bar {now[f][2]}"
                    sounding = playing["s"]
            assert now[f][:2] == [playing["s"], playing["v"]], (seed, f, now[f], playing)
        noise = {f: [v for r_, v in w[f] if r_ == 0xFF21][0] for f in w if f and any(r_ == 0xFF21 for r_, _ in w[f])}
        for f in range(2, frames):
            if now[f][4] != 1: continue
            fill = now[f][5] & 1 and now[f][3] & 8 and now[f][1]
            if fill: assert noise.get(f) == ((now[f][3] & 7) + 1) * 16 + 1, (seed, f, noise.get(f)); fills += 1
            if not now[f][1]: assert f not in noise
            if now[f][1] < 3: assert not any(r_ == 0xFF19 and v & 128 for r_, v in w.get(f, ())), "a silent melody plays"
            if now[f][1] < 2: assert not any(r_ == 0xFF14 and v & 128 for r_, v in w.get(f, ())), "a silent chord plays"
    assert styles > 30 and fills > 60, (styles, fills)
    return f"{styles} style changes on their boundaries and {fills} fill steps while one waits"


def effects(program, frames=6000):
    """An effect's channel is left alone, and the bass comes back after it."""
    control, _ = run(program, frames)
    registers = {1: range(0xFF10, 0xFF15), 2: range(0xFF16, 0xFF1A), 4: (*range(0xFF1A, 0xFF1F), *range(0xFF30, 0xFF40)), 8: range(0xFF20, 0xFF24)}
    for bit, own in registers.items():
        cmds, spans = [], []
        for f in range(50, frames - 100, 97): cmds += [(f, f"b {bit}"), (f + 30, "b 0")]; spans.append((f + 1, f + 30))
        w, _ = run(program, frames, cmds)
        for a, b in spans:
            assert not any(r in own for f in range(a, b + 1) for r, _ in w.get(f, ())), f"channel {bit} written under an effect"
            if bit == 4: assert (0xFF1E, ) and any(r == 0xFF1E and v & 0x80 for r, v in w.get(b + 1, ())), "the bass stays away"
        pick = lambda w: {f: x for f in w if (x := [y for y in w[f] if y[0] not in own])}
        assert pick(w) == pick(control), f"an effect on {bit} changed another channel"
    return "effects on each channel: untouched under them, and the others go on the same"


def waves(program, frames=1500):
    """The wave channel's sound: loaded with the first tick, never under an effect, and again after one, however short it was."""
    ram = range(0xFF30, 0xFF40); saw = [(0xFF30 + i, i * 17) for i in range(16)]
    loads = lambda w: [f for f in sorted(w) if any(r in ram for r, _ in w[f])]
    control, _ = run(program, frames)
    assert loads(control) == [1] and [x for x in control[1] if x[0] in ram] == saw, loads(control)
    w, _ = run(program, frames, [(40, "b 0")], busy=4)
    assert loads(w) == [41] and not any(0xFF1A <= r < 0xFF1F for f in range(41) for r, _ in w.get(f, ())), "a start under an effect writes to its channel"
    assert [x for x in w[41] if x[0] in ram] == saw and any(r == 0xFF1E and v & 0x80 for r, v in w[41]), "the bass doesn't follow the wave"
    for at in range(30, 700, 13):
        w, _ = run(program, at + 40, [(at, "w")])
        assert loads(w) == [1, at + 1], f"an effect between two ticks at {at}: {loads(w)}"
        i = [r for r, _ in w[at + 1]]; assert any(r == 0xFF1E and v & 0x80 for r, v in w[at + 1][len(i) - 1 - i[::-1].index(0xFF3F):]), "the bass stays away"
    return "the wave is back after an effect of any length, and isn't touched under one"


def gaps(program, frames=6000):
    """Calls that come late: the music is where it would have been, and short gaps lose no note."""
    control, now = run(program, frames)
    for gap in (2, 3, 4, 9, 40, 200):
        r = random.Random(gap); cmds, f = [], 30
        spans = []
        while f + gap < frames - 50: cmds.append((f, f"g {gap}")); spans.append((f + 1, f + gap)); f += gap + r.randrange(1, 150)
        w, n = run(program, frames, cmds)
        inside = {f for a, b in spans for f in range(a, b + 1)}
        assert all(n[f] == now[f] for f in n if f not in inside), f"gaps of {gap} move the beat"
        plays = lambda w, fs: sorted((r, v) for f in fs for r, v in w.get(f, ()) if r in (0xFF14, 0xFF19, 0xFF23) and v & 128)
        for a, b in spans:
            if gap <= 3: assert plays(w, range(a, b + 1)) == plays(control, range(a, b + 1)), f"a gap of {gap} at {a} lost a note"
            else: assert len(plays(w, range(a, b + 1))) <= 3, f"a gap of {gap} at {a} plays its notes in a heap"
        after = [f for f in range(1, frames) if f not in inside]
        pulse = lambda w: {f: [x for x in w.get(f, ()) if x[0] < 0xFF1A] for f in after}
        assert pulse(w) == pulse(control), f"gaps of {gap} change what follows"
    return "gaps of 2 to 200 frames: the beat never moves, and up to 3 lose no note"


def rom(program, color, frames=5000):
    """The same asks in the ROM: every write on the same frame as on the computer."""
    import gb
    g = gb.Game(ROM, color=color, bounce=False)
    start = []
    while not any(reg == 0xFF1E for _, reg, _, _ in start): g.tick(); start += g.writes(); assert g.frames < 300
    r = random.Random(5); asks = []
    for f in range(g.frames + 5, frames, 130): asks.append((f, *r.choice((("s", r.randrange(5)), ("v", r.randrange(4)))), r.choice((3, 15, 63))))
    first = next(f for f, reg, _, _ in start if reg == 0xFF1E)           # the first kick, on the first step
    shift = first - 1
    g.writes(); track, low = [], g.low(True)
    g.sym["_music"] = g.sym["Fmain$music$0$0"]; i = g.watch("music"); most = 0; before = g.spent(i); began = g.frames
    todo = {f: (k, v, w) for f, k, v, w in asks}
    while g.frames < frames:
        if g.frames in todo:
            k, v, w = todo[g.frames]; a = g.at("segwave") + (0 if k == "s" else 3); g.poke(a + 1, v); g.poke(a + 2, w)
        t = g.spent(i)["total"]; g.tick(); most = max(most, g.spent(i)["total"] - t)
    after = g.spent(i); g.check_text()
    want, _ = run(program, frames - shift, [(f - shift, f"{k} {v} {w}") for f, k, v, w in asks])
    got = {}
    for f, reg, v, _ in g.writes(): got.setdefault(f, []).append((reg, v))
    heard = 0
    for f in range(began + 1, frames):
        a, b = got.get(f, []), want.get(f - shift, [])
        assert a == b, f"frame {f}: {a}, not {b}"
        heard += len(a)
    mean = (after["total"] - before["total"]) / (g.frames - began)
    return f"{'Color' if color else 'original'}: {heard} writes in {frames - began} frames, all as on the computer; {gb.ms(mean):.3f} ms a frame, {gb.ms(most):.3f} at most; lowest stack {g.low():04X}"


CHECKS = (harmony, schedule, effects, waves, gaps)
FAULTS = {
    "a straight clock": ("segwave_driver.h", "? SEGWAVE_SHORT : SEGWAVE_LONG", "? 6u : 6u"),
    "a chord a key too low": ("segwave_band.h", "(root + 2u)", "(root + 1u)"),
    "a cadence that is a phrase": ("segwave_band.h", "(bar & 3u) == 3u ? style->cadences", "0 ? style->cadences"),
    "a plan drawn once": ("segwave_band.h", "    if (!bar) {\n        segwave_plan", "    if (!bar && !segwave_plan[0]) {\n        segwave_plan"),
    "a fill that doesn't grow": ("segwave_band.h", "((segwave_at & 7u) + 1u)", "4u"),
    "a drum over an effect": ("segwave_band.h", "    if (busy & SEGWAVE_NOISE) return;\n", ""),
    "a bass over an effect": ("segwave_driver.h", "|| (busy & SEGWAVE_WAVE)) { segwave_bass_on = 0u; return; }", ") { segwave_bass_on = 0u; return; }"),
    "a bass that doesn't come back": ("segwave_band.h", "segwave_bass_on = segwave_thump_left = 0u;", "segwave_thump_left = 0u;"),
    "a wave put in under an effect": ("segwave_band.h", "    segwave_wave_lost = 1u;\n    segwave_silence(busy);", "    segwave_wave(segwave_saw);\n    segwave_silence(busy);"),
    "a wave that isn't put back": ("segwave_band.h", "    if (busy & SEGWAVE_WAVE) segwave_wave_lost = 1u;\n    else if (", "    if ("),
    "missed frames forgotten": ("segwave_band.h", "    while (frames) {\n        --frames;", "    frames = 1u;\n    while (frames) {\n        --frames;"),
    "missed steps in a heap": ("segwave_band.h", "if (late || !frames)", "if (1)"),
    "missed steps lost": ("segwave_band.h", "if (late || !frames)", "if (!frames)"),
    "a style that starts in the middle of its line": ("segwave_band.h", "        segwave_bar = 0u;\n", ""),
}


def parts():
    """A game that takes the band's parts builds without the scheduler's files, and the whole band builds with a game's own keys."""
    d = Path(tempfile.mkdtemp())
    for f in ("driver", "band", "styles", "scales", "version"): shutil.copy(ROOT / f"src/segwave_{f}.h", d)
    (d / "segwave_config.h").write_text("#define SEGWAVE_BAND_PARTS\n")
    (d / "music.c").write_text('#include <gb/gb.h>\n#include "segwave_band.h"\nvoid bar(void) { segwave_harmony(SEGWAVE_ROOT(0u), 0u); }\n')
    subprocess.run([os.environ.get("GBDK_HOME", "/opt/gbdk/") + "bin/lcc", f"-I{d}", "-c", "-o", d / "music.o", d / "music.c"], check=True, capture_output=True)
    d = Path(tempfile.mkdtemp())
    (d / "segwave_config.h").write_text("#define SEGWAVE_KEY(key) own_key(key)\n#define SEGWAVE_ROOT(bar) own_root(bar)\n#include <stdint.h>\nuint16_t own_key(uint8_t key);\nuint8_t own_root(uint8_t bar);\n")
    (d / "music.c").write_text('#include <gb/gb.h>\n#include "segwave_band.h"\nuint16_t own_key(uint8_t key) { return 1000u + segwave_scale + key; }\nuint8_t own_root(uint8_t bar) { return bar; }\n'
                              'void main(void) { segwave_band_start(0u); for (;;) { segwave_band_tick(1u, 0u); vsync(); } }\n')
    subprocess.run([os.environ.get("GBDK_HOME", "/opt/gbdk/") + "bin/lcc", f"-I{d}", f"-I{ROOT / 'src'}", "-o", d / "own.gb", d / "music.c", ROOT / "src/segwave.c"], check=True, capture_output=True)
    return "the band's parts build without the scheduler, and the whole band with a game's own keys"


def faults():
    missed = []
    for name, (file, a, b) in FAULTS.items():
        d = Path(tempfile.mkdtemp())
        for part in ("src", "tests/host"): shutil.copytree(ROOT / part, d / part)
        text = (d / "src" / file).read_text(); assert text.count(a) == 1, name
        (d / "src" / file).write_text(text.replace(a, b))
        program, why = build(d), None
        for check in CHECKS:
            try: check(program)
            except (AssertionError, ValueError, KeyError) as e: why = f"{check.__name__}: {str(e)[:90]}"; break
        print(f"{'caught' if why else 'MISSED'}: {name}: {why}")
        if not why: missed.append(name)
    return missed


if __name__ == "__main__":
    which = sys.argv[1:] or ["host", "cgb", "dmg"]
    if which == ["faults"]: sys.exit(bool(faults()))
    program = build()
    if "host" in which:
        for check in CHECKS: print("PASS", check(program))
        print("PASS", parts())
    for kind in ("cgb", "dmg"):
        if kind in which: print("PASS", rom(program, kind == "cgb"))
