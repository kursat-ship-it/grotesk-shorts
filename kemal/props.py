"""Props and sets for 'Diken Kemal': tyres, cars, the van, the -4 parking floor, the tyre shop,
hand-painted signs. Coordinates are layer units; every function draws into a K.Layer."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import anim_kit as K
from anim_kit import INK, RUST, mix
from kemal.cast import PAL, PLUM, BONEHI, ell, arc

CONCRETE = mix(PAL["paper"], PAL["slate"], 0.35)
CONCRETE_D = mix(PAL["paper"], PAL["slate"], 0.62)
RUBBER = mix(INK, PAL["slate"], 0.28)
RUBBER_L = mix(INK, PAL["slate"], 0.55)
LINE_PAINT = mix(BONEHI, PAL["brass"], 0.25)
CAR_BODY = mix(PAL["moss"], PAL["slate"], 0.35)      # grimy dark green-slate SUV
CAR2 = mix(PAL["brass"], PAL["paper"], 0.25)          # dirty mustard hatchback
VAN = mix(BONEHI, PAL["paper"], 0.45)                 # off-white van
SHOP = mix(PAL["moss"], PAL["paper"], 0.25)


# ---------------------------------------------------------------- tyre
def tyre(L, cx, cy, R, seed=0, flat=0.0, logo=False, hub=True, tread_side=True, sc=1.0, rot=0.0):
    """Side-view tyre with sidewall lettering ticks, tread blocks on the rim edge, rusty hub.
    flat: 0..1 squash at the bottom (burst). rot: wheel rotation in radians (clockwise on screen);
    everything printed on the tyre turns with it, the highlight (the light) does not."""
    k = K.seed_of(seed, "tyre")
    n = 28
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rr = R * (1 + 0.012 * K.rng(k).uniform(-1, 1, n))
    ys = np.sin(a)
    squash = 1 - flat * np.clip(ys, 0, 1) ** 2 * 0.22
    bulge = 1 + flat * np.clip(ys, 0, 1) ** 4 * 0.12
    outer = np.stack([cx + rr * np.cos(a) * bulge, cy + rr * ys * squash], 1)
    L.fill(outer, RUBBER, seed=K.seed_of(k, "o"))
    # tread blocks around the circumference
    if tread_side:
        for i in range(40):
            t = 2 * np.pi * i / 40 + rot
            p0 = np.array([cx + R * 0.97 * math.cos(t), cy + R * 0.97 * math.sin(t)])
            p1 = np.array([cx + R * 0.86 * math.cos(t + 0.03), cy + R * 0.86 * math.sin(t + 0.03)])
            if flat and math.sin(t) > 0.5:
                continue
            L.ink([p0, p1], 3.2 * sc, mix(INK, RUBBER, 0.3), 0.9, seed=K.seed_of(k, "tb", i))
    side = ell(cx, cy + flat * R * 0.05, R * 0.78, R * 0.78 * (1 - flat * 0.12), n=20)
    L.fill(side, RUBBER_L, 0.9, seed=K.seed_of(k, "s"))
    # sidewall lettering scratches
    for i in range(14):
        t = -2.4 + i * 0.09 + rot
        p = np.array([cx + R * 0.7 * math.cos(t), cy + R * 0.7 * math.sin(t)])
        q = np.array([cx + R * 0.62 * math.cos(t), cy + R * 0.62 * math.sin(t)])
        L.ink([p, q], 2.0 * sc, mix(BONEHI, RUBBER_L, 0.55), 0.8, seed=K.seed_of(k, "lt", i))
    if logo:  # brass "KL" stamp on the sidewall
        lc = np.array([cx + R * 0.66 * math.cos(0.6 + rot), cy + R * 0.66 * math.sin(0.6 + rot)])
        L.fill(ell(lc[0], lc[1], R * 0.1, R * 0.07, n=10), PAL["brass"])
        L.contour(ell(lc[0], lc[1], R * 0.1, R * 0.07, n=10), 2 * sc, pieces=1, seed=K.seed_of(k, "logo"))
    if hub:
        rim = ell(cx, cy, R * 0.5, R * 0.5, n=18)
        L.fill(rim, mix(PAL["slate"], BONEHI, 0.35), seed=K.seed_of(k, "rim"))
        L.fill(ell(cx, cy, R * 0.38, R * 0.38, n=16), mix(PAL["slate"], PAL["paper"], 0.25))
        for i in range(5):
            t = 2 * np.pi * i / 5 + 0.3 + rot
            L.fill(ell(cx + R * 0.25 * math.cos(t), cy + R * 0.25 * math.sin(t), R * 0.06, R * 0.06, n=8), mix(INK, PAL["slate"], 0.4))
        L.fill(ell(cx, cy, R * 0.1, R * 0.1, n=10), mix(PAL["slate"], INK, 0.3))
        rr_ = K.rng(k, "rust")
        for i in range(6):  # rust bleed
            t = rr_.uniform(0, 2 * np.pi) + rot
            c0 = np.array([cx + R * 0.44 * math.cos(t), cy + R * 0.44 * math.sin(t)])
            L.fill(ell(c0[0], c0[1], R * rr_.uniform(0.03, 0.07), R * rr_.uniform(0.05, 0.12), n=8, rot=t, lump=0.3, seed=i),
                   RUST, 0.55)
        L.contour(rim, 3.2 * sc, pieces=2, seed=K.seed_of(k, "rimc"))
        L.contour(ell(cx, cy, R * 0.38, R * 0.38, n=16), 2.2 * sc, pieces=2, seed=K.seed_of(k, "rim2"))
    L.contour(outer, 4.8 * sc, pieces=3, seed=K.seed_of(k, "oc"))
    L.contour(side, 2.6 * sc, pieces=3, seed=K.seed_of(k, "sc"))
    # highlight arc (lantern light catching the rubber)
    L.ink(arc(cx, cy, R * 0.9, R * 0.9, -2.6, -1.7, 8), 3.0 * sc, mix(BONEHI, RUBBER_L, 0.5), 0.6, seed=K.seed_of(k, "hl"))


def shred(L, cx, cy, R, seed, spread=1.0, sc=1.0):
    """Burst rubber shreds flying out of the bottom of a tyre."""
    r = K.rng(seed, "shred")
    for i in range(9):
        t = r.uniform(0.2, math.pi - 0.2)
        d = np.array([math.cos(t), math.sin(t) * 0.4 + 0.2])
        p0 = np.array([cx, cy]) + d * R * (0.9 + 0.5 * spread * r.uniform(0.6, 1.4))
        pts = [p0, p0 + d * 30 * sc + r.uniform(-12, 12, 2) * sc, p0 + d * 55 * sc + r.uniform(-20, 20, 2) * sc]
        L.rawfill(K.stroke_outline(K.catmull_rom(np.array(pts)), np.linspace(9 * sc, 2 * sc, len(K.catmull_rom(np.array(pts))))), RUBBER)
        L.ink(pts, 2.4 * sc, seed=K.seed_of(seed, "sh", i))


# ---------------------------------------------------------------- car (low side view, wheel-level)
def car_side(L, x0, ground, wheel_x, R, color=CAR_BODY, seed=0, length=None, sc=1.0, flat_wheel=0.0,
             logo=False, wheels=(0,), reverse_light=False, sag=0.0):
    """Lower part of a car seen from wheel height: sill, wheel arch, mud flaps, rust.
    wheel_x: list of wheel centres (layer x). Body extends from x0 to x0+length."""
    k = K.seed_of(seed, "car")
    length = length or 3.2 * R
    top = ground - 2.35 * R + sag
    body = np.array([[x0, ground - 0.55 * R + sag], [x0, top + 0.3 * R], [x0 + 0.08 * length, top],
                     [x0 + length * 0.92, top], [x0 + length, top + 0.35 * R], [x0 + length, ground - 0.55 * R + sag]])
    L.fill(body, color, seed=K.seed_of(k, "body"), smooth=False)
    # sill shadow and dents
    L.fill(np.array([[x0, ground - 0.75 * R + sag], [x0 + length, ground - 0.75 * R + sag], [x0 + length, ground - 0.55 * R + sag],
                     [x0, ground - 0.55 * R + sag]]), mix(color, INK, 0.45), smooth=False)
    r = K.rng(k, "rust")
    for i in range(8):
        c0 = np.array([x0 + r.uniform(0.05, 0.95) * length, ground - r.uniform(0.6, 1.0) * R + sag])
        L.fill(ell(c0[0], c0[1], r.uniform(10, 34) * sc, r.uniform(6, 18) * sc, n=9, lump=0.35, seed=i + k), RUST, 0.45)
    # wheel arches cut as dark holes, then wheels
    for wx in wheel_x:
        arch = np.vstack([arc(wx, ground - R * 0.95 + sag, R * 1.22, R * 1.25, math.pi, 2 * math.pi, 14),
                          [[wx + R * 1.22, ground - 0.55 * R + sag], [wx - R * 1.22, ground - 0.55 * R + sag]]])
        L.fill(arch, mix(INK, PAL["slate"], 0.12), smooth=False)
    for i, wx in enumerate(wheel_x):
        tyre(L, wx, ground - R * (1 - 0.1 * flat_wheel), R, seed=K.seed_of(seed, "w", i), flat=flat_wheel, logo=logo, sc=sc)
    for wx in wheel_x:
        L.ink(arc(wx, ground - R * 0.95 + sag, R * 1.22, R * 1.25, math.pi + 0.05, 2 * math.pi - 0.05, 12), 5 * sc,
              seed=K.seed_of(k, "arch", wx))
    L.ink(body[[0, 1, 2, 3]], 5 * sc, seed=K.seed_of(k, "bc1"))
    L.ink(body[[3, 4, 5]], 5 * sc, seed=K.seed_of(k, "bc2"))
    L.ink(np.array([[x0, ground - 0.75 * R + sag], [x0 + length, ground - 0.75 * R + sag]]), 3 * sc, seed=K.seed_of(k, "sill"))
    # door seam + handle hint
    L.ink(np.array([[x0 + length * 0.55, top + 8 * sc], [x0 + length * 0.56, ground - 0.8 * R + sag]]), 2.5 * sc,
          seed=K.seed_of(k, "seam"))
    if reverse_light:
        rl = np.array([[x0 + length - 30 * sc, top + 0.45 * R], [x0 + length - 4 * sc, top + 0.45 * R],
                       [x0 + length - 4 * sc, top + 0.8 * R], [x0 + length - 30 * sc, top + 0.8 * R]])
        L.fill(rl, BONEHI)
        L.contour(rl, 3 * sc, pieces=1, seed=K.seed_of(k, "rl"))


# ---------------------------------------------------------------- floor and parking set
def parking_floor(L, W, H, horizon, seed=0, sc=1.0, lines=(), disabled_at=None, pillar_x=None,
                  pillar_label="-4", tubes=True, puddles=True):
    """The -4 level: low concrete ceiling, fluorescent tubes, pipes, a stained pillar,
    an oily floor with painted bay lines, puddles. Perspective is a soft one-point bend."""
    k = K.seed_of(seed, "park")
    # back wall
    L.fill(np.array([[0, 0], [W, 0], [W, horizon], [0, horizon]]), mix(CONCRETE, PAL["slate"], 0.25), smooth=False)
    # ceiling band + beams
    L.fill(np.array([[0, 0], [W, 0], [W, horizon * 0.28], [0, horizon * 0.33]]), mix(CONCRETE_D, INK, 0.2), smooth=False)
    for i in range(4):
        bx = W * (0.1 + 0.28 * i)
        L.fill(np.array([[bx - 30 * sc, 0], [bx + 30 * sc, 0], [bx + 24 * sc, horizon * 0.34], [bx - 24 * sc, horizon * 0.34]]),
               mix(CONCRETE_D, INK, 0.35), smooth=False)
    # pipes along the ceiling
    for j, yy in enumerate((horizon * 0.12, horizon * 0.19)):
        L.fill(np.array([[0, yy - 9 * sc], [W, yy - 6 * sc], [W, yy + 9 * sc], [0, yy + 8 * sc]]), mix(PAL["moss"], PAL["slate"], 0.4 + 0.2 * j),
               smooth=False)
        L.ink(np.array([[0, yy - 9 * sc], [W * 0.5, yy - 7 * sc], [W, yy - 6 * sc]]), 3 * sc, seed=K.seed_of(k, "pipe", j))
        L.ink(np.array([[0, yy + 8 * sc], [W * 0.5, yy + 10 * sc], [W, yy + 9 * sc]]), 2.5 * sc, seed=K.seed_of(k, "pipeb", j))
    # floor
    L.fill(np.array([[0, horizon], [W, horizon], [W, H], [0, H]]), CONCRETE, seed=K.seed_of(k, "floor"), smooth=False)
    r = K.rng(k, "oil")
    for i in range(10):
        c0 = np.array([r.uniform(0, W), r.uniform(horizon + 20, H)])
        L.fill(ell(c0[0], c0[1], r.uniform(40, 140) * sc, r.uniform(8, 30) * sc, n=12, lump=0.3, seed=i + k),
               mix(INK, PAL["slate"], 0.4), r.uniform(0.15, 0.35))
    if puddles:
        for i in range(3):
            c0 = np.array([r.uniform(0.1, 0.9) * W, r.uniform(horizon + 60, H - 40)])
            pd = ell(c0[0], c0[1], r.uniform(70, 160) * sc, r.uniform(14, 30) * sc, n=14, lump=0.25, seed=40 + i)
            L.fill(pd, mix(PAL["slate"], BONEHI, 0.25), 0.55)
            L.ink(pd[3:9], 2 * sc, mix(BONEHI, PAL["slate"], 0.3), 0.7, seed=K.seed_of(k, "pd", i))
    # painted bay lines in perspective (from a vanishing point above the frame centre)
    vp = np.array([W / 2, horizon - 0.6 * H])
    for i, lx in enumerate(lines):
        a = np.array([lx, H + 20])
        b = a + (vp - a) * ((H + 20 - horizon) / (H + 20 - vp[1]))
        w0, w1 = 26 * sc, 9 * sc
        d = (b - a) / np.linalg.norm(b - a)
        n = np.array([-d[1], d[0]])
        poly = np.array([a + n * w0, b + n * w1, b - n * w1, a - n * w0])
        L.fill(poly, LINE_PAINT, 0.85, seed=K.seed_of(k, "line", i), smooth=False)
        # worn chips
        for j in range(5):
            t = r.uniform(0, 1)
            c0 = a + (b - a) * t
            L.fill(ell(c0[0], c0[1], r.uniform(5, 14) * sc, r.uniform(3, 8) * sc, n=7, lump=0.4, seed=j), CONCRETE, 0.9)
    if disabled_at is not None:
        disabled_symbol(L, disabled_at[0], disabled_at[1], disabled_at[2], seed=k)
    # floor/wall junction ink, cracks
    L.ink(np.array([[0, horizon + 2], [W * 0.5, horizon - 3], [W, horizon + 1]]), 4 * sc, seed=K.seed_of(k, "junc"))
    for i in range(5):
        p0 = np.array([r.uniform(0, W), r.uniform(horizon + 30, H)])
        pts = [p0]
        for j in range(4):
            pts.append(pts[-1] + r.uniform(-50, 50, 2) * sc)
        L.ink(pts, 1.8 * sc, mix(INK, CONCRETE_D, 0.3), 0.8, seed=K.seed_of(k, "crack", i))
    # stains streaking down the back wall
    for i in range(9):
        x_ = r.uniform(0, W)
        y0 = horizon * r.uniform(0.33, 0.5)
        L.fill(np.array([[x_ - 10 * sc, y0], [x_ + 10 * sc, y0], [x_ + 6 * sc, y0 + r.uniform(80, 260) * sc],
                         [x_ - 4 * sc, y0 + r.uniform(60, 240) * sc]]), RUST, 0.18)
    if pillar_x is not None:
        pillar(L, pillar_x, horizon, H, pillar_label, seed=k, sc=sc)
    if tubes:
        for i, tx in enumerate((W * 0.22, W * 0.68)):
            tube = np.array([[tx - 110 * sc, horizon * 0.36], [tx + 110 * sc, horizon * 0.36], [tx + 110 * sc, horizon * 0.36 + 16 * sc],
                             [tx - 110 * sc, horizon * 0.36 + 16 * sc]])
            L.fill(tube, BONEHI, smooth=False)
            L.contour(tube, 3 * sc, pieces=2, seed=K.seed_of(k, "tube", i))
            # cone of sickly light
            cone = np.array([[tx - 110 * sc, horizon * 0.37], [tx + 110 * sc, horizon * 0.37], [tx + 420 * sc, H], [tx - 420 * sc, H]])
            L.fill(cone, mix(BONEHI, PAL["brass"], 0.25), 0.1, smooth=False)


def light_split(L, W, H, a, b, seed=0, warm_op=0.16, cold_op=0.4):
    """Hard diagonal two-tone split: warm light on one side of line a->b, slate shadow on the other."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    far = 4 * max(W, H)
    n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-9)
    e = d / (np.linalg.norm(d) + 1e-9)
    cold = np.array([a - e * far, b + e * far, b + e * far + n * far, a - e * far + n * far])
    warm = np.array([a - e * far, b + e * far, b + e * far - n * far, a - e * far - n * far])
    L.fill(warm, mix(PAL["brass"], BONEHI, 0.3), warm_op, smooth=False, amp=0)
    L.fill(cold, PAL["slate"], cold_op, smooth=False, amp=0)


def pillar(L, px, horizon, H, label, seed=0, sc=1.0):
    k = K.seed_of(seed, "pillar")
    w = 170 * sc
    body = np.array([[px - w / 2, 0], [px + w / 2, 0], [px + w / 2 + 6 * sc, H * 0.95], [px - w / 2 - 4 * sc, H * 0.95]])
    L.fill(body, mix(CONCRETE, BONEHI, 0.2), seed=K.seed_of(k, "b"), smooth=False)
    # hazard band at the foot
    for i in range(6):
        y = H * 0.95 - 120 * sc
        stripe = np.array([[px - w / 2 + i * w / 6, y], [px - w / 2 + (i + 0.5) * w / 6, y], [px - w / 2 + (i + 0.5) * w / 6 + 30 * sc, y + 120 * sc],
                           [px - w / 2 + i * w / 6 + 30 * sc, y + 120 * sc]])
        L.fill(stripe, mix(PAL["brass"], INK, 0.15 * (i % 2) + 0.05) if i % 2 == 0 else mix(INK, PAL["slate"], 0.3), 0.9, smooth=False)
    # shadow side
    L.fill(np.array([[px + w * 0.15, 0], [px + w / 2, 0], [px + w / 2 + 6 * sc, H * 0.95], [px + w * 0.2, H * 0.95]]), PAL["slate"], 0.45,
           smooth=False)
    L.ink(body[[0, 3]], 4.5 * sc, seed=K.seed_of(k, "l"))
    L.ink(body[[1, 2]], 4.5 * sc, seed=K.seed_of(k, "r"))
    # chipped edges
    r = K.rng(k, "chip")
    for i in range(6):
        y = r.uniform(0.2, 0.85) * H
        L.ink(np.array([[px - w / 2, y], [px - w / 2 + 12 * sc, y + 8 * sc], [px - w / 2 + 2 * sc, y + 20 * sc]]), 2 * sc,
              seed=K.seed_of(k, "chip", i))
    L.items.append(("label", label, px, horizon * 0.62, 150 * sc, mix(INK, PAL["slate"], 0.2)))


def disabled_symbol(L, cx, cy, size, seed=0):
    """Worn wheelchair symbol painted on the floor (flattened by perspective)."""
    k = K.seed_of(seed, "dis")
    sq = np.array([[cx - size, cy - size * 0.35], [cx + size, cy - size * 0.35], [cx + size * 1.1, cy + size * 0.35],
                   [cx - size * 1.1, cy + size * 0.35]])
    L.fill(sq, mix(PAL["slate"], BONEHI, 0.15), 0.85, smooth=False)
    c = mix(BONEHI, PAL["paper"], 0.2)
    L.fill(ell(cx - size * 0.05, cy + size * 0.08, size * 0.42, size * 0.15, n=16), c, 0.9)
    L.fill(ell(cx - size * 0.05, cy + size * 0.08, size * 0.3, size * 0.1, n=16), mix(PAL["slate"], BONEHI, 0.15), 1.0)
    L.fill(ell(cx - size * 0.1, cy - size * 0.24, size * 0.09, size * 0.05, n=10), c, 0.9)
    L.ink(np.array([[cx - size * 0.12, cy - size * 0.16], [cx - size * 0.06, cy + size * 0.02], [cx + size * 0.28, cy + 0.02 * size],
                    [cx + size * 0.38, cy + size * 0.2]]), size * 0.07, c, 0.9)


# ---------------------------------------------------------------- shop
def shop_front(L, x0, ground, w, h, seed=0, sc=1.0):
    """Kemal Lastik: a crooked tyre shop squeezed into the ramp exit. Sign board text is a 'label'."""
    k = K.seed_of(seed, "shop")
    wall = np.array([[x0, ground], [x0 + 6 * sc, ground - h], [x0 + w, ground - h - 14 * sc], [x0 + w - 4 * sc, ground]])
    L.fill(wall, mix(CONCRETE, PAL["paper"], 0.3), seed=K.seed_of(k, "wall"), smooth=False)
    # roller shutter half up
    sh = np.array([[x0 + w * 0.12, ground - h * 0.78], [x0 + w * 0.88, ground - h * 0.8], [x0 + w * 0.88, ground - h * 0.42],
                   [x0 + w * 0.12, ground - h * 0.42]])
    L.fill(sh, mix(PAL["slate"], CONCRETE, 0.4), smooth=False)
    for i in range(9):
        y = ground - h * 0.78 + i * (h * 0.36 / 9)
        L.ink(np.array([[x0 + w * 0.12, y], [x0 + w * 0.88, y - 2 * sc]]), 2 * sc, seed=K.seed_of(k, "slat", i))
    dark = np.array([[x0 + w * 0.12, ground - h * 0.42], [x0 + w * 0.88, ground - h * 0.42], [x0 + w * 0.88, ground],
                     [x0 + w * 0.12, ground]])
    L.fill(dark, mix(INK, PAL["slate"], 0.25), smooth=False)
    # a bare bulb glow in the doorway
    L.fill(ell(x0 + w * 0.5, ground - h * 0.38, w * 0.3, h * 0.12, n=14), mix(PAL["brass"], BONEHI, 0.3), 0.25)
    # sign board
    board = np.array([[x0 - 10 * sc, ground - h * 1.02], [x0 + w + 12 * sc, ground - h * 1.06], [x0 + w + 8 * sc, ground - h * 0.84],
                      [x0 - 6 * sc, ground - h * 0.82]])
    L.fill(board, mix(PAL["moss"], INK, 0.2), seed=K.seed_of(k, "board"), smooth=False)
    L.contour(board, 4.5 * sc, pieces=3, seed=K.seed_of(k, "boardc"))
    L.contour(wall, 4.5 * sc, pieces=3, seed=K.seed_of(k, "wallc"))
    L.contour(sh, 3 * sc, pieces=2, seed=K.seed_of(k, "shc"))
    L.items.append(("label", "KEMAL LASTİK", x0 + w / 2, ground - h * 0.94, 92 * sc))
    return board


def tyre_stack(L, cx, ground, R, n=4, seed=0, sc=1.0, logo=True):
    """Tyres stacked flat: a column of squashed ellipses."""
    k = K.seed_of(seed, "stack")
    for i in range(n):
        y = ground - i * R * 0.42
        o = ell(cx + K.rng(k, i).uniform(-6, 6) * sc, y - R * 0.21, R, R * 0.24, n=18)
        L.fill(o, RUBBER, seed=K.seed_of(k, i))
        side = np.array([[cx - R, y - R * 0.21], [cx + R, y - R * 0.21], [cx + R, y], [cx - R, y]])
        L.fill(side, RUBBER, smooth=False)
        for j in range(12):
            xx = cx - R + 2 * R * (j + 0.5) / 12
            L.ink(np.array([[xx, y - R * 0.18], [xx + 3 * sc, y - 4 * sc]]), 2.5 * sc, RUBBER_L, 0.9, seed=K.seed_of(k, i, j))
        L.fill(ell(cx, y - R * 0.21, R * 0.45, R * 0.1, n=14), mix(INK, PAL["slate"], 0.1))
        L.contour(o, 3.5 * sc, pieces=2, seed=K.seed_of(k, "c", i))
        L.ink(np.array([[cx - R, y - R * 0.21], [cx - R, y]]), 3.5 * sc, seed=K.seed_of(k, "l", i))
        L.ink(np.array([[cx + R, y - R * 0.21], [cx + R, y]]), 3.5 * sc, seed=K.seed_of(k, "r", i))
        if logo and i % 2 == 0:
            L.fill(ell(cx + R * 0.5, y - R * 0.08, R * 0.1, R * 0.05, n=8), PAL["brass"], 0.95)


def van_rear(L, cx, ground, w, h, seed=0, sc=1.0, reverse=False, R=None):
    """Kemal Lastik van seen from behind: tall boxy doors, two tyres, reverse lights."""
    k = K.seed_of(seed, "van")
    R = R or w * 0.17
    body = np.array([[cx - w / 2, ground - R * 0.7], [cx - w / 2 + 8 * sc, ground - h], [cx + w / 2 - 8 * sc, ground - h],
                     [cx + w / 2, ground - R * 0.7]])
    L.fill(body, VAN, seed=K.seed_of(k, "b"), smooth=False)
    L.fill(np.array([[cx - w / 2, ground - R * 1.15], [cx + w / 2, ground - R * 1.15], [cx + w / 2, ground - R * 0.7],
                     [cx - w / 2, ground - R * 0.7]]), mix(INK, PAL["slate"], 0.35), smooth=False)
    # rear tyres peeking under
    for sx in (-1, 1):
        tw = np.array([[cx + sx * w * 0.32 - R * 0.55, ground - R * 0.95], [cx + sx * w * 0.32 + R * 0.55, ground - R * 0.95],
                       [cx + sx * w * 0.32 + R * 0.5, ground], [cx + sx * w * 0.32 - R * 0.5, ground]])
        L.fill(tw, RUBBER, smooth=False)
        for j in range(6):
            yy = ground - R * 0.9 + j * R * 0.15
            L.ink(np.array([[cx + sx * w * 0.32 - R * 0.5, yy], [cx + sx * w * 0.32 + R * 0.5, yy + 6 * sc]]), 3 * sc, RUBBER_L, 0.9,
                  seed=K.seed_of(k, sx, j))
        L.contour(tw, 3.5 * sc, pieces=2, seed=K.seed_of(k, "tw", sx))
    # door split, handles, grime
    L.ink(np.array([[cx, ground - h + 10 * sc], [cx + 2 * sc, ground - R * 1.2]]), 3.5 * sc, seed=K.seed_of(k, "split"))
    r = K.rng(k, "grime")
    for i in range(7):
        c0 = np.array([cx + r.uniform(-0.45, 0.45) * w, ground - r.uniform(0.2, 0.5) * h])
        L.fill(ell(c0[0], c0[1], r.uniform(20, 60) * sc, r.uniform(8, 30) * sc, n=9, lump=0.4, seed=i), mix(PAL["paper"], INK, 0.35), 0.3)
    for sx in (-1, 1):
        lamp = np.array([[cx + sx * (w / 2 - 6 * sc), ground - h * 0.55], [cx + sx * (w / 2 - 40 * sc), ground - h * 0.55],
                         [cx + sx * (w / 2 - 40 * sc), ground - h * 0.32], [cx + sx * (w / 2 - 6 * sc), ground - h * 0.32]])
        L.fill(lamp, "#8a2a1c", smooth=False)
        rl = lamp.copy()
        rl[[0, 1], 1] = ground - h * 0.42
        L.fill(rl, BONEHI if reverse else mix(BONEHI, PAL["slate"], 0.4), smooth=False)
        L.contour(lamp, 3 * sc, pieces=1, seed=K.seed_of(k, "lamp", sx))
    L.contour(body, 5 * sc, pieces=3, seed=K.seed_of(k, "bc"))
    L.items.append(("label", "KEMAL LASTİK", cx, ground - h * 0.72, w * 0.075))


