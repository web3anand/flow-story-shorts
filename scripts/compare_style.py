#!/usr/bin/env python3
"""Measure a reference video against our clips: look, colour and camera, as numbers.

  compare_style.py reference.mp4 clip1.mp4 [clip2.mp4 ...] [--every 0.25]

Look
  saturation      mean HSV saturation (0-255). Higher = bolder colour
  brightness      mean value (0-255)
  dark %          share of pixels below value 50 (low-key vs high-key)
  flat %          share of pixels in flat colour areas (local std < 4). High = flat fills, no gradients
  soft %          share of pixels in gentle gradients (local std 4-12). High = airbrushed / soft shading
  ink %           share of near-black thin pixels next to edges (outline density)
  line px         typical ink line thickness in pixels at 720 wide
  grain           fine texture inside colour areas (paper grain, brush, hatching). Low = clean vector look
  hatch %         share of short dark strokes inside shapes (cross-hatching, scratchy detail)
Camera
  avg shot        mean shot length (s), from hard cuts
  pan p90         90th percentile camera slide, px per frame at 144 wide
  zoom p90        90th percentile zoom, % per frame
  bursts / 8s     frames with fast pan (>3 px) or zoom (>1.5 %) per 8 s
  still %         frames with almost no camera motion
"""
import argparse
import sys

import cv2
import numpy as np


def look_metrics(frame):
    f = cv2.resize(frame, (360, 640))
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)
    mu = cv2.blur(g, (5, 5))
    sd = np.sqrt(np.maximum(cv2.blur(g * g, (5, 5)) - mu * mu, 0))
    edges = cv2.Canny(f, 60, 160)
    dark_thin = (hsv[..., 2] < 45)
    near_edge = cv2.dilate(edges, np.ones((3, 3), np.uint8)) > 0
    ink = dark_thin & near_edge
    # line thickness: distance transform on dark pixels that touch an edge
    dist = cv2.distanceTransform(dark_thin.astype(np.uint8), cv2.DIST_L2, 3)
    t = dist[ink]
    lap = np.abs(cv2.Laplacian(g, cv2.CV_32F, ksize=3))
    calm = sd < 12
    small = cv2.Canny(cv2.GaussianBlur(f, (3, 3), 0), 40, 120) > 0
    big = cv2.dilate((cv2.Canny(cv2.GaussianBlur(f, (9, 9), 0), 40, 120) > 0).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    return {
        "grain": float(lap[calm].mean()) if calm.any() else 0.0,
        "hatch %": float((small & ~big).mean() * 100),
        "saturation": float(hsv[..., 1].mean()),
        "brightness": float(hsv[..., 2].mean()),
        "dark %": float((hsv[..., 2] < 50).mean() * 100),
        "flat %": float((sd < 4).mean() * 100),
        "soft %": float(((sd >= 4) & (sd < 12)).mean() * 100),
        "ink %": float(ink.mean() * 100),
        "line px": float(np.median(t) * 2 * 2) if t.size else 0.0,  # x2 width, x2 for 720 scale
    }


def analyse(path, every):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 24
    step = max(1, int(round(fps * every)))
    prev_g, prev_h, cuts, i = None, None, [0.0], 0
    pans, zooms, looks = [], [], []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(cv2.resize(fr, (144, 256)), cv2.COLOR_BGR2GRAY)
        h = cv2.calcHist([cv2.cvtColor(cv2.resize(fr, (90, 160)), cv2.COLOR_BGR2HSV)], [0, 1], None, [16, 8], [0, 180, 0, 256])
        cv2.normalize(h, h)
        if prev_g is not None:
            cut = cv2.compareHist(prev_h, h, cv2.HISTCMP_CORREL) < 0.6 or np.abs(g.astype(int) - prev_g.astype(int)).mean() > 30
            if cut and i / fps - cuts[-1] > 0.25:
                cuts.append(i / fps)
            elif not cut:
                p0 = cv2.goodFeaturesToTrack(prev_g, 150, 0.01, 6)
                if p0 is not None:
                    p1, st, _ = cv2.calcOpticalFlowPyrLK(prev_g, g, p0, None)
                    a, b = p0[st == 1], p1[st == 1]
                    if len(a) > 10:
                        M, _ = cv2.estimateAffinePartial2D(a, b)
                        if M is not None:
                            pans.append(float(np.hypot(M[0, 2], M[1, 2])))
                            zooms.append(abs(float(np.hypot(M[0, 0], M[1, 0])) - 1) * 100)
        if i % step == 0:
            looks.append(look_metrics(fr))
        prev_g, prev_h, i = g, h, i + 1
    dur = i / fps
    sl = np.diff(cuts + [dur])
    p, z = np.array(pans or [0]), np.array(zooms or [0])
    out = {k: float(np.mean([l[k] for l in looks])) for k in looks[0]}
    out.update({
        "duration s": dur,
        "avg shot": float(sl.mean()),
        "pan p90": float(np.percentile(p, 90)),
        "zoom p90": float(np.percentile(z, 90)),
        "bursts / 8s": float(((p > 3) | (z > 1.5)).sum() / dur * 8),
        "still %": float((p < 0.15).mean() * 100),
    })
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reference")
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--every", type=float, default=0.25, help="seconds between sampled frames for look metrics")
    a = ap.parse_args()
    rows = [("reference", analyse(a.reference, a.every))] + [(c.split("/")[-1], analyse(c, a.every)) for c in a.clips]
    keys = list(rows[0][1])
    names = [r[0][:14] for r in rows]
    print(f"{'metric':<14}" + "".join(f"{n:>16}" for n in names))
    for k in keys:
        print(f"{k:<14}" + "".join(f"{r[1][k]:>16.2f}" for r in rows))
    ref = rows[0][1]
    print("\nGap to reference (clip / reference):")
    for name, r in rows[1:]:
        print(f"  {name}: " + ", ".join(f"{k} x{r[k] / ref[k]:.2f}" for k in ("grain", "hatch %", "saturation", "brightness", "flat %", "soft %", "ink %", "pan p90", "zoom p90", "bursts / 8s") if ref[k]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
