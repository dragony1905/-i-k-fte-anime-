#!/usr/bin/env python3
"""Malzeme panosu: her dokuyu gerçek ölçeğinde, ışık altında küp/kart üzerinde çizer (Blender, Tools/Blender/kofte_bl.py).

python3 doku_onizle.py [çıktı.jpg]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Tools", "Blender"))
sys.dont_write_bytecode = True
import kofte_bl as k  # noqa: E402

ROWS = [
    ["M_Plaster", "M_Siding", "M_FacadeTile", "M_Concrete", "M_RoofTile", "M_WoodDark", "M_WoodWarm", "M_WoodCounter"],
    ["M_Asphalt", "M_Sidewalk", "M_StonePaving", "M_RoadPaint", "M_Gravel", "M_Grass", "M_Soil", "M_Bark"],
    ["M_TileIznik", "M_TileFloor", "M_TileWhite", "M_Kilim", "M_Fabric", "M_Paper", "M_MetalPainted", "M_MetalCorrugated"],
    ["M_MetalBrushed", "M_Copper", "M_Hedge", "M_CigKofte", "M_Lettuce", "M_LemonSkin", "M_Pickle", "M_Lavash"],
]
TINT = {"M_Plaster": "#EFE5D2", "M_Siding": "#D8CDB8", "M_FacadeTile": "#C9A98C", "M_Fabric": "#C8202B", "M_MetalPainted": "#1FA6A0", "M_MetalCorrugated": "#B9C4C9", "M_Paper": "#FFF6E4"}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/tex/malzeme_panosu.jpg"
    spec = json.load(open(os.path.join(ROOT, "RawAssets", "materials.json"), encoding="utf-8"))["materials"]
    k.reset()
    m = k.Model("SM_Pano", "Decor")
    P = 1.25
    for r, row in enumerate(ROWS):
        for c, mat in enumerate(row):
            x, z = (c - 3.5) * P, (len(ROWS) - 1 - r) * P + .55
            t = TINT.get(mat, "#FFFFFF")
            tile = spec[mat]["tile_m"]
            if tile < .5:  # küçük ölçekli yiyecek dokuları: 1 m'lik karta 2 tekrar gelsin diye ağ küçültülüp büyütülür
                q = k.Model("q", "Decor"); n = 1 if mat == "M_Lavash" else 2.5
                if mat == "M_Lavash":
                    q.quad(((-.5, 0, -.5), (.5, 0, -.5), (.5, 0, .5), (-.5, 0, .5)), mat, t)
                    m.add(q, (x, -.45, z))
                else:
                    q.box((tile * n, tile * n * .5, tile * n), (0, 0, 0), mat, t, bevel=tile * n * .08, segs=3)
                    m.add(q, (x, 0, z), (0, 0, 18), (1 / (tile * n),) * 3)
            else:
                m.box((1, .5, 1), (x, 0, z), mat, t, rot=(0, 0, 18), bevel=.05, segs=3)
    # yaprak kartları önde
    for i, (mat, t) in enumerate((("M_LeavesGreen", "#FFFFFF"), ("M_LeavesSakura", "#FFFFFF"), ("M_Parsley", "#FFFFFF"))):
        q = k.Model("q", "Decor"); q.quad(((-.75, 0, 0), (.75, 0, 0), (.75, 0, 1.5), (-.75, 0, 1.5)), mat, t)
        m.add(q, (-2.6 + i * 2.6, -1.6, -1.25), (-12, 0, 0))
    ob = m.build()
    k.preview(ob, out, az=-8, el=6, zoom=1.42, env="studio", res=(1600, 1010), samples=28, lens=60)


if __name__ == "__main__":
    main()
