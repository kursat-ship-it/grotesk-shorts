"""Reusable procedural kit: boiling ink, dirty watercolor, finishing pass, captions, foley.

All geometry is authored in design units of a 1080x1920 frame. A Layer is rendered at
a pixel scale `s` (0.5 for draft, 1.0 for master). Every random choice is seeded from
(entity seed, boil state) so renders are deterministic.
"""
from __future__ import annotations

import io
import math
import subprocess
import zlib
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

# ---------------------------------------------------------------- palette
INK = "#160e0a"
RUST = "#4d140a"
BONE_TEXT = "#f2e8cf"
BLOOD = "#b81d13"


def hex2rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def rgb2hex(c):
    c = np.clip(np.round(c), 0, 255).astype(int)
    return "#%02x%02x%02x" % tuple(c)


def mix(a, b, t):
    return rgb2hex(hex2rgb(a) * (1 - t) + hex2rgb(b) * t)


def seed_of(*parts) -> int:
    return zlib.crc32("|".join(str(p) for p in parts).encode()) & 0x7FFFFFFF


def rng(*parts):
    return np.random.default_rng(seed_of(*parts))


# ---------------------------------------------------------------- curves
def catmull_rom(P, closed=False, step=3.0):
    P = np.asarray(P, float)
    if len(P) < 2:
        return P
    if closed:
        Q = np.vstack([P[-1], P, P[0], P[1]])
    else:
        Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        n = max(2, int(np.linalg.norm(p2 - p1) / step))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append((Q[1] if closed else Q[-2])[None])
    return np.vstack(out)


def jitter(P, seed, k, amp):
    """Boil jitter: each control point gets its own offset per boil state k (0..3)."""
    P = np.asarray(P, float)
    if amp <= 0:
        return P.copy()
    r = rng(seed, "boil", k)
    return P + r.normal(0, amp, P.shape)


def smooth_noise_1d(n, seed, freq=4):
    r = rng(seed, "n1")
    knots = r.uniform(-1, 1, freq + 3)
    x = np.linspace(0, freq, n)
    return np.interp(x, np.arange(len(knots)), knots)


def pressure_profile(t, wmax, seed, wmin_frac=0.0, swell=0.35):
    """Dip-pen pressure: swells in the middle, tapers to needle points at both ends."""
    base = np.sin(np.pi * np.clip(t, 0, 1)) ** 0.55
    sw = 1 + swell * smooth_noise_1d(len(t), seed, 3)
    w = wmax * np.maximum(base, wmin_frac) * sw
    return np.maximum(w, 0.05)


def stroke_outline(pts, widths):
    d = np.gradient(pts, axis=0)
    L = np.linalg.norm(d, axis=1) + 1e-9
    n = np.stack([-d[:, 1], d[:, 0]], 1) / L[:, None]
    left = pts + n * widths[:, None] / 2
    right = pts - n * widths[:, None] / 2
    return np.vstack([left, right[::-1]])


def boiling_ink_polygon(points, width_profile, seed_cycle_idx, seed=0, amp=1.4, closed=False):
    """Catmull-Rom spline + pressure taper + 4-state boiling jitter -> filled outline polygon.

    width_profile: float (max width, design px) or callable t -> widths.
    Returns an Nx2 polygon in design units.
    """
    P = jitter(points, seed, seed_cycle_idx, amp)
    pts = catmull_rom(P, closed=closed)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    t = s / max(s[-1], 1e-6)
    if callable(width_profile):
        w = width_profile(t)
    else:
        w = pressure_profile(t, float(width_profile), seed_of(seed, seed_cycle_idx, "w"))
    return stroke_outline(pts, w)


def densify(pts, closed=True, spacing=40.0):
    """Subdivide straight edges so Catmull-Rom stays on a polygon's edges instead of ballooning."""
    P = np.asarray(pts, float)
    out = []
    n = len(P)
    m = n if closed else n - 1
    for i in range(m):
        a, b = P[i], P[(i + 1) % n]
        k = max(1, int(np.linalg.norm(b - a) / spacing))
        for j in range(k):
            out.append(a + (b - a) * j / k)
    if not closed:
        out.append(P[-1])
    return np.array(out)


def poly_d(poly):
    poly = np.asarray(poly)
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in poly) + " Z"


# ---------------------------------------------------------------- layers
@dataclass
class Layer:
    """An ordered list of filled shapes (paint) and ink strokes, in local design units."""
    w: float
    h: float
    seed: int = 0
    items: list = field(default_factory=list)  # (kind, d, color, opacity)
    boil: int = 0
    amp: float = 1.4
    boil_on: bool = True

    @property
    def k(self):
        return self.boil if self.boil_on else 0

    # paint ---------------------------------------------------------
    def fill(self, pts, color, opacity=1.0, closed=True, seed=None, amp=None, smooth=True):
        sd = seed if seed is not None else seed_of(self.seed, len(self.items), "f")
        a = (self.amp * 0.6 if amp is None else amp) if self.boil_on else 0
        if smooth and len(pts) <= 6:
            pts = densify(pts, closed, 60.0)
        P = jitter(pts, sd, self.k, a)
        poly = catmull_rom(P, closed=closed) if smooth else P
        self.items.append(("fill", poly_d(poly), color, opacity))

    def rawfill(self, poly, color, opacity=1.0):
        self.items.append(("fill", poly_d(poly), color, opacity))

    def ellipse_pts(self, cx, cy, rx, ry, n=14, rot=0.0, lump=0.0, seed=0):
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        r = 1 + lump * rng(seed, "lump").uniform(-1, 1, n)
        x, y = rx * np.cos(a) * r, ry * np.sin(a) * r
        c, s = math.cos(rot), math.sin(rot)
        return np.stack([cx + c * x - s * y, cy + s * x + c * y], 1)

    # ink -------------------------------------------------------------
    def ink(self, pts, width=4.0, color=INK, opacity=1.0, seed=None, amp=None, profile=None):
        sd = seed if seed is not None else seed_of(self.seed, len(self.items), "i")
        a = (self.amp if amp is None else amp) if self.boil_on else 0
        poly = boiling_ink_polygon(pts, profile if profile is not None else width, self.k, sd, a)
        self.items.append(("ink", poly_d(poly), color, opacity))

    def contour(self, pts, width=4.0, color=INK, opacity=1.0, seed=None, pieces=3, amp=None):
        """Closed contour inked as overlapping tapered strokes (hand-traced look)."""
        pts = np.asarray(pts, float)
        if len(pts) <= 6:
            pts = densify(pts, True, 50.0)
        n = len(pts)
        sd = seed if seed is not None else seed_of(self.seed, len(self.items), "c")
        r = rng(sd, "cut")
        start = int(r.integers(0, n))
        cuts = sorted(r.choice(np.arange(1, n), size=min(pieces - 1, n - 1), replace=False)) if pieces > 1 else []
        bounds = [0] + list(cuts) + [n]
        for i in range(len(bounds) - 1):
            a, b = bounds[i], bounds[i + 1] + 1  # overlap one point
            idx = [(start + j) % n for j in range(a - (1 if i else 0), b + 1)]
            self.ink(pts[idx], width, color, opacity, seed=seed_of(sd, i), amp=amp)

    def hatch(self, pts_list, width=1.6, color=RUST, opacity=0.78, seed=None):
        for i, p in enumerate(pts_list):
            self.ink(p, width, color, opacity, seed=seed_of(seed or self.seed, "h", i))

    def svg(self, s, mode="color"):
        W, H = int(round(self.w * s)), int(round(self.h * s))
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
               f'viewBox="0 0 {self.w:.1f} {self.h:.1f}">']
        for it in self.items:
            if it[0] not in ("fill", "ink"):
                continue
            kind, d, color, op = it
            if mode == "mask":
                color = "#ffffff" if kind == "ink" else "#000000"
                if kind == "ink":
                    op = min(1.0, op)
                else:
                    op = 1.0 if op > 0.5 else 0.0
                    if op == 0:
                        continue
            out.append(f'<path d="{d}" fill="{color}" fill-opacity="{op:.3f}"/>')
        out.append("</svg>")
        return "".join(out)


def rasterize(svg: str) -> np.ndarray:
    p = subprocess.run(["rsvg-convert", "-f", "png"], input=svg.encode(), capture_output=True, check=True)
    return np.asarray(Image.open(io.BytesIO(p.stdout)).convert("RGBA"), np.float32) / 255.0


# ---------------------------------------------------------------- watercolor
def value_noise(h, w, scale, seed):
    """Smooth noise field with features of size ~scale px."""
    gh, gw = max(2, int(h / scale) + 3), max(2, int(w / scale) + 3)
    g = rng(seed, "vn", scale).standard_normal((gh, gw)).astype(np.float32)
    z = ndimage.zoom(g, (h / (gh - 2), w / (gw - 2)), order=3)
    return z[:h, :w]


def fbm(h, w, base, octaves, seed):
    acc = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        acc += amp * value_noise(h, w, max(2.0, base / 2 ** o), seed_of(seed, o))
        tot += amp
        amp *= 0.5
    return acc / tot


def watercolor_wash(size, palette=None, seed=0, s=1.0, strength=1.0):
    """Multiplicative RGB wash field (~1.0) with blotches, granulation and blooms.

    size: (h, w) in pixels. Returns float32 HxWx3.
    """
    h, w = size
    low = fbm(h, w, 260 * s, 3, seed_of(seed, "low"))
    mid = fbm(h, w, 60 * s, 3, seed_of(seed, "mid"))
    gran = value_noise(h, w, 2.2 * s + 1, seed_of(seed, "gran"))
    blot = np.clip((low - 0.25) * 2.2, 0, 1)            # darker pooled blotches
    bloom = np.clip((-mid - 0.45) * 3.0, 0, 1)          # pale cauliflower blooms
    val = 1.0 - 0.2 * blot * strength + 0.1 * bloom * strength + 0.03 * gran * strength + 0.07 * low * strength + 0.05 * mid * strength
    out = np.repeat(val[..., None], 3, 2)
    # slight hue drift toward the stain colour (warm brown in blotches)
    out[..., 2] -= 0.05 * blot * strength
    out[..., 1] -= 0.015 * blot * strength
    return out.astype(np.float32)


def paper_texture(size, seed=0, s=1.0, base="#d8c7a3"):
    h, w = size
    c = hex2rgb(base) / 255.0
    tone = 1 + 0.05 * fbm(h, w, 300 * s, 3, seed_of(seed, "pt"))
    fib = ndimage.gaussian_filter(value_noise(h, w, 2.0 * s + 1, seed_of(seed, "fib")), 0.8)
    fibx = ndimage.gaussian_filter1d(value_noise(h, w, 1.6 * s + 0.8, seed_of(seed, "fx")), 9 * s, axis=1)
    mottle = fbm(h, w, 70 * s, 3, seed_of(seed, "mot"))
    v = tone + 0.012 * fib + 0.05 * fibx + 0.035 * mottle
    return (c[None, None, :] * v[..., None]).astype(np.float32)


def ring_stain(size, cx, cy, r, seed, s=1.0, strength=0.22):
    """Coffee/salt ring: irregular, broken, uneven-width ring (never a compass circle)."""
    h, w = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ang = np.arctan2(yy - cy, xx - cx)
    rr = rng(seed, "ring")
    harm = sum(rr.uniform(0.02, 0.09) / (i + 1) * np.cos((i + 2) * ang + rr.uniform(0, 6.28)) for i in range(5))
    R = r * (1 + harm)
    d = np.hypot(xx - cx, yy - cy) - R
    width = (3 + 3 * (0.5 + 0.5 * np.cos(ang * 3 + rr.uniform(0, 6)))) * s
    ring = np.exp(-(np.maximum(d, -d * 0.35)) ** 2 / (2 * width ** 2)) * (d > -width * 6)
    gap = np.clip(0.5 + 1.2 * np.cos(ang * rr.integers(1, 3) + rr.uniform(0, 6.28)), 0, 1)
    inner = np.clip(-d / (r + 1e-6), 0, 1) * 0.25
    m = (ring * gap + inner * 0.6) * strength
    return m.astype(np.float32)


# ---------------------------------------------------------------- render a layer
_cache: dict = {}


def render_layer(layer: Layer, s: float, wash_seed=None, wash_strength=1.0, edge_dark=0.16,
                 stains=(), cache_key=None):
    """Rasterize paint + ink, apply watercolor to paint, darken pigment toward edges.

    Returns RGBA float32 premultiplied-free image.
    """
    if cache_key is not None and (cache_key, s) in _cache:
        return _cache[(cache_key, s)]
    col = rasterize(layer.svg(s, "color"))
    mask = rasterize(layer.svg(s, "mask"))[..., 0]     # 1 where visible ink
    for it in layer.items:
        if it[0] == "label":
            _, text, lx, ly, size = it[:5]
            color = it[5] if len(it) > 5 else "#ede2cc"
            spr = painted_text(text, size * s, color, seed=seed_of(layer.seed, text))
            if len(it) > 6 and it[6]:
                spr = affine(spr, rot_deg=it[6])
            tmp = np.zeros_like(col)
            over(tmp, spr, lx * s - spr.shape[1] / 2, ly * s - spr.shape[0] / 2)
            a = tmp[..., 3:4] * (1 - mask[..., None])
            col[..., :3] = col[..., :3] * (1 - a) + tmp[..., :3] * a
    h, w = col.shape[:2]
    wseed = layer.seed if wash_seed is None else wash_seed
    wkey = ("wash", wseed, h, w, wash_strength, s)
    if wkey not in _cache:
        _cache[wkey] = watercolor_wash((h, w), seed=wseed, s=s, strength=wash_strength)
    wash = _cache[wkey]
    paint = 1.0 - mask
    rgb = col[..., :3]
    # pigment pooling along edges of painted regions (from colour discontinuities + ink)
    lum = rgb.mean(2)
    edges = np.hypot(ndimage.sobel(lum, 0), ndimage.sobel(lum, 1)) + 1.5 * np.abs(ndimage.sobel(col[..., 3], 0)) \
        + 1.5 * np.abs(ndimage.sobel(col[..., 3], 1))
    edges = np.clip(ndimage.gaussian_filter(edges, 2.5 * s + 0.5) * 2.5, 0, 1)
    rgb = rgb * (1 - (edge_dark * edges * paint)[..., None])
    rgb = rgb * (wash * paint[..., None] + (1 - paint[..., None]))
    for (cx, cy, r, sd, stg) in stains:
        m = ring_stain((h, w), cx * s, cy * s, r * s, sd, s, stg)
        rgb = rgb * (1 - m[..., None] * paint[..., None] * np.array([0.55, 0.75, 1.0]))
    out = np.dstack([np.clip(rgb, 0, 1), col[..., 3]]).astype(np.float32)
    if cache_key is not None:
        _cache[(cache_key, s)] = out
    return out


def clear_cache():
    _cache.clear()


def painted_text(text, size_px, color="#ede2cc", seed=0):
    """Hand-painted sign lettering: wobbly baseline, uneven paint, dry-brush gaps."""
    f = _font(int(size_px))
    bbox = f.getbbox(text)
    W, H = int(f.getlength(text) + size_px * (1 + 0.03 * len(text))), bbox[3] - bbox[1] + int(size_px)
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    x = size_px * 0.5
    r = rng(seed, "pt", text)
    for ch in text:
        dy = r.uniform(-0.05, 0.05) * size_px
        d.text((x, size_px * 0.5 - bbox[1] + dy), ch, font=f, fill=255)
        x += f.getlength(ch) + size_px * 0.03
    a = np.asarray(m, np.float32) / 255
    n = value_noise(H, W, max(2, size_px / 14), seed_of(seed, "ptn"))
    a = np.clip(ndimage.gaussian_filter(a, size_px / 70) * 1.4 + 0.15 * n - 0.25, 0, 1)
    streak = ndimage.gaussian_filter1d(value_noise(H, W, max(1.5, size_px / 30), seed_of(seed, "dry")), size_px / 8, axis=1)
    a *= np.clip(1.4 + 0.5 * streak, 0, 1)
    c = hex2rgb(color) / 255
    rgb = np.broadcast_to(c, (H, W, 3)) * (0.9 + 0.1 * n[..., None])
    return np.dstack([rgb, a]).astype(np.float32)


# ---------------------------------------------------------------- compositing
def over(dst, src, x=0, y=0, opacity=1.0):
    """Alpha-composite src (RGBA float) onto dst (RGBA float) at integer offset, in place."""
    H, W = dst.shape[:2]
    h, w = src.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1:
        return dst
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:4] * opacity
    d = dst[y0:y1, x0:x1]
    da = d[..., 3:4]
    oa = a + da * (1 - a)
    rgb = (s[..., :3] * a + d[..., :3] * da * (1 - a)) / np.maximum(oa, 1e-6)
    dst[y0:y1, x0:x1] = np.dstack([rgb, oa])
    return dst


def affine(img, scale=1.0, rot_deg=0.0, flip=False):
    """Scale/rotate an RGBA float sprite about its centre; returns new sprite and offset of centre."""
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGBA")
    if flip:
        pil = pil.transpose(Image.FLIP_LEFT_RIGHT)
    if scale != 1.0:
        pil = pil.resize((max(1, int(pil.width * scale)), max(1, int(pil.height * scale))), Image.LANCZOS)
    if rot_deg:
        pil = pil.rotate(rot_deg, resample=Image.BICUBIC, expand=True)
    return np.asarray(pil, np.float32) / 255.0


def camera_view(world, out_w, out_h, cx, cy, zoom=1.0, rot_deg=0.0, blur_px=0.0, blur_dir=(1, 0)):
    """Crop the world (RGB float) around (cx, cy) px with zoom and roll; optional directional blur."""
    pil = Image.fromarray((np.clip(world[..., :3], 0, 1) * 255).astype(np.uint8), "RGB")
    # inverse mapping for PIL.transform: output -> input
    th = math.radians(rot_deg)
    c, s_ = math.cos(th) / zoom, math.sin(th) / zoom
    ox, oy = out_w / 2, out_h / 2
    a, b = c, s_
    d, e = -s_, c
    cxo = cx - (a * ox + b * oy)
    cyo = cy - (d * ox + e * oy)
    img = pil.transform((out_w, out_h), Image.AFFINE, (a, b, cxo, d, e, cyo), resample=Image.BICUBIC)
    arr = np.asarray(img, np.float32) / 255.0
    if blur_px > 0.5:
        n = int(blur_px)
        k = np.ones(n) / n
        ax = 1 if abs(blur_dir[0]) >= abs(blur_dir[1]) else 0
        arr = ndimage.convolve1d(arr, k, axis=ax, mode="nearest")
    return arr


# ---------------------------------------------------------------- finishing pass
def analog_finish(rgb, frame_idx, s=1.0, seed=7):
    """Vintage print pass: soften, unsharp (paper-bleed rim), chroma off-register,
    espresso black lift, warm grade, vignette, luminance-only 16mm grain."""
    h, w = rgb.shape[:2]
    img = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), "RGB")
    img = img.filter(ImageFilter.GaussianBlur(0.8 * s))
    img = img.filter(ImageFilter.UnsharpMask(radius=4 * s, percent=55, threshold=0))
    a = np.asarray(img, np.float32) / 255.0
    sh = max(1, int(round(2 * s)))
    out = a.copy()
    out[..., 0] = np.roll(a[..., 0], sh, axis=1)
    out[..., 2] = np.roll(a[..., 2], -sh, axis=1)
    out[..., 2] = np.roll(out[..., 2], sh // 2, axis=0)
    floor = hex2rgb("#2b1b12") / 255.0
    out = floor + out * (1 - floor)
    out *= np.array([1.035, 1.0, 0.9], np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot((xx - w / 2) / (w * 0.62), (yy - h / 2) / (h * 0.6))
    vig = 1 - 0.38 * np.clip(r - 0.45, 0, 1) ** 1.6
    out *= vig[..., None]
    g = rng(seed, "grain", frame_idx).standard_normal((h, w)).astype(np.float32)
    g = ndimage.gaussian_filter(g, 0.6 * s + 0.2)
    g /= g.std() + 1e-6
    lum = out.mean(2, keepdims=True)
    out += g[..., None] * 0.016 * (0.5 + 0.8 * lum)
    return np.clip(out, 0, 1)


# ---------------------------------------------------------------- captions
_FONT = "/usr/share/fonts/truetype/inter/InterDisplay-Black.ttf"


def _font(size):
    for p in (_FONT, "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def find_display_font():
    import glob
    global _FONT
    c = glob.glob("/usr/share/fonts/**/InterDisplay-Black*.ttf", recursive=True) + \
        glob.glob("/usr/share/fonts/**/*Inter*Display*Black*.[ot]tf", recursive=True)
    if c:
        _FONT = sorted(c)[0]
    return _FONT


find_display_font()


def caption_sprite(words, highlight=(), s=1.0, seed=0, size=104):
    """Distressed bone-white words with thick sepia outline; highlighted words in blood red.
    words: list of str. Returns RGBA float sprite."""
    f = _font(int(size * s))
    gap = int(size * 0.28 * s)
    dims = [f.getbbox(wd) for wd in words]
    widths = [b[2] - b[0] for b in dims]
    hh = max(b[3] for b in dims) + int(size * 0.3 * s)
    pad = int(26 * s)
    W = sum(widths) + gap * (len(words) - 1) + 2 * pad
    H = hh + 2 * pad
    fill_m = Image.new("L", (W, H), 0)
    red_m = Image.new("L", (W, H), 0)
    d1, d2 = ImageDraw.Draw(fill_m), ImageDraw.Draw(red_m)
    x = pad
    for wd, wdt, b in zip(words, widths, dims):
        target = d2 if wd in highlight else d1
        target.text((x - b[0], pad), wd, font=f, fill=255)
        x += wdt + gap
    allm = np.maximum(np.asarray(fill_m), np.asarray(red_m)).astype(np.float32) / 255
    # distress: rough edges and sparse worn speckles inside the letters only
    n = value_noise(H, W, 2.5 * s + 1, seed_of(seed, "cap"))
    soft = ndimage.gaussian_filter(allm, 1.4 * s + 0.3)
    rough = soft + 0.12 * n
    core = np.clip((rough - 0.5) * 8, 0, 1)
    wear = value_noise(H, W, 1.6 * s + 0.8, seed_of(seed, "holes"))
    core *= 1 - 0.8 * (wear > 2.1)
    near = ndimage.grey_dilation((soft > 0.05).astype(np.float32), size=(int(5 * s) | 1, int(5 * s) | 1))
    core *= near
    ol = ndimage.grey_dilation(((rough > 0.42) * near).astype(np.float32), size=(int(19 * s) | 1, int(19 * s) | 1))
    ol = ndimage.gaussian_filter(ol, 1.0 * s + 0.3) + 0.1 * ol * value_noise(H, W, 3 * s + 1, seed_of(seed, "ol"))
    outline = np.clip((ol - 0.5) * 6, 0, 1)
    red = np.asarray(red_m, np.float32) / 255
    red = ndimage.grey_dilation(red, size=3)
    bone = hex2rgb(BONE_TEXT) / 255
    blood = hex2rgb(BLOOD) / 255
    ink = hex2rgb(INK) / 255
    face = bone[None, None] * (1 - red[..., None]) + blood[None, None] * red[..., None]
    face = face * (0.92 + 0.08 * n[..., None])
    rgb = ink[None, None] * (1 - core[..., None]) + face * core[..., None]
    a = np.maximum(outline, core)
    return np.dstack([rgb, a]).astype(np.float32)


def place_caption(frame_rgb, sprite, cx, cy, tilt_deg, scale):
    spr = affine(sprite, scale=scale, rot_deg=tilt_deg)
    h, w = spr.shape[:2]
    dst = np.dstack([frame_rgb, np.ones(frame_rgb.shape[:2], np.float32)])
    over(dst, spr, cx - w / 2, cy - h / 2)
    return dst[..., :3], (cx - w / 2, cy - h / 2, w, h)


# ---------------------------------------------------------------- foley
SR = 48000


def _env(n, a, d):
    e = np.ones(n)
    na, nd = max(1, int(a * SR)), max(1, int(d * SR))
    e[:na] = np.linspace(0, 1, na)
    e[-nd:] *= np.linspace(1, 0, nd)
    return e


def sfx_pop(seed, dur=0.9):
    """Tyre burst: sharp broadband crack, low thump, then hissing air and flapping rubber."""
    r = rng(seed, "pop")
    n = int(dur * SR)
    t = np.arange(n) / SR
    crack = r.standard_normal(n) * np.exp(-t / 0.012)
    thump = np.sin(2 * np.pi * (70 * np.exp(-t / 0.08) + 38) * t) * np.exp(-t / 0.09)
    hiss = ndimage.gaussian_filter1d(r.standard_normal(n), 1.2) * np.exp(-t / 0.35) * 0.35
    flap = (np.sin(2 * np.pi * 9 * t) > 0.6) * r.standard_normal(n) * 0.12 * np.exp(-t / 0.25)
    return (1.0 * crack + 0.9 * thump + hiss + flap) * 0.9


def sfx_sniff(seed, dur=0.45):
    r = rng(seed, "sniff")
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k, st in enumerate((0.0, 0.14, 0.27)):
        m = (t >= st) & (t < st + 0.1)
        tt = t[m] - st
        nz = r.standard_normal(m.sum())
        nz = ndimage.gaussian_filter1d(nz, 0.7) - ndimage.gaussian_filter1d(nz, 6)
        out[m] = nz * np.sin(np.pi * tt / 0.1) ** 2 * (0.5 + 0.2 * k)
    return out * 0.6


def sfx_creak(seed, dur=0.5):
    """Rubber/leather creak: stick-slip pulse train with wandering rate."""
    r = rng(seed, "creak")
    n = int(dur * SR)
    out = np.zeros(n)
    t = 0.0
    rate = r.uniform(60, 110)
    while t < dur:
        i = int(t * SR)
        L = min(n - i, 300)
        if L <= 0:
            break
        tt = np.arange(L) / SR
        out[i:i + L] += np.sin(2 * np.pi * r.uniform(500, 900) * tt) * np.exp(-tt / 0.002)
        rate *= r.uniform(0.93, 1.08)
        t += 1 / rate
    return out * _env(n, 0.05, 0.1) * 0.5


def sfx_step(seed):
    r = rng(seed, "step")
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    return (ndimage.gaussian_filter1d(r.standard_normal(n), 2) * np.exp(-t / 0.015)) * 0.25


def bed_parking(dur, seed=1, no_drips=()):
    """-4 parking floor: low ventilation rumble, fluorescent 100 Hz buzz, drips, distant tyre squeal,
    vinyl crackle, faint wheezing barrel-organ drone."""
    r = rng(seed, "bed")
    n = int(dur * SR)
    t = np.arange(n) / SR
    rumble = ndimage.gaussian_filter1d(r.standard_normal(n), 60) * 6
    buzz = (np.sin(2 * np.pi * 100 * t) + 0.4 * np.sin(2 * np.pi * 200 * t) + 0.2 * np.sign(np.sin(2 * np.pi * 100 * t))) * 0.02
    buzz *= 1 + 0.3 * np.sin(2 * np.pi * 0.23 * t)
    drips = np.zeros(n)
    tt = r.uniform(0.3, 1.2)
    while tt < dur - 0.1:
        if any(a - 0.1 <= tt <= b for a, b in no_drips):   # keep drips out of beats that need a clean ear
            tt += r.uniform(0.9, 2.1)
            continue
        i = int(tt * SR)
        L = int(0.06 * SR)
        x = np.arange(L) / SR
        f0 = r.uniform(900, 1500)
        drips[i:i + L] += np.sin(2 * np.pi * (f0 + 2500 * np.exp(-x / 0.006)) * x) * np.exp(-x / 0.012) * 0.12
        tt += r.uniform(0.9, 2.1)
    crackle = (r.random(n) > 0.9993) * r.standard_normal(n) * 0.25
    crackle = ndimage.gaussian_filter1d(crackle, 0.6)
    organ = sum(np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * 0.31 * t)) for f in (110, 110 * 1.498, 220 * 1.06))
    organ *= (0.5 + 0.5 * np.sin(2 * np.pi * 0.17 * t) ** 2) * 0.006
    return rumble * 0.06 + buzz + drips + crackle + organ


def db(x):
    return 10 ** (x / 20)


def mix_events(dur, events, bed=None, bed_db=-26.0, silences=()):
    """events: list of (time_s, signal, gain_db). silences: list of (t0, t1) dead-air dropouts."""
    n = int(round(dur * SR))
    out = np.zeros(n)
    if bed is not None:
        b = bed[:n]
        b = b / (np.sqrt(np.mean(b ** 2)) + 1e-9) * db(bed_db)
        out[:len(b)] += b
    for t0, sig, g in events:
        i = int(round(t0 * SR))
        if i >= n:
            continue
        L = min(len(sig), n - i)
        out[i:i + L] += sig[:L] * db(g)
    bed_n = b if bed is not None else None
    for a, z in silences:
        # dead air: everything stops, except events that start inside the window (the lone 'pit')
        i, j = int(a * SR), int(z * SR)
        fade = int(0.004 * SR)
        keep = np.zeros(max(0, min(j, n) - i))
        for t0, sig, g in events:
            e = int(round(t0 * SR))
            if i <= e < j:
                L = min(len(sig), j - e, n - e)
                keep[e - i:e - i + L] += sig[:L] * db(g)
        if bed_n is not None and len(bed_n) >= i + len(keep):
            # not digital zero: the room tone drops 14 dB, so it never sounds like a playback dropout
            keep += bed_n[i:i + len(keep)] * db(-14)
        out[i:i + len(keep)] = keep
        out[max(0, i - fade):i] *= np.linspace(1, 0, min(fade, i))
    return out


def write_wav(path, x):
    import soundfile as sf
    peak = np.max(np.abs(x)) + 1e-9
    if peak > 0.8:
        x = x / peak * 0.8
    sf.write(path, x.astype(np.float32), SR, subtype="PCM_24")
