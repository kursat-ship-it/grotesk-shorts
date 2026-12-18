"""Cast for 'Diken Kemal': Kemal (grotesque hedgehog parking guard) and a human driver.

Local coordinates: character faces right, feet at y=0, up is -y, ~620 units tall.
`X` maps local points into the layer (offset, scale, flip). All poses are plain dicts.
"""
from __future__ import annotations

import math

import numpy as np

import anim_kit as K
from anim_kit import INK, RUST, mix

# ---------------------------------------------------------------- locked palette
PAL = {
    "paper": "#d8c7a3",
    "slate": "#354458",
    "skin": "#c9a87c",
    "moss": "#556349",
    "brass": "#c49638",
}
PLUM = "#6e475b"          # eye bags (prompt-specified accent of the skin family)
BONEHI = "#ede2cc"        # bone highlights
SKIN_D = mix(PAL["skin"], PAL["slate"], 0.35)
SKIN_L = mix(PAL["skin"], BONEHI, 0.35)
SPINE = mix(PAL["slate"], INK, 0.45)
SPINE_L = mix(PAL["slate"], PAL["skin"], 0.35)
TOOTH = mix(BONEHI, PAL["brass"], 0.35)
GUM = mix("#b8574a", PLUM, 0.35)
NOSE = mix(PLUM, INK, 0.35)
VEST = PAL["moss"]
VEST_D = mix(PAL["moss"], PAL["slate"], 0.45)
CAP = mix(PAL["slate"], INK, 0.15)


class X:
    """Local -> layer transform."""

    def __init__(self, ox, oy, sc=1.0, flip=False, rot=0.0, pivot=(0, 0), sx=1.0, sy=1.0):
        self.ox, self.oy, self.sc, self.flip, self.rot, self.pivot = ox, oy, sc, flip, rot, pivot
        self.sx, self.sy = sx, sy   # squash/stretch about the feet

    def __call__(self, pts):
        P = np.asarray(pts, float).reshape(-1, 2).copy()
        if self.rot:
            c, s = math.cos(self.rot), math.sin(self.rot)
            q = P - self.pivot
            P = np.stack([c * q[:, 0] - s * q[:, 1], s * q[:, 0] + c * q[:, 1]], 1) + self.pivot
        if self.flip:
            P[:, 0] = -P[:, 0]
        return np.stack([self.ox + P[:, 0] * self.sc * self.sx, self.oy + P[:, 1] * self.sc * self.sy], 1)

    def w(self, width):
        return width * self.sc

    def sub(self, rot=0.0, pivot=(0, 0), scale=1.0):
        """Rotate/scale a sub-part about a local pivot, then apply this transform."""
        parent = self

        class _S(X):
            def __call__(s2, pts):
                P = np.asarray(pts, float).reshape(-1, 2)
                c, s = math.cos(rot), math.sin(rot)
                q = (P - pivot) * scale
                P = np.stack([c * q[:, 0] - s * q[:, 1], s * q[:, 0] + c * q[:, 1]], 1) + pivot
                return parent(P)

            def w(s2, width):
                return parent.w(width) * (0.5 + 0.5 * scale)

        o = _S(0, 0)
        o.sc = self.sc * scale
        o.flip = self.flip
        return o


def ell(cx, cy, rx, ry, n=14, rot=0.0, lump=0.0, seed=0):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = 1 + lump * K.rng(seed, "lump").uniform(-1, 1, n)
    x, y = rx * np.cos(a) * r, ry * np.sin(a) * r
    c, s = math.cos(rot), math.sin(rot)
    return np.stack([cx + c * x - s * y, cy + s * x + c * y], 1)


def arc(cx, cy, rx, ry, a0, a1, n=8):
    a = np.linspace(a0, a1, n)
    return np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)


# ---------------------------------------------------------------- hands
def capsule(center, w):
    """Closed outline of a finger: constant-width tube with a rounded padded tip."""
    P = K.catmull_rom(center, step=2)
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    left, right = P + n * w / 2, P - n * w / 2
    a0 = math.atan2(n[-1, 1], n[-1, 0])
    cap = [P[-1] + w / 2 * np.array([math.cos(a0 - t), math.sin(a0 - t)]) for t in np.linspace(0, math.pi, 7)]
    return np.vstack([left, cap, right[::-1]])


def hand(L, x: X, wrist, ang, size=1.0, grip="open", seed=0, nail=True, skin=None):
    """Small humanoid hand (layer coords): padded palm, 3 fingers of different lengths and
    resting bends, an opposing thumb from the fleshy palm base, knuckle creases, short dark
    nails that stop inside the fingertip. Finger bases are hidden under the palm."""
    c, s = math.cos(ang), math.sin(ang)

    def R(p):
        p = np.asarray(p, float).reshape(-1, 2) * size
        return np.stack([wrist[0] + c * p[:, 0] - s * p[:, 1], wrist[1] + s * p[:, 0] + c * p[:, 1]], 1)

    curl = {"open": 0.12, "fist": 1.3, "brace": 0.35, "point": 0.15}[grip]
    fw = 10.5 * size
    parts = []
    for i, (fy, flen, rest) in enumerate(((-8, 21, 0.05), (1, 25, 0.12), (9.5, 19, 0.22))):
        cu = curl + rest
        if grip == "point" and i > 0:
            cu = 1.35
        pts = [np.array([20.0, fy])]
        a = 0.0
        for j in range(3):
            a += cu * (0.5 + 0.25 * j)
            pts.append(pts[-1] + flen / 3 * np.array([math.cos(a), math.sin(a)]))
        parts.append(np.array(pts))
    ta = -1.1 + 0.6 * curl
    tb = np.array([10.0, -9.0])
    thumb = np.array([tb, tb + [7, -5], tb + [7 + 11 * math.cos(ta), -5 + 11 * math.sin(ta)]])
    for k, f in enumerate([thumb] + parts[::-1]):
        P = R(f)
        out = capsule(P, fw * (0.95 if k == 0 else 1.0))
        sk = skin or PAL["skin"]
        L.rawfill(out, sk if k else mix(sk, BONEHI, 0.3))
        L.contour(out, 2.3 * size, seed=K.seed_of(seed, "f", k), pieces=1)
        mid = P[1]
        d = P[2] - P[1]
        d /= np.linalg.norm(d) + 1e-9
        nrm = np.array([-d[1], d[0]])
        L.ink([mid - nrm * fw * 0.32, mid + d * 1.5 * size, mid + nrm * fw * 0.32], 1.3 * size, RUST, 0.8,
              seed=K.seed_of(seed, "kn", k))
        if nail:
            dt = P[-1] - P[-2]
            dt /= np.linalg.norm(dt) + 1e-9
            nc = P[-1] + dt * fw * 0.08
            L.rawfill(ell(0, 0, fw * 0.24, fw * 0.17, n=8, rot=math.atan2(dt[1], dt[0])) + nc, mix(NOSE, INK, 0.3), 0.92)
    palm = R(ell(11, 0, 15, 13, n=10, lump=0.06, seed=seed))
    L.rawfill(K.catmull_rom(palm, closed=True), skin or PAL["skin"])
    L.contour(palm, 2.6 * size, seed=K.seed_of(seed, "palm"), pieces=2)
    L.ink(R(np.array([[6, 4], [12, 7], [19, 5]])), 1.2 * size, RUST, 0.75, seed=K.seed_of(seed, "crease"))


# ---------------------------------------------------------------- Kemal
DEFAULT_POSE = dict(
    lean=0.0,            # whole body rotation about feet (rad, + = forward/right)
    head=0.0,            # head rotation about neck
    mouth="closed",      # closed | open | snarl | grin | O | smirk
    eyes="open",         # open | squint | closed | wide
    pupil=(0.0, 0.0),    # pupil offset (-1..1)
    arm_r=(0.6, 0.9),    # near arm: shoulder angle, elbow bend (rad)
    arm_l=(0.9, 1.0),    # far arm
    grip_r="open", grip_l="open",
    leg_r=0.0, leg_l=0.0,  # hip swing (rad)
    crouch=0.0,          # 0..1 knee squash
    spines=1.0,          # 1 = normal, >1 bristled
    gold=False,          # gold-plated spine tips
    bent=0.0,            # 0..1 back spines bent flat (blunted gold)
    cap=True,
    breath=0.0,          # -1..1 chest
    snout_flare=0.0,     # 0..1 nostril flare (sniff)
)


def _spine_set(seed, n=190):
    r = K.rng(seed, "spines")
    t = np.sort(r.uniform(0, 1, n))
    return t, r.uniform(0.75, 1.25, n), r.uniform(-0.18, 0.18, n), r.integers(0, 3, n)


def kemal(L: K.Layer, x: X, pose=None, seed=11, detail=1.0):
    p = dict(DEFAULT_POSE)
    if pose:
        p.update(pose)
    k = K.seed_of(seed)
    body_x = x.sub(rot=p["lean"], pivot=(0, 0))
    cr = p["crouch"]
    hip_y = -70 + 22 * cr

    # ---- legs (behind body), simple stubby with big flat feet
    for side, swing, dx, shade in (("l", p["leg_l"], -30, SKIN_D), ("r", p["leg_r"], 40, PAL["skin"])):
        hip = np.array([dx, hip_y])
        knee = hip + 38 * np.array([math.sin(swing), math.cos(swing)])
        foot = np.array([knee[0] + 4, 0])
        leg = np.array([hip, knee, foot])
        P = K.catmull_rom(x(leg))
        L.items.append(("fill", K.poly_d(K.stroke_outline(P, np.full(len(P), x.w(30)))), shade, 1.0))
        sole = np.array([[foot[0] - 22, -4], [foot[0] + 8, -16], [foot[0] + 44, -12], [foot[0] + 52, -2], [foot[0] + 10, 3]])
        L.fill(x(sole), mix(shade, SPINE, 0.25))
        L.contour(x(sole), x.w(3), seed=K.seed_of(k, side, "foot"), pieces=2)
        L.ink(x(leg[:2] + [-14, 0]), x.w(3), seed=K.seed_of(k, side, "leg1"))
        L.ink(x(np.array([hip + [14, 0], knee + [14, 0], foot + [10, -8]])), x.w(3), seed=K.seed_of(k, side, "leg2"))
        # toe nails within toes
        for tx in (24, 36, 46):
            L.rawfill(x(ell(foot[0] + tx, -5, 4, 3, n=6)), mix(NOSE, INK, 0.3), 0.9)

    bx = body_x
    breath = 1 + 0.02 * p["breath"]
    # ---- body + head silhouette (potato pear)
    body = np.array([[-120, -80], [-150, -170], [-150, -270], [-120, -360], [-60, -440], [20, -480], [110, -480],
                     [175, -440], [205, -385], [200, -320], [160, -270], [150, -200], [140, -120], [100, -70],
                     [20, -55], [-70, -60]])
    body = body * [1, breath]
    # ---- spine mantle (dark silhouette) behind
    mantle = np.array([[-150, -70], [-205, -170], [-215, -290], [-180, -400], [-110, -495], [-10, -555], [90, -560],
                       [160, -520], [150, -470], [80, -470], [0, -440], [-70, -380], [-100, -280], [-95, -160]])
    bx_m = bx
    L.fill(bx_m(mantle), SPINE, seed=K.seed_of(k, "mantle"))

    # spines: dense rows sweeping back and up, banded quills with pale (or gold) tips
    t, ln, wob, tone = _spine_set(k)
    edge = K.catmull_rom(mantle[:9], step=2)
    cs = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))])
    cs /= cs[-1]
    centre = np.array([40, -250])
    tipc = PAL["brass"] if p["gold"] else BONEHI
    for row, (inset, scale_l) in enumerate(((44, 0.7), (22, 0.85), (0, 1.0))):
        for i in range(len(t)):
            if (i + row) % 2:
                continue
            tt = (t[i] + 0.013 * row) % 1
            b = np.array([np.interp(tt, cs, edge[:, 0]), np.interp(tt, cs, edge[:, 1])])
            d = b - centre
            d /= np.linalg.norm(d)
            back = np.array([-1.0, -0.15])
            d = d * 0.75 + back * 0.25 * (1 - tt * 0.6)
            d /= np.linalg.norm(d)
            c_, s_ = math.cos(wob[i]), math.sin(wob[i])
            d = np.array([c_ * d[0] - s_ * d[1], s_ * d[0] + c_ * d[1]])
            b = b - d * inset
            L_ = 78 * ln[i] * scale_l * p["spines"]
            base, tip = b - d * 20, b + d * L_
            if p["bent"] and b[0] < -60:
                ang = -p["bent"] * 1.3 * (1 if b[1] > -300 else -1)
                c2, s2 = math.cos(ang), math.sin(ang)
                d2 = np.array([c2 * d[0] - s2 * d[1], s2 * d[0] + c2 * d[1]])
                tip = b + d * L_ * 0.45 + d2 * L_ * 0.5
            S = bx(np.array([base, (base + tip) / 2 + np.array([-d[1], d[0]]) * wob[i] * 18, tip]))
            Sc = K.catmull_rom(S, step=2)
            tparam = np.linspace(0, 1, len(Sc))
            wprof = np.maximum(x.w(8.5) * np.minimum(1, tparam / 0.18) ** 0.6 * (1 - tparam) ** 0.7, 0.35)
            L.rawfill(K.stroke_outline(Sc, wprof), [SPINE, mix(SPINE, INK, 0.3), SPINE_L][tone[i]])
            j1 = int(len(Sc) * 0.7)
            L.rawfill(K.stroke_outline(Sc[j1:], wprof[j1:] + (x.w(1.2) if p["gold"] else 0)), tipc, 1.0)
            if i % 2 == 0:
                L.ink(S, x.w(1.5), seed=K.seed_of(k, "sp", row, i))
            if p["gold"] and i % 2 == 0:
                g = Sc[int(len(Sc) * 0.82)]
                L.rawfill(ell(g[0], g[1], x.w(2.2), x.w(1.4), n=6), BONEHI, 0.95)

    # ---- body fill
    L.fill(bx(body), PAL["skin"], seed=K.seed_of(k, "body"))
    # belly lighter, mottled patches
    belly = np.array([[40, -330], [140, -300], [150, -200], [130, -110], [70, -80], [10, -110], [0, -220]])
    L.fill(bx(belly), SKIN_L, 0.8, seed=K.seed_of(k, "belly"))
    r = K.rng(k, "mottle")
    for i in range(int(9 * detail)):
        c0 = np.array([r.uniform(-60, 170), r.uniform(-420, -100)])
        L.fill(bx(ell(c0[0], c0[1], r.uniform(10, 26), r.uniform(7, 18), n=8, lump=0.3, seed=i + k)),
               [PLUM, RUST, SKIN_D][i % 3], 0.18)

    # ---- vest (moss, patched, too big)
    vest = np.array([[-110, -300], [-40, -330], [60, -300], [150, -255], [158, -170], [150, -100], [90, -62],
                     [0, -58], [-90, -70], [-130, -150], [-140, -240]])
    L.fill(bx(vest), VEST, seed=K.seed_of(k, "vest"))
    patch = np.array([[60, -200], [110, -205], [115, -160], [62, -150]])
    L.fill(bx(patch), mix(VEST, PAL["brass"], 0.3), seed=K.seed_of(k, "patch"))
    L.contour(bx(patch), x.w(2), seed=K.seed_of(k, "patchc"), pieces=2)
    for i in range(4):  # stitch ticks
        a = patch[0] + (patch[1] - patch[0]) * (i + 0.5) / 4
        L.ink(bx(np.array([a + [0, -5], a + [1, 5]])), x.w(1.4), seed=K.seed_of(k, "st", i))
    # badge
    L.fill(bx(ell(10, -250, 15, 17, n=10, lump=0.05, seed=3)), PAL["brass"])
    L.contour(bx(ell(10, -250, 15, 17, n=10, lump=0.05, seed=3)), x.w(2), seed=K.seed_of(k, "badge"), pieces=1)
    L.contour(bx(vest), x.w(3.6), seed=K.seed_of(k, "vestc"), pieces=3)
    L.ink(bx(np.array([[10, -300], [20, -200], [5, -70]])), x.w(2.2), seed=K.seed_of(k, "vestseam"))
    # wrinkles across vest
    for i in range(3):
        y0 = -230 + 45 * i
        L.ink(bx(np.array([[-90, y0], [-50, y0 + 8], [-10, y0 + 2]])), x.w(1.6), RUST, 0.7, seed=K.seed_of(k, "vw", i))

    # two-tone light: shadow side (back/left) and cast shadow under the head
    shade = np.array([[-110, -300], [-40, -320], [-60, -230], [-40, -140], [0, -60], [-90, -70], [-130, -150], [-140, -240]])
    L.fill(bx(shade), PAL["slate"], 0.38, seed=K.seed_of(k, "shade"))
    under = np.array([[0, -300], [100, -290], [160, -262], [120, -238], [40, -250], [-20, -262]])
    L.fill(bx(under), PAL["slate"], 0.45, seed=K.seed_of(k, "under"))
    for i in range(int(7 * detail)):
        a = np.array([-120 + 9 * i, -250 + 14 * i])
        L.ink(bx(np.array([a, a + [24, -30]])), x.w(1.5), RUST, 0.7, seed=K.seed_of(k, "hat", i))

    # ---- arms
    def arm(sh, ang, bend, grip, s_):
        l1, l2 = 46, 44
        el = sh + l1 * np.array([math.cos(ang), math.sin(ang)])
        wr = el + l2 * np.array([math.cos(ang - bend), math.sin(ang - bend)])
        P = K.catmull_rom(bx(np.array([sh, el, wr])))
        L.items.append(("fill", K.poly_d(K.stroke_outline(P, np.linspace(x.w(36), x.w(28), len(P)))), PAL["skin"] if s_ == "r" else SKIN_D, 1.0))
        off = np.array([-math.sin(ang), math.cos(ang)]) * 16
        L.ink(bx(np.array([sh - off, el - off * 0.9, wr - off * 0.7])), x.w(2.8), seed=K.seed_of(k, s_, "a1"))
        L.ink(bx(np.array([sh + off, el + off * 0.9, wr + off * 0.7])), x.w(2.8), seed=K.seed_of(k, s_, "a2"))
        L.ink(bx(np.array([el - off * 0.4, el + [4, 0], el + off * 0.4])), x.w(1.3), RUST, 0.8, seed=K.seed_of(k, s_, "elb"))
        cuff = ell(sh[0], sh[1], 24, 21, n=9, lump=0.1, seed=K.seed_of(k, s_))
        L.fill(bx(cuff), VEST if s_ == "r" else VEST_D)
        L.contour(bx(cuff), x.w(3), seed=K.seed_of(k, s_, "cuff"), pieces=2)
        ha = ang - bend
        hand(L, bx, bx(wr)[0], math.atan2(math.sin(ha), math.cos(ha)) + (0 if not x.flip else 0), size=x.sc * 1.45,
             grip=grip, seed=K.seed_of(k, s_, "hand"))
        return el, wr

    # far arm first (drawn before head), near arm after head
    arm(np.array([-40, -270]), p["arm_l"][0], p["arm_l"][1], p["grip_l"], "l")

    # ---- head features (rotate about neck)
    hx = bx.sub(rot=p["head"], pivot=(60, -300), scale=1.22)
    _face(L, hx, p, k, detail, x.flip)

    el, wr = arm(np.array([70, -265]), p["arm_r"][0], p["arm_r"][1], p["grip_r"], "r")

    # body contour on top of fills (outer silhouette edges facing viewer)
    L.ink(bx(body[[11, 12, 13, 14]]), x.w(4.5), seed=K.seed_of(k, "bc1"))
    L.ink(bx(body[[14, 15, 0]]), x.w(4.0), seed=K.seed_of(k, "bc2"))

    joints = {"shoulder_r": (70, -265), "elbow_r": tuple(el), "wrist_r": tuple(wr)}
    out = {name: tuple(bx(np.array([v]))[0]) for name, v in joints.items()}
    hx = bx.sub(rot=p["head"], pivot=(60, -300), scale=1.22)
    out["face"] = tuple(hx(np.array([[230, -390]]))[0])
    out["face_r"] = 190 * x.sc
    out["hand_r"] = 45 * x.sc
    return out


def _face(L, hx, p, k, detail, flipped):
    # head lumps (forehead) over mantle
    head = np.array([[10, -470], [70, -500], [140, -490], [190, -450], [212, -395], [200, -340], [160, -300],
                     [90, -290], [30, -320], [0, -380], [-5, -430]])
    L.fill(hx(head), PAL["skin"], seed=K.seed_of(k, "head"))
    # jowl hanging over the collar
    jowl = np.array([[90, -300], [150, -295], [185, -320], [175, -280], [130, -262], [90, -270]])
    L.fill(hx(jowl), SKIN_D, 0.9)
    L.ink(hx(jowl[[1, 2, 3, 4, 5]]), hx.w(2.6), RUST, 0.9)
    L.ink(hx(head[[9, 10, 0, 1, 2, 3, 4]]), hx.w(4.6), seed=K.seed_of(k, "headc1"))
    L.ink(hx(np.array([[200, -330], [175, -300], [120, -285], [60, -292]])), hx.w(4.0), seed=K.seed_of(k, "headc2"))
    # skull-hugging wrinkles on forehead
    for i in range(int(4 * detail)):
        y = -462 + 12 * i
        L.ink(hx(np.array([[60 + 5 * i, y], [95, y - 6 + 3 * i], [135 - 3 * i, y + 2]])), hx.w(1.6), RUST, 0.75,
              seed=K.seed_of(k, "fw", i))

    _jaw(L, hx, p["mouth"], k, p.get("gold_teeth", False))
    # ---- snout: long bulbous veined, ends in a huge wet nose
    fl = p["snout_flare"]
    snout = np.array([[170, -420], [235, -415], [300, -395], [338, -372], [345, -345], [320, -330], [260, -330],
                      [205, -325], [175, -345]])
    L.fill(hx(snout), mix(PAL["skin"], RUST, 0.12), seed=K.seed_of(k, "snout"))
    L.contour(hx(snout), hx.w(4.2), seed=K.seed_of(k, "snoutc"), pieces=2)
    # veins
    r = K.rng(k, "veins")
    for i in range(int(6 * detail)):
        a = np.array([r.uniform(215, 300), r.uniform(-405, -345)])
        L.ink(hx(np.array([a, a + [r.uniform(8, 18), r.uniform(-6, 6)], a + [r.uniform(18, 30), r.uniform(-8, 8)]])),
              hx.w(1.5), RUST, 0.8, seed=K.seed_of(k, "vein", i))
    nose = ell(352, -365, 30 + 4 * fl, 27 + 3 * fl, n=12, lump=0.1, seed=k)
    L.fill(hx(nose), NOSE, seed=K.seed_of(k, "nose"))
    L.fill(hx(ell(343, -377, 9, 6, n=8)), BONEHI, 0.55)  # wet highlight
    L.contour(hx(nose), hx.w(4.5), seed=K.seed_of(k, "nosec"), pieces=2)
    L.fill(hx(ell(368, -352, 6 + 3 * fl, 4 + 2 * fl, n=8, rot=0.5)), INK, 0.9)  # nostril
    # stubble bristles on snout underside and chin
    r = K.rng(k, "stub")
    for i in range(int(22 * detail)):
        a = np.array([r.uniform(190, 320), r.uniform(-338, -322)])
        L.ink(hx(np.array([a, a + [r.uniform(-2, 3), r.uniform(5, 10)]])), hx.w(1.4), INK, 0.85, seed=K.seed_of(k, "sb", i))

    # ---- mouth under snout
    _upper_teeth(L, hx, p["mouth"], k, p.get("gold_teeth", False))

    # ---- eyes: tiny, clustered high near snout base, sunken, bloodshot
    for j, (ex, ey, er) in enumerate(((168, -428, 15), (196, -432, 13))):
        # socket shadow and stacked bags
        L.fill(hx(ell(ex, ey + 2, er + 9, er + 7, n=10, lump=0.08, seed=j)), mix(PLUM, SKIN_D, 0.3), 0.85)
        for b in range(3):
            L.ink(hx(arc(ex, ey + er + 2 + 7 * b, er + 3 - b, 6, 0.2, math.pi - 0.2, 7)), hx.w(1.8 - 0.3 * b),
                  PLUM if b else RUST, 0.85, seed=K.seed_of(k, "bag", j, b))
        st = p["eyes"]
        if st == "closed":
            L.ink(hx(arc(ex, ey - 2, er, er * 0.5, 0.15, math.pi - 0.15, 8)), hx.w(3.2), seed=K.seed_of(k, "lidc", j))
            for e_ in range(3):
                L.ink(hx(np.array([[ex - er + 5 + 8 * e_, ey + er * 0.4], [ex - er + 4 + 8 * e_, ey + er * 0.4 + 5]])),
                      hx.w(1.4), seed=K.seed_of(k, "lash", j, e_))
            continue
        open_ = {"open": 0.62, "squint": 0.28, "wide": 0.95}[st]
        sclera = ell(ex, ey, er, er * open_, n=12)
        L.fill(hx(sclera), mix(BONEHI, "#d9a090", 0.35))
        # capillaries
        rc = K.rng(k, "cap", j)
        for c_ in range(int(4 * detail)):
            a = rc.uniform(0, 2 * math.pi)
            s0 = np.array([ex + er * 0.95 * math.cos(a), ey + er * open_ * 0.9 * math.sin(a)])
            L.ink(hx(np.array([s0, s0 + (np.array([ex, ey]) - s0) * 0.45 + rc.uniform(-2, 2, 2)])), hx.w(1.0), "#9c2a1c", 0.85,
                  seed=K.seed_of(k, "capl", j, c_))
        px, py = p["pupil"]
        pc = np.array([ex + 4 + px * er * 0.45, ey + py * er * open_ * 0.4])
        L.fill(hx(ell(pc[0], pc[1], 4.5, 4.5 * min(1, open_ + 0.3), n=8)), mix(PAL["moss"], INK, 0.3))
        L.fill(hx(ell(pc[0], pc[1], 1.8, 1.8, n=6)), INK)
        # heavy plum upper lid
        lid = np.vstack([arc(ex, ey, er + 2, er * open_ + 2, math.pi + 0.05, 2 * math.pi - 0.05, 8),
                         arc(ex, ey - er * 0.25, er + 3, er * 0.55 + 4, -0.05, -math.pi + 0.05, 8)])
        L.fill(hx(lid), mix(PLUM, SKIN_D, 0.2), 0.95)
        L.ink(hx(arc(ex, ey, er + 2, er * open_ + 1, math.pi + 0.1, 2 * math.pi - 0.1, 8)), hx.w(3.0), seed=K.seed_of(k, "lid", j))
        L.ink(hx(arc(ex, ey, er, er * open_, 0.3, math.pi - 0.3, 6)), hx.w(1.6), seed=K.seed_of(k, "low", j))
    # brow: furrowed tufts
    L.ink(hx(np.array([[145, -452], [168, -462], [192, -458], [210, -450]])), hx.w(4.5), seed=K.seed_of(k, "brow"))
    # cap: oversized, patched, tilted, brass badge, brim to the right
    if p["cap"]:
        _cap(L, hx, k)
        # spines poking through the cap's back
        for i in range(5):
            b = np.array([-5 + 10 * i, -520 - 8 * i])
            L.ink(hx(np.array([b, b + [-18 + 3 * i, -26]])), hx.w(4), SPINE, 1.0, seed=K.seed_of(k, "capsp", i))


def _cap(L, hx, k):
    """Oversized patched cap with a brass badge, in head-local units."""
    crown = np.array([[-10, -505], [20, -560], [90, -590], [170, -572], [210, -530], [205, -490], [120, -478], [30, -485]])
    L.fill(hx(crown), CAP, seed=K.seed_of(k, "cap"))
    brim = np.array([[150, -500], [215, -505], [268, -488], [262, -472], [200, -476], [150, -482]])
    L.fill(hx(brim), mix(CAP, INK, 0.35), seed=K.seed_of(k, "brim"))
    L.contour(hx(crown), hx.w(3.8), seed=K.seed_of(k, "capc"), pieces=3)
    L.contour(hx(brim), hx.w(3.2), seed=K.seed_of(k, "brimc"), pieces=2)
    L.fill(hx(np.array([[40, -540], [75, -546], [72, -515], [42, -512]])), mix(CAP, PAL["skin"], 0.3))  # patch
    L.ink(hx(np.array([[40, -540], [75, -546], [72, -515]])), hx.w(1.5), seed=K.seed_of(k, "cappatch"))
    L.fill(hx(ell(150, -540, 12, 14, n=8, lump=0.06, seed=4)), PAL["brass"])
    L.contour(hx(ell(150, -540, 12, 14, n=8, lump=0.06, seed=4)), hx.w(1.8), seed=K.seed_of(k, "capb"), pieces=1)


def flying_cap(L, x, k=0):
    """The cap alone, knocked off and tumbling (x places head-local cap coords)."""
    _cap(L, x, k)


MOUTH_OPEN = {"closed": 0, "smirk": 0, "open": 30, "snarl": 22, "grin": 20, "O": 26}


def _jaw(L, hx, shape, k, gold_teeth=False):
    """Lower jaw under the snout, with the mouth cavity, tongue and lower teeth.
    Drawn before the snout so the snout overlaps the top of the mouth."""
    oh = MOUTH_OPEN[shape]
    tooth_c = PAL["brass"] if gold_teeth else TOOTH
    w0, w1 = (200, 312) if shape == "grin" else ((238, 290) if shape == "O" else (205, 300))
    jaw = np.array([[160, -352], [230, -340], [305, -336], [318, -322], [300 - 0.3 * oh, -300 + oh * 0.9],
                    [240, -288 + oh * 0.95], [185, -292 + oh * 0.6], [150, -315]])
    L.fill(hx(jaw), SKIN_D, seed=K.seed_of(k, "jaw"))
    # chin stubble
    r = K.rng(k, "chinstub")
    for i in range(18):
        a = np.array([r.uniform(180, 300), -300 + oh * 0.85 + r.uniform(-6, 8)])
        L.ink(hx(np.array([a, a + [r.uniform(-2, 2), r.uniform(5, 9)]])), hx.w(1.3), INK, 0.85, seed=K.seed_of(k, "cs", i))
    if oh > 0:
        cav = np.array([[w0, -334], [(w0 + w1) / 2, -336], [w1, -334 - (8 if shape == "grin" else 0)],
                        [w1 - 6, -334 + oh * 0.75], [(w0 + w1) / 2, -334 + oh], [w0 + 6, -334 + oh * 0.7]])
        L.fill(hx(cav), mix(INK, GUM, 0.3), seed=K.seed_of(k, "cav", shape))
        tongue = ell((w0 + w1) / 2 - 6, -334 + oh * 0.8, (w1 - w0) * 0.28, oh * 0.22, n=10)
        L.fill(hx(tongue), mix(GUM, "#c06a5a", 0.4), 0.95)
        lg = np.array([[w0 + 6, -334 + oh * 0.72], [w1 - 6, -334 + oh * 0.75], [w1 - 8, -334 + oh * 0.95],
                       [w0 + 8, -334 + oh * 0.92]])
        L.fill(hx(lg), GUM, 0.95)
        rt = K.rng(k, "lt", shape)
        for i in range(3 if shape != "O" else 1):
            tx = w0 + 16 + (w1 - w0 - 32) * i / 2 + rt.uniform(-3, 3)
            th = rt.uniform(6, 11)
            yb = -334 + oh * 0.8
            t = np.array([[tx - 4.5, yb], [tx + 4.5, yb + 1], [tx + 3 + rt.uniform(-2, 2), yb - th], [tx - 3, yb - th + 1]])
            L.fill(hx(t), tooth_c, smooth=False)
            L.ink(hx(t[[0, 3, 2, 1]]), hx.w(1.3), seed=K.seed_of(k, "ltooth", shape, i))
        L.contour(hx(cav), hx.w(3.6), seed=K.seed_of(k, "cavc", shape), pieces=2)
    else:
        L.ink(hx(np.array([[205, -330], [250, -326], [300, -330 - (8 if shape == "smirk" else 0)]])), hx.w(3.6),
              seed=K.seed_of(k, "lip"))
    L.ink(hx(jaw[[3, 4, 5, 6, 7]]), hx.w(4.0), seed=K.seed_of(k, "jawc"))
    L.ink(hx(np.array([[190, -300 + oh * 0.4], [220, -292 + oh * 0.8], [260, -292 + oh * 0.9]])), hx.w(1.8), RUST, 0.7,
          seed=K.seed_of(k, "jowlline"))


def _upper_teeth(L, hx, shape, k, gold_teeth=False):
    """Gums and crooked, plaque-crusted upper teeth hanging from the snout's underside."""
    oh = MOUTH_OPEN[shape]
    tooth_c = PAL["brass"] if gold_teeth else TOOTH
    w0, w1 = (200, 312) if shape == "grin" else ((238, 290) if shape == "O" else (205, 300))
    if oh == 0:
        for i, tx in enumerate((238, 266)):  # two snaggle teeth over the closed lip
            t = np.array([[tx, -334], [tx + 9, -333], [tx + 8, -320], [tx + 1, -321]])
            L.fill(hx(t), tooth_c, smooth=False)
            L.ink(hx(t[[0, 3, 2, 1]]), hx.w(1.5), seed=K.seed_of(k, "tc", i))
        return
    gum = np.array([[w0 + 2, -336], [w1 - 2, -336 - (8 if shape == "grin" else 0)], [w1 - 5, -326],
                    [(w0 + w1) / 2, -324], [w0 + 4, -327]])
    L.fill(hx(gum), GUM)
    r = K.rng(k, "teeth", shape)
    n = 6 if shape == "grin" else (2 if shape == "O" else 5)
    for i in range(n):
        tx = w0 + 9 + (w1 - w0 - 18) * i / max(1, n - 1)
        if shape != "grin" and r.random() < 0.2:
            r.random(); r.random(); r.random()
            continue
        tw, th, tilt = r.uniform(7, 12), r.uniform(9, 16), r.uniform(-3.5, 3.5)
        y0 = -328 - (6 * (tx - w0) / (w1 - w0) if shape == "grin" else 0)
        t = np.array([[tx - tw / 2, y0], [tx + tw / 2, y0], [tx + tw / 2 + tilt, y0 + th], [tx - tw / 2 + tilt, y0 + th * 0.85]])
        L.fill(hx(t), tooth_c, smooth=False)
        L.ink(hx(t[[0, 3, 2, 1]]), hx.w(1.4), seed=K.seed_of(k, "tooth", shape, i))
        if r.random() < 0.6:
            L.fill(hx(ell(tx + tilt / 2, y0 + 3, tw * 0.35, 2.2, n=6)), mix(tooth_c, RUST, 0.55), 0.75)


# ---------------------------------------------------------------- the driver (human, in a car window)
def driver(L: K.Layer, x: X, mood="smug", boil_seed=21, hand_on_horn=True):
    """Tall egg-shaped head, receding chin, thin pencil moustache, slicked comb-over, huge ear,
    sunglasses pushed up on the forehead. Very different silhouette from Kemal."""
    k = K.seed_of(boil_seed)
    skin = mix("#bfa6a2", PAL["skin"], 0.3)
    head = np.array([[-60, -40], [-75, -160], [-60, -270], [-10, -330], [60, -335], [105, -280], [118, -190],
                     [130, -120], [150, -95], [128, -70], [110, -40], [70, -5], [10, 5]])
    neck = np.array([[-30, 0], [-35, 70], [60, 80], [55, 0]])
    L.fill(x(neck), mix(skin, PAL["slate"], 0.25))
    L.fill(x(head), skin, seed=K.seed_of(k, "head"))
    # comb-over hair strands
    for i in range(7):
        L.ink(x(np.array([[-70 + 8 * i, -230 + 6 * i], [-10 + 6 * i, -320 + 3 * i], [80 - 2 * i, -300 + 5 * i]])), x.w(2.2),
              mix(INK, PAL["slate"], 0.3), seed=K.seed_of(k, "hair", i))
    # ear
    ear = ell(-55, -170, 26, 40, n=10, lump=0.12, seed=k)
    L.fill(x(ear), mix(skin, RUST, 0.15))
    L.contour(x(ear), x.w(3), seed=K.seed_of(k, "ear"), pieces=2)
    L.ink(x(arc(-55, -170, 13, 24, -1.2, 1.4, 6)), x.w(1.6), RUST, 0.8, seed=K.seed_of(k, "earin"))
    # sunglasses on forehead
    for gx in (40, 95):
        g = ell(gx, -255, 24, 14, n=10)
        L.fill(x(g), mix(INK, PAL["slate"], 0.3))
        L.contour(x(g), x.w(2.5), seed=K.seed_of(k, "gl", gx), pieces=1)
    L.ink(x(np.array([[64, -255], [71, -260]])), x.w(2.5), seed=K.seed_of(k, "bridge"))
    # eyes: wide-set bulging, irritated
    for j, (ex, ey) in enumerate(((50, -200), (100, -198))):
        e = ell(ex, ey, 15, 11, n=10)
        L.fill(x(e), mix(BONEHI, "#d9a090", 0.3))
        L.fill(x(ell(ex + 5, ey + 1, 3, 3, n=6)), INK)
        L.ink(x(arc(ex, ey, 16, 12, math.pi, 2 * math.pi, 8)), x.w(3), seed=K.seed_of(k, "dlid", j))
        L.ink(x(arc(ex, ey + 14, 14, 5, 0.2, math.pi - 0.2, 6)), x.w(1.6), PLUM, 0.85, seed=K.seed_of(k, "dbag", j))
    # long hooked nose
    nose = np.array([[78, -195], [120, -150], [150, -110], [135, -95], [105, -100]])
    L.fill(x(nose), mix(skin, RUST, 0.2))
    L.ink(x(nose[:4]), x.w(3.6), seed=K.seed_of(k, "dnose"))
    L.ink(x(np.array([[112, -103], [120, -100]])), x.w(2.5), seed=K.seed_of(k, "dnostril"))
    # pencil moustache and pursed mouth
    L.ink(x(np.array([[70, -80], [100, -86], [128, -80]])), x.w(3.2), seed=K.seed_of(k, "mous"))
    if mood == "smug":
        L.ink(x(np.array([[78, -66], [100, -62], [120, -70]])), x.w(3), seed=K.seed_of(k, "dmouth"))
    else:  # shock: small O
        m = ell(100, -60, 10, 13, n=8)
        L.fill(x(m), mix(INK, GUM, 0.3))
        L.contour(x(m), x.w(2.5), seed=K.seed_of(k, "dmo"), pieces=1)
    L.contour(x(head), x.w(4.5), seed=K.seed_of(k, "dhead"), pieces=3)
    # sweat drop + chin stubble
    r = K.rng(k, "dstub")
    for i in range(16):
        a = np.array([r.uniform(20, 110), r.uniform(-35, -10)])
        L.ink(x(np.array([a, a + [1, 5]])), x.w(1.3), INK, 0.8, seed=K.seed_of(k, "ds", i))
    # shirt collar
    col = np.array([[-50, 40], [10, 20], [70, 40], [80, 110], [-60, 110]])
    L.fill(x(col), mix(PAL["slate"], PAL["paper"], 0.25))
    L.contour(x(col), x.w(3), seed=K.seed_of(k, "dcol"), pieces=2)

