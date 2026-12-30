"""Ana karakter: SK_Player. Sahibin tasarım paftasındaki kızın Blender'da kodla kurulan modeli.

Ağ ve dokular hero_*.py dosyalarında üretilir (baş, saç, kıyafet, eller, bacak + ayakkabı); iskelet ilk karakterin
iskeletidir, bu yüzden bütün animasyonlar, temas noktaları ve müşteriler aynen çalışır.
Çalıştırma: python3 Tools/Blender/char_player.py [dokular] [model] [blend]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import char_common as C  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "..", "RawAssets", "Characters", "Textures"))
OPEN = ("Neutral", "Smile", "Surprised", "Sad", "Angry", "Talk1", "Talk2")
CLOSED = ("HappyClosed", "Blink")
SLOTS = ["M_Player_Body", "M_Player_Face", "M_Player_Outfit", "M_Player_Hair"]


def textures():
    import hero_build
    hero_build.textures()
    print("[doku] ana karakter:", len([x for x in os.listdir(OUT) if x.startswith("T_Player")]), "dosya")


def build(C):
    """Sahneye ana karakteri kurar (arm, ob). Malzeme sırası: gövde, yüz, kıyafet, saç."""
    import bpy
    import hero_build
    arm, old = C.import_source()                 # yalnız iskeleti kullanılır
    me = old.data
    bpy.data.objects.remove(old, do_unlink=True)
    bpy.data.meshes.remove(me)
    ob = hero_build.mesh("SK_Player", arm)
    assert [m.name for m in ob.data.materials] == SLOTS, [m.name for m in ob.data.materials]
    return arm, ob


def model():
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
               license=C.LIC_OWNER, source="Tools/Blender/char_player.py + hero_*.py (tasarım: proje sahibinin karakter paftası)",
               note="Karakter tasarımı proje sahibinindir; ağ, dokular ve ifadeler bu proje için kodla üretildi. "
                    "Paftadaki ayakkabının yan işareti tanınmış bir markayı andırdığı için yerine özgün dalga motifi kondu.")
    print("[karakter] SK_Player", C.tri_count([ob]), "üçgen,", len(ob.data.vertices), "köşe,", len(arm.data.bones), "kemik,", os.path.getsize(fbx) // 1024, "KB fbx,", os.path.getsize(glb) // 1024, "KB glb")


def blend(path=None, packed=False, clips=("Idle", "Walk", "Run", "Wave", "Happy", "Talk1", "Serve", "Knead", "WrapRoll", "SitIdle")):
    """Blender dosyası: iskeletli karakter + birkaç klip (eylem olarak). packed: dokular dosyanın içinde."""
    import bpy
    import char_anim as A
    import char_clips as L
    C.reset()
    arm, ob = build(C)
    rig = A.Rig(arm)
    L.setup(rig)
    for nm in clips:
        _, act = A.bake_action(rig, nm)
        act.use_fake_user = True
    act = next(a for a in bpy.data.actions if a.name.endswith("Idle") and "Sit" not in a.name)
    C.assign_action(arm, act)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 0, int(act.frame_range[1])
    path = path or os.path.join(C.SRC, "AnaKarakter.blend")
    if packed:
        bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True, relative_remap=True)
    if not packed:
        bpy.ops.file.make_paths_relative()
        bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    print("[blend]", path, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    a = sys.argv[1:] or ["dokular", "model"]
    if "dokular" in a:
        C.reset()
        textures()
    if "model" in a:
        model()
    if "blend" in a:
        blend()
