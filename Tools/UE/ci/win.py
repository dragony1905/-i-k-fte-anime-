"""Windows (.exe) sürümü: GitHub'ın Windows makinesinde motoru hazırlar, bir parçasını derler ya da parçalardan .exe'yi bağlar.
  win.py hazirla                  kaynak + bağımlılıklar + UnrealBuildTool (C:/ue)
  win.py parca <i> <n> <tar>      motor modüllerinin i. parçası (yalnızca Actions önbelleğine; motor dosyası yayınlanmaz)
  win.py bagla <tar klasörü>      parçaları açar, oyunun kendi kodunu derler, .exe'yi bağlar
İçerik burada pişirilmez: Linux'taki editör hazırlar (win_icerik.sh)."""
import glob, os, pathlib, re, shutil, subprocess, sys, tarfile, time

UE, W = "C:/ue", os.environ["GITHUB_WORKSPACE"].replace("\\", "/")
CI = W + "/Tools/UE/ci"; T = "C:/tmp"; os.makedirs(T, exist_ok=True)
os.environ.update(UE=UE, KOFTE_GECMISSIZ="1", KOFTE_EKSIK=T + "/eksik.txt", DOTNET_CLI_TELEMETRY_OPTOUT="1")
PR, HEDEF = f"-Project={W}/CigKofteciSimulator.uproject", ["CigKofteciSimulator", "Win64", "Shipping"]


def say(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)


def run(cmd, log=None, ok=True, **kw):
    say("$", " ".join(map(str, cmd))[:220])
    if log:
        with open(log, "w", encoding="utf-8", errors="replace") as f: rc = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, **kw).returncode
    else: rc = subprocess.run(cmd, **kw).returncode
    if rc and ok:
        if log: tail(log, 80)
        sys.exit(f"hata: {rc}")
    return rc


def tail(log, n):
    L = open(log, encoding="utf-8", errors="replace").read().splitlines()
    for l in sorted({x for x in L if re.search(r"error|fatal|unresolved", x, re.I)})[:40]: print("  !", l[:300])
    for l in L[-n:]: print("   ", l[:300])


def ubt(args, log):                                                    # süzgecin elediği dosya gerekirse indirip yeniden dener
    dn = glob.glob(UE + "/Engine/Binaries/ThirdParty/DotNet/*/win-x64/dotnet.exe")
    for _ in range(14):
        rc = run([dn[-1] if dn else "dotnet", UE + "/Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll", *args], log, ok=False, cwd=UE + "/Engine/Source")
        if not rc: return
        m = re.search(r"(?:Source file|Could not find (?:a part of the path|file)|does not exist:|Unable to find|cannot open (?:input )?file|Cannot open include file:) '?([Cc]:[\\/]ue[\\/][^'\r\n]+)", open(log, encoding="utf-8", errors="replace").read())
        if not m: tail(log, 60); sys.exit(rc)
        y = m[1].replace("\\", "/").rstrip(".,;: ")
        while True:
            s = subprocess.run([sys.executable, CI + "/bagimlilik_getir.py", UE, y], capture_output=True, text=True).stdout.strip(); say("eksik:", y, "->", s)
            if not s.startswith("0 dosya"): break
            y = os.path.dirname(y)
            if y.endswith("/Engine"): tail(log, 60); sys.exit(rc)
    sys.exit("çok fazla eksik dosya")


def old(root, when, pick=lambda p: True):
    n = 0
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x != ".git"]
        for f in fs:
            p = d + "/" + f
            if pick(p.replace("\\", "/")):
                try: os.utime(p, (when, when)); n += 1
                except OSError: pass
    return n


T0 = 1577836800                                                        # 2020-01-01: başka makinede derlenen çıktılar güncel sayılsın


def hazirla():
    for d in ("C:/Android", "C:/hostedtoolcache/windows/CodeQL", "C:/Program Files (x86)/Android", "C:/ghcup", "C:/Program Files/dotnet/sdk-manifests", "C:/Miniconda", "C:/tools/ghc", "C:/msys64"):
        shutil.rmtree(d, ignore_errors=True)
    say("boş yer C:", shutil.disk_usage("C:/").free >> 30, "GB  D:", shutil.disk_usage(W[:3]).free >> 30, "GB")
    run(["git", "config", "--global", "core.longpaths", "true"]); run(["git", "config", "--global", "core.autocrlf", "false"])
    run(["git", "-c", "advice.detachedHead=false", "clone", "-q", "--depth", "1", "--branch", "5.9.0-release", "--filter=blob:none", "--no-checkout", "https://github.com/UnrealEngine/UnrealEngine.git", UE])
    run(["git", "sparse-checkout", "init", "--no-cone"], cwd=UE); shutil.copy(CI + "/kaynak_suzgeci.txt", UE + "/.git/info/sparse-checkout"); run(["git", "checkout", "-q"], cwd=UE)
    al = {"Win64", "win-x64", "Windows", "VS2015", "VS2017", "VS2019", "VS2022"}
    har = [x.strip() for x in open(CI + "/bagimlilik_haric.txt", encoding="utf-8") if x.strip() and not x.startswith("#") and x.strip() not in al] + ["Linux", "linux-x64", "Linux_x64", "x86_64-unknown-linux-gnu", "Wasm"]
    gd = glob.glob(UE + "/Engine/Binaries/DotNET/GitDependencies/win-x64/GitDependencies.exe")[0]
    run([gd, "--force", "--no-cache", "--threads=24", *("--exclude=" + h for h in har)], T + "/dep.log", cwd=UE); tail(T + "/dep.log", 1)
    with open(UE + "/Engine/Config/BaseEngine.ini", "a", encoding="utf-8") as f: f.write("\n[/Script/BuildSettings.BuildSettings]\nbCompileCEF3=False\nbCompileSpeedTree=False\n")
    old(UE + "/Engine", T0); old(W, T0)
    run([sys.executable, CI + "/ubt_yamasi.py", UE])
    for v in ("BuildUBT.bat",): run(["cmd", "/c", f"C:\\ue\\Engine\\Build\\BatchFiles\\{v}"], T + "/ubt.log", cwd=UE + "/Engine/Source")
    if not os.path.exists(UE + "/Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll"): tail(T + "/ubt.log", 40); sys.exit("UnrealBuildTool yok")
    ubt(["-Mode=ValidatePlatforms"], T + "/sdk.log"); tail(T + "/sdk.log", 6)
    say("hazır; boş yer", shutil.disk_usage("C:/").free >> 30, "GB")


def ara():                                                             # ara dosyaların bütün kökleri
    for r in (UE + "/Engine", W + "/Intermediate"):
        for d, _, fs in os.walk(r):
            d = d.replace("\\", "/")
            if "/Intermediate/Build/Win64/" in d + "/": yield from (d + "/" + f for f in fs)


def parca(i, n, cik):
    os.makedirs(W + "/Intermediate", exist_ok=True)
    ubt([*HEDEF, PR, "-NoDebugInfo", f"-WriteOutdatedActions={T}/h.json"], T + "/liste.log")
    if i == "0": run([sys.executable, CI + "/eylem_say.py", T + "/h.json"], ok=False)
    m = subprocess.run([sys.executable, CI + "/parca_sec.py", T + "/h.json", i, n], capture_output=True, text=True, encoding="utf-8"); say(m.stderr.strip()[-600:]); M = m.stdout.strip()
    if not M: sys.exit("modül seçilemedi")
    ubt([*HEDEF, PR, "-NoDebugInfo", "-NoLink", "-MaxParallelActions=4", "-Module=" + M], T + "/derle.log"); tail(T + "/derle.log", 4)
    pch = [p for p in ara() if p.endswith(".pch")]; open(T + f"/pch-{i}.txt", "w").write("\n".join(pch))
    son = (".obj", ".res", ".d", ".dep.json"); k = 0
    with tarfile.open(cik, "w") as t:
        t.add(T + f"/pch-{i}.txt", f"pch-{i}.txt")
        for p in ara():
            if not p.endswith(".pch") and (i == "0" or p.endswith(son)): t.add(p, "kok/" + p.replace(":", "", 1)); k += 1
    say(k, "dosya", os.path.getsize(cik) >> 20, "MB")


def bagla(yer):
    os.makedirs(W + "/Intermediate", exist_ok=True); pch = set()
    for f in sorted(glob.glob(yer + "/*.tar")):
        with tarfile.open(f) as t:
            for x in t:
                if x.name.startswith("pch-"): pch |= set(t.extractfile(x).read().decode().split()); continue
                p = x.name[4:]; p = p[0] + ":" + p[1:]; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(t.extractfile(x).read()); os.utime(p, (T0 + 86400 * (3 if p.endswith(".obj") else 1),) * 2)
        os.remove(f)
    def sahte():
        for p in pch:
            if p and ".Project." not in p and not os.path.exists(p): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write("bos"); os.utime(p, (T0 + 86400 * 2,) * 2)
    sahte(); E = T + "/eksik.txt"
    if os.path.exists(E): os.remove(E)
    ubt([*HEDEF, PR, "-NoDebugInfo", f"-WriteOutdatedActions={T}/kalan.json"], T + "/kalan.log")
    M = subprocess.run([sys.executable, CI + "/eksik_tamamla.py"], capture_output=True, text=True).stdout.strip()
    if M:
        say("tamamlanacak:", M)
        for p in pch:
            if p and os.path.exists(p) and os.path.getsize(p) < 10: os.remove(p)
        ubt([*HEDEF, PR, "-NoDebugInfo", "-NoLink", "-Module=" + M], T + "/tamam.log"); sahte(); os.path.exists(E) and os.remove(E)
    ubt([*HEDEF, PR, "-NoDebugInfo"], T + "/bagla.log"); tail(T + "/bagla.log", 6)
    for p in glob.glob(W + "/Binaries/Win64/*"): say(p, os.path.getsize(p) >> 20, "MB")
    # Dağıtılacaklar: .exe, yapı makbuzundaki Win64 kitaplıkları ve makbuzun kendisi (içerik listesi Linux'ta kullanılır)
    import json
    C = W + "/win_cikti"; shutil.rmtree(C, ignore_errors=True); os.makedirs(C + "/dosya")
    M = glob.glob(W + "/Binaries/Win64/*.target")[0]; shutil.copy(M, C + "/oyun.target"); R = json.load(open(M, encoding="utf-8-sig"))
    ac = lambda x: x.replace("$(EngineDir)", UE + "/Engine").replace("$(ProjectDir)", W)
    for x in [y["Path"] for y in R["BuildProducts"]] + [y["Path"] for y in R["RuntimeDependencies"]]:
        if not x.lower().endswith((".exe", ".dll")) or "ShaderConductor" in x or not os.path.exists(ac(x)): continue
        h = C + "/dosya/" + x.replace("$(EngineDir)", "Engine").replace("$(ProjectDir)", "CigKofteciSimulator"); os.makedirs(os.path.dirname(h), exist_ok=True); shutil.copy(ac(x), h); say(x, os.path.getsize(h) >> 10, "KB")

    # Microsoft'un dağıtılabilir C++ kitaplıkları: kurulum istemeden çalışsın
    for d in glob.glob("C:/Program Files/Microsoft Visual Studio/2022/*/VC/Redist/MSVC/*/x64/Microsoft.VC14*.CRT")[-1:]:
        for f in glob.glob(d + "/*.dll"): shutil.copy(f, C + "/dosya/CigKofteciSimulator/Binaries/Win64/")
    # Başlatıcı (Tools/Windows/baslat.c)
    vc = glob.glob("C:/Program Files/Microsoft Visual Studio/2022/*/VC/Auxiliary/Build/vcvars64.bat")[0]
    open(T + "/b.rc", "w").write(f'1 ICON "{W}/Build/Windows/Application.ico"\n'); shutil.copy(W + "/Tools/Windows/baslat.c", T + "/baslat.c")
    open(T + "/b.bat", "w").write(f'call "{vc}"\r\ncd /d C:\\tmp\r\nrc /nologo b.rc\r\ncl /nologo /utf-8 /O1 /MT baslat.c b.res /Fe:CigKofteci.exe /link /SUBSYSTEM:WINDOWS user32.lib\r\n')
    run(["cmd", "/c", "C:\\tmp\\b.bat"]); shutil.copy(T + "/CigKofteci.exe", C + "/dosya/CigKofteci.exe")


dict(hazirla=hazirla, parca=parca, bagla=bagla)[sys.argv[1]](*sys.argv[2:])
