#!/usr/bin/env bash
# Hedef platformun araçlarını kurar ve ortam değişkenlerini yazar: hedef_ortam.sh Android|Wasm   (hazirla.sh'den sonra)
set -euo pipefail
case "$1" in
  Android)
    SDK=${ANDROID_SDK_ROOT:-/usr/local/lib/android/sdk}; J=$(ls -d /usr/lib/jvm/*21* 2>/dev/null | head -1); [ -n "$J" ] || J=$(ls -d /usr/lib/jvm/*17* | head -1)
    ls "$SDK" "$SDK/ndk" "$SDK/build-tools" "$SDK/platforms" | tr '\n' ' '; echo
    # Lisanslar GitHub makinesinde zaten kabul edilmiş durumda; yalnızca Unreal'ın istediği sürümler eklenir.
    SM=$(ls "$SDK"/cmdline-tools/*/bin/sdkmanager | tail -1)
    export JAVA_HOME="$J"; "$SM" "platforms;android-36" "build-tools;36.0.0" "ndk;27.2.12479018" "platform-tools" 2>&1 | grep -vE "^\[|^$" | tail -5
    N="$SDK/ndk/27.2.12479018"; [ -d "$N/toolchains/llvm" ]
    { echo "ANDROID_HOME=$SDK"; echo "NDKROOT=$N"; echo "NDK_ROOT=$N"; echo "JAVA_HOME=$J"; } >> "$GITHUB_ENV"
    "$J/bin/java" -version 2>&1 | head -1;;
  Wasm)
    git clone -q --depth 1 https://github.com/emscripten-core/emsdk.git /tmp/emsdk
    cd /tmp/emsdk && ./emsdk install 6.0.10 | tail -2 && ./emsdk activate 6.0.10 | tail -1
    echo "WASM_EMSDK_ROOT=/tmp/emsdk" >> "$GITHUB_ENV"; cat upstream/emscripten/emscripten-version.txt;;
esac
