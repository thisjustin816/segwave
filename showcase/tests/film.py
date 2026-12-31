"""film.py ROM OUT.mp4 [dmg]: somebody plays through every word, filmed in Press Any's emulator with its sound.

Under the picture are the buttons, lit while they are held. Needs ffmpeg."""
import subprocess
import tempfile
import wave
from play import *

RATE, STRIP, SCALE = 4194304 / 70224, 26, 4


def buttons(held):
    """The buttons under the picture: up, down, left, right, and B and A"""
    y, x = np.mgrid[0:STRIP * SCALE, 0:160 * SCALE] / SCALE; out = np.full((*y.shape, 3), 24, np.uint8)
    light = lambda k: (250, 244, 224) if k in held else (78, 74, 84)
    for k, dx, dy in (("up", 0, -1), ("down", 0, 1), ("left", -1, 0), ("right", 1, 0)):
        out[(abs(x - 24 - 6 * dx) < 2.6) & (abs(y - 13 - 6 * dy) < 2.6)] = light(k)
    for k, cx, cy in (("b", 126, 15), ("a", 140, 11)): out[(x - cx) ** 2 + (y - cy) ** 2 < 25] = light(k)
    return out


def play(g):
    """What the player does. A word takes ten to twenty seconds"""
    over = lambda: g.main("ring16", 2) + 0x8000 & 0xFFFF                    # where the ring is, with 0x8000 for the left edge
    g.tick(150); g.to(100); g.tick(90); g.to(48); g.hold(["a"], 5); g.tick(110); g.leave("right")
    g.to(WHO[0]); g.tick(330); g.to(WHO[1]); g.tick(400); g.to(WHO[2]); g.tick(400); g.leave("right", 30)
    for x, n in (28, 90), (48, 110), (80, 260), (110, 90), (140, 100): g.to(x); g.tick(n)
    g.leave("right", 20)
    g.to(80); dodged = 0
    while dodged < 4:                                                       # wait for the ring, then over it
        x = (over() - 0x8000) / 16
        if g.main("thrown") or abs(x - g.ball) > 46: g.tick(); continue
        if dodged == 3: g.tick(110); dodged += 1; g.to(80); continue        # and once too late
        g.hold(["a"], 5)
        while g.main("hop") < 31: g.tick()
        g.to(24 if x < g.ball else 136); dodged += 1                       # and wait there until it has turned
    g.tick(40); g.leave("right", 20)
    g.to(MARKS[0]); g.tick(150); g.to(MARKS[1]); g.tick(260); g.to(MARKS[2]); g.tick(330)
    g.to(MARKS[0]); g.tick(120); g.leave("right", 30)
    g.to(BAND[0]); g.tick(170); g.to(BAND[3]); g.tick(260); g.to(BAND[2]); g.tick(260); g.to(BAND[1]); g.tick(330)
    g.hold(["up"], 5); g.tick(340); g.hold(["a"], 5); g.tick(230); g.hold(["a"], 5); g.tick(230); g.hold(["up"], 5); g.tick(280)
    g.leave("right", 60); g.hold(["b"], 5); g.tick(70); g.hold(["b"], 5); g.tick(200)


def film(rom, out, color=True):
    g = Player(rom, color=color, correction=1 if color else 0)
    size, pads = f"{160 * SCALE}x{(144 + STRIP) * SCALE}", {}
    with tempfile.TemporaryDirectory() as folder:
        silent, sound = Path(folder) / "silent.mkv", Path(folder) / "sound.wav"
        pipe = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", size, "-r", f"{RATE:.5f}", "-i", "-",
                                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", str(silent)], stdin=subprocess.PIPE)
        g.tick(24); g.record = True         # the blank start

        def frame(g):
            held = frozenset(g.keys)
            if held not in pads: pads[held] = buttons(held)
            pipe.stdin.write(g.screen().repeat(SCALE, 0).repeat(SCALE, 1).tobytes() + pads[held].tobytes())
        g.on_frame = frame
        play(g)
        pipe.stdin.close(); assert not pipe.wait()
        with wave.open(str(sound), "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes(g.sound().tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-i", str(sound), "-c:v", "copy", "-af", "volume=6dB", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print(out, f"{(g.frames - 24) / RATE:.0f} s")


if __name__ == "__main__": film(sys.argv[1], sys.argv[2], "dmg" not in sys.argv)
