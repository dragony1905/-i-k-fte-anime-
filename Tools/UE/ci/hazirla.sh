#!/usr/bin/env bash
# GitHub Actions makinesinde Unreal Engine 5.9 kaynak ağacını kurar (/ue).
# Kaynak: https://github.com/UnrealEngine/UnrealEngine (EULA: LICENSE.txt). Motor dosyaları bu depoya yüklenmez.
set -euo pipefail
UE=${UE:-/ue}
SURUM=${UE_SURUM:-5.9.0-release}
baslik() { echo "::group::$*"; date +%T; }
son() { echo "::endgroup::"; }

baslik "Disk alanı aç"
df -h /
# HEDEF=Android iken makinedeki Android SDK ve Java yerinde kalır; ANDROID adlı bağımlılık klasörleri de indirilir.
SIL="/usr/share/dotnet /opt/ghc /usr/local/.ghcup /opt/hostedtoolcache/CodeQL /usr/share/swift /usr/local/share/boost /usr/local/share/powershell /usr/local/share/chromium /usr/share/miniconda /opt/microsoft /opt/google /opt/az /usr/local/lib/node_modules"
[ "${HEDEF:-}" = Android ] || SIL="$SIL /usr/local/lib/android /usr/lib/jvm"
sudo rm -rf $SIL /usr/local/julia*
sudo docker image prune --all --force >/dev/null 2>&1 || true
df -h /; free -h; nproc
son

baslik "Unreal kaynak kodu ($SURUM)"
sudo mkdir -p "$UE" && sudo chown "$(id -u):$(id -g)" "$UE"
git -c advice.detachedHead=false clone -q --depth 1 --branch "$SURUM" --filter=blob:none --no-checkout https://github.com/UnrealEngine/UnrealEngine.git "$UE"
cd "$UE"
git sparse-checkout init --no-cone
cp "$GITHUB_WORKSPACE/Tools/UE/ci/kaynak_suzgeci.txt" .git/info/sparse-checkout
git checkout -q
du -sh --exclude=.git . | tail -1
son

baslik "İkili bağımlılıklar"
mapfile -t HARIC < <(grep -v '^#' "$GITHUB_WORKSPACE/Tools/UE/ci/bagimlilik_haric.txt" | grep -vx "${HEDEF:-Linux}" | sed '/^$/d;s/^/--exclude=/')
chmod +x Engine/Build/BatchFiles/Linux/*.sh Engine/Binaries/DotNET/GitDependencies/linux-x64/GitDependencies
Engine/Build/BatchFiles/Linux/GitDependencies.sh --force --no-cache --threads=24 "${HARIC[@]}" 2>&1 | tr "\r" "\n" | tail -2
du -sh --exclude=.git . | tail -1
son

baslik "Linux derleyicisi"
(cd Engine/Build/BatchFiles/Linux && ./SetupToolchain.sh) | tail -3 || true
ls Engine/Extras/ThirdPartyNotUE/SDKs/HostLinux/Linux_x64/ || true
son

# Oyunda kullanılmayan büyük parçalar (yerleşik web tarayıcısı, SpeedTree) derlemeye girmez.
printf '\n[/Script/BuildSettings.BuildSettings]\nbCompileCEF3=False\nbCompileSpeedTree=False\n' >> Engine/Config/BaseEngine.ini

# Android: motor 5.8'den beri komut havuzunu her karede kırpıyor (vkTrimCommandPool); MediaTek sürücüleri bunda çökebiliyor. Eski, seyrek temizlik kullanılır.
if [ "${HEDEF:-}" = Android ]; then V=Engine/Source/Runtime/VulkanRHI/Private/VulkanRHI.cpp
  sed -i 's/bool bTrimMemory = true;/bool bTrimMemory = false;/' "$V"; [ "$(grep -c 'bool bTrimMemory = false;' "$V")" = 1 ] || { echo "Vulkan yaması uygulanamadı"; exit 1; }; fi

# Kaynak dosyaların tarihi sabitlenir: başka makinede derlenmiş .o dosyaları "güncel" sayılabilsin.
find "$UE/Engine" -path "$UE/Engine/Intermediate" -prune -o -type f -newermt '2021-01-01' -print0 | xargs -0 -P4 -n 2000 touch -h -d '2020-01-01T00:00:00Z'
find "$GITHUB_WORKSPACE" -path '*/.git' -prune -o -type f -print0 | xargs -0 touch -h -d '2020-01-01T00:00:00Z'

baslik "UnrealBuildTool"
# Parça parça derlemede eylem geçmişi makineler arasında taşınmaz; güncellik yalnızca tarih ve içerikten anlaşılsın.
python3 "$GITHUB_WORKSPACE/Tools/UE/ci/ubt_yamasi.py" "$UE"
set +u; source Engine/Build/BatchFiles/Linux/SetupEnvironment.sh -dotnet Engine/Build/BatchFiles/Linux; set -u
# 5.9'da araç derlendikten sonra ayrıca "publish" edilir; motorun kendi betiği ikisini de yapar.
chmod +x Engine/Build/BatchFiles/*.sh
Engine/Build/BatchFiles/BuildUBT.sh > /tmp/ubt.log 2>&1 || { grep -E "error|warning" /tmp/ubt.log | sort -u | head -40; tail -20 /tmp/ubt.log; exit 1; }
tail -4 /tmp/ubt.log
ls -la Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll
son
df -h / | tail -1
