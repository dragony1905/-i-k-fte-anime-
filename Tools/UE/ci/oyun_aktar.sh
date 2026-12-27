#!/usr/bin/env bash
# Ham varlıkları (FBX, doku, ses) gerçek Unreal editörünün komut satırıyla .uasset'e çevirir.
set -uo pipefail
UE=${UE:-/ue}; PROJE="$GITHUB_WORKSPACE/CigKofteciSimulator.uproject"; G="${GITHUB_WORKSPACE}/Saved/Kanit"; mkdir -p "$G"
ED="$UE/Engine/Binaries/Linux/UnrealEditor-Cmd"; [ -x "$ED" ] || ED="$UE/Engine/Binaries/Linux/UnrealEditor"
date +%T
timeout 5400 "$ED" "$PROJE" -run=KofteImport ${YALNIZ:+"-Yalniz=$YALNIZ"} -unattended -nullrhi -nosplash -nopause -stdout -FullStdOutLogOutput -DDC=KofteCI -NoProgressTimeout=1500 -abslog="$G/aktarim.log" > /tmp/aktarim.txt 2>&1; rc=$?
date +%T
echo "çıkış kodu: $rc"
grep -E "LogKofteImport|KOFTE AKTARIM" /tmp/aktarim.txt | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | grep -vE "Error" | tail -12
echo "--- hatalar ve uyarılar (ilk 60 farklı satır)"
grep -E "Error:|Fatal|Assertion|Ensure|Unhandled|Signal" /tmp/aktarim.txt | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | sort | uniq -c | sort -rn | head -60
grep -E "Warning:" /tmp/aktarim.txt | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | sort | uniq -c | sort -rn | head -25
find "$GITHUB_WORKSPACE/Content/Kofte" -name '*.uasset' -o -name '*.umap' 2>/dev/null | sed -E 's#.*/Content/Kofte/([^/]+)/.*#\1#' | sort | uniq -c
du -sh "$GITHUB_WORKSPACE/Content/Kofte" 2>/dev/null
[ "$rc" = 0 ] || tail -30 /tmp/aktarim.txt
exit "$rc"
