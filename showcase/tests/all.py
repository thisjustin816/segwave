"""Runs every test on both consoles, four at a time, and the planted faults, which have to be found.

    python3 tests/all.py ROM [again]

A test that passed on this very ROM isn't run again, unless its own file or one it shares has changed; `again` runs it
all. What each one said is in build/tests/."""
import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROM = Path(sys.argv[1]).resolve(); LOGS = HERE.parent / "build/tests"
SHARED = b"".join((HERE / f).read_bytes() for f in ("play.py", "../../tests/gb.py", "../../tests/shim.c")) + ROM.read_bytes()

runs = []       # what to run, and if it has to fail
for dmg in ([], ["dmg"]):
    runs += [(["sound.py", *dmg], 0), (["corners.py", *dmg], 0)]
    runs += [(["look.py", str(w), *dmg, *way], 0) for w in range(7) for way in ([], ["left"])]
    runs += [(["look.py", f"any={s}", *dmg], 0) for s in range(1, 13)]
    runs += [(["hear.py", str(w), *dmg], 0) for w in range(7)] + [(["change.py", str(w), *dmg], 0) for w in range(1, 7)]
runs += [(["sound.py", f], 1) for f in ("mute", "drone")] + [(["look.py", "4", f], 1) for f in ("fault", "blank")]
runs += [(["hear.py", "3", f], 1) for f in ("fault", "gap", "stuck")] + [(["change.py", str(w), "late"], 1) for w in range(1, 7)]


def run(job):
    (script, *rest), fails = job
    name = "-".join([script[:-3], *rest]).replace("=", "")
    key = hashlib.sha256(SHARED + (HERE / script).read_bytes()).hexdigest()
    log, done = LOGS / f"{name}.txt", LOGS / f"{name}.done"
    if "again" not in sys.argv and done.exists() and done.read_text() == key: return True
    p = subprocess.run([sys.executable, str(HERE / script), str(ROM), *rest], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log.write_text(p.stdout)
    said = (p.stdout.strip().splitlines() or [""])[-1]
    good = p.returncode == fails and "Traceback" not in p.stdout
    if good: done.write_text(key)
    else: print("WRONG", name, "|", said[:300], flush=True)
    return good


if __name__ == "__main__":
    LOGS.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool: good = sum(pool.map(run, runs))
    print(f"{good} of {len(runs)} as they should be, on {hashlib.md5(ROM.read_bytes()).hexdigest()}")
    sys.exit(good != len(runs))
