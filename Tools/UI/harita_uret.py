#!/usr/bin/env python3
"""Küçük ve büyük haritanın resmi: yerleşimlerdeki gerçek modellerin kuş bakışı, boyanmış hâli -> Content/UI/Harita.png

Yerleşim değişince yeniden çalıştırılır. Alan ve ölçek Source/CigKofteciSimulator/UI/SKofteMap.cpp içindeki değerlerle aynıdır.
"""
import json, math, pathlib, sys
import cv2
import numpy as np
KOK = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "Tools/Kontrol"))
from cakisan_yuzey import glb

X0, Y1, EN, BOY, S = -104.0, 62.0, 341.0, 213.0, 6.0       # sol üst köşe, metre olarak boyut, piksel/metre
K = 2                                                       # kenar yumuşatma için büyük çizilir
ZEMIN = {"Asphalt": "#8C93A0", "RoadPaint": "#F4F2E8", "Sidewalk": "#D9D2C2", "StonePaving": "#E2D8C2", "Grass": "#A6CF7C", "Soil": "#C9B48C", "Gravel": "#BDB6A8", "Concrete": "#CFCABE", "Sand": "#F0DFAE", "Food": "#F0DFAE",
         "Water": "#6CB8D8", "Wood": "#C79A68", "Rubber": "#C98467", "Tile": "#E4DED0", "Turf": "#8CC46A", "Plastic": "#D8C9A8", "Metal": "#9AA3A8", "Plaster": "#F2E2B4", "Hedge": "#6FA557", "Leaf": "#6FA557"}
AGAC = ("Tree", "Sakura", "Palmiye", "Cami_", "SahilCami", "Shrub")
ATLA = ("SM_BackdropHills", "SM_TrainCar", "SM_TrainBoard", "SM_UtilityPole", "SM_CatenaryPole", "SM_StreetLamp", "SM_Cable", "SM_Cloud")


def renk(h): return tuple(int(h[i:i + 2], 16) for i in (5, 3, 1))
def nokta(P): return np.round(np.stack([(P[..., 0] - X0) * S * K, (Y1 - P[..., 1]) * S * K], -1) * 16).astype(np.int32)


def main():
    bul = {p.stem: p for p in (KOK / "RawAssets/Meshes").rglob("*.glb")}; on = {}; W, H = int(EN * S * K), int(BOY * S * K)
    im = np.full((H, W, 3), renk("#B9D59A"), np.uint8); zemin, bina, kucuk, agac = [], [], [], []; bilinmeyen = set()
    for ad in "neighborhood meydan park carsi okul sahil baglanti".split():
        for i in json.loads((KOK / f"Content/Data/{ad}_layout.json").read_text())["instances"]:
            n = i["mesh"]
            if n not in bul or n.startswith(ATLA): continue
            if n not in on: on[n] = glb(bul[n])
            P, M = on[n]; a = math.radians(i.get("yaw", 0)); c, s = math.cos(a), math.sin(a); k = i.get("scale", 1)
            Q = P @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) * k + np.array(i["at"])
            if any(q in n for q in AGAC) and n != "SM_CamiAna": agac.append((i["at"], np.ptp(Q[..., 0]) / 2, "Sakura" in n)); continue
            if "Ground" in n or n in ("SM_TrackSeg", "SM_Iskele", "SM_CamiAvlu"): zemin.append((Q, np.full(len(Q), "M_Water") if "Deniz" in n else M))
            elif Q[..., 2].max() - i["at"][2] > 2.6 and np.ptp(Q[..., 0]) * np.ptp(Q[..., 1]) > 9: bina.append((n, Q, i.get("tag") == "arka" or "Backdrop" in n))
            elif np.ptp(Q[..., 0]) * np.ptp(Q[..., 1]) > .5: kucuk.append(Q)
    T = np.concatenate([q for q, _ in zemin]); M = np.concatenate([m for _, m in zemin]); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 2]; sec = np.nonzero(N > 1e-5)[0]
    for t in sec[np.argsort(T[sec][:, :, 2].mean(1), kind="stable")]:
        r = next((v for q, v in ZEMIN.items() if q in M[t]), None)
        if r is None: bilinmeyen.add(str(M[t])); continue
        cv2.fillConvexPoly(im, nokta(T[t]), renk(r), cv2.LINE_AA, 4)
    im = cv2.medianBlur(im, 5)

    def maske(Q):
        m = np.zeros((H, W), np.uint8)
        for t in nokta(Q): cv2.fillConvexPoly(m, t, 255, cv2.LINE_8, 4)
        return m
    def bas(m, r, a=1.0): w = (m.astype(np.float32) / 255 * a)[..., None]; im[:] = (im * (1 - w) + np.array(r, np.float32) * w).astype(np.uint8)
    for Q in kucuk: cv2.fillConvexPoly(im, cv2.convexHull(nokta(Q.reshape(-1, 3))), renk("#C7B9A2"), cv2.LINE_AA, 4)
    for arka in (True, False):
        ms = np.zeros((H, W), np.uint8); cati = []
        for n, Q, ar in bina:
            if ar != arka: continue
            m = maske(Q); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); ms |= m; cati.append((n, m))
        bas(cv2.GaussianBlur(np.roll(ms, (10, 8), (0, 1)), (15, 15), 0), renk("#4A4038"), .35)
        for n, m in cati:
            r = "#D8CFC0" if arka else "#8FBF6C" if "Tunnel" in n else "#7FA9D6" if "Station" in n else "#F2A65A" if "Cami" in n else "#F3EBDD"; bas(m, renk(r)); q, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(im, q, -1, renk("#B9AC98" if arka else "#7A6A5A"), 3, cv2.LINE_AA)
    for at, r, pembe in agac:
        p = (int((at[0] - X0) * S * K), int((Y1 - at[1]) * S * K)); r = int(min(max(r * .72, .5), 2.6) * S * K)
        cv2.circle(im, (p[0] + 4, p[1] + 5), r, renk("#6F8F55"), -1, cv2.LINE_AA); cv2.circle(im, p, r, renk("#F3B7C8" if pembe else "#79B35E"), -1, cv2.LINE_AA); cv2.circle(im, (p[0] - r // 3, p[1] - r // 3), max(1, r // 2), renk("#FAD3DE" if pembe else "#94C878"), -1, cv2.LINE_AA)
    im = cv2.resize(im, (W // K, H // K), interpolation=cv2.INTER_AREA); cv2.imwrite(str(KOK / "Content/UI/Harita.png"), im, [cv2.IMWRITE_PNG_COMPRESSION, 9]); print("[harita]", im.shape, len(bina), "bina,", len(agac), "ağaç; rengi olmayan:", sorted(bilinmeyen))


if __name__ == "__main__": main()
