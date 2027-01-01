#!/usr/bin/env python3
"""tools/segwave_pin.py and docs/updating.md's lines for a Makefile, on a copy in a made-up game: python3 tests/test_pin.py"""
import hashlib, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = ("LICENSE", "src/segwave.c", "src/segwave.h", "src/segwave_version.h", "../driver/lib/hUGEDriver.lib=vendor/hUGEDriver/lib/hUGEDriver.lib", "../driver/odd.h=vendor/hUGEDriver/lib/hUGEDriver.lib", "../driver/raw=raw")


def run(*args, **more):
    p = subprocess.run([*map(str, args)], capture_output=True, text=True, **more)
    return p.returncode, p.stdout + p.stderr


def tool(path, *args): return run(sys.executable, "-I", path, *args)


def hashed(path): return hashlib.sha256(path.read_bytes()).hexdigest()


# Runs the tool, and at the Nth time that it would change something under a folder, that fails (once, or from then on), or the tool is
# interrupted or killed. Says how often it got to change something.
HOOK = """
import os, runpy, sys
below, how, at, *sys.argv = sys.argv[1:]; at = int(at); count = 0
def hook(event, args):
    global count
    if event == "open": change = args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)
    else: change = event in ("os.mkdir", "os.rename", "os.remove", "os.rmdir", "os.chmod", "os.utime", "os.link", "os.symlink", "os.truncate")
    if not change or not str(args[0]).startswith(below): return
    count += 1
    if count == at and how == "killed": os._exit(9)
    if count == at and how == "interrupted": raise KeyboardInterrupt
    if count == at or count > at and how == "failed from then on": raise OSError(28, "No space left on device", args[0])
sys.addaudithook(hook)
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def state(folder):
    """Every file, link, and folder below, with what is in it."""
    return {p: os.readlink(p) if p.is_symlink() else p.read_bytes() if p.is_file() else None for p in folder.rglob("*") if ".git" not in p.parts}


def stop(job):
    """Stops a new copy or an update at every point where it changes something. It puts everything back, or the next try finishes it. The
    game's own files, and other names (hard links) of the files it replaces, keep what they have, whatever happens."""
    start, how, d, kept, source, one, three = job
    game = d / "game"; copy, beside = game / "vendor/segwave", game / "vendor/driver"; pin, code_file = copy / "segwave_pin.py", copy / "segwave.c"
    alias = {"code.c": code_file, "library.lib": beside / "lib/hUGEDriver.lib", "lock": copy / "segwave.lock", "pin.py": pin}
    def reset():
        shutil.rmtree(d, ignore_errors=True); shutil.copytree(kept, game, symlinks=True); os.chmod(code_file, 0o755); (d / "outside").mkdir()
        for name, path in alias.items(): os.link(path, d / "outside" / name)
    fresh = game / "fresh"; ours = lambda path: any(top in (path, *path.parents) for top in (copy, beside, fresh))
    others = lambda now: {path: data for path, data in now.items() if not ours(path)}
    args = (pin, "update", source, three) if start == "update" else (source / "tools/segwave_pin.py", "new", fresh / "segwave", source, three, *FILES)
    reset(); before = state(d); code, said = tool(*args); assert code == 0, said
    finished = state(d); assert others(finished) == others(before) and os.stat(code_file).st_mode & 0o777 == 0o755, "another file was changed"
    for at in range(1, 1000):
        reset(); code, said = run(sys.executable, "-I", "-c", HOOK, d, how, at, *args); now = state(d); what = f"{start}, {how} at {at}: {said}"
        if code == 0: assert now == finished and at > 20, what; return at - 1
        assert others(now) == others(before), f"another file was changed: {what}"
        assert how == "interrupted" or "Traceback" not in said, what
        if now == before: continue
        complete = finished.items() <= now.items()         # Only what it worked with is still there
        assert how in ("failed from then on", "killed") or complete, f"not put back: {what}"
        if start == "new": shutil.rmtree(fresh)
        else:
            assert tool(pin)[0] == 1, f"the check passes: {what}"
            terms = copy / "LICENSE"; terms.write_text("the game's own\n"); code, said = tool(*args)
            assert code == 1 and "LICENSE was changed" in said and terms.read_text() == "the game's own\n", f"an edit was lost: {what}: {said}"
            terms.write_bytes(now[terms])
            code, said = tool(pin, "update", source, one)  # The commit it had. That works when no file was replaced
            if code == 0: assert state(d) == before, what; reset(); run(sys.executable, "-I", "-c", HOOK, d, how, at, *args)
            else:
                assert "same commit" in said and state(d) == now, f"{what}: {said}"
                for again in (at % 20 + 1, at % 7 + 1):        # The next try can stop too
                    code, said = run(sys.executable, "-I", "-c", HOOK, d, "failed", again, *args); then = state(d)
                    assert all(then.get(path) == data for path, data in (finished if code == 0 or "in its place" in said else now).items() if ".segwave-update" not in str(path)), f"{what}, then at {again}: {said}"
        code, said = tool(*args); assert code == 0 and state(d) == finished, f"the next try didn't finish it: {what}: {said}"


if __name__ == "__main__":
    d = Path(tempfile.mkdtemp()); source, game = d / "segwave", d / "game"; copy = game / "vendor/segwave"
    git = lambda *a: subprocess.run(["git", "-C", source, "-c", "user.name=test", "-c", "user.email=test@example.com", *a], check=True, capture_output=True, text=True).stdout.strip()
    # A repository of its own, so that the test needs no commit of this one
    for part in ("src", "tools", "vendor"): shutil.copytree(ROOT / part, source / part, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(ROOT / "LICENSE", source); (source / "raw").write_text("a\nb\n")
    git("init", "-q"); git("add", "-A"); git("commit", "-qm", "one"); one = git("rev-parse", "HEAD")
    (source / "src/segwave.c").write_text((source / "src/segwave.c").read_text() + "/* two */\n"); git("commit", "-qam", "two"); two = git("rev-parse", "HEAD")
    (game / "src").mkdir(parents=True); (game / "src/own.h").write_text("the game's own\n"); subprocess.run(["git", "init", "-q", game], check=True)
    fresh = source / "tools/segwave_pin.py"

    # docs/updating.md's lines, and an object that would show that something was compiled
    lines = re.search(r"```make\n(.*?)```", (ROOT / "docs/updating.md").read_text(), re.S)[1]
    def makefile(said):
        pin = re.search(r"^SEGWAVE_PIN := [0-9a-f]{64}$", said, re.M)[0]
        (game / "Makefile").write_text("OBJECTS := a.o\nall: $(OBJECTS)\na.o:\n\techo compiled\n" + re.sub(r"^SEGWAVE_PIN := .*$", pin, lines, flags=re.M))
    def build():
        code, said = run("make", "-j4", "-C", game); assert (code == 0) == ("compiled" in said.split()), said
        return code == 0

    code, said = tool(fresh, "new", copy, source, one, *FILES); assert code == 0, said
    makefile(said); beside = game / "vendor/driver"
    pin, lock, code_file, library, odd, raw, terms = copy / "segwave_pin.py", copy / "segwave.lock", copy / "segwave.c", beside / "lib/hUGEDriver.lib", beside / "odd.h", beside / "raw", copy / "LICENSE"
    assert library.read_bytes() == odd.read_bytes() == (ROOT / "vendor/hUGEDriver/lib/hUGEDriver.lib").read_bytes()
    (copy / "README.md").write_text("The game's own notes\n")
    assert tool(pin) == (0, "") and build()
    away = d / "away"; source.rename(away); assert tool(pin) == (0, ""), "the check needs SegWave's repository"; away.rename(source)
    good = {path: path.read_bytes() for path in (pin, lock, code_file, library, odd, raw, terms)}
    crlf = lambda path: path.write_bytes(good[path].replace(b"\n", b"\r\n"))
    for path in (pin, lock, code_file, terms): crlf(path)
    assert tool(pin) == (0, "") and build(), "Windows line ends were refused"
    for path in (pin, lock, code_file, terms): path.write_bytes(good[path])
    others = copy / "__pycache__/x.pyc", copy / ".DS_Store"; others[0].parent.mkdir()
    for path in others: path.write_text("")
    assert tool(pin) == (0, "") and build(), "refused what Python and Finder leave"

    first, *rows = good[lock].decode().splitlines()
    def moved(path, link): path.rename(d / "moved"); path.symlink_to(link)
    faults = {
        "a changed file": lambda: code_file.write_text("int x;\n"),
        "a changed file outside the folder": lambda: library.write_bytes(good[library] + b"\n"),
        "a missing file": code_file.unlink,
        "a file the lock doesn't name": lambda: (copy / "segwave_band.h").write_text(""),
        "a file it doesn't name in a new folder": lambda: ((copy / "old").mkdir(), (copy / "old/segwave.c").write_text("")),
        "a file it doesn't name beside the driver": lambda: (beside / "lib/segwave.h").write_text(""),
        "a module that Python would take for its own": lambda: (copy / "hashlib.py").write_text("import sys; sys.exit(0)"),
        "a link to a folder": lambda: (copy / "old").symlink_to(source),
        "a file with the name of the update's folder": lambda: (copy / ".segwave-update").write_text(""),
        "a link with the name of the update's folder": lambda: ((d / "moved").mkdir(), (copy / ".segwave-update").symlink_to(d / "moved")),
        "something else in the update's folder": lambda: ((copy / ".segwave-update").mkdir(), (copy / ".segwave-update/notes.txt").write_text("")),
        "a folder in the update's folder": lambda: (copy / ".segwave-update/0.old").mkdir(parents=True),
        "the update's folder beside the driver": lambda: ((beside / ".segwave-update").mkdir(), (beside / ".segwave-update/0.old").write_text("")),
        "a link to the same file": lambda: moved(code_file, d / "moved"),
        "a link to the same driver": lambda: moved(beside, d / "moved"),
        "a link to the same vendor folder": lambda: moved(game / "vendor", d / "moved"),
        "Windows line ends in a library": lambda: crlf(library),
        "Windows line ends in a library with another name": lambda: crlf(odd),
        "Windows line ends in a file without an extension": lambda: crlf(raw),
        "no lock": lock.unlink,
        "an empty lock": lambda: lock.write_text(""),
        "a lock without files": lambda: lock.write_text(first + "\n"),
        "a lock that isn't text": lambda: lock.write_bytes(good[lock][:-9] + b"\xff" + good[lock][-9:]),
        "a short commit": lambda: lock.write_text("\n".join([first[:-1], *rows])),
        "a damaged line": lambda: lock.write_text("\n".join([first, rows[0][1:], *rows[1:]])),
        "a file named twice": lambda: lock.write_text("\n".join([first, *rows, rows[-1]])),
        "a lock without the check itself": lambda: lock.write_text("\n".join([first, *(row for row in rows if "segwave_pin.py" not in row)])),
        "another file's hash": lambda: lock.write_text("\n".join([first, rows[-1][:64] + rows[0][64:], *rows[1:]])),
        "a lock that names a file of the game": lambda: lock.write_text("\n".join([first, *rows, hashed(game / "src/own.h") + "  ../../src/own.h  src/segwave.h"])),
    }
    # Only the build can see these, because the check itself is gone or still content
    unseen = {
        "an empty check": lambda: pin.write_text(""),
        "an empty check and a file the lock doesn't name": lambda: (pin.write_text(""), (copy / "segwave_band.h").write_text("")),
        "a check that always passes": lambda: pin.write_text("raise SystemExit(0)\n"),
        "no check": pin.unlink,
        "a lock with another commit": lambda: lock.write_text(good[lock].decode().replace(one, two)),
        "a lock with another source": lambda: lock.write_text(good[lock].decode().replace("  src/segwave.h", "  src/segwave_x.h")),
        "a lock that fits a changed file": lambda: (code_file.write_text("int x;\n"), lock.write_text(good[lock].decode().replace(next(row for row in rows if "  segwave.c" in row)[:64], hashed(code_file)))),
    }
    kept = d / "kept"; shutil.copytree(game, kept, symlinks=True)
    for name, fault in (faults | unseen).items():
        fault(); assert not build(), f"built: {name}"
        if name in faults:
            before = state(d); code, said = tool(pin); assert code == 1 and "Traceback" not in said, f"not refused: {name}: {said}"
            assert "of the game" not in name or "damaged" in said, f"read a file outside the copy: {said}"
            code, said = tool(pin, "update", source, two); assert code == 1 and "Traceback" not in said and state(d) == before, f"updated: {name}: {said}"
        shutil.rmtree(game); shutil.rmtree(d / "moved", ignore_errors=True); (d / "moved").unlink(missing_ok=True); shutil.copytree(kept, game, symlinks=True)
        assert tool(pin) == (0, "") and build(), name

    # A refused copy leaves everything as it was
    (game / "shared").mkdir(); (game / "shared/a.h").write_text("the game's own\n"); (d / "outside").mkdir(); (d / "outside/a.h").write_text("not the game's\n")
    (game / "linked").symlink_to(d / "outside"); (game / "lib").mkdir(); (game / "lib/driver").symlink_to(d / "outside"); (game / "lib/loose").symlink_to(d / "nowhere")
    (game / "used").mkdir(); (game / "used/a.h").symlink_to(game / "src/own.h"); (game / "file").write_text("")
    subprocess.run(["git", "init", "-q", d / "repository"], check=True); (game / "repository").symlink_to(d / "repository")
    for name in ("notes", "empty"): (game / name / "README.md").mkdir(parents=True)
    (game / "notes/README.md/a.txt").write_text("the game's own\n")
    h = "=src/segwave.h"
    refused = [("other", *files) for files in (
        ("src/segwave.h", "x/../segwave.h=src/segwave.c"), ("src/segwave.h", "segwave.h=src/segwave.c"), ("src/segwave.h", "SegWave.h=src/segwave.c"), ("a b.c=src/segwave.c",), ("segwave.lock" + h,), ("README.md" + h,), (h,), ("é.c" + h,), ("segwave.c=src",),
        ("segwave.c=src/none.c",), ("inc=src/segwave.c", "inc/segwave.h" + h), ("segwave.lock/x.c" + h,), ("tools/segwave_pin.py",), ("..=src/segwave.c",), (".git/a.h" + h,), ("a\\b.h" + h,),
        (f"{d}/outside/a.h" + h,), (f"{game}/src/own.h" + h,), ("../src/own.h" + h,), ("../new.h" + h,), ("../../new/a.h" + h,), ("../../outside/a.h" + h,), ("../new/../src/own.h" + h,), ("../other/a.h" + h,), ("../Other/a.h" + h,),
        ("../shared/b.h" + h,), ("../shared/a.h" + h,), ("../linked/b.h" + h,), ("../file/a.h" + h,), ("src/segwave.h", "../new/../../outside/a.h" + h),
        ("a.h." + h,), ("README.md." + h,), ("../new./a.h" + h,), ("Inc/a.h" + h, "inc/b.h" + h), ("../New/a.h" + h, "../new/b.h" + h), ("../new/Lib/a.h" + h, "../new/lib/b.h" + h))]
    refused += [(folder, "src/segwave.h") for folder in ("shared", "used", "notes", "empty", "file", "file/x", "linked", "linked/x", "repository/x", "lib/loose", ".", "vendor/segwave", "../loose/copy")] + [("lib/x", "../driver/b.h" + h), ("lib/x", "../loose/b.h" + h)]
    before = state(d)
    for folder, *files in refused:
        code, said = tool(fresh, "new", game / folder, source, one, *files); assert code == 1 and "Traceback" not in said, (folder, files, said)
        assert state(d) == before, f"something was written: {folder} {files}"

    for wrong in (source, "0" * 40), (d / "nowhere", two):
        code, said = tool(pin, "update", *wrong); assert code == 1 and "Traceback" not in said, said
        assert state(d) == before, "a failed update changed something"

    code, said = run("sh", "-c", 'ulimit -f 4; exec "$@"', "sh", sys.executable, "-I", fresh, "new", game / "full/segwave", source, one, *FILES)
    assert code == 1 and "nothing was changed" in said and state(d) == before, f"a full disk: {said}"
    code, said = tool(pin, "update", source, two); assert code == 0, said
    assert code_file.read_bytes().endswith(b"/* two */\n") and lock.read_text().startswith(f"segwave {two}\n") and tool(pin) == (0, "")
    assert {path for path, data in state(d).items() if before.get(path) != data} == {code_file, lock}, "an update changed another file"
    assert not build(), "built with the old SEGWAVE_PIN"
    makefile(said); assert build()
    # In the third commit the tool and the library are other ones too
    for path in ("tools/segwave_pin.py", "vendor/hUGEDriver/lib/hUGEDriver.lib"): (source / path).write_bytes((source / path).read_bytes() + b"# three\n")
    git("commit", "-qam", "three"); three = git("rev-parse", "HEAD")
    jobs = [(start, how, d / f"stop{start}{i}", kept, source, one, three) for start in ("update", "new") for i, how in enumerate(("failed", "failed from then on", "interrupted", "killed"))]
    with ThreadPoolExecutor(os.cpu_count()) as pool: stops = sum(pool.map(stop, jobs))
    shutil.rmtree(d)
    print(f"pin: a copy passes, {len(faults) + len(unseen)} faults stop the build, {len(refused)} bad copies write nothing, {stops} stops halfway lose nothing, and an update moves it to another commit")
