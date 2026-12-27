#!/usr/bin/env bash
# Oyun hedefinin (Android / Wasm) motor modüllerinden bir parçasını derler ve ara dosyaları arşivler (yalnızca Actions önbelleği için).
# Kullanım: hedef_parca.sh <Platform> <Yapılandırma> <parça> <toplam> <çıktı.tar.zst>
set -euo pipefail
UE=${UE:-/ue}; B="$(cd "$(dirname "$0")" && pwd)"; PL=$1; CF=$2; I=$3; N=$4; CIK=$5
P="-Project=$GITHUB_WORKSPACE/CigKofteciSimulator.uproject"; EK=(-NoDebugInfo)
"$B/ubt.sh" CigKofteciSimulator "$PL" "$CF" "$P" "${EK[@]}" -WriteOutdatedActions=/tmp/h.json > /tmp/liste.log 2>&1 || { tail -40 /tmp/liste.log; exit 1; }
[ "$I" = 0 ] && { tail -15 /tmp/liste.log; python3 "$B/eylem_say.py" /tmp/h.json | tail -30; }
M=$(python3 "$B/parca_sec.py" /tmp/h.json "$I" "$N"); echo "$M" | tr '+' ' '
time "$B/ubt.sh" CigKofteciSimulator "$PL" "$CF" "$P" "${EK[@]}" -NoLink -MaxParallelActions=4 "-Module=$M" > /tmp/derle.log 2>&1 && rc=0 || rc=$?
grep -E "error:|fatal|Total time|Result" /tmp/derle.log | sort -u | head -40; tail -5 /tmp/derle.log; [ "$rc" = 0 ] || { tail -60 /tmp/derle.log; exit "$rc"; }
cd /
KOK=("${UE#/}/Engine" "${GITHUB_WORKSPACE#/}/Intermediate"); mkdir -p "$GITHUB_WORKSPACE/Intermediate"
find "${KOK[@]}" -path "*/Intermediate/Build/$PL/*" -name '*.gch' > "/tmp/gch-$PL-$I.txt" || true
if [ "$I" = 0 ]; then find "${KOK[@]}" -path "*/Intermediate/Build/$PL/*" -type f ! -name '*.gch' > /tmp/dosya.txt
else find "${KOK[@]}" -path "*/Intermediate/Build/$PL/*" -type f \( -name '*.o' -o -name '*.d' -o -name '*.dep.json' \) > /tmp/dosya.txt; fi
echo "tmp/gch-$PL-$I.txt" >> /tmp/dosya.txt
tar -c -T /tmp/dosya.txt | zstd -T0 -6 -q -o "$CIK"; wc -l /tmp/dosya.txt; ls -la "$CIK"; df -h / | tail -1
