#!/usr/bin/env bash
# Tarayıcı sürümünün paketleme işi (.github/workflows/ue5-web.yml). Bu dosya değişince yeniden çalışır. istek: 18
set -uo pipefail
export GITHUB_OUTPUT=/tmp/cikti.env
Tools/UE/ci/oyun_bagla.sh || exit 1
OZET=$(git ls-tree -r HEAD RawAssets Content/Data Source/CigKofteciSimulatorEditor | sha1sum)
if [ "$OZET" != "$(cat /tmp/aktarim_ozet 2>/dev/null)" ]; then
  YALNIZ="" timeout 2400 Tools/UE/ci/oyun_aktar.sh && echo "$OZET" > /tmp/aktarim_ozet; rc=$?; echo "aktarım rc=$rc"; [ "$rc" = 0 ] || exit 1
fi
rm -rf /tmp/cikti; Tools/UE/ci/hedef_paket.sh Wasm Shipping /tmp/cikti; rc=$?; echo "paket rc=$rc"
S=$(dirname "$(find /tmp/cikti -name index.html | head -1)"); [ -f "$S/index.html" ] || exit 1
du -sh "$S"; ls -la "$S"; find "$S" -type f -size +5M | xargs ls -la | awk '{print $5, $9}'
python3 /ue/Engine/Platforms/Wasm/Build/Tools/deploy/check_stage.py "$S" 2>&1 | tail -15
Z=/tmp/webzip/CigKofteci; rm -rf /tmp/webzip /tmp/CigKofteci-web.zip; mkdir -p "$Z"; cp -r "$S" "$Z/Wasm"; find "$Z" -name '*.br' -delete
cp Tools/Web/sunucu.py Tools/Web/sunucu.ps1 "$Z/"
printf '@echo off\r\npowershell -NoProfile -ExecutionPolicy Bypass -File "%%~dp0sunucu.ps1"\r\nif errorlevel 1 pause\r\n' > "$Z/BASLAT.bat"
printf 'Cig Kofteci Simulator, tarayici surumu\r\n\r\nWindows: BASLAT.bat dosyasina cift tikla.\r\nMac / Linux: python3 sunucu.py\r\nTarayici: guncel Chrome ya da Edge (WebGPU).\r\n' > "$Z/OKU.txt"
(cd /tmp/webzip && zip -q -r -1 /tmp/CigKofteci-web.zip CigKofteci); ls -la /tmp/CigKofteci-web.zip
gh release upload gelisim /tmp/CigKofteci-web.zip --clobber && echo "web paketi yayında"
