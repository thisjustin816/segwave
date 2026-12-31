"""Checks for any ROM with SegWave in it, on a console already playing a song with melodies and levels.

Every check drives the ROM twice from one saved state, once untouched, so what SegWave changed is told apart from what
the song does anyway. The game's own asks are stubbed out and replaced by pokes that write what segwave_ask and
segwave_near write. A game's driver is described by a Port: how far into the song it is, and which step that begins.
"""
import random

CHANNEL = {**{0xFF10 + i: 0 for i in range(5)}, **{0xFF16 + i: 1 for i in range(4)}, **{0xFF1A + i: 2 for i in range(5)}, **{0xFF20 + i: 3 for i in range(4)}}


class Port:
    """What a game's driver has to tell the checks: place(), starts(place) and quiet."""
    quiet = (1,)            # the channels a melody may change, 0 to 3
    fill = ()               # and those a fill may, while a new melody is coming
    melody, layer = 0, 1    # which of SegWave's parts they are
    lead = 16               # SEGWAVE_LEAD

    def __init__(self, g, state):
        self.g, self.state0 = g, state
        g.load(state)

    def place(self): raise NotImplementedError          # the song's clock: any value that is the same at the same moment
    def starts(self, place): raise NotImplementedError  # the step, 0 to 63, that the frame after place begins, or None
    def part(self, i): return self.g.at("segwave") + 3 * i
    def sw(self): return [self.g.peek(self.part(i) + b) for i, b in ((self.melody, 0), (self.melody, 1), (self.melody, 2), (self.layer, 0), (self.layer, 1))] + [self.g.get("segwave_coming") >> self.melody & 1]
    def ask(self, melody, when):
        a = self.part(self.melody); self.g.poke(a + 1, melody); self.g.poke(a + 2, when)
    def goal(self, level):
        a = self.part(self.layer); self.g.poke(a + 1, level); self.g.poke(a + 2, 3)

    def play(self, frames, act=lambda f: None):
        """Runs from the saved state. Returns, per frame, the song's place, what SegWave says, and the sound writes."""
        g = self.g
        g.load(self.state0); g.writes(); first = g.frames
        track = []
        for f in range(frames):
            act(f)
            g.tick(); track.append((self.place(), self.sw()))
        return track, [(f - first, r, v) for f, r, v, _ in g.writes()]


def model(p, track0, asks, goals):
    """What SegWave ought to do: asks {frame: (cue, when)}, goals {frame: level}, on the untouched song's clock."""
    cue, nxt, when, level, goal, coming = track0[0][1]
    out = []
    for f in range(len(track0)):
        if f in asks: nxt, when = asks[f]
        if f in goals: goal = goals[f]
        row = p.starts(track0[f - 1][0]) if f else None
        if row is not None:
            if nxt != cue and not row & when: cue = nxt
            if level != goal and not row & 3: level += 1 if goal > level else -1
            if not row % p.lead: coming = int(nxt != cue and not row + p.lead & when)
        out.append([cue, nxt, when, level, goal, coming])
    return out


def per_frame(writes):
    out = {}
    for f, r, v in writes: out.setdefault(f, []).append((r, v))
    return out


def check_schedule(p, frames=6000, seeds=range(4), cues=3, extra=(), layer=True, hushed=()):
    """Random asks and distances: melody and level change just when they should, the beat never moves, and every other
    channel gets the same writes on the same frames as when nothing is asked. extra: channels the levels may change."""
    control, plain = p.play(frames)
    steps = [r for r in (p.starts(t[0]) for t in control) if r is not None]
    assert len(steps) > 64 and all((b - a) % 64 == 1 for a, b in zip(steps, steps[1:])), "the untouched song skips"
    others = lambda w, coming=(): [x for x in w if CHANNEL.get(x[1], 9) not in (*p.quiet, *extra, 9) and not (CHANNEL[x[1]] in p.fill and coming and coming[x[0]])]
    changes = heard = fills = 0
    mine = lambda w: [x for x in w if CHANNEL.get(x[1], 9) in p.quiet]
    alone = []              # the melody's channel with each melody playing the whole time
    for cue in range(cues + 1):
        def act(f):
            if not f: p.ask(cue, 0)
        alone.append(per_frame(mine(p.play(frames, act)[1])))
    assert len({str(sorted(a.items())) for a in alone}) == cues + 1, "two melodies sound the same"
    for seed in seeds:
        r = random.Random(seed)
        asks, goals, f = {}, {}, 5
        while f < frames:
            asks[f] = (r.randrange(cues + 1), r.choice((0, 3, 15, 63)))
            if r.random() < .4: asks[f + 1] = (r.randrange(cues + 1), r.choice((3, 15)))        # two in a row: the later wins
            if layer and r.random() < .6: goals[f + r.randrange(9)] = r.randrange(4)
            f += r.choice((3, 20, 90, 300, 700))
        def act(f):
            if f in asks: p.ask(*asks[f])
            if f in goals: p.goal(goals[f])
        track, writes = p.play(frames, act)
        want = model(p, control, asks, goals)
        for f in range(1, frames):
            assert track[f][0] == control[f][0], f"seed {seed} frame {f}: the beat moved"
            assert track[f][1] == want[f], f"seed {seed} frame {f}: {track[f][1]}, not {want[f]}"
        for f in range(1, frames):        # the note the last melody left on ends where the next begins
            if hushed and track[f][1][0] != track[f - 1][1][0]:
                assert any(w[0] in (f, f + 1) and w[1] in hushed for w in writes), f"seed {seed} frame {f}: the old note rings on"
        got, sure, before = per_frame(mine(writes)), False, 0
        level = lambda w: [(r, 0 if layer and r & 0xFF in (0x12, 0x17, 0x1C, 0x21) else v) for r, v in w]
        for f in range(1, frames):        # from its first note on, it is the sounding melody's own
            cue = track[f][1][0]
            want_f, got_f = level(alone[cue].get(f, [])), level(got.get(f, []))
            if cue != track[f - 1][1][0]: sure, before = False, f
            sure = sure or f - before > 1 and any(r & 0xFF in (0x14, 0x19, 0x1E) and v & 0x80 for r, v in want_f)
            if sure:
                assert got_f == want_f, f"seed {seed} frame {f}: not melody {cue}: {got_f}, {want_f}"
                heard += len(want_f) > 0
        coming = [t[1][5] for t in track]
        a, b = others(plain, coming), others(writes, coming)
        assert a == b, f"seed {seed}: the backing changed at {next((x, y) for x, y in zip(a, b) if x != y)}"
        for f in range(1, frames):          # a fill of its own in place of the song's drums
            if p.fill and coming[f] > coming[f - 1] and f + 200 < frames:
                end = next((e for e in range(f, frames) if not coming[e]), frames)
                a, b = ([x[1:] for x in w if f <= x[0] < end and CHANNEL.get(x[1], 9) in p.fill] for w in (plain, writes))
                assert a != b, f"seed {seed} frame {f}: no fill"
                fills += 1
        changes += sum(track[i][1][0] != track[i - 1][1][0] for i in range(1, frames))
    return f"{len(seeds)} runs of {frames} frames, {changes} melody changes on their boundaries, {fills} fills before them, {heard} notes of the right melody, {len(others(plain))} backing writes the same in each"
