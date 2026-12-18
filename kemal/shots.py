"""Shot list, timing and per-shot staging for 'Diken Kemal'.

Every shot is a function stage(st, t) that draws into a Stage (world canvas in design units)
and returns the camera (cx, cy, zoom, roll_deg). t is the shot-local time on the 30 fps clock.
Character poses step on twos (15 fps); the boil state steps every 2 frames from the edit clock.
"""
from __future__ import annotations

import math

import numpy as np

import anim_kit as K
from anim_kit import INK, RUST, mix
from kemal import cast as C
from kemal import props as P
from kemal.cast import PAL, PLUM, BONEHI, ell, arc

FPS = 30
WW, WH = 1200, 2130          # world canvas (design units); view is 1080x1920
VW, VH = 1080, 1920


# ---------------------------------------------------------------- shot table
# id, duration (s), narration (exact words spoken in this shot), caption highlight words, kind
SHOTS = [
    ("S01", 2.6, "Burası… babanın malı mı?", {"babanın"}, "kemal_line"),
    ("S02", 1.2, "", set(), "burst"),
    ("S03", 2.6, "Diken Kemal. AVM'nin eksi dördüncü katında", {"eksi", "dördüncü"}, "wide"),
    ("S04", 1.5, "otopark bekçisi.", {"bekçisi."}, "medium"),
    ("S05", 1.7, "Boyu yirmi santim.", {"yirmi", "santim."}, "insert"),
    ("S06", 2.6, "Sabrı… daha da kısa.", {"kısa."}, "freeze"),
    ("S07", 2.8, "Kuralları basit. Engelli yerine park eden…", {"Engelli"}, "insert"),
    ("S08", 2.2, "İki şeride birden park eden…", {"İki", "şeride"}, "topdown"),
    ("S09", 1.9, "Kemal'e korna çalan…", {"korna"}, "driver"),
    ("S10", 2.2, "Kemal yaklaşır. Koklar.", {"Koklar."}, "action"),
    ("S11", 1.9, "Sırtını lastiğe dayar.", {"lastiğe"}, "action"),
    ("S12", 1.5, "", set(), "montage"),
    ("S13", 2.1, "Ayda üç yüz lastik.", {"üç", "yüz"}, "pile"),
    ("S14", 2.2, "Sonra Kemal bir şey fark eder.", {"fark"}, "reaction"),
    ("S15", 2.3, "Patlak lastik… müşteri demek.", {"müşteri"}, "insert"),
    ("S16", 3.0, "Otoparkın çıkışına bir dükkân açar: Kemal Lastik.", {"Kemal", "Lastik."}, "shop"),
    ("S17", 2.9, "Engelli yerine park edene… yüzde yirmi indirim.", {"indirim."}, "sign"),
    ("S18", 1.6, "", set(), "grossup1"),
    ("S19", 1.5, "Kemal zengin olur.", {"zengin"}, "money"),
    ("S20", 2.5, "Dikenlerinin ucuna altın kaplama yaptırır.", {"altın"}, "gold"),
    ("S21", 2.8, "Altın parlar. Ama… delmez.", {"delmez."}, "freeze"),
    ("S22", 2.2, "Bir sabah dükkânın önünde durur.", {"sabah"}, "shop"),
    ("S23", 2.7, "Kemal Lastik kamyonetinden yeni lastikler iner.", {"kamyonetinden"}, "van"),
    ("S24", 3.0, "Derin bir nefes alır. Mis gibi kauçuk.", {"kauçuk."}, "bliss"),
    ("S25", 3.9, "Arkasından bir ses gelir: geri vites.", {"geri", "vites."}, "wide"),
    ("S27", 0.2, "", set(), "hold"),
    ("S28", 1.5, "", set(), "grossup2"),
    ("S29", 1.9, "Ertesi gün dükkânda yeni bir tabela:", {"tabela:"}, "shop"),
    ("S30", 2.3, "Kemal Lastik — yeni yönetim.", {"yeni", "yönetim."}, "sign"),
    ("S31", 2.6, "Lastik… kimseyi affetmez.", {"affetmez."}, "final"),
]


def frames(d):
    return int(round(d * FPS))


def edit_table():
    """[(id, start_frame, n_frames, narration, highlights, kind)] on one cumulative clock."""
    out, f = [], 0
    for sid, d, txt, hl, kind in SHOTS:
        n = frames(d)
        out.append((sid, f, n, txt, hl, kind))
        f += n
    return out


def total_frames():
    t = edit_table()
    return t[-1][1] + t[-1][2]


# ---------------------------------------------------------------- word timing (no voiceover yet)
def syllables(w):
    return max(1, sum(ch in "aeıioöuüâîûAEIİOÖUÜ" for ch in w))


SPEECH_END = {"S25": 2.5}


def word_times():
    """Proportional-syllable fallback (PROMPT.md) until a voiceover exists: each shot's words are
    spread over its speech window, with extra time after '…' for the deadpan pause."""
    out = []
    for sid, f0, n, txt, hl, kind in edit_table():
        if not txt:
            continue
        words = txt.split()
        start = f0 / FPS + 0.15
        end = (f0 + n) / FPS - (0.75 if kind == "freeze" else 0.25)
        if sid in SPEECH_END:   # narration finishes before the action at the end of the shot
            end = f0 / FPS + SPEECH_END[sid]
        weights = [syllables(w) + (2.2 if "…" in w else 0) + (1.0 if w.endswith(".") else 0) for w in words]
        tot = sum(weights)
        t = start
        for w, wt in zip(words, weights):
            dur = (end - start) * wt / tot
            out.append((sid, w, t, t + dur, w in hl))
            t += dur
    return out


def caption_chunks():
    """Group words into 1-3 word chunks (break on punctuation and on highlighted words)."""
    chunks, cur = [], []
    for sid, w, t0, t1, hl in word_times():
        if cur and (cur[-1][0] != sid or len(cur) == 3 or cur[-1][1].endswith(("…", ".", ":")) or (hl and not cur[-1][4])):
            chunks.append(cur)
            cur = []
        cur.append((sid, w, t0, t1, hl))
    if cur:
        chunks.append(cur)
    return [(c[0][0], [x[1] for x in c], c[0][2], c[-1][3], {x[1] for x in c if x[4]}) for c in chunks]


# ---------------------------------------------------------------- stage
class Stage:
    def __init__(self, sid, s, k, boil_on=True, W=WW, H=WH):
        self.sid, self.s, self.k, self.boil_on, self.W, self.H = sid, s, k, boil_on, W, H
        key = ("paper", W, H, s)
        if key not in K._cache:
            p = K.paper_texture((int(H * s), int(W * s)), seed=3, s=s, base=PAL["paper"])
            K._cache[key] = np.dstack([p, np.ones(p.shape[:2])]).astype(np.float32)
        self.world = K._cache[key].copy()
        self.boxes = []
        self.rig = []

    def layer(self, seed):
        return K.Layer(self.W, self.H, seed=K.seed_of(self.sid, seed), boil=self.k, boil_on=self.boil_on)

    def static(self, name, draw, wash=1.0, stains=(), opacity=1.0):
        key = ("static", self.sid, name, self.k if self.boil_on else -1, self.s)
        if key not in K._cache:
            L = self.layer(name)
            draw(L)
            K._cache[key] = K.render_layer(L, self.s, wash_strength=wash, stains=stains)
        K.over(self.world, K._cache[key], 0, 0, opacity)

    def dyn(self, name, draw, wash=1.0, opacity=1.0):
        L = self.layer(name)
        res = draw(L)
        K.over(self.world, K.render_layer(L, self.s, wash_strength=wash), 0, 0, opacity)
        return res

    def light(self, a, b, warm=0.14, cold=0.36):
        def d(L):
            P.light_split(L, self.W, self.H, a, b, warm_op=warm, cold_op=cold)
        key = ("light", self.sid, tuple(a), tuple(b), self.s, warm, cold)
        if key not in K._cache:
            L = K.Layer(self.W, self.H, seed=1, boil_on=False)
            d(L)
            K._cache[key] = K.rasterize(L.svg(self.s))
        lt = K._cache[key]
        K.over(self.world, lt)

    def protect(self, kind, cx, cy, r):
        self.boxes.append((kind, cx - r, cy - r, 2 * r, 2 * r))


def twos(t):
    """Quantise time to 15 fps steps for character acting (on twos)."""
    return math.floor(t * FPS / 2) * 2 / FPS


def ease(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def cam_default(t, dur, cx=WW / 2, cy=WH / 2, z0=1.0, z1=1.04, phase=0.0, tilt=1.2):
    u = t / max(dur, 1e-6)
    z = z0 + (z1 - z0) * ease(u)
    roll = tilt * math.sin(0.9 * t + phase) * 0.8
    return cx, cy, z, roll


def talk(t, word_spans, seed=0):
    """Mouth on twos from word timing: open on vowel beats, closed between words."""
    tq = twos(t)
    for (a, b) in word_spans:
        if a <= tq < b:
            ph = int((tq - a) * 15) % 3
            return ["open", "snarl", "closed"][ph] if (b - a) > 0.2 else "open"
    return "closed"


def spans_for(sid, t0_shot):
    return [(a - t0_shot, b - t0_shot) for s_, w, a, b, h in word_times() if s_ == sid]


# ---------------------------------------------------------------- reusable sub-scenes
def bg_parking_close(L, ground, seed=0):
    """Wheel-height background: a strip of floor and the dark underside of the parked row."""
    W, H = WW, WH
    L.fill(np.array([[0, 0], [W, 0], [W, ground - 380], [0, ground - 360]]), mix(P.CONCRETE, PAL["slate"], 0.45), smooth=False)
    for i in range(3):
        x0 = -100 + 520 * i
        L.fill(np.array([[x0, ground - 600], [x0 + 420, ground - 600], [x0 + 420, ground - 380], [x0, ground - 380]]),
               mix(INK, PAL["slate"], 0.3), 0.6, smooth=False)
    L.fill(np.array([[0, ground - 380], [W, ground - 360], [W, H], [0, H]]), P.CONCRETE, smooth=False)
    r = K.rng(seed, "bgpc")
    for i in range(8):
        c0 = np.array([r.uniform(0, W), r.uniform(ground - 300, H)])
        L.fill(ell(c0[0], c0[1], r.uniform(60, 180), r.uniform(10, 30), n=12, lump=0.3, seed=i), mix(INK, PAL["slate"], 0.4), 0.22)
    L.ink(np.array([[0, ground - 360], [W / 2, ground - 372], [W, ground - 362]]), 3.5, seed=K.seed_of(seed, "hz"))
    # pillar foot and a drain grate
    L.fill(np.array([[880, 0], [1050, 0], [1056, ground - 330], [874, ground - 330]]), mix(P.CONCRETE, BONEHI, 0.15), smooth=False)
    L.ink(np.array([[880, 0], [874, ground - 330]]), 4, seed=K.seed_of(seed, "pl"))
    L.ink(np.array([[1050, 0], [1056, ground - 330]]), 4, seed=K.seed_of(seed, "pr"))
    L.items.append(("label", "-4", 965, ground - 900, 170, mix(INK, PAL["slate"], 0.2)))
    for i in range(6):
        y = ground + 120 + i * 14
        L.ink(np.array([[200, y], [420, y + 4]]), 3, mix(INK, PAL["slate"], 0.3), 0.9, seed=K.seed_of(seed, "gr", i))


def drips(L, t, xs, top, bottom, seed=0):
    """Living background: water drops falling from the ceiling pipe on a fixed schedule."""
    for i, x in enumerate(xs):
        period = 1.3 + 0.4 * i
        ph = ((t + 0.37 * i) % period) / period
        y = top + (bottom - top) * ph ** 2
        L.fill(ell(x, y, 5, 9, n=8), mix(BONEHI, PAL["slate"], 0.3), 0.85)
        L.ink(arc(x, y, 5, 9, 0.2, 2.6, 6), 1.6, seed=K.seed_of(seed, "dr", i))


def rat(L, x, y, t, sc=1.0, flip=False, seed=0):
    """A scuttling rat: hunched body, long tail, legs stepping on twos."""
    X = C.X(x, y, sc, flip=flip)
    step = int(t * 15) % 2
    body = ell(0, -30, 60, 28, n=12, lump=0.08, seed=seed)
    L.fill(X(body), mix(PAL["slate"], PAL["paper"], 0.2))
    L.fill(X(ell(62, -36, 26, 18, n=10)), mix(PAL["slate"], PAL["paper"], 0.25))
    L.fill(X(ell(48, -56, 10, 12, n=8)), mix(PLUM, PAL["paper"], 0.3))
    L.contour(X(body), 3 * sc, pieces=2, seed=K.seed_of(seed, "rb"))
    L.contour(X(ell(62, -36, 26, 18, n=10)), 3 * sc, pieces=2, seed=K.seed_of(seed, "rh"))
    L.fill(X(ell(74, -40, 3, 3, n=6)), INK)
    L.ink(X(np.array([[-58, -24], [-120, -10], [-170, -30], [-200, -16]])), 3 * sc, mix(PLUM, PAL["paper"], 0.2), 1.0,
          seed=K.seed_of(seed, "tail"))
    for j, lx in enumerate((-30, 30)):
        sw = 8 if (j + step) % 2 else -8
        L.ink(X(np.array([[lx, -8], [lx + sw, 6]])), 3 * sc, seed=K.seed_of(seed, "leg", j))
    for j in range(4):
        L.ink(X(np.array([[86, -36 + 3 * j], [110, -40 + 6 * j]])), 1.2 * sc, seed=K.seed_of(seed, "wh", j))


def shoe(L, x, ground, sc=1.0, seed=0):
    """A passing shopper's grubby sneaker, huge next to Kemal."""
    X = C.X(x, ground, sc)
    sole = np.array([[-260, 0], [300, 0], [330, -30], [-270, -34]])
    upper = np.array([[-250, -34], [-240, -170], [-150, -260], [-20, -270], [60, -200], [200, -120], [320, -60], [330, -30]])
    L.fill(X(upper), mix(BONEHI, PAL["paper"], 0.5), seed=K.seed_of(seed, "up"))
    L.fill(X(sole), mix(PAL["slate"], PAL["paper"], 0.5), smooth=False)
    for i in range(5):
        L.ink(X(np.array([[-40 + 30 * i, -250 + 18 * i], [10 + 30 * i, -240 + 22 * i]])), 4 * sc, seed=K.seed_of(seed, "lace", i))
    L.contour(X(upper), 5 * sc, pieces=3, seed=K.seed_of(seed, "uc"))
    L.contour(X(sole), 4 * sc, pieces=2, seed=K.seed_of(seed, "sc"))
    r = K.rng(seed, "mud")
    for i in range(6):
        L.fill(X(ell(r.uniform(-200, 250), r.uniform(-120, -40), r.uniform(15, 40), r.uniform(8, 20), n=8, lump=0.4, seed=i)),
               mix(RUST, INK, 0.3), 0.4)


def sign_board(L, cx, cy, w, h, lines, seed=0, color=None, text_color=BONEHI, rot=0.0):
    """Hand-painted board with one or more lines of lettering (labels)."""
    color = color or mix(PAL["moss"], INK, 0.25)
    board = ell(0, 0, 1, 1, n=4)  # placeholder to keep import use
    pts = np.array([[cx - w / 2, cy - h / 2 + 8], [cx + w / 2, cy - h / 2 - 6], [cx + w / 2 + 6, cy + h / 2], [cx - w / 2 - 4, cy + h / 2 + 4]])
    L.fill(pts, color, smooth=False)
    for i in range(4):  # nail heads + grain
        L.fill(ell(pts[i][0] + (20 if i in (0, 3) else -20), pts[i][1] + (20 if i < 2 else -20), 6, 6, n=6), mix(PAL["slate"], INK, 0.3))
    r = K.rng(seed, "grain")
    for i in range(6):
        y = cy - h / 2 + h * (i + 0.5) / 6
        L.ink(np.array([[cx - w / 2 + 20, y], [cx, y + r.uniform(-4, 4)], [cx + w / 2 - 20, y + r.uniform(-4, 4)]]), 1.6,
              mix(color, INK, 0.4), 0.5, seed=K.seed_of(seed, "g", i))
    L.contour(pts, 5, pieces=3, seed=K.seed_of(seed, "bc"))
    n = len(lines)
    for i, (txt, size, col) in enumerate(lines):
        L.items.append(("label", txt, cx, cy - h / 2 + h * (i + 0.5) / n, size, col or text_color, rot))


def money_stack(L, x, ground, n, seed=0, sc=1.0):
    r = K.rng(seed, "money")
    for i in range(n):
        y = ground - i * 26 * sc
        dx = r.uniform(-10, 10) * sc
        note = np.array([[x - 120 * sc + dx, y - 26 * sc], [x + 120 * sc + dx, y - 26 * sc], [x + 122 * sc + dx, y], [x - 118 * sc + dx, y]])
        L.fill(note, mix(PAL["moss"], BONEHI, 0.35), smooth=False)
        L.ink(note[[0, 1]], 2 * sc, seed=K.seed_of(seed, "n", i))
        L.ink(note[[3, 2]], 2.5 * sc, seed=K.seed_of(seed, "m", i))
        L.fill(ell(x + dx, y - 13 * sc, 18 * sc, 9 * sc, n=8), mix(PAL["moss"], INK, 0.2), 0.6)
    L.ink(np.array([[x - 120 * sc, ground], [x - 124 * sc, ground - n * 26 * sc]]), 3 * sc, seed=K.seed_of(seed, "ls"))
    L.ink(np.array([[x + 122 * sc, ground], [x + 118 * sc, ground - n * 26 * sc]]), 3 * sc, seed=K.seed_of(seed, "rs"))


def topdown_car(L, cx, cy, w, h, color, seed=0, rot=0.0):
    k = K.seed_of(seed, "tdc")
    X = C.X(cx, cy, 1.0, rot=rot)
    body = np.array([[-w / 2, -h / 2 + 60], [-w / 2 + 40, -h / 2], [w / 2 - 40, -h / 2], [w / 2, -h / 2 + 60], [w / 2, h / 2 - 50],
                     [w / 2 - 50, h / 2], [-w / 2 + 50, h / 2], [-w / 2, h / 2 - 50]])
    L.fill(X(body), color, seed=K.seed_of(k, "b"))
    ws = np.array([[-w / 2 + 40, -h / 2 + 150], [w / 2 - 40, -h / 2 + 150], [w / 2 - 60, -h / 2 + 290], [-w / 2 + 60, -h / 2 + 290]])
    L.fill(X(ws), mix(PAL["slate"], BONEHI, 0.3))
    rw = np.array([[-w / 2 + 50, h / 2 - 210], [w / 2 - 50, h / 2 - 210], [w / 2 - 40, h / 2 - 120], [-w / 2 + 40, h / 2 - 120]])
    L.fill(X(rw), mix(PAL["slate"], BONEHI, 0.25))
    L.contour(X(ws), 3.5, pieces=2, seed=K.seed_of(k, "ws"))
    L.contour(X(rw), 3.5, pieces=2, seed=K.seed_of(k, "rw"))
    L.contour(X(body), 5, pieces=3, seed=K.seed_of(k, "bc"))
    for sx in (-1, 1):
        for sy in (-1, 1):
            L.fill(X(np.array([[sx * w / 2 - 14, sy * h * 0.32 - 50], [sx * w / 2 + 14, sy * h * 0.32 - 50],
                               [sx * w / 2 + 14, sy * h * 0.32 + 50], [sx * w / 2 - 14, sy * h * 0.32 + 50]])), P.RUBBER, smooth=False)
    r = K.rng(k, "rust")
    for i in range(6):
        L.fill(X(ell(r.uniform(-w / 2, w / 2), r.uniform(-h / 2, h / 2), r.uniform(20, 50), r.uniform(10, 30), n=8, lump=0.4, seed=i)),
               RUST, 0.35)


# ---------------------------------------------------------------- shots
def s01(st, t, dur):
    ground = 1760
    st.static("bg", lambda L: bg_parking_close(L, ground, 1), stains=[(180, 380, 140, 11, 0.2)])

    def car(L):
        P.car_side(L, -700, ground, [-120], 760, color=P.CAR_BODY, length=1050, seed=3, sc=1.6)
        # quills sinking into the rubber: small dents where the back presses
        for i in range(7):
            y = ground - 520 + i * 62
            L.ink(np.array([[560, y], [600, y + 10]]), 4, mix(INK, P.RUBBER, 0.2), 0.9, seed=K.seed_of("dent", i))
    st.static("car", car)
    sp = spans_for("S01", edit_start("S01") / FPS)
    tq = twos(t)
    pose = dict(lean=-0.12, mouth=talk(t, sp), eyes="squint", pupil=(0.6, 0.2), spines=1.25, arm_r=(0.1, -0.9),
                grip_r="fist", arm_l=(0.3, -0.7), grip_l="fist", breath=math.sin(tq * 6), snout_flare=0.5 + 0.5 * math.sin(tq * 9))
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(760, ground, 0.95), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.protect("hand", *j["wrist_r"], j["hand_r"])
    def fx(L):
        drips(L, t, [300, 520], 120, ground - 400, seed=1)
    st.dyn("fx", fx)
    st.light((1200, 300), (300, 2130), warm=0.16, cold=0.34)
    return cam_default(t, dur, 640, 1180, 1.0, 1.08, 0.3)


def s02(st, t, dur):
    ground = 1650
    st.static("bg", lambda L: bg_parking_close(L, ground, 2))
    burst = t >= 4 / FPS
    u = max(0, t - 4 / FPS)

    def car(L):
        P.car_side(L, -500, ground, [250], 480, color=P.CAR_BODY, length=1500, seed=4, sc=1.2,
                   flat_wheel=1.0 if burst else 0.0, sag=60 if burst else 0)
        if burst:
            P.shred(L, 250, ground - 300, 480, seed=K.seed_of("sh02", int(u * 15)), spread=0.5 + 2 * min(1, u * 3), sc=1.6)
            # dust puff
            for i in range(6):
                c0 = np.array([700 + 60 * i * (0.5 + u), ground - 30 - 40 * math.sin(i)])
                L.fill(ell(c0[0], c0[1], 60 + 140 * min(1, u * 2), 30 + 50 * min(1, u * 2), n=10, lump=0.3, seed=i),
                       mix(P.CONCRETE, BONEHI, 0.3), 0.5 * max(0, 1 - u))
    st.dyn("car", car)
    pose = dict(lean=0.25 if burst else -0.1, mouth="O" if burst else "snarl", eyes="wide" if burst else "squint",
                spines=1.6 if burst else 1.2, arm_r=(-0.6, 0.2), arm_l=(-0.4, 0.3), grip_r="open", grip_l="open")
    kx = 820 + (90 * min(1, u * 4) if burst else 0)
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(kx, ground - (40 * math.sin(min(1, u * 3) * math.pi) if burst else 0), 0.55), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.light((1200, 200), (200, 2130))
    shake = (8 * math.sin(t * 90) * max(0, 1 - u * 2.5)) if burst else 0
    cx, cy, z, r = cam_default(t, dur, 600 + shake, 1300 + shake * 0.6, 1.08 if burst and u < 3 / FPS else 1.0, 1.02, 1.0)
    return cx, cy, z, r


def s03(st, t, dur):
    def bg(L):
        P.parking_floor(L, WW, WH, horizon=980, lines=(40, 600, 1160), pillar_x=230, seed=5)
        P.car_side(L, 560, 1640, [720, 1120], 150, color=P.CAR2, length=760, seed=5)
        P.car_side(L, -500, 1700, [-40], 160, color=P.CAR_BODY, length=560, seed=6)
    st.static("bg", bg, stains=[(900, 420, 130, 3, 0.22), (180, 1500, 90, 4, 0.15)])

    def fx(L):
        drips(L, t, [520, 860], 260, 1600, seed=3)
        rat(L, 1250 - 260 * t, 1210, t, sc=0.6, flip=True, seed=7)
    st.dyn("fx", fx)
    pose = dict(mouth="closed", eyes="open", arm_r=(1.3, 0.2), arm_l=(1.4, 0.2))
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(470, 1760, 0.3), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.light((1200, 600), (0, 1500), warm=0.12, cold=0.3)
    return cam_default(t, dur, 600, 1060, 1.0, 1.05, 2.0)


def s04(st, t, dur):
    ground = 1700

    def bg(L):
        bg_parking_close(L, ground, 4)
        # a traffic cone, his 'post'
        cone = np.array([[300, ground], [520, ground], [440, ground - 420], [380, ground - 420]])
        L.fill(cone, mix("#b85a2a", PAL["brass"], 0.3))
        for i in range(2):
            y = ground - 140 - 140 * i
            L.fill(np.array([[330 + 20 * i, y], [490 - 20 * i, y], [480 - 20 * i, y - 50], [340 + 20 * i, y - 50]]), BONEHI, 0.9, smooth=False)
        L.contour(cone, 4, pieces=2, seed=K.seed_of("cone"))
        L.fill(np.array([[260, ground], [560, ground], [560, ground + 30], [260, ground + 30]]), mix(INK, PAL["slate"], 0.3), smooth=False)
    st.static("bg", bg)
    tq = twos(t)
    pose = dict(mouth="closed", eyes="squint", pupil=(-0.3, 0.0), arm_r=(1.9, -0.2), arm_l=(1.9, -0.2), head=-0.06,
                breath=math.sin(tq * 5))
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(700, ground, 0.75), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.light((1200, 0), (100, 2130), warm=0.14, cold=0.3)
    return cam_default(t, dur, 620, 1300, 1.03, 1.07, 3.0)


def s05(st, t, dur):
    ground = 1640

    def bg(L):
        bg_parking_close(L, ground, 5)
        # tape-measure stripe painted on the pillar
        L.fill(np.array([[800, ground - 900], [860, ground - 900], [860, ground], [800, ground]]), mix(PAL["brass"], BONEHI, 0.3), smooth=False)
        for i in range(0, 46):
            y = ground - i * 20
            L.ink(np.array([[800, y], [830 if i % 5 else 850, y]]), 2.2 if i % 5 else 3.2, seed=K.seed_of("tick", i))
        L.items.append(("label", "20", 740, ground - 200 * 1.9, 70, INK))
        L.ink(np.array([[760, ground - 380], [800, ground - 382]]), 4, RUST, 1.0, seed=K.seed_of("mark"))
    st.static("bg", bg)
    u = t / dur
    st.dyn("shoe", lambda L: shoe(L, -200 + 300 * ease(u), ground, sc=1.15, seed=5))
    pose = dict(mouth="closed", eyes="open", pupil=(0.5, -0.6), arm_r=(1.4, 0.1), arm_l=(1.5, 0.1), head=-0.1)
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(640, ground, 0.62), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.light((1200, 300), (0, 1800), warm=0.14, cold=0.32)
    return cam_default(t, dur, 600, 1250, 1.0, 1.03, 4.0)


def s06(st, t, dur):
    """MCU face; deadpan freeze after 'kısa.' (pose holds, only the boil moves)."""
    def bg(L):
        L.fill(np.array([[0, 0], [WW, 0], [WW, WH], [0, WH]]), mix(P.CONCRETE, PAL["slate"], 0.5), smooth=False)
        for i in range(3):
            L.fill(np.array([[i * 420 + 80, 0], [i * 420 + 160, 0], [i * 420 + 180, WH], [i * 420 + 60, WH]]), mix(PAL["slate"], INK, 0.2), 0.3,
                   smooth=False)
    st.static("bg", bg, stains=[(250, 500, 160, 6, 0.2)])
    sp = spans_for("S06", edit_start("S06") / FPS)
    freeze = t > dur - 0.75
    pose = dict(mouth="closed" if freeze else talk(t, sp), eyes="squint", pupil=(0.2, 0.1), arm_r=(1.5, 0.2), arm_l=(1.5, 0.2))
    if freeze:
        pose["mouth"] = "closed"
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(110, 1700, 1.85), pose))
    st.protect("face", *j["face"], j["face_r"] * 0.8)
    st.light((1200, 700), (400, 2130), warm=0.12, cold=0.38)
    cx, cy, z, r = cam_default(t, dur, 640, 1000, 1.0, 1.0 if freeze else 1.06, 5.0, tilt=0.8)
    if freeze:  # the camera freezes too: only the boil keeps the frame alive
        cx, cy, z, r = cam_default(dur - 0.75, dur, 640, 1000, 1.0, 1.06, 5.0, tilt=0.8)
    return cx, cy, z, r


def s07(st, t, dur):
    def bg(L):
        P.parking_floor(L, WW, WH, horizon=820, lines=(80, 1100), disabled_at=(560, 1780, 230), seed=7, tubes=True)
        P.car_side(L, 60, 1520, [300, 900], 190, color=P.CAR2, length=1100, seed=8)
        # the blue-slate disabled sign on a post, with the car parked right in front of it
        L.fill(np.array([[1020, 500], [1040, 500], [1044, 1300], [1022, 1300]]), mix(PAL["slate"], INK, 0.2), smooth=False)
        sign_board(L, 1030, 560, 190, 190, [("♿", 110, BONEHI)], seed=71, color=PAL["slate"])
    st.static("bg", bg, stains=[(300, 300, 120, 8, 0.2)])

    def fx(L):
        drips(L, t, [420], 200, 1400, seed=7)
    st.dyn("fx", fx)
    u = t / dur
    pose = dict(mouth="closed", eyes="squint", pupil=(-0.7, 0), arm_r=(1.8, -0.3), arm_l=(1.8, -0.3), head=0.05)
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(1000, 1900, 0.35, flip=True), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.light((0, 400), (1200, 1700), warm=0.12, cold=0.3)
    return cam_default(t, dur, 600, 1080, 1.0, 1.04, 6.0)


def s08(st, t, dur):
    """High angle: one car straddling two bays; Kemal a tiny spiky dot glaring."""
    def bg(L):
        L.fill(np.array([[0, 0], [WW, 0], [WW, WH], [0, WH]]), P.CONCRETE, smooth=False)
        r = K.rng("s08")
        for i in range(12):
            c0 = r.uniform([0, 0], [WW, WH])
            L.fill(ell(c0[0], c0[1], r.uniform(60, 160), r.uniform(30, 90), n=12, lump=0.3, seed=i), mix(INK, PAL["slate"], 0.4), 0.2)
        for x in (120, 600, 1080):
            L.fill(np.array([[x - 14, 0], [x + 14, 0], [x + 12, WH], [x - 12, WH]]), P.LINE_PAINT, 0.85, smooth=False)
        L.fill(np.array([[0, 300], [WW, 300], [WW, 326], [0, 326]]), P.LINE_PAINT, 0.85, smooth=False)
        topdown_car(L, 600, 1020, 420, 900, P.CAR_BODY, seed=81, rot=0.08)
        topdown_car(L, -80, 1100, 400, 860, P.CAR2, seed=82)
    st.static("bg", bg, stains=[(950, 1700, 120, 9, 0.2)])

    def k(L):
        # Kemal from above: a spiky ball with a cap
        X = C.X(880, 1600, 1.0)
        r = K.rng("tdk")
        for i in range(40):
            a = 2 * math.pi * i / 40
            L.ink(X(np.array([[0, 0], [110 * math.cos(a), 110 * math.sin(a)]])), 4, C.SPINE, 1.0, seed=K.seed_of("tds", i))
        L.fill(X(ell(0, 0, 70, 60, n=10)), C.SPINE)
        L.fill(X(ell(30, 0, 46, 40, n=10)), C.CAP)
        L.fill(X(ell(90, 0, 40, 20, n=8)), mix(PAL["skin"], RUST, 0.12))
        L.fill(X(ell(130, 0, 14, 12, n=8)), C.NOSE)
        L.contour(X(ell(30, 0, 46, 40, n=10)), 3, pieces=2, seed=K.seed_of("tdcap"))
    st.dyn("kemal", k)
    st.protect("face", 930, 1600, 130)
    st.light((0, 0), (1200, 2130), warm=0.1, cold=0.25)
    return cam_default(t, dur, 600, 1080, 1.0, 1.06, 7.0)


def s09(st, t, dur):
    """Driver leaning on the horn through the side window; Kemal tiny below, looking up."""
    def bg(L):
        L.fill(np.array([[0, 0], [WW, 0], [WW, WH], [0, WH]]), mix(P.CONCRETE, PAL["slate"], 0.4), smooth=False)
        # door panel and window frame of a mustard car
        L.fill(np.array([[0, 300], [WW, 260], [WW, 1700], [0, 1700]]), P.CAR2, smooth=False)
        L.fill(np.array([[80, 380], [1080, 340], [1060, 1060], [100, 1080]]), mix(INK, PAL["slate"], 0.35), smooth=False)
        L.contour(np.array([[80, 380], [1080, 340], [1060, 1060], [100, 1080]]), 6, pieces=3, seed=K.seed_of("win"))
        L.ink(np.array([[0, 1300], [WW, 1290]]), 4, seed=K.seed_of("crease"))
        r = K.rng("s09")
        for i in range(7):
            L.fill(ell(r.uniform(0, WW), r.uniform(1150, 1650), r.uniform(20, 60), r.uniform(10, 30), n=8, lump=0.4, seed=i), RUST, 0.4)
        # wheel and floor
        L.fill(np.array([[0, 1700], [WW, 1700], [WW, WH], [0, WH]]), P.CONCRETE, smooth=False)
        P.tyre(L, 900, 1700, 330, seed=91, sc=1.3)
    st.static("bg", bg)
    tq = twos(t)
    honk = (int(tq * 6) % 2 == 0)

    def drv(L):
        C.driver(L, C.X(540, 980, 1.5), mood="smug", boil_seed=21)
        # steering wheel arc and the hand slamming the horn
        L.fill(ell(860, 1010, 200, 60, n=16), mix(INK, PAL["slate"], 0.25))
        L.ink(arc(860, 1010, 200, 60, math.pi, 2 * math.pi, 12), 5, seed=K.seed_of("wheel"))
        C.hand(L, C.X(0, 0), (800, 960 + (12 if honk else 0)), 0.5, size=2.4, grip="fist", seed=93, skin=mix("#bfa6a2", PAL["skin"], 0.3))
    st.dyn("driver", drv)
    st.protect("face", 650, 700, 260)
    st.protect("hand", 840, 980, 90)
    pose = dict(mouth="snarl", eyes="squint", pupil=(0.2, -0.9), head=-0.3, arm_r=(1.4, 0.2), arm_l=(1.4, 0.2), spines=1.3)
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(330, 2040, 0.34), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.light((1200, 200), (0, 1500), warm=0.12, cold=0.3)
    shake = 4 * math.sin(t * 70) if honk else 0
    return cam_default(t, dur, 600 + shake, 1080, 1.0, 1.04, 8.0)


def s10(st, t, dur):
    """Kemal walks to the tyre (facing left), stops, sniffs it."""
    ground = 1740
    st.static("bg", lambda L: bg_parking_close(L, ground, 10), stains=[(1000, 400, 120, 12, 0.2)])
    st.static("car", lambda L: P.car_side(L, -900, ground, [-150], 700, color=P.CAR_BODY, length=1100, seed=3, sc=1.5))
    tq = twos(t)
    walk_end = 1.0
    u = min(1, tq / walk_end)
    x = 1060 - 380 * ease(u)
    walking = tq < walk_end
    step = int(tq * 7.5) % 2
    sniffing = tq > 1.2
    sn = int(tq * 15) % 3 if sniffing else 0
    pose = dict(mouth="closed" if not sniffing else ("O" if sn == 0 else "closed"), eyes="squint",
                pupil=(0.8, 0.3), lean=0.12 if sniffing else 0.04, head=0.1 if sniffing else 0.0,
                leg_r=(0.35 if step else -0.35) if walking else 0.0, leg_l=(-0.35 if step else 0.35) if walking else 0.0,
                arm_r=(1.2 + (0.3 if step else -0.3) * walking, 0.4), arm_l=(1.2 - (0.3 if step else -0.3) * walking, 0.4),
                snout_flare=[1.0, 0.3, 0.6][sn] if sniffing else 0.0)
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(x, ground - (6 if walking and step else 0), 0.58, flip=True), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.rig.append(("S10", "arm_r", j))

    def fx(L):
        drips(L, t, [760], 100, ground - 400, seed=10)
        if sniffing:  # three little air tufts pulled into the nostril
            for i in range(3):
                ph = (tq * 3 + i / 3) % 1
                c0 = np.array([j["face"][0] - 330 * 0.58 - 120 * (1 - ph), j["face"][1] + 10 + 12 * i])
                L.ink(np.array([c0, c0 + [30, -6], c0 + [55, 2]]), 2.4, mix(BONEHI, PAL["slate"], 0.3), 0.8 * (1 - ph),
                      seed=K.seed_of("air", i))
    st.dyn("fx", fx)
    st.light((1200, 400), (200, 2130), warm=0.15, cold=0.34)
    return cam_default(t, dur, 620 - 40 * ease(u), 1260, 1.0, 1.05, 9.0)


def s11(st, t, dur):
    """He turns, backs into the tyre; quills press into the rubber (hiss begins)."""
    ground = 1700
    st.static("bg", lambda L: bg_parking_close(L, ground, 11))
    tq = twos(t)
    u = ease(min(1, tq / 1.2))
    press = tq > 1.2

    def car(L):
        P.car_side(L, -900, ground, [-60], 620, color=P.CAR_BODY, length=1100, seed=3, sc=1.5, flat_wheel=0.15 if press else 0.0)
        if press:
            for i in range(9):
                y = ground - 560 + i * 60
                L.ink(np.array([[540 + 4 * (i % 2), y], [590, y + 12]]), 3.5, mix(INK, P.RUBBER, 0.2), 0.9, seed=K.seed_of("dent11", i))
    st.dyn("car", car)
    x = 900 - 260 * u
    pose = dict(lean=-0.18 * u, mouth="snarl" if press else "closed", eyes="squint", pupil=(0.5, 0.2),
                arm_r=(0.2, -0.8), grip_r="fist", arm_l=(0.3, -0.7), grip_l="fist", leg_r=0.25 * u, leg_l=-0.15 * u,
                crouch=0.4 * u, spines=1.0 + 0.4 * u, breath=math.sin(tq * 8))
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(x, ground, 0.7), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.protect("hand", *j["wrist_r"], j["hand_r"])
    st.light((1200, 300), (200, 2130), warm=0.15, cold=0.34)
    z1 = 1.1 if press else 1.03
    return cam_default(t, dur, 560, 1250, 1.0, z1, 10.0)


def s12(st, t, dur):
    """Three quick bursts: three different cars sag in three cuts."""
    i = min(2, int(t / (dur / 3)))
    u = t - i * dur / 3
    ground = 1600 + 60 * i
    st.static("bg%d" % i, lambda L: bg_parking_close(L, ground, 120 + i))
    color = [P.CAR2, P.VAN, mix(RUST, PAL["paper"], 0.4)][i]
    burst = u > 0.12

    def car(L):
        P.car_side(L, [-300, 100, -600][i], ground, [[420], [800], [200]][i][0:1], 420, color=color, length=1500, seed=120 + i,
                   sc=1.2, flat_wheel=1.0 if burst else 0.0, sag=50 if burst else 0)
        if burst:
            wx = [[420], [800], [200]][i][0]
            P.shred(L, wx, ground - 250, 420, seed=K.seed_of("s12", i, int(u * 15)), spread=1 + 3 * u, sc=1.4)
    st.dyn("car", car)
    wx = [[420], [800], [200]][i][0]
    flip = wx > 600
    pose = dict(lean=-0.2, mouth="snarl", eyes="squint", spines=1.5, arm_r=(0.2, -0.8), arm_l=(0.3, -0.7), grip_r="fist")
    kx = wx + (420 + 80) * (-1 if flip else 1)
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(kx, ground, 0.42, flip=flip), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.light((1200, 0), (0, 2130))
    shake = 10 * math.sin(u * 80) * max(0, 1 - u * 4) if burst else 0
    return WW / 2 + shake, 1200, 1.0 + 0.04 * i, [1.2, -1.2, 0.8][i]


def s13(st, t, dur):
    ground = 1820

    def bg(L):
        L.fill(np.array([[0, 0], [WW, 0], [WW, ground - 300], [0, ground - 300]]), mix(P.CONCRETE, PAL["slate"], 0.25), smooth=False)
        L.fill(np.array([[0, ground - 300], [WW, ground - 300], [WW, WH], [0, WH]]), P.CONCRETE, smooth=False)
        # chalk tally marks covering the wall (a month of tyres)
        r = K.rng("tally")
        for g in range(60):
            gx, gy = 80 + (g % 10) * 105, 200 + (g // 10) * 140
            for m in range(4):
                L.ink(np.array([[gx + 16 * m, gy], [gx + 16 * m + r.uniform(-4, 4), gy + 90]]), 3, BONEHI, 0.85, seed=K.seed_of("t", g, m))
            L.ink(np.array([[gx - 8, gy + 70], [gx + 70, gy + 20]]), 3, BONEHI, 0.85, seed=K.seed_of("x", g))
        # heap of flat, torn tyres
        for i, (cx, cy, R) in enumerate(((300, ground - 120, 240), (720, ground - 100, 260), (520, ground - 330, 230),
                                         (900, ground - 330, 200), (180, ground - 380, 180), (680, ground - 560, 200))):
            P.tyre(L, cx, cy, R, seed=130 + i, flat=1.0, sc=1.0)
            P.shred(L, cx, cy - R * 0.2, R, seed=131 + i, spread=0.3, sc=0.8)
    st.static("bg", bg, stains=[(1000, 1500, 110, 13, 0.2)])
    tq = twos(t)
    pick = int(tq * 7.5) % 2
    pose = dict(mouth="grin" if pick else "smirk", eyes="squint", arm_r=(-1.2, -0.9), grip_r="point", arm_l=(1.6, 0.2),
                breath=math.sin(tq * 4))
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(620, ground - 720, 0.48), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.light((1200, 800), (0, 1400), warm=0.15, cold=0.3)
    return cam_default(t, dur, 600, 1000, 1.0, 1.06, 11.0)


def s14(st, t, dur):
    ground = 1900

    def bg(L):
        P.parking_floor(L, WW, WH, horizon=900, lines=(300, 900), seed=14, tubes=True)
        for i in range(3):  # a queue of sagging cars, each on a flat
            P.car_side(L, -200 + 520 * i, 1350 + 60 * i, [-20 + 520 * i, 300 + 520 * i], 110, color=[P.CAR2, P.CAR_BODY, P.VAN][i],
                       length=520, seed=140 + i, flat_wheel=1.0, sag=30)
    st.static("bg", bg)
    tq = twos(t)
    realise = tq > 1.0
    pose = dict(mouth="O" if realise else "closed", eyes="wide" if realise else "squint", pupil=(-0.4, -0.5) if realise else (0, 0),
                head=-0.15 if realise else 0.0, spines=1.35 if realise else 1.0, arm_r=(1.5, 0.2), arm_l=(1.5, 0.2))
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(330, 1900, 1.05), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.light((1200, 500), (0, 1800))
    z = 1.0 if not realise else (1.12 if tq < 1.1 else 1.1)  # 3-frame punch-in on the realisation
    return 600, 1150, z, 0.4


def s15(st, t, dur):
    ground = 1800

    def bg(L):
        bg_parking_close(L, ground, 15)
        P.tyre(L, 560, ground - 420, 520, seed=150, flat=1.0, sc=1.6)
    st.static("bg", bg)
    tq = twos(t)
    u = ease(min(1, tq / 1.0))

    def tag(L):
        # brass price tag on a string, hung on the flat by Kemal's hand
        p = np.array([700 + 100 * (1 - u), 1000 - 260 * (1 - u)])
        tg = np.array([p + [-70, -40], p + [90, -50], p + [110, 70], p + [-60, 80]])
        L.fill(tg, mix(PAL["brass"], BONEHI, 0.35), smooth=False)
        L.contour(tg, 4, pieces=2, seed=K.seed_of("tag"))
        L.ink(np.array([p + [-70, -40], p + [-160, -140], [540, 880]]), 2.4, seed=K.seed_of("str"))
        L.items.append(("label", "₺", p[0] + 20, p[1] + 14, 100, RUST))
        C.hand(L, C.X(0, 0), tuple(p + [120, 10]), math.pi, size=3.2, grip="brace", seed=151)
        return p
    p = st.dyn("tag", tag)
    st.protect("hand", p[0] + 60, p[1], 140)
    st.light((1200, 200), (0, 2000), warm=0.14, cold=0.3)
    return cam_default(t, dur, 600, 1050, 1.0, 1.05, 12.0)


def shop_scene(L, morning=False, new_mgmt=False, tread=False, seed=16):
    W, H = WW, WH
    L.fill(np.array([[0, 0], [W, 0], [W, H], [0, H]]), mix(P.CONCRETE, PAL["slate"], 0.3), smooth=False)
    # exit ramp rising to daylight at the top right
    ramp = np.array([[600, 0], [W, 0], [W, 1100], [820, 1240]])
    L.fill(ramp, mix(P.CONCRETE, BONEHI, 0.25 if morning else 0.1), smooth=False)
    L.fill(np.array([[760, 0], [W, 0], [W, 380], [880, 420]]), mix(BONEHI, PAL["brass"], 0.3 if morning else 0.1), 0.9, smooth=False)
    L.ink(np.array([[600, 0], [820, 1240]]), 4.5, seed=K.seed_of(seed, "ramp"))
    L.items.append(("label", "ÇIKIŞ", 960, 520, 80, mix(PAL["brass"], INK, 0.2), -8))
    L.fill(np.array([[0, 1500], [W, 1480], [W, H], [0, H]]), P.CONCRETE, smooth=False)
    P.shop_front(L, 70, 1500, 640, 980, seed=seed)
    P.tyre_stack(L, 850, 1700, 150, n=5, seed=K.seed_of(seed, "st1"))
    P.tyre_stack(L, 1060, 1760, 130, n=4, seed=K.seed_of(seed, "st2"))
    if new_mgmt:
        sign_board(L, 390, 700, 420, 110, [("YENİ YÖNETİM", 64, BLOOD_ON_BONE)], seed=K.seed_of(seed, "nm"), color=BONEHI)
    if tread:
        for j in range(9):
            y = 1560 + j * 60
            L.fill(np.array([[380, y], [560, y + 8], [556, y + 34], [376, y + 26]]), mix(INK, P.CONCRETE_D, 0.3), 0.55, smooth=False)


BLOOD_ON_BONE = K.BLOOD


def s16(st, t, dur):
    st.static("bg", lambda L: shop_scene(L, seed=16), stains=[(200, 1800, 120, 16, 0.2)])
    tq = twos(t)
    pose = dict(mouth="grin", eyes="squint", arm_r=(-1.0, -0.5), grip_r="point", arm_l=(1.7, 0.1), lean=-0.05,
                breath=math.sin(tq * 4))
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(520, 1650, 0.4), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.light((1200, 200), (300, 2130), warm=0.2, cold=0.32)
    # creep from the ramp down to the sign
    u = ease(t / dur)
    return 640 - 40 * u, 1100 - 60 * u, 1.0 + 0.05 * u, 0.6


def s17(st, t, dur):
    def bg(L):
        L.fill(np.array([[0, 0], [WW, 0], [WW, WH], [0, WH]]), mix(P.CONCRETE, PAL["slate"], 0.35), smooth=False)
        sign_board(L, 600, 900, 1000, 760, [("ENGELLİ YERİNE", 96, None), ("PARK EDENE", 96, None), ("%20", 190, K.BLOOD),
                                           ("İNDİRİM", 120, None)], seed=171)
    st.static("bg", bg, stains=[(220, 1600, 120, 17, 0.25)])
    tq = twos(t)
    tap = int(tq * 5) % 2
    pose = dict(mouth="grin", eyes="squint", arm_r=(-1.1 - 0.15 * tap, -0.4), grip_r="point", arm_l=(1.6, 0.2), head=-0.08)
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(830, 2100, 0.62), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.light((0, 300), (1200, 1600), warm=0.14, cold=0.28)
    return cam_default(t, dur, 600, 1060, 1.0, 1.05, 13.0)


def s19(st, t, dur):
    ground = 1760

    def bg(L):
        L.fill(np.array([[0, 0], [WW, 0], [WW, WH], [0, WH]]), mix(PAL["moss"], INK, 0.45), smooth=False)
        L.fill(np.array([[0, ground - 40], [WW, ground - 40], [WW, WH], [0, WH]]), mix(P.CONCRETE, PAL["slate"], 0.3), smooth=False)
        L.fill(ell(600, 300, 140, 60, n=12), mix(PAL["brass"], BONEHI, 0.4), 0.5)  # bare bulb glow
        L.ink(np.array([[600, 0], [600, 260]]), 3, seed=K.seed_of("bulbw"))
        L.fill(ell(600, 300, 34, 44, n=10), mix(PAL["brass"], BONEHI, 0.6))
        for i, (x, n) in enumerate(((260, 14), (520, 22), (790, 17), (1010, 10))):
            money_stack(L, x, ground, n, seed=190 + i, sc=1.0)
        r = K.rng("coins")
        for i in range(14):
            c0 = np.array([r.uniform(80, 1120), ground + r.uniform(-10, 40)])
            L.fill(ell(c0[0], c0[1], 26, 10, n=10), PAL["brass"])
            L.contour(ell(c0[0], c0[1], 26, 10, n=10), 2.4, pieces=1, seed=K.seed_of("c", i))
    st.static("bg", bg)
    tq = twos(t)
    lick = int(tq * 7.5) % 2
    pose = dict(mouth="grin" if lick else "open", eyes="closed", arm_r=(-0.4, 0.6), grip_r="open", arm_l=(0.2, 0.9), head=0.08,
                gold=False)
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(520, ground - 22 * 26, 0.5), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.light((0, 0), (1200, 1900), warm=0.2, cold=0.32)
    return cam_default(t, dur, 600, 1150, 1.0, 1.05, 14.0)


def s20(st, t, dur):
    """A jeweller's huge hand gilds the quill tips with a tiny brush; Kemal grins, eyes shut."""
    def bg(L):
        L.fill(np.array([[0, 0], [WW, 0], [WW, WH], [0, WH]]), mix(PAL["slate"], INK, 0.3), smooth=False)
        L.fill(ell(300, 1800, 160, 60, n=12), PAL["brass"])  # gold pot
        L.fill(np.array([[140, 1800], [460, 1800], [430, 2050], [170, 2050]]), mix(PAL["slate"], BONEHI, 0.3), smooth=False)
        L.contour(np.array([[140, 1800], [460, 1800], [430, 2050], [170, 2050]]), 4, pieces=2, seed=K.seed_of("pot"))
    st.static("bg", bg)
    tq = twos(t)
    u = tq / dur
    pose = dict(mouth="grin", eyes="closed", gold=u > 0.35, arm_r=(1.5, 0.2), arm_l=(1.5, 0.2), head=0.12, spines=1.1)
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(380, 2000, 1.3), pose))
    st.protect("face", *j["face"], j["face_r"])

    def brush(L):
        stroke = math.sin(tq * 12) * 30
        tip = np.array([330 + stroke, 900 + 40 * math.sin(tq * 3)])
        handle = np.array([tip + [-30, 30], tip + [-330, 420]])
        L.rawfill(K.stroke_outline(K.catmull_rom(np.vstack([tip, handle])), np.linspace(10, 22, len(K.catmull_rom(np.vstack([tip, handle]))))),
                  mix(RUST, PAL["brass"], 0.3))
        L.ink(np.vstack([tip, handle]), 3, seed=K.seed_of("brush"))
        L.fill(ell(tip[0], tip[1], 14, 26, n=8, rot=-0.6), PAL["brass"])
        C.hand(L, C.X(0, 0), tuple(tip + [-240, 330]), -0.9, size=4.0, grip="fist", seed=201, skin=mix("#bfa6a2", PAL["skin"], 0.3))
        return tip
    tip = st.dyn("brush", brush)
    st.protect("hand", tip[0] - 240, tip[1] + 330, 160)
    st.light((1200, 300), (100, 2130), warm=0.18, cold=0.36)
    return cam_default(t, dur, 600, 1060, 1.0, 1.05, 15.0)


def s21(st, t, dur):
    """'Altın parlar. Ama… delmez.' He backs into a test tyre in the shop; the gold tips fold
    flat instead of piercing. He doesn't notice. Deadpan freeze."""
    ground = 1820

    def bg(L):
        L.fill(np.array([[0, 0], [WW, 0], [WW, WH], [0, WH]]), mix(PAL["moss"], INK, 0.4), smooth=False)
        L.fill(np.array([[0, ground - 60], [WW, ground - 60], [WW, WH], [0, WH]]), mix(P.CONCRETE, PAL["slate"], 0.3), smooth=False)
        P.tyre(L, -60, ground - 700, 700, seed=210, sc=1.6, logo=True)
    st.static("bg", bg)
    tq = twos(t)
    freeze = t > dur - 0.75
    contact = tq > 1.2
    u = ease(min(1, tq / 1.2))
    pose = dict(lean=-0.1 * u, mouth="smirk", eyes="closed", gold=True, bent=1.0 if contact else 0.0,
                arm_r=(1.9, -0.2), arm_l=(1.9, -0.2), crouch=0.2 * u)
    if freeze:
        tq = dur - 0.75
    x = 980 - 180 * u
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(x, ground, 0.95), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.light((1200, 0), (200, 2130), warm=0.2, cold=0.34)
    if freeze:
        return cam_default(dur - 0.75, dur, 560, 1150, 1.0, 1.06, 16.0)
    return cam_default(t, dur, 560, 1150, 1.0, 1.06, 16.0)


def s22(st, t, dur):
    st.static("bg", lambda L: shop_scene(L, morning=True, seed=22), stains=[(1000, 1900, 120, 22, 0.2)])
    tq = twos(t)
    pose = dict(mouth="smirk", eyes="squint", gold=True, arm_r=(1.9, -0.2), arm_l=(1.9, -0.2), breath=math.sin(tq * 3))
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(420, 1720, 0.32), pose))
    st.protect("face", *j["face"], j["face_r"])
    st.light((1200, 0), (300, 2130), warm=0.26, cold=0.3)
    u = ease(t / dur)
    return 600, 1080 + 40 * u, 1.0 + 0.04 * u, -0.6


def s23(st, t, dur):
    ground = 1780

    def bg(L):
        L.fill(np.array([[0, 0], [WW, 0], [WW, WH], [0, WH]]), mix(P.CONCRETE, PAL["slate"], 0.25), smooth=False)
        L.fill(np.array([[0, ground - 200], [WW, ground - 200], [WW, WH], [0, WH]]), P.CONCRETE, smooth=False)
        P.van_rear(L, 600, ground, 980, 1500, seed=230)
        # doors open: dark cargo hold with stacked new tyres
        L.fill(np.array([[220, ground - 1350], [980, ground - 1350], [980, ground - 420], [220, ground - 420]]), mix(INK, PAL["slate"], 0.3),
               smooth=False)
        for i in range(3):
            P.tyre_stack(L, 380 + 220 * i, ground - 440, 110, n=6, seed=231 + i)
    st.static("bg", bg)
    tq = twos(t)
    u = min(1, tq / dur)

    def roll(L):  # a new tyre rolls out down a plank toward camera
        x = 700 + 200 * u
        y = ground - 420 + 380 * ease(u)
        P.tyre(L, x, y - 150, 150, seed=K.seed_of("roll", int(tq * 15) % 4), sc=1.0, logo=True)
    st.dyn("roll", roll)
    st.light((0, 200), (1200, 1800), warm=0.22, cold=0.28)
    return cam_default(t, dur, 600, 1150, 1.0, 1.04, 17.0)


def s24(st, t, dur):
    def bg(L):
        L.fill(np.array([[0, 0], [WW, 0], [WW, WH], [0, WH]]), mix(BONEHI, PAL["brass"], 0.25), smooth=False)
        L.fill(np.array([[0, 1200], [WW, 900], [WW, WH], [0, WH]]), mix(P.CONCRETE, PAL["paper"], 0.4), 0.6, smooth=False)
    st.static("bg", bg)
    tq = twos(t)
    inhale = tq < 1.6
    pose = dict(mouth="O" if inhale else "smirk", eyes="closed", head=-0.22 if inhale else -0.12, gold=True,
                snout_flare=min(1, tq / 1.2) if inhale else 0.2, breath=1.0 if inhale else -0.5, arm_r=(1.8, -0.1), arm_l=(1.8, -0.1))
    j = st.dyn("kemal", lambda L: C.kemal(L, C.X(120, 1850, 1.65), pose))
    st.protect("face", *j["face"], j["face_r"] * 0.8)

    def fx(L):
        if inhale:
            for i in range(4):
                ph = (tq * 1.5 + i / 4) % 1
                c0 = np.array([1180 - 380 * ph, 860 + 30 * i - 40 * ph])
                L.ink(np.array([c0, c0 + [-40, 10], c0 + [-80, -4]]), 3, mix(PAL["slate"], BONEHI, 0.4), 0.7 * (1 - ph), seed=K.seed_of("in", i))
    st.dyn("fx", fx)
    st.light((1200, 0), (0, 1500), warm=0.22, cold=0.22)
    return cam_default(t, dur, 640, 1000, 1.0, 1.06, 18.0)


S25_CONTACT = 3.55     # the rear wheel reaches Kemal's back; the beeper dies here and the dead air starts
S25_SQUASH = 0.3       # seconds from contact until the wheel hides him completely


def s25(st, t, dur):
    """One continuous side-on take at Kemal's height: the Kemal Lastik van reverses in from behind him
    (its lettered side readable all the way), the body overhang passes over his head, and the rear wheel
    rolls onto him. He sniffs the rubber smell, eyes shut, until the wheel arrives."""
    ground = 1760
    st.static("bg", lambda L: bg_parking_close(L, ground, 25))
    # light first, so the van and the tyre stay opaque over it
    st.light((1200, 0), (300, 2130), warm=0.26, cold=0.3)
    tq = twos(t)
    sc, kx = 0.42, 800
    R = 300
    kh = 650 * sc                                   # Kemal's height
    back = kx - 300 * sc
    hm = 0.4 * kh
    wx_contact = back - math.sqrt(R * R - (R - hm) ** 2) + 10
    wx_start = -R - 120
    wx_end = kx + 60        # the wheel ends right over him: he is never shown flat
    if tq < 0.5:
        wx = wx_start
    elif tq < S25_CONTACT:
        wx = wx_start + (wx_contact - wx_start) * (tq - 0.5) / (S25_CONTACT - 0.5)   # slow steady reverse
    else:
        wx = wx_contact + (wx_end - wx_contact) * min(1, (tq - S25_CONTACT) / S25_SQUASH)
    contact = tq >= S25_CONTACT
    q = min(1.0, max(0.0, (tq - S25_CONTACT) / S25_SQUASH))
    sy = 1.0 - 0.8 * ease(q)
    sx = 1.0 + 0.15 * ease(q)
    br = math.sin(tq * 2.6)
    # micro-acting: the first beep registers (quills bristle, chin lifts, a hard sniff toward the sound),
    # then he settles back, smug - he takes it for the new tyres arriving; a second, slower sniff at 2.2 s
    hear = math.exp(-((tq - 0.75) / 0.25) ** 2)
    sniff2 = math.exp(-((tq - 2.25) / 0.2) ** 2)
    pose = dict(mouth="smirk", eyes="closed", gold=True,
                bent=1.0 if contact else 0.0, arm_r=(1.8, -0.1), arm_l=(1.8, -0.1),
                head=-0.18 + 0.05 * br + 0.16 * hear + 0.06 * sniff2, breath=br,
                snout_flare=min(1.0, 0.5 + 0.5 * br + hear + sniff2), spines=1.0 + 0.12 * hear,
                lean=0.08 if contact else 0.0, crouch=0.5 if contact else 0.0)
    if wx < kx:    # removed only once the tyre (drawn in front) covers his whole outline
        j = st.dyn("kemal", lambda L: C.kemal(L, C.X(kx, ground, sc, sx=sx, sy=sy), pose))
        st.protect("face", *j["face"], j["face_r"])
    on = tq > 0.5
    lift = 14 * math.sin(math.pi * q) if contact else 0.0   # the wheel rides up over something small, then settles
    flash = on and int(tq * 2.5) % 2 == 0          # reverse lamp blinks with the beeper

    def van(L):
        rx = wx + 1.35 * R                          # rear end of the van
        yb = ground - 1.15 * R - lift * 0.6         # body underside, above Kemal's head (rocks on the bump)
        yt = yb - 1000
        x0 = rx - 2400
        # shadow of the overhang on the floor
        L.fill(ell((x0 + rx) / 2, ground + 6, (rx - x0) / 2, 16, n=16), mix(INK, PAL["slate"], 0.3), 0.45)
        body = np.array([[x0, yt + 40], [rx - 120, yt], [rx, yt + 120], [rx + 10, yb - 40], [rx - 30, yb], [x0, yb]])
        L.fill(body, P.VAN, seed=K.seed_of("van25"), smooth=False)
        L.fill(np.array([[x0, yb - 70], [rx, yb - 70], [rx - 30, yb], [x0, yb]]), mix(P.VAN, INK, 0.45), smooth=False)
        # rear bumper and door seam
        L.fill(np.array([[rx - 60, yb - 140], [rx + 18, yb - 140], [rx + 18, yb - 40], [rx - 60, yb - 40]]), mix(INK, PAL["slate"], 0.3), smooth=False)
        L.ink(np.array([[rx - 140, yt + 30], [rx - 145, yb - 80]]), 4, seed=K.seed_of("seam25"))
        # lettered side panel: pale board, big dark letters
        pan = np.array([[rx - 860, yt + 330], [rx - 220, yt + 320], [rx - 215, yt + 720], [rx - 855, yt + 730]])
        L.fill(pan, mix(BONEHI, PAL["paper"], 0.4), seed=K.seed_of("pan25"))
        L.contour(pan, 5, pieces=2, seed=K.seed_of("panc25"))
        L.items.append(("label", "KEMAL", rx - 540, yt + 440, 140, INK))
        L.items.append(("label", "LASTİK", rx - 540, yt + 610, 140, INK))
        # reverse lamp and its beam along the floor
        lamp = np.array([[rx - 18, yt + 520], [rx + 10, yt + 520], [rx + 10, yt + 640], [rx - 18, yt + 640]])
        L.fill(lamp, BONEHI if flash else mix(BONEHI, INK, 0.45), smooth=False)
        L.contour(lamp, 3, pieces=1, seed=K.seed_of("lamp25"))
        if flash:
            L.fill(np.array([lamp[1], lamp[2], [rx + 900, ground], [rx + 900, yt + 380]]), BONEHI, 0.14, smooth=False)
        # exhaust puffs on twos, low at the back
        for i in range(3):
            ph = (tq * 2 + i / 3) % 1
            c0 = np.array([rx - 300 - 90 * ph, yb + 30 - 120 * ph])
            L.fill(ell(c0[0], c0[1], 30 + 70 * ph, 22 + 45 * ph, n=10, lump=0.3, seed=i), mix(PAL["slate"], BONEHI, 0.5), 0.4 * (1 - ph))
        # wheel arch, front wheel far left, rear wheel in front of Kemal
        L.fill(ell(wx, ground - R - lift * 0.6, R * 1.18, R * 1.12, n=16), mix(INK, PAL["slate"], 0.12), smooth=False)
        P.tyre(L, wx - 1750, ground - R, R, seed=251, sc=0.9, logo=True)
        # dark contact patch under the rear wheel: whatever is under it stays unseen
        L.fill(ell(wx, ground - lift * 0.5, 150 + 60 * q, 10 + lift, n=14), mix(INK, PAL["slate"], 0.2), 0.95)
        P.tyre(L, wx, ground - R - lift, R, seed=250, sc=0.9, logo=True)
    st.dyn("van", van)
    # framing keeps the bottom of the view inside the painted world (no exposed set edge)
    return cam_default(t, dur, 640, 1225, 1.08, 1.2, 19.0)


def s29(st, t, dur):
    st.static("bg", lambda L: shop_scene(L, morning=False, new_mgmt=False, tread=True, seed=29))
    st.light((1200, 0), (300, 2130), warm=0.12, cold=0.34)
    return cam_default(t, dur, 600, 1100, 1.0, 1.05, 21.0)


def s30(st, t, dur):
    def bg(L):
        L.fill(np.array([[0, 0], [WW, 0], [WW, WH], [0, WH]]), mix(P.CONCRETE, PAL["slate"], 0.35), smooth=False)
        sign_board(L, 600, 820, 1060, 300, [("KEMAL LASTİK", 150, None)], seed=301)
        sign_board(L, 620, 1200, 760, 220, [("YENİ YÖNETİM", 120, K.BLOOD)], seed=302, color=BONEHI)
        # tape strips holding the new notice
        for x in (260, 980):
            L.fill(np.array([[x - 40, 1080], [x + 40, 1070], [x + 46, 1120], [x - 36, 1130]]), mix(BONEHI, PAL["brass"], 0.3), 0.8, smooth=False)
    st.static("bg", bg, stains=[(300, 1600, 140, 30, 0.25)])

    def fx(L):
        rat(L, 600 + 30 * math.sin(t * 2), 1700, t, sc=1.0, seed=31)
    st.dyn("fx", fx)
    st.light((0, 400), (1200, 1800), warm=0.12, cold=0.3)
    return cam_default(t, dur, 600, 1100, 1.0, 1.06, 22.0)


def s31(st, t, dur):
    ground = 1800

    def bg(L):
        L.fill(np.array([[0, 0], [WW, 0], [WW, WH], [0, WH]]), mix(INK, PAL["slate"], 0.35), smooth=False)
        L.fill(np.array([[0, ground], [WW, ground], [WW, WH], [0, WH]]), mix(P.CONCRETE, PAL["slate"], 0.4), smooth=False)
        P.tyre(L, 600, ground - 520, 520, seed=310, sc=1.6, logo=True)
        # a single gold quill stuck in the tread at the top of the tyre
        g0 = np.array([620, ground - 1030])
        q = np.array([g0, g0 + [30, -90], g0 + [80, -170]])
        Qc = K.catmull_rom(q)
        L.rawfill(K.stroke_outline(Qc, np.linspace(16, 1, len(Qc))), C.SPINE)
        L.rawfill(K.stroke_outline(Qc[len(Qc) // 2:], np.linspace(9, 1, len(Qc) - len(Qc) // 2) + 2), PAL["brass"])
        L.ink(q, 3, seed=K.seed_of("q31"))
    st.static("bg", bg)

    def glint(L):
        if int(twos(t) * 15) % 6 < 2:
            gc = np.array([690, ground - 1180])
            for ang in (0, math.pi / 2):
                dd = np.array([math.cos(ang), math.sin(ang)]) * 30
                L.ink([gc - dd, gc, gc + dd], 3.5, BONEHI, 0.95, seed=K.seed_of("g31", ang))
    st.dyn("glint", glint)
    st.light((1200, 0), (0, 1600), warm=0.18, cold=0.4)
    u = ease(t / dur)
    return 600, 1150 - 120 * u, 1.0 + 0.12 * u, 0.0


STAGES = {"S01": s01, "S02": s02, "S03": s03, "S04": s04, "S05": s05, "S06": s06, "S07": s07, "S08": s08, "S09": s09,
          "S10": s10, "S11": s11, "S12": s12, "S13": s13, "S14": s14, "S15": s15, "S16": s16, "S17": s17, "S19": s19,
          "S20": s20, "S21": s21, "S22": s22, "S23": s23, "S24": s24, "S25": s25, "S29": s29, "S30": s30,
          "S31": s31}


def edit_start(sid):
    for s_, f0, n, *_ in edit_table():
        if s_ == sid:
            return f0
    raise KeyError(sid)
