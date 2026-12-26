#!/usr/bin/env bash
# UnrealBuildTool'u çalıştırır. Süzgecin elediği bir klasör gerekirse onu indirip yeniden dener.
UE=${UE:-/ue}; BURASI="$(cd "$(dirname "$0")" && pwd)"
cd "$UE" && source Engine/Build/BatchFiles/Linux/SetupEnvironment.sh -dotnet Engine/Build/BatchFiles/Linux >/dev/null
for i in $(seq 1 12); do
  dotnet Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll "$@" 2>&1 | tee /tmp/ubt_cikti.txt; rc=${PIPESTATUS[0]}
  [ "$rc" = 0 ] && exit 0
  yol=$(grep -oE "(Could not find (a part of the path|file)|does not exist:|Unable to find) '?/ue/[^' ]+" /tmp/ubt_cikti.txt | head -1 | grep -oE "/ue/[^' ]+" | sed 's/[.,;:]*$//')
  [ -z "$yol" ] && exit "$rc"
  while :; do # var olan en yakın üst klasörün altını iste
    s=$(python3 "$BURASI/bagimlilik_getir.py" "$UE" "$yol"); echo "$s"
    case "$s" in "0 dosya"*) yol=$(dirname "$yol"); [ "$yol" = "$UE/Engine" ] && exit "$rc";; *) break;; esac
  done
done
exit 1
