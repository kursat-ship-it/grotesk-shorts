#!/usr/bin/env python3
"""Tile consecutive frames of a range into one labelled sheet, at full cadence by default.

One still per shot cannot show motion. Use a range around the action and step 1.

  python3 tools/contact_sheet.py take.mp4 sheet.png --start 120 --end 156 --cols 6 --width 270
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media import frames, probe  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--start", type=int, default=0, help="first frame (0-based)")
    ap.add_argument("--end", type=int, help="end frame, exclusive (default start+24)")
    ap.add_argument("--step", type=int, default=1, help="1 = every frame (default)")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--width", type=int, default=270, help="tile width in px")
    a = ap.parse_args()
    info = probe(a.video)
    end = a.end if a.end is not None else a.start + 24
    tiles = [(i, Image.fromarray(f)) for i, f in frames(a.video, gray=False, scale_width=a.width,
                                                         start=a.start, end=end)
             if (i - a.start) % a.step == 0]
    if not tiles:
        sys.exit("no frames in range")
    tw, th = tiles[0][1].size
    rows = (len(tiles) + a.cols - 1) // a.cols
    sheet = Image.new("RGB", (tw * a.cols, (th + 16) * rows), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for k, (i, im) in enumerate(tiles):
        x, y = (k % a.cols) * tw, (k // a.cols) * (th + 16)
        sheet.paste(im, (x, y + 16))
        d.text((x + 4, y + 2), f"f{i}  {i / info['fps']:.3f}s", fill=(235, 235, 235))
    sheet.save(a.out)
    print(f"{len(tiles)} frames {a.start}..{end - 1} -> {a.out}")


if __name__ == "__main__":
    main()
