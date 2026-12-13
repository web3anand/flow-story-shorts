#!/usr/bin/env python3
"""Inspect generated clips before assembly: contact sheets to LOOK at, plus measurements.

  review_clips.py clips/ [-o review] [--per-video 4]

Clips are read in name order (clip01.mp4, clip02.mp4 ... or V1C1.mp4 ...).
Writes into the output folder:
  clipNN_sheet.jpg      8 frames across the clip, to check physics and logic by eye
  clipNN_last.jpg       last frame (use as the start frame of the NEXT Flow video)
  review.md             measurements + the physics/logic checklist to fill in

Measurements (all automatic, none replace looking at the sheets):
  resolution / fps / duration / audio track present
  seam jump       how different the last frame of clip N is from the first of N+1.
                  Inside a video (extend) it should be small. Across a new-video seam a
                  big jump is expected, so those are labelled and not flagged.
  frozen frames   stretches where nothing moves (a still image pretending to be video)
  brightness jumps sudden rises in brightness: a lightning flash OR a hard cut. Match each to the shot list; a jump with no shot boundary or lightning shot there is unplanned
  luma flicker    frame-to-frame brightness noise that is not a flash
"""
import argparse
import glob
import os
import sys

import cv2
import numpy as np

EXT = (".mp4", ".mov", ".webm", ".mkv")


def read_frames(path, n_sheet=8, step_s=0.125):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    step = max(1, int(round(fps * step_s)))
    luma, small, sheet_idx = [], [], set(np.linspace(0, max(total - 1, 0), n_sheet).astype(int).tolist())
    sheet_frames, first, last = {}, None, None
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        if first is None:
            first = fr
        last = fr
        if i % step == 0:
            g = cv2.cvtColor(cv2.resize(fr, (90, 160)), cv2.COLOR_BGR2GRAY)
            small.append(g.astype(np.float32))
            luma.append(float(g.mean()))
        if i in sheet_idx:
            sheet_frames[i] = fr
        i += 1
    cap.release()
    return {"fps": fps, "frames": i, "w": w, "h": h, "dur": i / fps if fps else 0, "luma": luma, "small": small,
            "step_s": step / fps, "sheet": [sheet_frames[k] for k in sorted(sheet_frames)], "first": first, "last": last}


def has_audio(path):
    import subprocess
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    return "audio" in r.stdout


def make_sheet(frames, out, cols=4, tile_h=480):
    if not frames:
        return
    tiles = []
    for k, f in enumerate(frames):
        h, w = f.shape[:2]
        t = cv2.resize(f, (int(w * tile_h / h), tile_h))
        cv2.putText(t, str(k + 1), (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)
        tiles.append(t)
    rows = []
    for r in range(0, len(tiles), cols):
        row = tiles[r:r + cols]
        while len(row) < cols:
            row.append(np.zeros_like(tiles[0]))
        rows.append(np.hstack(row))
    cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 82])


def frame_diff(a, b):
    ga = cv2.cvtColor(cv2.resize(a, (90, 160)), cv2.COLOR_BGR2GRAY).astype(np.float32)
    gb = cv2.cvtColor(cv2.resize(b, (90, 160)), cv2.COLOR_BGR2GRAY).astype(np.float32)
    ca = cv2.resize(a, (1, 1)).reshape(3).astype(np.float32)
    cb = cv2.resize(b, (1, 1)).reshape(3).astype(np.float32)
    return float(np.abs(ga - gb).mean()), float(np.abs(ca - cb).max())


def analyse(d):
    luma = np.array(d["luma"])
    small = d["small"]
    diffs = np.array([np.abs(small[i + 1] - small[i]).mean() for i in range(len(small) - 1)]) if len(small) > 1 else np.array([])
    frozen, run = [], 0
    for i, v in enumerate(diffs):
        if v < 0.35:
            run += 1
        else:
            if run * d["step_s"] >= 0.75:
                frozen.append(((i - run + 1) * d["step_s"], (i + 1) * d["step_s"]))
            run = 0
    if run * d["step_s"] >= 0.75:
        frozen.append(((len(diffs) - run + 1) * d["step_s"], len(diffs) * d["step_s"]))
    flashes = []
    for i in range(1, len(luma)):
        base = min(luma[max(0, i - 3):i])
        if luma[i] - base >= 22 and luma[i] >= 1.4 * base:
            t = round(i * d["step_s"], 2)
            if not flashes or t - flashes[-1] > 0.5:
                flashes.append(t)
    d_luma = np.abs(np.diff(luma)) if len(luma) > 1 else np.array([0.0])
    flicker = float(np.median(d_luma))
    return frozen, flashes, flicker


CHECKLIST = """\
## Physics and logic review (fill in after looking at every sheet)

For each clip, tick what holds. Write the fix prompt for anything that fails.

| Check | What to look for |
|---|---|
| Invented elements | Anything the prompt did not name: extra hands or people, lightning bolts, film borders, flares, particles, glows, overlays, a different set (round window instead of tall ones) |
| Gravity and weight | Things fall down, heavy things move slowly, liquids pour and pool, nothing hovers unless planned |
| Light direction | Shadows fall away from the key light in EVERY shot. Same side in a cut-together sequence |
| Light source logic | Every bright thing has a source on screen or implied. A lantern lights its surroundings, not the far wall |
| Lightning and thunder | Flash first, thunder 1 to 3 s later (near strike under 1 s). Flash lights wet surfaces and throws hard shadows |
| Weather and surfaces | Rain means wet ground, wet clothes, streaked glass. After it stops, things stay wet and drip |
| Fire and smoke | Hot smoke rises, flames flicker and lean with air movement, fire casts warm moving light |
| Scale and distance | A boat on a huge sea looks small. A person does not shrink or grow between shots |
| Anatomy | Five fingers, two hands, two arms, one head. Hands holding the same prop in the same hand |
| Props and costume | Same coat, same missing button, same bandage. Prop held in shot 2 is still in hand in shot 3 |
| Screen direction | Characters and vehicles keep the same left/right direction across cuts unless they turn |
| Continuity at the seam | First frame of this clip matches the last frame of the previous one (same pose, place, light) |
| Cause and effect | The effect never appears before its cause (door opens after the knock, not before) |
| Story logic | Matches the narration at that second. Nobody knows something they could not have seen |
| Identity | Each person keeps the same face, sex, age, hair and clothes; no two people share a face; nobody is swapped at the first or last frame of a clip |
| Prop integrity | Every prop keeps its parts and count (wheels, buttons, handles, how many of each) in every frame |
| Lips and speakers | A speaker's mouth moves during their line and stays closed otherwise; nobody else's mouth moves |
| Sound logic | Sounds match what is on screen and arrive in the right order. No music, no speech from the generator |
| Text and symbols | No readable text, signs or numbers anywhere (they garble) |

Verdict per clip: KEEP / REGENERATE (say why in one line) / TRIM (which seconds)
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips")
    ap.add_argument("-o", "--out", default="review")
    ap.add_argument("--per-video", type=int, default=4, help="clips per Flow video (default 4)")
    ap.add_argument("--keyframes", help="folder with K00.png, K01.png ... (keyframe mode): compare each clip's first and last frame")
    a = ap.parse_args()

    files = sorted(f for f in glob.glob(os.path.join(a.clips, "*")) if f.lower().endswith(EXT))
    if not files:
        print("no clips found in", a.clips)
        return 1
    os.makedirs(a.out, exist_ok=True)

    lines = ["# Clip review", "", "| # | file | res | fps | sec | audio | frozen | brightness jumps (s) | flicker |", "|---|---|---|---|---|---|---|---|---|"]
    problems, firsts, lasts = [], [], []
    for n, f in enumerate(files, 1):
        d = read_frames(f)
        frozen, flashes, flicker = analyse(d)
        firsts.append(d["first"])
        lasts.append(d["last"])
        make_sheet(d["sheet"], os.path.join(a.out, f"clip{n:02d}_sheet.jpg"))
        if d["last"] is not None:
            cv2.imwrite(os.path.join(a.out, f"clip{n:02d}_last.jpg"), d["last"], [cv2.IMWRITE_JPEG_QUALITY, 92])
        aud = has_audio(f)
        lines.append(f"| {n} | {os.path.basename(f)} | {d['w']}x{d['h']} | {d['fps']:.0f} | {d['dur']:.1f} | {'yes' if aud else 'no'} | "
                     f"{', '.join(f'{x:.1f}-{y:.1f}' for x, y in frozen) or '-'} | {', '.join(map(str, flashes)) or '-'} | {flicker:.1f} |")
        if d["h"] <= d["w"]:
            problems.append(f"clip {n}: not vertical ({d['w']}x{d['h']})")
        if abs(d["dur"] - 8.0) > 0.6:
            problems.append(f"clip {n}: {d['dur']:.1f}s, expected about 8 s")
        for x, y in frozen:
            problems.append(f"clip {n}: nothing moves from {x:.1f}s to {y:.1f}s (frozen / still image)")
        if flicker > 6.0:
            problems.append(f"clip {n}: brightness flicker {flicker:.1f}, likely visible shimmer")

    if a.keyframes:
        lines += ["", "## Keyframe match", "", "| clip | start vs | picture | colour | end vs | picture | colour | verdict |",
                  "|---|---|---|---|---|---|---|---|"]
        for k in range(len(files)):
            ks = os.path.join(a.keyframes, f"K{k:02d}.png")
            ke = os.path.join(a.keyframes, f"K{k + 1:02d}.png")
            if not (os.path.exists(ks) and os.path.exists(ke)):
                lines.append(f"| {k + 1} | K{k:02d} | - | - | K{k + 1:02d} | - | - | keyframe image missing |")
                continue
            sj, sc = frame_diff(firsts[k], cv2.imread(ks))
            ej, ec = frame_diff(lasts[k], cv2.imread(ke))
            bad = [w for w, j, c in (("start", sj, sc), ("end", ej, ec)) if j > 30 or c > 50]
            verdict = ("does not land on its " + " and ".join(bad) + " frame") if bad else "matches"
            if bad:
                problems.append(f"clip {k + 1}: {verdict} (Frames to Video drifted; regenerate or check the keyframe)")
            lines.append(f"| {k + 1} | K{k:02d} | {sj:.0f} | {sc:.0f} | K{k + 1:02d} | {ej:.0f} | {ec:.0f} | {verdict} |")
    lines += ["", "## Seams", "", "| from | to | type | picture jump | colour jump | verdict |", "|---|---|---|---|---|---|"]
    for i in range(len(files) - 1):
        is_new = (i + 1) % a.per_video == 0
        j, c = frame_diff(lasts[i], firsts[i + 1])
        kind = "NEW VIDEO (cut expected)" if is_new else "extend (should be smooth)"
        verdict = "-"
        if not is_new and (j > 38 or c > 60):
            verdict = "JUMP: extension did not continue the last frame"
            problems.append(f"seam {i + 1}->{i + 2}: picture jump {j:.0f}, colour jump {c:.0f} inside one Flow video")
        lines.append(f"| {i + 1} | {i + 2} | {kind} | {j:.0f} | {c:.0f} | {verdict} |")

    lines += ["", "## Automatic findings", ""]
    lines += [f"- {p}" for p in problems] or ["- none"]
    lines += ["", "Brightness jumps are lightning flashes or hard cuts. Each one should sit on a shot boundary or a lightning shot in the prompt. "
              "A jump with neither means the generator added its own flash (common when the light plan mentions lightning).", "",
              "Start frames for new Flow videos: use `clipNN_last.jpg` of the last clip of each finished video.", "",
              CHECKLIST]
    open(os.path.join(a.out, "review.md"), "w").write("\n".join(lines))
    print("\n".join(lines[:4 + len(files)]))
    print("\nFindings:")
    print("\n".join(f"- {p}" for p in problems) or "- none")
    print(f"\nWrote {a.out}/review.md and {len(files)} contact sheets. Look at every sheet, then fill in the checklist.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
