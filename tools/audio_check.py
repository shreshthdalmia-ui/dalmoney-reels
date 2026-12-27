#!/usr/bin/env python3
"""Dalmoney Capital - audio audit for a finished reel (run before scheduling).

Usage:  python3 audio_check.py <video.mp4> [--json out.json]
Needs:  ffmpeg, ffprobe, numpy, faster-whisper
        (pip install --break-system-packages -q faster-whisper)

Prints "AUDIO CHECK: PASS" or "AUDIO CHECK: FAIL" with the reasons, and exits
with code 0 (pass) or 1 (fail).

Checks (added after the 26 Dec 2026 reel went out with 3-4 s of broken voice):
  1. Dead air: any stretch without voice longer than MAX_PAUSE seconds between
     two spoken parts (Silero voice detector, bundled with faster-whisper).
  2. Late start: voice must start within MAX_LEAD seconds.
  3. Stutter / garble: the Hindi transcript must not contain the same letter
     three times in a row or the same word three times in a row.
  4. Technical: audio and video lengths match, no gaps in the audio stream,
     loudness neither too low nor clipping.
"""
import json
import re
import subprocess
import sys
import tempfile
import wave
import os

import numpy as np

MAX_PAUSE = 1.3      # seconds without voice between spoken parts -> FAIL
WARN_PAUSE = 0.9     # seconds -> WARN (shown in the report, not a failure)
MAX_LEAD = 1.0       # voice must start within this many seconds
MIN_MEAN_DB = -30.0  # quieter than this on average -> FAIL
MAX_PEAK_DB = -0.3   # louder than this peak -> FAIL (clipping)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def to_wav(src, dst):
    r = run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", "16000", dst])
    if r.returncode != 0:
        raise SystemExit("ffmpeg failed: " + r.stderr)


def load_wav(path):
    w = wave.open(path)
    a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return a


def stream_durations(src):
    r = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration",
             "-of", "json", src])
    d = {}
    for s in json.loads(r.stdout).get("streams", []):
        try:
            d[s["codec_type"]] = float(s.get("duration", "nan"))
        except ValueError:
            pass
    return d


def audio_packet_gaps(src):
    r = run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
             "packet=pts_time", "-of", "csv=p=0", src])
    pts = []
    for x in r.stdout.split():
        x = x.strip().strip(",")
        try:
            pts.append(float(x))
        except ValueError:
            pass
    gaps = []
    for a, b in zip(pts, pts[1:]):
        if b - a > 0.1:
            gaps.append((round(a, 2), round(b, 2)))
    return gaps


def loudness(src):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", src, "-af", "volumedetect", "-f", "null", "-"])
    mean = re.search(r"mean_volume: (-?[\d.]+) dB", r.stderr)
    peak = re.search(r"max_volume: (-?[\d.]+) dB", r.stderr)
    return (float(mean.group(1)) if mean else None, float(peak.group(1)) if peak else None)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    src = sys.argv[1]
    out_json = None
    if "--json" in sys.argv:
        out_json = sys.argv[sys.argv.index("--json") + 1]

    fails, warns = [], []
    tmp = tempfile.mkdtemp()
    wav = os.path.join(tmp, "a.wav")
    to_wav(src, wav)
    audio = load_wav(wav)
    sr = 16000
    dur = len(audio) / sr

    # 4. technical
    d = stream_durations(src)
    if "audio" not in d:
        fails.append("no audio track")
    elif "video" in d and abs(d["audio"] - d["video"]) > 0.3:
        fails.append(f"audio {d['audio']:.2f}s and video {d['video']:.2f}s lengths differ")
    pg = audio_packet_gaps(src)
    if pg:
        fails.append(f"gaps in the audio stream at {pg[:5]}")
    mean_db, peak_db = loudness(src)
    if mean_db is not None and mean_db < MIN_MEAN_DB:
        fails.append(f"too quiet (mean {mean_db} dB)")
    if peak_db is not None and peak_db > MAX_PEAK_DB:
        fails.append(f"clipping (peak {peak_db} dB)")

    # 1 + 2. voice activity
    from faster_whisper.vad import get_speech_timestamps, VadOptions
    ts = get_speech_timestamps(audio, VadOptions(threshold=0.5, min_silence_duration_ms=250,
                                                 speech_pad_ms=60))
    segs = [(t["start"] / sr, t["end"] / sr) for t in ts]
    pauses = []
    if not segs:
        fails.append("no voice found")
    else:
        if segs[0][0] > MAX_LEAD:
            fails.append(f"voice starts late, at {segs[0][0]:.2f}s")
        for (s1, e1), (s2, e2) in zip(segs, segs[1:]):
            gap = s2 - e1
            if gap > WARN_PAUSE:
                pauses.append((round(e1, 2), round(s2, 2), round(gap, 2)))
                if gap > MAX_PAUSE:
                    fails.append(f"{gap:.1f}s without voice at {e1:.1f}-{s2:.1f}s (dead air / broken voice)")
                else:
                    warns.append(f"{gap:.1f}s pause at {e1:.1f}s")

    # 3. stutter / garble in the transcript
    transcript = []
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("small", device="cpu", compute_type="int8")
        result, _ = model.transcribe(audio, language="hi", beam_size=5, vad_filter=False)
        for s in result:
            text = s.text.strip()
            transcript.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": text})
            if re.search(r"([\u0915-\u0939\u0958-\u095F])\1\1", text):
                fails.append(f"stutter near {s.start:.1f}s: \"{text}\"")
            words = text.split()
            for i in range(len(words) - 2):
                if words[i] == words[i + 1] == words[i + 2]:
                    fails.append(f"repeated word near {s.start:.1f}s: \"{words[i]}\"")
                    break
    except Exception as e:  # transcription is a second check; voice detection above is the main one
        warns.append(f"transcript check skipped: {e}")

    status = "FAIL" if fails else "PASS"
    report = {"file": src, "duration": round(dur, 2), "status": status, "fails": fails,
              "warnings": warns, "long_pauses": pauses,
              "voice_starts_at": round(segs[0][0], 2) if segs else None,
              "mean_db": mean_db, "peak_db": peak_db, "transcript": transcript}
    if out_json:
        with open(out_json, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=1)
    print(f"AUDIO CHECK: {status}  ({os.path.basename(src)}, {dur:.1f}s, longest pause "
          f"{max([p[2] for p in pauses], default=0):.1f}s, mean {mean_db} dB, peak {peak_db} dB)")
    for x in fails:
        print("  FAIL:", x)
    for x in warns:
        print("  warn:", x)
    sys.exit(0 if status == "PASS" else 1)


if __name__ == "__main__":
    main()
