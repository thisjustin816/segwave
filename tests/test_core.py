#!/usr/bin/env python3
"""The core on this computer, against rules written here: python3 tests/test_core.py"""
import ctypes as C, itertools, os, random, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EDGES, MARGIN = (72, 48, 24), 8


PARTS, LEAD = 3, 16


class Part(C.Structure):
    _fields_ = [(n, C.c_uint8) for n in ("now", "next", "when")]


def build(source=ROOT / "src/segwave.c"):
    d = Path(tempfile.mkdtemp())
    (d / "segwave_config.h").write_text(f"#define SEGWAVE_PARTS {PARTS}\n#define SEGWAVE_FADES 2\n#define SEGWAVE_EDGES %d, %d, %d\n" % EDGES)
    subprocess.run(["cc", "-shared", "-fPIC", "-Wall", "-Wextra", "-Werror", "-I", d, "-I", ROOT / "src", "-o", d / "s.so", source], check=True)
    lib = C.CDLL(str(d / "s.so"))
    lib.segwave_step.restype = C.c_uint8
    lib.coming = C.c_uint8.in_dll(lib, "segwave_coming")
    return lib, (Part * PARTS).in_dll(lib, "segwave")


def near(lib, s):
    """Every level from every distance: up under its edge, down only MARGIN past it."""
    p = s[1]
    for goal, distance in itertools.product(range(4), range(256)):
        p.next = goal; lib.segwave_near(1, distance)
        up = sum(distance < e for e in EDGES); keep = sum(distance < e + MARGIN for e in EDGES)
        assert p.next == min(max(goal, up), keep) and p.when == 3, (goal, distance, p.next)
    # A wobble narrower than the margin settles on one level wherever it happens
    for at in range(0, 247):
        p.next = 0; seen = []
        for i in range(40): lib.segwave_near(1, at + (i & 1) * MARGIN); seen.append(p.next)
        assert len(set(seen[2:])) == 1, (at, seen)


def step(lib, s):
    """Each part alone, on every step: when it changes, how far, and when it is told of. The others stay as they are."""
    for i, now, nxt, when, at, told in itertools.product(range(PARTS), range(4), range(4), (0, 3, 15, 31, 63, 255), range(64), (0, 7)):
        for j, p in enumerate(s): p.now, p.next, p.when = (now, nxt, when) if i == j else (2, 2, 0)
        lib.coming.value = told
        got = lib.segwave_step(at)
        turn = nxt != now and at % (when + 1) == 0
        assert got == turn << i, (i, now, nxt, when, at, got)
        assert s[i].now == (now if not turn else nxt if i != 1 else now + (1 if nxt > now else -1)) and s[i].next == nxt
        assert all(p.now == 2 for j, p in enumerate(s) if i != j)
        soon = nxt != now and not turn and (at + LEAD) % (when + 1) == 0
        assert lib.coming.value == (told if at % LEAD else soon << i), (i, now, nxt, when, at, lib.coming.value)


def together(lib, s):
    """Parts asked for at once, each with a boundary of its own, over a whole phrase."""
    r = random.Random(3)
    for _ in range(3000):
        now, nxt, when = ([r.choice(x) for _ in s] for x in (range(3), range(3), (0, 3, 15, 63)))
        for i in range(PARTS): s[i].now = s[i].next = now[i]; lib.segwave_ask(i, nxt[i], when[i])
        for at in range(r.randrange(64), 129):
            got, before = lib.segwave_step(at % 64), list(now)
            for i in range(PARTS):
                if now[i] != nxt[i] and at % (when[i] + 1) == 0: now[i] = nxt[i] if i != 1 else now[i] + (1 if nxt[i] > now[i] else -1)
            assert [p.now for p in s] == now and got == sum((a != b) << i for i, (a, b) in enumerate(zip(now, before)))
        assert now[0] == nxt[0] and now[2] == nxt[2]


def asks(lib, s):
    """An ask over a waiting one, with the step running after any line of it: nothing changes off its own boundary."""
    p = s[0]
    for (c1, w1), (c2, w2), at, cut in itertools.product(itertools.product((1, 2), (0, 3, 15, 63)), itertools.product((0, 2, 3), (0, 3, 15, 63)), range(64), range(4)):
        p.now, p.next, p.when = 0, c1, w1
        lines = [("when", 255), ("next", c2), ("when", w2)]
        for i, (name, value) in enumerate(lines):
            if i == cut: lib.segwave_step(at); mid = p.now
            setattr(p, name, value)
        if cut == 3: lib.segwave_step(at); mid = p.now
        if mid == c1 and mid != c2: assert at & w1 == 0
        elif mid == c2 and mid: assert at & w2 == 0 or c1 == c2 and at & w1 == 0
        assert (p.next, p.when) == (c2, w2)
    for first, then in itertools.product(range(4), range(4)):
        p.now = p.next = 0
        lib.segwave_ask(0, first, 63); lib.segwave_ask(0, then, 3)
        assert (p.now, p.next, p.when) == (0, then, 3) and lib.segwave_step(4) == (then != 0) and p.now == then
    for i, q in enumerate(s): q.next = i + 1
    lib.coming.value = 7; lib.segwave_settle()
    assert [q.now for q in s] == [1, 2, 3] and not lib.coming.value


def nears(lib, s):
    """segwave_near over a waiting ask, with the step running after any of its writes: the ask's value keeps its own boundary."""
    lines = [x.strip() for x in lib.source.split("void segwave_near(")[1].split("\n}")[0].splitlines() if "p->" in x and "= " in x and "goal = p->" not in x]
    writes = [x.split(";")[0].replace("p->", "").split(" = ") for x in lines]
    assert [w[0] for w in writes].count("next") == 1 and writes[-1][0] == "when", writes
    p = s[0]
    for asked, goal, when, at, cut in itertools.product((1, 2, 3), range(4), (15, 63), range(64), range(len(writes) + 1)):
        p.now, p.next, p.when = 0, asked, when
        for i, (name, value) in enumerate(writes):
            if i == cut: lib.segwave_step(at)
            setattr(p, name, {"SEGWAVE_ANY": 255, "SEGWAVE_FADE": 3, "goal": goal}[value])
        if cut == len(writes): lib.segwave_step(at)
        if p.now == asked and asked != goal: assert at & when == 0, "a value asked for a phrase came early"
        assert p.now in (0, asked, goal)


def eight():
    """Eight parts, the most there are: each one changes, and the compiler for the Game Boy has nothing to say."""
    d = Path(tempfile.mkdtemp()); (d / "segwave_config.h").write_text("#define SEGWAVE_PARTS 8\n#define SEGWAVE_FADES 0\n")
    subprocess.run(["cc", "-shared", "-fPIC", "-Wall", "-Wextra", "-Werror", "-I", d, "-I", ROOT / "src", "-o", d / "s.so", ROOT / "src/segwave.c"], check=True)
    lib = C.CDLL(str(d / "s.so")); lib.segwave_step.restype = C.c_uint8; s = (Part * 8).in_dll(lib, "segwave")
    for i in range(8): lib.segwave_ask(i, i + 1, 3)
    assert lib.segwave_step(4) == 255 and [p.now for p in s] == list(range(1, 9))
    said = subprocess.run([os.environ.get("GBDK_HOME", "/opt/gbdk/") + "bin/lcc", f"-I{d}", f"-I{ROOT / 'src'}", "-c", "-o", d / "s.o", ROOT / "src/segwave.c"], check=True, capture_output=True, text=True)
    assert not said.stderr + said.stdout, said.stderr + said.stdout


def test(source=ROOT / "src/segwave.c"):
    lib, s = build(source); lib.source = Path(source).read_text()
    nears(lib, s); near(lib, s); step(lib, s); together(lib, s); asks(lib, s)


if __name__ == "__main__":
    test(); eight()
    code = (ROOT / "src/segwave.c").read_text()
    faults = {"a level that lets an ask through early": ("    p->when = SEGWAVE_ANY;      /* an ask may be waiting for a boundary of its own */\n    p->next = goal;\n    p->when = SEGWAVE_FADE;\n", "    p->when = SEGWAVE_FADE;\n    p->next = goal;\n    p->when = SEGWAVE_FADE;\n"),
              "no margin": ("distance >= SEGWAVE_MARGIN && (uint8_t)(distance - SEGWAVE_MARGIN)", "distance"),
              "one level too far": ("goal - 1u]", "goal]"), "any beat": ("!(position & p->when)", "1"),
              "a jump, not a fade": ("if (next > now) next = now + 1u; else next = now - 1u;", ""), "first ask wins": ("    p->next = value;\n", "    if (p->next == p->now) p->next = value;\n"),
              "a warning that ends early": ("if (!(position & (SEGWAVE_LEAD - 1u))) segwave_coming", "segwave_coming"), "a warning for what isn't asked": ("else if (!((uint8_t)(position + SEGWAVE_LEAD) & p->when))", "else")}
    for name, (a, b) in faults.items():
        assert a in code, name
        p = Path(tempfile.mkdtemp()) / "segwave.c"; p.write_text(code.replace(a, b, 1))
        try: test(p)
        except (AssertionError, subprocess.CalledProcessError) as e:
            assert isinstance(e, AssertionError), (name, "didn't build")
            continue
        sys.exit(f"the check missed: {name}")
    print(f"core: every distance, step and ask; {len(faults)} faults put in on purpose, each caught")
