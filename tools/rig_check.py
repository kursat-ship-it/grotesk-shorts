#!/usr/bin/env python3
"""Check 2D rig chains for segment-length drift and sudden joint reversals.

Adapted from cpp-3d-styles scripts/check_bones.cpp. A failed pinch once moved finger ends by
interpolation and one thumb link grew from 24.67 to 41.86 mm. Stable lengths alone say nothing
about pressure, grip or acting: this only catches construction errors.

Input CSV (the renderer writes it with --dump-rig, joints after constraints, before boil jitter):

  shot,frame,chain,joint,x,y
  s03,120,arm_l,0,412.0,880.5
  s03,120,arm_l,1,455.2,1010.1
  ...

joint is the 0-based index along the chain (shoulder=0, elbow=1, wrist=2 ...).
Deliberate squash and stretch: list those chains with --stretch and judge them by eye.

  python3 tools/rig_check.py rig.csv --tol 1 --stretch tail,cheek_l
"""
import argparse
import csv
import math
import sys
from collections import defaultdict


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--tol", type=float, default=1.0, help="allowed length drift in percent (default 1)")
    ap.add_argument("--turn", type=float, default=60.0, help="flag a joint angle change above this many degrees in one frame")
    ap.add_argument("--stretch", default="", help="comma list of chains allowed to stretch")
    a = ap.parse_args()
    stretch = {s.strip() for s in a.stretch.split(",") if s.strip()}
    pts = defaultdict(dict)  # (shot, chain) -> frame -> {joint: (x, y)}
    with open(a.csv, newline="") as fh:
        for r in csv.DictReader(fh):
            pts[(r["shot"], r["chain"])].setdefault(int(r["frame"]), {})[int(r["joint"])] = (float(r["x"]), float(r["y"]))
    bad = 0
    for (shot, chain), fr in sorted(pts.items()):
        frames = sorted(fr)
        js = sorted(fr[frames[0]])
        lengths = defaultdict(list)
        angles = defaultdict(list)
        for f in frames:
            p = fr[f]
            if sorted(p) != js:
                print(f"{shot}/{chain} f{f}: joint set changed {sorted(p)} vs {js}")
                bad += 1
                continue
            for k in range(len(js) - 1):
                (x0, y0), (x1, y1) = p[js[k]], p[js[k + 1]]
                lengths[k].append((f, math.hypot(x1 - x0, y1 - y0)))
            for k in range(1, len(js) - 1):
                (x0, y0), (x1, y1), (x2, y2) = p[js[k - 1]], p[js[k]], p[js[k + 1]]
                ang = math.degrees(math.atan2(y2 - y1, x2 - x1) - math.atan2(y1 - y0, x1 - x0))
                angles[k].append((f, (ang + 180) % 360 - 180))
        worst = 0.0
        for k, seq in lengths.items():
            ref = sorted(v for _, v in seq)[len(seq) // 2]
            for f, v in seq:
                d = abs(v - ref) / ref * 100 if ref else 0
                if d > worst:
                    worst = d
                if d > a.tol and chain not in stretch:
                    print(f"DRIFT {shot}/{chain} segment {k} f{f}: {v:.2f} px vs median {ref:.2f} ({d:.2f}%)")
                    bad += 1
        for k, seq in angles.items():
            for (f0, a0), (f1, a1) in zip(seq, seq[1:]):
                d = abs((a1 - a0 + 180) % 360 - 180)
                if f1 == f0 + 1 and d > a.turn:
                    print(f"SNAP {shot}/{chain} joint {k} f{f0}->f{f1}: {d:.1f} deg in one frame")
                    bad += 1
        tag = " (stretch allowed)" if chain in stretch else ""
        print(f"{shot}/{chain}: {len(frames)} frames, worst length drift {worst:.2f}%{tag}")
    print("Lengths can be perfect while the grip still looks wrong. Watch the contact at speed.")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
