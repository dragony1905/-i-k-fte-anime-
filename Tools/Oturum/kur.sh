#!/bin/bash
# Yeni oturumda çalışma alanını kurar. Önce depo /home/claude/-i-k-fte-anime- altına klonlanmış olmalı.
# Unreal kaynağı yalnız yerel tür denetimi içindir: Epic hesabı bağlı GitHub erişimi ister, depoya ASLA konmaz (EULA).
set -e
P=/home/claude/-i-k-fte-anime-; [ -d $P ] || { echo "depo $P altında değil"; exit 1; }
ln -sfn $P /home/claude/oyun; mkdir -p /home/claude/ajan /home/claude/gorsel /tmp/arsiv
for f in chk ct getir bitti; do cp $P/Tools/Oturum/$f.sh /tmp/$f.sh; cp $P/Tools/Oturum/$f.sh /home/claude/ajan/$f.sh; chmod +x /tmp/$f.sh /home/claude/ajan/$f.sh; done
cp $P/Tools/Oturum/AJAN_KURALLARI.md /home/claude/ajan/KURALLAR.md
python3 -c "import bpy, cv2, numpy" 2>/dev/null || pip install -q --break-system-packages bpy opencv-python-headless numpy pillow fonttools
U=/home/claude/unrealengine/unrealengine
if [ ! -d $U/Engine/Source/Runtime ]; then
  mkdir -p /home/claude/unrealengine; cd /home/claude/unrealengine
  git clone -q --depth 1 --branch 5.9.0-release --filter=blob:none --no-checkout https://github.com/UnrealEngine/unrealengine unrealengine || { echo "Unreal kaynağına erişim yok: önce add_repo UnrealEngine/unrealengine"; exit 1; }
  cd $U; git sparse-checkout set $(cat $P/Tools/Oturum/ue_klasorleri.txt); git checkout -q
fi
H=/home/claude/uht
if [ ! -f $H/bin/Release/net10.0/uht.dll ] && command -v dotnet >/dev/null; then mkdir -p $H; cp $P/Tools/UE/uht/* $H/; (cd $H && UE_ROOT=$U dotnet build -c Release -v q 2>&1 | tail -3); fi
command -v dotnet >/dev/null || echo "dotnet 10 SDK gerekli (UHT denetimi)"; command -v clang >/dev/null || echo "clang gerekli"
echo "hazır. Dene: /tmp/ct.sh yasam ; /tmp/chk.sh KofteFootball ; UE_ROOT=$U python3 $P/Tools/UE/yerel_denetim.py tek"
