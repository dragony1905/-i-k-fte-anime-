#!/bin/bash
# kanit dallarının o anki hâlini bir kez çeker (varsa atlar); $1: satır sayısı
cd /home/claude/oyun; mkdir -p /tmp/arsiv; touch /tmp/arsiv/liste.txt
git fetch -q origin '+refs/heads/kanit*:refs/remotes/origin/kanit*' 2>/dev/null
for b in $(git for-each-ref --format='%(refname:short)' refs/remotes/origin/ | grep kanit); do
  n=${b#origin/}; h=$(git rev-parse --short $b); d=/tmp/arsiv/$n/$h
  [ -d "$d" ] && continue
  mkdir -p "$d"; git archive $b | tar -x -C "$d"; echo "$(date -u +%H:%M:%S) $n $h $(git log -1 --format=%s $b) $(find $d -name '*.png' -o -name '*.jpg' | wc -l) resim" >> /tmp/arsiv/liste.txt
done
tail -${1:-4} /tmp/arsiv/liste.txt
