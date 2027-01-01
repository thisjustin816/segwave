#!/usr/bin/env python3
"""Keeps a game's copy of SegWave at one commit. The copy has this file and segwave.lock, which names the commit and has each file's SHA-256.

    python3 vendor/segwave/segwave_pin.py
        Checks the copy, with no network and no SegWave checkout. The game's build runs it every time and stops if it fails.
    python3 vendor/segwave/segwave_pin.py update SEGWAVE COMMIT
        Copies the same files from another commit of the checkout SEGWAVE, and writes the new lock. The copy has to pass the check first.
    python3 SEGWAVE/tools/segwave_pin.py new FOLDER SEGWAVE COMMIT FILE ...
        Starts a copy in the game's Git repository. Each FILE is a path in SegWave, or PLACE=PATH to put it somewhere else, seen from FOLDER.

A place is in FOLDER, or in a folder of its own beside it, such as ../hUGEDriver/lib/hUGEDriver.lib. Those folders belong to the copy: the
check refuses any file there that the lock doesn't name, except the game's own README.md in FOLDER. Nothing is written until every place
has passed, `new` replaces no file, and `update` replaces only what the lock names. If one of them fails, it puts everything back. If it was
killed halfway, or couldn't put everything back, run the same update again, or delete the new copy and start over.

`new` and `update` print the SHA-256 of this file and the lock together. The game's build keeps it and compares it first, because neither
file can vouch for itself. docs/updating.md has the lines for a Makefile.
"""
import hashlib, os, re, shutil, subprocess, sys
from pathlib import Path

SELF, LOCK, OWN = "segwave_pin.py", "segwave.lock", "README.md"
STAGE = ".segwave-update"                                # In FOLDER, only while files are being replaced
TEXT = {".asm", ".c", ".h", ".inc", ".md", ".py", ".sh"}
LEFT = {"__pycache__", ".DS_Store"}                      # What Python and the Mac's Finder leave behind


def digest(path, data):
    # Git may give text files Windows line ends in a checkout there. In any other file that is damage. PATH is the one in SegWave.
    return hashlib.sha256(data.replace(b"\r\n", b"\n") if Path(path).suffix in TEXT or path == "LICENSE" else data).hexdigest()


def unfit(folder, places):
    """What is wrong with where the files go, by their names alone. The Mac and Windows take A.c and a.c for the same file, and Windows takes a. for a."""
    whole = [f"{folder.name}/{LOCK}", f"{folder.name}/{OWN}"]
    for place in places:
        inside = place.removeprefix("../")
        parts = inside.split("/")
        if not all(re.fullmatch(r"\w([\w.+-]*[\w+-])?", part, re.A) and part not in LEFT for part in parts): return f"{place}: not a plain path in the folder or in one beside it"
        if inside != place and (len(parts) < 2 or parts[0].lower() == folder.name.lower()): return f"{place}: not in a folder of its own beside the copy"
        whole.append(inside if inside != place else f"{folder.name}/{place}")
    above = {name[:i] for name in whole for i, c in enumerate(name) if c == "/"}
    if len({name.lower() for name in above}) != len(above): return "one folder has two spellings"
    whole = [name.lower() for name in whole]
    if len(set(whole)) != len(whole): return f"two files have the same place, or one has the place of {LOCK} or {OWN}"
    if {name.lower() for name in above} & set(whole): return "a file has the place of a folder"


def owned(folder, places):
    return [folder] + [folder.parent / name for name in sorted({place.split("/")[1] for place in places if place.startswith("../")})]


def links(folder, places):
    """The links on the way to the files, from the outermost Git repository on. A copy without Git is looked at from the folder on."""
    root = ([up for up in folder.parents if (up / ".git").exists()] or [folder.parent])[-1]
    ways = {way for path in (folder / LOCK, *(Path(os.path.normpath(folder / place)) for place in places)) for way in (path, *path.parents) if root in way.parents}
    return sorted(str(way) for way in ways if way.is_symlink())


def read(folder):
    """The commit, and {place: (SHA-256, path in SegWave)}."""
    try: lines = (folder / LOCK).read_text("ascii").splitlines()
    except OSError: sys.exit(f"{folder}: no {LOCK}")
    except UnicodeError: sys.exit(f"{folder / LOCK}: damaged")
    first = re.fullmatch(r"segwave ([0-9a-f]{40})", lines[0]) if lines else None
    rows = [re.fullmatch(r"([0-9a-f]{64})  (\S+)  (\S+)", line) for line in lines[1:]]
    files = {row[2]: (row[1], row[3]) for row in rows if row}
    if not first or None in rows or len(files) != len(rows) or SELF not in files or unfit(folder, files): sys.exit(f"{folder / LOCK}: damaged")
    return first[1], files


def check(folder, fresh=None):
    """FRESH is what an update will write. If one stopped halfway before, some files are already the new ones."""
    commit, files = read(folder)
    halfway = os.path.lexists(folder / STAGE)
    wrong = [f"{way} is a link" for way in links(folder, files)]
    if halfway and foreign(folder / STAGE): wrong.append(f"{STAGE} has something that no update put there")
    for place, (want, source) in files.items():
        path = folder / place
        if not path.is_file(): wrong.append(f"{place} is missing")
        elif digest(source, now := path.read_bytes()) != want and not (halfway and fresh and now == fresh[place]): wrong.append(f"{place} was changed")
    known = {os.path.normpath(folder / place) for place in (*files, LOCK, OWN)}
    def unread(e): sys.exit(f"{folder}: can't be searched: {e}")
    for top in owned(folder, files):
        for at, inside, names in os.walk(top, onerror=unread):
            if at == str(folder) and STAGE in inside: inside.remove(STAGE)
            linked = [name for name in inside if os.path.islink(os.path.join(at, name))]
            inside[:] = sorted(name for name in inside if name not in LEFT)
            extra = {os.path.join(at, name) for name in names + linked if name not in LEFT} - known
            wrong += [f"{os.path.relpath(path, folder)} isn't in {LOCK}" for path in sorted(extra)]
    if halfway and (wrong or fresh is None): sys.exit(f"{folder}: an update stopped halfway, so run it again with the same commit{'. Now it finds this: ' * bool(fresh)}{', '.join(wrong if fresh else [])}")
    if wrong: sys.exit(f"{folder}: not SegWave {commit[:7]}: {', '.join(wrong)}. Change SegWave itself, then run {SELF} update.")
    return commit, files


def fetch(checkout, commit, places):
    """What goes where, with the lock last."""
    git = lambda *a: subprocess.run(["git", "-C", checkout, *a], check=True, capture_output=True).stdout
    try:
        commit = git("rev-parse", "--verify", f"{commit}^{{commit}}").decode().strip()
        data = {place: git("cat-file", "blob", f"{commit}:{path}") for place, path in places.items()}
    except subprocess.CalledProcessError as e: sys.exit(f"{checkout}: {e.stderr.decode().strip()}")
    rows = [f"{digest(path, data[place])}  {place}  {path}" for place, path in sorted(places.items())]
    return data | {LOCK: ("\n".join([f"segwave {commit}", *rows]) + "\n").encode()}


def foreign(stage):
    return stage.is_symlink() or not stage.is_dir() or any(not re.fullmatch(r"\d+\.(new|old)", path.name) for path in stage.iterdir())


def write(folder, data):
    """Puts every file in its place, or none. The caller has looked at every place. All the writing is done in STAGE, and then each file is
    moved to its place at once. So a full disk stops it before anything is replaced, and another name (a hard link) of an old file keeps it."""
    stage, halfway, made, moves, done = folder / STAGE, os.path.lexists(folder / STAGE), [], [], []
    def enter(way):
        for up in reversed([way, *way.parents]):
            if not up.exists(): made.append(up); up.mkdir()
    def clear():
        for path in list(stage.iterdir()): path.unlink()
    try:
        enter(folder)
        stage.mkdir(exist_ok=True); clear()
        for i, (place, content) in enumerate(data.items()):
            path, new, old = Path(os.path.normpath(folder / place)), stage / f"{i}.new", stage / f"{i}.old"
            there = path.exists()
            if there and path.read_bytes() == content: continue
            new.write_bytes(content)
            if there: shutil.copy2(path, old); shutil.copymode(path, new)
            enter(path.parent)
            moves.append((new, path, old if there else None))
        for move in moves:
            done.append(move); os.replace(*move[:2])
    except BaseException as e:
        try:
            for _, path, old in reversed(done):
                if old: os.replace(old, path)
                else: path.unlink(missing_ok=True)
            if stage.exists():
                clear()
                if not halfway: stage.rmdir()              # Else it still marks that some files are the new ones
            for up in reversed(made):
                if up.exists(): up.rmdir()
        except OSError as also: sys.exit(f"{folder}: stopped halfway: {e}, and then: {also}. Run the update again with the same commit, or delete a new copy.")
        if not isinstance(e, OSError): raise
        sys.exit(f"{folder}: nothing was changed: {e}")
    try: clear(); stage.rmdir()
    except OSError as e: sys.exit(f"{folder}: every file is in its place, but {STAGE} is still there: {e}. Run the update again with the same commit.")


def copy(folder, data):
    write(folder, data)
    commit, files = check(folder)
    print(f"{folder}: {len(files)} files from SegWave {commit[:7]}. The game's build needs this:")
    print("SEGWAVE_PIN := " + hashlib.sha256((data[SELF] + data[LOCK]).replace(b"\r", b"")).hexdigest())


def update(folder, checkout, commit):
    data = fetch(checkout, commit, {place: path for place, (_, path) in read(folder)[1].items()})
    check(folder, data)
    copy(folder, data)


def new(folder, checkout, commit, files):
    pairs = [file.split("=", 1) if "=" in file else (file.rsplit("/", 1)[-1], file) for file in files]
    places = {SELF: f"tools/{SELF}", **dict(pairs)}
    if not all(re.fullmatch("[!-~]+", name) for pair in pairs for name in pair): sys.exit("A place or path can only have ASCII characters, with no spaces, and can't be empty.")
    if len(places) != len(pairs) + 1: sys.exit("Two files have the same place. Give each its own, as PLACE=PATH.")
    if wrong := unfit(folder, places): sys.exit(f"{folder}: {wrong}.")
    if not any((up / ".git").exists() for up in folder.parents): sys.exit(f"{folder}: not a folder in a Git repository.")
    if linked := links(folder, places): sys.exit(f"{folder}: {', '.join(linked)} is a link.")
    for top in owned(folder, places):
        try: there = {name for name in os.listdir(top) if name not in LEFT} - ({OWN} if (folder / OWN).is_file() and top == folder else set())
        except FileNotFoundError: continue
        except OSError as e: sys.exit(f"{folder}: {e}")
        if there: sys.exit(f"{top}: already has {', '.join(sorted(there))}. A new copy needs a folder of its own.")
    copy(folder, fetch(checkout, commit, places))


if __name__ == "__main__":
    here, args = Path(os.path.abspath(__file__)).parent, sys.argv[1:]
    if not args: check(here)
    elif args[0] == "update" and len(args) == 3: update(here, *args[1:])
    elif args[0] == "new" and len(args) > 4: new(Path(os.path.abspath(args[1])), args[2], args[3], args[4:])
    else: sys.exit(__doc__)
