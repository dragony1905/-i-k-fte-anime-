#!/usr/bin/env bash
# Unreal'da doğrudan açılabilen proje paketi: depo dosyaları + içe aktarılmış Content/Kofte. "gelisim" yayınına konur.
set -euo pipefail
cd "$GITHUB_WORKSPACE"; Z=/tmp/proje/CigKofteciSimulator; P=/tmp/CigKofteciSimulator-UE5-proje.zip; rm -rf /tmp/proje "$P"; mkdir -p "$Z"
[ -f Content/Kofte/Maps/Mahalle.umap ] || { echo "Content/Kofte yok"; exit 1; }
git ls-files -z -- CigKofteciSimulator.uproject README.md Source Config Content Build Docs Tests Tools RawAssets | xargs -0 cp --parents -t "$Z"
cp -r Content/Kofte "$Z/Content/"
cat > "$Z/OKU.txt" <<'OKU'
Çiğ Köfteci Simulator, Unreal Engine 5.9 projesi

1. Unreal Engine 5.9 kurulu olsun (Windows'ta Visual Studio 2022 ve "C++ ile oyun geliştirme" bileşeni de gerekir).
2. CigKofteciSimulator.uproject dosyasına çift tıkla; "modülleri derleyelim mi" sorusuna evet de.
3. Content/Kofte/Maps/Mahalle haritası açılır. Oynat'a bas.

Varlıklar içe aktarılmış durumda. Ham dosyalar değişirse: UnrealEditor-Cmd CigKofteciSimulator.uproject -run=KofteImport -unattended
OKU
N=$(find "$Z/Content/Kofte" \( -name '*.uasset' -o -name '*.umap' \) | wc -l); M=$(find Content/Kofte \( -name '*.uasset' -o -name '*.umap' \) | wc -l); [ "$N" = "$M" ] && [ "$N" -gt 700 ] || { echo "eksik varlık: $N / $M"; exit 1; }
(cd /tmp/proje && zip -q -r -6 "$P" CigKofteciSimulator); unzip -tqq "$P"; rm -rf /tmp/proje
echo "$N Unreal dosyası, $(unzip -l "$P" | tail -1)"; ls -la "$P"
gh release upload gelisim "$P" --clobber -R "$GITHUB_REPOSITORY" && echo "yayına kondu"
