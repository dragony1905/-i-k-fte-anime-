#!/usr/bin/env bash
# Canlı geliştirme döngüsü: motor hazır bir makinede main dalını izler; her yeni gönderimde Tools/UE/ci/canli_komut.sh'i
# çalıştırır ve sonucu (günlük, ekran görüntüsü) "kanit" dalına koyar. 25 dakika yeni gönderim gelmezse ya da süre dolarsa biter.
# KOMUT: çalıştırılacak betik; DAL: sonuç dalı; IZLE: yalnızca bu dosya değişince yeniden çalış (boş: her gönderimde)
set -uo pipefail
KOMUT=${KOMUT:-Tools/UE/ci/canli_komut.sh}; DAL=${DAL:-kanit}; IZLE=${IZLE:-}
IZLENEN=${GITHUB_REF_NAME:-main}   # kaynak dal: iş hangi dalda başlatıldıysa o
cd "$GITHUB_WORKSPACE"; SON=""; BOS=$(date +%s); BITIS=$(( $(date +%s) + ${CANLI_SURE:-15000} ))
gonder() { Tools/UE/ci/kanit_yolla.sh "$DAL" Saved/Kanit "$1"; }
while [ "$(date +%s)" -lt "$BITIS" ]; do
  git fetch -q origin "$IZLENEN"; YENI=$(git rev-parse FETCH_HEAD)
  if [ -n "$IZLE" ] && [ -n "$SON" ] && [ "$YENI" != "$SON" ] && [ "$(git rev-parse "$YENI:$IZLE")" = "$(git rev-parse "$SON:$IZLE")" ]; then
    if [ $(( $(date +%s) - BOS )) -gt "${BEKLE:-1500}" ]; then echo "yeni istek yok"; break; fi; sleep 20; continue
  fi
  if [ "$YENI" != "$SON" ]; then
    git reset -q --hard "$YENI"; SON=$YENI; echo "=== $(date +%T) $(git log -1 --format='%h %s')"
    rm -rf Saved/Kanit; mkdir -p Saved/Kanit; ( echo "calisiyor $YENI"; date -u ) > Saved/Kanit/DURUM.txt; gonder "çalışıyor ${YENI:0:7}"
    if grep -q '^BITIR$' "$KOMUT"; then echo "bitirme isteği"; break; fi
    timeout 9000 bash "$KOMUT" > Saved/Kanit/cikti.txt 2>&1 & IS=$!
    for _ in $(seq 1 150); do # ara sonuçlar da görülsün
      for _ in 1 2 3 4 5 6; do sleep 10; kill -0 $IS 2>/dev/null || break 2; done
      for f in /tmp/aktarim.txt /tmp/oyun_*.txt /tmp/uat.log /tmp/hedef.log /tmp/tamam.log; do [ -f "$f" ] && tail -c 60000 "$f" > "Saved/Kanit/ara_$(basename "$f")"; done
      gonder "sürüyor ${YENI:0:7}"
    done
    wait $IS; rc=$?
    ( echo "bitti $YENI rc=$rc"; date -u ) > Saved/Kanit/DURUM.txt; tail -5 Saved/Kanit/cikti.txt; gonder "bitti ${YENI:0:7} rc=$rc"; BOS=$(date +%s)
  elif [ $(( $(date +%s) - BOS )) -gt "${BEKLE:-1500}" ]; then echo "25 dakikadır yeni gönderim yok"; break
  else sleep 12; fi
done
