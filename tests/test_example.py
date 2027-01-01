#!/usr/bin/env python3
"""The example's ROM in SameBoy, on both kinds of Game Boy: python3 tests/test_example.py [dmg|cgb|faults|6.1.3]"""
import hashlib, http.client, io, random, sys, urllib.request, zipfile
from pathlib import Path
import gb, checks, huge_checks

ROM = Path(__file__).resolve().parent.parent / "example/build/segwave.gb"


class Port(huge_checks.Port):
    fill = (3,)


def wave(p):
    """An effect that writes its own wave while it has the wave channel: the song's is back with its first note."""
    g = p.g; g.load(p.state0)
    read = lambda: [g.peek(0xFF30 + i) for i in range(16)]
    mute = g.at("hUGE_mute_mask")
    g.poke(mute, 4); g.tick(3); g.poke(0xFF1A, 0); before = read()      # it can be read only while the channel is off
    for i in range(16): g.poke(0xFF30 + i, 0xA5)
    g.tick(20); assert read() == [0xA5] * 16
    g.poke(mute, 0); g.writes()
    for _ in range(300):
        g.tick()
        if any(r == 0xFF1E and v & 0x80 for _, r, v, _ in g.writes()): break
    else: raise AssertionError("no note after the effect")
    g.poke(0xFF1A, 0)
    assert read() == before, "the effect's wave plays on"
    # One that has the channel between two ticks only, and says so with hUGEDriver's own hUGE_reset_wave()
    g.load(p.state0); g.poke(0xFF1A, 0)
    for i in range(16): g.poke(0xFF30 + i, 0xA5)
    g.poke(g.at("hUGE_current_wave"), 100); g.writes()
    for _ in range(300):
        g.tick()
        if any(r == 0xFF1E and v & 0x80 for _, r, v, _ in g.writes()): break
    g.poke(0xFF1A, 0)
    assert read() == before, "a short effect's wave plays on"
    return "an effect's own wave is gone by the song's next note, also after one between two ticks"


def alone(rom, color):
    """A song with no melodies of its own goes on as it was while the game asks for some."""
    heard = []
    for asks in (False, True):
        g = gb.Game(rom, color=color, bounce=False, slot=1); at = g.sym["_theme"]; r = random.Random(4)
        for i in (2, 3, 6, 7): gb.lib.sw_patch(g.sb, at >> 16, (at & 0xFFFF) + i, 0)     # no melodies and no fill
        g.stub("segwave_near"); g.tick(200); g.writes()
        for f in range(1200):
            if asks and f % 37 == 0: g.poke(g.at("segwave") + 1, r.randrange(4)); g.poke(g.at("segwave") + 2, r.choice((0, 3, 15)))
            g.tick()
        assert not asks or g.get("segwave", 1, 0) or g.get("segwave", 1, 1), "nothing was asked for"
        heard.append([w[:3] for w in g.writes()])
    assert len(heard[0]) > 500 and heard[0] == heard[1], "a song without melodies was cut into"
    return f"a song without melodies plays the same {len(heard[0])} writes whatever is asked for"


def effects(p, frames=2400, seed=1):
    """Effects over the melody's channel while cues change: until an effect ends, nothing else
    writes to its channel, and the beat never moves."""
    control, _ = p.play(frames)
    r = random.Random(seed)
    acts = {f: r.choice("ec") for f in range(5, frames - 200, 23)}
    during = []
    def act(f):
        a = acts.get(f)
        if a == "e": p.g.keys = {"start"}
        else: p.g.keys = set()
        if a == "c": p.ask(r.randrange(4), r.choice((0, 3, 15)))
        during.append(p.g.get("main.effect"))
    track, writes = p.play(frames, act)
    p.g.keys = set()
    assert all(a[0] == b[0] for a, b in zip(track, control)), "the beat moved"
    by_frame = {}
    for f, r_, v in writes:
        if checks.CHANNEL.get(r_) == 1: by_frame.setdefault(f, []).append((r_, v))
    blocked = [f for f in range(1, frames - 1) if during[f] > 1 and during[f - 1] == during[f] + 1]
    # A frame inside an effect has only the effect's own four writes, if any
    for f in blocked: assert all(v in (0x80, 0xF3, 0x00, 0x87) for _, v in by_frame.get(f, ())) and len(by_frame.get(f, ())) in (0, 4), (f, by_frame[f])
    changes = sum(a[1][0] != b[1][0] for a, b in zip(track, track[1:]))
    hidden = sum(track[f][1][0] != track[f - 1][1][0] for f in blocked)
    assert blocked and hidden, "no melody changed under an effect"
    return f"{len(blocked)} frames of effects, {changes} melody changes, {hidden} of them under an effect"


def walk(g):
    """Left and right for real, and a rock back and forth over each edge."""
    seen = []
    for _ in range(300):
        g.keys = {"right"}; g.tick(); seen.append(g.get("segwave", 1, 3))
    assert seen[-1] == 3 and all(0 <= b - a <= 1 for a, b in zip(seen, seen[1:])), seen
    rocks = 0
    for _ in range(12):
        g.keys = {"left"}; g.tick(10); lv = []
        for i in range(120): g.keys = {("left", "right")[i // 6 % 2]}; g.tick(); lv.append(g.get("segwave", 1, 3))
        rocks = max(rocks, sum(a != b for a, b in zip(lv, lv[1:])))
    g.keys = set()
    assert rocks <= 3 and lv[-1] < 3, (rocks, lv[-1])
    return f"rocking in 12 places changed the level {rocks} times at most"


def cost(g, state):
    g.load(state); tick, own = g.watch("segwave_huge_tick"), g.watch("hUGE_dosound")
    a = [g.spent(i) for i in (tick, own)]
    g.low(True); r = random.Random(2); n = 1792; most = 0
    for f in range(n):
        if f % 40 == 0: g.poke(g.at("segwave") + 1, r.randrange(4)); g.poke(g.at("segwave") + 2, r.choice((3, 63))); g.poke(g.at("segwave") + 4, r.randrange(4))
        x = [g.spent(i)["total"] for i in (tick, own)]; g.tick(); y = [g.spent(i)["total"] for i in (tick, own)]
        most = max(most, (y[0] - x[0]) - (y[1] - x[1]))
    b = [g.spent(i) for i in (tick, own)]
    t, o = ((y["total"] - x["total"]) / n for x, y in zip(a, b))
    return f"SegWave takes {gb.ms(t - o):.4f} ms a frame and {gb.ms(most):.4f} ms at most, on top of the driver's {gb.ms(o):.4f}; lowest stack {g.low():04X}"


def test(rom, color, quick=False):
    g = gb.Game(rom, color=color, bounce=False); g.tick(200); g.check_text()
    lines = [walk(g)] if not quick else []
    g = gb.Game(rom, color=color, bounce=False); g.tick(200)
    g.stub("segwave_near"); g.poke(g.at("segwave") + 4, 3); g.tick(60)
    p = Port(g, g.state())
    lines += [huge_checks.check_schedule(p, 1700, range(2 if quick else 4), extra=(0,), hushed=(0xFF17,)), huge_checks.check_schedule(p, 1700, range(2), layer=False, hushed=(0xFF17,))]
    def jingle(g): g.keys = {"b"}
    lines.append(huge_checks.check_jingle(p, jingle, 96, range(4 if quick else 12)))
    lines.append(effects(p)); lines.append(wave(p)); lines.append(alone(rom, color))
    if not quick: lines.append(cost(g, p.state0))
    return lines


PORT, CORE = "ports/hugedriver/segwave_huge.c", "src/segwave.c"
FAULTS = {
    "a melody that waits for the pattern's end": (PORT, "        DRIVER->patterns[SEGWAVE_MELODY_CHANNEL] = lane[DRIVER->order >> 1];\n", ""),
    "an old note that rings on": (PORT, "if (changed & MELODY && playing->melodies) hush();", ""),
    "a cut in a song without melodies": (PORT, "if (changed & MELODY && playing->melodies) hush();", "if (changed & MELODY) hush();"),
    "a hush over an effect": (PORT, "    if (hUGE_mute_mask & 1u << SEGWAVE_MELODY_CHANNEL) return;\n", ""),
    "a song that waits for its jingle": (PORT, "        if (++tick == tempo) {", "        if (0) {"),
    "a jingle asked for twice": (PORT, "if (!away) {", "{"),
    "an order that never wraps": (PORT, "if (order == length) order = 0u;", ""),
    "a change on any step": (CORE, "!(position & p->when)", "1"),
    "a wave that isn't put back": (PORT, "hUGE_reset_wave();", ";"),
    "a fill that never ends": (PORT, "else if (fill) DRIVER", "else if (0) DRIVER"),
    "no fill": (PORT, "= playing->fill;", "= DRIVER->patterns[SEGWAVE_FILL_CHANNEL];"),
}


def variant(edits, files={}):
    """A build of the example with (file, old, new) put in, and whole files in place of its own."""
    import shutil, subprocess, tempfile
    root, d = ROM.parent.parent.parent, Path(tempfile.mkdtemp())
    for part in ("src", "ports", "vendor", "example"): shutil.copytree(root / part, d / part, ignore=shutil.ignore_patterns("obj", "build"))
    for file, a, b in edits:
        text = (d / file).read_text(); assert a in text, (file, a)
        (d / file).write_text(text.replace(a, b, 1))
    for file, data in files.items(): assert (d / file).exists(), file; (d / file).write_bytes(data)
    subprocess.run(["make", "-C", d / "example"], check=True, capture_output=True)
    return d / "example/build/segwave.gb"


SHORT_LEAD = ("example/src/segwave_config.h", "#define SEGWAVE_CALL NONBANKED", "#define SEGWAVE_CALL NONBANKED\n#define SEGWAVE_LEAD 8u")


def short_fill(rom):
    """Half a bar's warning, so that a fill also ends in the middle of a pattern, where the song's drums have to come back."""
    g = gb.Game(rom, bounce=False); g.tick(200)
    g.stub("segwave_near"); g.poke(g.at("segwave") + 4, 3); g.tick(60)
    p = Port(g, g.state()); p.lead = 8
    return "half a bar's warning: " + huge_checks.check_schedule(p, 1700, range(3), layer=False, hushed=(0xFF17,))


RELEASE = "https://github.com/SuperDisk/hUGEDriver/releases/download/v6.1.3/hUGEDriver-6.1.3.zip"
RELEASE_SHA256 = "587f108681d49104349d8f9ea4db4be5fbeca70b09d66a3037db767b2e1c2c82"


def release():
    """hUGEDriver 6.1.3's library and header, in the places that the example has for its own."""
    kept = gb.CACHE / "hUGEDriver-6.1.3.zip"
    if not kept.exists():
        try: data = urllib.request.urlopen(RELEASE, timeout=60).read()
        except (OSError, http.client.IncompleteRead) as e: sys.exit(f"6.1.3: NOT tested, because {RELEASE} can't be downloaded: {e}")
        kept.write_bytes(data)
    data = kept.read_bytes()
    if hashlib.sha256(data).hexdigest() != RELEASE_SHA256: kept.unlink(); sys.exit(f"6.1.3: NOT tested, because {RELEASE} is another file than the one named here")
    files = zipfile.ZipFile(io.BytesIO(data))
    return {"vendor/hUGEDriver/lib/hUGEDriver.lib": files.read("gbdk/hUGEDriver.lib"), "vendor/hUGEDriver/include/hUGEDriver.h": files.read("include/hUGEDriver.h")}


def heard(rom, color, frames=3000):
    """Every write to the sound registers while the same buttons are pressed."""
    g = gb.Game(rom, color=color, bounce=False); g.tick(200); g.writes(); r = random.Random(3)
    for _ in range(frames // 12): g.keys = {r.choice(("left", "right", "right", "a", "b", "select", "start"))}; g.tick(4); g.keys = set(); g.tick(8)
    return [w[:3] for w in g.writes()]


def fault(name):
    """Builds the example with one fault put in on purpose, which the checks have to catch."""
    short = name == "a fill that never ends"
    rom = variant([FAULTS[name]] + [SHORT_LEAD] * short)
    try: short_fill(rom) if short else test(rom, True, quick=True)
    except (AssertionError, StopIteration) as e: return f"caught: {name}: {str(e)[:90] or 'the song never came back in time'}"
    return f"MISSED: {name}"


if __name__ == "__main__":
    if sys.argv[1:] == ["faults"]:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(3) as pool: said = list(pool.map(fault, FAULTS))
        print(*said, sep="\n"); sys.exit(any(x.startswith("MISSED") for x in said))
    if sys.argv[1:] == ["6.1.3"]:
        rom = variant([], release())
        assert rom.read_bytes() != ROM.read_bytes(), "the release's library wasn't linked"
        for color in (False, True):
            kind = "cgb" if color else "dmg"
            for line in test(rom, color): print(f"6.1.3, {kind}: {line}")
            own, other = heard(ROM, color), heard(rom, color)
            assert len(own) > 500 and own == other, "it plays otherwise than the example"
            print(f"6.1.3, {kind}: the same {len(own)} writes as the example's own hUGEDriver")
        sys.exit()
    for kind in sys.argv[1:] or ("dmg", "cgb"):
        for line in test(ROM, kind == "cgb"): print(f"{kind}: {line}")
    print(short_fill(variant([SHORT_LEAD])))
