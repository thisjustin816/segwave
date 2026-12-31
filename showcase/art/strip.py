"""The whole line as one strip of tiles: a word on each screen, and twelve columns of ground between two words."""
import numpy as np
import words
from line import Line
from words import BASE

PITCH = 32                          # columns from one word to the next, as wide as the console's map
NAMES = [w.__name__ for w in words.WORDS]


def spacer(kind):
    l = Line((PITCH - 20) * 8)
    w = l.px.shape[1]
    if kind == "title": l.path([(0, 126), (30, 126, 14), (60, BASE, 14), (w, BASE)])
    elif kind == "run": l.path([(0, BASE), (40, BASE, 16), (40, 52, 16), (w, 52)])           # up to the question mark
    elif kind == "marks": l.straight(30, BASE, w, BASE)                                      # a new line starts
    elif kind == "on": l.path([(0, BASE), (40, BASE, 16), (40, 52, 16), (w, 52)])            # up to the title again
    else: l.straight(0, BASE, w, BASE)
    return l.px


def strip():
    return np.concatenate([part for word in words.WORDS for part in (word().px, spacer(word.__name__))], axis=1)


if __name__ == "__main__":
    px = strip(); cols = px.shape[1] // 8
    cells = px.reshape(18, 8, cols, 8).swapaxes(1, 2)
    keys = [[cells[r, c].tobytes() for r in range(18)] for c in range(cols)]
    print("columns", cols, "distinct tiles", len({k for col in keys for k in col}))
    for i, n in enumerate(NAMES): print(n, len({k for c in range(i * PITCH, i * PITCH + 20) for k in keys[c]}))
    for width in (21, 26, 28, 32): print("window", width, max(len({k for d in range(width) for k in keys[(c + d) % cols]}) for c in range(cols)))
    print("most new tiles in a column", max(len(set(col)) for col in keys))
