#!/usr/bin/env bash
# Parçaları birleştirir, oyun hedefini bağlar, içeriği pişirir (cook) ve paketler.
# Kullanım: hedef_paket.sh <Platform> <Yapılandırma> <çıktı klasörü> [ek BuildCookRun seçenekleri]
# Önkoşul: hazirla.sh, hedef_ortam.sh, oyun_bagla.sh (editör) ve oyun_aktar.sh (Content/Kofte)
set -euo pipefail
UE=${UE:-/ue}; B="$(cd "$(dirname "$0")" && pwd)"; PL=$1; CF=$2; CIK=$3; shift 3
PR="$GITHUB_WORKSPACE/CigKofteciSimulator.uproject"
echo "::group::Parçalar"; date +%T; cd /
KOK=("${UE#/}/Engine" "${GITHUB_WORKSPACE#/}/Intermediate"); mkdir -p "$GITHUB_WORKSPACE/Intermediate"
for f in /tmp/hedef-*.tar.zst; do zstd -dc "$f" | tar -x; rm -f "$f"; done
find "${KOK[@]}" -path "*/Intermediate/Build/$PL/*" -type f ! -name '*.o' -print0 | xargs -0 -P4 -n 3000 touch -d '2020-01-02T00:00:00Z'
find "${KOK[@]}" -path "*/Intermediate/Build/$PL/*" -type f -name '*.o' -print0 | xargs -0 -P4 -n 3000 touch -d '2020-01-04T00:00:00Z'
cat /tmp/gch-"$PL"-*.txt | sort -u | { grep -v '\.Project\.' || true; } | while read -r g; do [ -e "$g" ] || { mkdir -p "$(dirname "$g")"; echo bos > "$g"; touch -d '2020-01-03T00:00:00Z' "$g"; }; done
find "${KOK[@]}" -path "*/Intermediate/Build/$PL/*" -name '*.o' | wc -l; echo "::endgroup::"

echo "::group::$PL $CF bağlama"; date +%T
time "$B/ubt.sh" CigKofteciSimulator "$PL" "$CF" "-Project=$PR" -NoDebugInfo > /tmp/hedef.log 2>&1 && rc=0 || rc=$?
grep -E "Building [0-9]+ action|Total (time|execution)|error:|undefined|fatal" /tmp/hedef.log | sort -u | head -50
echo "derlenen: $(grep -cE '\] Compile ' /tmp/hedef.log) | bağlanan: $(grep -cE '\] Link ' /tmp/hedef.log)"; tail -4 /tmp/hedef.log
[ "$rc" = 0 ] || { tail -60 /tmp/hedef.log; exit "$rc"; }
ls -la "$GITHUB_WORKSPACE/Binaries/$PL" | head; echo "::endgroup::"

echo "::group::Pişir ve paketle"; date +%T; free -m | sed -n 2p
"$UE/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$PR" -platform="$PL" -clientconfig="$CF" -skipbuild -nocompileeditor -cook -stage -pak -iostore -package -archive \
  -archivedirectory="$CIK" -unattended -utf8output -nodebuginfo -nocrashreporter -AdditionalCookerOptions="-unattended -nopause -nosplash -nullrhi -DDC=KofteCI" "$@" > /tmp/uat.log 2>&1 && rc=0 || rc=$?
date +%T
grep -E "Error:|ERROR|error:|BUILD (SUCCESSFUL|FAILED)|AutomationTool exiting|Packages Cooked|Cooked packages|Failed|Exception" /tmp/uat.log | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | sort | uniq -c | sort -rn | head -50
[ "$rc" = 0 ] || tail -60 /tmp/uat.log
echo "::endgroup::"; mkdir -p "$GITHUB_WORKSPACE/Saved/Kanit"; cp /tmp/uat.log "$GITHUB_WORKSPACE/Saved/Kanit/paket_$PL.log"
find "$CIK" -maxdepth 4 | head -30; du -sh "$CIK" 2>/dev/null || true; df -h / | tail -1
exit "$rc"
