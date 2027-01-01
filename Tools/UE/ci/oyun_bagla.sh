#!/usr/bin/env bash
# Parçalarda derlenmiş motoru birleştirir, bağlar (link) ve oyunun kendi modüllerini derler.
# Kullanım: oyun_bagla.sh   (önce hazirla.sh; arşivler /tmp içinde)
set -euo pipefail
UE=${UE:-/ue}; BURASI="$(cd "$(dirname "$0")" && pwd)"; PROJE="$GITHUB_WORKSPACE/CigKofteciSimulator.uproject"
baslik() { echo "::group::$*"; date +%T; }
son() { echo "::endgroup::"; }

if [ -f /tmp/motor_hazir ]; then YENI=0   # canlı döngüde ikinci ve sonraki turlar
elif [ -f /tmp/birlesik.tar.zst ]; then
  baslik "Bağlanmış motor önbellekten açılıyor"
  ls -la /tmp/birlesik.tar.zst; (cd "$UE" && zstd -dc /tmp/birlesik.tar.zst | tar -x); rm -f /tmp/birlesik.tar.zst; YENI=0; son
else
  baslik "Parçalar birleştiriliyor"
  "$BURASI/birlestir.sh" /tmp/parca-*.tar.zst; YENI=1; son
fi

say() { find "$UE/Engine" -path '*/Binaries/Linux/*' -name '*.so' -newermt '2021-01-01' | wc -l; }
eksik() { [ -s /tmp/ubt_eksik.txt ] || return 0; echo "yeniden derlenecek motor eylemi: $(wc -l < /tmp/ubt_eksik.txt)"; sed 's#/ue/Engine/Intermediate/Build/##g' /tmp/ubt_eksik.txt | head -${1:-12} | cut -c1-300; rm -f /tmp/ubt_eksik.txt; }
for h in ShaderCompileWorker UnrealPak; do
  [ -f /tmp/motor_hazir ] && break
  baslik "$h"; time "$BURASI/ubt.sh" "$h" Linux Development -NoDebugInfo > "/tmp/$h.log" 2>&1 || { grep -E "error|Error" "/tmp/$h.log" | head -30; tail -40 "/tmp/$h.log"; exit 1; }
  echo "derlenen: $(grep -cE '\] Compile ' "/tmp/$h.log") | bağlanan: $(grep -cE '\] Link ' "/tmp/$h.log")"; eksik; tail -3 "/tmp/$h.log"; son
done
if [ ! -f /tmp/motor_hazir ]; then
baslik "Parçalarda kalmamış motor modülleri"
rm -f /tmp/ubt_eksik.txt
"$BURASI/ubt.sh" CigKofteciSimulatorEditor Linux Development "-Project=$PROJE" -NoDebugInfo -WriteOutdatedActions=/tmp/kalan.json > /tmp/kalan.log 2>&1 || { tail -30 /tmp/kalan.log; exit 1; }
EKSIK=$(python3 "$BURASI/eksik_tamamla.py"); eksik 20
if [ -n "$EKSIK" ]; then
  echo "tamamlanacak: $EKSIK"
  # Yer tutucu ön derlenmiş başlıklar gerçeğiyle değişsin (yalnızca gerekenler derlenir), sonra kalanlar geri konsun
  find "$UE/Engine" -path '*/Intermediate/Build/*' -name '*.gch' -size -2 > /tmp/bos_gch.txt; xargs -a /tmp/bos_gch.txt rm -f
  time "$BURASI/ubt.sh" CigKofteciSimulatorEditor Linux Development "-Project=$PROJE" -NoDebugInfo -NoLink "-Module=$EKSIK" > /tmp/tamam.log 2>&1 || { grep -E "error" /tmp/tamam.log | head -20; tail -20 /tmp/tamam.log; exit 1; }
  grep -E "\] Compile " /tmp/tamam.log | tail -12
  while read -r g; do [ -e "$g" ] || { echo bos-on-derleme > "$g"; touch -d '2020-01-03T00:00:00Z' "$g"; }; done < /tmp/bos_gch.txt; rm -f /tmp/ubt_eksik.txt
fi
son
fi
baslik "Editör ve oyun modülleri"
"$BURASI/ubt.sh" CigKofteciSimulatorEditor Linux Development "-Project=$PROJE" -NoDebugInfo > /tmp/editor.log 2>&1 && rc=0 || rc=$?
grep -E "Building [0-9]+ action|Using .* executor|Total (time|execution)|error:|undefined|fatal" /tmp/editor.log | sort -u | head -60
echo "derlenen: $(grep -cE '\] Compile ' /tmp/editor.log) | bağlanan: $(grep -cE '\] Link ' /tmp/editor.log)"; tail -5 /tmp/editor.log; eksik 40
son
echo "motor .so sayısı: $(say)"
[ "$rc" = 0 ] || { grep -nE "error" /tmp/editor.log | head -60; exit "$rc"; }
echo "yeni=$YENI" >> "$GITHUB_OUTPUT"; touch /tmp/motor_hazir

# Canlı makine motoru her açılışta bir kez yeniden paketler: GitHub önbelleği 10 GB sınırında eskiyi silince motor kaybolmuştu (1 Ocak)
if [ "$YENI" = 1 ] || { [ "${GITHUB_WORKFLOW:-}" = "UE5 canlı" ] && [ ! -f /tmp/birlesik.tar.zst ]; }; then
  baslik "Bağlanmış motor paketleniyor (yalnızca Actions önbelleği için)"
  cd "$UE"
  { find Engine -path '*/Intermediate/Build/*' -type f ! -path '*.Project.*.gch' ! -name '*.uba*'; find Engine -path '*/Binaries/Linux/*' -type f -newermt '2021-01-01'; find Engine -maxdepth 4 -path '*/Binaries/Linux/*' -type l; ls Engine/Intermediate/gch-*.txt; } | sort -u > /tmp/dosya.txt
  tar -c -T /tmp/dosya.txt | zstd -T0 -6 -q -o /tmp/birlesik.tar.zst
  wc -l /tmp/dosya.txt; ls -la /tmp/birlesik.tar.zst; son
fi
ls -la "$UE"/Engine/Binaries/Linux/UnrealEditor* | head; df -h / | tail -1
