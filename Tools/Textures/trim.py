#!/usr/bin/env python3
"""Şerit dokusu (trim sheet): silme, harpuşta, kiriş ve kaide profilleri tek 1024'lük dokuda yatay şeritler hâlinde.

U yönü 1 m'de döşenir, V yönü şeridin kendisidir (STRIPS, 0 = dokunun altı). Modeldeki tek düz yüz, normal haritasıyla profilli görünür;
yeni malzeme ya da çizim çağrısı gerekmez (doku dizisinde bir dilim). Şerit sınırları Tools/Blender/env_kit.py -> TRIM ile aynıdır.
Kullanım: python3 Tools/Textures/trim.py   -> RawAssets/Textures/T_Trim_{BC,N,ORM}.jpg
"""
import os
import cv2
import numpy as np

S = 1024
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../RawAssets/Textures")
STRIPS = {"stone": (0, 256), "metal": (256, 512), "wood": (512, 768), "plinth": (768, 1024)}     # piksel, alttan
rng = np.random.default_rng(11)


def noise(fx, fy, octaves=4, h=S):
    out = np.zeros((h, S)); a = 1.0
    for _ in range(octaves):
        g = rng.random((max(2, fy), fx)); g = np.concatenate([g, g[:, :1]], 1); g = np.concatenate([g, g[:1]], 0)      # iki yönde döşenir
        x = np.arange(S) / S * fx; y = np.arange(h) / h * max(2, fy); xi, yi = x.astype(int), y.astype(int); u, v = x - xi, y - yi; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        yi, v = yi[:, None], v[:, None]
        out += a * ((g[yi, xi] * (1 - u) + g[yi, xi + 1] * u) * (1 - v) + (g[yi + 1, xi] * (1 - u) + g[yi + 1, xi + 1] * u) * v); a *= .5; fx *= 2; fy *= 2
    return (out - out.mean()) / out.std()


def profile(keys):                                              # [(v 0..1, yükseklik mm)], keskin geçiş için aynı v'ye yakın iki anahtar
    v = (np.arange(256) + .5) / 256
    return np.interp(v, [k[0] for k in keys], [k[1] for k in keys])[:, None].repeat(S, 1)


def seams(n, w):                                                # U boyunca n ek yeri
    x = (np.arange(S) + .5) / S * n; d = np.abs(x - np.round(x)) / n * 1000
    return np.clip(1 - d / w, 0, 1)[None].repeat(256, 0)


H = np.zeros((S, S)); C = np.ones((S, S, 3)); R = np.full((S, S), .8); M = np.zeros((S, S)); DIRT = np.zeros((S, S))
u = (np.arange(S) + .5) / S
for name, (a, b) in STRIPS.items():
    v = ((np.arange(256) + .5) / 256)[:, None]
    big, fine = noise(5, 2, 4, 256), noise(120, 30, 2, 256)
    if name == "stone":                                         # döküm silme: iki kademe, yarım yuvarlak, damlalık
        h = profile([(0, 0), (.05, 0), (.07, 7), (.17, 7), (.19, 3), (.24, 3), (.30, 9), (.36, 12), (.42, 13.5), (.48, 12), (.54, 9), (.60, 4), (.64, 4), (.66, 12), (.93, 12), (.95, 8), (1, 8)])
        j = seams(1, 3.5); h = h - 4 * j + .22 * fine + .3 * big; c = np.array([.90, .89, .86]) * (1 + .035 * big + .02 * fine)[..., None]; r = .84 + .03 * fine; m = 0
    elif name == "metal":                                       # sac harpuşta: kıvrık kenar, kenetli ek, iki sıra perçin
        h = profile([(0, 2), (.06, 4), (.09, 4), (.11, 0), (.86, 0), (.88, 4), (.94, 4), (1, 2)]); j = seams(2, 9); h = h + 2.6 * np.minimum(j * 2, 1)
        for y0 in (.22, .76):
            for k in range(8):
                d = np.hypot((u[None] - (k + .5) / 8) * 1000, (v - y0) * 250); h = np.maximum(h, h + 2.4 * np.sqrt(np.clip(1 - (d / 8) ** 2, 0, 1)))
        c = np.array([.93, .94, .95]) * (1 + .02 * big)[..., None]; r = .46 + .05 * big + .02 * fine; m = .25; h = h + .05 * fine
    elif name == "wood":                                        # oymalı kiriş: iki oluk, ortada pah
        h = profile([(0, 0), (.03, 6), (.14, 6), (.17, 1), (.21, 1), (.24, 6), (.40, 6), (.46, 9), (.54, 9), (.60, 6), (.76, 6), (.79, 1), (.83, 1), (.86, 6), (.97, 6), (1, 0)])
        g = noise(4, 46, 3, 256); h = h + .35 * g - 3 * seams(1, 2); c = np.array([.80, .70, .58]) * (1 + .10 * g + .03 * big)[..., None]; r = .66 + .05 * g; m = 0
    else:                                                       # kaide: 25 cm bloklar, geniş derz, üstte pah
        h = profile([(0, 10), (.80, 10), (.90, 4), (.92, 0), (1, 0)]); j = seams(4, 6); h = h - 7 * j * (v < .9) + .7 * fine + .5 * big
        c = np.array([.84, .83, .81]) * (1 + .05 * big + .04 * fine)[..., None]; r = .90 + .03 * fine; m = 0
    s = slice(a, b); H[s], C[s], R[s], M[s] = h, c, r, m
    # akan kir: üst kenardan aşağı incelen lekeler
    st = np.clip(noise(40, 2, 3, 256) - .55, 0, 1.4) * v ** 1.6; DIRT[s] = st * (.45 if name in ("stone", "plinth") else .22)
low = np.stack([cv2.GaussianBlur(H, (0, 0), s, borderType=cv2.BORDER_REPLICATE) for s in (6, 18)]); cav = np.clip((low - H).max(0), 0, 12)
AO = np.clip(1 - .075 * cav, .35, 1)
C = C * (1 - .45 * np.clip(cav / 8, 0, 1))[..., None] * (1 - DIRT[..., None] * np.array([.50, .58, .72])); R = np.clip(R + .10 * DIRT, .1, 1)
mm = 1000 / S
gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * mm); gy = np.gradient(H, axis=0) * 1024 / 1000                      # satır artınca v artar (alttan yukarı)
n = np.stack([-gx, -gy, np.ones_like(H)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
save = lambda k, rgb: cv2.imwrite(os.path.join(OUT, f"T_Trim_{k}.jpg"), cv2.cvtColor((np.clip(rgb, 0, 1) * 255 + .5).astype(np.uint8)[::-1], cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 93, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
save("BC", C); save("N", n * .5 + .5); save("ORM", np.stack([AO, R, M], -1))
print("T_Trim yazıldı", {k: v for k, v in STRIPS.items()})
