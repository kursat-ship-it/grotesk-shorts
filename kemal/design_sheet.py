"""Design sheet: locked palette, Kemal expressions and mouths, hands, the driver, key props."""
from __future__ import annotations

import sys

import numpy as np
from PIL import Image, ImageDraw

import anim_kit as K
from kemal import cast as C
from kemal import props as P

S = 0.5


def panel(w, h, draw, seed=1, bg=None):
    L = K.Layer(w, h, seed=seed)
    draw(L)
    img = K.render_layer(L, S)
    hh, ww = img.shape[:2]
    base = np.dstack([K.paper_texture((hh, ww), seed=seed, s=S, base=bg or C.PAL["paper"]), np.ones((hh, ww))]).astype(np.float32)
    K.over(base, img)
    return K.analog_finish(base[..., :3], 0, S)


def to_pil(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def main(out):
    tiles = []
    # palette
    sw = Image.new("RGB", (int(2200 * S), int(260 * S)), (30, 22, 18))
    d = ImageDraw.Draw(sw)
    cols = [("parşömen", C.PAL["paper"]), ("arduvaz gölge", C.PAL["slate"]), ("hasta ten", C.PAL["skin"]),
            ("küf yosunu", C.PAL["moss"]), ("paslı pirinç / altın", C.PAL["brass"]), ("mor göz torbası", C.PLUM),
            ("kemik ışığı", C.BONEHI), ("mürekkep", K.INK), ("pas kırmızı", K.RUST), ("altyazı kan kırmızı", K.BLOOD)]
    for i, (name, c) in enumerate(cols):
        x = int((20 + i * 216) * S)
        d.rectangle([x, int(20 * S), x + int(190 * S), int(170 * S)], fill=tuple(K.hex2rgb(c).astype(int)))
        d.text((x, int(185 * S)), name, font=K._font(int(26 * S)), fill=(242, 232, 207))
        d.text((x, int(220 * S)), c, font=K._font(int(22 * S)), fill=(200, 190, 170))
    tiles.append(("KİLİTLİ PALET (5 ana renk + vurgu)", sw))

    poses = [("nötr", {}), ("konuşma", {"mouth": "open", "eyes": "squint"}), ("hırlama", {"mouth": "snarl", "eyes": "squint", "spines": 1.3}),
             ("koklama", {"mouth": "O", "eyes": "closed", "snout_flare": 1.0, "head": -0.12}),
             ("açgözlü sırıtış", {"mouth": "grin", "eyes": "wide", "gold_teeth": True}),
             ("altın diken, bükük", {"mouth": "smirk", "eyes": "closed", "gold": True, "bent": 1.0})]

    def kem(L):
        for i, (n, p) in enumerate(poses):
            C.kemal(L, C.X(240 + i * 640, 900, 1.0), p)
    tiles.append(("KEMAL — 20 cm otopark bekçisi: ifadeler ve ağız şekilleri", to_pil(panel(3900, 960, kem, 2))))

    def hands(L):
        for i, g in enumerate(("open", "brace", "fist", "point")):
            C.hand(L, C.X(0, 0), (160 + i * 430, 230), 0.0, size=5.0, grip=g, seed=10 + i)
            C.hand(L, C.X(0, 0), (200 + i * 430, 640), -1.2, size=5.0, grip=g, seed=20 + i, skin=K.mix("#bfa6a2", C.PAL["skin"], 0.3))
    tiles.append(("ELLER — Kemal (üst) / insan (alt): açık, dayanma, yumruk, işaret", to_pil(panel(1800, 820, hands, 3))))

    def cast2(L):
        C.driver(L, C.X(260, 620, 1.6), mood="smug")
        C.driver(L, C.X(760, 620, 1.6), mood="shock", boil_seed=22)
    tiles.append(("KORNA ÇALAN SÜRÜCÜ — farklı siluet: uzun yumurta kafa, kanca burun", to_pil(panel(1100, 900, cast2, 4))))

    def props(L):
        P.tyre(L, 300, 320, 250, seed=1, logo=True)
        P.tyre(L, 860, 340, 250, seed=2, flat=1.0)
        P.shred(L, 860, 300, 250, seed=3, spread=0.6)
        P.tyre_stack(L, 1400, 560, 180, n=4, seed=4)
        P.van_rear(L, 2000, 620, 560, 560, seed=5, reverse=True)
    tiles.append(("PROPLAR — KL damgalı lastik, patlak lastik, lastik yığını, Kemal Lastik kamyoneti (geri vites)",
                  to_pil(panel(2400, 700, props, 5))))

    W = max(t[1].width for t in tiles) + 40
    H = sum(t[1].height + 60 for t in tiles) + 20
    sheet = Image.new("RGB", (W, H), (30, 22, 18))
    d = ImageDraw.Draw(sheet)
    y = 20
    for title, im in tiles:
        d.text((20, y), title, font=K._font(28), fill=(242, 232, 207))
        sheet.paste(im, (20, y + 40))
        y += im.height + 60
    sheet.save(out)


if __name__ == "__main__":
    main(sys.argv[1])
