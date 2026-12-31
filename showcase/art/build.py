"""python3 build.py OUT: writes the line as C, tiles and all.

The strip is 224 columns, and the console holds a window of them. Every distinct tile gets one place in video memory
for the whole strip, shared only with tiles that are never in the window with it, so that a column can be loaded from
either side without a look at what is in use."""
import sys
from pathlib import Path
import numpy as np
from mockup import COLORS, BALL
from strip import strip, NAMES, PITCH
from words import BASE

WINDOW = 34             # columns that may be loaded at once, and two to spare
SLOTS = 256
px = strip()
COLS = px.shape[1] // 8
cells = px.reshape(18, 8, COLS, 8).swapaxes(1, 2)


def two_bits(cell):
    rows = []
    for row in cell:
        rows += [sum(int(v & 1) << 7 - i for i, v in enumerate(row)), sum(int(v >> 1) << 7 - i for i, v in enumerate(row))]
    return bytes(rows)


ids, tiles, where = {}, [], {}
grid = np.zeros((18, COLS), int)
for c in range(COLS):
    for r in range(18):
        data = two_bits(cells[r, c])
        if data not in ids: ids[data] = len(tiles); tiles.append(data)
        grid[r, c] = ids[data]; where.setdefault(ids[data], set()).add(c)

# The plain ground stays loaded, because a letter that leaves is replaced by it
plain = next(c for c in range(COLS) if 21 <= c % PITCH <= 30 and c // PITCH == NAMES.index("who"))
always = {int(t) for t in grid[:, plain]} | {ids[bytes(16)]}
near = {t: set(range(COLS)) if t in always else {(c + d) % COLS for c in cs for d in range(-WINDOW + 1, WINDOW)} for t, cs in where.items()}
slot = {}
for t in sorted(where, key=lambda t: (t not in always, min(where[t]))):
    taken = {slot[u] for u in slot if u in always or near[t] & where[u] or t in always}
    slot[t] = next(s for s in range(SLOTS) if s not in taken)
BLANK = slot[ids[bytes(16)]]


def rgb(s): return tuple(int(s[i:i + 2], 16) // 8 for i in (0, 2, 4))
def word(c): return c[0] | c[1] << 5 | c[2] << 10
def mix(a, b, k): return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


GLOW = [0.2, 0.34, 0.46, 0.58, 0.7, 0.8, 0.9, 1.0]      # from a silent stripe to a note just struck


def c_array(name, kind, values, per=24):
    lines = [",".join(map(str, values[i:i + per])) for i in range(0, len(values), per)]
    return f"const {kind} {name}[] = {{\n" + ",\n".join(lines) + "\n};\n"


def ball(r, hole=0):
    """Two 8 by 16 objects, one flat color, its middle at 8, 8. The one that chases it has a hole."""
    y, x = np.mgrid[0:16, 0:16] - 7.5
    on = ((x * x + y * y <= r * r) & (x * x + y * y >= hole * hole)).astype(int) * 3
    return b"".join(two_bits(on[q:q + 8, p:p + 8]) for p in (0, 8) for q in (0, 8))


def main(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    lists, starts = [], []
    for c in range(COLS):
        starts.append(len(lists))
        own = sorted({int(t) for t in grid[:, c]} - always)
        lists.append(len(own))
        for t in own: lists += [slot[t], t & 255, t >> 8]
    colors = []
    for n in NAMES:
        ground, *inks = map(rgb, COLORS[n])
        colors += [word(ground), word(rgb(BALL[n]))] + [word(mix(ground, ink, k)) for ink in inks for k in GLOW]
    head = "/* Made by art/build.py */\n"
    (out / "art.h").write_text(head + f"""#ifndef ART_H
#define ART_H
#include <gbdk/platform.h>
#define COLUMNS {COLS}u
#define WORDS {len(NAMES)}u
#define PITCH {PITCH}u
#define GROUND_LINE {BASE}u
#define BLANK {BLANK}u
#define SLOTS {SLOTS}u
#define GLOWS {len(GLOW)}u
#define COLORS_OF_A_WORD {2 + 3 * len(GLOW)}u
enum {{ {', '.join('W_' + n.upper() for n in NAMES)} }};
#define ART_BANK 3
#define LIST_BANK 4
extern const uint8_t art_tiles[], art_map[], art_plain[], art_ball[];      /* ART_BANK */
extern const uint16_t art_colors[];
extern const uint8_t art_lists[], art_always[];                /* LIST_BANK */
extern const uint16_t art_starts[];
#endif
""")
    (out / "art_tiles.c").write_text(head + '#pragma bank 3\n#include "art.h"\n' + c_array("art_tiles", "uint8_t", [b for t in tiles for b in t])
        + c_array("art_map", "uint8_t", [slot[int(grid[r, c])] for c in range(COLS) for r in range(18)], 18) + c_array("art_plain", "uint8_t", [slot[int(t)] for t in grid[:, plain]])
        + c_array("art_ball", "uint8_t", [b for r in (3.2, 4.6, 6.1, 7.6) for b in ball(r)] + list(ball(7.6, 4.6))) + c_array("art_colors", "uint16_t", colors))
    (out / "art_lists.c").write_text(head + '#pragma bank 4\n#include "art.h"\n' + c_array("art_lists", "uint8_t", lists) + c_array("art_starts", "uint16_t", starts)
        + c_array("art_always", "uint8_t", [len(always)] + [v for t in sorted(always) for v in (slot[t], t & 255, t >> 8)]))
    print(f"{len(tiles)} tiles in {max(slot.values()) + 1} places, {len(always)} always there; lists of {len(lists)} bytes")


if __name__ == "__main__": main(sys.argv[1])
