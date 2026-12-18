#!/usr/bin/env python3
"""Measure frame-to-frame motion and flag jumps, freezes and duplicated frames.

Render the take with the boil switched off (--no-boil) before measuring, otherwise the
intended line boil reads as motion everywhere.

For each pair of frames it reports the global shift of a region (phase correlation, in px)
and the mean absolute change. A jump is a shift that departs sharply from its neighbours.

  python3 tools/motion_check.py take_noboil.mp4 --region 0,0,1080,700 --csv motion.csv
  python3 tools/motion_check.py take_noboil.mp4 --start 300 --end 420

--region x,y,w,h limits the measurement to a background area (for camera moves) or to a
subject (for a moving character). Coordinates are in source pixels.
"""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media import frames, probe  # noqa: E402


def shift(a, b):
    """Translation of b relative to a by phase correlation, with sub-pixel peak refinement."""
    a = a - a.mean()
    b = b - b.mean()
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    fa, fb = np.fft.fft2(a * win), np.fft.fft2(b * win)
    r = fb * np.conj(fa)
    r /= np.abs(r) + 1e-9
    c = np.fft.ifft2(r).real
    py, px = np.unravel_index(np.argmax(c), c.shape)

    def refine(m, p, n):
        l, rr = m[(p - 1) % n], m[(p + 1) % n]
        den = l - 2 * m[p] + rr
        return p + (0.5 * (l - rr) / den if den != 0 else 0.0)

    fy = refine(c[:, px], py, c.shape[0])
    fx = refine(c[py, :], px, c.shape[1])
    if fy > c.shape[0] / 2:
        fy -= c.shape[0]
    if fx > c.shape[1] / 2:
        fx -= c.shape[1]
    return fx, fy, float(c.max())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--region", help="x,y,w,h in source pixels")
    ap.add_argument("--start", type=int)
    ap.add_argument("--end", type=int)
    ap.add_argument("--width", type=int, default=540, help="analysis width (px); shifts are reported in source px")
    ap.add_argument("--jump", type=float, default=2.5, help="flag when speed differs from the local median by this factor")
    ap.add_argument("--min-px", type=float, default=3.0, help="ignore jumps smaller than this (source px)")
    ap.add_argument("--freeze", type=float, default=0.05, help="mean abs change below this = identical frame")
    ap.add_argument("--csv")
    a = ap.parse_args()
    info = probe(a.video)
    k = info["width"] / a.width
    reg = None
    if a.region:
        x, y, w, h = (int(v) for v in a.region.split(","))
        reg = tuple(int(round(v / k)) for v in (x, y, w, h))
    rows, prev = [], None
    for i, f in frames(a.video, scale_width=a.width, start=a.start, end=a.end):
        g = f.astype(np.float32)
        if reg:
            x, y, w, h = reg
            g = g[y:y + h, x:x + w]
        if prev is not None:
            dx, dy, conf = shift(prev, g)
            mad = float(np.abs(g - prev).mean())
            rows.append({"frame": i, "time": i / info["fps"], "dx": dx * k, "dy": dy * k,
                         "speed": float(np.hypot(dx, dy) * k), "mad": mad, "conf": conf})
        prev = g
    if not rows:
        sys.exit("not enough frames")
    sp = np.array([r["speed"] for r in rows])
    flags = []
    for n, r in enumerate(rows):
        lo, hi = max(0, n - 4), min(len(rows), n + 5)
        neigh = np.delete(sp[lo:hi], n - lo)
        med = float(np.median(neigh)) if len(neigh) else 0.0
        r["local_median"] = med
        note = ""
        if r["mad"] < a.freeze:
            note = "identical"
        elif abs(r["speed"] - med) > a.min_px and (r["speed"] > a.jump * max(med, 0.5) or med > a.jump * max(r["speed"], 0.5)):
            note = "jump"
        r["flag"] = note
        if note:
            flags.append(r)
    if a.csv:
        with open(a.csv, "w", newline="") as fh:
            wr = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            wr.writeheader()
            wr.writerows(rows)
    print(f"pairs {len(rows)}  speed px/frame: median {np.median(sp):.2f}  p90 {np.percentile(sp, 90):.2f}  max {sp.max():.2f} (f{rows[int(sp.argmax())]['frame']})")
    runs, cur = [], []
    for r in rows:
        if r["flag"] == "identical":
            cur.append(r["frame"])
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    for run in runs:
        print(f"identical frames f{run[0] - 1}..f{run[-1]} ({len(run) + 1} frames): intended hold?")
    for r in flags:
        if r["flag"] == "jump":
            print(f"JUMP f{r['frame']} {r['time']:.3f}s  speed {r['speed']:.1f} px vs local median {r['local_median']:.1f}  (dx {r['dx']:.1f}, dy {r['dy']:.1f})")
    print("Numbers locate problems. Watch the flagged frames at speed before deciding.")


if __name__ == "__main__":
    main()
