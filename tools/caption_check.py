#!/usr/bin/env python3
"""Check that caption boxes stay clear of faces, hands and focal points, frame by frame.

PROMPT.md: keep captions strictly clear of faces, hands and Gross-Up focal points.

Input is JSON Lines written by the renderer with --dump-boxes, one line per frame, boxes as
[x, y, w, h] in final-frame pixels (after camera, before the finishing pass):

  {"frame": 120, "captions": [[300,1420,480,140]], "protect": {"face": [[380,500,320,380]], "hand": [], "focus": []}}

  python3 tools/caption_check.py boxes.jsonl --margin 24 --safe 0,0,1080,1920
"""
import argparse
import json
import sys


def overlap(a, b, m):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    bx, by, bw, bh = bx - m, by - m, bw + 2 * m, bh + 2 * m
    w = min(ax + aw, bx + bw) - max(ax, bx)
    h = min(ay + ah, by + bh) - max(ay, by)
    return max(0, w) * max(0, h)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("jsonl")
    ap.add_argument("--margin", type=int, default=24, help="extra clearance around protected boxes (px)")
    ap.add_argument("--safe", help="x,y,w,h: captions must stay inside this area")
    a = ap.parse_args()
    safe = [int(v) for v in a.safe.split(",")] if a.safe else None
    hits = []
    n = 0
    with open(a.jsonl) as fh:
        for line in fh:
            if not line.strip():
                continue
            d = json.loads(line)
            n += 1
            for c in d.get("captions", []):
                for kind, boxes in d.get("protect", {}).items():
                    for b in boxes:
                        ov = overlap(c, b, a.margin)
                        if ov:
                            hits.append((d["frame"], f"caption over {kind}", ov))
                if safe:
                    x, y, w, h = c
                    sx, sy, sw, sh = safe
                    if x < sx or y < sy or x + w > sx + sw or y + h > sy + sh:
                        hits.append((d["frame"], "caption outside safe area", 0))
    runs = {}
    for f, what, ov in hits:
        r = runs.setdefault(what, [])
        if r and r[-1][1] == f - 1:
            r[-1][1] = f
        else:
            r.append([f, f])
    for what, r in runs.items():
        for s, e in r:
            print(f"{what}: f{s}..f{e}")
    print(f"{n} frames checked, {len(hits)} conflicts")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
