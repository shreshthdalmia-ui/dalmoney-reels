"""Original synthesised background tunes for greeting reels (no recordings, no existing songs).
Usage: python3 make_tune.py <pop|dhol> out.wav [seconds]
pop  - bright celebration pop: piano + bells + bass + four-on-the-floor beat, C major, 118 bpm
dhol - Indian festive: dhol + tilli slaps + chimta jingle + harmonium + bansuri-style flute, C major pentatonic, 108 bpm
Both melodies are composed here for Dalmoney Capital. Output: 44.1 kHz stereo 16-bit WAV, peak-limited."""
import sys, wave
import numpy as np

SR = 44100
kind, out = sys.argv[1], sys.argv[2]
SECS = float(sys.argv[3]) if len(sys.argv) > 3 else 18.0
N = int(SR * (SECS + 2))
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(5)

def midi(n): return 440.0 * 2 ** ((n - 69) / 12)
def tt(d): return np.arange(int(d * SR)) / SR

def add(sig, t0, gain, pan=0.0):
    """pan -1 (left) .. +1 (right), constant-power"""
    i = int(t0 * SR); j = min(N, i + len(sig))
    if i >= N or j <= i: return
    a = (pan + 1) * np.pi / 4
    L[i:j] += gain * np.cos(a) * sig[:j - i]
    R[i:j] += gain * np.sin(a) * sig[:j - i]

def lowpass(x, a):  # one-pole smoother, a in (0,1): smaller = darker
    y = np.empty_like(x); s = 0.0
    for k in range(len(x)):
        s += a * (x[k] - s); y[k] = s
    return y

# ---------- instruments ----------
def piano(f, dur=1.6):
    t = tt(dur)
    s = sum((1 / k ** 1.3) * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (1.8 + 1.4 * k)) for k in range(1, 7))
    return s * np.minimum(1, t / 0.004)

def bell(f, dur=1.4):
    t = tt(dur)
    s = np.sin(2 * np.pi * f * t) * np.exp(-t * 3) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6)
    return s * np.minimum(1, t / 0.002)

def bass(f, dur):
    t = tt(dur)
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)
    return s * np.minimum(1, t / 0.006) * np.exp(-t * 2.5) * np.clip((dur - t) / 0.03, 0, 1)

def pad(notes, dur, bright=4):
    t = tt(dur + 0.4)
    env = np.minimum(1, t / 0.35) * np.clip((dur + 0.4 - t) / 0.5, 0, 1)
    s = 0
    for n in notes:
        for det in (-0.0025, 0.0025):
            f = midi(n) * (1 + det)
            s = s + sum((1 / k) * np.sin(2 * np.pi * f * k * t) for k in range(1, bright + 1))
    return s * env

def kick(dur=0.38):
    t = tt(dur)
    ph = 2 * np.pi * np.cumsum(48 + 80 * np.exp(-t * 32)) / SR
    return np.sin(ph) * np.exp(-t * 8) * np.minimum(1, t / 0.001)

def noise(d): return rng.standard_normal(int(d * SR))

def clap():
    s = np.zeros(int(0.25 * SR))
    for k, o in enumerate((0, 0.011, 0.022)):
        i = int(o * SR); m = len(s) - i
        s[i:] += rng.standard_normal(m) * np.exp(-np.arange(m) / SR * (60 if k < 2 else 22))
    hp = np.convolve(s, [1, -1], 'same')
    return lowpass(hp, 0.55)

def hat():
    d = 0.06; x = np.convolve(noise(d), [1, -1], 'same')
    return np.convolve(x, [1, -1], 'same') * np.exp(-tt(d) * 70)

def crash(d=1.8):
    x = np.convolve(noise(d), [1, -1], 'same')
    return x * np.exp(-tt(d) * 2.4)

def dhol_boom(d=0.5):
    t = tt(d)
    ph = 2 * np.pi * np.cumsum(62 + 45 * np.exp(-t * 18)) / SR
    body = np.sin(ph) * np.exp(-t * 6.5)
    thump = lowpass(noise(d), 0.08) * np.exp(-t * 40) * 3
    return (body + thump) * np.minimum(1, t / 0.001)

def tilli(d=0.16):  # high-side slap of the dhol
    t = tt(d)
    tone = np.sin(2 * np.pi * 410 * t) * np.exp(-t * 28)
    nz = np.convolve(noise(d), [1, -1], 'same') * np.exp(-t * 45)
    return tone + 0.35 * lowpass(nz, 0.5)

def chimta(d=0.22):
    t = tt(d)
    jing = sum(np.sin(2 * np.pi * f * t) for f in (5200, 6900, 8300)) * np.exp(-t * 18)
    nz = np.convolve(noise(d), [1, -1], 'same') * np.exp(-t * 30)
    return 0.25 * jing + 0.5 * nz

def harmonium(notes, dur):
    t = tt(dur + 0.3)
    env = np.minimum(1, t / 0.12) * np.clip((dur + 0.3 - t) / 0.3, 0, 1)
    s = 0
    for n in notes:
        for det in (0, 0.004):
            f = midi(n) * (1 + det)
            s = s + sum((1 / k) * np.sin(2 * np.pi * f * k * t) for k in range(1, 9))
    return lowpass(s * env, 0.35)

def flute_line(notes, t_total, beat, lead):
    """continuous bansuri-style line with short glides (meend), vibrato and breath"""
    n = int((t_total) * SR)
    f = np.zeros(n); amp = np.zeros(n)
    for m, st, d in notes:
        i0 = int((lead + st * beat) * SR); i1 = min(n, int((lead + (st + d) * beat) * SR))
        f[i0:i1] = midi(m)
        seg = np.arange(i1 - i0) / SR
        a = np.minimum(1, seg / 0.04) * np.clip(((i1 - i0) / SR - seg) / 0.06, 0.35, 1)
        amp[i0:i1] = np.maximum(amp[i0:i1], a)
    # fill gaps with previous pitch so glides are smooth, then glide 45 ms
    last = 0
    for k in range(n):
        if f[k] == 0: f[k] = last
        else: last = f[k]
    g = int(0.045 * SR); ker = np.ones(g) / g
    f = np.convolve(f, ker, 'same')
    tv = np.arange(n) / SR
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.3 * tv) * np.minimum(1, tv / 1.0)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    amp = np.convolve(amp, np.ones(int(0.02 * SR)) / int(0.02 * SR), 'same')
    tone = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph)
    breath = lowpass(noise(n / SR), 0.25)[:n] * 0.05
    return (tone + breath) * amp

lead = 0.3
if kind == "pop":
    bpm = 118; beat = 60 / bpm
    C, G, Am, F = ([60, 64, 67], 36), ([59, 62, 67], 43), ([57, 60, 64], 45), ([57, 60, 65], 41)
    bars = [C, G, Am, F, C, G, None, C]  # bar 7: F then G
    mel = [(76,0,.5),(79,.5,.5),(84,1,1),(83,2,.5),(81,2.5,.5),(79,3,1),
           (74,4,.5),(79,4.5,.5),(83,5,1),(81,6,.5),(79,6.5,.5),(74,7,1),
           (76,8,.5),(81,8.5,.5),(84,9,1),(83,10,.5),(84,10.5,.5),(88,11,1),
           (86,12,1),(84,13,.5),(81,13.5,.5),(77,14,1),(79,15,1),
           (76,16,.5),(79,16.5,.5),(84,17,1),(83,18,.5),(84,18.5,.5),(86,19,1),
           (83,20,.5),(86,20.5,.5),(91,21,1),(88,22,.5),(86,22.5,.5),(83,23,1),
           (81,24,.5),(84,24.5,.5),(89,25,1),(88,26,.5),(86,26.5,.5),(83,27,1),
           (84,28,3)]
    for m, st, d in mel:
        add(piano(midi(m), 1.8), lead + st * beat, 0.30, -0.15)
        add(bell(midi(m + 12)), lead + st * beat, 0.045, 0.45)
    def chord_at(b0, chord, nbeats):
        notes, root = chord
        add(pad(notes, nbeats * beat), lead + b0 * beat, 0.022, 0)
        for k in range(int(nbeats * 2)):  # bass in eighths: root, root, octave, root
            r = root + (12 if k % 4 == 2 else 0)
            add(bass(midi(r), beat * 0.45), lead + (b0 + k * 0.5) * beat, 0.30, 0)
        for k in range(int(nbeats)):  # piano stabs on the off-beats
            for n in notes:
                add(piano(midi(n), 0.5), lead + (b0 + k + 0.5) * beat, 0.07, 0.25)
    for bi, ch in enumerate(bars):
        if bi == 7:
            notes, root = C
            add(pad(notes, 4.5 * beat), lead + 28 * beat, 0.03, 0)
            add(bass(midi(root), 2.0), lead + 28 * beat, 0.4, 0)
            for n in notes + [72]: add(piano(midi(n), 2.5), lead + 28 * beat, 0.12, 0)
            continue
        if ch is None:
            chord_at(24, F, 2); chord_at(26, G, 2); continue
        chord_at(bi * 4, ch, 4)
    for b in range(28):
        tb = lead + b * beat
        if b >= 4: add(kick(), tb, 0.55, 0)
        if b >= 4 and b % 2 == 1: add(clap(), tb, 0.16, 0.05)
        add(hat(), tb + beat / 2, 0.05, 0.3)
        if b < 4: add(hat(), tb, 0.03, -0.3)
    add(kick(), lead + 28 * beat, 0.6, 0)
    add(crash(), lead + 28 * beat, 0.05, 0)
    for k, m in enumerate((96, 100, 103, 108)):  # bell sparkle on the last chord
        add(bell(midi(m), 1.6), lead + (28 + 0.25 * k) * beat, 0.05, 0.5 - 0.3 * k)

elif kind == "dhol":
    bpm = 108; beat = 60 / bpm
    mel = [(79,0,1),(81,1,.67),(79,1.67,.33),(76,2,1),(74,3,.67),(76,3.67,.33),
           (79,4,2),(81,6,.67),(84,6.67,.33),(81,7,1),
           (84,8,1),(86,9,.67),(84,9.67,.33),(81,10,1),(79,11,1),
           (76,12,.67),(79,12.67,.33),(76,13,.67),(74,13.67,.33),(72,14,2),
           (74,16,.67),(76,16.67,.33),(79,17,1),(81,18,1),(86,19,1),
           (84,20,.67),(86,20.67,.33),(88,21,1),(86,22,.67),(84,22.67,.33),(81,23,1),
           (84,24,.67),(81,24.67,.33),(79,25,.67),(76,25.67,.33),(79,26,1),(76,27,.5),(74,27.5,.5),
           (72,28,3)]
    fl = flute_line(mel, SECS + 1, beat, lead)
    add(fl, 0, 0.26, -0.1)
    chords = [[48,55,60,64],[48,55,60,64],[53,57,60,65],[48,55,60,64],[43,55,59,62],[53,57,60,65],[48,55,60,64]]
    for bi, ch in enumerate(chords):
        add(harmonium(ch, 4 * beat), lead + bi * 4 * beat, 0.020, 0.2)
    add(harmonium([48, 55, 60, 64], 3.0), lead + 28 * beat, 0.026, 0.2)
    for b in range(4, 28):  # dhol enters in bar 2
        tb = lead + b * beat
        add(dhol_boom(), tb, 0.55, -0.05)
        add(tilli(), tb + beat * 2 / 3, 0.22, 0.15)
        if b % 4 == 3: add(tilli(), tb + beat / 3, 0.17, 0.15)
        if b % 2 == 1: add(dhol_boom(0.3), tb + beat * 2 / 3, 0.25, -0.05)
        add(chimta(), tb, 0.07 if b % 2 == 0 else 0.05, 0.35)
    for k in range(6):  # short roll into bar 2
        add(tilli(), lead + (3 + k / 6) * beat, 0.10 + 0.02 * k, 0.15)
    add(dhol_boom(0.8), lead + 28 * beat, 0.7, 0)
    add(tilli(), lead + 28 * beat, 0.25, 0.15)
    add(chimta(0.6), lead + 28 * beat, 0.12, 0.35)
else:
    sys.exit("kind must be pop or dhol")

# ---------- master: light room, fade, soft limit ----------
ir_t = tt(0.9)
ir = np.random.default_rng(2).standard_normal(len(ir_t)) * np.exp(-ir_t * 6); ir[0] = 0
L = L + np.convolve(L, ir)[:N] * 0.012
R = R + np.convolve(R, ir[::-1].copy())[:N] * 0.012
n = int(SR * SECS); L, R = L[:n], R[:n]
fade = int(SR * 1.2); ramp = np.linspace(1, 0, fade) ** 1.5
L[-fade:] *= ramp; R[-fade:] *= ramp
pk = max(np.abs(L).max(), np.abs(R).max()) + 1e-9
L, R = L / pk * 1.05, R / pk * 1.05
L, R = np.tanh(L) / np.tanh(1.05) * 0.89, np.tanh(R) / np.tanh(1.05) * 0.89
st = np.empty(2 * n, dtype=np.int16)
st[0::2] = (L * 32767).astype(np.int16); st[1::2] = (R * 32767).astype(np.int16)
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
print("tune ok", kind, out, f"{SECS:.1f}s")
