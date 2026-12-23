"""Dalmoney Capital reel cover (thumbnail), 1080x1920.
Usage: python3 make_cover.py spec.json logo.png out.jpg
spec.json: the reel spec. Uses spec["badge"] ("<show> · एपिसोड <n>") and
spec["cover"] = {"title": "...", "sub": "..."} (falls back to the first scene's text/sub).
Each show has its own colour so the profile grid reads as a series.
Key content stays inside the centre 1080x1350 area (the grid crop)."""
import sys, json, os, base64, html
from playwright.sync_api import sync_playwright

SHOWS = {
    "म्यूचुअल फंड की पाठशाला": ("#283891", "#3B4FC4"),
    "प्लान की बात": ("#5B2E9E", "#7A48C9"),
    "परिवार की सुरक्षा": ("#E2461A", "#F46D3C"),
    "सेहत का बीमा": ("#0B7A55", "#13A372"),
    "गाड़ी का बीमा": ("#0A5E9E", "#1784D1"),
    "टैक्स की बात": ("#8A5A00", "#B67A08"),
    "संडे स्पेशल": ("#A3154F", "#CF2A6E"),
}

spec_path, logo_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
spec = json.load(open(spec_path, encoding="utf-8"))
badge = spec.get("badge", "")
show, _, ep = badge.partition(" · ")
c1, c2 = SHOWS.get(show.strip(), ("#283891", "#3B4FC4"))
cov = spec.get("cover") or {}
first = (spec.get("lines") or [{}])[0].get("scene", {})
title = cov.get("title") or first.get("text") or ""
sub = cov.get("sub") or first.get("sub") or ""
epnum = "".join(ch for ch in ep if ch.isdigit()) or ""
logo = base64.b64encode(open(logo_path, "rb").read()).decode()
e = html.escape

page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;box-sizing:border-box}}
body{{width:1080px;height:1920px;font-family:'Poppins',sans-serif;color:#fff;
background:radial-gradient(120% 80% at 80% 15%,{c2} 0%,{c1} 60%);overflow:hidden;position:relative}}
.ring{{position:absolute;border-radius:50%;border:3px solid rgba(255,255,255,.12)}}
.top{{position:absolute;top:300px;left:0;right:0;text-align:center}}
.logo{{display:inline-block;background:#fff;border-radius:28px;padding:18px 36px}}
.logo img{{height:120px;display:block}}
.show{{margin-top:34px;font-size:46px;font-weight:700;letter-spacing:.5px}}
.ep{{position:absolute;top:620px;left:0;right:0;text-align:center}}
.ep span{{display:inline-block;background:rgba(0,0,0,.22);border:3px solid rgba(255,255,255,.55);
border-radius:60px;padding:6px 44px;font-size:52px;font-weight:700}}
.title{{position:absolute;top:780px;left:70px;right:70px;text-align:center;font-size:128px;
line-height:1.12;font-weight:800;text-shadow:0 6px 0 rgba(0,0,0,.18)}}
.sub{{position:absolute;top:1190px;left:90px;right:90px;text-align:center}}
.sub span{{display:inline-block;background:#fff;color:{c1};font-size:52px;font-weight:700;
border-radius:22px;padding:14px 34px;line-height:1.25}}
.foot{{position:absolute;top:1450px;left:0;right:0;text-align:center;font-size:40px;font-weight:600;opacity:.95}}
</style></head><body>
<div class="ring" style="width:900px;height:900px;left:-380px;top:-260px"></div>
<div class="ring" style="width:700px;height:700px;right:-300px;bottom:-200px"></div>
<div class="top"><div class="logo"><img src="data:image/png;base64,{logo}"></div>
<div class="show">{e(show)}</div></div>
<div class="ep"><span>{e("एपिसोड " + epnum if epnum else ep)}</span></div>
<div class="title" id="t">{e(title)}</div>
<div class="sub"><span>{e(sub)}</span></div>
<div class="foot">हर दिन शाम 7:30 · Dalmoney Capital</div>
<script>
const t=document.getElementById('t');let s=128;
while((t.scrollHeight>470||t.scrollWidth>t.clientWidth)&&s>70){{s-=6;t.style.fontSize=s+'px';}}
</script></body></html>"""

tmp = os.path.abspath(out) + ".html"
open(tmp, "w", encoding="utf-8").write(page)
chrome = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None
with sync_playwright() as p:
    kw = {"args": ["--no-sandbox", "--allow-file-access-from-files"]}
    if chrome:
        kw["executable_path"] = chrome
    b = p.chromium.launch(**kw)
    pg = b.new_page(viewport={"width": 1080, "height": 1920})
    pg.goto("file://" + tmp)
    pg.wait_for_timeout(300)
    pg.screenshot(path=out, type="jpeg", quality=92)
    b.close()
os.remove(tmp)
print("cover ok", out)
