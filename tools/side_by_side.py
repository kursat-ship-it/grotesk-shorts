#!/usr/bin/env python3
"""Put two takes (or a take and a reference) side by side at the same height and speed, with labels.

Use it for before/after on every revision round and for reference comparisons. Audio comes from
the first input unless --audio 2.

  python3 tools/side_by_side.py v3/take.mp4 v4/take.mp4 cmp_v3_v4.mp4 --labels v3,v4
  python3 tools/side_by_side.py ref.mp4 v4/take.mp4 cmp.mp4 --labels REF,v4 --a-start 12.0 --b-start 3.5 --dur 4
"""
import argparse
import subprocess


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("out")
    ap.add_argument("--labels", default="A,B")
    ap.add_argument("--height", type=int, default=960)
    ap.add_argument("--fps", type=float, default=30)
    ap.add_argument("--a-start", type=float, default=0)
    ap.add_argument("--b-start", type=float, default=0)
    ap.add_argument("--dur", type=float)
    ap.add_argument("--audio", type=int, default=1, choices=(1, 2))
    a = ap.parse_args()
    la, lb = a.labels.split(",")

    def chain(i, label):
        return (f"[{i}:v]fps={a.fps},scale=-2:{a.height},setsar=1,"
                f"drawtext=text='{label}':x=12:y=12:fontsize=28:fontcolor=white:box=1:boxcolor=black@0.6[v{i}]")

    fc = f"{chain(0, la)};{chain(1, lb)};[v0][v1]hstack=inputs=2[v]"
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(a.a_start), "-i", a.a, "-ss", str(a.b_start), "-i", a.b]
    if a.dur:
        cmd += ["-t", str(a.dur)]
    cmd += ["-filter_complex", fc, "-map", "[v]", "-map", f"{a.audio - 1}:a?",
            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", a.out]
    subprocess.run(cmd, check=True)
    print(f"-> {a.out}")


if __name__ == "__main__":
    main()
