"""Listens to the whole cartridge while it plays itself, in Press Any's emulator.

    sound.py ROM [dmg] [mute | drone]

It sounds from its first note on. No hush is longer than a third of a second, except at the full stop of ? ! ., where
nothing at all sounds until the ball moves again. Two faults have to be noticed: `mute` turns the sound off for half a
second in the middle of a word, and `drone` leaves a note on through the full stop."""
from play import *

RATE, WINDOW, LONGEST = 48000, 480, 0.34

if __name__ == "__main__":
    color = "dmg" not in sys.argv; g = Player(sys.argv[1], color=color); g.record = True
    g.poke(g.at("main.alone"), 1)                       # it would begin after 40 seconds
    words, stops, at, stopped = [(0, 0)], [], 0, None
    for n in range(12000):
        g.poke(g.at("main.alone"), 1) if n == 2 else None
        if "mute" in sys.argv and n in (3000, 3030): g.poke(0xFF25, 0 if n == 3000 else 0xFF)
        g.tick(); at += len(g.audio[-1]) if g.audio else 0
        if stopped is None and "drone" in sys.argv and g.get("music_stopped") == 1:
            g.poke(0xFF16, 0x80); g.poke(0xFF17, 0x80); g.poke(0xFF18, 0x00); g.poke(0xFF19, 0x87)
        if n > 2 and g.word != words[-1][0]:
            if g.word == 0 and len(words) > 1: break
            words.append((g.word, at))
        now = g.get("music_stopped") == 1
        if now and stopped is None: stopped = at
        if not now and stopped is not None: stops.append((stopped, at)); stopped = None
    a = g.sound().astype(float); a = a - a.mean(axis=0)
    level = np.sqrt((a[:len(a) // WINDOW * WINDOW].reshape(-1, WINDOW * 2) ** 2).mean(axis=1))
    usual = np.median(level); quiet = level < usual / 15
    bad, longest = [], {}
    first = int(np.argmax(~quiet)) / 100
    if first > 0.6: bad.append(f"the first note comes after {first:.2f} s")
    run = 0
    for i, q in enumerate(list(quiet) + [False]):
        if q: run += 1; continue
        if run:
            start, end = (i - run) * WINDOW, i * WINDOW
            word = [w for w, t in words if t <= start][-1]
            if any(s - RATE // 2 < start and end < e + RATE // 4 for s, e in stops) or i - run == 0: pass
            else:
                longest[word] = max(longest.get(word, 0), run / 100)
                if run / 100 > LONGEST: bad.append(f"{run / 100:.2f} s of silence in {NAMES[word]}, {start / RATE:.1f} s in")
        run = 0
    if len(words) != 7 or [w for w, _ in words] != list(range(7)): bad.append(f"it played {[NAMES[w] for w, _ in words]}")
    if not stops: bad.append("there was no full stop")
    for s, e in stops:
        rest = level[(s + RATE // 20) // WINDOW + 1:e // WINDOW - 1]
        if len(rest) < 100 or rest.max() > usual / 50: bad.append(f"the full stop is not silent: {rest.max():.0f} against {usual:.0f} for {len(rest) / 100:.1f} s")
    print(f"{'FAIL' if bad else 'PASS'} {len(a) / RATE:.0f} s{'' if color else ' dmg'} | first note after {first:.2f} s | longest hush by word",
          {NAMES[w]: longest.get(w, 0) for w, _ in words}, f"| full stop silent for {[round((e - s) / RATE, 1) for s, e in stops]} s |", "; ".join(bad[:4]))
    sys.exit(bool(bad))
