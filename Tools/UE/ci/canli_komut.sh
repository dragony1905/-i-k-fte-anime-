#!/usr/bin/env bash
# Canlı döngünün o an çalıştıracağı iş (geliştirirken değişir).
set -uo pipefail
export GITHUB_OUTPUT=/tmp/cikti.env
Tools/UE/ci/oyun_bagla.sh || exit 1
# YALNIZ: bu gönderimde yenilenecek varlıklar; içerik hiç yoksa tam aktarım yapılır
YALNIZ="malzeme,hacim,harita"
OZET=$(git ls-tree -r HEAD RawAssets Content/Data Source/CigKofteciSimulatorEditor | sha1sum)
if [ ! -f Content/Kofte/Maps/Mahalle.umap ]; then YALNIZ=""; fi
if [ "$OZET" != "$(cat /tmp/aktarim_ozet 2>/dev/null)" ]; then
  export YALNIZ; Tools/UE/ci/oyun_aktar.sh && echo "$OZET" > /tmp/aktarim_ozet; echo "aktarım rc=$?"
fi
# MOBIL=1 telefon çizicisi (tam gün), MASAUSTU=1 bilgisayar çizicisi (SM6, Lumen; işlemciyle çok yavaş, yalnızca iki görüntü; lavapipe bindless desteklemediği için yalnızca burada kapalı)
MOBIL=0; MASAUSTU=1
[ "$MOBIL" = 1 ] && { Tools/UE/ci/oyun_dene.sh mobil 1 3600 -FeatureLevelES31; echo "deneme rc=$?"; }
[ "$MASAUSTU" = 1 ] && { EN=640 BOY=360 Tools/UE/ci/oyun_dene.sh masaustu 2 3600 -KofteKisa "-ini:Engine:[ShaderPlatformConfig VULKAN_SM6]:BindlessConfiguration=Disabled"; echo "masaüstü rc=$?"; }
true
