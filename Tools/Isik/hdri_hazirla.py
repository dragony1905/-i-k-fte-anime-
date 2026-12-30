"""Gerçek HDRI'leri oyunun gökyüzü ışığına hazırlar: RawAssets/Hdri/*.exr -> RawAssets/Textures/T_Hdri.exr

Kaynaklar Poly Haven'ın CC0 HDRI'leridir (@pmndrs/assets 1.7.0 paketinden, 512x256; Docs/VARLIK_LISANSLARI.md).
Çıktı: alt alta beş dilim (gece, alacakaranlık, akşam, gündüz, kapalı hava), 512 x 1280, yarım duyarlıklı ışıma.
  - Güneş dilimin ortasına (u = 0,5) çevrilir; oyunda güneşin yönüne göre döndürülür.
  - Güneş yuvarlağı bastırılır: onu yönlü ışık ve gölge haritası verir, iki kez aydınlatmasın.
  - Ufkun altı bizim caddenin zeminidir (çimen ya da çöl değil): asfalt/kaldırım rengi x gökyüzünden aldığı ışık.
  - Her dilimin ortalama aydınlatması 1'dir; parlaklığı ve saatin rengini oyun verir (World/KofteSky.cpp, HdriTint).
Kullanım: python3 Tools/Isik/hdri_hazirla.py [önizleme.jpg]
"""
import os
import sys

import bpy
import cv2
import numpy as np

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DILIM = ["gece", "alacakaranlik", "aksam", "gunduz", "kapali"]          # M_Sky içindeki sıra ile aynı (KofteMaterials.cpp, HdriCode)
W, H = 512, 256
ZEMIN = np.array([.46, .445, .43], np.float32)                          # açık kaldırım + asfalt; gölgedeki yüzler kararmasın diye biraz açık
NOTR = .55                                                              # HDRI'nin kendi ortalama renginin ne kadarı nötrlenir
LUM = np.array([.2126, .7152, .0722], np.float32)


def oku(ad):
    im = bpy.data.images.load(os.path.join(KOK, "RawAssets", "Hdri", ad + ".exr"))
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    a = np.maximum(a.reshape(h, w, 4)[::-1, :, :3], 0)
    return a if (w, h) == (W, H) else cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)


TH = (np.arange(H) + .5) / H * np.pi                                    # tepeden açı
PH = ((np.arange(W) + .5) / W - .5) * 2 * np.pi                         # güneşe göre yatay açı
YON = np.stack([np.sin(TH)[:, None] * np.cos(PH), np.sin(TH)[:, None] * np.sin(PH), np.cos(TH)[:, None] * np.ones(W)], 2).astype(np.float32)
DA = (np.sin(TH) * (np.pi / H) * (2 * np.pi / W))[:, None].astype(np.float32)


def isinim(a, n):
    """n'e bakan yüzeyin aldığı ışık / pi (renk)."""
    c = np.maximum(YON @ np.asarray(n, np.float32), 0) * DA
    return (a * c[..., None]).sum((0, 1)) / np.pi


def hazirla(ad):
    a = oku(ad)
    ust = slice(0, H // 2)
    # güneş yönü: yumuşatılmış en parlak bölgenin yatay konumu
    L = a @ LUM
    b = cv2.GaussianBlur(np.concatenate([np.minimum(L, np.percentile(L, 99.7))] * 3, 1), (0, 0), 14)[ust, W:2 * W]
    a = np.roll(a, W // 2 - int(np.unravel_index(b.argmax(), b.shape)[1]), 1)
    # güneş yuvarlağını bastır: rengi kalsın, çevresinin üstüne çıkmasın
    L = a @ LUM
    tavan = np.percentile(L[ust], 97.0) * 1.35
    k = np.where(L > tavan, tavan * (1 + .35 * np.log1p(np.maximum(L / tavan - 1, 0))) / np.maximum(L, 1e-6), 1)
    a = a * k[..., None].astype(np.float32)
    # zemin
    gok = a.copy()
    gok[H // 2:] = 0
    g = ZEMIN * isinim(gok, (0, 0, 1))
    t = np.clip((TH / np.pi * 180 - 90.5) / 9.0, 0, 1)
    t = (t * t * (3 - 2 * t))[:, None, None].astype(np.float32)
    if ad == "gunduz":                                                  # kaynağın altı gökyüzünün aynası: ufuktan hemen sonra zemin
        t = np.clip((TH / np.pi * 180 - 89.5) / 3.0, 0, 1)[:, None, None].astype(np.float32)
    a = a * (1 - t) + g * t
    # ortalama aydınlatma 1, ortalama renk nötre yaklaşır
    yan = np.mean([isinim(a, (np.cos(q), np.sin(q), 0)) for q in np.linspace(0, 2 * np.pi, 8, endpoint=False)], 0)
    m = (isinim(a, (0, 0, 1)) + 2 * yan + isinim(a, (0, 0, -1))) / 4
    l0 = float(m @ LUM)
    a = a * (1 + NOTR * (l0 / m - 1)) / l0
    yan = np.mean([isinim(a, (np.cos(q), np.sin(q), 0)) for q in np.linspace(0, 2 * np.pi, 8, endpoint=False)], 0)
    print(f"{ad:14s} üst {np.round(isinim(a, (0, 0, 1)), 2)} yan {np.round(yan, 2)} alt {np.round(isinim(a, (0, 0, -1)), 2)} güneşe {np.round(isinim(a, (1, 0, 0)), 2)} tepe {a.max():.1f}")
    return a.astype(np.float32)


def main():
    A = np.concatenate([hazirla(d) for d in DILIM], 0)
    im = bpy.data.images.new("T_Hdri", W, H * len(DILIM), alpha=False, float_buffer=True, is_data=True)
    im.pixels.foreach_set(np.concatenate([A[::-1], np.ones((*A.shape[:2], 1), np.float32)], 2).astype(np.float32).ravel())
    sc = bpy.context.scene
    s = sc.render.image_settings
    s.file_format, s.color_mode, s.color_depth, s.exr_codec = "OPEN_EXR", "RGB", "16", "ZIP"
    sc.view_settings.view_transform = "Raw" if "Raw" in [v.name for v in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    out = os.path.join(KOK, "RawAssets", "Textures", "T_Hdri.exr")
    im.save_render(out, scene=sc)
    geri = bpy.data.images.load(out)
    q = np.empty(W * H * len(DILIM) * 4, np.float32)
    geri.pixels.foreach_get(q)
    q = q.reshape(H * len(DILIM), W, 4)[::-1, :, :3]
    print("T_Hdri.exr", tuple(geri.size), os.path.getsize(out) // 1024, "KB, en büyük sapma", float(np.abs(q - A).max() / A.max()))
    if len(sys.argv) > 1:
        t = np.clip(A * .55, 0, None)
        t = np.clip(t / (1 + t * .35), 0, 1) ** (1 / 2.2)
        cv2.imwrite(sys.argv[1], (t[:, :, ::-1] * 255).astype(np.uint8))


if __name__ == "__main__":
    main()
