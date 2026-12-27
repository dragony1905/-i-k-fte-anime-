#!/usr/bin/env bash
# Üretilen APK'yı gerçek bir Android sistemine (öykünücü, KVM) kurar, açar ve oyunun kendi kendini oynayan testini çalıştırır.
# Kullanım: apk_dene.sh <dosya.apk> <çıktı klasörü> [sistem görüntüsü]
# Not: APK arm64 derlenir; x86_64 görüntü ARM kodunu çevirerek çalıştırır. Hız gerçek telefonu temsil etmez.
set -uo pipefail
APK=$1; CIK=$2; IMAJ=${3:-"system-images;android-33;google_apis;x86_64"}; P=com.dragony1905.cigkofteci; mkdir -p "$CIK"
SDK=${ANDROID_HOME:-/usr/local/lib/android/sdk}; T=$(ls -d "$SDK"/cmdline-tools/*/bin | tail -1); ADB="$SDK/platform-tools/adb"
echo "::group::Öykünücü"
yes | "$T/sdkmanager" "platform-tools" "emulator" "$IMAJ" 2>&1 | grep -vE "^\[|^$" | tail -4
echo no | "$T/avdmanager" create avd -n kofte -k "$IMAJ" -d pixel_6 --force > /dev/null
A="${ANDROID_AVD_HOME:-$HOME/.android/avd}/kofte.avd"; [ -d "$A" ] || A=$(find "$HOME" -maxdepth 5 -name kofte.avd | head -1)
printf 'hw.lcd.width=720\nhw.lcd.height=1280\nhw.lcd.density=280\nhw.ramSize=6144\nhw.cpu.ncore=4\ndisk.dataPartition.size=8G\nhw.keyboard=yes\n' >> "$A/config.ini"
mkdir -p ~/.android; printf 'Vulkan = on\nGLDirectMem = on\nGLESDynamicVersion = on\n' > ~/.android/advancedFeatures.ini
ls -la /dev/kvm; "$SDK/emulator/emulator" -version | head -1
nohup "$SDK/emulator/emulator" -avd kofte -no-window -no-audio -no-boot-anim -no-snapshot -gpu "${GPU:-swiftshader_indirect}" -accel on -memory 6144 -cores 4 -camera-back none -camera-front none > "$CIK/oykunucu.log" 2>&1 &
"$ADB" wait-for-device
for i in $(seq 1 90); do [ "$("$ADB" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && break; sleep 4; done
"$ADB" root; sleep 3; "$ADB" wait-for-device
for k in ro.product.cpu.abilist ro.build.version.release ro.hardware.vulkan ro.opengles.version ro.dalvik.vm.native.bridge; do echo "$k = $("$ADB" shell getprop $k | tr -d '\r')"; done
"$ADB" shell dumpsys SurfaceFlinger | grep -iE "GLES|Vulkan" | head -3
"$ADB" shell settings put global window_animation_scale 0; "$ADB" shell settings put system accelerometer_rotation 0
echo "::endgroup::"
echo "::group::Kurulum"; ls -la "$APK"; "$ADB" install -r -g "$APK" 2>&1 | tail -3; "$ADB" shell pm path $P
Y=/sdcard/Android/data/$P/files/UnrealGame/CigKofteciSimulator/CigKofteciSimulator/Saved
echo "::endgroup::"
# 1) düz açılış: ana menü gelene kadar bekle   2) kendi testi: Saved/KofteSmoke.txt varken açılış
"$ADB" logcat -c; "$ADB" shell am start -W -n $P/com.epicgames.unreal.GameActivity 2>&1 | tail -4
for i in $(seq 1 14); do sleep 15; "$ADB" exec-out screencap -p > "$CIK/acilis_$(printf %02d $i).png"; [ -n "$("$ADB" shell pidof $P)" ] || { echo "süreç kapandı ($((i*15)) sn)"; break; }; done
"$ADB" logcat -d > "$CIK/logcat_acilis.txt"; grep -aE "FATAL|SIGILL|SIGSEGV|SIGABRT|DEBUG   :|UE      :|libc    :" "$CIK/logcat_acilis.txt" | cut -c1-220 | head -40
if [ -n "$("$ADB" shell pidof $P)" ]; then
  "$ADB" shell am force-stop $P; "$ADB" shell "mkdir -p $Y && echo 1 > $Y/KofteSmoke.txt && ls -la $Y"; "$ADB" logcat -c
  "$ADB" shell am start -W -n $P/com.epicgames.unreal.GameActivity 2>&1 | tail -4; BAS=$(date +%s)
  while [ $(( $(date +%s) - BAS )) -lt "${SURE:-2400}" ]; do sleep 20; [ -n "$("$ADB" shell pidof $P)" ] || break; done
  echo "test süreci $(( $(date +%s) - BAS )) sn sürdü"; "$ADB" exec-out screencap -p > "$CIK/son.png"
  "$ADB" logcat -d > "$CIK/logcat_test.txt"; "$ADB" pull "$Y/KofteSmoke" "$CIK/KofteSmoke" 2>&1 | tail -1; cat "$CIK/KofteSmoke/sonuc.json" 2>/dev/null
fi
"$ADB" shell dumpsys meminfo $P 2>/dev/null | head -20; "$ADB" emu kill > /dev/null 2>&1; ls -la "$CIK"
[ -f "$CIK/KofteSmoke/sonuc.json" ]
