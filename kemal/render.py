"""Renderer for 'Diken Kemal'.

  python3 -m kemal.render --contact out.png            one still per shot (design gate)
  python3 -m kemal.render --range S10 S12 --out x.mp4   render shots (draft size by default)
  python3 -m kemal.render --draft --out d.mp4           first 10 s, 540x960, CRF 28 ultrafast
  python3 -m kemal.render --master --out m.mp4          full length, 1080x1920, CRF 17
  debug hooks: --no-boil --no-finish --frame N --dump-boxes f.jsonl --dump-rig f.csv
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

import anim_kit as K
from kemal import grossup as G
from kemal import shots as S

FPS = S.FPS


def shot_at(gf):
    for sid, f0, n, txt, hl, kind in S.edit_table():
        if f0 <= gf < f0 + n:
            return sid, f0, n, kind
    raise IndexError(gf)


def world_to_screen(p, cam, s):
    cx, cy, z, roll = cam
    th = math.radians(roll)
    c, sn = math.cos(th), math.sin(th)
    d = np.array([p[0] - cx, p[1] - cy]) * s
    out = z * np.array([c * d[0] - sn * d[1], sn * d[0] + c * d[1]])
    return out + np.array([S.VW * s / 2, S.VH * s / 2])


def render_frame(gf, s=0.5, boil_on=True, finish=True, captions=True, info=None):
    sid, f0, n, kind = shot_at(gf)
    fi = gf - f0
    t = fi / FPS
    dur = n / FPS
    k = (gf // 2) % 4 if boil_on else 0
    W, H = int(S.VW * s), int(S.VH * s)
    boxes = []
    if kind == "hold":
        # deadpan hold on the impact frame of the previous shot: picture frozen, boil and grain alive
        psid, pf0, pn, _ = shot_at(f0 - 1)
        st = S.Stage(psid, s, k, boil_on)
        cam = S.STAGES[psid](st, (pn - 1) / FPS, pn / FPS)
        rgb = K.camera_view(st.world, W, H, cam[0] * s, cam[1] * s, cam[2], cam[3])
        for kind_, bx, by, bw, bh in st.boxes:
            a = world_to_screen((bx, by), cam, s) / s
            b = world_to_screen((bx + bw, by + bh), cam, s) / s
            boxes.append((kind_, float(min(a[0], b[0])), float(min(a[1], b[1])), float(abs(b[0] - a[0])), float(abs(b[1] - a[1]))))
    elif kind in ("grossup1", "grossup2"):
        which = "g1" if kind == "grossup1" else "g2"
        tq = S.twos(t)
        trem = (tq * 15) % 2
        plate = G.render_plate(which, s, k, tremor=trem, boil_on=boil_on) if which == "g1" else \
            _cached_plate(which, s, k, boil_on)
        u = min(1.0, t / dur)
        z = 1.0 + 0.09 * S.ease(u)
        r = K.rng("trem", which, gf if u < 1 else f0 + n)
        jx, jy = r.uniform(-3, 3, 2) * (1 if u < 1 else 0)
        roll = r.uniform(-0.3, 0.3) * (1 if u < 1 else 0)
        cam = (G.PW / 2 + jx, G.PH / 2 + jy - (120 if which == "g1" else 0), z, roll)
        rgb = K.camera_view(plate, W, H, cam[0] * s, cam[1] * s, z, roll)
        if which == "g1":
            boxes.append(("face", 0, 0, S.VW, S.VH * 0.8))
        else:
            boxes.append(("focus", S.VW * 0.25, S.VH * 0.3, S.VW * 0.55, S.VH * 0.5))
    else:
        st = S.Stage(sid, s, k, boil_on)
        cam = S.STAGES[sid](st, t, dur)
        cx, cy, z, roll = cam
        rgb = K.camera_view(st.world, W, H, cx * s, cy * s, z, roll)
        for kind_, bx, by, bw, bh in st.boxes:
            a = world_to_screen((bx, by), cam, s) / s
            b = world_to_screen((bx + bw, by + bh), cam, s) / s
            boxes.append((kind_, float(min(a[0], b[0])), float(min(a[1], b[1])), float(abs(b[0] - a[0])), float(abs(b[1] - a[1]))))
        if info is not None:
            info["rig"] = st.rig
    if finish:
        rgb = K.analog_finish(rgb, gf, s)
    cap_boxes = []
    if captions:
        rgb, cap_boxes = burn_caption(rgb, gf, s, boxes)
    if info is not None:
        info["boxes"] = boxes
        info["captions"] = cap_boxes
        info["shot"] = sid
    return rgb


_plates = {}


def _cached_plate(which, s, k, boil_on):
    key = (which, s, k, boil_on)
    if key not in _plates:
        _plates[key] = G.render_plate(which, s, k, boil_on=boil_on)
    return _plates[key]


_chunks = None


def burn_caption(rgb, gf, s, protected):
    global _chunks
    if _chunks is None:
        _chunks = S.caption_chunks()
    T = gf / FPS
    for i, (sid, words, t0, t1, hl) in enumerate(_chunks):
        nxt = _chunks[i + 1][2] if i + 1 < len(_chunks) else t1 + 0.4
        sh_end = [f0 + n for s_, f0, n, *_ in S.edit_table() if s_ == sid][0] / FPS
        if t0 <= T < min(nxt, t1 + 0.35, sh_end):
            f_in = gf - int(round(t0 * FPS))
            scale = {0: 1.12, 1: 1.05}.get(f_in, 1.0)
            tilt = K.rng("tilt", i).uniform(-2, 2)
            spr = K.caption_sprite(words, highlight=hl, s=s, seed=i)
            if spr.shape[1] > 0.88 * S.VW * s:
                spr = K.caption_sprite(words, highlight=hl, s=s, seed=i, size=int(104 * 0.88 * S.VW * s / spr.shape[1]))
            h, w = spr.shape[:2]
            for y in (1520, 1660, 1380, 1780, 1240):
                box = (S.VW / 2 - w / s / 2, y - h / s / 2, w / s, h / s)
                if not any(_overlap(box, b[1:]) for b in protected):
                    break
            rgb, pb = K.place_caption(rgb, spr, S.VW / 2 * s, y * s, tilt, scale)
            return rgb, [("caption", pb[0] / s, pb[1] / s, pb[2] / s, pb[3] / s)]
    return rgb, []


def _overlap(a, b):
    return not (a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0] or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1])


# ---------------------------------------------------------------- sound
def sfx_events():
    """(time_s, signal, gain_db) from the same edit clock as the picture."""
    ev = []
    st = {sid: f0 / FPS for sid, f0, *_ in S.edit_table()}
    ev.append((st["S01"] + 0.2, K.sfx_creak(1, 0.9), -14))
    ev.append((st["S02"] + 4 / FPS, K.sfx_pop(2), -3))
    for i in range(4):
        ev.append((st["S10"] + i * 0.25, K.sfx_step(100 + i), -14))
    for i in range(2):
        ev.append((st["S10"] + 1.25 + 0.45 * i, K.sfx_sniff(10 + i), -10))
    ev.append((st["S11"] + 0.3, K.sfx_creak(11, 0.8), -12))
    ev.append((st["S11"] + 1.25, _hiss(11, 0.6), -16))
    for i in range(3):
        ev.append((st["S12"] + i * 0.5 + 0.12, K.sfx_pop(120 + i), -4))
    ev.append((st["S09"] + 0.05, _horn(9, 1.6), -10))
    beep_end = st["S25"] + S.S25_CONTACT
    ev.append((st["S25"] + 0.5, _beep(25, beep_end - st["S25"] - 0.5), -14))
    ev.append((st["S25"] + 0.3, _van_engine(25, beep_end - st["S25"] - 0.3), -12))   # diesel idle + reverse whine, grows
    ev.append((beep_end + 0.45, _pit(27), -8))            # alone in the dead air; no impact sound
    return ev


def silences():
    st = {sid: f0 / FPS for sid, f0, *_ in S.edit_table()}
    c = st["S25"] + S.S25_CONTACT
    return [(c, st["S28"])]   # the beeper dies on contact: 0.45 s of nothing, the 'pit', then the cut


def _pit(seed):
    """The 'pıt': small, wet and dull, nothing like a drip (no falling chirp). A soft squelch with a
    rising pitch flick and a wet click on top, 60 ms, no tail."""
    from scipy import signal
    n = int(0.06 * K.SR)
    t = np.arange(n) / K.SR
    body = np.sin(2 * np.pi * (260 + 900 * t) * t) * np.exp(-t / 0.016)
    nz = K.rng(seed, "pit").standard_normal(n)
    b, a = signal.butter(2, [700 / (K.SR / 2), 2600 / (K.SR / 2)], "band")
    wet = signal.lfilter(b, a, nz) * np.exp(-t / 0.006) * 1.6
    return body + wet


def _van_engine(seed, dur):
    """Diesel idle (lumpy 38 Hz firing + harmonics), gearbox reverse whine, tyre grit on concrete.
    Grows as the van comes closer; cut dead at contact by the silence."""
    from scipy import signal
    n = int(dur * K.SR)
    t = np.arange(n) / K.SR
    r = K.rng(seed, "eng")
    fire = sum(np.sin(2 * np.pi * 38 * h * t + h) / h for h in (1, 2, 3, 4)) * (1 + 0.35 * np.sign(np.sin(2 * np.pi * 9.5 * t)))
    whine = np.sin(2 * np.pi * (520 + 40 * t / max(dur, 1e-3)) * t) * 0.12
    grit = signal.lfilter(*signal.butter(2, [150 / (K.SR / 2), 900 / (K.SR / 2)], "band"), r.standard_normal(n)) * 0.5
    grow = 0.25 + 0.75 * (t / max(dur, 1e-3)) ** 1.5
    return (fire * 0.35 + whine + grit) * grow * K._env(n, 0.3, 0.02)


def _sting(seed, dur):
    """Detuned, dissonant accordion-like sting for the Gross-Up."""
    n = int(dur * K.SR)
    t = np.arange(n) / K.SR
    x = sum(np.sign(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 5.5 * t))) * 0.25 for f in (233, 247, 311, 349.5))
    from scipy import signal
    b, a = signal.butter(2, 2200 / (K.SR / 2))
    return signal.lfilter(b, a, x) * K._env(n, 0.03, 0.6)


def _hiss(seed, dur):
    r = K.rng(seed, "hiss")
    n = int(dur * K.SR)
    x = r.standard_normal(n)
    from scipy import signal
    b, a = signal.butter(2, [2500 / (K.SR / 2), 9000 / (K.SR / 2)], "band")
    return signal.lfilter(b, a, x) * K._env(n, 0.05, 0.2)


def _horn(seed, dur):
    n = int(dur * K.SR)
    t = np.arange(n) / K.SR
    gate = ((t * 6) % 1 < 0.5).astype(float)
    x = np.sign(np.sin(2 * np.pi * 392 * t)) * 0.5 + np.sign(np.sin(2 * np.pi * 466 * t)) * 0.5
    from scipy import ndimage
    gate = ndimage.gaussian_filter1d(gate, 60)
    return x * gate * 0.5


def _beep(seed, dur):
    n = int(dur * K.SR)
    t = np.arange(n) / K.SR
    gate = ((t * 2.5) % 1 < 0.45).astype(float)
    return np.sin(2 * np.pi * 1180 * t) * gate * 0.6


def mix_audio(f_start, f_end, path):
    t0, t1 = f_start / FPS, f_end / FPS
    total = S.total_frames() / FPS
    st = {sid: f0 / FPS for sid, f0, *_ in S.edit_table()}
    bed = K.bed_parking(total + 1, seed=1, no_drips=[(st["S25"], st["S29"])])
    ev = [(a - t0, sig, g) for a, sig, g in sfx_events() if a + len(sig) / K.SR > t0 and a < t1]
    full = K.mix_events(total, [(a + t0, s_, g) for a, s_, g in ev], bed=bed, bed_db=-26, silences=silences())
    i0 = int(round(f_start * K.SR / FPS))
    i1 = int(round(f_end * K.SR / FPS))
    K.write_wav(path, full[i0:i1])


# ---------------------------------------------------------------- outputs
def contact_sheet(path, s=0.25, cols=6):
    tiles = []
    for sid, f0, n, txt, hl, kind in S.edit_table():
        key = f0 + int(n * (0.85 if kind == "freeze" else 0.55))
        img = render_frame(key, s=s)
        tiles.append((sid, key, txt, img))
    tw, th = tiles[0][3].shape[1], tiles[0][3].shape[0]
    pad, lab = 10, 54
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + lab + pad) + pad), (30, 22, 18))
    d = ImageDraw.Draw(sheet)
    f = K._font(15)
    for i, (sid, key, txt, img) in enumerate(tiles):
        x = pad + (i % cols) * (tw + pad)
        y = pad + (i // cols) * (th + lab + pad)
        sheet.paste(Image.fromarray((img * 255).astype(np.uint8)), (x, y))
        d.text((x, y + th + 4), f"{sid}  f{key}  {key / FPS:.1f}s", font=f, fill=(242, 232, 207))
        d.text((x, y + th + 24), (txt or "(sfx)")[:30], font=K._font(13), fill=(200, 190, 170))
    sheet.save(path)


def render_range(f_start, f_end, out, s, boil_on=True, finish=True, crf=28, preset="ultrafast", boxes_path=None,
                 rig_path=None):
    tmp = tempfile.mkdtemp(prefix="kemal_")
    bf = open(boxes_path, "w") if boxes_path else None
    rf = open(rig_path, "w") if rig_path else None
    if rf:
        rf.write("shot,frame,chain,joint,x,y\n")
    for gf in range(f_start, f_end):
        info = {}
        img = render_frame(gf, s=s, boil_on=boil_on, finish=finish, info=info)
        Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(f"{tmp}/{gf - f_start:05d}.png")
        if bf:
            bf.write(json.dumps({"frame": gf, "shot": info.get("shot"), "captions": info.get("captions", []),
                                 "protected": info.get("boxes", [])}) + "\n")
        if rf:
            for sid, chain, j in info.get("rig", []):
                for ji, name in enumerate(("shoulder_r", "elbow_r", "wrist_r")):
                    rf.write(f"{sid},{gf},{chain},{ji},{j[name][0]:.2f},{j[name][1]:.2f}\n")
        print(f"\rframe {gf}", end="", file=sys.stderr)
    print(file=sys.stderr)
    wav = f"{tmp}/mix.wav"
    mix_audio(f_start, f_end, wav)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.png", "-i", wav,
                    "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", out], check=True)
    if bf:
        bf.close()
    if rf:
        rf.close()
    return wav


def shot_range(a, b):
    tab = {sid: (f0, n) for sid, f0, n, *_ in S.edit_table()}
    return tab[a][0], tab[b][0] + tab[b][1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--contact")
    ap.add_argument("--range", nargs=2)
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--master", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--frame", type=int)
    ap.add_argument("--scale", type=float, default=0.5)
    ap.add_argument("--no-boil", action="store_true")
    ap.add_argument("--no-finish", action="store_true")
    ap.add_argument("--no-captions", action="store_true")
    ap.add_argument("--dump-boxes")
    ap.add_argument("--dump-rig")
    a = ap.parse_args()
    boil, fin = not a.no_boil, not a.no_finish
    if a.contact:
        contact_sheet(a.contact)
    elif a.frame is not None:
        img = render_frame(a.frame, s=a.scale, boil_on=boil, finish=fin, captions=not a.no_captions)
        Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(a.out)
    elif a.range:
        f0, f1 = shot_range(*a.range)
        render_range(f0, f1, a.out, a.scale, boil, fin, boxes_path=a.dump_boxes, rig_path=a.dump_rig)
    elif a.draft:
        render_range(0, 10 * FPS, a.out, 0.5, boil, fin, boxes_path=a.dump_boxes, rig_path=a.dump_rig)
    elif a.master:
        render_range(0, S.total_frames(), a.out, 1.0, boil, fin, crf=17, preset="medium", boxes_path=a.dump_boxes,
                     rig_path=a.dump_rig)


if __name__ == "__main__":
    main()
