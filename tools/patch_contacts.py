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

# Voice-take patch (27 Dec 2026): a reel went out with 3-4 s of dead air because a garbled,
# quiet part of a voice take was muted by trim_gate and the take was still accepted.
# Now a take with any gap longer than 0.6 s inside the line is penalised and not accepted,
# and up to 5 takes are tried.
V = [
 ("make_video.py",
  "        for k, temp in enumerate([0.7, 0.6, 0.8]):",
  "        for k, temp in enumerate([0.7, 0.6, 0.8, 0.65, 0.75]):"),
 ("make_video.py",
  "            score = sc - (0 if ok_rate else 0.3) - (0 if ok_len else 0.3)",
  "            gap = max([d for _, d in pauses(x)] or [0])   # dead air inside the line (a muted garbled part)\n"
  "            ok_gap = gap <= 0.6\n"
  "            score = sc - (0 if ok_rate else 0.3) - (0 if ok_len else 0.3) - (0 if ok_gap else 0.5)"),
 ("make_video.py",
  "            if sc >= 0.62 and ok_rate and ok_len:",
  "            if sc >= 0.62 and ok_rate and ok_len and ok_gap:"),
]
for f, old, new in V:
    p = os.path.join(eng, f); s = open(p, encoding="utf-8").read()
    if new in s or new.splitlines()[-1] in s: continue   # already applied (later patches may add lines inside)
    assert s.count(old) == 1, f"{f}: expected 1 match, found {s.count(old)}"
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
s = open(os.path.join(eng, "make_video.py"), encoding="utf-8").read()
assert "ok_gap = gap <= 0.6" in s and "and ok_len and ok_gap:" in s, "voice-take patch missing"
print("voice-take patch: takes with gaps over 0.6 s are rejected")

# Memory patch (27 Dec 2026): the workspace allows 6 GB; loading the voice model leaves ~1 GB of
# freed-but-held memory, and a runaway take (no stop, up to 40 s of babble) spikes memory further -
# together they went over 6 GB and the run was killed. Now: memory is trimmed after loading and after
# every take, the voice reference is prepared once (not on every take), and a take is capped at a
# length well above any valid line (a capped take fails the checks and the next take is tried).
M = [
 ("make_video.py",
  "    tts = ChatterboxMultilingualTTS.from_pretrained(device='cpu')\n"
  "    asr = WhisperModel('small', device='cpu', compute_type='int8')\n",
  "    import gc, ctypes\n"
  "    _libc = ctypes.CDLL('libc.so.6')\n"
  "    def _trim(): gc.collect(); _libc.malloc_trim(0)\n"
  "    tts = ChatterboxMultilingualTTS.from_pretrained(device='cpu'); _trim()   # frees ~1 GB left from loading\n"
  "    asr = WhisperModel('small', device='cpu', compute_type='int8'); _trim()\n"
  "    tts.prepare_conditionals(REF, exaggeration=0.5); _trim()   # voice reference prepared once\n"
  "    _t3inf = tts.t3.inference; _cap = {'n': 1000}\n"
  "    def _capped(*a, **kw):\n"
  "        kw['max_new_tokens'] = min(kw.get('max_new_tokens', 1000), _cap['n']); return _t3inf(*a, **kw)\n"
  "    tts.t3.inference = _capped   # a runaway take stops early instead of using GBs of memory\n"),
 ("make_video.py",
  "            wav = tts.generate(ln['tts'], language_id='hi', audio_prompt_path=REF,\n"
  "                               exaggeration=0.5, cfg_weight=0.5, temperature=temp)\n"
  "            ta.save(raw, wav, tts.sr)\n",
  "            _cap['n'] = int(5 * len(ln['tts'].replace(' ', ''))) + 100   # ~25 tokens/s; valid lines are far shorter\n"
  "            wav = tts.generate(ln['tts'], language_id='hi',\n"
  "                               exaggeration=0.5, cfg_weight=0.5, temperature=temp)\n"
  "            ta.save(raw, wav, tts.sr); del wav; _trim()\n"),
 ("make_video.py",
  "    r = subprocess.run([sys.executable, os.path.abspath(__file__), sys.argv[1], OUT, '--voice-only'])\n",
  "    r = subprocess.run([sys.executable, os.path.abspath(__file__), sys.argv[1], OUT, '--voice-only'],\n"
  "                       env=dict(os.environ, MALLOC_ARENA_MAX='2'))   # less memory fragmentation\n"),
]
for f, old, new in M:
    p = os.path.join(eng, f); s = open(p, encoding="utf-8").read()
    if new in s: continue
    assert s.count(old) == 1, f"{f}: expected 1 match, found {s.count(old)}"
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
s = open(os.path.join(eng, "make_video.py"), encoding="utf-8").read()
assert "_trim()   # frees ~1 GB" in s and "del wav; _trim()" in s and "MALLOC_ARENA_MAX='2'" in s, "memory patch missing"
print("memory patch: voice stage trimmed to stay under the 6 GB limit")

# Speech-detector patch (27 Dec 2026): a take can be loud enough for the loudness check yet be noise or
# babble, not speech (the audit found 4.2 s of it in a test reel). Each take is now checked with the SAME
# speech detector the pre-post audit uses: any stretch over 0.6 s without speech inside the line, or a take
# that starts more than 0.5 s before its speech, is rejected and the next take is tried.
S = [
 ("make_video.py",
  "            gap = max([d for _, d in pauses(x)] or [0])   # dead air inside the line (a muted garbled part)\n",
  "            gap = max([d for _, d in pauses(x)] or [0])   # dead air inside the line (a muted garbled part)\n"
  "            from faster_whisper.vad import get_speech_timestamps, VadOptions\n"
  "            _x16 = np.interp(np.arange(0, len(x), SR / 16000), np.arange(len(x)), x).astype(np.float32)\n"
  "            _ts = get_speech_timestamps(_x16, VadOptions(threshold=0.5, min_silence_duration_ms=250, speech_pad_ms=60))\n"
  "            if not _ts:\n"
  "                gap = 99.0\n"
  "            else:\n"
  "                _holes = [(_ts[k+1]['start'] - _ts[k]['end']) / 16000 for k in range(len(_ts) - 1)]\n"
  "                _lead = _ts[0]['start'] / 16000; _tail = (len(_x16) - _ts[-1]['end']) / 16000\n"
  "                gap = max([gap] + _holes + ([_lead + 0.1] if _lead > 0.5 else []) + ([_tail] if _tail > 0.8 else []))   # same detector as the audit\n"),
]
for f, old, new in S:
    p = os.path.join(eng, f); s = open(p, encoding="utf-8").read()
    if new in s: continue
    assert s.count(old) == 1, f"{f}: expected 1 match, found {s.count(old)}"
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
s = open(os.path.join(eng, "make_video.py"), encoding="utf-8").read()
assert "# same detector as the audit" in s, "speech-detector patch missing"
print("speech-detector patch: takes with noise instead of speech are rejected")
