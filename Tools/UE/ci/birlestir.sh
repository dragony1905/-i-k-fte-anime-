#!/usr/bin/env bash
# Parçaları açar ve tarihleri sıraya koyar: üretilen başlıklar < nesne dosyaları. Böylece UnrealBuildTool hiçbirini yeniden derlemez.
set -euo pipefail
UE=${UE:-/ue}; cd "$UE"
for f in "$@"; do zstd -dc "$f" | tar -x; rm -f "$f"; done
find Engine -path '*/Intermediate/Build/*' -type f ! -name '*.o' -print0 | xargs -0 -P4 -n 3000 touch -d '2020-01-02T00:00:00Z'
find Engine -path '*/Intermediate/Build/*' -type f -name '*.o' -print0 | xargs -0 -P4 -n 3000 touch -d '2020-01-04T00:00:00Z'
# Motor modüllerinin ön derlenmiş başlıkları artık okunmayacak: yalnızca var görünsünler
cat Engine/Intermediate/gch-*.txt | sort -u | grep -v '\.Project\.' | while read -r g; do [ -e "$g" ] || { mkdir -p "$(dirname "$g")"; echo bos-on-derleme > "$g"; touch -d '2020-01-03T00:00:00Z' "$g"; }; done
find Engine -path '*/Intermediate/Build/*' -name '*.o' | wc -l; df -h / | tail -1
