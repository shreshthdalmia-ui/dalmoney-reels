"""Dalmoney Capital festival greeting STORY: 1080x1920 video (falling sparkles + soft festive music).
Usage: python3 make_greeting_story.py greeting.json logo.png out.mp4
greeting.json: same keys as make_greeting.py ("title", "sub", "line", "c1", "c2", "accent", "motif": "star"|"burst")
plus optional "tune": "christmas" (We Wish You a Merry Christmas), "newyear" (Auld Lang Syne) or "festive"
(an original bright chord loop - use for every other festival), and "seconds" (default 14).
The two named tunes are traditional melodies in the public domain; the music is synthesised here (no recordings).
Layout keeps Instagram's own top bar and reply box clear: nothing important above y=250 or below y=1700.
No sales or investment message: greeting, brand and contact only."""
import sys, json, os, base64, html, math, random, subprocess, wave
import numpy as np, cv2
from playwright.sync_api import sync_playwright

g = json.load(open(sys.argv[1], encoding="utf-8"))
logo = base64.b64encode(open(sys.argv[2], "rb").read()).decode()
out = os.path.abspath(sys.argv[3])
W, H, FPS = 1080, 1920, 30
SECS = float(g.get("seconds", 14))
e = html.escape
c1, c2, acc = g.get("c1", "#283891"), g.get("c2", "#3B4FC4"), g.get("accent", "#F1592A")
title = g.get("title") or g.get("hi", "")
sub = g.get("sub", g.get("en", ""))
foot = g.get("foot", "Warm wishes from Dalmoney Capital")
tsize = g.get("title_size") or (124 if len(title) <= 10 else 106 if len(title) <= 15 else 88)
m = g.get("motif", "star")
random.seed(7)

def burst(cx, cy, r, col, n=14):
    s = ""
    for i in range(n):
        a = 2 * math.pi * i / n
        x1, y1 = cx + r * 0.25 * math.cos(a), cy + r * 0.25 * math.sin(a)
        x2, y2 = cx + r * math.cos(a), cy + r * math.sin(a)
        s += f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{col}" stroke-width="8" stroke-linecap="round"/>'
        s += f'<circle cx="{x2:.0f}" cy="{y2:.0f}" r="8" fill="{col}"/>'
    return s

if m == "burst":
    art = burst(250, 470, 160, acc) + burst(850, 400, 130, "#FFD54A") + burst(880, 820, 95, "#7FE3FF", 12) + burst(200, 860, 85, acc, 12)
    ty, sy, ly = 955, 1100, 1190
else:  # tree of triangles + star + baubles, centred in the upper half
    art = ('<g transform="translate(540,0) scale(1.25) translate(-540,0) translate(0,130)">'
           '<polygon points="540,150 690,420 390,420" fill="#1E9E5A"/><polygon points="540,260 740,560 340,560" fill="#178A4C"/>'
           '<rect x="510" y="560" width="60" height="60" fill="#8B5A2B"/>'
           '<polygon points="540,105 552,140 590,140 559,162 571,198 540,176 509,198 521,162 490,140 528,140" fill="#FFD54A"/>'
           '<circle cx="470" cy="380" r="12" fill="#F1592A"/><circle cx="600" cy="470" r="12" fill="#FFD54A"/><circle cx="500" cy="510" r="12" fill="#7FE3FF"/></g>')
    ty, sy, ly = 955, 1100, 1190

page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;box-sizing:border-box}}
body{{width:{W}px;height:{H}px;font-family:'Poppins',sans-serif;color:#fff;overflow:hidden;position:relative;
background:radial-gradient(120% 75% at 50% 30%,{c2} 0%,{c1} 72%)}}
svg{{position:absolute;left:0;top:0}}
.t{{position:absolute;top:{ty}px;left:50px;right:50px;text-align:center;font-size:{tsize}px;font-weight:800;line-height:1.08;text-shadow:0 6px 0 rgba(0,0,0,.2)}}
.s{{position:absolute;top:{sy}px;left:40px;right:40px;text-align:center;font-size:58px;font-weight:600;color:#FFD54A}}
.l{{position:absolute;top:{ly}px;left:90px;right:90px;text-align:center;font-size:42px;font-weight:500;line-height:1.38;opacity:.96}}
.card{{position:absolute;left:40px;right:40px;top:1345px;background:#fff;color:#283891;border-radius:28px;padding:24px 30px 26px;
display:flex;flex-direction:column;align-items:center;gap:10px;text-align:center;box-shadow:0 10px 30px rgba(0,0,0,.25)}}
.card img{{height:96px}}
.card div{{font-size:30px;font-weight:600;line-height:1.4}}
.card .nm{{display:block;font-size:35px;font-weight:800;color:#F1592A;letter-spacing:.4px;white-space:nowrap}}
.card .ph{{display:block;font-size:37px;font-weight:700;color:#283891;white-space:nowrap}}
.card small{{display:block;font-size:26px;font-weight:500;color:#3a4060}}
</style></head><body>
<svg width="{W}" height="{H}">{art}</svg>
<div class="t">{e(title)}</div><div class="s">{e(sub)}</div><div class="l">{e(g.get('line',''))}</div>
<div class="card"><img src="data:image/png;base64,{logo}"><div>{e(foot)}
<b class="nm">ABHISHEK DALMIA | SHRESHTH DALMIA</b><b class="ph">📞 94310 90292 | 73196 41076</b><small>www.dalmoneycapital.com · Bhagalpur</small></div></div>
</body></html>"""

work = out + "_work"; os.makedirs(work, exist_ok=True)
hp = os.path.join(work, "p.html"); open(hp, "w", encoding="utf-8").write(page)
bgp = os.path.join(work, "bg.png")
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
    pg = b.new_page(viewport={"width": W, "height": H})
    pg.goto("file://" + hp); pg.wait_for_timeout(400)
    over = pg.evaluate("""() => { const o=[]; for (const c of ['.t','.s','.l']) { const r=document.querySelector(c).getBoundingClientRect();
        if (r.right>1080||r.left<0) o.push('WIDE '+c); }
        const t=document.querySelector('.l').getBoundingClientRect(), k=document.querySelector('.card').getBoundingClientRect();
        if (t.bottom>k.top-20) o.push('TEXT HITS CARD'); if (k.bottom>1700) o.push('CARD TOO LOW'); return o; }""")
    pg.screenshot(path=bgp)
    b.close()
print("layout issues:", over or 0)

# ---- music (synthesised) ----
SR = 44100
def midi(n): return 440 * 2 ** ((n - 69) / 12)
def tune_notes(name):
    if name == "christmas":   # We Wish You a Merry Christmas (traditional), G major, 3/4; (midi, beats)
        bpm, mel = 138, [(74,1),(79,1),(79,.5),(81,.5),(79,.5),(78,.5),(76,1),(76,1),(76,1),(81,1),(81,.5),(83,.5),(81,.5),(79,.5),
                         (78,1),(74,1),(74,1),(83,1),(83,.5),(84,.5),(83,.5),(81,.5),(79,1),(76,1),(74,.5),(74,.5),(76,1),(81,1),(78,1),(79,3)]
        ch = [(0,1,[50,57,62]),(1,3,[43,55,59,62]),(4,3,[48,55,60,64]),(7,3,[45,52,55,61]),(10,3,[50,54,57,62]),
              (13,3,[47,54,57,63]),(16,3,[40,52,55,59]),(19,1.5,[48,55,60,64]),(20.5,1.5,[50,54,57,62]),(22,3,[43,55,59,62])]
    elif name == "newyear":   # Auld Lang Syne (traditional), F major, 4/4
        bpm, mel = 112, [(60,1),(65,1.5),(65,.5),(65,1),(69,1),(67,1.5),(65,.5),(67,1),(69,1),(65,1.5),(65,.5),(69,1),(72,1),(74,3),
                         (74,1),(72,1.5),(69,.5),(69,1),(65,1),(67,1.5),(65,.5),(67,1),(69,1),(65,1.5),(62,.5),(62,1),(60,1),(65,3)]
        mel = [(n + 12, d) for n, d in mel]
        ch = [(0,1,[48,55,60]),(1,4,[41,53,57,60]),(5,4,[48,55,58,64]),(9,4,[41,53,57,60]),(13,4,[46,53,58,62]),
              (17,4,[41,53,57,60]),(21,4,[48,55,58,64]),(25,2,[38,53,57,62]),(27,2,[48,55,58,64]),(29,3,[41,53,57,60])]
    else:                     # original bright loop: I-V-vi-IV bells
        bpm, mel, ch = 104, [], []
        prog = [[48,55,60,64],[43,55,59,62],[45,52,57,60],[41,53,57,60]]
        arp = [[72,76,79,84],[71,74,79,83],[69,72,76,81],[69,72,77,81]]
        for bar in range(8):
            ch.append((bar*4, 4, prog[bar % 4]))
            for k in range(8): mel.append((arp[bar % 4][k % 4], .5))
    return bpm, mel, ch

bpm, mel, ch = tune_notes(g.get("tune", "festive"))
beat = 60 / bpm
N = int(SR * (SECS + 1)); mix = np.zeros(N)
def add(sig, t0, gain):
    i = int(t0 * SR); j = min(N, i + len(sig))
    if 0 <= i < N: mix[i:j] += gain * sig[:j - i]
def musicbox(f, dur=2.2):
    t = np.arange(int(dur * SR)) / SR
    env = np.minimum(1, t / 0.003) * np.exp(-t * 2.6)
    return (np.sin(2*np.pi*f*t) + 0.35*np.sin(2*np.pi*2*f*t)*np.exp(-t*4) + 0.18*np.sin(2*np.pi*4.17*f*t)*np.exp(-t*7)) * env
def pad(notes, dur):
    t = np.arange(int((dur + .5) * SR)) / SR
    env = np.minimum(1, t / .35) * np.clip((dur + .5 - t) / .6, 0, 1)
    s = sum(np.sin(2*np.pi*midi(n)*t) + .25*np.sin(2*np.pi*2*midi(n)*t) for n in notes)
    return s * env
lead = 0.6  # short silence before the tune
pos = 0.0
for n, d in mel:
    add(musicbox(midi(n)), lead + pos * beat, 0.16); pos += d
for st, d, notes in ch:
    add(pad(notes, d * beat), lead + st * beat, 0.022)
    add(musicbox(midi(notes[0]), 1.6), lead + st * beat, 0.07)
if g.get("tune") == "christmas":  # soft sleigh-bell shimmer on each beat
    rng = np.random.default_rng(3)
    for k in range(int(pos) + 1):
        L = int(.12 * SR); tn = np.arange(L) / SR
        nz = np.convolve(rng.standard_normal(L), [1, -1], 'same') * np.exp(-tn * 35)
        add(nz, lead + k * beat, 0.008)
# small room reverb
ir_t = np.arange(int(1.1 * SR)) / SR
ir = np.random.default_rng(1).standard_normal(len(ir_t)) * np.exp(-ir_t * 5.5); ir[0] = 0
wet = np.convolve(mix, ir)[:N] * 0.018
mix = mix + wet
mix = mix[:int(SR * SECS)]
fade = int(SR * 1.5); mix[-fade:] *= np.linspace(1, 0, fade)
mix = mix / (np.abs(mix).max() + 1e-9) * 0.7
wp = os.path.join(work, "m.wav")
with wave.open(wp, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())

# ---- frames: static design + drifting sparkles (not over the white card) ----
base = cv2.cvtColor(cv2.imread(bgp), cv2.COLOR_BGR2RGB)
rng = np.random.default_rng(11)
NF = 90
fx, fy = rng.uniform(0, W, NF), rng.uniform(-H, H, NF)
sp, sz, ph = rng.uniform(40, 110, NF), rng.choice([3, 4, 5, 6], NF), rng.uniform(0, 6.28, NF)
card = (40, 1345, 1040, 1700)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", wp, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out + ".tmp.mp4"], stdin=subprocess.PIPE)
for i in range(int(SECS * FPS)):
    t = i / FPS
    layer = np.zeros_like(base)
    ys = (fy + sp * t) % (H + 40) - 20
    xs = fx + 18 * np.sin(t * 0.8 + ph)
    for x, y, s in zip(xs, ys, sz):
        if card[0] - 10 < x < card[2] + 10 and card[1] - 10 < y < card[3] + 10: continue
        cv2.circle(layer, (int(x), int(y)), int(s), (255, 255, 255), -1, cv2.LINE_AA)
    frame = cv2.addWeighted(base, 1.0, layer, 0.55, 0)
    enc.stdin.write(frame.tobytes())
enc.stdin.close(); enc.wait()
assert enc.returncode == 0
os.replace(out + ".tmp.mp4", out)
print("greeting story ok", out, f"{SECS:.0f}s")
