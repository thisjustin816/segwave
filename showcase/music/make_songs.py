"""python3 make_songs.py OUT: writes the songs as C. All of it is new.

A bar has 16 steps, a pattern four bars. 'D#5:3' is a note on a step, '-:6' the end of the one before. An instrument
can be named in front of a bar's notes with '@2'."""
import sys
from pathlib import Path
NOTE = {n: i for i, n in enumerate(("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"))}
REST, CUT = 90, 0xE00
SPEED = 7                               # frames to a step, 129 beats a minute
# The pulse channels' instruments
CHORD, LEAD, W, H, O, HARP, PAD, HORN = range(1, 9)


def key(name): return NOTE[name[:-1]] + (int(name[-1]) - 2) * 12       # C4 is middle C; the wave channel sounds an octave lower


def bars(text, instrument=1, vibrato=0):
    """Any number of bars, split by |. A note that lasts six steps or more gets the vibrato, from its second step."""
    parts = text.split("|"); cells = [(REST, 0, 0)] * (16 * len(parts)); last = None
    for b, bar in enumerate(parts):
        for item in bar.split():
            if item[0] == "@": instrument = int(item[1:]); continue
            name, step = item.split(":"); at = b * 16 + int(step)
            cells[at] = (REST, 0, CUT) if name == "-" else (key(name), instrument, 0)
    if vibrato:
        begins = [i for i, c in enumerate(cells) if c != (REST, 0, 0)] + [len(cells)]
        for a, z in zip(begins, begins[1:]):
            if cells[a][0] != REST and z - a >= 6:
                for i in range(a + 3, z): cells[i] = (REST, 0, 0x400 | vibrato)
    return cells


def rolled(chords, order, instrument, steps=range(0, 16, 2)):
    """A chord a bar, a note at a time."""
    cells = []
    for chord in chords:
        bar = [(REST, 0, 0)] * 16
        for n, s in enumerate(steps): bar[s] = (key(chord.split()[order[n % len(order)]]), instrument, 0)
        cells += bar
    return cells


KICK, SNARE, HAT, OPEN, SHAKE = 1, 2, 3, 4, 5
def drums(kick, snare, hat, open_=(), shake=(), times=4):
    bar = []
    for s in range(16):
        bar.append((30, KICK, 0) if s in kick else (42, SNARE, 0) if s in snare else (60, OPEN, 0) if s in open_ else (62, HAT, 0) if s in hat else (58, SHAKE, 0) if s in shake else (REST, 0, 0))
    return bar * times


# ---------------------------------------------------------------- the line: the title and who
LINE_CHORDS = ["D#4 G4 A#4 D5", "D#4 G4 A4 C5", "D#4 G4 A#4 D5", "D#4 G4 A4 C5", "C4 D#4 G4 G#4", "D4 F4 G4 A#4", "C4 D#4 F4 G#4", "D4 F4 G4 B4"]
LINE = dict(
    chords=rolled(LINE_CHORDS, (0, 2, 1, 3), CHORD, (2, 5, 8, 11, 14)),
    bass=bars("C3:0 C3:3 C4:6 A#3:10 G3:12 D#3:14 | F3:0 F3:3 F4:6 D#4:10 C4:12 A3:14 | C3:0 C3:3 C4:6 A#3:10 G3:12 D#3:14 | F3:0 F3:3 A3:6 C4:10 A3:12 G3:14"
              "| G#3:0 G#3:3 D#4:6 C4:10 G#3:12 D#3:14 | G3:0 G3:3 D4:6 A#3:10 G3:12 D3:14 | F3:0 F3:3 C4:6 G#3:10 F3:12 C3:14 | G3:0 G3:3 D4:6 F4:10 D4:12 B3:14"),
    drums=drums((0, 8, 10), (4, 12), range(0, 16, 2), open_=(14,), shake=(1, 7, 9)) * 2,
    fill=drums((0, 8), (4, 10, 12, 13, 14, 15), (2, 6), shake=(1, 3, 5, 7)),
    title=bars("C5:0 D#5:3 D5:6 A#4:10 | C5:0 A4:6 G4:10 -:15 | C5:0 D#5:3 D5:6 G5:10 | F5:0 D#5:6 C5:10 -:15"
               "| D#5:0 G5:3 D#5:6 C5:10 | D5:0 A#4:6 G4:10 -:15 | C5:0 G#4:4 C5:8 D#5:12 | D5:0 C5:4 B4:8 -:15", LEAD, 0x32),
    w=bars("G3:0 C4:8 | A3:0 C4:6 -:14 | D#4:0 D4:6 C4:10 | A3:0 F3:8 -:14 | G#3:0 C4:8 | A#3:0 G3:8 -:14 | G#3:0 F3:6 G#3:12 | G3:0 B3:6 D4:12", W, 0x43),
    h=bars("G5:0 -:1 D#5:3 -:4 G5:6 -:7 A#5:10 -:11 | A5:0 -:1 F5:3 -:4 C5:6 -:7 F5:10 -:11 | G5:0 -:1 D#5:3 -:4 G5:6 -:7 C6:10 -:11 | A5:0 -:1 C6:3 -:4 A5:6 -:7 F5:10 -:11 F5:12 -:13"
           "| G#5:0 -:1 G5:3 -:4 D#5:6 -:7 C5:10 -:11 | A#5:0 -:1 G5:3 -:4 D5:6 -:7 F5:10 -:11 | G#5:0 -:1 F5:3 -:4 C5:6 -:7 D#5:10 -:11 | D5:0 -:1 F5:3 -:4 G5:6 -:7 B5:10 -:11 D6:12 -:13", H),
    o=bars("C4:0 D#4:2 G4:4 A#4:6 C5:8 A#4:10 G4:12 D#4:14 | C4:0 F4:2 A4:4 C5:6 D#5:8 C5:10 A4:12 F4:14 | C4:0 D#4:2 G4:4 C5:6 D#5:8 C5:10 G4:12 D#4:14 | A3:0 C4:2 F4:4 A4:6 C5:8 A4:10 F4:12 C4:14"
           "| C4:0 D#4:2 G#4:4 C5:6 D#5:8 C5:10 G#4:12 D#4:14 | A#3:0 D4:2 G4:4 A#4:6 D5:8 A#4:10 G4:12 D4:14 | C4:0 F4:2 G#4:4 C5:6 F5:8 C5:10 G#4:12 F4:14 | G3:0 D4:2 G4:4 B4:6 D5:8 F5:10 D5:12 B4:14", O))

# ---------------------------------------------------------------- near: a slow song with a harp that comes closer
NEAR_CHORDS = ["D#4 G4 A#4 D5 G5", "D4 G4 A#4 D5 F5", "C4 D#4 G4 C5 D#5", "D4 F4 A#4 C5 F5", "C4 D#4 G4 A#4 D#5", "C4 D#4 G#4 C5 D#5", "C4 F4 G#4 C5 D#5", "D4 F4 A#4 D5 G#5"]
NEAR = dict(
    harp=rolled(NEAR_CHORDS, (0, 1, 2, 3, 4, 3, 2, 1), HARP, range(0, 16, 1)),
    song=bars("A#4:0 G4:8 | A#4:0 D5:8 | C5:0 D#5:8 | D5:0 A#4:8 -:14 | G4:0 A#4:8 | C5:0 G#4:8 | C5:0 D#5:6 F5:12 | D5:0 -:14", PAD, 0x42),
    bass=bars("D#3:0 A#3:8 | G3:0 D3:8 | G#3:0 D#3:8 | A#3:0 F3:8 | C3:0 G3:8 | G#3:0 D#3:8 | F3:0 C4:8 | A#3:0 F3:8 G#3:12"),
    drums=drums((0,), (), (8,), shake=(4, 12, 14)) * 2)

# ---------------------------------------------------------------- ? ! . : a march in C major, with a fanfare
MARKS_CHORDS = ["E4 G4 A4 C5", "E4 G4 A4 C5", "D4 F4 A4 C5", "D4 F4 G4 B4"]
MARKS = dict(
    chords=rolled(MARKS_CHORDS, (0, 2, 1, 3), CHORD, (2, 3, 6, 10, 11, 14)),
    song=bars("G4:0 C5:4 E5:6 D5:10 | C5:0 A4:6 -:12 | A4:0 D5:4 F5:6 E5:10 | D5:0 B4:6 G4:10 -:14", LEAD, 0x32),
    bass=bars("C3:0 G3:4 C4:8 G3:12 | A3:0 E3:4 A3:8 E3:12 | D3:0 A3:4 D4:8 A3:12 | G3:0 D3:4 G3:8 B3:12"),
    drums=drums((0, 8), (4, 12), (2, 6, 10), open_=(14,), shake=(3, 11, 15)))
FANFARE = dict(         # one bar and a half, then it is over
    one=bars("E4:0 E4:2 E4:3 G4:4 C5:6 B4:9 C5:12 | G4:0 -:7 | |", HORN),
    two=bars("G4:0 G4:2 G4:3 C5:4 E5:6 D5:9 F5:12 | E5:0 -:7 | |", HORN),
    bass=bars("C3:0 C3:4 A3:6 G3:9 F3:12 | C3:0 -:7 | |"),
    drums=[(42, SNARE, 0) if s in (0, 2, 3, 4, 6, 9, 12) else (30, KICK, 0) if s == 16 else (REST, 0, 0) for s in range(64)])

out, patterns = [], {}


def pattern(cells):
    assert len(cells) == 64, len(cells)
    if tuple(cells) not in patterns:
        name = patterns[tuple(cells)] = f"p{len(patterns)}"
        out.append(f"static const unsigned char {name}[] = {{{','.join('DN(%d,%d,0x%03X)' % c for c in cells)}}};")
    return patterns[tuple(cells)]


def order(name, cells):
    parts = [pattern(cells[i:i + 64]) for i in range(0, len(cells), 64)]
    out.append(f"static const unsigned char *const {name}[] = {{ {', '.join(parts)} }};")
    return len(parts)


# sweep, duty and length, envelope, table, mask. The harp is the one that follows the level.
def pulses(harp):
    kinds = {CHORD: (0x40, 0x72), LEAD: (0x40, 0x94), W: (0x80, 0x96), H: (0x00, 0xB1), O: (0x40, 0x92), HARP: (0x40, harp), PAD: (0x80, 0x87), HORN: (0x80, 0xB4)}
    return ", ".join("{ 8, 0x%02X, 0x%02X, 0, 0x80 }" % kinds[k] for k in sorted(kinds))


def main(path):
    out.append('/* Made by music/make_songs.py */\n#pragma bank 2\n#include "songs.h"')
    n = {"line": order("line_1", LINE["chords"])}
    for name in ("title", "w", "h", "o"): order("line_" + name, LINE[name])
    order("line_3", LINE["bass"]); order("line_4", LINE["drums"])
    fill = pattern(LINE["fill"])
    n["near"] = order("near_1", NEAR["harp"]); order("near_2", NEAR["song"]); order("near_3", NEAR["bass"]); order("near_4", NEAR["drums"])
    n["marks"] = order("marks_1", MARKS["chords"]); order("marks_2", MARKS["song"]); order("marks_3", MARKS["bass"]); order("marks_4", MARKS["drums"])
    n["fanfare"] = order("fanfare_1", FANFARE["one"]); order("fanfare_2", FANFARE["two"]); order("fanfare_3", FANFARE["bass"]); order("fanfare_4", FANFARE["drums"])
    for level, harp in enumerate((0x08, 0x31, 0x52, 0x82)): out.append(f"static const hUGEDutyInstr_t duty_{level}[] = {{ {pulses(harp)} }};")
    out.append("""static const void *const levels[] = { duty_0, duty_1, duty_2, duty_3 };
static const hUGEWaveInstr_t wave[] = { { 0, 0x40, 0, 0, 0x80 } };
/* kick, snare, hat, open hat, shaker */
static const hUGENoiseInstr_t noise[] = { { 0xA1, 0, 0x00, 0, 0 }, { 0x82, 0, 0x00, 0, 0 }, { 0x31, 0, 0x00, 0, 0 }, { 0x43, 0, 0x00, 0, 0 }, { 0x21, 0, 0x00, 0, 0 } };
static const unsigned char waves[] = { 0x02, 0x46, 0x8A, 0xCE, 0xFF, 0xFE, 0xED, 0xDC, 0xBA, 0x98, 0x76, 0x54, 0x32, 0x21, 0x10, 0x00 };
static const unsigned char *const *const line_melodies[] = { line_w, line_h, line_o };""")
    for name, two in (("line", "line_title"), ("near", "near_2"), ("marks", "marks_2"), ("fanfare", "fanfare_2")):
        out.append(f"static const unsigned char {name}_count = {n[name] * 2};")
        out.append(f"{'const' if name == 'fanfare' else 'static const'} hUGESong_t {name}_song = {{ {SPEED}, &{name}_count, {name}_1, {two}, {name}_3, {name}_4, duty_3, wave, noise, 0, waves }};")
    out.append(f"const SegwaveSong line = {{ &line_song, line_melodies, 0, {fill} }};\nconst SegwaveSong near_ = {{ &near_song, 0, levels, 0 }};\nconst SegwaveSong marks = {{ &marks_song, 0, 0, 0 }};")
    Path(path).write_text("\n".join(out) + "\n")


if __name__ == "__main__": main(sys.argv[1])
