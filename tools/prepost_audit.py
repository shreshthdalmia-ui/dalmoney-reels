#!/usr/bin/env python3
"""Dalmoney Capital - pre-post audit for a reel. Run it before scheduling anything.

Usage:
  python3 prepost_audit.py VIDEO.mp4 --kind mf|service --caption caption.txt \
      [--comment first_comment.txt] [--title "YouTube title"] [--json audit.json] \
      [--spec spec.json --research research.json --history reels/history.jsonl --topic "<topic>" \
       [--date YYYY-MM-DD] [--skip-date YYYY-MM-DD]]

Prints "AUDIT: PASS" or "AUDIT: FAIL" with every reason, exit code 0 / 1.
Parts:
  A. AUDIO  - tools/audio_check.py (dead air, late start, stutter, sync, loudness)
  B. VIDEO  - 1080x1920, 15-90 s, no black stretches
  C. TEXT   - brand rules on the caption / first comment / YouTube title
  D. CONTENT - (with --spec) tools/content_check.py: researched facts with sources for every number,
               and no repeat of an earlier reel (topic, hook, teaching lines)
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# Company / product names that must never appear (word match, case-insensitive)
BANNED_NAMES = [
    "ICICI", "HDFC", "SBI", "LIC", "Kotak", "Axis", "Bajaj", "Aditya Birla", "Birla",
    "Tata AIA", "Tata", "Max Life", "Star Health", "Niva Bupa", "Care Health",
    "ICICI Lombard", "HDFC Ergo", "Go Digit", "Acko", "New India Assurance",
    "United India", "Oriental Insurance", "National Insurance", "Reliance", "Bharti AXA",
    "Policybazaar", "PolicyBazaar", "PB Partner", "Motilal", "Zerodha", "Groww", "Upstox",
    "Angel One", "Paytm", "Kuvera", "Nippon", "Mirae", "Parag Parikh", "PPFAS", "DSP",
    "Edelweiss", "Borderless", "Quant", "Canara", "Bandhan", "IDBI", "UTI",
]
# Words / claims that must never appear
BANNED_PHRASES = [
    r"direct\s+plan", r"zero\s+commission", r"\badvice\b", r"\badvis[oe]r\b", "सलाह",
    r"never\s+be\s+rejected", r"100\s*%\s*पास", "कभी रिजेक्ट नहीं",
]
# Wrong brand spellings (case-sensitive: "Dalmoney" and "DALMONEY" are correct)
BAD_SPELLINGS = [r"Dal\s+[Mm]oney", r"DAL\s+MONEY", r"DalMoney", r"Dalmony", r"Dalmoni\b"]
ALLOWED_PHONES = {"9431090292", "7319641076", "7858009148"}
MF_IDENTITY = "Dalmoney Capital (Dalmia Smart Financial Services LLP) | AMFI Registered Mutual Fund Distributor | ARN-324456"
MF_WARN_EN = "Mutual Fund investments are subject to market risks, read all scheme related documents carefully."
MF_WARN_HI = "म्यूचुअल फंड निवेश बाज़ार जोखिमों के अधीन हैं"


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def video_checks(path, fails, warns):
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height,avg_frame_rate:format=duration", "-of", "json", path])
    info = json.loads(r.stdout or "{}")
    st = (info.get("streams") or [{}])[0]
    w, h = st.get("width"), st.get("height")
    dur = float(info.get("format", {}).get("duration", 0) or 0)
    if (w, h) != (1080, 1920):
        fails.append(f"video size {w}x{h}, expected 1080x1920")
    if not 15 <= dur <= 90:
        fails.append(f"video length {dur:.1f}s, expected 15-90 s")
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vf",
             "blackdetect=d=0.5:pix_th=0.10", "-an", "-f", "null", "-"])
    for m in re.finditer(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)", r.stderr):
        fails.append(f"black screen {float(m.group(3)):.1f}s at {float(m.group(1)):.1f}s")
    return dur


def text_checks(kind, caption, comment, title, fails, warns):
    alltext = "\n".join([caption, comment, title])
    for name in BANNED_NAMES:
        if re.search(r"(?<![A-Za-z])" + re.escape(name) + r"(?![A-Za-z])", alltext, re.I):
            fails.append(f"company name in text: {name}")
    for pat in BANNED_PHRASES:
        if re.search(pat, alltext, re.I):
            fails.append(f"banned word / claim in text: {pat}")
    for pat in BAD_SPELLINGS:
        if re.search(pat, alltext):
            fails.append(f"wrong brand spelling: {pat} (must be 'Dalmoney Capital')")
    # phone numbers: only the firm's numbers, Abhishek Dalmia's first in the caption
    digits_cap = re.sub(r"[^\d]", "", caption)
    for m in re.finditer(r"(?<!\d)(?:91)?([6-9]\d{9})(?!\d)", re.sub(r"[ \-]", "", alltext)):
        if m.group(1) not in ALLOWED_PHONES:
            fails.append(f"unknown phone number: {m.group(1)}")
    a, s = digits_cap.find("9431090292"), digits_cap.find("7319641076")
    if a == -1 or s == -1:
        fails.append("caption must carry both numbers: 94310 90292 | 73196 41076")
    elif s < a:
        fails.append("Shreshth's number appears before Abhishek's in the caption")
    # disclosures
    if kind == "mf":
        if not caption.strip().startswith(MF_IDENTITY):
            fails.append("mf caption must start with the identity line (registered name | AMFI | ARN)")
        for need in ["EUIN: E364671", MF_WARN_EN, MF_WARN_HI]:
            if need not in caption:
                fails.append(f"mf caption missing: {need[:50]}")
    else:
        if "ARN-" in caption:
            fails.append("service caption must not carry the ARN line")
    if "Voiceover is AI-generated." not in caption:
        fails.append("caption missing 'Voiceover is AI-generated.'")
    tags = re.findall(r"#\w+", caption)
    if len(tags) != 5:
        fails.append(f"caption has {len(tags)} hashtags, expected exactly 5")
    for need in ["#DalmoneyCapital", "#Bhagalpur"]:
        if need not in tags:
            fails.append(f"caption missing {need}")
    if len(caption) > 2200:
        fails.append(f"caption {len(caption)} characters, Instagram limit 2200")
    if title:
        if len(title) > 100:
            fails.append(f"YouTube title {len(title)} characters, limit 100")
        if "#shorts" not in title.lower():
            fails.append("YouTube title missing #Shorts")
        if len(title) > 70:
            warns.append(f"YouTube title {len(title)} characters (plan says at most 70)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--kind", required=True, choices=["mf", "service"])
    ap.add_argument("--caption", required=True)
    ap.add_argument("--comment", default=None)
    ap.add_argument("--title", default="")
    ap.add_argument("--json", default=None)
    ap.add_argument("--spec", default=None)
    ap.add_argument("--research", default=None)
    ap.add_argument("--history", default=None)
    ap.add_argument("--topic", default="")
    ap.add_argument("--date", default="")
    ap.add_argument("--skip-date", action="append", default=[])
    a = ap.parse_args()

    fails, warns = [], []
    caption = open(a.caption, encoding="utf-8").read()
    comment = open(a.comment, encoding="utf-8").read() if a.comment else ""

    # A. audio
    r = run([sys.executable, os.path.join(HERE, "audio_check.py"), a.video])
    audio_lines = [l for l in r.stdout.splitlines() if l.strip()]
    if r.returncode != 0:
        fails += ["AUDIO " + l.strip() for l in audio_lines if l.strip().startswith("FAIL")] or \
                 ["AUDIO check could not run: " + (r.stderr.strip().splitlines() or ["?"])[-1]]
    warns += ["AUDIO " + l.strip() for l in audio_lines if l.strip().startswith("warn")]
    # B. video
    dur = video_checks(a.video, fails, warns)
    # C. text
    text_checks(a.kind, caption, comment, a.title, fails, warns)
    # D. content: research + no repeats
    if a.spec:
        cmd = [sys.executable, os.path.join(HERE, "content_check.py"), "check", a.spec,
               "--history", a.history or os.path.join(HERE, "..", "reels", "history.jsonl"),
               "--caption", a.caption, "--topic", a.topic]
        if a.research:
            cmd += ["--research", a.research]
        if a.date:
            cmd += ["--date", a.date]
        for d in a.skip_date:
            cmd += ["--skip-date", d]
        r = run(cmd)
        cl = [l.strip() for l in r.stdout.splitlines() if l.strip()]
        if r.returncode != 0:
            fails += ["CONTENT " + l[len("FAIL: "):] for l in cl if l.startswith("FAIL:")] or \
                     ["CONTENT check could not run: " + (r.stderr.strip().splitlines() or ["?"])[-1]]
        warns += ["CONTENT " + l[len("warn: "):] for l in cl if l.startswith("warn:")]

    status = "FAIL" if fails else "PASS"
    print(f"AUDIT: {status}  ({os.path.basename(a.video)}, {dur:.1f}s, kind {a.kind})")
    if audio_lines:
        print("  " + audio_lines[0])
    for x in fails:
        print("  FAIL:", x)
    for x in warns:
        print("  warn:", x)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"status": status, "fails": fails, "warnings": warns,
                       "audio": audio_lines}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if status == "PASS" else 1)


if __name__ == "__main__":
    main()
