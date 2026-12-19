"""Render the whole film in parallel: N workers write PNG frames for contiguous chunks, then one
audio mix, loudness normalisation to -14 LUFS (true peak -1 dBTP) and a single mux.

    python3 -m kemal.full_render --out versions/vN/kemal_master.mp4 [--scale 1.0] [--workers 4]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from multiprocessing import Process

import numpy as np
from PIL import Image

from kemal import render as R
from kemal import shots as S

FPS = R.FPS


def worker(a, b, tmp, s):
    for gf in range(a, b):
        path = f"{tmp}/{gf:05d}.png"
        if os.path.exists(path):
            continue  # resumable
        img = R.render_frame(gf, s=s)
        Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(path + ".part.png")
        os.replace(path + ".part.png", path)
        if gf % 25 == 0:
            print(f"worker {a}-{b}: frame {gf}", file=sys.stderr, flush=True)


def loudnorm(src, dst, target=-14.0, tp=-1.0):
    """Two-pass EBU R128 normalisation with ffmpeg."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", f"loudnorm=I={target}:TP={tp}:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    txt = r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1]
    m = json.loads(txt)
    af = (f"loudnorm=I={target}:TP={tp}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", af, "-ar", "48000", dst], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--frames-dir", help="reuse/resume a frame folder")
    a = ap.parse_args()
    n = S.total_frames()
    tmp = a.frames_dir or tempfile.mkdtemp(prefix="kemal_full_")
    os.makedirs(tmp, exist_ok=True)
    print(f"{n} frames -> {tmp}", file=sys.stderr)
    cuts = np.linspace(0, n, a.workers + 1).astype(int)
    ps = [Process(target=worker, args=(int(cuts[i]), int(cuts[i + 1]), tmp, a.scale)) for i in range(a.workers)]
    for p in ps:
        p.start()
    for p in ps:
        p.join()
    missing = [gf for gf in range(n) if not os.path.exists(f"{tmp}/{gf:05d}.png")]
    if missing:
        sys.exit(f"missing frames: {missing[:10]} ... rerun with --frames-dir {tmp}")
    raw, norm = f"{tmp}/mix_raw.wav", f"{tmp}/mix.wav"
    R.mix_audio(0, n, raw)
    loudnorm(raw, norm)
    master = a.scale >= 1.0
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.png", "-i", norm,
                    "-c:v", "libx264", "-preset", "medium" if master else "ultrafast", "-crf", "17" if master else "28",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", a.out],
                   check=True)
    print(f"-> {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
