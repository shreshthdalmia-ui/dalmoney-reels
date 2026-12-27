#!/usr/bin/env python3
# Dalmoney video engine: contact order patch (Abhishek Dalmia first).
# Usage: python3 patch_contacts.py engine
import sys, os
eng = sys.argv[1]
R = [
 ("board.html", "Call / WhatsApp: +91 73196 41076 &nbsp;|&nbsp; Alt: +91 94310 90292", "Call: +91 94310 90292 &nbsp;|&nbsp; +91 73196 41076 (WhatsApp)"),
 ("board.html", "Call / WhatsApp: +91 73196 41076 | Alternate: +91 94310 90292", "Call: +91 94310 90292 | +91 73196 41076 (WhatsApp)"),
 ("board.html", "'font-size':60,'font-weight':700,fill:NAVY,stroke:'none'},g);b.textContent='Call / WhatsApp: +91 73196 41076';", "'font-size':54,'font-weight':700,fill:NAVY,stroke:'none'},g);b.textContent='Abhishek Dalmia: 94310 90292';"),
 ("board.html", "{x:540,y:1240,'text-anchor':'middle','font-size':40,'font-weight':500,fill:GREY,stroke:'none'},g);c.textContent='Alternate: +91 94310 90292';", "{x:540,y:1250,'text-anchor':'middle','font-size':54,'font-weight':700,fill:NAVY,stroke:'none'},g);c.textContent='Shreshth Dalmia: 73196 41076';"),
 ("make_video.py", "'Call / WhatsApp: +91 73196 41076 &nbsp;|&nbsp; Alt: +91 94310 90292<br>'", "'Call: +91 94310 90292 &nbsp;|&nbsp; +91 73196 41076 (WhatsApp)<br>'"),
]
for f, old, new in R:
    p = os.path.join(eng, f); s = open(p, encoding="utf-8").read()
    if s.count(new) >= 1 and s.count(old) == 0: continue
    assert s.count(old) == 1, f"{f}: expected 1 match, found {s.count(old)}"
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
for f in ("board.html", "make_video.py"):
    s = open(os.path.join(eng, f), encoding="utf-8").read()
    assert "73196 41076 | Alt" not in s and "Alternate: +91 94310" not in s and "Call / WhatsApp: +91 73196" not in s, f
print("contacts patched: Abhishek Dalmia first")
