"""Unreal'ın kendi bağımlılık listesinden (Commit.gitdeps.xml) yalnızca istenen klasörü indirir.
GitDependencies'in --exclude süzgeci fazla eleyince eksik klasörü tamamlamak için.
Kullanım: bagimlilik_getir.py <motor kökü> <yol öneki> [...]"""
import concurrent.futures as cf, gzip, hashlib, io, os, re, stat, sys, urllib.request

root, onekler = os.path.abspath(sys.argv[1]), sys.argv[2:]
files, blobs, packs = [], {}, {}
base = "https://cdn.unrealengine.com/dependencies"
al = lambda l, k: (re.search(rf'\b{k}="([^"]*)"', l) or [None, ""])[1]
for l in open(os.path.join(root, "Engine/Build/Commit.gitdeps.xml"), encoding="utf-8-sig"):
    if "<DependencyManifest" in l: base = al(l, "BaseUrl") or base
    elif "<File " in l: files.append((al(l, "Name"), al(l, "Hash"), al(l, "IsExecutable") == "true"))
    elif "<Blob " in l: blobs[al(l, "Hash")] = (int(al(l, "Size")), al(l, "PackHash"), int(al(l, "PackOffset") or 0))
    elif "<Pack " in l: packs[al(l, "Hash")] = al(l, "RemotePath")
rel = [os.path.relpath(os.path.abspath(o), root) if os.path.isabs(o) else o.rstrip("/") for o in onekler]
al_ = [f for f in files if any(f[0] == r or f[0].startswith(r + "/") for r in rel) and not os.path.exists(os.path.join(root, f[0]))]
gerek = {}
for ad, h, x in al_: gerek.setdefault(blobs[h][1], []).append((ad, h, x))
def indir(p):
    ham = gzip.GzipFile(fileobj=io.BytesIO(urllib.request.urlopen(f"{base}/{packs[p]}/{p}", timeout=120).read())).read()
    for ad, h, x in gerek[p]:
        n, _, o = blobs[h]
        d = ham[o:o + n]
        assert hashlib.sha1(d).hexdigest() == h, ad
        t = os.path.join(root, ad)
        os.makedirs(os.path.dirname(t), exist_ok=True)
        open(t, "wb").write(d)
        if x: os.chmod(t, os.stat(t).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        os.utime(t, (1577836800, 1577836800))
    return len(gerek[p])
with cf.ThreadPoolExecutor(12) as e: n = sum(e.map(indir, gerek))
print(f"{n} dosya indirildi ({len(gerek)} paket): {' '.join(rel)}")
