#!/usr/bin/env python3
"""Aynı düzlemde üst üste binen (titreyen, z-fighting) yüzeyleri bütün şehirde arar.

Kullanım: cakisan_yuzey.py [--esik 0.003] [--izgara 0.1] [--ayrinti]
Yerleşimlerdeki bütün modeller dünyaya konur; altı ana yöne bakan üçgenler o yönün düzleminde ızgaraya örneklenir.
Aynı hücrede farklı iki yerleşimin aynı yöne bakan yüzeyi eşikten yakınsa, malzemeleri farklıysa ve üstü başka bir yüzeyle örtülü değilse kaydedilir.
0.05 m2'den büyük çiftler yazılır; 1 m2'yi geçen varsa çıkış kodu 1.
"""
import collections, json, math, pathlib, struct, sys
import numpy as np

KOK = pathlib.Path(__file__).resolve().parents[2]
TUR = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
BOY = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def arg(ad, v): return type(v)(sys.argv[sys.argv.index(ad) + 1]) if ad in sys.argv else v


def glb(yol):
    """-> (n,3,3) üçgenler (Z yukarı, metre) ve malzeme adları"""
    b = yol.read_bytes(); n = struct.unpack_from("<I", b, 12)[0]; j = json.loads(b[20:20 + n]); veri = b[20 + n + 8:]

    def oku(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; t = np.dtype(TUR[a["componentType"]]); c = BOY[a["type"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0); s = v.get("byteStride", 0)
        if s and s != t.itemsize * c: return np.stack([np.frombuffer(veri, t, c, o + s * q) for q in range(a["count"])])
        return np.frombuffer(veri, t, a["count"] * c, o).reshape(-1, c)
    U, M = [], []
    for d in j["nodes"]:
        if "mesh" not in d or d.get("name", "").startswith("UCX"): continue
        assert not any(q in d for q in ("rotation", "matrix")), yol
        for p in j["meshes"][d["mesh"]]["primitives"]:
            P = oku(p["attributes"]["POSITION"]).astype(np.float64) * d.get("scale", 1) + np.array(d.get("translation", (0, 0, 0)))
            P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1); I = oku(p["indices"]).reshape(-1, 3).astype(np.int64); U.append(P[I]); M += [j["materials"][p["material"]]["name"]] * len(I)
    return np.concatenate(U), np.array(M)


def main():
    esik, g = arg("--esik", .003), arg("--izgara", .1); bul = {p.stem: p for p in (KOK / "RawAssets/Meshes").rglob("*.glb")}; on = {}
    yer = []; T = []; S = []; mat = []; sey = {}
    for f in sorted((KOK / "Content/Data").glob("*_layout.json")):
        if f.stem.startswith("shop") or "_ic" in f.stem or "oda" in f.stem: continue
        for i in json.loads(f.read_text()).get("instances", []):
            ad = i["mesh"]
            if ad not in bul or ad == "SM_BackdropHills": continue
            if ad not in on: on[ad] = glb(bul[ad])
            P, M = on[ad]; a = math.radians(i.get("yaw", 0)); c, s = math.cos(a), math.sin(a); k = i.get("scale", 1)
            Q = P @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) * k + np.array(i["at"]); T.append(Q); S.append(np.full(len(Q), len(yer))); mat.append(M); yer.append((f.stem[:-7], ad, i["at"]))
    T = np.concatenate(T); S = np.concatenate(S); mat = np.concatenate(mat); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(N, axis=1); iyi = L > 1e-6; T, S, mat, N = T[iyi], S[iyi], mat[iyi], N[iyi] / L[iyi, None]
    cam = np.char.find(mat.astype(str), "Leaves") >= 0
    alan = collections.Counter(); ornek = {}
    for eks, yon in ((2, 1), (0, 1), (0, -1), (1, 1), (1, -1)):
        sec = np.nonzero((N[:, eks] * yon > .9995) & ~cam)[0]; u, v = [q for q in range(3) if q != eks]
        A = T[sec][:, :, [u, v]]; D = T[sec][:, :, eks].mean(1); lo = np.floor(A.min(1) / g - .5).astype(int) + 1; hi = np.floor(A.max(1) / g - .5).astype(int)
        nu, nv = np.maximum(hi[:, 0] - lo[:, 0] + 1, 0), np.maximum(hi[:, 1] - lo[:, 1] + 1, 0); say = nu * nv; parca = []
        # benzer büyüklükteki üçgenler topluca, büyükler tek tek
        sinir = np.cumsum(say); bas = 0
        while bas < len(sec):
            son = max(bas + 1, int(np.searchsorted(sinir, (sinir[bas - 1] if bas else 0) + 4_000_000))); w = np.arange(bas, son); r = np.repeat(w, say[w]); bas = son
            if not len(r): continue
            ilk = np.repeat(np.cumsum(say[w]) - say[w], say[w]); q = np.arange(len(r)) - ilk; cu = lo[r, 0] + q // np.maximum(nv[r], 1); cv = lo[r, 1] + q % np.maximum(nv[r], 1)
            px, py = (cu + .5) * g, (cv + .5) * g; B = A[r]; e = [(B[:, (h + 1) % 3, 0] - B[:, h, 0]) * (py - B[:, h, 1]) - (B[:, (h + 1) % 3, 1] - B[:, h, 1]) * (px - B[:, h, 0]) for h in range(3)]
            ic = ((e[0] >= 0) & (e[1] >= 0) & (e[2] >= 0)) | ((e[0] <= 0) & (e[1] <= 0) & (e[2] <= 0)); parca.append(np.stack([cu[ic], cv[ic], r[ic]], 1))
        X = np.concatenate(parca); d = D[X[:, 2]] * yon; o = np.lexsort((d, X[:, 1], X[:, 0])); X, d = X[o], d[o]; a, b = X[:-1], X[1:]
        ayni = (a[:, 0] == b[:, 0]) & (a[:, 1] == b[:, 1]); sa, sb = S[sec[a[:, 2]]], S[sec[b[:, 2]]]
        ust = np.zeros(len(X), bool); ust[:-1] = ayni & (d[1:] - d[:-1] < .03)  # hemen üstünde başka yüzey var
        cak = ayni & (d[1:] - d[:-1] < esik) & (sa != sb) & ~ust[1:]
        for q in np.nonzero(cak)[0]:
            c = tuple(sorted(((int(sa[q]), mat[sec[a[q, 2]]]), (int(sb[q]), mat[sec[b[q, 2]]])))); alan[(eks, c)] += g * g; K = np.zeros(3); K[[u, v]] = (a[q, :2] + .5) * g; K[eks] = d[q] * yon; ornek.setdefault((eks, c), K)
    kotu = [(v, k) for k, v in alan.most_common() if v >= .05 and k[1][0][1] != k[1][1][1]]  # aynı malzeme aynı renkte: göze görünmez
    for v, (eks, ((p, m1), (q, m2))) in kotu[:200 if "--ayrinti" in sys.argv else 40]:
        K = ornek[(eks, ((p, m1), (q, m2)))]; print(f"{v:7.2f} m2 {'xyz'[eks]} {yer[p][0]}/{yer[p][1]} ({m1}) ~ {yer[q][0]}/{yer[q][1]} ({m2})  örnek {K.round(2).tolist()}")
    print(f"ÇAKIŞAN YÜZEY: {len(yer)} eşya, {len(T):,} üçgen, {len(kotu)} çift, {sum(v for v, _ in kotu):.1f} m2"); return any(v >= 1 for v, _ in kotu)


if __name__ == "__main__": sys.exit(main())
