#!/usr/bin/env bash
# Bir klasördeki günlük ve ekran görüntülerini tek kayıtlık, geçmişsiz bir dala koyar: kanit_yolla.sh <dal> <klasör> <ileti>
# (Actions çıktıları her yerden indirilemediği için sonuçlar dalda da durur. PNG -> JPG, büyük günlüklerin yalnızca sonu.)
set -uo pipefail
DAL=$1; K=/tmp/yolla_$DAL; rm -rf "$K" && mkdir -p "$K" && cp -r "$2"/. "$K"/ 2>/dev/null
python3 -c "import PIL" 2>/dev/null || pip install -q pillow --break-system-packages
find "$K" -name '*.png' | while read -r f; do python3 - "$f" <<'PY'
import sys
from PIL import Image
f = sys.argv[1]
try: Image.open(f).convert("RGB").save(f[:-4] + ".jpg", quality=88)
except Exception as e: print("okunamadı", f, e)
PY
rm -f "$f"; done
find "$K" -type f -size +8M -exec sh -c 'tail -c 4000000 "$1" > "$1.son" && rm "$1"' _ {} \;
cd "$K" && git init -q -b "$DAL" && git add -A && git -c user.name=kofte-ci -c user.email=noreply@github.com commit -q -m "$3" \
  && git push -q -f "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" "$DAL" 2>&1 | sed "s/${GH_TOKEN}/***/g"
