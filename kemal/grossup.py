"""Gross-Up smash-cut frames: hyper-detailed full-screen close-up paintings.

G1: Kemal's greedy gold-tooth grin, quivering nose, rubber shreds stuck in his quills.
G2: a tyre tread track across the pavement; in it a flattened guard cap and one bent gold quill.

Both are built as a large 'plate' in plate space (details attached to the surface) and then
viewed with a slow creeping zoom and micro-tremor by the shot code.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import anim_kit as K
from anim_kit import INK, RUST, mix
from kemal import cast as C
from kemal import props as P
from kemal.cast import PAL, PLUM, BONEHI, ell, arc

PW, PH = 1300, 2300   # plate size in design units (camera zooms into it)


def _skin_mask(rgba):
    rgb = rgba[..., :3]
    ref = np.array([K.hex2rgb(c) / 255 for c in (PAL["skin"], C.SKIN_D, C.SKIN_L, mix(PAL["skin"], RUST, 0.12))])
    d = np.min(np.linalg.norm(rgb[..., None, :] - ref[None, None], axis=-1), axis=-1)
    m = (d < 0.16) & (rgba[..., 3] > 0.9)
    return ndimage.binary_erosion(m, iterations=2).astype(np.float32)


def gross_up_pass(rgba, s, seed, skin=None, light=(0.25, 0.2), hatch_dir=(1, -1), hatch=1.0, pore_density=1.0):
    """High-density pass on a plate: pores, broken capillaries, stipple and cross-hatch in the
    shadows, chiaroscuro vignette. Everything is generated in plate space so it stays attached."""
    h, w = rgba.shape[:2]
    rgb = rgba[..., :3].copy()
    a = rgba[..., 3]
    r = K.rng(seed, "gross")
    skin = _skin_mask(rgba) if skin is None else skin
    lum = rgb.mean(2)
    shadow = np.clip((0.55 - ndimage.gaussian_filter(lum, 6 * s)) * 3, 0, 1) * (a > 0.5)
    # pores: small irregular dark dots with a pale rim on the lit side
    pores = np.zeros((h, w), np.float32)
    rims = np.zeros((h, w), np.float32)
    n = int(h * w / (260 * s * s) * pore_density)
    ys, xs = r.integers(0, h, n), r.integers(0, w, n)
    keep = skin[ys, xs] > 0.5
    ys, xs = ys[keep], xs[keep]
    pores[ys, xs] = r.uniform(0.3, 1.0, len(ys)) ** 2
    big = r.random(len(ys)) < 0.15
    pores[np.clip(ys[big] + 1, 0, h - 1), xs[big]] = 0.8
    rims[np.clip(ys - 1, 0, h - 1), np.clip(xs - 1, 0, w - 1)] = 0.5
    pores = ndimage.gaussian_filter(pores, 0.7 * s + 0.3) * 4
    rims = ndimage.gaussian_filter(rims, 0.7 * s + 0.3) * 3
    rust = K.hex2rgb(RUST) / 255
    rgb = rgb * (1 - np.clip(pores, 0, 0.75)[..., None]) + rust * np.clip(pores, 0, 0.75)[..., None] * 0.6
    rgb = rgb + np.clip(rims, 0, 0.3)[..., None] * 0.25
    # broken capillaries: branching red squiggles on skin
    cap = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(cap)
    sk_y, sk_x = np.nonzero(skin > 0.5)
    for i in range(int(60 * min(1.0, len(sk_x) / 2e5 + 0.3))):
        if len(sk_x) == 0:
            break
        j = r.integers(0, len(sk_x))
        p = np.array([sk_x[j], sk_y[j]], float)
        ang = r.uniform(0, 2 * math.pi)
        for seg in range(r.integers(4, 9)):
            ang += r.uniform(-0.8, 0.8)
            q = p + np.array([math.cos(ang), math.sin(ang)]) * r.uniform(5, 14) * s
            d.line([tuple(p), tuple(q)], fill=int(r.uniform(150, 230)), width=max(1, int(1.2 * s)))
            if r.random() < 0.25:
                b = q + np.array([math.cos(ang + 1.2), math.sin(ang + 1.2)]) * r.uniform(4, 9) * s
                d.line([tuple(q), tuple(b)], fill=150, width=1)
            p = q
    capm = np.asarray(cap, np.float32) / 255 * skin
    red = np.array([0.62, 0.14, 0.09])
    rgb = rgb * (1 - 0.8 * capm[..., None]) + red * 0.8 * capm[..., None]
    # stipple + cross-hatch in shadow regions
    st = (r.random((h, w)) < 0.06 * shadow).astype(np.float32)
    st = ndimage.gaussian_filter(st, 0.5 * s + 0.2) * 3
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    per = 7 * s + 2
    wob = K.value_noise(h, w, 120 * s, K.seed_of(seed, "hn")) * 1.2 * s
    u = (xx * hatch_dir[0] + yy * hatch_dir[1]) / 1.414 + wob
    v = (xx * hatch_dir[0] - yy * hatch_dir[1]) / 1.414 + wob
    brk = K.value_noise(h, w, 14 * s, K.seed_of(seed, "brk")) > -0.3   # broken, hand-ruled lines
    h1 = (np.abs(u % per - per / 2) < 0.45 * s + 0.3) * brk
    h2 = (np.abs(v % per - per / 2) < 0.4 * s + 0.3) * brk
    sh = shadow * (a > 0.5)
    hatchm = h1 * np.clip((sh - 0.3) * 3, 0, 1) + h2 * np.clip((sh - 0.65) * 3, 0, 1)
    ink = K.hex2rgb(INK) / 255
    k_ = np.clip(st + 0.6 * hatch * hatchm, 0, 0.85)[..., None]
    rgb = rgb * (1 - k_) + ink * k_
    # chiaroscuro: hard raking light from one corner, deep slate vignette elsewhere
    lx, ly = light
    dist = np.hypot((xx / w - lx) * 1.0, (yy / h - ly) * 0.75)
    lightf = np.clip(1.25 - dist * 1.25, 0.25, 1.15)
    slate = K.hex2rgb(PAL["slate"]) / 255
    t = np.clip(1 - lightf, 0, 0.75)[..., None]
    rgb = rgb * lightf[..., None] * (1 - t * 0.4) + slate * t * 0.25
    return np.dstack([np.clip(rgb, 0, 1), a]).astype(np.float32)


def droplet(L, cx, cy, r, sc=1.0, seed=0):
    """Glistening sweat/saliva droplet: pale body, bright specular, dark ink rim on the shadow side."""
    body = ell(cx, cy, r * 0.75, r, n=12)
    body[:3, 1] -= r * 0.4  # pointed top
    L.fill(body, mix(BONEHI, PAL["slate"], 0.25), 0.75)
    L.fill(ell(cx - r * 0.25, cy - r * 0.25, r * 0.22, r * 0.3, n=8), BONEHI, 0.95)
    L.ink(arc(cx, cy, r * 0.75, r, 0.1, math.pi * 0.9, 7), 2.2 * sc, seed=K.seed_of(seed, "drop"))


def plate_g1(L: K.Layer, k_boil=0, tremor=0.0, seed=81):
    """Draw G1 into a PWxPH layer (design units). Face rotated so the snout points down-right."""
    pose = dict(mouth="grin", eyes="wide", pupil=(0.6, 0.4), gold_teeth=True, snout_flare=0.6 + 0.4 * tremor,
                spines=1.15, arm_r=(1.6, 0.4), arm_l=(1.6, 0.4), cap=True)
    x = C.X(-510, 2560, 4.2, rot=0.55, pivot=(200, -360))
    C.kemal(L, x, pose, detail=2.0)
    # nose hairs poking out of the nostril, sweat beads on snout and brow, saliva string
    nost = x(np.array([[368, -352]]))[0]
    r = K.rng(seed, "hairs")
    for i in range(9):
        a0 = r.uniform(-0.5, 1.4) + 0.55
        L.ink([nost, nost + np.array([math.cos(a0), math.sin(a0)]) * r.uniform(30, 60)], 3.2, K.INK, 1.0,
              seed=K.seed_of(seed, "nh", i))
    for i, (px, py, rr) in enumerate(((240, -400, 7), (290, -385, 6), (150, -465, 6), (200, -470, 5), (320, -360, 5))):
        c0 = x(np.array([[px, py]]))[0]
        droplet(L, c0[0], c0[1], rr * 4.2, sc=4.2, seed=K.seed_of(seed, "dr", i))
    a = x(np.array([[226, -320], [236, -300], [232, -285]]))
    L.ink(a, 5, mix(BONEHI, PAL["slate"], 0.2), 0.8, seed=K.seed_of(seed, "saliva"))
    # rubber shreds stuck on quills (top-left)
    for i in range(5):
        c0 = np.array([60 + 90 * i + r.uniform(-30, 30), 120 + 150 * i + r.uniform(-30, 30)])
        pts = c0 + np.array([[0, 0], [90, -40], [170, 20], [240, -10]]) * r.uniform(0.8, 1.2)
        poly = K.stroke_outline(K.catmull_rom(pts), np.linspace(70, 18, len(K.catmull_rom(pts))))
        L.rawfill(poly, P.RUBBER)
        L.ink(pts, 4, seed=K.seed_of(seed, "rs", i))
        for j in range(4):  # tread nubs on the shred
            q = pts[1] + (pts[2] - pts[1]) * j / 4
            L.ink([q - [0, 8], q + [4, 8]], 3, P.RUBBER_L, 0.9, seed=K.seed_of(seed, "rn", i, j))


def plate_g2(L: K.Layer, seed=82, k_boil=0):
    """Pavement seen from above: one tyre track running top to bottom (fits 9:16), its tread
    pattern stamped with the KL logo, a flattened guard cap and a single bent gold quill."""
    W, H = PW, PH
    L.fill(np.array([[0, 0], [W, 0], [W, H], [0, H]]), P.CONCRETE, smooth=False, amp=0)
    r = K.rng(seed, "pav")
    # pavement slabs and grit
    for i in range(1, 6):
        y = H * i / 6 + r.uniform(-20, 20)
        L.ink([[0, y], [W * 0.5, y + r.uniform(-8, 8)], [W, y + r.uniform(-8, 8)]], 3, mix(INK, P.CONCRETE_D, 0.4), 0.8,
              seed=K.seed_of(seed, "slab", i))
    for i in range(60):
        c0 = r.uniform([0, 0], [W, H])
        L.fill(ell(c0[0], c0[1], r.uniform(3, 9), r.uniform(2, 7), n=6, lump=0.4, seed=i), mix(INK, P.CONCRETE_D, 0.5), 0.6)
    for i in range(6):
        c0 = r.uniform([0, 0], [W, H])
        L.fill(ell(c0[0], c0[1], r.uniform(80, 200), r.uniform(40, 110), n=12, lump=0.3, seed=100 + i), mix(INK, PAL["slate"], 0.3), 0.18)
    # the track: dark rubber-and-oil smear with tread blocks
    tx0, tx1 = W * 0.28, W * 0.74
    wob = lambda y: 18 * math.sin(y / 260)
    track = np.array([[tx0 + wob(y), y] for y in np.linspace(-40, H + 40, 12)] +
                     [[tx1 + wob(y), y] for y in np.linspace(H + 40, -40, 12)])
    L.fill(track, mix(INK, P.CONCRETE_D, 0.35), 0.72, smooth=False)
    blk = 120
    for j, y in enumerate(np.arange(-40, H + 40, blk)):
        for side in (0, 1):
            xa = (tx0 if side == 0 else (tx0 + tx1) / 2 + 12) + wob(y)
            xb = ((tx0 + tx1) / 2 - 12 if side == 0 else tx1) + wob(y)
            sh = 30 if (j + side) % 2 else -30
            blkp = np.array([[xa + 16, y + 14], [xb - 16, y + 14 + sh * 0.5], [xb - 16, y + blk - 20 + sh * 0.5], [xa + 16, y + blk - 20]])
            L.fill(blkp, mix(INK, PAL["slate"], 0.15), 0.85, smooth=False)
            L.contour(blkp, 3, pieces=2, seed=K.seed_of(seed, "blk", j, side))
            c0 = blkp.mean(0)
            if j % 3 == 1 and side == 1 and abs(c0[1] - H * 0.38) > 260:  # KL logo stamped into the tread
                L.items.append(("label", "KL", c0[0], c0[1], 66, mix(PAL["brass"], P.CONCRETE, 0.35)))
    L.ink([[tx0 + wob(y), y] for y in np.linspace(-40, H + 40, 10)], 5, seed=K.seed_of(seed, "te0"))
    L.ink([[tx1 + wob(y), y] for y in np.linspace(-40, H + 40, 10)], 5, seed=K.seed_of(seed, "te1"))
    # flattened guard cap (pressed into the track)
    cx, cy = W * 0.5, H * 0.38
    crown = np.array([[cx - 230, cy - 20], [cx - 150, cy - 120], [cx + 40, cy - 140], [cx + 200, cy - 80], [cx + 230, cy + 10],
                      [cx + 120, cy + 70], [cx - 120, cy + 60]])
    L.fill(crown, C.CAP)
    brim = np.array([[cx + 150, cy + 20], [cx + 330, cy + 40], [cx + 380, cy + 110], [cx + 200, cy + 90], [cx + 110, cy + 60]])
    L.fill(brim, mix(C.CAP, INK, 0.35))
    L.contour(crown, 5, pieces=3, seed=K.seed_of(seed, "capc"))
    L.contour(brim, 4.5, pieces=2, seed=K.seed_of(seed, "brimc"))
    badge = ell(cx - 10, cy - 50, 42, 30, n=10, rot=0.2)
    L.fill(badge, PAL["brass"])
    L.contour(badge, 3.5, pieces=1, seed=K.seed_of(seed, "badge"))
    # the wheel went over it: tread blocks printed across the cap in grime, crown split, badge cracked
    for j in range(4):
        y = cy - 135 + j * 62
        blkc = np.array([[cx - 215, y], [cx + 215, y + 16], [cx + 213, y + 34], [cx - 217, y + 18]])
        L.fill(blkc, mix(INK, C.CAP, 0.25), 0.55, smooth=False)
    L.ink([[cx - 60, cy - 135], [cx - 35, cy - 60], [cx - 70, cy + 5], [cx - 40, cy + 62]], 4.5, mix(INK, C.CAP, 0.1), 0.9,
          seed=K.seed_of(seed, "split"))
    L.ink([[cx - 48, cy - 75], [cx + 24, cy - 28]], 3, INK, 0.9, seed=K.seed_of(seed, "badgecrack"))
    for i in range(10):   # crushed felt fibres poking out of the split
        b0 = np.array([cx - 50 + r.uniform(-12, 12), cy + r.uniform(-120, 50)])
        L.ink([b0, b0 + [r.uniform(-28, 28), r.uniform(-10, 10)]], 1.8, mix(C.CAP, BONEHI, 0.3), 0.8, seed=K.seed_of(seed, "fib", i))
    # a few dark quills flattened along the track (no gore)
    for i in range(7):
        b = np.array([cx + r.uniform(-200, 200), cy + r.uniform(140, 420)])
        d = np.array([r.uniform(-0.3, 0.3), 1.0])
        d /= np.linalg.norm(d)
        pts = np.array([b, b + d * 60 + [6, 0], b + d * 120])
        L.rawfill(K.stroke_outline(K.catmull_rom(pts), np.linspace(10, 1, len(K.catmull_rom(pts)))), C.SPINE)
        L.ink(pts, 2.4, seed=K.seed_of(seed, "fq", i))
    # THE single bent gold quill, centre of frame, with a glint
    g0 = np.array([W * 0.4, H * 0.72])
    q = np.array([g0, g0 + [60, -260], g0 + [105, -450], g0 + [270, -500], g0 + [450, -480]])
    Qc = K.catmull_rom(q)
    t = np.linspace(0, 1, len(Qc))
    wq = 40 * (1 - t) ** 0.6 + 1.5
    L.rawfill(K.stroke_outline(Qc, wq), C.SPINE)
    j = int(len(Qc) * 0.45)
    L.rawfill(K.stroke_outline(Qc[j:], wq[j:] + 3), PAL["brass"])
    L.rawfill(K.stroke_outline(Qc[j + 4:j + 30], np.full(len(Qc[j + 4:j + 30]), 5.0)), BONEHI, 0.9)
    L.ink(q, 5, seed=K.seed_of(seed, "gq"))
    # the bend: crease tick and crushed flakes of gold
    kink = q[2]
    L.ink([kink + [-16, 14], kink + [0, 0], kink + [14, 18]], 3, seed=K.seed_of(seed, "kink"))
    for i in range(6):
        c0 = kink + r.uniform(-50, 50, 2)
        L.fill(ell(c0[0], c0[1], r.uniform(4, 8), r.uniform(3, 5), n=6, lump=0.4, seed=i), PAL["brass"], 0.9)
    # glint star
    gc = Qc[int(len(Qc) * 0.8)]
    for ang in (0, math.pi / 2, math.pi / 4, -math.pi / 4):
        dd = np.array([math.cos(ang), math.sin(ang)]) * (44 if ang in (0, math.pi / 2) else 22)
        L.ink([gc - dd, gc, gc + dd], 4, BONEHI, 0.95, seed=K.seed_of(seed, "glint", ang))
    return L


def render_plate(which, s, k_boil, tremor=0.0, boil_on=True):
    L = K.Layer(PW, PH, seed=K.seed_of("gross", which), boil=k_boil, boil_on=boil_on, amp=1.8)
    if which == "g1":
        plate_g1(L, k_boil, tremor)
        img = K.render_layer(L, s, wash_strength=1.4)
        img = gross_up_pass(img, s, K.seed_of("g1pass"), light=(0.6, 0.35), hatch_dir=(1, 1))
        bg = np.dstack([np.broadcast_to(K.hex2rgb(mix(PAL["slate"], INK, 0.45)) / 255, img.shape[:2] + (3,)),
                        np.ones(img.shape[:2])]).astype(np.float32)
        bg[..., :3] *= K.watercolor_wash(img.shape[:2], seed=5, s=s, strength=1.5)
        K.over(bg, img)
        img = bg
    else:
        plate_g2(L, k_boil=k_boil)
        img = K.render_layer(L, s, wash_strength=1.3)
        sk = np.zeros(img.shape[:2], np.float32)
        img = gross_up_pass(img, s, K.seed_of("g2pass"), skin=sk, light=(0.5, 0.45), hatch_dir=(1, -1), hatch=0.6)
        # concrete pores/grit stipple everywhere
        r = K.rng("g2grit")
        h, w = img.shape[:2]
        g = (r.random((h, w)) < 0.02).astype(np.float32)
        g = ndimage.gaussian_filter(g, 0.6 * s + 0.2) * 2.5
        img[..., :3] *= (1 - np.clip(g, 0, 0.6))[..., None]
    return img
