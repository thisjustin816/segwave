"""Writes src/songs.c: an original tune for the example. Four bars of 16 steps to a line, notes on the listed steps."""
import re, sys
NOTE = {n: i for i, n in enumerate(("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"))}
REST, CUT = 90, 0xE00


def bars(text, instrument):
    """'D5:0 A4:6 -:10 | ...': note and step, a dash for silence."""
    cells = [(REST, 0, 0)] * 64
    for b, bar in enumerate(text.split("|")):
        for item in bar.split():
            name, step = item.split(":")
            at = b * 16 + int(step)
            if name == "-": cells[at] = (REST, 0, CUT)
            else: cells[at] = (NOTE[name[:-1]] + (int(name[-1]) - 3) * 12, instrument, 0)
    return cells


def arpeggio(chords):
    return [(NOTE[c[i // 2 % 4][:-1]] + (int(c[i // 2 % 4][-1]) - 3) * 12, 2, 0) if i % 2 == 0 else (REST, 0, 0) for c in chords for i in range(16)]


def bass(roots): return bars("|".join(f"{r}:0 {r}:6 {r}:10 -:14" for r in roots), 1)
def fill(): return 4 * [(24, 1, 0) if i % 4 == 0 else (40, 2, 0) if i % 2 == 0 or i > 8 else (REST, 0, 0) for i in range(16)]      # the same in every bar, as it may play in any
def drums(): return [((24, 1, 0) if i % 16 in (0, 10) else (40, 2, 0) if i % 16 in (4, 12) else (60, 3, 0) if i % 2 == 0 else (REST, 0, 0)) for i in range(64)]


A = [("D4", "F4", "A4", "F4"), ("A#3", "D4", "F4", "D4"), ("F4", "A4", "C5", "A4"), ("C4", "E4", "G4", "E4")]
B = [("G4", "A#4", "D5", "A#4"), ("D4", "F4", "A4", "F4"), ("A#3", "D4", "F4", "D4"), ("A3", "C#4", "E4", "C#4")]
LEAD = {
    "own": ("D5:0 F5:6 E5:10 | D5:0 A#4:8 | C5:0 A4:6 C5:10 | E5:0 -:12", "D5:0 A#4:6 G4:10 | A4:0 D5:8 | F5:0 D5:8 | C#5:0 E5:8 -:14"),
    "march": ("D5:0 D5:3 D5:4 A4:8 D5:12 | F5:0 F5:3 F5:4 D5:8 A#4:12 | C5:0 C5:3 C5:4 F5:8 C5:12 | G5:0 E5:4 C5:8 -:12",
                "G5:0 G5:3 G5:4 D5:8 G5:12 | F5:0 F5:3 F5:4 D5:8 A4:12 | A#4:0 A#4:3 A#4:4 D5:8 F5:12 | E5:0 C#5:4 A4:8 -:12"),
    "skip": ("A5:0 -:1 A5:4 -:5 F5:6 -:7 D5:8 -:9 | A#5:2 -:3 F5:6 -:7 A#5:10 -:11 | A5:0 -:1 C6:4 -:5 A5:6 -:7 F5:8 -:9 | G5:2 -:3 E5:6 -:7 G5:10 -:11",
              "A#5:0 -:1 G5:4 -:5 A#5:6 -:7 D6:8 -:9 | A5:2 -:3 F5:6 -:7 D5:10 -:11 | F5:0 -:1 A#5:4 -:5 F5:6 -:7 D5:8 -:9 | E5:2 -:3 A5:6 -:7 C#6:10 -:11"),
    "slow": ("A4:0 | A#4:0 A4:8 | F4:0 | G4:0 -:14", "A#4:0 | A4:0 F4:8 | D5:0 | C#5:0 -:14"),
}
JINGLE = "D5:0 F5:3 A5:6 D6:9 -:14 | D5:0 -:8 | |"

out = ['/* Made by make_music.py. The tune is original and has the license of the rest of SegWave. */', '#include "songs.h"']
patterns = {}


def pattern(cells):
    if tuple(cells) not in patterns:
        patterns[tuple(cells)] = name = f"p{len(patterns)}"
        out.append(f"static const unsigned char {name}[] = {{{','.join('DN(%d,%d,0x%03X)' % c for c in cells)}}};")
    return patterns[tuple(cells)]


def order(name, *lines): out.append(f"static const unsigned char *const {name}[] = {{{', '.join(pattern(x) for x in lines)}}};")


order("harmony", arpeggio(A), arpeggio(B))
for name, two in LEAD.items(): order(name, *(bars(x, 1) for x in two))
order("low", bass(("D3", "A#3", "F3", "C3")), bass(("G3", "D3", "A#3", "A3")))
order("beat", drums(), drums())
none = [(REST, 0, 0)] * 64
order("win_1", bars(JINGLE.replace("5:", "4:").replace("D6:", "D5:"), 1)); order("win_2", bars(JINGLE, 1)); order("win_3", none)
for level, volume in enumerate((None, 2, 5, 8)):
    out.append(f"static const hUGEDutyInstr_t duty_{level}[] = {{ {{8, 0x80, 0xA3, 0, 0x80}}, {{8, 0x40, {'0x08' if volume is None else hex(volume << 4 | 2)}, 0, 0x80}} }};")
out.append("""static const void *const levels[] = { duty_0, duty_1, duty_2, duty_3 };
static const unsigned char *const *const melodies[] = { march, skip, slow };
static const hUGEWaveInstr_t wave[] = { {0, 0x20, 0, 0, 0x80} };
static const hUGENoiseInstr_t noise[] = { {0xA1, 0, 0x00, 0, 0}, {0x72, 0, 0x00, 0, 0}, {0x31, 0, 0x80, 0, 0} };
static const unsigned char waves[] = { 0x01, 0x23, 0x45, 0x67, 0x89, 0xAB, 0xCD, 0xEF, 0xFE, 0xDC, 0xBA, 0x98, 0x76, 0x54, 0x32, 0x10 };
static const unsigned char four = 4, two = 2;
static const hUGESong_t tune = { 7, &four, harmony, own, low, beat, duty_3, wave, noise, 0, waves };
const hUGESong_t win = { 6, &two, win_1, win_2, win_3, win_3, duty_3, wave, noise, 0, waves };
const SegwaveSong theme = { &tune, melodies, levels, %s };""" % pattern(fill()))
open(sys.argv[1], "w").write("\n".join(out) + "\n")
