"""Dalmoney Capital festival greeting, 1080x1350 feed post.
Usage: python3 make_greeting.py greeting.json logo.png out.jpg
greeting.json: {"title": "Merry Christmas", "sub": "Season's Greetings", "line": "one warm wish", "c1": "#..", "c2": "#..", "accent": "#..", "motif": "star|burst"}
(older keys "hi"/"en" still work: hi -> title, en -> sub). Optional "foot" overrides the footer greeting line.
No sales or investment message: greeting, brand and contact only."""
import sys, json, os, base64, html, math, random
from playwright.sync_api import sync_playwright

g = json.load(open(sys.argv[1], encoding="utf-8"))
logo = base64.b64encode(open(sys.argv[2], "rb").read()).decode()
out = sys.argv[3]
e = html.escape
c1, c2, acc = g.get("c1", "#283891"), g.get("c2", "#3B4FC4"), g.get("accent", "#F1592A")
random.seed(7)
title = g.get("title") or g.get("hi", "")
sub = g.get("sub", g.get("en", ""))
foot = g.get("foot", "Warm wishes from Dalmoney Capital")
tsize = g.get("title_size") or (118 if len(title) <= 10 else 100 if len(title) <= 15 else 84)

def burst(cx, cy, r, col, n=14):
    s = ""
    for i in range(n):
        a = 2 * math.pi * i / n
        x1, y1 = cx + r * 0.25 * math.cos(a), cy + r * 0.25 * math.sin(a)
        x2, y2 = cx + r * math.cos(a), cy + r * math.sin(a)
        s += f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{col}" stroke-width="7" stroke-linecap="round"/>'
        s += f'<circle cx="{x2:.0f}" cy="{y2:.0f}" r="7" fill="{col}"/>'
    return s

m = g.get("motif", "star")
art = ""
if m == "burst":
    art = burst(220, 300, 150, acc) + burst(860, 240, 120, "#FFD54A") + burst(900, 1050, 90, "#7FE3FF", 12) + burst(170, 1020, 80, acc, 12)
else:  # star: simple tree of triangles + stars + dots
    art = ('<polygon points="540,150 690,420 390,420" fill="#1E9E5A"/><polygon points="540,260 740,560 340,560" fill="#178A4C"/>'
           '<rect x="510" y="560" width="60" height="60" fill="#8B5A2B"/>'
           '<polygon points="540,105 552,140 590,140 559,162 571,198 540,176 509,198 521,162 490,140 528,140" fill="#FFD54A"/>')
    for _ in range(26):
        x, y = random.randint(40, 1040), random.randint(40, 1310)
        if (300 < x < 780 and 90 < y < 640) or (620 < y < 1010):
            continue
        art += f'<circle cx="{x}" cy="{y}" r="{random.choice([4,6,8])}" fill="rgba(255,255,255,.55)"/>'
    art += '<circle cx="470" cy="380" r="12" fill="#F1592A"/><circle cx="600" cy="470" r="12" fill="#FFD54A"/><circle cx="500" cy="510" r="12" fill="#7FE3FF"/>'

page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;box-sizing:border-box}}
body{{width:1080px;height:1350px;font-family:'Poppins',sans-serif;color:#fff;overflow:hidden;position:relative;
background:radial-gradient(110% 80% at 50% 20%,{c2} 0%,{c1} 70%)}}
svg{{position:absolute;left:0;top:0}}
.hi{{position:absolute;top:{660 if m=='star' else 440}px;left:60px;right:60px;text-align:center;font-size:{tsize}px;font-weight:800;line-height:1.1;
text-shadow:0 6px 0 rgba(0,0,0,.2)}}
.en{{position:absolute;top:{800 if m=='star' else 610}px;left:0;right:0;text-align:center;font-size:54px;font-weight:600;color:{'#FFD54A'}}}
.line{{position:absolute;top:{885 if m=='star' else 705}px;left:110px;right:110px;text-align:center;font-size:40px;font-weight:500;opacity:.95;line-height:1.35}}
.foot{{position:absolute;bottom:0;left:0;right:0;background:#fff;color:#283891;padding:26px 40px 30px;display:flex;align-items:center;gap:28px}}
.foot img{{height:92px}}
.foot div{{font-size:30px;font-weight:600;line-height:1.35}}
.foot small{{display:block;font-size:24px;font-weight:500;color:#3a4060}}
.foot .nm{{display:block;font-size:30px;font-weight:800;color:#F1592A;letter-spacing:.5px}}
.foot .ph{{display:block;font-size:30px;font-weight:700;color:#283891}}
</style></head><body>
<svg width="1080" height="1350">{art}</svg>
<div class="hi">{e(title)}</div>
<div class="en">{e(sub)}</div>
<div class="line">{e(g.get('line',''))}</div>
<div class="foot"><img src="data:image/png;base64,{logo}"><div>{e(foot)}
<b class="nm">ABHISHEK DALMIA | SHRESHTH DALMIA</b><b class="ph">📞 94310 90292 | 73196 41076</b><small>www.dalmoneycapital.com · Bhagalpur</small></div></div>
</body></html>"""

tmp = os.path.abspath(out) + ".html"
open(tmp, "w", encoding="utf-8").write(page)
chrome = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None
with sync_playwright() as p:
    kw = {"args": ["--no-sandbox", "--allow-file-access-from-files"]}
    if chrome:
        kw["executable_path"] = chrome
    b = p.chromium.launch(**kw)
    pg = b.new_page(viewport={"width": 1080, "height": 1350})
    pg.goto("file://" + tmp)
    pg.wait_for_timeout(300)
    pg.screenshot(path=out, type="jpeg", quality=92)
    b.close()
os.remove(tmp)
print("greeting ok", out)
