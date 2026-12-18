#!/usr/bin/env python3
"""Check that frames rendered in isolation equal the same frames rendered in sequence.

Pass two image files, or two folders of images with matching names. Any difference means some
state leaks between frames (unseeded randomness, a simulation not warmed up, a cache).

  python3 tools/same_frame.py isolated/ sequence/
  python3 tools/same_frame.py iso_0120.png seq_0120.png
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("a")
    ap.add_argument("b")
    a = ap.parse_args()
    A, B = Path(a.a), Path(a.b)
    pairs = [(A, B)] if A.is_file() else [(p, B / p.name) for p in sorted(A.iterdir()) if p.suffix.lower() in (".png", ".jpg", ".jpeg")]
    bad = 0
    for p, q in pairs:
        if not q.exists():
            print(f"MISSING {q}")
            bad += 1
            continue
        x, y = load(p), load(q)
        if x.shape != y.shape:
            print(f"DIFF {p.name}: size {x.shape} vs {y.shape}")
            bad += 1
            continue
        d = np.abs(x - y)
        if d.max():
            ys, xs = np.nonzero(d.max(axis=2))
            print(f"DIFF {p.name}: {len(xs)} px differ, max {int(d.max())}, box x{xs.min()}-{xs.max()} y{ys.min()}-{ys.max()}")
            bad += 1
        else:
            print(f"same {p.name}")
    print(f"{len(pairs)} compared, {bad} differ")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
