"""Karakter dokuları için yardımcılar (yükseklik -> normal, kumaş/saç/deri desenleri) ve ana karakterin N/ORM haritaları.

Biçim: BC sRGB, N OpenGL (Y+), ORM = AO/pürüzlülük/metal. Renk dokusu sahibinindir, değiştirilmez;
N ve ORM o dokudan ve bölge bilgisinden türetilir.
"""
import os

import cv2
import numpy as np


# ---------------------------------------------------------------- genel
def noise(h, w, scale, seed=0, octaves=3, tile=False):
    """Yumuşak değer gürültüsü, ortalama 0, yaklaşık -1..1. scale: piksel cinsinden en büyük öbek."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp = 1.0
    for _ in range(octaves):
        gh, gw = max(2, int(np.ceil(h / scale)) + 3), max(2, int(np.ceil(w / scale)) + 3)
        g = rng.normal(size=(gh, gw)).astype(np.float32)
        big = cv2.resize(g, (int(gw * scale) + 1, int(gh * scale) + 1), interpolation=cv2.INTER_CUBIC)
        oy, ox = int(scale), int(scale)
        out += amp * big[oy:oy + h, ox:ox + w]
        amp *= 0.5
        scale = max(2, scale / 2)
    return out / 1.6


def streaks(h, w, width, seed=0, wobble=6.0, vscale=400):
    """Saç teli yönünde (düşey) çizgiler, -1..1."""
    rng = np.random.default_rng(seed)
    n = noise(1, w + 64, width, seed, 4)[0]
    n = n / (np.abs(n).max() + 1e-6)
    xs = np.arange(w, dtype=np.float32)[None, :] + noise(h, w, vscale, seed + 1, 2) * wobble
    x0 = np.clip(np.floor(xs).astype(int), 0, w + 62)
    f = xs - np.floor(xs)
    del rng
    return n[x0] * (1 - f) + n[np.clip(x0 + 1, 0, w + 63)] * f


def weave(h, w, px=5.0, kind="plain"):
    """İplik dokusu yüksekliği (0..1)."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    if kind == "twill":
        return 0.5 + 0.5 * np.sin(2 * np.pi * (x + y) / (px * 1.4))
    if kind == "rib":
        return 0.5 + 0.5 * np.sin(2 * np.pi * x / px)
    if kind == "knit":   # örgü: V biçimli ilmekler
        u, v = x / px, y / (px * 0.8)
        return np.abs(np.sin(np.pi * u)) * (0.6 + 0.4 * np.sin(2 * np.pi * (v + np.abs((u % 1) - .5) * 1.2)))
    a, b = np.sin(np.pi * x / px), np.sin(np.pi * y / px)
    chk = ((np.floor(x / px) + np.floor(y / px)) % 2)
    return np.where(chk > 0, np.abs(a), np.abs(b))


def normal_from_height(H, strength=1.0):
    """H piksel birimindeki yükseklik (1.0 = bir piksel). OpenGL (Y+) normal haritası, uint8 RGB."""
    gx = cv2.Sobel(H.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3) / 8.0
    gy = cv2.Sobel(H.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3) / 8.0
    nx, ny = -gx * strength, gy * strength   # görüntüde y aşağı: Y+ normal için işaret +
    nz = np.ones_like(nx)
    L = np.sqrt(nx * nx + ny * ny + 1)
    return np.stack([(nx / L * .5 + .5) * 255, (ny / L * .5 + .5) * 255, (nz / L * .5 + .5) * 255], 2).round().astype(np.uint8)


def save_jpg(path, im, q=92):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cv2.imwrite(path, im[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_OPTIMIZE, 1,
                                       cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])


def near(bc, hexc, tol):
    c = np.array([int(hexc[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    return (np.abs(bc.astype(np.float32) - c).max(2) < tol).astype(np.float32)


# ---------------------------------------------------------------- ana karakter gövdesi (2048)
# (ad, x0, y0, x1, y1)
REG = dict(happi=(0, 0, 1210, 624), kol=(0, 636, 904, 1144), sac=(1216, 0, 1624, 824), corap=(1636, 0, 1844, 824),
           renk=(1856, 0, 2048, 964), onluk=(0, 1156, 404, 2034), etek=(416, 1256, 824, 1764), ayakkabi=(916, 836, 1624, 1244))
# renk şeridi satırları (80 px): ten, beyaz, kırmızı, koyu kırmızı, siyah, altın, lacivert, taban, yeşil, bağcık, düğme, kuşak
STRIP_ROUGH = [0.50, 0.86, 0.80, 0.80, 0.82, 0.60, 0.82, 0.62, 0.50, 0.86, 0.35, 0.78]


def player_body_maps(bc):
    """Sahibin gövde dokusundan N ve ORM (2048, uint8 RGB)."""
    n = bc.shape[0]
    H = np.zeros((n, n), np.float32)
    R = np.full((n, n), 0.8, np.float32)
    A = np.ones((n, n), np.float32)

    def put(name, h, r):
        x0, y0, x1, y1 = REG[name]
        H[y0:y1, x0:x1] = h
        R[y0:y1, x0:x1] = r

    def size(name):
        x0, y0, x1, y1 = REG[name]
        return y1 - y0, x1 - x0
    # happi: düz dokuma + hafif dalga; altın desen kabarık nakış gibi
    for nm, sd in (("happi", 3), ("kol", 4)):
        h, w = size(nm)
        x0, y0, x1, y1 = REG[nm]
        gold = cv2.GaussianBlur(near(bc[y0:y1, x0:x1], "#E0A948", 42), (0, 0), 1.3)
        put(nm, weave(h, w, 5) * 0.55 + noise(h, w, 170, sd, 2) * 5.0 + gold * 2.2, 0.86 - 0.24 * gold + noise(h, w, 60, sd + 9) * 0.02)
    h, w = size("onluk")
    x0, y0, x1, y1 = REG["onluk"]
    sub = bc[y0:y1, x0:x1].astype(np.float32)
    stitch = cv2.GaussianBlur((sub.max(2) > 62).astype(np.float32), (0, 0), 1.2)
    put("onluk", weave(h, w, 5, "twill") * 0.6 + noise(h, w, 150, 7, 2) * 5 + stitch * 2.4, 0.80 - 0.10 * stitch + noise(h, w, 70, 8) * 0.02)
    h, w = size("etek")
    x0, y0, x1, y1 = REG["etek"]
    st = cv2.GaussianBlur(near(bc[y0:y1, x0:x1], "#4A4A70", 26), (0, 0), 1.0)
    put("etek", weave(h, w, 5, "twill") * 0.45 + noise(h, w, 190, 9, 2) * 3 - st * 1.2, 0.83 + noise(h, w, 60, 10) * 0.02)
    h, w = size("corap")
    put("corap", weave(h, w, 4, "rib") * 0.30 + noise(h, w, 90, 11, 2) * 1.2, 0.66 + noise(h, w, 50, 12) * 0.03)
    # saç: tel yönünde ince oluklar, parlaklık tellere göre değişir
    h, w = size("sac")
    s = streaks(h, w, 26, 13) * 0.7 + streaks(h, w, 7, 14) * 0.3
    put("sac", s * 5.5, 0.44 - 0.07 * s)
    # ayakkabı: panel birleşimleri oluk, deri pürüzü
    h, w = size("ayakkabi")
    x0, y0, x1, y1 = REG["ayakkabi"]
    g = cv2.GaussianBlur(bc[y0:y1, x0:x1].astype(np.float32), (0, 0), 0.8)
    e = np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0)).max(2) + np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1)).max(2)
    e = cv2.GaussianBlur((e > 60).astype(np.float32), (0, 0), 1.6)
    dark = (bc[y0:y1, x0:x1].max(2) < 70).astype(np.float32)
    put("ayakkabi", noise(h, w, 9, 15, 2) * 0.35 - e * 3.0, 0.43 + 0.14 * dark + noise(h, w, 40, 16) * 0.03)
    A[y0:y1, x0:x1] -= e * 0.25
    x0, y0, x1, y1 = REG["renk"]
    for i, r in enumerate(STRIP_ROUGH):
        R[y0 + i * 80:y0 + (i + 1) * 80, x0:x1] = r
        H[y0 + i * 80:y0 + (i + 1) * 80, x0:x1] = 0
    N = normal_from_height(H, 1.0)
    ORM = np.stack([np.clip(A, 0, 1) * 255, np.clip(R, 0.05, 1) * 255, np.zeros_like(R)], 2).round().astype(np.uint8)
    return N, ORM


def face_maps(mask, bc, size=512, skin_r=0.52):
    """Yüz için N (çok hafif: dudak/kapak çizgisi) ve ORM (göz parlak, ten yarı mat)."""
    m = cv2.resize(mask, (size, size), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    b = cv2.resize(bc[:, :, :3], (size, size), interpolation=cv2.INTER_AREA).astype(np.float32)
    skin = np.median(b[:40].reshape(-1, 3), 0)
    ink = np.clip((np.abs(b - skin).max(2) - 90) / 90, 0, 1) * (1 - m)
    H = cv2.GaussianBlur(ink, (0, 0), 1.2) * 0.35
    R = skin_r + (0.30 - skin_r) * m + 0.06 * ink
    return normal_from_height(H), np.stack([np.full_like(R, 255), np.clip(R, 0, 1) * 255, np.zeros_like(R)], 2).round().astype(np.uint8)
