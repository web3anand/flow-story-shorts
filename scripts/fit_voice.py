#!/usr/bin/env python3
"""Place every voice line at its exact second, and write captions timed from the real audio.

  fit_voice.py voice/ --lines out/lines.json -o voice_synced.wav

voice/ can hold, for each speaker, EITHER
  one file for all their lines  (narrator.mp3, keeper.mp3 ...)   made with the single-paste
                                 blocks in voice.md; it is cut at the pauses between lines
  OR one file per line          (L001_narrator.mp3, L002_keeper.mp3 ...)
Each line starts at the second given in lines.json. A line longer than its room (until the next
line or the end of its clip) is sped up gently with pitch kept, up to --max-speed; beyond that
the tool stops and names the line to shorten.

Writes:
  voice_synced.wav   exactly clips x 8 s long; put it at 0:00 under clip01
  subs_synced.srt    captions on the real line timings, coloured per speaker
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_prompts import srt_cues  # noqa: E402

SR = 16000


def run(cmd):
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode:
        sys.exit(r.stderr.decode(errors="ignore")[-1500:])
    return r.stdout


def load(path):
    raw = run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"])
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def voiced(x, frame=0.02):
    n = int(SR * frame)
    m = len(x) // n
    rms = np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1) + 1e-12)
    db = 20 * np.log10(rms)
    thr = max(-45.0, np.percentile(db, 95) - 35)
    return db > thr, frame


def trim(x):
    v, f = voiced(x)
    idx = np.where(v)[0]
    if not len(idx):
        return x[:0]
    a, b = int(idx[0] * f * SR), int((idx[-1] + 1) * f * SR)
    return x[max(0, a - int(0.03 * SR)):b + int(0.05 * SR)]


def split(x, count, name):
    """Cut a single-paste file into `count` lines at its longest pauses."""
    if count == 1:
        return [trim(x)], None
    v, f = voiced(x)
    runs, i = [], 0
    idx = np.where(v)[0]
    if not len(idx):
        sys.exit(f"{name}: no speech found")
    first, last = idx[0], idx[-1]
    i = first
    while i <= last:
        if not v[i]:
            j = i
            while j <= last and not v[j]:
                j += 1
            runs.append((j - i, i, j))
            i = j
        else:
            i += 1
    if len(runs) < count - 1:
        sys.exit(f"{name}: expected {count} lines but found only {len(runs) + 1} speech parts. Check the file has every line.")
    runs.sort(reverse=True)
    cut, rest = runs[:count - 1], runs[count - 1:]
    warn = None
    shortest_cut = cut[-1][0] * f
    longest_rest = rest[0][0] * f if rest else 0.0
    if shortest_cut < 0.6 or (rest and shortest_cut < longest_rest + 0.25):
        warn = (f"{name}: pauses between lines are not clearly longer than pauses inside lines "
                f"({shortest_cut:.2f} s vs {longest_rest:.2f} s). Check the order in the report, or use line-by-line files.")
    bounds = sorted(((a + b) // 2) for _, a, b in cut)
    edges = [first] + bounds + [last + 1]
    parts = [trim(x[int(edges[k] * f * SR):int(edges[k + 1] * f * SR)]) for k in range(count)]
    return parts, warn


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--lines", required=True, help="lines.json written by build_prompts.py")
    ap.add_argument("-o", "--out", default="voice_synced.wav")
    ap.add_argument("--max-speed", type=float, default=1.15)
    a = ap.parse_args()

    man = json.load(open(a.lines))
    lines, clip_len, n_clips = man["lines"], float(man["clip_len"]), int(man["clips"])
    total = n_clips * clip_len
    files = {os.path.basename(p).lower(): p for p in glob.glob(os.path.join(a.folder, "*"))
             if p.lower().endswith((".mp3", ".wav", ".m4a", ".ogg", ".flac"))}

    audio, warnings = {}, []
    for spk in dict.fromkeys(l["speaker"] for l in lines):
        mine = [l for l in lines if l["speaker"] == spk]
        single = next((files[k] for k in files if os.path.splitext(k)[0] == spk.lower()), None)
        if single:
            parts, warn = split(load(single), len(mine), os.path.basename(single))
            if warn:
                warnings.append(warn)
            for l, p in zip(mine, parts):
                audio[l["id"]] = p
        else:
            for l in mine:
                f = next((files[k] for k in files if k.startswith(l["id"].lower())), None)
                if f:
                    audio[l["id"]] = trim(load(f))
    missing = [l["id"] for l in lines if l["id"] not in audio]
    if missing:
        sys.exit("No audio for: " + ", ".join(missing) + f". Put {lines[0]['speaker'].lower()}.mp3 (one file per voice) "
                 "or L001_name.mp3 ... (one file per line) in the folder.")

    starts = sorted(l["start"] for l in lines)
    track = np.zeros(int(total * SR) + SR, np.float32)
    tmp = tempfile.mkdtemp(prefix="fitvoice_")
    report, too_long, played = [], [], {}
    for l in lines:
        x = audio[l["id"]]
        d = len(x) / SR
        nxt = [s for s in starts if s > l["start"] + 0.01]
        room = min(nxt[0] - 0.1 if nxt else total, l["clip_start"] + clip_len - 0.2) - l["start"]
        speed = max(1.0, d / room) if room > 0 else 99
        if speed > a.max_speed:
            too_long.append(f"{l['id']} ({l['speaker']}, clip {l['clip']:02d}): {d:.2f} s of speech, room {room:.2f} s. "
                            f"Cut about {int((d - room) * 2.7) + 1} words.")
            continue
        if speed > 1.001:
            src, dst = os.path.join(tmp, "in.wav"), os.path.join(tmp, "out.wav")
            (np.clip(x, -1, 1) * 32767).astype(np.int16).tofile(src + ".raw")
            run(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", src + ".raw",
                 "-af", f"atempo={speed:.4f}", "-f", "s16le", dst + ".raw"])
            x = np.fromfile(dst + ".raw", np.int16).astype(np.float32) / 32768.0
        i = int(round(l["start"] * SR))
        track[i:i + len(x)] += x[:max(0, len(track) - i)]
        played[l["id"]] = len(x) / SR
        report.append(f"{l['id']}  clip {l['clip']:02d}  {l['speaker']:<10} {l['start']:6.2f}-{l['start'] + len(x) / SR:6.2f} s"
                      + (f"  sped up x{speed:.2f}" if speed > 1.001 else ""))
    if too_long:
        print("These lines are too long for their place:\n  " + "\n  ".join(too_long))
        print("Shorten them in story.json, rebuild, regenerate those lines, and run again. Nothing written.")
        return 1

    track = np.clip(track[:int(total * SR)], -1, 1)
    raw = os.path.join(tmp, "track.raw")
    (track * 32767).astype(np.int16).tofile(raw)
    run(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", raw,
         "-ar", "48000", "-c:a", "pcm_s16le", a.out])
    subs = os.path.splitext(a.out)[0].replace("voice_synced", "subs_synced")
    subs = subs if subs != os.path.splitext(a.out)[0] else os.path.splitext(a.out)[0] + "_subs"
    open(subs + ".srt", "w").write(srt_cues(lines, man.get("captions", {}), played))
    print("\n".join(report))
    for w in warnings:
        print("WARNING:", w)
    print(f"\nWrote {a.out} ({total:g} s = {n_clips} clips x {clip_len:g} s) and {subs}.srt. Put the voice at 0:00 under clip01.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
