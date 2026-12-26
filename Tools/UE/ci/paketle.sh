#!/usr/bin/env bash
# Bir makinenin ürettiği ara dosyaları tek arşive koyar. Ön derlenmiş başlıklar (.gch, yüzlerce MB) konmaz; adları yazılır.
# Arşiv yalnızca GitHub Actions önbelleğine gider, herkese açık çıktı olarak yayımlanmaz (UE EULA).
set -euo pipefail
UE=${UE:-/ue}; CIKTI=$1; URETIM=${2:-0}; cd "$UE"
find Engine -path '*/Intermediate/Build/*' -name '*.gch' > /tmp/gch.txt || true
if [ "$URETIM" = 1 ]; then find Engine -path '*/Intermediate/Build/*' -type f ! -name '*.gch' > /tmp/dosya.txt
else find Engine -path '*/Intermediate/Build/*' -type f \( -name '*.o' -o -name '*.d' -o -name '*.dep.json' -o -name '*.ispc*' \) > /tmp/dosya.txt; fi
cp /tmp/gch.txt "Engine/Intermediate/gch-$(basename "$CIKTI" .tar.zst).txt"; echo "Engine/Intermediate/gch-$(basename "$CIKTI" .tar.zst).txt" >> /tmp/dosya.txt
tar -c -T /tmp/dosya.txt | zstd -T0 -6 -q -o "$CIKTI"
wc -l /tmp/dosya.txt; ls -la "$CIKTI"
