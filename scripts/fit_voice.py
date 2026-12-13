#!/usr/bin/env python3
"""Put each ElevenLabs line into its own 8 s slot, so the voice-over matches the clips exactly.

  fit_voice.py voice/ -o voice_synced.wav [--clip-len 8] [--lead 0.15] [--max-speed 1.12]

voice/ holds v01.mp3, v02.mp3 ... (one file per clip, named as in voice.md).
For clip k the line starts at (k-1)*8 + lead seconds. A line longer than its slot is sped up
gently (pitch kept) up to --max-speed; beyond that the tool stops and tells you which line to
shorten. Leading and trailing silence in each file is trimmed first.
Output: one WAV whose length is exactly clips x 8 s. Drop it on the timeline at 0:00 under
clip01.mp4 ... and everything lines up.
"""
import argparse
import glob
import os
import re
import subprocess
import sys
import tempfile


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-1500:])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("-o", "--out", default="voice_synced.wav")
    ap.add_argument("--clip-len", type=float, default=8.0)
    ap.add_argument("--lead", type=float, default=0.15, help="silence before each line starts")
    ap.add_argument("--tail", type=float, default=0.25, help="silence kept at the end of each slot")
    ap.add_argument("--max-speed", type=float, default=1.12)
    a = ap.parse_args()

    files = {}
    for f in glob.glob(os.path.join(a.folder, "*")):
        m = re.match(r"v(\d+)\.(mp3|wav|m4a|ogg|flac)$", os.path.basename(f), re.I)
        if m:
            files[int(m.group(1))] = f
    if not files:
        sys.exit("no v01.mp3, v02.mp3 ... files found")
    n = max(files)
    missing = [k for k in range(1, n + 1) if k not in files]
    if missing:
        print("WARNING: no voice for clip(s) " + ", ".join(map(str, missing)) + " (those slots stay silent)")

    tmp = tempfile.mkdtemp(prefix="fitvoice_")
    room = a.clip_len - a.lead - a.tail
    inputs, chains, labels, report, too_long = [], [], [], [], []
    for k in range(1, n + 1):
        if k not in files:
            continue
        trimmed = os.path.join(tmp, f"t{k:02d}.wav")
        run(["ffmpeg", "-y", "-v", "error", "-i", files[k], "-ac", "1", "-ar", "48000", "-af",
             "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",
             trimmed])
        d = dur(trimmed)
        speed = max(1.0, d / room)
        if speed > a.max_speed:
            too_long.append(f"v{k:02d}: {d:.2f} s of speech, slot has {room:.2f} s (needs x{speed:.2f}). Cut about {int((d - room) * 2.7) + 1} words.")
            continue
        i = len(inputs) // 2 + 1
        inputs += ["-i", trimmed]
        start_ms = int(round(((k - 1) * a.clip_len + a.lead) * 1000))
        tempo = f"atempo={speed:.4f}," if speed > 1.001 else ""
        chains.append(f"[{i}:a]{tempo}adelay={start_ms}[a{k}]")
        labels.append(f"[a{k}]")
        report.append(f"clip {k:2d}  v{k:02d}  {d:5.2f} s" + (f"  sped up x{speed:.2f}" if speed > 1.001 else "") +
                      f"  plays {(k - 1) * a.clip_len + a.lead:6.2f}-{(k - 1) * a.clip_len + a.lead + d / speed:6.2f} s")
    if too_long:
        print("These lines are too long for their clip:\n  " + "\n  ".join(too_long))
        print("Shorten them in story.json, rebuild, regenerate those lines, run again. No file written.")
        return 1
    total = n * a.clip_len
    fc = ";".join(chains + [f"[0:a]{''.join(labels)}amix=inputs={len(labels) + 1}:duration=first:normalize=0[out]"])
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-t", f"{total}", "-i", "anullsrc=r=48000:cl=mono", *inputs,
         "-filter_complex", fc, "-map", "[out]", "-t", f"{total}", "-c:a", "pcm_s16le", a.out])
    print("\n".join(report))
    print(f"\nWrote {a.out}: {dur(a.out):.2f} s = {n} clips x {a.clip_len:g} s. Place it at 0:00 under clip01.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
