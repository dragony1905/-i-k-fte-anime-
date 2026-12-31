"""Işık pişirme (light baking): telefonda ve tarayıcıda Lumen yerine kullanılan, önceden hesaplanmış üç 3B doku.

  V_Sky      : gökyüzünün ne kadarının göründüğü (küresel harmonik L1). RGB = yön + 0,5, A = açıklık. Saçak altı, ara sokak, dükkân içi kararır.
  V_Lamp     : RGB gece yanan sokak lambası, tabela, fener ve vitrinlerin ışığı (duvarların gölgesiyle); A gündüz de yanan
               dükkân içi lambaları (karekök kodlu).
  V_Dukkan   : dükkânın içi, 10 cm'lik hücreler. RGB = tavan ve tezgâh lambalarının ışığı (doğrudan, yumuşak gölgeli + bir sekme), ortalaması 0,5;
               A = camlardan ve kapıdan gökyüzünün ne kadarının göründüğü (karekök kodlu). Şiddeti ve rengi oyun verir (Room).
V_Sky.A ve V_Lamp.RGB bir sekme yansıyan ışığı da içerir: ışın çarptığı yüzeyin rengiyle boyanıp geri gelir.
Güneş gün boyunca hareket ettiği için pişirilmez; o gerçek zamanlı gölge haritasındadır.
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
N = np.array([368, 244, 20])
# Meydan bölgesi aynı dokunun alt bölümünde, 50 cm'lik hücrelerle durur (KofteMaterials.cpp, "Hacim" ile aynı): sütun 0-155, satır 246-355 (yukarıdan; dizide y güneyden kuzeye gittiği için ROWS - satır)
LOB, HIB, NB, ROWS = np.array([46.0, -22.0, 0.0]), np.array([124.0, 33.0, 8.0]), np.array([156, 110, 20]), 482
# Büyük park, meydanın sağında: sütun 158-289, aynı satırlar
LOC, HIC, NC, COLC = np.array([124.0, -22.0, 0.0]), np.array([190.0, 33.0, 8.0]), np.array([132, 110, 20]), 158
# Çarşı ve okul yolu: satır 358-481; sütun 0-167 ve 170-333
LOD, HID, ND = np.array([66.0, -84.0, 0.0]), np.array([150.0, -22.0, 8.0]), np.array([168, 124, 20])
LOE, HIE, NE_ = np.array([150.0, -84.0, 0.0]), np.array([232.0, -22.0, 8.0]), np.array([164, 124, 20])
LO2, HI2, N2 = np.array([-4.6, 5.6, 0.0]), np.array([4.6, 14.4, 3.4]), np.array([92, 88, 34])   # dükkânın içi
EMAX = 6.0                                                             # dokudaki 1,0 kaç lüks
MATS = json.load(open(os.path.join(ROOT, "RawAssets/materials.json"), encoding="utf-8"))["materials"]
FILES = {os.path.basename(p)[:-4]: p for p in glob.glob(os.path.join(ROOT, "RawAssets/Meshes/**/*.glb"), recursive=True)}
_cache = {}


def kind(mat):                                       # 0 opak, 1 yaprak (ışığın yarısını geçirir), None ışığı kesmez
    p = MATS.get(mat, {}).get("ue_parent", "M_Master_Opaque")
    if p == "M_Master_Glass" or (p == "M_Master_Emissive" and mat != "M_WindowGlow"): return None
    return 1 if p == "M_Master_Masked" else 0


_mean = {}


def mean(mat):                                       # malzemenin ortalama doğrusal rengi (doku x taban)
    if mat not in _mean:
        m = MATS.get(mat, {}); c = np.ones(3)
        for ext in ("jpg", "png"):
            f = os.path.join(ROOT, f"RawAssets/Textures/T_{m.get('tex')}_BC.{ext}")
            if m.get("tex") and os.path.exists(f): c = (cv2.resize(cv2.imread(f)[..., 2::-1], (32, 32), interpolation=cv2.INTER_AREA).reshape(-1, 3) / 255.0).mean(0) ** 2.2
        _mean[mat] = c * np.array(m.get("base", [1, 1, 1]), float)[:3]
    return _mean[mat]


def load(name):                                      # GLB -> {tür: üçgenler (n,3,3)}, z yukarı
    if name in _cache: return _cache[name]
    b = open(FILES[name], "rb").read(); l = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + l]); d = b[28 + l:]

    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; w = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        t = {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}[a["componentType"]]
        return np.frombuffer(d, t, a["count"] * w, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, w)
    out = {0: [], 1: []}; alb = {0: [], 1: []}
    for n in j["nodes"]:
        if "mesh" not in n: continue
        assert not set(n) & {"matrix", "rotation", "scale", "translation"}, name
        for p in j["meshes"][n["mesh"]]["primitives"]:
            k = kind(j["materials"][p["material"]]["name"])
            if k is None: continue
            v = acc(p["attributes"]["POSITION"]).astype(np.float64); v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
            ix = acc(p["indices"])[:, 0].astype(np.int64); mat = j["materials"][p["material"]]["name"]; c = np.ones((len(ix) // 3, 3)) * mean(mat)
            if "COLOR_0" in p["attributes"] and MATS.get(mat, {}).get("vcol"):
                q = acc(p["attributes"]["COLOR_0"]).astype(np.float64)[:, :3]; q /= {5121: 255.0, 5123: 65535.0}.get(j["accessors"][p["attributes"]["COLOR_0"]]["componentType"], 1.0); c = c * q[ix].reshape(-1, 3, 3).mean(1)     # glTF köşe rengi doğrusaldır
            out[k].append(v[ix].reshape(-1, 3, 3)); alb[k].append(np.clip(c, 0, .85))
    _cache[name] = {k: (np.concatenate(v), np.concatenate(alb[k])) if v else (np.zeros((0, 3, 3)), np.zeros((0, 3))) for k, v in out.items()}
    return _cache[name]


def world():
    tris = {0: [], 1: []}; col = {0: [], 1: []}; lights = []; indoor = []
    for f in ("neighborhood_layout", "shop_layout", "meydan_layout", "park_layout", "carsi_layout", "okul_layout"):
        s = json.load(open(os.path.join(ROOT, "Content/Data", f + ".json"), encoding="utf-8")); o = np.array(s.get("origin_world", [0, 0, 0]), float)
        for i in s["instances"]:
            t = i.get("tag") or ""
            if t == "tren" or ":" in t: continue
            a = math.radians(i.get("yaw", 0)); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]) * i.get("scale", 1)
            for k, v in load(i["mesh"]).items(): tris[k].append(v[0] @ R.T + np.array(i["at"], float) + o); col[k].append(v[1])
        for l in s["lights"]:
            if ":" in (l.get("tag") or ""): continue
            if f[0] == "s" and l["type"] == "interior": indoor.append((np.array(l["at"], float) + o, l)); continue   # dükkânın içi ayrı hacimde; şiddeti oyun durumuna bağlı (Room)
            lights.append((np.array(l["at"], float) + o, l))
    return {k: np.concatenate(v).astype(np.float32) for k, v in tris.items()}, {k: np.concatenate(v).astype(np.float32) for k, v in col.items()}, lights, indoor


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


def rays(n, full=False):                             # Fibonacci: üst yarımküre ya da tam küre
    i = np.arange(n) + 0.5; z = 1 - 2 * i / n if full else i / n; a = math.pi * (1 + 5 ** 0.5) * i; r = np.sqrt(1 - z * z); return np.stack([np.cos(a) * r, np.sin(a) * r, z], 1)


def solid(sc, P):                                    # katı içinde kalan hücreler: ışınların çoğu yüzeylerin arkasına çarpar
    probe = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float); probe /= np.linalg.norm(probe, axis=1)[:, None]
    back = np.zeros(len(P), np.float32)
    for d in probe:
        h = sc[0].run(P.astype(np.float32), np.repeat(d[None], len(P), 0).astype(np.float32), query="INTERSECT", output=1)
        back += ((h["primID"] != -1) & ((h["Ng"] @ d) * NG_SIGN > 0))
    return back < 0.45 * len(probe)


def lamps(sc, P, lights, keep_colour=True):          # oyundaki PointLight ile aynı güç ve azalma (World/KofteSet.cpp), yumuşak gölge
    lamp = np.zeros((len(P), 4)); rng = np.random.default_rng(3); J = rng.normal(size=(8, 3)); J = J / np.linalg.norm(J, axis=1)[:, None] * 0.14
    for at, l in lights:
        R = float(l["radius_m"]); q = at - P; d2 = (q * q).sum(1); sel = np.nonzero(d2 < R * R)[0]
        if not len(sel): continue
        vis = np.zeros(len(sel), np.float32)
        for jx in J:
            g = at + jx - P[sel]; dist = np.linalg.norm(g, axis=1); vis += free(sc, P[sel], g / dist[:, None], np.maximum(dist - 0.38, 0.01))
        d2 = d2[sel]; win = np.clip(1 - (d2 / (R * R)) ** 2, 0, 1) ** 2; up = np.clip(q[sel][:, 2] / np.sqrt(d2 + 1e-6), 0, 1)
        E = l.get("power", 1) * R * R * 0.55 / (d2 + 0.35) * win * vis / len(J) * (0.34 + 0.66 * up)
        c = np.array([int(l["color"][k:k + 2], 16) / 255 for k in (1, 3, 5)]); c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        if not keep_colour: c = c / (c @ [.2126, .7152, .0722])
        lamp[sel, :3] += E[:, None] * c
        if l["type"] == "interior": lamp[sel, 3] += E
    return lamp


def at_cells(vol, lo, hi, X):                        # hacimden üç doğrusal okuma
    n = np.array(vol.shape[:3]); g = np.clip((X - lo) / (hi - lo) * n - 0.5, 0, n - 1.001); i = g.astype(int); f = g - i; out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = np.where(dx, f[:, 0], 1 - f[:, 0]) * np.where(dy, f[:, 1], 1 - f[:, 1]) * np.where(dz, f[:, 2], 1 - f[:, 2])
                out = out + w[:, None] * vol[np.minimum(i[:, 0] + dx, n[0] - 1), np.minimum(i[:, 1] + dy, n[1] - 1), np.minimum(i[:, 2] + dz, n[2] - 1)]
    return out


def bounce(sc, alb, P, vol, lo, hi, n, far):         # bir sekme: ışının çarptığı yüzey, oradaki ışığı kendi rengiyle geri yollar
    out = np.zeros((len(P), vol.shape[-1] if vol.shape[-1] != 1 else 3), np.float32)
    for d in rays(n, True):
        D = np.repeat(d[None], len(P), 0).astype(np.float32); h = sc[0].run(P.astype(np.float32), D, dists=np.full(len(P), far, np.float32), query="INTERSECT", output=1)
        s = np.nonzero((h["primID"] != -1) & ((h["Ng"] @ d) * NG_SIGN < 0))[0]                                       # yalnızca ön yüzler
        if not len(s): continue
        X = P[s] + d * np.maximum(h["tfar"][s] - 0.15, 0)[:, None]; e = at_cells(vol, lo, hi, X); a = alb[0][h["primID"][s]]
        if e.shape[1] == 4: e = np.concatenate([e[:, :3] * a, e[:, 3:] * a.mean(1, keepdims=True)], 1)
        else: e = e * a
        out[s] += e
    return out / n


def srgb(q): return np.where(q <= 0.0031308, q * 12.92, 1.055 * np.maximum(q, 1e-9) ** (1 / 2.4) - 0.055)


def cells(lo, hi, n):
    step = (hi - lo) / n; ax = [lo[i] + (np.arange(n[i]) + 0.5) * step[i] for i in range(3)]; return np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)


def smooth(v, sig):                                  # hücre geçişleri görünmesin
    for c in range(v.shape[-1]):
        for z in range(v.shape[2]): v[:, :, z, c] = cv2.GaussianBlur(v[:, :, z, c], (3, 3), sig)
    return v


def write(name, v):                                  # dilimler alt alta, satır 0 = kuzey (Unreal'da -Y)
    a = np.concatenate([(np.clip(v[:, ::-1, z], 0, 1) * 255 + 0.5).astype(np.uint8).transpose(1, 0, 2) for z in range(v.shape[2])], 0); f = os.path.join(ROOT, "RawAssets/Textures", name + ".png")
    cv2.imwrite(f, cv2.cvtColor(a, cv2.COLOR_RGBA2BGRA)); print("yazıldı", name, a.shape, os.path.getsize(f) // 1024, "KB"); return a


def shop(sc, alb, indoor, t0):                       # dükkânın içi: 10 cm hücre
    P = cells(LO2, HI2, N2); ok = solid(sc, P).reshape(*N2); shp = (*N2, -1)
    lit = [x for x in indoor if not x[1].get("tag")]; print(len(lit), "iç lamba,", f"katı {100 * (1 - ok.mean()):.0f} %")
    e = lamps(sc, P, lit, False)[:, :3]; full, _ = dilate(e.reshape(shp), ok, 12); b1 = bounce(sc, alb, P, full, LO2, HI2, 160, 14.0); two, _ = dilate(b1.reshape(shp).astype(np.float64), ok, 12); b2 = bounce(sc, alb, P, two, LO2, HI2, 96, 14.0)
    e = e + 1.5 * (b1 + 1.6 * b2)                    # ikinci sekmeden sonrası yaklaşık
    sky = np.zeros(len(P), np.float32); D = rays(320, True); far = np.full(len(P), 60.0); D = D[D[:, 2] > -0.05]
    for d in D: sky += free(sc, P, np.repeat(d[None], len(P), 0), far)
    sky = sky / len(D); s3, _ = dilate(sky.reshape(shp).astype(np.float64), ok, 12); sb = bounce(sc, alb, P, np.repeat(s3, 3, -1), LO2, HI2, 96, 14.0).mean(1); sky = sky + 1.4 * sb
    v = np.concatenate([e, sky[:, None]], 1).reshape(shp).astype(np.float64); v, _ = dilate(v, ok, 12); v = smooth(v, 0.6)
    room = v[:, :, 6:16][ok[:, :, 6:16]]; k = room[:, :3].mean(); print(f"iç ışık ortalaması {k:.2f}, en çok {v[..., :3].max() / k:.1f} kat; pencere payı ortalama {room[:, 3].mean():.3f}  {time.time() - t0:.0f} sn")
    v[..., :3] = np.clip(v[..., :3] / k / (1 + v[..., :3] / k * 0.18) * 1.18, 0, 4) / 4                                # lamba dibi bembeyaz olmasın; 1/4 = ortalama
    v[..., 3] = np.sqrt(np.clip(v[..., 3] / 0.40, 0, 1)); v[..., :3] = srgb(v[..., :3]); return write("V_Dukkan", v)


def main():
    t0 = time.time(); tris, alb, lights, indoor = world(); print({k: len(v) for k, v in tris.items()}, "üçgen,", len(lights), "ışık")
    sc = {k: scene(v) for k, v in tris.items() if len(v)}
    a2 = shop(sc, alb, indoor, t0)
    if "--yalniz-dukkan" in sys.argv: cv2.imwrite("/tmp/isik_ic.png", cv2.resize(np.hstack([cv2.cvtColor(a2[z * N2[1]:(z + 1) * N2[1], :, :3], cv2.COLOR_RGB2BGR) for z in (1, 9, 20, 30)] + [cv2.cvtColor(a2[9 * N2[1]:10 * N2[1], :, 3], cv2.COLOR_GRAY2BGR)]), None, fx=4, fy=4)); return
    Z = [(zone(sc, alb, lights, lo, hi, n, t0), col, row) for lo, hi, n, col, row in ((LO, HI, N, 0, 0), (LOB, HIB, NB, 0, 246), (LOC, HIC, NC, COLC, 246), (LOD, HID, ND, 0, 358), (LOE, HIE, NE_, 170, 358))]; out = []
    for w in (0, 1):                                 # bölgeler tek dokuda; aralarındaki boş hücrelere kenar değeri taşar (süzgeç komşudan renk almasın)
        c = np.zeros((N[0], ROWS, N[2], 4)); c[..., :3] = 0.5
        for z, col, row in sorted(Z, key=lambda q: -q[2]):
            v = z[w]; nx, ny = v.shape[:2]; y0 = ROWS - row - ny
            if col > 0: c[col - 1, y0:y0 + ny] = v[0]
            if col + nx < N[0]: c[col + nx, y0:y0 + ny] = v[-1]
            if y0 > 0: c[col:col + nx, y0 - 1] = v[:, 0]
            if y0 + ny < ROWS: c[col:col + nx, y0 + ny] = v[:, -1]
        for z, col, row in Z: v = z[w]; nx, ny = v.shape[:2]; y0 = ROWS - row - ny; c[col:col + nx, y0:y0 + ny] = v
        out.append(c)
    a8, l8 = write("V_Sky", out[0]), write("V_Lamp", out[1]); print(f"{time.time() - t0:.0f} sn")
    if "--onizle" in sys.argv:                       # insan gözüyle denetim: 0. ve 3. dilim
        tile = lambda im, z: im[z * ROWS:(z + 1) * ROWS]
        g = lambda z: cv2.cvtColor(tile(a8, z)[..., 3], cv2.COLOR_GRAY2BGR); m = lambda z: cv2.cvtColor(tile(l8, z)[..., :3], cv2.COLOR_RGB2BGR)
        im = np.vstack([np.hstack([g(0), m(0)]), np.hstack([g(3), m(3)])]); cv2.imwrite("/tmp/isik.png", cv2.resize(im, None, fx=1.6, fy=1.6, interpolation=cv2.INTER_CUBIC))


def zone(sc, alb, lights, LO, HI, N, t0):            # bir bölgenin gökyüzü ve lamba hacmi (kodlanmış)
    P = cells(LO, HI, N); M = len(P); ok = solid(sc, P); print(f"katı içi {100 * (1 - ok.mean()):.1f} %  {time.time() - t0:.0f} sn")
    # --- gökyüzü açıklığı: üst yarımkürede 128 yön
    S = 128; v0 = np.zeros(M, np.float32); v1 = np.zeros((M, 3), np.float32); far = np.full(M, 60.0)
    for d in rays(S):
        f = free(sc, P, np.repeat(d[None], M, 0), far); v0 += f; v1 += f[:, None] * d.astype(np.float32)
    v0 /= S; v1 /= S
    print(f"gökyüzü: ortalama açıklık {v0[ok].mean():.2f}  {time.time() - t0:.0f} sn")
    lamp = lamps(sc, P, lights); print(f"lambalar: en çok {lamp.max():.1f} lüks  {time.time() - t0:.0f} sn")
    # --- bir sekme: gökyüzü payı ve lambalar aynı ışınlarla (RGB lamba, A gökyüzü)
    shp = (*N, -1); o3 = ok.reshape(*N)
    src, _ = dilate(np.concatenate([np.minimum(lamp[:, :3], 5.0), v0[:, None]], 1).reshape(shp).astype(np.float64), o3, 12); b = bounce(sc, alb, P, src, LO, HI, 48, 12.0)
    print(f"seken ışık: gökyüzü {b[ok, 3].mean():.3f}, lamba {b[ok, :3].mean():.3f}  {time.time() - t0:.0f} sn")
    lamp[:, :3] += 1.6 * b[:, :3]; s0 = np.minimum(v0 + 0.8 * b[:, 3], 1.0)
    sky = np.stack([2 * v1[:, 0], 2 * v1[:, 1], v1[:, 2] - 0.5 * v0, s0], 1).astype(np.float64)
    sky, _ = dilate(sky.reshape(shp), o3, 12); lamp, _ = dilate(lamp.reshape(shp), o3, 12); smooth(sky, 0.55); smooth(lamp, 0.55)
    enc = np.concatenate([sky[..., :3] + 0.5, sky[..., 3:]], -1); q = srgb(np.clip(lamp / EMAX, 0, 1)); q[..., 3] = np.sqrt(np.clip(lamp[..., 3] / EMAX, 0, 1))
    return enc, q


NG_SIGN = 1.0
if __name__ == "__main__":
    # embree'nin yüzey yönü işareti: tek üçgenle ölçülür (üstten bakan ışın ön yüzü görür)
    t = np.array([[[-1, -1, 0], [1, -1, 0], [0, 1, 0]]], np.float32); h = scene(t).run(np.array([[0, 0, 1]], np.float32), np.array([[0, 0, -1]], np.float32), query="INTERSECT", output=1)
    NG_SIGN = 1.0 if h["Ng"][0] @ np.array([0, 0, 1.0]) > 0 else -1.0
    main()
