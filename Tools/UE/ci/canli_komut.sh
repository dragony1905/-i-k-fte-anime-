#!/usr/bin/env bash
# Canlı döngünün o an çalıştıracağı iş (geliştirirken değişir).
set -uo pipefail
export GITHUB_OUTPUT=/tmp/cikti.env
Tools/UE/ci/oyun_bagla.sh || exit 1
# YALNIZ: bu gönderimde yenilenecek varlıklar; içerik hiç yoksa tam aktarım yapılır
YALNIZ="malzeme,T_CloudPanorama,SM_GroundLots"
OZET=$(git ls-tree -r HEAD RawAssets Content/Data Source/CigKofteciSimulatorEditor | sha1sum)
if [ ! -f Content/Kofte/Maps/Mahalle.umap ]; then YALNIZ=""; fi
if [ "$OZET" != "$(cat /tmp/aktarim_ozet 2>/dev/null)" ]; then
  export YALNIZ; Tools/UE/ci/oyun_aktar.sh && echo "$OZET" > /tmp/aktarim_ozet; echo "aktarım rc=$?"
fi
Tools/UE/ci/oyun_dene.sh mobil 1 3600 -FeatureLevelES31; echo "deneme rc=$?"
