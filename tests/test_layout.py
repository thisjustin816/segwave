#!/usr/bin/env python3
"""ports/hugedriver/check_layout.py against hUGEDriver and against copies with other layouts: python3 tests/test_layout.py"""
import os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "vendor/hUGEDriver/lib/hUGEDriver.lib"
CHECK = ROOT / "ports/hugedriver/check_layout.py"
MASK, SIZE = 0x1D, 0x64


def moved(text, to):
    """The library with each variable where `to` puts it, in the instructions and in the symbols."""
    def use(m):
        code, places = m[1].split(), m[2].split()
        at = int(places[5], 16); n = to(int(code[at], 16) | int(code[at + 1], 16) << 8)
        code[at:at + 2] = f"{n & 255:02X}", f"{n >> 8:02X}"
        return f"T {' '.join(code)}\nR {m[2]}"
    head, code = text.split("A _DATA", 1)
    code, uses = re.subn(r"^T (.*)\nR (00 00 00 00 \w\w \w\w 01 00)$", use, code, flags=re.M)
    assert uses > 100
    code = re.sub(r"^(S \S+ Def)([0-9A-F]+)", lambda m: f"{m[1]}{to(int(m[2], 16)):06X}", code, flags=re.M)
    size = max(to(SIZE - 1) + 1, SIZE - 1)
    return head + "A _DATA" + re.sub(r"size \w+", f"size {size:X}", code, count=1)


LAYOUTS = {
    "a byte more before the public variables": lambda at: at + (at >= 0x10),
    "a byte more after them": lambda at: at + (at > MASK + 4),
    "a byte less at the end": lambda at: at - (at == SIZE - 1),
    "two pointers in each other's place": lambda at: {1: 3, 3: 1}.get(at, at),
    "two counters after the public ones in each other's place": lambda at: {MASK + 1: MASK + 2, MASK + 2: MASK + 1}.get(at, at),
}


def check(path):
    p = subprocess.run([sys.executable, CHECK, path], capture_output=True, text=True)
    return p.returncode, p.stderr


def swapped(other, d):
    """The example built, then its library swapped, with a new date and with an old one: make has to stop without a clean."""
    for part in ("src", "ports", "vendor", "example"): shutil.copytree(ROOT / part, d / part, ignore=shutil.ignore_patterns("obj", "build"))
    make = lambda: subprocess.run(["make", "-C", d / "example"], capture_output=True, text=True)
    assert make().returncode == 0
    p = make(); assert p.returncode == 0 and "bin/lcc" not in p.stdout, "nothing changed, and it was linked again"
    lib = d / "vendor/hUGEDriver/lib/hUGEDriver.lib"; good = lib.read_bytes(); was = lib.stat()
    for date in None, (was.st_atime, was.st_mtime - 9999):
        lib.write_bytes(other)
        if date: os.utime(lib, date)
        p = make(); assert p.returncode and "SegWave's port needs" in p.stderr, "make took the other library"
    lib.write_bytes(good); p = make(); assert p.returncode == 0 and "bin/lcc" in p.stdout, "a newer library wasn't linked"


if __name__ == "__main__":
    text = LIB.read_bytes().decode("latin-1")
    d = Path(tempfile.mkdtemp()); lib = d / "other.lib"
    assert check(LIB) == (0, "")
    lib.write_bytes(moved(text, lambda at: at).encode("latin-1")); assert check(lib)[0] == 0, "an unchanged copy was refused"
    for name, to in LAYOUTS.items():
        lib.write_bytes(moved(text, to).encode("latin-1"))
        code, said = check(lib)
        assert code == 1 and "SegWave's port needs" in said, f"not refused: {name}"
    lib.write_bytes(b"not a library"); assert check(lib)[0] == 1
    swapped(moved(text, LAYOUTS["two pointers in each other's place"]).encode("latin-1"), d / "tree")
    print(f"layout: hUGEDriver d6863d2 passes, {len(LAYOUTS)} other layouts are refused, and a swapped library stops the example's build")
