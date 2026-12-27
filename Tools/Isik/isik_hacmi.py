"""Mahallenin ışık hacmi: telefonda Lumen yerine kullanılan, önceden hesaplanmış iki küçük 3B doku.

  V_Sky      : gökyüzünün ne kadarının göründüğü (küresel harmonik L1). RGB = yön + 0,5, A = açıklık. Saçak altı, ara sokak, dükkân içi kararır.
  V_Lamp     : RGB gece yanan sokak lambası, tabela, fener ve vitrinlerin ışığı (duvarların gölgesiyle); A gündüz de yanan
               dükkân içi lambaları (karekök kodlu).
Dilimler (z) alt alta tek PNG'dedir; KofteImport bunları UVolumeTexture yapar. Sınırlar World/KofteSky ve KofteMaterials.cpp ile aynı.
Kullanım: python3 Tools/Isik/isik_hacmi.py            (gerekli: numpy, numba, opencv, embreex)
"""
import glob, json, math, os, struct, sys, time
import cv2
import numba as nb
import numpy as np
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LO, HI = np.array([-46.0, -17.0, 0.0]), np.array([46.0, 44.0, 8.0])   # metre, plan ekseni (+Y kuzey)
N = np.array([256, 176, 16])
EMAX = 6.0                                                             # dokudaki 1,0 kaç lüks
MATS = json.load(open(os.path.join(ROOT, "RawAssets/materials.json"), encoding="utf-8"))["materials"]
FILES = {os.path.basename(p)[:-4]: p for p in glob.glob(os.path.join(ROOT, "RawAssets/Meshes/**/*.glb"), recursive=True)}
_cache = {}


def kind(mat):                                       # 0 opak, 1 yaprak (ışığın yarısını geçirir), None ışığı kesmez
    p = MATS.get(mat, {}).get("ue_parent", "M_Master_Opaque")
    if p == "M_Master_Glass" or (p == "M_Master_Emissive" and mat != "M_WindowGlow"): return None
    return 1 if p == "M_Master_Masked" else 0


def load(name):                                      # GLB -> {tür: üçgenler (n,3,3)}, z yukarı
    if name in _cache: return _cache[name]
    b = open(FILES[name], "rb").read(); l = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + l]); d = b[28 + l:]

    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; w = {"SCALAR": 1, "VEC3": 3}[a["type"]]
        t = {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}[a["componentType"]]
        return np.frombuffer(d, t, a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, w)
    out = {0: [], 1: []}
    for n in j["nodes"]:
        if "mesh" not in n: continue
        assert not set(n) & {"matrix", "rotation", "scale", "translation"}, name
        for p in j["meshes"][n["mesh"]]["primitives"]:
            k = kind(j["materials"][p["material"]]["name"])
            if k is None: continue
            v = acc(p["attributes"]["POSITION"]).astype(np.float64); v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
            out[k].append(v[acc(p["indices"])[:, 0].astype(np.int64)].reshape(-1, 3, 3))
    _cache[name] = {k: (np.concatenate(v) if v else np.zeros((0, 3, 3))) for k, v in out.items()}
    return _cache[name]


def world():
    tris = {0: [], 1: []}; lights = []
    for f in ("neighborhood_layout", "shop_layout"):
        s = json.load(open(os.path.join(ROOT, "Content/Data", f + ".json"), encoding="utf-8")); o = np.array(s.get("origin_world", [0, 0, 0]), float)
        for i in s["instances"]:
            t = i.get("tag") or ""
            if t == "tren" or ":" in t: continue
            a = math.radians(i.get("yaw", 0)); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]) * i.get("scale", 1)
            for k, v in load(i["mesh"]).items(): tris[k].append(v @ R.T + np.array(i["at"], float) + o)
        for l in s["lights"]:
            if ":" in (l.get("tag") or ""): continue
            if f[0] == "s" and l["type"] == "interior": continue                    # dükkânın içi oyun durumuna bağlı (Room)
            lights.append((np.array(l["at"], float) + o, l))
    return {k: np.concatenate(v).astype(np.float32) for k, v in tris.items()}, lights


def scene(t):
    s = rs.EmbreeScene(); TriangleMesh(s, t); return s


def free(sc, o, d, far):                             # ışın serbest mi (1/0); yaprak yarı geçirgen
    r = np.ones(len(o), np.float32)
    for k, s in sc.items():
        hit = s.run(o.astype(np.float32), d.astype(np.float32), dists=far.astype(np.float32), query="OCCLUDED") != -1
        r *= np.where(hit, 0.0 if k == 0 else 0.45, 1.0)
    return r


@nb.njit(cache=True)
def dilate(v, ok, rounds):                           # duvar içindeki hücreler komşularından dolar: sızıntı ve kara leke olmaz
    nx, ny, nz, c = v.shape
    for _ in range(rounds):
        nv, nok, left = v.copy(), ok.copy(), 0
        for x in range(nx):
            for y in range(ny):
                for z in range(nz):
                    if ok[x, y, z]: continue
                    w = 0.0; s = np.zeros(c)
                    for i in range(max(0, x - 1), min(nx, x + 2)):
                        for j in range(max(0, y - 1), min(ny, y + 2)):
                            for k in range(max(0, z - 1), min(nz, z + 2)):
                                if ok[i, j, k]: w += 1.0; s += v[i, j, k]
                    if w > 0: nv[x, y, z] = s / w; nok[x, y, z] = True
                    else: left += 1
        v, ok = nv, nok
        if not left: break
    return v, ok


def main():
    t0 = time.time(); tris, lights = world(); print({k: len(v) for k, v in tris.items()}, "üçgen,", len(lights), "ışık")
    sc = {k: scene(v) for k, v in tris.items() if len(v)}
    step = (HI - LO) / N; ax = [LO[i] + (np.arange(N[i]) + 0.5) * step[i] for i in range(3)]
    P = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3); M = len(P)
    # --- katı içinde kalan hücreler: ışınların çoğu yüzeylerin arkasına çarpar
    probe = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float); probe /= np.linalg.norm(probe, axis=1)[:, None]
    back = np.zeros(M, np.float32)
    for d in probe:
        h = sc[0].run(P.astype(np.float32), np.repeat(d[None], M, 0).astype(np.float32), query="INTERSECT", output=1)
        back += ((h["primID"] != -1) & ((h["Ng"] @ d) * NG_SIGN > 0))
    ok = (back < 0.45 * len(probe)); print(f"katı içi {100 * (1 - ok.mean()):.1f} %  {time.time() - t0:.0f} sn")
    # --- gökyüzü açıklığı: üst yarımkürede 128 yön (Fibonacci)
    S = 128; i = np.arange(S) + 0.5; z = i / S; a = math.pi * (1 + 5 ** 0.5) * i; r = np.sqrt(1 - z * z); D = np.stack([np.cos(a) * r, np.sin(a) * r, z], 1)
    v0 = np.zeros(M, np.float32); v1 = np.zeros((M, 3), np.float32); far = np.full(M, 60.0)
    for d in D:
        f = free(sc, P, np.repeat(d[None], M, 0), far); v0 += f; v1 += f[:, None] * d.astype(np.float32)
    v0 /= S; v1 /= S
    sky = np.stack([2 * v1[:, 0], 2 * v1[:, 1], v1[:, 2] - 0.5 * v0, v0], 1).astype(np.float64); print(f"gökyüzü: ortalama açıklık {v0[ok].mean():.2f}  {time.time() - t0:.0f} sn")
    # --- lambalar: oyundaki PointLight ile aynı güç ve azalma (World/KofteSet.cpp), yumuşak gölge
    lamp = np.zeros((M, 4)); rng = np.random.default_rng(3); J = rng.normal(size=(8, 3)); J = J / np.linalg.norm(J, axis=1)[:, None] * 0.14
    for at, l in lights:
        R = float(l["radius_m"]); q = at - P; d2 = (q * q).sum(1); sel = np.nonzero(d2 < R * R)[0]
        if not len(sel): continue
        vis = np.zeros(len(sel), np.float32)
        for jx in J:
            g = at + jx - P[sel]; dist = np.linalg.norm(g, axis=1); vis += free(sc, P[sel], g / dist[:, None], np.maximum(dist - 0.38, 0.01))
        d2 = d2[sel]; win = np.clip(1 - (d2 / (R * R)) ** 2, 0, 1) ** 2; up = np.clip(q[sel][:, 2] / np.sqrt(d2 + 1e-6), 0, 1)
        E = l.get("power", 1) * R * R * 0.55 / (d2 + 0.35) * win * vis / len(J) * (0.34 + 0.66 * up)
        c = np.array([int(l["color"][k:k + 2], 16) / 255 for k in (1, 3, 5)]); c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        lamp[sel, :3] += E[:, None] * c
        if l["type"] == "interior": lamp[sel, 3] += E
    print(f"lambalar: en çok {lamp.max():.1f} lüks  {time.time() - t0:.0f} sn")
    shp = (*N, -1); o3 = ok.reshape(*N)
    sky, _ = dilate(sky.reshape(shp), o3, 12); lamp, _ = dilate(lamp.reshape(shp), o3, 12)
    # hafif yumuşatma (hücre geçişleri görünmesin)
    for v in (sky, lamp):
        for c in range(v.shape[-1]):
            for z in range(N[2]): v[:, :, z, c] = cv2.GaussianBlur(v[:, :, z, c], (3, 3), 0.55)
    enc = np.concatenate([np.clip(sky[..., :3] + 0.5, 0, 1), np.clip(sky[..., 3:], 0, 1)], -1); q = np.clip(lamp / EMAX, 0, 1); q = np.where(q <= 0.0031308, q * 12.92, 1.055 * q ** (1 / 2.4) - 0.055)
    q[..., 3] = np.sqrt(np.clip(lamp[..., 3] / EMAX, 0, 1))
    enc8 = lambda v: np.concatenate([(v[:, ::-1, z] * 255 + 0.5).astype(np.uint8).transpose(1, 0, 2) for z in range(N[2])], 0)   # satır 0 = kuzey (Unreal'da -Y)
    a8, l8 = enc8(enc), enc8(q); out = os.path.join(ROOT, "RawAssets/Textures")
    cv2.imwrite(os.path.join(out, "V_Sky.png"), cv2.cvtColor(a8, cv2.COLOR_RGBA2BGRA)); cv2.imwrite(os.path.join(out, "V_Lamp.png"), cv2.cvtColor(l8, cv2.COLOR_RGBA2BGRA))
    print("yazıldı", a8.shape, l8.shape, [os.path.getsize(os.path.join(out, n)) // 1024 for n in ("V_Sky.png", "V_Lamp.png")], f"KB  {time.time() - t0:.0f} sn")
    if "--onizle" in sys.argv:                       # insan gözüyle denetim: 0. ve 3. dilim
        tile = lambda im, z: im[z * N[1]:(z + 1) * N[1]]
        g = lambda z: cv2.cvtColor(tile(a8, z)[..., 3], cv2.COLOR_GRAY2BGR); m = lambda z: cv2.cvtColor(tile(l8, z)[..., :3], cv2.COLOR_RGB2BGR)
        im = np.vstack([np.hstack([g(0), m(0)]), np.hstack([g(3), m(3)]), np.hstack([g(9), m(9)])]); cv2.imwrite("/tmp/isik.png", cv2.resize(im, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC))


NG_SIGN = 1.0
if __name__ == "__main__":
    # embree'nin yüzey yönü işareti: tek üçgenle ölçülür (üstten bakan ışın ön yüzü görür)
    t = np.array([[[-1, -1, 0], [1, -1, 0], [0, 1, 0]]], np.float32); h = scene(t).run(np.array([[0, 0, 1]], np.float32), np.array([[0, 0, -1]], np.float32), query="INTERSECT", output=1)
    NG_SIGN = 1.0 if h["Ng"][0] @ np.array([0, 0, 1.0]) > 0 else -1.0
    main()
