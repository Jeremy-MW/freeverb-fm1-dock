#!/usr/bin/env python3
"""Host-side DSP checks of freeverb.c: the source is compiled with test/host.c (which includes hb_module.h from an
fm1-dock checkout) and driven in blocks of 256 frames.
  FM1_DOCK=../fm1-dock python test/test_freeverb.py      (numpy, and a C compiler as `cc`)"""
import os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "freeverb.c"
DOCK = Path(os.environ.get("FM1_DOCK", HERE.parent.parent / "fm1-dock")).resolve()
TMP = tempfile.mkdtemp(prefix="fvtest")
os.chdir(TMP)
r = subprocess.run(["cc", "-O1", "-Wall", "-Wno-unknown-attributes", f'-DFXSRC="{SRC.as_posix()}"',
                    f"-I{(DOCK / 'firmware/dock').as_posix()}", (HERE / "host.c").as_posix(), "-o", "host"],
                   capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stderr)
exe = "./host.exe" if os.path.exists("host.exe") else "./host"
FS = 44100
rng = np.random.default_rng(1)
def st(x, y=None): y = x if y is None else y; return np.stack([x, y], 1).astype(np.int16)
def run(x, *p):
    x.tofile("in.raw"); r = subprocess.run([exe, "in.raw", "out.raw", *map(str, p)], capture_output=True, text=True)
    return None if r.returncode else np.fromfile("out.raw", dtype=np.int16).reshape(-1, 2).astype(float)
def rms(x): return float(np.sqrt(np.mean(np.asarray(x, float) ** 2)))
ok = True
def chk(c, msg):
    global ok; print(("  ok   " if c else "  FAIL ") + msg); ok &= bool(c)

noise = lambda n, a=6000: st(rng.normal(0, a, n).clip(-32000, 32000), rng.normal(0, a, n).clip(-32000, 32000))
burst = np.zeros((FS * 8, 2), np.int16); burst[:FS // 2] = noise(FS // 2)
sil = np.zeros((FS * 2, 2), np.int16)
loud = st(sum(5000 * np.sin(2 * np.pi * f * np.arange(FS * 3) / FS) for f in (55, 110, 220, 440, 880)))

y = run(burst, 50, 50, 100, 0);  chk(np.array_equal(y, burst.astype(float)), "MIX 0 = the input, bit for bit")
y = run(sil, 100, 0, 100, 100);  chk(y is not None and abs(y).max() == 0, "silence in, silence out")
for room in (0, 50, 100, 101):
    y = run(loud, room, 20, 100, 100); chk(y is not None and abs(y).max() <= 32767, f"loud chord, ROOM {room}, MIX 100: in range (peak {abs(y).max():.0f})")
y = run(burst, 50, 50, 100, 100); wet = y[FS:FS + FS // 2]
chk(rms(wet) > 5, f"a tail exists 1 s after the burst at ROOM 50 (rms {rms(wet):.0f})")
dl = y[:, 0] - y[:, 1]; chk(rms(dl[:FS]) / rms(y[:FS]) > 0.1, f"left and right differ: |L-R| {rms(dl[:FS]) / rms(y[:FS]):.2f} of the level")
y1 = run(burst, 50, 50, 0, 100); chk(np.array_equal(y1[:, 0], y1[:, 1]) is False and rms(y1[:FS, 0] - y1[:FS, 1]) / rms(y1[:FS]) < 1e-9 or abs(y1[:FS, 0] - y1[:FS, 1]).max() <= 1, "WIDTH 0 = mono")
tails = []
for room in (0, 50, 100):
    y = run(burst, room, 50, 100, 100); tails.append(rms(y[FS:FS + FS // 2]))
chk(tails[0] < tails[1] < tails[2], f"a bigger room rings longer (tail rms at 1 s: {tails[0]:.1f} {tails[1]:.1f} {tails[2]:.1f})")
y = run(burst, 50, 50, 100, 100); chk(abs(y[-FS:]).max() <= 2, f"the tail dies to silence at ROOM 50 (last second peak {abs(y[-FS:]).max():.0f})")
y = run(burst, 50, 50, 100, 100, FS // 2 // 256 * 256, 0, 101); a, b = rms(y[FS * 2:FS * 3]), rms(y[FS * 6:FS * 7])
chk(b > a * 0.9 and a > 100, f"FREEZE (turned to during the burst) holds the tail (rms {a:.0f} at 2 s, {b:.0f} at 6 s)")
y = run(burst, 60, 100, 100, 100); y0 = run(burst, 60, 0, 100, 100)
def hf(x): S = np.abs(np.fft.rfft(x[FS:FS * 2, 0])); fr = np.fft.rfftfreq(FS, 1 / FS); return S[fr > 4000].sum() / S[fr < 4000].sum()
chk(hf(y) < hf(y0) * 0.6, f"DAMP darkens the tail (hf/lf {hf(y0):.3f} -> {hf(y):.3f})")
# loudness against a float Jezar Freeverb (8 combs, the standard allpass, 0.015 gain, wet 3) on the same noise
def jez(x, room=0.5, damp=0.5):
    ct = [1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617]; at = [556, 441, 341, 225]
    fb = room * 0.28 + 0.7; d1 = damp * 0.4; xs = x.astype(float).mean(1) * 0.03; outs = np.zeros(len(xs))
    sums = np.zeros(len(xs))
    for N in ct:
        buf = np.zeros(N); fs = 0.0
        for i in range(len(xs)):
            o = buf[i % N]; fs = o * (1 - d1) + fs * d1; buf[i % N] = xs[i] + fs * fb; sums[i] += o
    a = sums
    for N in at:
        buf = np.zeros(N); o2 = np.zeros(len(a))
        for i in range(len(a)):
            b = buf[i % N]; o2[i] = -a[i] + b; buf[i % N] = a[i] + b * 0.5
        a = o2
    return a * 3
ref_in = burst[:FS * 4]; ref = jez(ref_in); mine = run(burst[:FS * 4], 50, 50, 100, 100)
rr, rm = rms(ref[FS // 2:FS * 2]), rms(mine[FS // 2:FS * 2, 0])
chk(0.6 < rm / rr < 1.6, f"wet loudness within a factor 1.6 of a float Freeverb: {rm:.0f} vs {rr:.0f} (ratio {rm / rr:.2f})")
sys.exit(0 if ok else 1)
