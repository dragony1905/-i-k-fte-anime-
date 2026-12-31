#!/bin/bash
# Üzerine yazılmış bir sonucu dalın hareket kaydından bulur: bitti.sh <commit'in ilk 7 hanesi> [dal=kanit] -> /tmp/bak
R=dragony1905/-i-k-fte-anime-; cd /home/claude/oyun
for s in $(gh api "repos/$R/activity?ref=refs/heads/${2:-kanit}&per_page=100" --jq '.[].after'); do
  case "$(gh api repos/$R/commits/$s --jq .commit.message 2>/dev/null | head -1)" in *bitti*$1*)
    git fetch -q origin $s && rm -rf /tmp/bak && mkdir /tmp/bak && git archive $s | tar -x -C /tmp/bak
    python3 -c "import json;d=json.load(open('/tmp/bak/mobil/sonuc.json'));print(d['gecen'],'geçti',d['kalan'],'kaldı');[print('KALDI',x['ad'],x['ayrinti']) for x in d['denetimler'] if not x['gecti']]"; exit;; esac
done; echo "bulunamadı"
