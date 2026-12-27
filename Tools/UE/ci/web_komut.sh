#!/usr/bin/env bash
# Tarayıcı sürümünün paketleme işi (.github/workflows/ue5-web.yml). Bu dosya değişince yeniden çalışır. istek: 1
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
(cd "$S" && zip -q -r -0 /tmp/CigKofteci-web.zip . -x '*.br'); ls -la /tmp/CigKofteci-web.zip
gh release upload gelisim /tmp/CigKofteci-web.zip --clobber && echo "web paketi yayında"
