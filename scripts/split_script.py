#!/usr/bin/env python3
"""Split a script into Flow clips: every 8 s clip gets the voice lines spoken during it.

  split_script.py script.txt [-o clips.json] [--wps 2.7] [--clips-per-video 4]

Script format: plain text is the narrator. A line that starts with a character name in
capitals and a colon is dialogue, spoken by that character:

    Then the lamp died. In the dark, he heard knocking from the stairs below.
    KEEPER: Who's there?

Lines are packed into 8 s clips by estimated speaking time (words / --wps, plus a short gap
between lines), never more than about 7.6 s per clip. Narration is cut at sentence or clause
ends; a dialogue line is never split. Clips are grouped into Flow videos of four
(0-8, 8-16, 16-24, 24-32 s; then a new video).
"""
import argparse
import json
import re
import sys

SPEAKER = re.compile(r"^\s*([A-Z][A-Z0-9_ ]{1,30}):\s*(.+)$")
GAP, LEAD = 0.3, 0.15


def speak_time(text, wps):
    """Estimated speaking time: words at --wps plus the pauses that punctuation adds."""
    words = text.split()
    if not words:
        return 0.0
    stops = len(re.findall(r"[.!?…:][\"')\]]*(?=\s|$)", text.strip())) - (1 if re.search(r"[.!?…:][\"')\]]*$", text.strip()) else 0)
    commas = len(re.findall(r"[,;—–](?=\s)", text))
    return len(words) / wps + 0.3 * max(stops, 0) + 0.15 * commas


def units(text):
    """Speakable units in order: (speaker, text). Narration is split into sentences."""
    out = []
    for raw in text.splitlines():
        raw = raw.strip()
        if not raw:
            continue
        m = SPEAKER.match(raw)
        if m:
            out.append((m.group(1).strip().replace(" ", "_"), " ".join(m.group(2).split())))
            continue
        for sent in re.findall(r"[^.!?…]+[.!?…]+[\"')\]]*|[^.!?…]+$", raw):
            sent = " ".join(sent.split())
            if sent:
                out.append(("NARRATOR", sent))
    return out


def secs(text, wps):
    return speak_time(text, wps)


def split_long(text, wps, room):
    """Split one narration sentence that is too long for a clip at clause ends (or words)."""
    words = text.split()
    parts, cur = [], []
    for w in words:
        cur.append(w)
        if secs(" ".join(cur), wps) >= room * 0.85 and re.search(r"[,;:—–]$", w):
            parts.append(" ".join(cur))
            cur = []
        elif secs(" ".join(cur), wps) >= room:
            parts.append(" ".join(cur[:-1]))
            cur = [w]
    if cur:
        parts.append(" ".join(cur))
    return parts


def pack(units_, wps, clip_len):
    room = clip_len - LEAD - 0.25
    flat = []
    for spk, t in units_:
        if spk == "NARRATOR" and secs(t, wps) > room:
            flat += [(spk, p) for p in split_long(t, wps, room)]
        else:
            flat.append((spk, t))
    def length(lines):
        return LEAD + sum(secs(l["text"], wps) for l in lines) + GAP * max(len(lines) - 1, 0)

    limit = clip_len - 0.25
    clips, cur = [], []
    for spk, t in flat:
        if spk != "NARRATOR" and secs(t, wps) > room:
            sys.exit(f"dialogue line too long for one {clip_len:g} s clip: {spk}: {t}")
        if cur and cur[-1]["speaker"] == spk == "NARRATOR":
            trial = cur[:-1] + [{"speaker": spk, "text": cur[-1]["text"] + " " + t}]
        else:
            trial = cur + [{"speaker": spk, "text": t}]
        if cur and length(trial) > limit:
            clips.append(cur)
            cur = [{"speaker": spk, "text": t}]
        else:
            cur = trial
    if cur:
        clips.append(cur)
    return clips


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script")
    ap.add_argument("-o", "--out", default="clips.json")
    ap.add_argument("--wps", type=float, default=3.0, help="speaking pace in words per second, before punctuation pauses")
    ap.add_argument("--clip-len", type=float, default=8.0)
    ap.add_argument("--clips-per-video", type=int, default=4)
    a = ap.parse_args()

    clips = pack(units(open(a.script).read()), a.wps, a.clip_len)
    n = len(clips)
    videos = [clips[k:k + a.clips_per_video] for k in range(0, n, a.clips_per_video)]
    json.dump({"videos": [{"clips": [{"lines": c} for c in v]} for v in videos]}, open(a.out, "w"), indent=2)

    speakers = sorted({l["speaker"] for c in clips for l in c})
    words = sum(len(l["text"].split()) for c in clips for l in c)
    print(f"{words} words, voices: {', '.join(speakers)} -> {n} clips ({n * a.clip_len:g} s) in {len(videos)} Flow video(s)\n")
    for vi, v in enumerate(videos, 1):
        print(f"VIDEO {vi}")
        for ci, c in enumerate(v, 1):
            k = (vi - 1) * a.clips_per_video + ci
            est = LEAD + sum(secs(l["text"], a.wps) for l in c) + GAP * (len(c) - 1)
            print(f"  clip {k} ({(k - 1) * a.clip_len:g}-{k * a.clip_len:g} s, about {est:.1f} s of speech)")
            for l in c:
                print(f"      {l['speaker']}: {l['text']}")
    if n % a.clips_per_video == 1 and n > 1:
        print("\nTIP: the last Flow video has a single clip. Trimming that clip's words saves a whole generation.")
    if not 48 <= n * a.clip_len <= 72:
        print(f"\nNOTE: {n * a.clip_len:g} s is outside the 50 to 70 s target. Adjust the script length.")
    print(f"\nWrote {a.out}. Copy each clip's lines into story.json and write the shots for them.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
