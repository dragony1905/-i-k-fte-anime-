"""Parçalarda derlenmemiş motor modüllerini bulur (/tmp/ubt_eksik.txt, ubt_yamasi.py yazar) ve gerçek modül adlarını "A+B" olarak yazar."""
import collections, glob, os, re
UE = os.environ.get("UE", "/ue"); gercek, kisa = {}, collections.defaultdict(set)
for f in glob.glob(UE + "/Engine/**/*.[Bb]uild.cs", recursive=True):
    ad = os.path.basename(f)[:-9]; gercek[ad.lower()] = ad
    m = re.search(r'ShortName\s*=\s*"([^"]+)"', open(f, encoding="utf-8-sig", errors="replace").read())
    if m: kisa[m[1].lower()].add(ad)
son, L = set(), os.environ.get("KOFTE_EKSIK", "/tmp/ubt_eksik.txt")
for l in open(L) if os.path.exists(L) else []:
    l = l.replace("\\", "/")
    if ".Project." in l or ".o" not in l: continue
    m = re.search(r"/(?:Development|Shipping)/(\w+)/(?:(\w+)/)?", l)
    for ad in filter(None, (m and m[1], m and m[2])):
        if ad.lower() in gercek: son.add(gercek[ad.lower()]); break
        if ad.lower() in kisa: son |= kisa[ad.lower()]; break
print("+".join(sorted(son)))
