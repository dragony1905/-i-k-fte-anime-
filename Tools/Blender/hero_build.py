"""Ana karakterin montajı: parçalar -> atlaslar -> tek iskeletli ağ (oyundaki iskelet, 4 malzeme yuvası).

Yuvalar: M_Player_Body (ten, bacak, ayakkabı), M_Player_Face (yüz sistemi), M_Player_Outfit (kıyafet), M_Player_Hair (saç).
Kullanım: char_player.py üzerinden. Tek başına: python3 Tools/Blender/hero_build.py [doku] [ao]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hero_base as H  # noqa: E402
import bpy  # noqa: E402
import char_common as C  # noqa: E402
import cv2  # noqa: E402
import hero_hair  # noqa: E402
import hero_hand  # noqa: E402
import hero_head  # noqa: E402
import hero_shoe  # noqa: E402
import hero_wear  # noqa: E402
import numpy as np  # noqa: E402

TEX = os.environ.get("HERO_DOKU", C.TEXC)          # denemelerde başka klasöre yazılabilir
SIZE = dict(Body=2048, Outfit=2048, Hair=2048)
BG = dict(Body="#F4C2B0", Outfit="#7A1A20", Hair="#4A2A22")
# birden çok yerde kullanılan alanlar: tek bir yerin gölgesi hepsine basılmasın
SHARED = ("etek", "etek_ic", "dugme", "percin", "sac0", "sac1", "sac2", "sac3", "sac4", "sac5", "sac6", "sac7", "sac_ic", "fiyonk", "kurdele", "aski")
_P = {}


def parts():
    """{malzeme: [parça]} (bir kez kurulur)."""
    if not _P:
        W = hero_wear
        head = hero_head.build()
        hair, rib = hero_hair.build()
        _P["Body"] = head[1:] + hero_hand.build() + hero_shoe.build()
        _P["Face"] = head[:1]
        _P["Outfit"] = W.build() + rib
        _P["Hair"] = hair
        n = {k: sum(p.tris() for p in v) for k, v in _P.items()}
        print("[ağ] üçgen:", n, "toplam", sum(n.values()))
    return _P


_A = {}


def atlas(tex):
    if tex not in _A:
        parts()
        _A[tex] = H.Atlas(tex, SIZE[tex], 12 if tex == "Outfit" else 6)      # kıyafette zıt renkli parçalar yan yana: uzak katmanlarda karışmasın
    return _A[tex]


def path(tex, k):
    return os.path.join(TEX, f"T_Player_{tex}_{k}")


def mats(only_color=False):
    out = {}
    for t in ("Body", "Outfit", "Hair"):
        out[t] = C.material(f"M_Player_{t}", path(t, "BC.png"), path(t, "N.jpg"), path(t, "ORM.jpg"), normal=1.0)
    out["Face"] = C.material("M_Player_Face", path("Face", "BC.png"), path("Face", "N.jpg"), path("Face", "ORM.jpg"), normal=.4)
    return out


def mesh(name, armature=None, m=None):
    """Sahneye ağ nesnesi kurar. Malzeme sırası sabit: 0 Body, 1 Face, 2 Outfit, 3 Hair."""
    P = parts()
    m = m or mats()
    uv = lambda t: (lambda p: atlas(t).uv(p.chart, p.UV))  # noqa: E731
    return H.to_object(name, [(m["Body"], P["Body"], uv("Body")), (m["Face"], P["Face"], None), (m["Outfit"], P["Outfit"], uv("Outfit")), (m["Hair"], P["Hair"], uv("Hair"))], armature)


# ------------------------------------------------------------------ ortam gölgesi (AO)
def bake_ao(size=1024, samples=40, dist=.10):
    """Tek kullanılan alanların ışık kapanmasını Cycles ile pişirir. {tex: (size,size) 0..1}; ortak alanlar 1 kalır."""
    P = parts()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    w = bpy.data.worlds.new("_ao")
    sc.world = w
    w.light_settings.distance = dist
    out = {}
    white = bpy.data.materials.new("_engel")
    allp = [(t, p) for t in ("Body", "Face", "Outfit", "Hair") for p in P[t]]
    seen = set()
    for tex in ("Body", "Outfit", "Hair"):
        A = atlas(tex)
        tgt, rest = [], []
        for t, p in allp:
            one = t == tex and p.chart is not None and p.chart.name not in SHARED and not p.name.endswith("_R") and id(p) not in seen
            (tgt if one else rest).append(p)
        img = bpy.data.images.new("_ao_" + tex, size, size, float_buffer=True, is_data=True)
        img.generated_color = (1, 1, 1, 1)
        mt = bpy.data.materials.new("_ao")
        nd = mt.node_tree.nodes.new("ShaderNodeTexImage")
        nd.image = img
        mt.node_tree.nodes.active = nd
        a = H.to_object("_hedef", [(mt, tgt, lambda p, A=A: A.uv(p.chart, p.UV))])
        b = H.to_object("_engel", [(white, rest, None)])
        C.activate(a)
        bpy.ops.object.bake(type="AO", margin=4, use_clear=False)
        q = np.empty(size * size * 4, np.float32)
        img.pixels.foreach_get(q)
        q = q.reshape(size, size, 4)[::-1, :, 0]
        for o in (a, b):
            d = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.meshes.remove(d)
        out[tex] = cv2.GaussianBlur(q, (0, 0), .8)
        print("[ao]", tex, "ortalama", round(float(q.mean()), 3))
    return out


AO_TINT = dict(Body="#C97A68", Outfit="#4A3A48", Hair="#4A2A24")


def textures(ao=True, only=("Face", "Body", "Outfit", "Hair")):
    """Dokuları boyar ve yazar."""
    import hero_face
    parts()
    os.makedirs(TEX, exist_ok=True)
    if "Face" in only:
        face_maps(hero_face.textures(TEX))
    A = {t: atlas(t).paint(BG[t]) for t in ("Body", "Outfit", "Hair") if t in only}
    if ao:
        q = bake_ao()
        for t, a in A.items():
            m = np.clip(cv2.resize(q[t], (a.size, a.size), interpolation=cv2.INTER_LINEAR), 0, 1)
            k = np.clip((1 - m) * 1.15, 0, 1) ** 1.25
            tint = H.rgb(AO_TINT[t])
            a.BC = a.BC * (1 - k[..., None] * .62 * (1 - tint))
            a.O[..., 0] = a.O[..., 0] * (.25 + .75 * m)
    for t, a in A.items():
        a.save(TEX, f"T_Player_{t}")
        print(f"[doku] {t}: {a.size} px, {a.ppm:.0f} px/m, doluluk {a.used.mean():.2f}")


def face_maps(f, size=512):
    """Yüz için düz normal ve ORM (oyundaki yüz malzemesi bunları okumaz; GLB ve Blender için)."""
    n = np.zeros((size, size, 3), np.uint8)
    n[:] = (128, 128, 255)
    o = np.zeros((size, size, 3), np.uint8)
    o[:] = (255, 158, 0)
    q = [cv2.IMWRITE_JPEG_QUALITY, 92]
    cv2.imwrite(path("Face", "N.jpg"), n[:, :, ::-1], q)
    m = cv2.resize(f.eye_mask(dict(eyes="open", top=1, bot=1, droop=0)), (size, size), interpolation=cv2.INTER_AREA)[..., None]
    o = (o * (1 - m) + np.array([255, 82, 0]) * m).astype(np.uint8)
    cv2.imwrite(path("Face", "ORM.jpg"), o[:, :, ::-1], q)


if __name__ == "__main__":
    C.reset()
    textures("ao" in sys.argv[1:] or len(sys.argv) < 2)
