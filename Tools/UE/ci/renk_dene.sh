#!/usr/bin/env bash
# Sanal telefonda görüntü ayarı karşılaştırması: aynı APK, her seferinde başka bir ayarla (Saved/Config/Android/Engine.ini) açılır ve ana menünün görüntüsü alınır.
# Kullanım: renk_dene.sh <dosya.apk> <çıktı klasörü>   Ortam: AYARLAR="ad|r.X=1;r.Y=2 ad2|..." (boşlukla ayrılır), GPU
set -uo pipefail
APK=$1; CIK=$2; P=com.dragony1905.cigkofteci; mkdir -p "$CIK"; SDK=${ANDROID_HOME:-/usr/local/lib/android/sdk}; T=$(ls -d "$SDK"/cmdline-tools/*/bin | tail -1)
adb() { timeout "${SINIR:-60}" "$SDK/platform-tools/adb" "$@"; }
export ANDROID_AVD_HOME="$HOME/.android/avd"; mkdir -p "$ANDROID_AVD_HOME"; not() { echo "[$(date +%T)] $*"; }
ilet() { timeout 120 Tools/UE/ci/kanit_yolla.sh "${DAL:-kanit-renk}" "$CIK" "sürüyor: $1" > /dev/null 2>&1; }
VARSAYILAN="temel| fxaa_yok|r.Mobile.AntiAliasing=0 renk_float|r.Mobile.SceneColorFormat=1 lut16|r.LUT.Size=16 lut_grafik_kuyrugu|r.LUT.AsyncCompute=0 isilti_yok|r.BloomQuality=0;r.DefaultFeature.Bloom=0 lut_pq|r.LUT.Shaper=1 renk_ayari_yok|r.Color.Grading=0 yarim_cozunurluk|r.MobileContentScaleFactor=0.5 isleyici_tek|r.Vulkan.RHIThread=0;r.RHIThread.Enable=0"
sudo apt-get update -q > /dev/null 2>&1; for k in libpulse0 libnss3 libxkbfile1 libxcb-cursor0 libxcomposite1 libxdamage1 libxi6 libxtst6 libgl1 libasound2t64 libdbus-1-3; do sudo apt-get install -y -q $k > /dev/null 2>&1; done
mkdir -p ~/.android; printf 'Vulkan = on\nGLDirectMem = on\nGLESDynamicVersion = on\n' > ~/.android/advancedFeatures.ini
IMAJ="system-images;android-34;google_apis_playstore;x86_64"
printf 'y\n%.0s' {1..60} | timeout 1200 "$T/sdkmanager" "platform-tools" "emulator" "$IMAJ" > /dev/null 2>&1; "$SDK/emulator/emulator" -version | head -1; find "$SDK/emulator" -name "*swiftshader*" -o -name "*lvp*" -o -name "*lavapipe*" | head
echo no | timeout 120 "$T/avdmanager" create avd -n kofte -k "$IMAJ" -d pixel_6 --force > /dev/null 2>&1
printf 'hw.lcd.width=720\nhw.lcd.height=1280\nhw.lcd.density=280\nhw.ramSize=6144\nhw.cpu.ncore=4\ndisk.dataPartition.size=8G\n' >> "$ANDROID_AVD_HOME/kofte.avd/config.ini"
nohup "$SDK/emulator/emulator" -avd kofte -no-window -no-audio -no-boot-anim -no-snapshot -gpu "${GPU:-swiftshader_indirect}" -accel on -memory 6144 -cores 4 -camera-back none -camera-front none ${EK:-} > "$CIK/oykunucu.log" 2>&1 &
for i in $(seq 1 110); do [ "$(SINIR=8 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && break; sleep 4; done; not "Android açıldı"
adb root > /dev/null 2>&1; sleep 3; adb wait-for-device; adb shell settings put system accelerometer_rotation 0; adb shell settings put secure immersive_mode_confirmations confirmed
adb shell cmd gpu vkjson 2>/dev/null | tr -d '\r' > "$CIK/vkjson.txt"; grep -E '"(apiVersion|deviceName|driverVersion|driverName|driverInfo)"' "$CIK/vkjson.txt" | sort -u | head -8
SINIR=600 adb install -r -g --abi arm64-v8a "$APK" 2>&1 | tail -1; ilet "kuruldu"
D=/sdcard/Android/data/$P/files/UnrealGame/CigKofteciSimulator/CigKofteciSimulator/Saved/Config/Android; n=0
for V in ${AYARLAR:-$VARSAYILAN}; do
  AD=${V%%|*}; DEGER=${V#*|}; n=$((n+1)); adb shell am force-stop $P
  { echo "[SystemSettings]"; echo "$DEGER" | tr ';' '\n'; } > /tmp/Engine.ini; adb shell mkdir -p $D; adb push /tmp/Engine.ini $D/Engine.ini > /dev/null 2>&1; adb shell "chmod 777 $D; chmod 666 $D/Engine.ini"
  adb logcat -c; adb shell monkey -p $P -c android.intent.category.LAUNCHER 1 > /dev/null 2>&1; sleep "${BEKLE:-85}"
  F="$CIK/$(printf %02d $n)_$AD"; adb exec-out screencap -p > "$F.png"; [ -n "$(adb shell pidof $P 2>/dev/null)" ] || not "$AD: süreç kapandı"
  [ $n = 1 ] && adb pull $D/Engine.ini "$CIK/Engine_sonra.ini" > /dev/null 2>&1
  python3 - "$F.png" "$AD" "$DEGER" <<'PY'
import sys
try:
    from PIL import Image
    im = Image.open(sys.argv[1]).convert("RGB"); w, h = im.size; q = im.crop((int(w * .55), 0, w, h)).resize((64, 72)); px = list(q.getdata())
    o = [sum(p[i] for p in px) / len(px) for i in range(3)]; d = sum(max(p) - min(p) for p in px) / len(px)
    print(f"  {sys.argv[2]:22s} {sys.argv[3]:60s} ortalama RGB {o[0]:.0f} {o[1]:.0f} {o[2]:.0f}  doygunluk {d:.0f}  {'YANLIŞ' if d > 60 else 'doğal' if sum(o) > 60 else 'boş'}")
except Exception as e: print("  okunamadı", sys.argv[2], e)
PY
  ilet "$AD"
done
adb logcat -d > "$CIK/logcat.txt"; adb emu kill > /dev/null 2>&1; true
