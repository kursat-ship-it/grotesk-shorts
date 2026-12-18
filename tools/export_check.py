#!/usr/bin/env python3
"""Verify a delivered MP4: frame count, first frame, holds, audio/picture length, loudness, peaks, silences.

  python3 tools/export_check.py final.mp4 --frames 1950 --fps 30 --lufs -14
  python3 tools/export_check.py final.mp4 --audio-only out_audio.wav   # also write the mix for a blind listen

A format check cannot tell which creative revision is on screen. Look at the frames too.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media import frames, probe  # noqa: E402


def ff(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats"] + args, capture_output=True, text=True).stderr


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--frames", type=int, help="expected frame count")
    ap.add_argument("--fps", type=float, help="expected frame rate")
    ap.add_argument("--lufs", type=float, help="expected integrated loudness")
    ap.add_argument("--lufs-tol", type=float, default=1.0)
    ap.add_argument("--hold", type=int, default=24, help="report identical runs at least this long (frames)")
    ap.add_argument("--audio-only", help="write the decoded mix to this WAV for a picture-free listen")
    a = ap.parse_args()
    problems = []
    info = probe(a.video)
    print(f"video {info['width']}x{info['height']} {info['fps']:.3f} fps, {info['frames']} frames, {info['duration']:.3f} s")
    if a.fps and abs(info["fps"] - a.fps) > 1e-3:
        problems.append(f"fps {info['fps']} != {a.fps}")
    if a.frames and info["frames"] != a.frames:
        problems.append(f"frame count {info['frames']} != {a.frames}")
    # picture: first frame, identical runs (boil should keep holds alive)
    prev, run, first = None, 0, None
    for i, f in frames(a.video, scale_width=270):
        g = f.astype(np.int16)
        if first is None:
            first = float(g.mean())
        if prev is not None and np.abs(g - prev).mean() < 0.05:
            run += 1
        else:
            if run + 1 >= a.hold:
                problems.append(f"identical frames f{i - run - 1}..f{i - 1} ({run + 1}): a hold without boil?")
            run = 0
        prev = g
    if run + 1 >= a.hold:
        problems.append(f"identical frames at end ({run + 1})")
    print(f"first frame mean luma {first:.1f}")
    if first is not None and first < 4:
        problems.append("first frame is black")
    # audio
    astream = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                              "stream=duration,sample_rate,channels", "-of", "csv=p=0", a.video],
                             capture_output=True, text=True).stdout.strip()
    if not astream:
        problems.append("no audio stream")
    else:
        sr, ch, adur = astream.split(",")[:3]
        print(f"audio {sr} Hz, {ch} ch, {float(adur):.3f} s")
        if abs(float(adur) - info["duration"]) > 0.1:
            problems.append(f"audio length {float(adur):.3f} s vs video {info['duration']:.3f} s")
        e = ff(["-i", a.video, "-af", "ebur128=peak=true", "-f", "null", "-"])
        m_i = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
        m_p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)
        if m_i:
            lufs = float(m_i[-1])
            print(f"integrated loudness {lufs:.1f} LUFS")
            if a.lufs is not None and abs(lufs - a.lufs) > a.lufs_tol:
                problems.append(f"loudness {lufs:.1f} LUFS, target {a.lufs}")
        if m_p:
            peak = float(m_p[-1])
            print(f"true peak {peak:.1f} dBFS")
            if peak > -1.0:
                problems.append(f"true peak {peak:.1f} dBFS (risk of clipping)")
        s = ff(["-i", a.video, "-af", "silencedetect=n=-55dB:d=0.25", "-f", "null", "-"])
        starts = re.findall(r"silence_start: (-?[\d.]+)", s)
        ends = re.findall(r"silence_end: (-?[\d.]+) \| silence_duration: ([\d.]+)", s)
        for st, (en, du) in zip(starts, ends):
            print(f"silence {float(st):.3f}-{float(en):.3f} s ({float(du):.3f} s): intended dead air?")
        if a.audio_only:
            ff(["-y", "-i", a.video, "-vn", "-c:a", "pcm_s16le", a.audio_only])
            print(f"mix written to {a.audio_only}: listen without the picture")
    for p in problems:
        print("PROBLEM", p)
    print("OK" if not problems else f"{len(problems)} problem(s)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
