#!/usr/bin/env python3
"""python3 check_layout.py hUGEDriver.lib: stops the build when the driver isn't the one that segwave_huge.c is written for.

The port finds the driver's variables by their distance from hUGE_mute_mask. The library, or the object that it was made
from, says how large the driver's memory is, where its two public variables are, and which variable each of its
instructions reads or writes. A variable more, less, of another size, or in another place gives other numbers.
"""
import hashlib, re, sys
from pathlib import Path

WANT = {"size": 0x64, "hUGE_current_wave": 0x1C, "hUGE_mute_mask": 0x1D, "uses": "171fa0bdc6b7a33e"}        # hUGEDriver 6.1.3 and d6863d2


def layout(data):
    text = data.decode("latin-1")
    areas = re.findall(r"^A (\S+) size ([0-9A-F]+) .*\n((?:S .*\n)*)", text, re.M)
    at = next((n for n, area in enumerate(areas) if area[0] == "_DATA"), None)
    if at is None: return {}
    found = {name.lstrip("_"): int(offset, 16) for name, offset in re.findall(r"^S (\S+) Def([0-9A-F]+)", areas[at][2], re.M)}
    uses = []
    for code, places in re.findall(r"^T (.*)\nR (.*)", text, re.M):
        code, places = code.split(), places.split()[4:]
        for mode, byte, area, _ in zip(*[iter(places)] * 4):
            if int(mode, 16) & 2 or int(area, 16) != at: continue       # 2: a symbol, not a place in an area
            uses.append(f"{mode} {code[int(byte, 16)]} {code[int(byte, 16) + 1]}")
    return {"size": int(areas[at][1], 16), **{name: found.get(name) for name in ("hUGE_current_wave", "hUGE_mute_mask")},
            "uses": hashlib.sha256("\n".join(uses).encode()).hexdigest()[:16]}


if __name__ == "__main__":
    got = layout(Path(sys.argv[1]).read_bytes())
    if got != WANT: sys.exit(f"{sys.argv[1]}: this hUGEDriver keeps its variables elsewhere: {got}, not {WANT}. SegWave's port needs release 6.1.3 or another with the same layout.")
