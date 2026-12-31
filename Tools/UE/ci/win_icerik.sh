#!/usr/bin/env bash
# Windows paketinin içeriği: Linux'taki editör Vulkan gölgelendiricileriyle pişirir, Windows makinesinde bağlanmış .exe ile birleştirir, yayına koyar.
# Önkoşul: hazirla.sh, /tmp/birlesik.tar.zst (editör), win_cikti (win.py bagla)
set -uo pipefail
UE=${UE:-/ue}; W=$GITHUB_WORKSPACE; PR="$W/CigKofteciSimulator.uproject"; export GITHUB_OUTPUT=/tmp/cikti.env
cd "$W"; for f in oyun.target dosya/CigKofteci.exe dosya/CigKofteciSimulator/Binaries/Win64/CigKofteciSimulator-Win64-Shipping.exe; do [ -s "win_cikti/$f" ] || { echo "eksik: win_cikti/$f"; find win_cikti | head -40; exit 1; }; done
Tools/UE/ci/oyun_bagla.sh || exit 1
YALNIZ="" Tools/UE/ci/oyun_aktar.sh || exit 1
# Windows makbuzu -> Linux makbuzu: sahneleme, pakete girecek motor içeriğini (yazı tipi, dil verisi) buradan okur
python3 - <<'PY' || exit 1
import json, os, subprocess, sys
W = os.environ["GITHUB_WORKSPACE"]; R = json.load(open(W + "/win_cikti/oyun.target", encoding="utf-8-sig"))
R["Platform"] = "Linux"; R["Architecture"] = "x64"; e = "$(ProjectDir)/Binaries/Linux/CigKofteciSimulator-Linux-Shipping"
R["Launch"] = e; R["BuildProducts"] = [{"Path": e, "Type": "Executable"}]
R.pop("LaunchCmd", None)
# Linux sahnelemesi adında başka platformun klasörü geçen dosyayı ve diskte olmayan dosyayı kabul etmez (hata verip durur)
YASAK = {"windows", "win32", "win64", "winarm64", "win-x64", "win-arm64", "microsoft"}
D = [d for d in R["RuntimeDependencies"] if not any(k in d["Path"].lower() for k in (".dll", ".exe", ".pdb", "win64")) and not YASAK & set(d["Path"].lower().split("/"))]
UE = os.environ.get("UE", "/ue"); ac = lambda d: d["Path"].replace("$(EngineDir)", UE + "/Engine").replace("$(ProjectDir)", W)
eksik = [ac(d) for d in D if not os.path.exists(ac(d))]
if eksik: subprocess.run([sys.executable, W + "/Tools/UE/ci/bagimlilik_getir.py", UE, *[e for e in eksik if e.startswith(UE + "/")]])
for d in D:
    if not os.path.exists(ac(d)): print("Linux'ta yok, atlandı:", d["Path"])
R["RuntimeDependencies"] = [d for d in D if os.path.exists(ac(d))]
os.makedirs(W + "/Binaries/Linux", exist_ok=True); json.dump(R, open(W + "/Binaries/Linux/CigKofteciSimulator-Linux-Shipping.target", "w"), indent=1)
f = W + "/Binaries/Linux/CigKofteciSimulator-Linux-Shipping"; open(f, "wb").write(b"\x7fELF" + bytes(4096)); os.chmod(f, 0o755)
print(len(R["RuntimeDependencies"]), "motor dosyası")
PY
# Gölgelendirici haritaları hedefin bellek düzeniyle yazılır; Windows (MSVC) düzeni değilse .exe onları yükleyemez (MemoryImage.cpp, LoadFromArchive)
I="$UE/Engine/Config/Linux/DataDrivenPlatformInfo.ini"
grep -q Freezing_ "$I" || sed -i '0,/^\[DataDrivenPlatformInfo\]/s//&\nFreezing_b32Bit=false\nFreezing_MaxFieldAlignment32=4\nFreezing_MaxFieldAlignment64=8\nFreezing_bAlignBases=true/' "$I"
grep -q '^Freezing_bAlignBases=true' "$I" || { echo "bellek düzeni ayarı yazılamadı"; exit 1; }
mkdir -p Config/Linux; printf '[/Script/LinuxTargetPlatform.LinuxTargetSettings]\n!TargetedRHIs=ClearArray\n+TargetedRHIs=SF_VULKAN_ES31\n+TargetedRHIs=SF_VULKAN_SM6\nRayTracingMode=Inline\n\n[/Script/Engine.RendererSettings]\nr.RayTracing=True\n' > Config/Linux/LinuxEngine.ini
# Çizim ayarları pişirirken de Windows'unki olsun: .exe, kendi ayarlarının istediği her gölgelendiriciyi pakette arar
tr -d '\r' < "$UE/Engine/Config/Windows/BaseWindowsEngine.ini" | awk '/^\[/{y = /^\[(SystemSettings|\/Script\/Engine\.RendererSettings|ShaderPlatformConfig VULKAN_SM[56])\]/} y' >> Config/Linux/LinuxEngine.ini; cat Config/Linux/LinuxEngine.ini
B=Tools/UE/ci; rm -rf /tmp/lin
for _ in $(seq 1 8); do
"$UE/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$PR" -platform=Linux -clientconfig=Shipping -skipbuild -nocompileeditor -cook -stage -pak -iostore -package -archive -archivedirectory=/tmp/lin \
  -unattended -utf8output -nodebuginfo -nocrashreporter -AdditionalCookerOptions="-unattended -nopause -nosplash -nullrhi -DDC=KofteCI" > /tmp/uat.log 2>&1 && rc=0 || rc=$?
[ "$rc" = 0 ] && break
# Editör bazen açılışın ilk saniyelerinde düşüyor (günlük bile açılmadan, sinyal 11): aynı komut yeniden denenir
if grep -q "CommonUnixCrashHandler: Signal=11" /tmp/uat.log && ! grep -q "Packages Cooked" /tmp/uat.log; then echo "editör açılırken düştü, yeniden deneniyor"; sleep 5; continue; fi
mapfile -t YOK < <(grep -oE "(Could not copy the file \"|Could not find (a part of the path|file) '|does not exist: ?'?|Unable to find '?|No such file or directory: ?'?|missing file:? ?'?)/ue/[^\"']+" /tmp/uat.log | grep -oE "/ue/.*" | sort -u | head -20); G=0
for y in "${YOK[@]}"; do [ -e "$y" ] && continue; s=$(python3 $B/bagimlilik_getir.py "$UE" "$y"); case "$s" in "0 dosya"*) s=$(python3 $B/bagimlilik_getir.py "$UE" "$(dirname "$y")");; esac; echo "$y -> $s"; case "$s" in "0 dosya"*) ;; *) G=1;; esac; done
[ "$G" = 1 ] || break
done
grep -E "Error:|ERROR|BUILD (SUCCESSFUL|FAILED)|Packages Cooked|Exception" /tmp/uat.log | sort | uniq -c | sort -rn | head -30; [ "$rc" = 0 ] || { tail -60 /tmp/uat.log; exit 1; }
find /tmp/lin -maxdepth 5 | head -40
K=/tmp/win/CigKofteci; rm -rf /tmp/win; mkdir -p "$K"; S=$(dirname "$(find /tmp/lin -name CigKofteciSimulator -type d | head -1)")
cp -r "$S"/CigKofteciSimulator "$S"/Engine "$K"/ || exit 1; rm -rf "$K"/CigKofteciSimulator/Binaries "$K"/Engine/Binaries
cp -r win_cikti/dosya/* "$K"/ || exit 1
P="$K/CigKofteciSimulator/Content/Paks"; for f in "$P/global.utoc" "$K/Engine/Config/StagedBuild_CigKofteciSimulator.ini"; do [ -f "$f" ] || { echo "eksik: $f"; find "$K" -type f | head -60; exit 1; }; done
# Linux sahnelemesi Windows ayarlarını almaz. Ayrı bir .pak olmaz: yanında .utoc bulunmayan .pak dosyasını Shipping oyun yüklemiyor
# (IPlatformFilePak.cpp, MountFailsOnMissingUToc). Bu yüzden ayarlar ana .pak dosyasının içine eklenir; .utoc/.ucas (içerik) değişmez.
UP="$UE/Engine/Binaries/Linux/UnrealPak"; PAK=$(ls "$P"/CigKofteciSimulator-*.pak "$P"/pakchunk0-*.pak 2>/dev/null | head -1); [ -f "$PAK" ] || { echo "ana .pak yok"; ls -la "$P"; exit 1; }; rm -rf /tmp/ic /tmp/yeni.pak
# UnrealPak açarken klasörle dosya adını "\\" ile birleştirir (Linux'ta geçersiz yol): aradığı ada bağlantı konur
mkdir -p /tmp/pk; ln -sf "$PAK" /tmp/pk/ana.pak; ln -sf "$PAK" '/tmp/pk\ana.pak'; ls -la /tmp/pk*
"$UP" /tmp/pk/ana.pak /tmp/ic -Extract -ExtractToMountPoint > /tmp/pak.log 2>&1 || { tail -30 /tmp/pak.log; exit 1; }
[ -f /tmp/ic/CigKofteciSimulator/Config/DefaultEngine.ini ] || { echo "ana paket beklenen yere açılmadı"; find /tmp/ic -type f | head -20; tail -20 /tmp/pak.log; exit 1; }
(cd "$UE" && cp --parents Engine/Config/Windows/*.ini Engine/Config/VulkanPC/*.ini /tmp/ic/) && cp --parents Config/Windows/*.ini /tmp/ic/CigKofteciSimulator/ || exit 1
(cd /tmp/ic && find . -type f -printf '"/tmp/ic/%P" "../../../%P"\n') > /tmp/ic.txt; wc -l /tmp/ic.txt
"$UP" /tmp/yeni.pak -create=/tmp/ic.txt >> /tmp/pak.log 2>&1 || { tail -30 /tmp/pak.log; exit 1; }
"$UP" /tmp/yeni.pak -List > /tmp/liste.txt 2>&1; for f in Config/Windows/WindowsEngine.ini Config/Windows/WindowsGameUserSettings.ini Engine/Config/Windows/DataDrivenPlatformInfo.ini Engine/Config/Windows/BaseWindowsEngine.ini; do grep -q "$f" /tmp/liste.txt || { echo "pakete girmedi: $f"; tail -20 /tmp/liste.txt; exit 1; }; done
ls -la "$PAK" /tmp/yeni.pak; mv /tmp/yeni.pak "$PAK"
printf '@echo off\r\nrem Lumen isikli, agir cizici: guclu ekran karti ister\r\nstart "" "%%~dp0CigKofteci.exe" -sm6\r\n' > "$K/Yuksek goruntu.bat"
printf '\xef\xbb\xbfÇİĞ KÖFTECİ SIMULATOR\r\n\r\n1. ZIP dosyasının tamamını bir klasöre çıkar.\r\n2. CigKofteci.exe dosyasını aç.\r\n\r\nWindows "bilgisayarınızı korudu" derse: Ek bilgi > Yine de çalıştır. (Oyun imzalı değil, imza sertifikası ücretli.)\r\nVulkan destekleyen bir ekran kartı ve güncel sürücü gerekir.\r\nGüçlü bir ekran kartın varsa "Yuksek goruntu.bat" ile aç: ışık Lumen ile hesaplanır.\r\n\r\nUnreal® Engine, Epic Games, Inc. şirketinin ticari markasıdır.\r\n' > "$K/OKU-BENI.txt"
find "$K" -maxdepth 5 -type f -print0 | xargs -0 ls -la | awk '{print $5,$9}' | sort -rn | head -40; du -sh "$K"
rm -f /tmp/CigKofteci-Windows.zip; (cd /tmp/win && zip -q -r -1 /tmp/CigKofteci-Windows.zip CigKofteci) || exit 1; ls -la /tmp/CigKofteci-Windows.zip
gh release upload gelisim /tmp/CigKofteci-Windows.zip --clobber && echo "Windows paketi yayında: $(git rev-parse --short HEAD)"
