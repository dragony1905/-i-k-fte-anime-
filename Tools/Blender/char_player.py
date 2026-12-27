"""Ana karakter: SK_Player (sahibin modeli). Ağ, UV, saç, kıyafet, yüz aynen korunur.

Yapılanlar: yüzeysiz köşeler temizlenir, UE5 "root" kemiği eklenir, dokular düzenlenir, N/ORM türetilir,
yüz sistemi (iris katmanı + 9 ifade) üretilir, FBX (cm) ve GLB (m) yazılır.
Çalıştırma: python3 Tools/Blender/char_player.py [dokular] [model]
"""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2  # noqa: E402
import numpy as np  # noqa: E402
import char_face as F  # noqa: E402
import char_textures as T  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.abspath(os.path.join(HERE, "..", "..", "RawAssets", "Characters", "Source"))
OUT = os.path.abspath(os.path.join(HERE, "..", "..", "RawAssets", "Characters", "Textures"))
OPEN = ("Neutral", "Smile", "Surprised", "Sad", "Angry", "Talk1", "Talk2")
CLOSED = ("HappyClosed", "Blink")


def _blend(orig, model0, model1, grow=7):
    """Yalnız ifadenin değiştirdiği bölgede yeni çizim; kalan her piksel sahibin özgün dokusu."""
    d = np.abs(model0.astype(np.int16) - model1.astype(np.int16)).max(2) > 2
    d = cv2.dilate(d.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grow, grow)))
    return np.where(d[:, :, None] > 0, model1, orig).astype(np.uint8)


def textures():
    os.makedirs(OUT, exist_ok=True)
    f = F.Face()
    orig = F.load(os.path.join(SRC, "Karakter_Yuz.png"))[:, :, :3]
    shutil.copyfile(os.path.join(SRC, "Karakter_Yuz.png"), os.path.join(OUT, "T_Player_Face_BC.png"))
    shutil.copyfile(os.path.join(SRC, "Karakter_Govde.png"), os.path.join(OUT, "T_Player_Body_BC.png"))
    m0 = f.draw("Default")[:, :, :3]
    F.save(os.path.join(OUT, "T_Player_Iris_BC.png"), f.iris_layer("Default"))

    def noiris(expr, base):
        """base: ifadenin tam dokusu; göz açıklığı içi irissiz çizimle değiştirilir, alfa = açıklık."""
        im = f.draw(expr, iris=False)
        near = cv2.dilate((im[:, :, 3] > 0).astype(np.uint8), np.ones((5, 5), np.uint8))[:, :, None] > 0
        rgb = np.where(near, im[:, :, :3], base)
        return np.concatenate([rgb, im[:, :, 3:4]], 2).astype(np.uint8)
    F.save(os.path.join(OUT, "T_Player_Face_NoIris_BC.png"), noiris("Default", orig))
    for e in OPEN + CLOSED:
        full = _blend(orig, m0, f.draw(e)[:, :, :3])
        if e == "Smile":   # sahibin kendi hafif gülüş dokusu
            full = F.load(os.path.join(SRC, "Karakter_Yuz_HafifGulus.png"))[:, :, :3]
        F.save(os.path.join(OUT, f"T_Player_Face_{e}_BC.png"), full)
        if e in OPEN:
            F.save(os.path.join(OUT, f"T_Player_Face_{e}_NoIris_BC.png"), noiris(e, full))
    N, ORM = T.player_body_maps(F.load(os.path.join(SRC, "Karakter_Govde.png"))[:, :, :3])
    T.save_jpg(os.path.join(OUT, "T_Player_Body_N.jpg"), N, 90)
    T.save_jpg(os.path.join(OUT, "T_Player_Body_ORM.jpg"), ORM, 90)
    N, ORM = T.face_maps(f.mask("Default"), orig)
    T.save_jpg(os.path.join(OUT, "T_Player_Face_N.jpg"), N, 94)
    T.save_jpg(os.path.join(OUT, "T_Player_Face_ORM.jpg"), ORM, 94)
    print("[doku] ana karakter:", len([x for x in os.listdir(OUT) if x.startswith("T_Player")]), "dosya")


def fix_skirt(C, ob):
    """Etek, önlük ve happi ucu ağırlıkları: kaynakta %76 kalçaya bağlıydı, oturunca uyluk kumaşı deliyordu.
    Ağ değişmez; kumaş aşağı indikçe uyluğu daha çok izler, yürürken de bacakla birlikte salınır."""
    names = [g.name for g in ob.vertex_groups]
    W = C.weights_np(ob, names)
    co, me = C.verts_np(ob.data), ob.data
    uv, lv = C.uv_np(me), C.loops_np(me)
    vu = np.zeros((len(co), 2))
    vu[lv] = uv
    ss = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))  # noqa: E731
    z = co[:, 2]
    etek = (vu[:, 0] > .200) & (vu[:, 0] < .386) & (vu[:, 1] > .136) & (vu[:, 1] < .390)
    onluk = (vu[:, 0] < .1975) & (vu[:, 1] < .437) & (z < .985)
    happi = (vu[:, 1] > .69) & (vu[:, 0] < .59) & (z < .965)
    hi, ul, ur = names.index("Hips"), names.index("LeftUpperLeg"), names.index("RightUpperLeg")
    for m, top, bot, k in ((etek, .985, .800, .88), (onluk, .975, .800, .88), (happi, .955, .860, .42)):
        w = k * ss((top - z[m]) / (top - bot))
        L = ss(co[m, 0] / .16 + .5)
        keep = W[m].copy()
        keep[:, [ul, ur]] = 0
        keep[:, hi] += 1 - keep.sum(1)
        keep *= (1 - w)[:, None]
        keep[:, ul] += w * L
        keep[:, ur] += w * (1 - L)
        W[m] = keep
    C.set_weights(ob, W, names)


def build(C):
    """Sahneye ana karakteri kurar (arm, ob)."""
    arm, ob = C.import_source()
    fix_skirt(C, ob)
    ob.name = ob.data.name = "SK_Player"
    p = lambda n: os.path.join(OUT, n)  # noqa: E731
    body = C.material("M_Player_Body", p("T_Player_Body_BC.png"), p("T_Player_Body_N.jpg"), p("T_Player_Body_ORM.jpg"), normal=0.7)
    face = C.material("M_Player_Face", p("T_Player_Face_BC.png"), p("T_Player_Face_N.jpg"), p("T_Player_Face_ORM.jpg"), normal=0.6)
    old = [m.name for m in ob.data.materials]
    assert old == ["Govde", "Yuz"], old
    ob.data.materials[0], ob.data.materials[1] = body, face
    return arm, ob


def model():
    import char_common as C
    C.reset()
    arm, ob = build(C)
    fbx, glb = os.path.join(C.CHAR, "SK_Player.fbx"), os.path.join(C.CHAR, "SK_Player.glb")
    C.export_char_fbx(arm, [ob], fbx)
    C.export_glb(arm, [ob], glb)
    lo, hi = C.bounds([ob])
    C.manifest("SK_Player", category="Characters", type="skeletal", fbx=C.rel(fbx), glb=C.rel(glb), triangles=C.tri_count([ob]),
               vertices=len(ob.data.vertices), bones=len(arm.data.bones), dimensions_m=[round(float(v), 3) for v in hi - lo],
               materials=[m.name for m in ob.data.materials],
               textures=sorted(C.rel(os.path.join(OUT, x)) for x in os.listdir(OUT) if x.startswith("T_Player")),
               face=dict(slot="M_Player_Face", expressions=["Default"] + list(OPEN + CLOSED),
                         note="NoIris dokusunun alfası göz açıklığıdır. renk = lerp(NoIris.rgb, Iris(uv - bakis).rgb * golge, Iris.a * NoIris.a); "
                              "golge: V > 0.5083 ise #6A3636 ile 0.276 karışım (kapak gölgesi). Bakış sınırı: u +-0.018, v +-0.012. "
                              "Göz ve ağız farklı ifadelerden alınabilir: V < 0.259 ağız, üstü göz/kaş."),
               license=C.LIC_OWNER, source="Tools/Blender/char_player.py + RawAssets/Characters/Source/CigkofteKizi.fbx",
               note="Tasarım proje sahibinindir; yalnız root kemiği eklendi, yüzeysiz 664 köşe silindi, N/ORM ve ifade dokuları türetildi.")
    print("[karakter] SK_Player", C.tri_count([ob]), "üçgen,", len(arm.data.bones), "kemik,", os.path.getsize(fbx) // 1024, "KB fbx,", os.path.getsize(glb) // 1024, "KB glb")


if __name__ == "__main__":
    a = sys.argv[1:] or ["dokular", "model"]
    if "dokular" in a:
        textures()
    if "model" in a:
        model()
