#!/usr/bin/env bash
# Parçaları birleştirir, oyun hedefini bağlar, içeriği pişirir (cook) ve paketler.
# Kullanım: hedef_paket.sh <Platform> <Yapılandırma> <çıktı klasörü> [ek BuildCookRun seçenekleri]
# Önkoşul: hazirla.sh, hedef_ortam.sh, oyun_bagla.sh (editör) ve oyun_aktar.sh (Content/Kofte)
set -euo pipefail
UE=${UE:-/ue}; B="$(cd "$(dirname "$0")" && pwd)"; PL=$1; CF=$2; CIK=$3; shift 3
PR="$GITHUB_WORKSPACE/CigKofteciSimulator.uproject"
echo "::group::Parçalar"; date +%T; cd /
KOK=("${UE#/}/Engine" "${GITHUB_WORKSPACE#/}/Intermediate"); mkdir -p "$GITHUB_WORKSPACE/Intermediate"
if [ ! -f /tmp/hedef_acildi ]; then   # canlı döngüde ikinci turda her şey yerinde
for f in /tmp/hedef-*.tar.zst; do zstd -dc "$f" | tar -x; rm -f "$f"; done
# hazirla.sh Android'de VulkanRHI'yı yamalar; önbellekteki yamasız hâli silinir, aşağıda yeniden derlenir
[ "$PL" = Android ] && find "${KOK[@]}" -path "*/Intermediate/Build/$PL/*/VulkanRHI/*.o" -print -delete | wc -l
find "${KOK[@]}" -path "*/Intermediate/Build/$PL/*" -type f ! -name '*.o' -print0 | xargs -0 -P4 -n 3000 touch -d '2020-01-02T00:00:00Z'
find "${KOK[@]}" -path "*/Intermediate/Build/$PL/*" -type f -name '*.o' -print0 | xargs -0 -P4 -n 3000 touch -d '2020-01-04T00:00:00Z'
cat /tmp/gch-"$PL"-*.txt | sort -u | { grep -v '\.Project\.' || true; } | while read -r g; do [ -e "$g" ] || { mkdir -p "$(dirname "$g")"; echo bos > "$g"; touch -d '2020-01-03T00:00:00Z' "$g"; }; done
touch /tmp/hedef_acildi; fi
find "${KOK[@]}" -path "*/Intermediate/Build/$PL/*" -name '*.o' | wc -l; echo "::endgroup::"

echo "::group::Parçalarda kalmamış motor modülleri"; rm -f /tmp/ubt_eksik.txt
"$B/ubt.sh" CigKofteciSimulator "$PL" "$CF" "-Project=$PR" -NoDebugInfo -WriteOutdatedActions=/tmp/kalan.json > /tmp/kalan.log 2>&1 || { tail -30 /tmp/kalan.log; exit 1; }
EKSIK=$(python3 "$B/eksik_tamamla.py"); [ -s /tmp/ubt_eksik.txt ] && head -20 /tmp/ubt_eksik.txt | cut -c1-260
if [ -n "$EKSIK" ]; then
  echo "tamamlanacak: $EKSIK"
  find "/${KOK[0]}" "/${KOK[1]}" -path "*/Intermediate/Build/$PL/*" -name '*.gch' -size -2 > /tmp/bos_gch.txt; xargs -r -a /tmp/bos_gch.txt rm -f
  "$B/ubt.sh" CigKofteciSimulator "$PL" "$CF" "-Project=$PR" -NoDebugInfo -NoLink "-Module=$EKSIK" > /tmp/tamam.log 2>&1 || { grep -E "error" /tmp/tamam.log | head -20; tail -20 /tmp/tamam.log; exit 1; }
  while read -r g; do [ -e "$g" ] || { echo bos > "$g"; touch -d '2020-01-03T00:00:00Z' "$g"; }; done < /tmp/bos_gch.txt
fi
rm -f /tmp/ubt_eksik.txt; echo "::endgroup::"
echo "::group::$PL $CF bağlama"; date +%T
time "$B/ubt.sh" CigKofteciSimulator "$PL" "$CF" "-Project=$PR" -NoDebugInfo > /tmp/hedef.log 2>&1 && rc=0 || rc=$?
grep -E "Building [0-9]+ action|Total (time|execution)|error:|undefined|fatal" /tmp/hedef.log | sort -u | head -50
echo "derlenen: $(grep -cE '\] Compile ' /tmp/hedef.log) | bağlanan: $(grep -cE '\] Link ' /tmp/hedef.log)"; tail -4 /tmp/hedef.log
[ "$rc" = 0 ] || { tail -60 /tmp/hedef.log; exit "$rc"; }
ls -la "$GITHUB_WORKSPACE/Binaries/$PL" | head; echo "::endgroup::"

echo "::group::Pişir ve paketle"; date +%T; free -m | sed -n 2p
for deneme in $(seq 1 10); do   # süzgecin indirmediği bir dosya gerekirse onu getirip yeniden dener
"$UE/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$PR" -platform="$PL" -clientconfig="$CF" -skipbuild -nocompileeditor -cook -stage -pak -iostore -package -archive \
  -archivedirectory="$CIK" -unattended -utf8output -nodebuginfo -nocrashreporter -AdditionalCookerOptions="-unattended -nopause -nosplash -nullrhi -DDC=KofteCI" "$@" > /tmp/uat.log 2>&1 && rc=0 || rc=$?
[ "$rc" = 0 ] && break
mapfile -t YOK < <(grep -oE "(Could not copy the file \"|Could not find (a part of the path|file) '|does not exist: ?'?|Unable to find '?|No such file or directory: ?'?|DirectoryNotFoundException: .*path ')/ue/[^\"']+" /tmp/uat.log | grep -oE "/ue/.*" | sort -u | head -20)
GETIRILDI=0
for y in "${YOK[@]}"; do [ -e "$y" ] && continue; s=$(python3 "$B/bagimlilik_getir.py" "$UE" "$(dirname "$y")"); echo "$y -> $s"; case "$s" in "0 dosya"*) ;; *) GETIRILDI=1;; esac; done
[ "$GETIRILDI" = 1 ] || break
done
date +%T
grep -E "Error:|ERROR|error:|BUILD (SUCCESSFUL|FAILED)|AutomationTool exiting|Packages Cooked|Cooked packages|Failed|Exception" /tmp/uat.log | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | sort | uniq -c | sort -rn | head -50
[ "$rc" = 0 ] || tail -60 /tmp/uat.log
echo "::endgroup::"; mkdir -p "$GITHUB_WORKSPACE/Saved/Kanit"; cp /tmp/uat.log "$GITHUB_WORKSPACE/Saved/Kanit/paket_$PL.log"
find "$CIK" -maxdepth 4 | head -30; du -sh "$CIK" 2>/dev/null || true; df -h / | tail -1
exit "$rc"
