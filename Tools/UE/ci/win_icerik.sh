#!/usr/bin/env bash
# Windows paketinin içeriği: Linux'taki editör Vulkan gölgelendiricileriyle pişirir, Windows makinesinde bağlanmış .exe ile birleştirir, yayına koyar.
# Önkoşul: hazirla.sh, /tmp/birlesik.tar.zst (editör), win_cikti (win.py bagla)
set -uo pipefail
UE=${UE:-/ue}; W=$GITHUB_WORKSPACE; PR="$W/CigKofteciSimulator.uproject"; export GITHUB_OUTPUT=/tmp/cikti.env
cd "$W"; Tools/UE/ci/oyun_bagla.sh || exit 1
YALNIZ="" Tools/UE/ci/oyun_aktar.sh || exit 1
# Windows makbuzu -> Linux makbuzu: sahneleme, pakete girecek motor içeriğini (yazı tipi, dil verisi) buradan okur
python3 - <<'PY'
import json, os
W = os.environ["GITHUB_WORKSPACE"]; R = json.load(open(W + "/win_cikti/oyun.target", encoding="utf-8-sig"))
R["Platform"] = "Linux"; R["Architecture"] = "x64"; e = "$(ProjectDir)/Binaries/Linux/CigKofteciSimulator-Linux-Shipping"
R["Launch"] = e; R["BuildProducts"] = [{"Path": e, "Type": "Executable"}]
R["RuntimeDependencies"] = [d for d in R["RuntimeDependencies"] if not any(k in d["Path"] for k in (".dll", ".exe", ".pdb", "Win64", "/Windows/", "win-x64"))]
os.makedirs(W + "/Binaries/Linux", exist_ok=True); json.dump(R, open(W + "/Binaries/Linux/CigKofteciSimulator-Linux-Shipping.target", "w"), indent=1)
f = W + "/Binaries/Linux/CigKofteciSimulator-Linux-Shipping"; open(f, "wb").write(b"\x7fELF" + bytes(4096)); os.chmod(f, 0o755)
print(len(R["RuntimeDependencies"]), "motor dosyası")
PY
mkdir -p Config/Linux; printf '[/Script/LinuxTargetPlatform.LinuxTargetSettings]\n!TargetedRHIs=ClearArray\n+TargetedRHIs=SF_VULKAN_ES31\n+TargetedRHIs=SF_VULKAN_SM6\n' > Config/Linux/LinuxEngine.ini
B=Tools/UE/ci; rm -rf /tmp/lin
for _ in $(seq 1 8); do
"$UE/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$PR" -platform=Linux -clientconfig=Shipping -skipbuild -nocompileeditor -cook -stage -pak -iostore -package -archive -archivedirectory=/tmp/lin \
  -unattended -utf8output -nodebuginfo -nocrashreporter -AdditionalCookerOptions="-unattended -nopause -nosplash -nullrhi -DDC=KofteCI" > /tmp/uat.log 2>&1 && rc=0 || rc=$?
[ "$rc" = 0 ] && break
mapfile -t YOK < <(grep -oE "(does not exist: ?'?|Could not find file '|Unable to find '?|No such file or directory: ?'?|missing file:? ?'?)/ue/[^\"']+" /tmp/uat.log | grep -oE "/ue/.*" | sort -u | head -20); G=0
for y in "${YOK[@]}"; do [ -e "$y" ] && continue; s=$(python3 $B/bagimlilik_getir.py "$UE" "$y"); echo "$y -> $s"; case "$s" in "0 dosya"*) ;; *) G=1;; esac; done
[ "$G" = 1 ] || break
done
grep -E "Error:|ERROR|BUILD (SUCCESSFUL|FAILED)|Packages Cooked|Exception" /tmp/uat.log | sort | uniq -c | sort -rn | head -30; [ "$rc" = 0 ] || { tail -60 /tmp/uat.log; exit 1; }
find /tmp/lin -maxdepth 5 | head -40
K=/tmp/win/CigKofteci; rm -rf /tmp/win; mkdir -p "$K"; S=$(dirname "$(find /tmp/lin -name CigKofteciSimulator -type d | head -1)")
cp -r "$S"/CigKofteciSimulator "$S"/Engine "$K"/ 2>/dev/null; rm -rf "$K"/CigKofteciSimulator/Binaries "$K"/Engine/Binaries
cp -r win_cikti/dosya/* "$K"/
# Windows ayarları ayrı pakette: Linux sahnelemesi onları almaz
{ for f in "$UE"/Engine/Config/Windows/*.ini "$UE"/Engine/Config/VulkanPC/*.ini; do [ -f "$f" ] && echo "\"$f\" \"../../../${f#"$UE"/}\""; done
  for f in Config/Windows/*.ini; do echo "\"$W/$f\" \"../../../CigKofteciSimulator/$f\""; done; } > /tmp/ayar.txt; cat /tmp/ayar.txt
P=$(dirname "$(find "$K" -name '*.pak' | head -1)"); "$UE/Engine/Binaries/Linux/UnrealPak" "$P/pakchunk99-Ayar_P.pak" -create=/tmp/ayar.txt > /tmp/pak.log 2>&1; tail -3 /tmp/pak.log
printf '@echo off\r\nrem Lumen isikli, agir cizici: guclu ekran karti ister\r\nstart "" "%%~dp0CigKofteci.exe" -sm6\r\n' > "$K/Yuksek goruntu.bat"
printf '\xef\xbb\xbfÇİĞ KÖFTECİ SIMULATOR\r\n\r\n1. ZIP dosyasının tamamını bir klasöre çıkar.\r\n2. CigKofteci.exe dosyasını aç.\r\n\r\nWindows "bilgisayarınızı korudu" derse: Ek bilgi > Yine de çalıştır. (Oyun imzalı değil, imza sertifikası ücretli.)\r\nVulkan destekleyen bir ekran kartı ve güncel sürücü gerekir.\r\nGüçlü bir ekran kartın varsa "Yuksek goruntu.bat" ile aç: ışık Lumen ile hesaplanır.\r\n\r\nUnreal® Engine, Epic Games, Inc. şirketinin ticari markasıdır.\r\n' > "$K/OKU-BENI.txt"
find "$K" -maxdepth 5 -type f | xargs ls -la | awk '{print $5,$9}' | sort -rn | head -40; du -sh "$K"
(cd /tmp/win && zip -q -r -1 /tmp/CigKofteci-Windows.zip CigKofteci); ls -la /tmp/CigKofteci-Windows.zip
gh release upload gelisim /tmp/CigKofteci-Windows.zip --clobber && echo "Windows paketi yayında: $(git rev-parse --short HEAD)"
