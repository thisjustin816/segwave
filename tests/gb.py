"""Drives a ROM in Press Any's emulator (SameBoy 1.0.5 behind its bridge) with probes, one console or two on a cable.

SEGWAVE_PRESS_ANY names a checkout of thisjustin816/press-any with its SameBoy submodule; it is ../press-any unless set. build() and
boots() make the library and SameBoy's boot ROMs from it.
"""
import ctypes as C, os, shutil, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
KIT = Path(os.environ.get("SEGWAVE_PRESS_ANY", HERE.parent.parent / "press-any")) / "Packages/EmulatorKit"
CACHE = Path.home() / ".cache/segwave"
KEYS = ("up", "down", "left", "right", "a", "b", "start", "select")
TICKS = 8388608                                          # a second, in the units of ms()


class Held(C.Structure):
    _fields_ = [(k, C.c_bool) for k in KEYS]


class View(C.Structure):
    _fields_ = [("width", C.c_uint32), ("height", C.c_uint32), ("pixels", C.c_void_p), ("bordered", C.c_void_p), ("ns", C.c_uint64)]


class Write(C.Structure):
    _fields_ = [("frame", C.c_uint32), ("reg", C.c_uint16), ("value", C.c_uint8), ("at", C.c_uint64)]


def build():
    out = CACHE / "libsegwave.so"
    if out.exists() and out.stat().st_mtime > (HERE / "shim.c").stat().st_mtime:
        return out
    CACHE.mkdir(parents=True, exist_ok=True)
    same, bridge = KIT / "Dependencies/SameBoy", KIT / "Sources/SameBoyBridge"
    subprocess.run(["clang", "-std=gnu11", "-D_GNU_SOURCE", "-DGB_INTERNAL", '-DGB_VERSION="1.0.5"', '-DGB_COPYRIGHT_YEAR="2026"', "-O2", "-fPIC", "-shared", "-w",
                    f"-I{same}", f"-I{same}/Core", f"-I{bridge}", f"-I{bridge}/include", str(HERE / "shim.c"), *map(str, sorted((same / "Core").glob("*.c"))),
                    str(bridge / "SBGameBoyPrinter.c"), "-lm", "-o", str(out)], check=True)
    return out


def boots():
    """The boot ROMs, which SameBoy's own source makes with RGBDS. A copy is built, so the checkout stays clean."""
    out = CACHE / "boot"
    if not out.exists():
        with tempfile.TemporaryDirectory(dir=CACHE) as d:
            same, made = Path(d) / "SameBoy", Path(d) / "boot"
            shutil.copytree(KIT / "Dependencies/SameBoy", same, ignore=shutil.ignore_patterns(".git"))
            names = [f"build/bin/BootROMs/{name}.bin" for name in ("dmg_boot", "cgb_boot", "cgb_boot_fast")]
            subprocess.run(["make", "-C", same, *names, "CONF=release"], check=True, stdout=subprocess.DEVNULL)
            made.mkdir()
            for name in names: shutil.copy(same / name, made)
            try: made.rename(out)                            # All three at once, because a folder that exists is never built again
            except OSError:
                if not out.exists(): raise                   # Another test made them meanwhile
    return out


lib = C.CDLL(str(build()))
BOOTS = boots()
P, S, B = C.c_void_p, C.c_size_t, C.c_char_p
for name, result, args in (
        ("SBCreate", P, [C.c_int]), ("SBDestroy", None, [P]), ("SBLoadBootROM", C.c_bool, [P, B, S]), ("SBLoadROM", C.c_bool, [P, B, S]),
        ("SBSkipBootROM", C.c_bool, [P, B, S]), ("SBLoadBattery", None, [P, B, S]), ("SBSetJoypadBouncing", None, [P, C.c_bool]),
        ("SBSetColorCorrection", None, [P, C.c_int]), ("SBSetInput", None, [P, Held]), ("SBRunFrame", View, [P]), ("SBStateSize", S, [P]),
        ("SBSaveState", C.c_bool, [P, B, S]), ("SBLoadState", C.c_bool, [P, B, S]), ("SBReadMemory", C.c_uint8, [P, C.c_uint16]), ("SBDrainAudio", S, [P, P, S]),
        ("SBPlugCable", C.c_bool, [P, P]), ("SBRunLinkedFrames", C.c_bool, [P, C.POINTER(View)]), ("SBSetHighpassFilter", None, [P, C.c_int]),
        ("sw_open", None, [C.c_int, P]), ("sw_seed", None, [C.c_uint64]), ("sw_watch", C.c_int, [C.c_int, C.c_int, C.c_uint16]), ("sw_unwatch", None, [C.c_int]),
        ("sw_read", None, [C.c_int, C.c_int, P]), ("sw_frame", None, [C.c_int, C.c_uint32]), ("sw_low", C.c_uint16, [C.c_int, C.c_int]),
        ("sw_log", S, [C.c_int, C.POINTER(C.POINTER(Write))]), ("sw_forget", None, [C.c_int]), ("sw_mute", None, [P, C.c_int, C.c_int]), ("sw_poke", None, [P, C.c_uint16, C.c_uint8]), ("sw_call", None, [P, C.c_int, C.c_uint16, C.c_uint8, C.c_uint8, C.c_uint16, C.c_int]), ("sw_patch", None, [P, C.c_int, C.c_uint16, C.c_uint8])):
    f = getattr(lib, name); f.restype, f.argtypes = result, args


def symbols(rom):
    out = {}
    for line in open(Path(rom).with_suffix(".noi")):
        p = line.split()
        if len(p) == 3 and p[0] == "DEF":
            out[p[1]] = int(p[2], 16)
    return out


class Game:
    def __init__(self, rom, color=True, save=None, seed=1, slot=0, bounce=True, correction=0):
        self.rom, self.sym, self.slot, self.color = Path(rom), symbols(rom), slot, color
        data = self.rom.read_bytes()
        lib.sw_seed(seed)
        self.sb = lib.SBCreate(1 if color else 0)
        boot = (BOOTS / ("cgb_boot.bin" if color else "dmg_boot.bin")).read_bytes()
        fast = (BOOTS / "cgb_boot_fast.bin").read_bytes() if color else None
        assert lib.SBLoadBootROM(self.sb, boot, len(boot)) and lib.SBLoadROM(self.sb, data, len(data))
        if save: lib.SBLoadBattery(self.sb, save, len(save))
        lib.SBSetColorCorrection(self.sb, correction); lib.SBSetJoypadBouncing(self.sb, bounce)
        assert lib.SBSkipBootROM(self.sb, fast, len(fast) if fast else 0)
        lib.sw_open(slot, self.sb)
        self.frames, self.keys, self.audio, self.record, self.pixels, self.video = 0, set(), [], False, None, None
        self.on_frame = None

    def _drain(self):
        buf = np.zeros((4096, 2), np.int16)
        while (n := lib.SBDrainAudio(self.sb, buf.ctypes.data, 4096)):
            if self.record: self.audio.append(buf[:n].copy())
            if n < 4096: break

    def _before(self):
        self.frames += 1
        lib.sw_frame(self.slot, self.frames)
        lib.SBSetInput(self.sb, Held(**{k: True for k in self.keys}))

    def _after(self, view):
        self.pixels = view.pixels
        self._drain()
        if self.video is not None: self.video.append(self.screen())
        if self.on_frame: self.on_frame(self)

    def tick(self, n=1):
        for _ in range(n):
            self._before()
            self._after(lib.SBRunFrame(self.sb))

    def screen(self):
        p = np.frombuffer(C.string_at(self.pixels, 160 * 144 * 4), np.uint32).reshape(144, 160)
        return np.stack([p >> 16 & 255, p >> 8 & 255, p & 255], -1).astype(np.uint8)

    def check_text(self):
        dark = int((self.screen()[:, :, :3].max(axis=2) < 64).sum()); assert dark > 500, f"the screen has {dark} dark pixels, so its text can't be read"

    def tap(self, *keys, held=4, after=8):
        self.keys |= set(keys); self.tick(held); self.keys -= set(keys); self.tick(after)

    def at(self, name):
        """A symbol, or a static of a file as file.name."""
        if "." in name: return self.sym["F%s$%s$0_0$0" % tuple(name.split("."))] & 0xFFFF
        return self.sym["_" + name] & 0xFFFF
    def peek(self, a): return lib.SBReadMemory(self.sb, a)
    def poke(self, a, v): lib.sw_poke(self.sb, a, v)
    def get(self, name, size=1, off=0):
        a = self.at(name) + off
        return sum(self.peek(a + i) << 8 * i for i in range(size))

    def stub(self, name):
        """The routine returns at once from now on."""
        a = self.sym["_" + name]
        lib.sw_patch(self.sb, a >> 16, a & 0xFFFF, 0xC9)

    def call(self, name, a=0, e=0, de=None):
        """Calls a routine in the fixed bank, as SDCC passes a byte or two bytes, or a word."""
        lib.sw_call(self.sb, 0, self.at(name), a, e, de or 0, de is not None)

    def state(self):
        n = lib.SBStateSize(self.sb); b = C.create_string_buffer(n)
        assert lib.SBSaveState(self.sb, b, n); return b.raw

    def load(self, s): assert lib.SBLoadState(self.sb, s, len(s))

    def watch(self, name):
        a = self.sym["_" + name]
        return lib.sw_watch(self.slot, a >> 16, a & 0xFFFF)

    def spent(self, i):
        out = (C.c_uint64 * 4)(); lib.sw_read(self.slot, i, out)
        return dict(last=out[0], total=out[1], most=out[2], calls=out[3])

    def writes(self, forget=True):
        p = C.POINTER(Write)(); n = lib.sw_log(self.slot, C.byref(p))
        out = [(p[i].frame, p[i].reg, p[i].value, p[i].at) for i in range(n)]
        if forget: lib.sw_forget(self.slot)
        return out

    def low(self, reset=False): return lib.sw_low(self.slot, int(reset))
    def sound(self): return np.concatenate(self.audio) if self.audio else np.zeros((0, 2), np.int16)
    def close(self): lib.SBDestroy(self.sb)


def plug(a, b): assert lib.SBPlugCable(a.sb, b.sb)


def tick2(a, b, n=1):
    for _ in range(n):
        a._before(); b._before()
        views = (View * 2)()
        assert lib.SBRunLinkedFrames(a.sb, views)
        a._after(views[0]); b._after(views[1])


def ms(ticks): return ticks / TICKS * 1000
