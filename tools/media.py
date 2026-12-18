"""Shared helpers for the quality tools: probe and read video frames through ffmpeg."""
import json
import subprocess

import numpy as np


def probe(path):
    """Return width, height, fps (float), frame count and duration of the first video stream."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
         "-show_entries", "stream=width,height,r_frame_rate,nb_read_packets:format=duration",
         "-of", "json", path], capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    s = d["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return {"width": int(s["width"]), "height": int(s["height"]),
            "fps": float(num) / float(den), "frames": int(s.get("nb_read_packets", 0)),
            "duration": float(d["format"].get("duration", 0))}


def frames(path, gray=True, scale_width=None, start=None, end=None):
    """Yield (index, frame) as uint8 arrays. start/end are frame indices, end exclusive."""
    info = probe(path)
    w, h = info["width"], info["height"]
    vf = []
    if start is not None or end is not None:
        a = start or 0
        b = end if end is not None else 10**9
        vf.append(f"select='between(n\\,{a}\\,{b - 1})'")
    if scale_width:
        h = int(round(h * scale_width / w / 2)) * 2
        w = scale_width
        vf.append(f"scale={w}:{h}:flags=area")
    fmt, ch = ("gray", 1) if gray else ("rgb24", 3)
    cmd = ["ffmpeg", "-v", "error", "-i", path]
    if vf:
        cmd += ["-vf", ",".join(vf), "-vsync", "0"]
    cmd += ["-f", "rawvideo", "-pix_fmt", fmt, "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    size = w * h * ch
    i = start or 0
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        a = np.frombuffer(buf, np.uint8).reshape((h, w) if ch == 1 else (h, w, ch))
        yield i, a
        i += 1
    p.stdout.close()
    p.wait()
