#!/usr/bin/env python3
"""Dalmoney Capital - content check for a reel: RESEARCH and NO REPEATS (owner's standing rules, 27 Dec 2026).

  check:  python3 content_check.py check SPEC.json --research research.json --history history.jsonl
              --caption caption.txt --topic "<topic>" [--date YYYY-MM-DD] [--skip-date YYYY-MM-DD ...]
          Prints "CONTENT CHECK: PASS" or "CONTENT CHECK: FAIL" with every reason (exit 0 / 1).
  add:    python3 content_check.py add SPEC.json --history history.jsonl --date YYYY-MM-DD
              --show "<show>" --episode N --topic "<topic>" --caption caption.txt
          Appends the reel to the history (run it only after the reel is scheduled).

RESEARCH (research.json, written BEFORE the script, from a real web search on the day):
  {"topic": "...", "checked": "YYYY-MM-DD",
   "queries": ["<search 1>", "<search 2>", ...],                       # at least 2 searches
   "facts": [{"claim": "<one fact, with its numbers>",
              "sources": ["<official https link>", "<second https link>"]}, ...],
   "examples": ["<a made-up example shown as one, e.g. 'मान लीजिए ₹10,000 at NAV ₹50 = 200 units'>"]}   # optional
  - every fact has 2 different links, at least one on an official site (regulator / government / exchange /
    depository / registrar / AMFI);
  - every number in the on-screen captions and in the post caption that carries a unit (Rs, %, lakh, crore,
    days, months, years ...) or is 10 or more must appear in at least one fact's claim.
NO REPEATS (history.jsonl, one JSON object per published reel):
  - same topic as an earlier reel, a hook (line 1) or caption first line too close to an earlier one,
    a teaching line too close to an earlier teaching line, or the teaching text overlapping an earlier
    reel's -> FAIL. Teaching lines = all spoken lines except the last two (offer and teaser).
"""
import argparse
import datetime as dt
import difflib
import json
import os
import re
import sys
from urllib.parse import urlparse

OFFICIAL = (
    ".gov.in", ".nic.in", "sebi.gov.in", "irdai.gov.in", "rbi.org.in", "amfiindia.com", "pfrda.org.in",
    "nseindia.com", "bseindia.com", "mcxindia.com", "ncdex.com", "nsdl.co.in", "cdslindia.com",
    "camsonline.com", "kfintech.com", "mfcentral.com", "npscra.nsdl.co.in", "epfindia.gov.in",
    "policyholder.gov.in", "cioins.co.in", "ecoi.co.in", "lic.in", "uidai.gov.in", "npci.org.in",
    "incometax.gov.in", "incometaxindia.gov.in", "gst.gov.in", "cbic-gst.gov.in", "mca.gov.in",
    "iepf.gov.in", "indiacode.nic.in", "egazette.gov.in", "pib.gov.in", "morth.nic.in", "parivahan.gov.in",
)
UNITS = r"(?:₹|rs\.?|inr|%|प्रतिशत|लाख|करोड़|करोड|हज़ार|हजार|साल|वर्ष|बरस|महीने|महीना|माह|दिन|घंटे|घंटा|हफ्ते|हफ़्ते|" \
        r"lakh|lac|crore|cr|thousand|years?|yrs?|months?|days?|hours?|weeks?|percent)"
DEV = str.maketrans("०१२३४५६७८९", "0123456789")
MF_LINES = ("Dalmoney Capital (Dalmia Smart Financial Services LLP)", "EUIN", "Mutual Fund investments are subject",
            "म्यूचुअल फंड निवेश बाज़ार जोखिमों", "Voiceover is AI-generated", "ARN-")


def today_ist():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()


def norm(t):
    t = t.translate(DEV).lower()
    t = re.sub(r"[^ऀ-ॿa-z0-9 ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def ratio(a, b):
    a, b = norm(a).replace(" ", ""), norm(b).replace(" ", "")
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def bigrams(text):
    w = norm(text).split()
    return {(w[i], w[i + 1]) for i in range(len(w) - 1)}


def numbers_needing_source(text):
    """Numbers in a text that state a fact: with a unit, or 10 and above (not years, times, episodes, phones)."""
    t = text.translate(DEV)
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"#\w+", " ", t)
    t = re.sub(r"\b\d{1,2}:\d{2}\b", " ", t)                                  # times like 7:30
    t = re.sub(r"(एपिसोड|episode|ep\.?)\s*\d+", " ", t, flags=re.I)
    t = re.sub(r"(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}", " ", t)              # phone numbers
    t = re.sub(r"ARN-?\s*\d+|E\d{6}", " ", t)
    out = []
    for m in re.finditer(r"(₹|rs\.?\s?)?(\d[\d,]*(?:\.\d+)?)\s*(" + UNITS + r")?", t, re.I):
        num = m.group(2).replace(",", "").rstrip(".")
        if not num:
            continue
        try:
            val = float(num)
        except ValueError:
            continue
        if re.fullmatch(r"20\d\d", num) and not m.group(3) and not m.group(1):
            continue                                                         # a year on its own
        if m.group(1) or m.group(3) or val >= 10:
            out.append((num, m.group(0).strip()))
    return out


def number_set(text):
    t = text.translate(DEV)
    return {x.replace(",", "").rstrip(".") for x in re.findall(r"\d[\d,]*(?:\.\d+)?", t)}


def caption_body(caption):
    keep = [l for l in caption.splitlines() if not any(l.strip().startswith(p) or p in l for p in MF_LINES)]
    keep = [l for l in keep if "94310" not in l and "73196" not in l and "78580" not in l]
    return "\n".join(keep)


def spoken_lines(spec):
    return [ln.get("tts", "") for ln in spec.get("lines", [])]


def screen_text(spec):
    parts = []
    for ln in spec.get("lines", []):
        parts += ln.get("caps") or []
        sc = ln.get("scene") or {}
        for k in ("text", "sub", "title", "big", "label"):
            if isinstance(sc.get(k), str):
                parts.append(sc[k])
        for it in sc.get("items", []) or []:
            if isinstance(it, str):
                parts.append(it)
            elif isinstance(it, dict):
                parts += [v for v in it.values() if isinstance(v, str)]
    return "\n".join(parts)


def teaching(lines):
    return lines[:-2] if len(lines) >= 4 else lines[:-1] if len(lines) >= 2 else lines


def check_research(path, topic, spec, caption, fails, warns, today):
    if not path or not os.path.exists(path):
        fails.append("RESEARCH research.json missing - search the topic and note every fact with 2 links first")
        return
    try:
        r = json.load(open(path, encoding="utf-8"))
    except Exception as e:
        fails.append(f"RESEARCH research.json is not valid JSON: {e}")
        return
    if not str(r.get("topic", "")).strip():
        fails.append("RESEARCH research.json has no topic")
    q = [x for x in r.get("queries", []) if str(x).strip()]
    if len(q) < 2:
        fails.append(f"RESEARCH only {len(q)} search(es) noted - search the topic at least twice")
    try:
        chk = dt.date.fromisoformat(str(r.get("checked", "")))
        if abs((today - chk).days) > 1:
            fails.append(f"RESEARCH checked on {chk}, not today - research again")
    except ValueError:
        fails.append("RESEARCH 'checked' date missing or not YYYY-MM-DD")
    facts = r.get("facts", [])
    if not facts:
        fails.append("RESEARCH no facts noted")
    claims = []
    for i, f in enumerate(facts, 1):
        claim = str(f.get("claim", "")).strip()
        srcs = [s for s in f.get("sources", []) if re.match(r"https?://", str(s))]
        doms = {urlparse(s).netloc.lower().removeprefix("www.") for s in srcs}
        if len(claim) < 10:
            fails.append(f"RESEARCH fact {i} has no proper claim")
        if len(set(srcs)) < 2:
            fails.append(f"RESEARCH fact {i} ({claim[:40]}...) needs 2 different links")
        if not any(d == o.lstrip(".") or d.endswith(o if o.startswith(".") else "." + o) or d == o for d in doms for o in OFFICIAL):
            fails.append(f"RESEARCH fact {i} ({claim[:40]}...) has no official source (regulator / government / AMFI ...)")
        claims.append(claim)
    backed = set()
    for c in claims:
        backed |= number_set(c)
    for ex in r.get("examples", []) or []:          # clearly hypothetical examples need no source
        backed |= number_set(str(ex))
    text = screen_text(spec) + "\n" + caption_body(caption)
    missing = {}
    for num, shown in numbers_needing_source(text):
        if num not in backed:
            missing.setdefault(num, shown)
    for num, shown in missing.items():
        fails.append(f"RESEARCH number '{shown}' is in the reel or caption but in no researched fact - verify it and add the fact with its links, or remove it")


REFS_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "refs", "owner_refs.json")


def check_owner_refs(path, topic, spec, caption, fails, warns, refs_path=REFS_JSON):
    """Owner's rule (28 Dec 2026): a reel on a topic in refs/owner_refs.md must start from the owner's material.
    research.json must list the section in "owner_refs" (written only after reading that section)."""
    if not os.path.exists(refs_path):
        warns.append("OWNER-REF refs/owner_refs.json not found - cannot check the owner's reference topics")
        return
    refs = json.load(open(refs_path, encoding="utf-8"))
    text = "\n".join([topic] + spoken_lines(spec) + [screen_text(spec), caption_body(caption)])
    try:
        acked = set(json.load(open(path, encoding="utf-8")).get("owner_refs", [])) if path and os.path.exists(path) else set()
    except Exception:
        acked = set()
    for sec in refs.get("sections", []):
        hit = None
        for k in sec.get("keywords", []):
            if k.isascii():
                if re.search(r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z])", text, re.I if len(k) > 3 else 0):
                    hit = k; break
            elif k in text:
                hit = k; break
        if hit and sec["id"] not in acked:
            fails.append(f"OWNER-REF the reel touches the owner's reference topic '{sec['title']}' (word: {hit}) - "
                         f"read reels-repo/{refs.get('file', 'refs/owner_refs.md')} section '{sec['id']}' first: the owner's "
                         f"list is the base (never drop or contradict an item; anything not confirmed officially is said as "
                         f"'कुछ पॉलिसियों में'), fix the reel if needed, then add \"owner_refs\": [\"{sec['id']}\"] to research.json")


def load_history(path, fails):
    if not path or not os.path.exists(path):
        fails.append("REPEAT history file missing (reels/history.jsonl) - cannot check repeats")
        return []
    out = []
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except Exception:
                fails.append(f"REPEAT history line {n} is broken")
    return out


def check_repeats(history, spec, caption, topic, skip, fails, warns):
    lines = spoken_lines(spec)
    teach = teaching(lines)
    cap_first = next((l for l in caption_body(caption).splitlines() if norm(l)), "")
    my_bi = bigrams(" ".join(teach))
    for h in history:
        if h.get("date") in skip:
            continue
        tag = f"{h.get('date')} ({h.get('show', '')} {h.get('episode', '')}: {h.get('topic', '')[:40]})"
        if topic and h.get("topic") and ratio(topic, h["topic"]) >= 0.85:
            fails.append(f"REPEAT same topic as {tag}")
        hooks = [x for x in (h.get("hook"), (h.get("lines") or [None])[0]) if x]
        if lines and any(ratio(lines[0], x) >= 0.70 for x in hooks):
            fails.append(f"REPEAT hook (line 1) too close to {tag} - write a new hook in another style")
        if cap_first and h.get("caption_hook") and ratio(cap_first, h["caption_hook"]) >= 0.80:
            fails.append(f"REPEAT caption first line too close to {tag}")
        past_teach = teaching(h.get("lines") or [])
        for i, a in enumerate(teach[1:], 2):
            for j, b in enumerate(past_teach, 1):
                if ratio(a, b) >= 0.75:
                    fails.append(f"REPEAT line {i} too close to {tag} line {j}: '{a[:50]}'")
        pb = bigrams(" ".join(past_teach))
        if my_bi and pb:
            jac = len(my_bi & pb) / len(my_bi | pb)
            if jac >= 0.30:
                fails.append(f"REPEAT teaching text overlaps {tag} ({jac:.0%}) - take a new angle")
            elif jac >= 0.20:
                warns.append(f"REPEAT teaching text partly like {tag} ({jac:.0%})")


def selftest(history_path):
    """Weekly system check: a copy of a published reel must FAIL (repeat), a reel without research must FAIL,
    a waiting-period reel that skipped the owner's reference file must FAIL, and a new reel with proper research must PASS."""
    import tempfile
    hist = [h for h in load_history(history_path, []) if h.get("lines")]
    if not hist:
        print("CONTENT SELFTEST: BROKEN - no reel with lines in the history"); return 1
    d = tempfile.mkdtemp()
    def w(name, obj):
        path = os.path.join(d, name)
        open(path, "w", encoding="utf-8").write(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False))
        return path
    today = today_ist().isoformat()
    cap = w("cap.txt", "selftest caption\n#DalmoneyCapital #Bhagalpur")
    good_r = w("r.json", {"topic": "selftest", "checked": today, "queries": ["q1", "q2"],
                          "facts": [{"claim": "IRDAI caps any waiting period at 36 months", "sources":
                                     ["https://irdai.gov.in/x", "https://policyholder.gov.in/y"]}], "owner_refs": ["health-waiting"]})
    noref_r = w("r2.json", {"topic": "selftest", "checked": today, "queries": ["q1", "q2"],
                            "facts": [{"claim": "IRDAI caps any waiting period at 36 months", "sources":
                                       ["https://irdai.gov.in/x", "https://policyholder.gov.in/y"]}]})
    copy = w("copy.json", {"lines": [{"tts": t, "caps": [t]} for t in hist[0]["lines"]]})
    new = w("new.json", {"lines": [{"tts": t, "caps": [t]} for t in [
        "सेल्फ टेस्ट का अनोखा हुक वाक्य, जो पहले कभी नहीं आया?", "36 महीने से ज़्यादा कोई वेटिंग पीरियड नहीं, यह जाँच की पंक्ति है।",
        "बिल्कुल नई सीखने वाली बात, किसी पुराने रील से अलग।", "ऑफ़र लाइन।", "टीज़र लाइन।"]]})
    def run_check(spec, research):
        cmd = [sys.executable, os.path.abspath(__file__), "check", spec, "--history", history_path, "--caption", cap, "--topic", "selftest"]
        if research:
            cmd += ["--research", research]
        import subprocess
        r = subprocess.run(cmd, capture_output=True, text=True)
        if not r.stdout.startswith("CONTENT CHECK:"):
            return "crash: " + (r.stderr.strip().splitlines() or ["?"])[-1]   # a crash is never a pass or a fail
        return r.returncode
    results = {"copy of a published reel FAILs": run_check(copy, good_r) == 1,
               "reel without research FAILs": run_check(new, None) == 1,
               "waiting-period reel without the owner's reference FAILs": run_check(new, noref_r) == 1,
               "new reel with research PASSes": run_check(new, good_r) == 0}
    ok = all(results.values())
    print("CONTENT SELFTEST: " + ("OK" if ok else "BROKEN"))
    for k, v in results.items():
        print(("  ok: " if v else "  BROKEN: ") + k)
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["check", "add", "selftest"])
    ap.add_argument("spec", nargs="?", default="")
    ap.add_argument("--research")
    ap.add_argument("--history", required=True)
    ap.add_argument("--caption", default="")
    ap.add_argument("--topic", default="")
    ap.add_argument("--date", default="")
    ap.add_argument("--skip-date", action="append", default=[])
    ap.add_argument("--show", default="")
    ap.add_argument("--episode", default="")
    a = ap.parse_args()
    if a.mode == "selftest":
        sys.exit(selftest(a.history))
    spec = json.load(open(a.spec, encoding="utf-8"))
    caption = open(a.caption, encoding="utf-8").read()
    if a.mode == "add":
        lines = spoken_lines(spec)
        cap_first = next((l for l in caption_body(caption).splitlines() if norm(l)), "")
        entry = {"date": a.date, "show": a.show, "episode": a.episode, "topic": a.topic,
                 "hook": lines[0] if lines else "", "lines": lines, "caption_hook": cap_first}
        with open(a.history, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        print(f"history: added {a.date} {a.show} {a.episode}")
        return
    fails, warns = [], []
    check_research(a.research, a.topic, spec, caption, fails, warns, today_ist())
    check_owner_refs(a.research, a.topic, spec, caption, fails, warns)
    check_repeats(load_history(a.history, fails), spec, caption, a.topic, set(a.skip_date) | ({a.date} if a.date else set()), fails, warns)
    print("CONTENT CHECK: " + ("FAIL" if fails else "PASS"))
    for x in fails:
        print("  FAIL:", x)
    for x in warns:
        print("  warn:", x)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
