#!/bin/bash
# kullanım: chk.sh [süzgeç] -> UHT + gerçek başlıklarla derleme, kısa çıktı
cd /home/claude/oyun
export UE_ROOT=/home/claude/unrealengine/unrealengine
python3 Tools/UE/yerel_denetim.py uht 2>&1 | grep -vE "UYARI|^$" | tail -${UHTN:-12} | cut -c1-400
JOBS=1 python3 - "$1" <<'PY' 2>&1 | grep -vE "^In file included|^\s+\| |note: expanded" | cut -c1-330 | head -${MAXL:-90}
import sys; sys.path.insert(0,'/home/claude/oyun/Tools/UE'); import yerel_denetim as y
y.compile_all(sys.argv[1])
PY
