#!/usr/bin/env bash
# Android paketleme makinesinin işi (.github/workflows/ue5-android.yml, "Canlı paketleme"). Bu dosya değişince yeniden çalışır. istek: 15
set -uo pipefail
export GITHUB_OUTPUT=/tmp/cikti.env
Tools/UE/ci/oyun_bagla.sh || exit 1
OZET=$(git ls-tree -r HEAD RawAssets Content/Data Source/CigKofteciSimulatorEditor | sha1sum)
if [ "$OZET" != "$(cat /tmp/aktarim_ozet 2>/dev/null)" ]; then
  # İçe aktarma Android araçlarını görmez: editör açılırken "adb" sunucusunu başlatıp onun kapanmasını bekliyordu
  env -u ANDROID_HOME -u ANDROID_SDK_ROOT -u NDKROOT -u NDK_ROOT YALNIZ="" timeout 2400 Tools/UE/ci/oyun_aktar.sh && echo "$OZET" > /tmp/aktarim_ozet; rc=$?; echo "aktarım rc=$rc"
  [ "$rc" = 0 ] || exit 1
fi
mkdir -p ~/.android
[ -f ~/.android/debug.keystore ] || "$JAVA_HOME/bin/keytool" -genkeypair -keystore ~/.android/debug.keystore -storepass android -keypass android -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10950 -dname "CN=Android Debug,O=Android,C=US"
"$ANDROID_HOME/platform-tools/adb" start-server < /dev/null > /dev/null 2>&1   # sunucu önceden açık: editör ve paketleyici beklemez
rm -rf /tmp/cikti; Tools/UE/ci/hedef_paket.sh Android Shipping /tmp/cikti -cookflavor=ASTC; rc=$?; echo "paket rc=$rc"
APK=$(find /tmp/cikti -name '*.apk' 2>/dev/null | head -1); [ -n "$APK" ] || exit 1
ls -la "$APK"; "$(ls -d "$ANDROID_HOME"/build-tools/* | tail -1)/aapt" dump badging "$APK" | grep -E "package:|sdkVersion|targetSdk|native-code|application-label:|uses-gl-es|launchable" | head
unzip -l "$APK" | sort -k1 -n -r | head -12
cp "$APK" /tmp/CigKofteci-android-arm64.apk
gh release view gelisim > /dev/null 2>&1 || gh release create gelisim --prerelease --title "Geliştirme sürümü" --notes "Otomatik derlenen deneme sürümü. Ayrıntı: README ve Docs/TEST_RAPORU.md"
gh release upload gelisim /tmp/CigKofteci-android-arm64.apk --clobber && echo "APK yayında: $(git rev-parse --short HEAD) $(stat -c %s "$APK") bayt $(sha256sum "$APK" | cut -c1-16)"
gh workflow run ue5-apk-dene.yml || echo "APK denemesi başlatılamadı"
