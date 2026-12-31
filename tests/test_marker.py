#!/usr/bin/env python3
"""The marker (docs/marker.md): python3 tests/test_marker.py [--keep | ROM or folder ...]

Without arguments it checks the finder below against tests/marker, and that builds carry the marker once. --keep first
puts those builds in tests/marker/roms. With ROMs or folders it lists every ROM that has the marker.
"""
import hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAGIC = bytes((0xD3, 0x53, 0xEB, 0x57, 0xFC, 0xED))
HUGE = bytes.fromhex("79E60F5779E6F05FCB337EE6F0CB3792"), bytes.fromhex("79E60F5779E6F05FCB3378878780C6124FF2E6F0CB3792")     # gbtoolsid's two for hUGETracker


def find(rom):
    """The offset and version of the first marker, or None."""
    at = rom.find(MAGIC)
    return None if at < 0 or at + 8 > len(rom) else (at, f"{rom[at + 6]}.{rom[at + 7]}")


def samples():
    """Each sample is a ROM of one byte repeated, with bytes laid over it."""
    out = json.loads((ROOT / "tests/marker/samples.json").read_text())
    for s in out:
        rom = bytearray([s["fill"]]) * s["size"]
        for p in s["put"]: rom[p["at"]:p["at"] + len(p["hex"]) // 2] = bytes.fromhex(p["hex"])
        assert len(rom) == s["size"], s["name"]
        got = find(bytes(rom))
        assert got == (s["offset"] is not None and (s["offset"], s["version"]) or None), (s["name"], got)
    return len(out)


def builds():
    """Real ROMs, each of them with and without the marker: SegWave beside hUGEDriver and without it, its driver alone, its moments alone and its band, hUGEDriver without
    SegWave, and the ways a build might lose the marker."""
    lcc = os.environ.get("GBDK_HOME", "/opt/gbdk/") + "bin/lcc"
    d = Path(tempfile.mkdtemp())
    run = lambda *a: subprocess.run([str(x) for x in a], check=True, capture_output=True)
    run("python3", ROOT / "example/make_music.py", d / "songs.c")
    source = (ROOT / "src/segwave.c").read_text()
    line = next(x for x in source.splitlines(True) if x.startswith("const uint8_t segwave_marker"))
    (d / "unmarked.c").write_text(source.replace(line, ""))
    inc = [f"-I{ROOT / p}" for p in ("example/src", "src", "ports/hugedriver", "vendor/hUGEDriver/include")]
    core, alone = ROOT / "src/segwave.c", ROOT / "tests/marker/core_only.c"
    huge = [d / "songs.c", f"-Wl-l{ROOT / 'vendor/hUGEDriver/lib/hUGEDriver.lib'}"]
    both = [ROOT / "example/src/main.c", ROOT / "ports/hugedriver/segwave_huge.c", *huge]
    size, speed = ["-Wf--opt-code-size"], ["-Wf--opt-code-speed", "-Wf--max-allocs-per-node50000"]
    # Only the marker's place is checked in bank 2, so that ROM is never run. The example's settings would keep it in bank 0.
    (d / "banked").mkdir(); (d / "banked/segwave_config.h").write_text("")
    run(lcc, f"-I{d / 'banked'}", f"-I{ROOT / 'src'}", "-Wf-bo2", "-c", "-o", d / "banked.o", core)
    # From a library, where the linker takes only the modules a game calls
    run(lcc, *inc, "-c", "-o", d / "segwave.o", core); run(os.path.dirname(lcc) + "/sdar", "-rcs", d / "segwave.lib", d / "segwave.o")
    (d / "alone").mkdir(); (d / "alone/segwave_config.h").write_text("#define SEGWAVE_MOMENTS_ALONE\n")
    moments = [ROOT / "tests/marker/moments_only.c", ROOT / "src/segwave_moments.c"]
    out = {}
    for name, marked, driver, args in (
            ("segwave-hugedriver", 1, 1, [*both, core]), ("segwave-hugedriver-size", 1, 1, [*size, *both, core]), ("segwave-hugedriver-speed", 1, 1, [*speed, *both, core]),
            ("segwave-alone", 1, 0, [alone, core]), ("segwave-alone-library", 1, 0, [alone, f"-Wl-l{d / 'segwave.lib'}"]),
            ("segwave-alone-bank-2", 1, 0, ["-Wm-yt0x19", "-Wm-yo4", alone, d / "banked.o"]),
            ("driver-alone", 1, 0, [ROOT / "tests/marker/own_notes.c"]), ("band", 1, 0, [f"-I{ROOT / 'example/band/src'}", ROOT / "example/band/src/main.c", ROOT / "src/segwave_moments.c", core]),
            ("moments-alone", 1, 0, [f"-I{d / 'alone'}", *moments]), ("moments-driver", 1, 0, [f"-I{d / 'alone'}", "-Wf-DWITH_DRIVER", *moments]),
            ("moments-scheduler", 1, 0, ["-Wf-DWITH_SCHEDULER", *moments, core]),
            ("unmarked-hugedriver-size", 0, 1, [*size, *both, d / "unmarked.c"]), ("unmarked-hugedriver-speed", 0, 1, [*speed, *both, d / "unmarked.c"]),
            ("hugedriver-only-size", 0, 1, [*size, ROOT / "tests/marker/driver_only.c", *huge]), ("hugedriver-only-speed", 0, 1, [*speed, ROOT / "tests/marker/driver_only.c", *huge])):
        # The band has settings of its own, so they come first
        run(lcc, *([args[0], *inc, *args[1:]] if name == "band" or name.startswith("moments-") else [*inc, *args]), "-o", d / "rom.gb")
        out[name] = data = (d / "rom.gb").read_bytes()
        assert data.count(MAGIC) == marked, name
        assert any(h in data for h in HUGE) == bool(driver), name
    # A build without the file that is to bring the marker would have none, and one with two such files would have two
    (d / "one.c").write_text('#include "segwave.h"\n#include "segwave_moments.c"\n' + moments[0].read_text())
    (d / "driver.c").write_text('#include <gb/gb.h>\n#include "segwave.h"\n#include "segwave_driver.h"\nvoid main(void) { for (;;) { vsync(); segwave_advance(); } }\n')
    for what, setting, args in (("moments, no scheduler", "banked", moments), ("moments alone, and a scheduler", "alone", [*moments, core]), ("moments and segwave.h in one file", "banked", [d / "one.c"]),
                                ("the driver and segwave.h", "banked", [d / "driver.c"]), ("the driver for moments that aren't there", "alone", [d / "driver.c"])):
        p = subprocess.run([str(x) for x in (lcc, f"-I{d / setting}", *inc[1:], *args, "-o", d / "none.gb")], capture_output=True, text=True)
        assert p.returncode and "segwave_marker" in p.stdout + p.stderr, f"linked without one marker: {what}"
    # The same file, with the scheduler beside it, has it once
    run(lcc, f"-I{d / 'banked'}", *inc[1:], d / "one.c", core, "-o", d / "one.gb"); assert (d / "one.gb").read_bytes().count(MAGIC) == 1
    assert find(out["segwave-alone-bank-2"])[0] // 0x4000 == 2
    header = (ROOT / "src/segwave_version.h").read_text()
    version = ".".join(header.split(f"#define SEGWAVE_{n} ")[1].split("u")[0] for n in ("MAJOR", "MINOR"))
    assert find(out["segwave-hugedriver"])[1] == version
    return out


def kept(fresh):
    """The ROMs in tests/marker/roms, for tools that can't build them, against roms.json and against the ones just built. Another GBDK than 4.5.0 builds others."""
    at = ROOT / "tests/marker/roms"
    out = json.loads((at / "roms.json").read_text())
    assert sorted(out) == sorted(p.stem for p in at.glob("*.gb")) == sorted(fresh)
    for name, want in out.items():
        rom = (at / f"{name}.gb").read_bytes()
        assert describe(rom) == want, name
        assert rom == fresh[name], f"{name}: the ROM built now is another. The kept ones are from GBDK-2020 4.5.0; after a change, run --keep"
    return len(out)


def describe(rom):
    got = find(rom)
    return {"offset": got and got[0], "version": got and got[1], "hUGEDriver": any(h in rom for h in HUGE), "sha256": hashlib.sha256(rom).hexdigest()}


if __name__ == "__main__":
    if sys.argv[1:] == ["--keep"]:
        at = ROOT / "tests/marker/roms"
        at.mkdir(exist_ok=True)
        roms = builds()
        for name, rom in roms.items(): (at / f"{name}.gb").write_bytes(rom)
        (at / "roms.json").write_text("{\n" + ",\n".join(f"  {json.dumps(n)}: {json.dumps(describe(r))}" for n, r in roms.items()) + "\n}\n")
    elif sys.argv[1:]:
        roms = {p for a in map(Path, sys.argv[1:]) for p in ([a] if a.is_file() else a.rglob("*")) if p.suffix.lower() in (".gb", ".gbc")}
        for p in sorted(roms):
            if got := find(p.read_bytes()): print(f"{p}: SegWave {got[1]} at 0x{got[0]:X}")
        print(f"{len(roms)} ROMs"); sys.exit()
    roms = builds()
    print(f"marker: {samples()} samples; {len(roms)} builds; {kept(roms)} ROMs in tests/marker/roms, the same as the ones built now")
