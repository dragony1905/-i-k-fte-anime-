#!/usr/bin/env bash
# Canlı geliştirme döngüsü: motor hazır bir makinede main dalını izler; her yeni gönderimde Tools/UE/ci/canli_komut.sh'i
# çalıştırır ve sonucu (günlük, ekran görüntüsü) "kanit" dalına koyar. 25 dakika yeni gönderim gelmezse ya da süre dolarsa biter.
set -uo pipefail
cd "$GITHUB_WORKSPACE"; SON=""; BOS=$(date +%s); BITIS=$(( $(date +%s) + ${CANLI_SURE:-15000} ))
gonder() { # Saved/Kanit -> kanit dalı (tek kayıt, geçmişsiz)
  rm -rf /tmp/kanit && mkdir -p /tmp/kanit && cp -r Saved/Kanit/. /tmp/kanit/ 2>/dev/null
  find /tmp/kanit -name '*.png' | while read -r f; do python3 - "$f" <<'PY'
import sys
from PIL import Image
f = sys.argv[1]; Image.open(f).convert("RGB").save(f[:-4] + ".jpg", quality=88)
PY
  rm -f "$f"; done
  find /tmp/kanit -type f -size +8M -exec sh -c 'tail -c 4000000 "$1" > "$1.son" && rm "$1"' _ {} \;
  (cd /tmp/kanit && git init -q -b kanit && git add -A && git -c user.name=kofte-ci -c user.email=noreply@github.com commit -q -m "$1" \
    && git push -q -f "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" kanit 2>&1 | sed "s/${GH_TOKEN}/***/g")
}
python3 -c "import PIL" 2>/dev/null || pip install -q pillow --break-system-packages
while [ "$(date +%s)" -lt "$BITIS" ]; do
  git fetch -q origin main; YENI=$(git rev-parse origin/main)
  if [ "$YENI" != "$SON" ]; then
    git reset -q --hard "$YENI"; SON=$YENI; echo "=== $(date +%T) $(git log -1 --format='%h %s')"
    rm -rf Saved/Kanit; mkdir -p Saved/Kanit; ( echo "calisiyor $YENI"; date -u ) > Saved/Kanit/DURUM.txt; gonder "çalışıyor ${YENI:0:7}"
    if grep -q '^BITIR$' Tools/UE/ci/canli_komut.sh; then echo "bitirme isteği"; break; fi
    timeout 9000 bash Tools/UE/ci/canli_komut.sh > Saved/Kanit/cikti.txt 2>&1 & IS=$!
    for _ in $(seq 1 150); do # ara sonuçlar da görülsün
      for _ in 1 2 3 4 5 6; do sleep 10; kill -0 $IS 2>/dev/null || break 2; done
      for f in /tmp/aktarim.txt /tmp/oyun_*.txt /tmp/uat.log; do [ -f "$f" ] && tail -c 60000 "$f" > "Saved/Kanit/ara_$(basename "$f")"; done
      gonder "sürüyor ${YENI:0:7}"
    done
    wait $IS; rc=$?
    ( echo "bitti $YENI rc=$rc"; date -u ) > Saved/Kanit/DURUM.txt; tail -5 Saved/Kanit/cikti.txt; gonder "bitti ${YENI:0:7} rc=$rc"; BOS=$(date +%s)
  elif [ $(( $(date +%s) - BOS )) -gt 1500 ]; then echo "25 dakikadır yeni gönderim yok"; break
  else sleep 12; fi
done
