"""Arayüz yazı tipini oyunda geçen karakterlere indirger: M PLUS Rounded 1c (SIL OFL 1.1).
Kullanım: python3 Tools/UI/yazi_tipi.py <M PLUS paket klasörü>   (npm: @expo-google-fonts/m-plus-rounded-1c)"""
import glob, os, re, shutil, sys
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Content", "UI", "Fonts")
src = sys.argv[1]

text = set(chr(c) for c in range(0x20, 0x17F)) | set("₺¥€·•…–—‘’“”„«»←→↑↓↔✓✕★☆♪♥°×÷±−∞▲▼◀▶●○◆■□△▽・ー「」『』、。！？：")
text |= set(chr(c) for c in range(0x3041, 0x30FF))
for pat in ("Source/**/*.cpp", "Source/**/*.h", "Content/Data/*.json"):
    for f in glob.glob(os.path.join(ROOT, pat), recursive=True):
        text |= set(re.findall(r"[\u3000-\u9fff\uff00-\uffef]", open(f, encoding="utf-8").read()))
os.makedirs(OUT, exist_ok=True)
for name, path in (("Kofte-Orta", "500Medium/MPLUSRounded1c_500Medium.ttf"), ("Kofte-Kalin", "700Bold/MPLUSRounded1c_700Bold.ttf"), ("Kofte-Baslik", "800ExtraBold/MPLUSRounded1c_800ExtraBold.ttf")):
    f = TTFont(os.path.join(src, path))
    cmap = f.getBestCmap()
    missing = sorted(c for c in text if ord(c) not in cmap and c.isprintable())
    o = subset.Options(layout_features=["kern", "mark", "mkmk", "ccmp", "locl", "palt"], name_IDs=[0, 1, 2, 3, 4, 5, 6, 13, 14], hinting=False, notdef_outline=True)
    s = subset.Subsetter(o)
    s.populate(text="".join(text))
    s.subset(f)
    dst = os.path.join(OUT, name + ".ttf")
    f.save(dst)
    print(name, os.path.getsize(dst) // 1024, "KB", len(f.getBestCmap()), "karakter; eksik:", "".join(missing)[:80])
shutil.copy(os.path.join(src, "LICENSE_FONT"), os.path.join(OUT, "LISANS_OFL.txt"))
