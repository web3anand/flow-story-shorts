#!/usr/bin/env python3
"""Split a narration script into Flow clips: one 8 s clip = one voice line.

  split_script.py script.txt [-o clips.json] [--max-words 21] [--clips-per-video 4]

Each clip gets the words spoken during it, cut at sentence or clause ends, never more than
--max-words (21 words is about 7.5 s at a calm storyteller pace). Clips are grouped into Flow
videos of four (0-8, 8-16, 16-24, 24-32 s; then a new video).

Because every clip has its own voice line, the voice-over can be generated line by line and
dropped into fixed 8 s slots (scripts/fit_voice.py), so picture and voice line up exactly.
"""
import argparse
import json
import re
import sys


def tokens(text):
    out = []
    for raw in re.findall(r"\S+", text):
        kind = ""
        if re.search(r"[.!?…][\"')\]]*$", raw):
            kind = "sentence"
        elif re.search(r"[,;:—–][\"')\]]*$", raw):
            kind = "clause"
        out.append((raw, kind))
    return out


def split(text, max_words):
    toks = tokens(text)
    clips, i = [], 0
    while i < len(toks):
        end = min(i + max_words, len(toks))
        if end < len(toks):
            window = range(end - 1, i + max(6, max_words // 3) - 1, -1)
            cut = next((j for j in window if toks[j][1] == "sentence"), None)
            if cut is None:
                cut = next((j for j in window if toks[j][1] == "clause"), None)
            end = (cut + 1) if cut is not None else end
        clips.append(" ".join(t for t, _ in toks[i:end]))
        i = end
    return clips


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script")
    ap.add_argument("-o", "--out", default="clips.json")
    ap.add_argument("--max-words", type=int, default=21)
    ap.add_argument("--clips-per-video", type=int, default=4)
    a = ap.parse_args()

    text = " ".join(open(a.script).read().split())
    lines = split(text, a.max_words)
    n = len(lines)
    videos = [lines[k:k + a.clips_per_video] for k in range(0, n, a.clips_per_video)]
    json.dump({"videos": [{"clips": [{"narration": t} for t in v]} for v in videos]}, open(a.out, "w"), indent=2)

    words = len(text.split())
    print(f"{words} words -> {n} clips ({n * 8} s of picture) in {len(videos)} Flow video(s)\n")
    for vi, v in enumerate(videos, 1):
        print(f"VIDEO {vi}")
        for ci, t in enumerate(v, 1):
            k = (vi - 1) * a.clips_per_video + ci
            wc = len(t.split())
            flag = "  <- short line, the clip will be quiet at the end" if wc < 9 and k < n else ""
            print(f"  clip {k} ({(k - 1) * 8}-{k * 8}s, {wc} words){flag}: {t}")
    if n % a.clips_per_video == 1 and n > 1:
        print(f"\nTIP: the last Flow video has a single clip. Cutting about {len(lines[-1].split())} words saves a whole generation.")
    if not 50 <= n * 8 <= 72:
        print(f"\nNOTE: {n * 8} s is outside the 50 to 70 s target. Adjust the script length.")
    print(f"\nWrote {a.out}. Copy each narration into story.json and write the shots for it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
