#!/usr/bin/env python3
"""Doku denetimi ve göz kontrolü paftası.

python3 doku_denetle.py                       # bütün takımları denetler, hata varsa çıkış kodu 1
python3 doku_denetle.py --pafta /tmp/p.jpg Plaster Kilim    # 2x2 döşeli renk + ışıklı görünüm + yakın plan
Denetlenenler: dosyalar ve boyutlar, dikiş sürekliliği, nötr/açık ortalama, normal geçerliliği, ORM anlamlılığı, saydam kartlar.
"""
import argparse
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "RawAssets", "Textures")
SPEC = json.load(open(os.path.join(ROOT, "RawAssets", "materials.json"), encoding="utf-8"))
SKIP = lambda t: t.startswith("Signs")                   # tabela atlaslarını başka betik üretir
SMALL = {"Fabric", "Paper", "CigKofte", "Lavash", "Lettuce", "LemonSkin", "Pickle", "LeavesGreen", "LeavesSakura", "Parsley"}
CARD = {"LeavesGreen", "LeavesSakura", "Parsley"}         # alfalı kart
ONE_PIECE = {"Lavash", "Parsley", "LeavesSakura"}         # 0-1 UV; döşenmez (yine de kenarı düz renktir)
NEUTRAL = {"Plaster", "Siding", "FacadeTile", "MetalPainted", "MetalCorrugated", "Fabric", "Paper", "RoadPaint"}
METAL = {"MetalBrushed"}


def path(d, name, kind):
    for e in ("jpg", "png"):
        p = os.path.join(d, f"T_{name}_{kind}.{e}")
        if os.path.exists(p):
            return p
    return None


def load(p):
    a = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if a.ndim == 2:
        a = cv2.cvtColor(a, cv2.COLOR_GRAY2BGR)
    a = cv2.cvtColor(a, cv2.COLOR_BGRA2RGBA if a.shape[2] == 4 else cv2.COLOR_BGR2RGB)
    return a.astype(np.float32) / 255


def seam_ratio(a):
    """Kenar geçişindeki ortalama fark / içerideki en büyük komşu satır (sütun) farkı. 1'i belirgin aşarsa dikiş vardır.

    Gürültülü dokuda bütün iç farklar birbirine yakındır, derzli dokuda ise en büyüğü derzin kendisidir;
    iki durumda da gerçek bir dikiş, içerideki en sert geçişten daha sert olur."""
    r = []
    for ax in (0, 1):
        d = np.abs(np.diff(a, axis=ax)).mean(axis=tuple(i for i in range(a.ndim) if i != ax))
        w = np.abs(np.take(a, 0, ax) - np.take(a, -1, ax)).mean()
        r.append(float(w / max(d.max(), 1.5 / 255)))
    return r


def check(name, d):
    err, info = [], {}
    want = 512 if name in SMALL else 1024
    P = {k: path(d, name, k) for k in ("BC", "N", "ORM")}
    miss = [k for k, p in P.items() if not p]
    if miss:
        return [f"eksik: {miss}"], info
    A = {k: load(p) for k, p in P.items()}
    info["kb"] = sum(os.path.getsize(p) for p in P.values()) // 1024
    for k, a in A.items():
        if a.shape[:2] != (want, want):
            err.append(f"{k} boyutu {a.shape[1]}x{a.shape[0]}, beklenen {want}")
    bc, n, orm = A["BC"], A["N"][..., :3], A["ORM"][..., :3]
    if (name in CARD) != (bc.shape[2] == 4):
        err.append("alfa kanalı beklenenle uyuşmuyor")
    # dikiş
    if name not in ONE_PIECE:
        for k, a in (("BC", bc[..., :3]), ("N", n), ("ORM", orm)):
            s = seam_ratio(a)
            info["dikis_" + k] = round(max(s), 2)
            if max(s) > 1.25:
                err.append(f"{k} dikiş oranı {max(s):.2f}")
    # renk
    m = bc[..., :3].reshape(-1, 3).mean(0)
    info["ort"] = "#%02X%02X%02X" % tuple(int(round(v * 255)) for v in m)
    sat_ = float(m.max() - m.min())
    if name in NEUTRAL and not (0.83 <= m.mean() <= 0.935 and sat_ < 0.045):
        err.append(f"nötr değil: ortalama {m.mean():.3f}, renk farkı {sat_:.3f}")
    # normal
    v = n * 2 - 1
    ln = np.linalg.norm(v, axis=2)
    info["egim"] = round(float(np.degrees(np.arccos(np.clip(v[..., 2] / np.maximum(ln, 1e-6), -1, 1))).mean()), 1)
    if abs(ln.mean() - 1) > .02 or np.percentile(np.abs(ln - 1), 99) > .10:
        err.append(f"normal birim değil (ort {ln.mean():.3f})")
    if v[..., 2].min() < -.02:
        err.append("normal Z eksi")
    lim = .12 if name in CARD or name in ONE_PIECE else .05
    if abs(v[..., 0].mean()) > lim or abs(v[..., 1].mean()) > lim:
        err.append(f"normal ortalaması eğik ({v[..., 0].mean():.3f}, {v[..., 1].mean():.3f})")
    # ORM
    info["puruz"] = f"{np.percentile(orm[..., 1], 2):.2f}-{np.percentile(orm[..., 1], 98):.2f}"
    if np.percentile(orm[..., 1], 98) - np.percentile(orm[..., 1], 2) < .03:
        err.append("pürüzlülük neredeyse sabit")
    mt = float(orm[..., 2].mean())
    if (name in METAL and mt < .9) or (name not in METAL and mt > .05):
        err.append(f"metal kanalı {mt:.2f}")
    if orm[..., 0].mean() < .55:
        err.append(f"AO çok koyu ({orm[..., 0].mean():.2f})")
    if name in CARD:
        a = bc[..., 3]
        info["alfa_ort"] = round(float((a > .5).mean()), 2)
        edge = max(a[0].mean(), a[-1].mean(), a[:, 0].mean(), a[:, -1].mean())
        if edge > .05:
            err.append(f"kart kenarında saydam olmayan piksel ({edge:.2f})")
    return err, info


def lin(x):
    return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)


def lit(name, d, tint=(1, 1, 1), az=135, el=38):
    """Basit PBR ışığı (GGX + ortam): normal ve pürüzlülüğü gözle görmek için."""
    bc, n, orm = (load(path(d, name, k)) for k in ("BC", "N", "ORM"))
    al = bc[..., 3:4] if bc.shape[2] == 4 else 1.0
    c = lin(bc[..., :3]) * lin(np.array(tint, np.float32))
    v = n[..., :3] * 2 - 1
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    a_, e_ = np.radians(az), np.radians(el)
    L = np.array([np.cos(a_) * np.cos(e_), np.sin(a_) * np.cos(e_), np.sin(e_)])
    V = np.array([0, -.35, .94]); V = V / np.linalg.norm(V)
    Hh = (L + V) / np.linalg.norm(L + V)
    nl = np.clip(v @ L, 0, 1); nv = np.clip(v @ V, .05, 1); nh = np.clip(v @ Hh, 0, 1)
    r = np.clip(orm[..., 1], .05, 1); m = orm[..., 2]; ao = orm[..., 0]
    a2 = r ** 4
    D = a2 / (np.pi * (nh ** 2 * (a2 - 1) + 1) ** 2)
    k = (r + 1) ** 2 / 8
    G = nl / (nl * (1 - k) + k) * nv / (nv * (1 - k) + k)
    F0 = .04 * (1 - m)[..., None] + c * m[..., None]
    spec = (D * G / (4 * np.maximum(nl, .05) * nv))[..., None] * F0
    sky = np.array([.62, .74, .95]) * (.5 + .5 * v[..., 1:2]) + np.array([.50, .46, .40]) * (.5 - .5 * v[..., 1:2])
    env = sky * ao[..., None] * (c * (1 - m)[..., None] * .55 + F0 * (1.2 - .6 * r[..., None]) * .8)
    out = env + (c * (1 - m)[..., None] / np.pi + spec) * nl[..., None] * np.array([1, .95, .86]) * 3.6
    out = srgb(out)
    return out * al + .75 * (1 - al)


def sheet(names, d, out, tint):
    rows = []
    for nme in names:
        bc = load(path(d, nme, "BC"))
        if bc.shape[2] == 4:
            chk = np.indices(bc.shape[:2]).sum(0) // 16 % 2 * .12 + .62
            bcv = bc[..., :3] * bc[..., 3:] + chk[..., None] * (1 - bc[..., 3:])
        else:
            bcv = bc
        l = lit(nme, d, tint)
        N = 480
        t = np.tile(bcv, (2, 2, 1)); lt = np.tile(l, (2, 2, 1))
        s = bc.shape[0]; c0 = int(s * .18); w = 480 if s >= 960 else s // 2
        cells = [cv2.resize(t, (N, N), interpolation=cv2.INTER_AREA), cv2.resize(lt, (N, N), interpolation=cv2.INTER_AREA),
                 cv2.resize(l[c0:c0 + w, c0:c0 + w], (N, N), interpolation=cv2.INTER_CUBIC)]
        row = np.concatenate([np.pad(c, ((3, 3), (3, 3), (0, 0)), constant_values=1) for c in cells], 1)
        row = np.ascontiguousarray((np.clip(row, 0, 1) * 255).astype(np.uint8))
        cv2.putText(row, nme, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, .8, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(row, nme, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, .8, (255, 255, 255), 2, cv2.LINE_AA)
        rows.append(row)
    im = np.concatenate(rows, 0)
    cv2.imwrite(out, im[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
    print("[pafta]", out, im.shape)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ad", nargs="*")
    ap.add_argument("--klasor", default=OUT)
    ap.add_argument("--pafta")
    ap.add_argument("--renk", default="FFFFFF", help="ışıklı görünümde köşe rengi")
    a = ap.parse_args()
    allnames = [t for t in SPEC["doku_takimlari"] if not SKIP(t)]
    names = a.ad or allnames
    if a.pafta:
        t = tuple(int(a.renk[i:i + 2], 16) / 255 for i in (0, 2, 4))
        return sheet(names, a.klasor, a.pafta, t)
    bad = 0; total = 0
    for n in names:
        err, info = check(n, a.klasor)
        total += info.get("kb", 0)
        bad += bool(err)
        print(f"{'HATA' if err else 'tamam':5s} {n:16s} " + " ".join(f"{k}={v}" for k, v in info.items()) + ("  <-- " + "; ".join(err) if err else ""))
    print(f"\n{len(names)} takım, {bad} hatalı, toplam {total / 1024:.1f} MB (sınır 45 MB)")
    sys.exit(1 if bad or total > 45 * 1024 else 0)


if __name__ == "__main__":
    main()
