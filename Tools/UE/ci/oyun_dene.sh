#!/usr/bin/env bash
# Oyunu gerçek motorda, ekran kartı olmadan (Mesa lavapipe) açar; bir iş gününü baştan sona oynar ve ekran görüntüsü alır.
# Kullanım: oyun_dene.sh <ad> <kalite 0-3> <süre sn> [ek motor seçenekleri]
set -uo pipefail
UE=${UE:-/ue}; PROJE="$GITHUB_WORKSPACE/CigKofteciSimulator.uproject"; AD=$1; KALITE=$2; SURE=$3; shift 3
K="$GITHUB_WORKSPACE/Saved/Kanit/$AD"; rm -rf "$K" "$GITHUB_WORKSPACE/Saved/KofteSmoke"; mkdir -p "$K"
export SDL_AUDIODRIVER=dummy
date +%T
timeout $((SURE + 120)) "$UE/Engine/Binaries/Linux/UnrealEditor" "$PROJE" /Game/Kofte/Maps/Mahalle -game -RenderOffScreen -vulkan -AllowCPUDevices \
  -ResX="${EN:-1280}" -ResY="${BOY:-720}" -ForceRes -KofteSmoke -KofteKalite="$KALITE" -unattended -nosplash -nopause -stdout -FullStdOutLogOutput -DDC=KofteCI \
  -dpcvars="r.PSOPrecaching=0,r.TextureStreaming=0,r.OneFrameThreadLag=0,r.RDG.TransientAllocator=0${CVAR:+,$CVAR}" -NoProgressTimeout=2400 -HangTimeout=0 -ExitTimeout="$SURE" -abslog="$K/oyun.log" "$@" > "/tmp/oyun_$AD.txt" 2>&1; rc=$?
date +%T
cp -r "$GITHUB_WORKSPACE"/Saved/KofteSmoke/* "$K/" 2>/dev/null
echo "çıkış kodu: $rc"; ls -la "$K"
grep -E "Selected (Physical)?Device|LogVulkanRHI: (Display: )?Vulkan RHI ShaderPlatform|Feature Level|DENETIM|KOFTE DUMAN" "/tmp/oyun_$AD.txt" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | head -60
echo "--- hatalar"
grep -E "Error:|Fatal|Assertion|Ensure|Unhandled|Signal|failed to compile|Failed to compile" "/tmp/oyun_$AD.txt" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | cut -c1-400 | sort | uniq -c | sort -rn | head -50
[ "$rc" = 0 ] || { echo "--- son satırlar"; tail -40 "/tmp/oyun_$AD.txt" | cut -c1-400; }
[ -f "$K/sonuc.json" ] && cat "$K/sonuc.json"
exit "$rc"
