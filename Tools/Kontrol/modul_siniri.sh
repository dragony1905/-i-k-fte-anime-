#!/bin/bash
# KofteCore'un başlıklarında bildirilip KOFTECORE_API ile dışarı açılmamış işlev var mı?
# Tek parça derlenen paketlerde fark edilmez; UE5 editöründe modüller ayrı olduğundan oyun o işlevi ilk çağırdığında çöker.
set -e
KOK=$(cd "$(dirname "$0")/../.." && pwd); GECICI=$(mktemp -d); trap 'rm -rf "$GECICI"' EXIT
for f in "$KOK"/Source/KofteCore/Private/*.cpp; do
  grep -q 'IMPLEMENT_MODULE' "$f" && continue
  ${CXX:-g++} -std=c++20 -O1 -fPIC -fvisibility=hidden -c -I"$KOK/Source/KofteCore/Public" '-DKOFTECORE_API=__attribute__((visibility("default")))' "$f" -o "$GECICI/$(basename "$f" .cpp).o"
done
KAPALI=$(readelf -sW "$GECICI"/*.o | awk '$4=="FUNC" && $5=="GLOBAL" && $6=="HIDDEN" && $7!="UND"{print $8}' | c++filt | sort -u)
if [ -n "$KAPALI" ]; then echo "Dışarı açılmamış işlevler (KOFTECORE_API eksik):"; echo "$KAPALI"; exit 1; fi
echo "Modül sınırı temiz"
