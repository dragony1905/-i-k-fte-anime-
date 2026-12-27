#!/usr/bin/env bash
# Türetilmiş veri önbelleği (gölgelendirici vb.): ddc.sh ac | paketle
set -euo pipefail
case "$1" in
  ac)
    rm -f /tmp/birlesik.tar.zst; sudo mkdir -p /ddc && sudo chown "$(id -u)" /ddc
    if [ -f /tmp/ddc.tar.zst ]; then zstd -dc /tmp/ddc.tar.zst | tar -x -C /ddc; rm -f /tmp/ddc.tar.zst; du -sh /ddc; fi
    grep -q KofteCI /ue/Engine/Config/BaseEngine.ini || printf '\n[DerivedDataCacheGraphs]\nKofteCI=(KofteYerel)\n[DerivedDataCacheStores]\nKofteYerel=(Type=FileSystem, UnusedFileAge=34, Path=/ddc, DeprecationWarning=false)\n' >> /ue/Engine/Config/BaseEngine.ini;;
  paketle) if [ -d /ddc ]; then tar -c -C /ddc . | zstd -T0 -3 -q -f -o /tmp/ddc.tar.zst; ls -la /tmp/ddc.tar.zst; fi;;
esac
