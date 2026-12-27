#!/usr/bin/env bash
# Canlı döngünün o an çalıştıracağı iş (geliştirirken değişir).
set -uo pipefail
export GITHUB_OUTPUT=/tmp/cikti.env
Tools/UE/ci/oyun_bagla.sh || exit 1
Tools/UE/ci/oyun_aktar.sh; echo "aktarım rc=$?"
Tools/UE/ci/oyun_dene.sh mobil 1 3000 -FeatureLevelES31; echo "deneme rc=$?"
