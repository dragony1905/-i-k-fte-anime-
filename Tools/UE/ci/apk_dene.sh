#!/usr/bin/env bash
# Üretilen APK'yı gerçek bir Android sistemine (öykünücü, KVM) kurar, açar ve oyunun kendi kendini oynayan testini çalıştırır.
# Kullanım: apk_dene.sh <dosya.apk> <çıktı klasörü> [sistem görüntüsü ...]
# Not: APK arm64 derlenir; öykünücü ARM kodunu çevirerek çalıştırır (yalnızca bazı Android görüntülerinde var, sırayla denenir).
# Hız gerçek telefonu temsil etmez.
set -uo pipefail
APK=$1; CIK=$2; shift 2; IMAJLAR=("$@"); [ $# -gt 0 ] || IMAJLAR=("system-images;android-30;google_apis;x86_64" "system-images;android-31;google_apis;x86_64" "system-images;android-33;google_apis_playstore;x86_64"); P=com.dragony1905.cigkofteci; mkdir -p "$CIK"
SDK=${ANDROID_HOME:-/usr/local/lib/android/sdk}; T=$(ls -d "$SDK"/cmdline-tools/*/bin | tail -1)
adb() { timeout "${SINIR:-60}" "$SDK/platform-tools/adb" "$@"; }                # hiçbir adb çağrısı sonsuza kadar beklemesin
export ANDROID_AVD_HOME="$HOME/.android/avd"; mkdir -p "$ANDROID_AVD_HOME"  # avdmanager ile öykünücü aynı yere baksın
not() { echo "[$(date +%T)] $*"; }
ilet() { [ -n "${GH_TOKEN:-}" ] && timeout 120 Tools/UE/ci/kanit_yolla.sh kanit-apk "$CIK" "sürüyor: $1" > /dev/null 2>&1; } # ara sonuç dalda görünsün
not "öykünücü kuruluyor"
# Öykünücünün istediği sistem kitaplıkları her makinede yok (ör. libpulse)
sudo apt-get update -q > /dev/null 2>&1; for k in libpulse0 libnss3 libxkbfile1 libxcb-cursor0 libxcomposite1 libxdamage1 libxi6 libxtst6 libgl1 libasound2t64 libdbus-1-3; do sudo apt-get install -y -q $k > /dev/null 2>&1 || echo "kurulamadı: $k"; done
for f in "$SDK"/emulator/emulator "$SDK"/emulator/qemu/linux-x86_64/qemu-system-x86_64 "$SDK"/emulator/qemu/linux-x86_64/qemu-system-x86_64-headless; do LD_LIBRARY_PATH="$SDK/emulator/lib64:$SDK/emulator/lib64/qt/lib" ldd "$f" 2>/dev/null | grep "not found" | sed "s|^|$(basename "$f"): |"; done
mkdir -p ~/.android; printf 'Vulkan = on\nGLDirectMem = on\nGLESDynamicVersion = on\n' > ~/.android/advancedFeatures.ini
printf 'y\n%.0s' {1..60} | timeout 600 "$T/sdkmanager" "platform-tools" "emulator" > /dev/null 2>&1; ls -la /dev/kvm; "$SDK/emulator/emulator" -version | head -1
baslat() {
  nohup "$SDK/emulator/emulator" -avd kofte -no-window -no-audio -no-boot-anim -no-snapshot -gpu "$1" -accel on -memory 6144 -cores 4 -camera-back none -camera-front none > "$CIK/oykunucu.log" 2>&1 &
  E=$!; for i in $(seq 1 110); do
    kill -0 $E 2>/dev/null || { not "öykünücü kapandı ($1)"; tail -15 "$CIK/oykunucu.log"; return 1; }
    [ "$(SINIR=8 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && { not "Android açıldı ($1, $((i*4)) sn civarı)"; return 0; }; sleep 4
  done; not "Android açılmadı ($1)"; tail -25 "$CIK/oykunucu.log"; kill $E 2>/dev/null; sleep 5; kill -9 $E 2>/dev/null; return 1
}
UYGUN=0
for IMAJ in "${IMAJLAR[@]}"; do
  not "deneniyor: $IMAJ"; printf 'y\n%.0s' {1..60} | timeout 900 "$T/sdkmanager" "$IMAJ" > /tmp/sdk.txt 2>&1 || { not "indirilemedi"; tail -c 300 /tmp/sdk.txt; continue; }
  echo no | timeout 120 "$T/avdmanager" create avd -n kofte -k "$IMAJ" -d pixel_6 --force > /dev/null 2>&1
  printf 'hw.lcd.width=720\nhw.lcd.height=1280\nhw.lcd.density=280\nhw.ramSize=6144\nhw.cpu.ncore=4\ndisk.dataPartition.size=8G\nhw.keyboard=yes\n' >> "$ANDROID_AVD_HOME/kofte.avd/config.ini"
  baslat "${GPU:-swiftshader_indirect}" || baslat swiftshader || { ilet "Android açılmadı: $IMAJ"; continue; }
  ABI=$(adb shell getprop ro.product.cpu.abilist | tr -d '\r'); not "işlemci türleri: $ABI"
  case "$ABI" in *arm64-v8a*) UYGUN=1; break;; esac
  adb emu kill > /dev/null 2>&1; sleep 8; kill -9 $E 2>/dev/null; ilet "ARM çevirisi yok: $IMAJ"
done
[ $UYGUN = 1 ] || { not "ARM kodu çalıştırabilen Android görüntüsü bulunamadı"; exit 1; }
adb root; sleep 3; adb wait-for-device
for k in ro.product.cpu.abilist ro.build.version.release ro.hardware.vulkan ro.opengles.version ro.dalvik.vm.native.bridge; do echo "$k = $(adb shell getprop $k | tr -d '\r')"; done
adb shell dumpsys SurfaceFlinger | grep -iE "GLES|Vulkan" | head -3
adb shell settings put global window_animation_scale 0; adb shell settings put system accelerometer_rotation 0
not "kurulum"; ls -la "$APK"; SINIR=600 adb install -r -g --abi arm64-v8a "$APK" 2>&1 | tail -3; adb shell pm path $P | grep -q package || { not "kurulamadı"; ilet "kurulamadı"; exit 1; }; ilet "kuruldu"
ac() { adb shell monkey -p $P -c android.intent.category.LAUNCHER 1 2>&1 | tail -1; }
calisiyor() { [ -n "$(adb shell pidof $P 2>/dev/null)" ]; }
cek() { adb exec-out screencap -p > "$CIK/$1.png"; }
ozet() { grep -aE "FATAL|SIGILL|SIGSEGV|SIGABRT|DEBUG   :| UE +:|libc +: Fatal|AndroidRuntime: (FATAL|Process|java|Caused|	at)|ActivityManager: (Process|Start proc|Displayed).*$P" "$1" | cut -c1-260 | head -${2:-60}; }
# 1) düz açılış: ana menü gelene kadar bekle
adb logcat -c; ac; not "açıldı"
for i in $(seq 1 20); do sleep 15; cek "acilis_$(printf %02d $i)"; calisiyor || { not "süreç kapandı ($((i*15)) sn)"; break; }; [ $((i % 5)) = 0 ] && { adb logcat -d > "$CIK/logcat_acilis.txt"; ilet "açılış $((i*15)) sn"; }; done
adb logcat -d > "$CIK/logcat_acilis.txt"; ozet "$CIK/logcat_acilis.txt"; ilet "açılış bitti"
adb shell "find /sdcard/Android/data/$P /data/data/$P -maxdepth 7 -type d 2>/dev/null" | head -40
# 2) kendi testi: Saved/KofteSmoke.txt varken açılış
if calisiyor; then
  Y=$(adb shell "find /sdcard/Android/data/$P /data/data/$P -type d -name Saved 2>/dev/null" | tr -d '\r' | head -1); [ -n "$Y" ] || Y=/sdcard/Android/data/$P/files/UnrealGame/CigKofteciSimulator/CigKofteciSimulator/Saved
  U=$(adb shell "stat -c %u:%g $(dirname "$Y")" | tr -d '\r'); not "kayıt klasörü: $Y ($U)"
  adb shell am force-stop $P; adb shell "mkdir -p $Y && echo 1 > $Y/KofteSmoke.txt && chown -R $U $Y; ls -la $Y"; adb logcat -c; ac; BAS=$(date +%s); n=0
  while [ $(( $(date +%s) - BAS )) -lt "${SURE:-2700}" ]; do
    sleep 20; calisiyor || break; n=$((n+1))
    [ $((n % 9)) = 0 ] && { cek "oyun_$(printf %03d $n)"; SINIR=120 adb pull "$Y/KofteSmoke" "$CIK/" > /dev/null 2>&1; ilet "test $((n*20)) sn"; [ -f "$CIK/KofteSmoke/sonuc.json" ] && break; }
  done
  not "test süreci $(( $(date +%s) - BAS )) sn sürdü"
  adb logcat -d > "$CIK/logcat_test.txt"; ozet "$CIK/logcat_test.txt" 40; SINIR=300 adb pull "$Y/KofteSmoke" "$CIK/" 2>&1 | tail -1; cat "$CIK/KofteSmoke/sonuc.json" 2>/dev/null
fi
adb shell dumpsys meminfo $P 2>/dev/null | head -20; adb emu kill > /dev/null 2>&1; ls -la "$CIK"
[ -f "$CIK/KofteSmoke/sonuc.json" ]
