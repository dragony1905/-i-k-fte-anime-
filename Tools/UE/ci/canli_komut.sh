#!/usr/bin/env bash
# Canlı döngünün o an çalıştıracağı iş (geliştirirken değişir).
set -uo pipefail
export GITHUB_OUTPUT=/tmp/cikti.env
Tools/UE/ci/oyun_bagla.sh || exit 1
# YALNIZ: yenilenecek varlıklar. Son aktarımdan beri değişen ham dosyalar bulunur; içerik hiç yoksa ya da fark çıkarılamıyorsa tam aktarım yapılır
YALNIZ=""; SON=$(cat /tmp/aktarim_commit 2>/dev/null)
if [ -n "$SON" ] && git cat-file -e "$SON" 2>/dev/null; then
  DEGISEN=$(git diff --name-only "$SON" HEAD -- RawAssets | sed -E 's#.*/##; s/\.[^.]+$//' | sort -u)
  YALNIZ=$( { echo malzeme; echo hacim; echo harita; echo "$DEGISEN"; echo "$DEGISEN" | grep -qE '^T_.*_(BC|N|ORM)$' && echo dizi; git diff --name-only "$SON" HEAD -- RawAssets | grep -qE 'Characters|Animations' && echo karakter; git diff --name-only "$SON" HEAD -- RawAssets | grep -q Audio && echo ses; } | grep . | paste -sd,)
  # Köşe rengindeki malzeme numarası materials.json sırasına bağlı: o değişince bütün modeller yenilenir
  echo "$DEGISEN" | grep -qx materials && YALNIZ="$YALNIZ,model"
  git diff "$SON" HEAD -- Source/CigKofteciSimulatorEditor/KofteImportCommandlet.cpp | grep -qE '^[+-].*(AddLods|LodError|Keep\[)' && YALNIZ="$YALNIZ,model"   # sade modellerin kuralı değişti
  git diff "$SON" HEAD -- Source/CigKofteciSimulatorEditor/KofteImportCommandlet.cpp | grep -qE '^[+-].*AlphaCoverage' && YALNIZ="$YALNIZ,T_LeavesGreen_BC,T_LeavesSakura_BC"
fi
OZET=$(git ls-tree -r HEAD RawAssets Content/Data Source/CigKofteciSimulatorEditor Source/CigKofteciSimulator/World/KofteBatch.h | sha1sum)
if [ ! -f Content/Kofte/Maps/Mahalle.umap ]; then YALNIZ=""; fi
if [ "$OZET" != "$(cat /tmp/aktarim_ozet 2>/dev/null)" ]; then
  export YALNIZ; echo "yenilenecek: ${YALNIZ:-hepsi}"; Tools/UE/ci/oyun_aktar.sh; rc=$?; echo "aktarım rc=$rc"; [ "$rc" = 0 ] || exit 1   # yarım içerik sınanmaz, yayına çıkmaz
  echo "$OZET" > /tmp/aktarim_ozet; git rev-parse HEAD > /tmp/aktarim_commit
fi
# MOBIL=1 telefon çizicisi (tam gün), MASAUSTU=1 bilgisayar çizicisi (SM6, Lumen; işlemciyle çok yavaş, yalnızca iki görüntü; lavapipe bindless desteklemediği için yalnızca burada kapalı)
MOBIL=1; MASAUSTU=0; ZIP=1; DUSUK=0
[ "${GITHUB_REF_NAME:-main}" = main ] || ZIP=0   # yan dal sınanır ama yayına konmaz
# DUSUK=1 "Düşük" kalitede doku netliği: doku akışı açık, bir kez oyunun ayarıyla, bir kez motorun ilk değeriyle (Boost 0,3)
if [ "$DUSUK" = 1 ]; then
  CVAR=r.TextureStreaming=1 Tools/UE/ci/oyun_dene.sh dusuk 0 1500 -FeatureLevelES31 -KofteKisa; echo "düşük rc=$?"
  CVAR=r.TextureStreaming=1,r.Streaming.Boost=0.3 Tools/UE/ci/oyun_dene.sh dusuk_eski 0 1500 -FeatureLevelES31 -KofteKisa; echo "düşük (eski) rc=$?"
fi
OYUN=0; [ "$MOBIL" = 1 ] && { CVAR="r.StaticMeshLODDistanceScale=1.4,r.Shadow.LODDistanceFactor.CascadeScale=1.0" Tools/UE/ci/oyun_dene.sh mobil 1 3600 -FeatureLevelES31; OYUN=$?; echo "deneme rc=$OYUN"; }
# ZIP=1 Unreal'da doğrudan açılabilen proje paketi, oyun testi geçtiyse yayına konur
[ "$ZIP" = 1 ] && [ "$OYUN" = 0 ] && { Tools/UE/ci/proje_zip.sh; echo "proje zip rc=$?"; }
if [ "$MASAUSTU" = 1 ]; then
  mkdir -p Config/Linux; printf '[ShaderPlatformConfig VULKAN_SM6]\nBindlessConfiguration=Disabled\n' > Config/Linux/LinuxEngine.ini
  # Sanal gölge haritası ve Nanite dalga işlemi ister, yazılımsal çizicide yok: denemede ikisi kapalı
  CVAR=r.Shadow.Virtual.Enable=0,r.Nanite=0 EN=640 BOY=360 Tools/UE/ci/oyun_dene.sh masaustu 2 4500 -KofteKisa; echo "masaüstü rc=$?"; rm -rf Config/Linux
fi
true
