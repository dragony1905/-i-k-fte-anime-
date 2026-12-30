#!/usr/bin/env bash
# Uzaktan oynama: "gelisim" APK'sını öykünücüde açar, komut dalındaki komut.txt dosyasını izler, her komuttan sonra ekran
# görüntüsünü sonuç dalına koyar. Böylece oyun, bu makineye erişimi olmayan biri tarafından adım adım oynanabilir.
# komut.txt satırları: "<sıra no> <komut>"; komutlar: tap X Y | swipe X1 Y1 X2 Y2 MS | hold X Y MS | key KOD | text YAZI |
#   wait SN | shot AD | video SN AD | restart | logcat | bitti
set -uo pipefail
APK=$1; CIK=/tmp/sonuc; mkdir -p "$CIK/kare"; P=com.dragony1905.cigkofteci
KDAL=claude/uzaktan-oyna-komut; SDAL=claude/uzaktan-oyna-sonuc
SDK=${ANDROID_HOME:-/usr/local/lib/android/sdk}; T=$(ls -d "$SDK"/cmdline-tools/*/bin | tail -1)
adb() { timeout "${SINIR:-90}" "$SDK/platform-tools/adb" "$@"; }
export ANDROID_AVD_HOME="$HOME/.android/avd"; mkdir -p "$ANDROID_AVD_HOME"
log() { echo "[$(date +%T)] $*" | tee -a "$CIK/gunluk.txt"; }
yolla() { # sonuç dalını tek kayıtla yeniden yazar
  adb exec-out screencap -p > /tmp/ekran.png 2>/dev/null && python3 -c "from PIL import Image; Image.open('/tmp/ekran.png').convert('RGB').save('$CIK/ekran.jpg', quality=85)" 2>/dev/null
  echo "son komut: ${SON:-0}  oyun açık: $([ -n "$(adb shell pidof $P 2>/dev/null)" ] && echo evet || echo HAYIR)  saat: $(date +%T)" > "$CIK/durum.txt"
  rm -rf /tmp/yolla && cp -r "$CIK" /tmp/yolla && cd /tmp/yolla && git init -q -b "$SDAL" && git add -A && git -c user.name=kofte-ci -c user.email=noreply@github.com commit -q -m "$1" \
    && git push -q -f "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" "$SDAL" 2>&1 | sed "s/${GH_TOKEN}/***/g"; cd - > /dev/null
}
pip install -q pillow --break-system-packages 2>/dev/null || pip install -q pillow
sudo apt-get update -q > /dev/null 2>&1; for k in libpulse0 libnss3 libxkbfile1 libxcb-cursor0 libxcomposite1 libxdamage1 libxi6 libxtst6 libgl1 libasound2t64 libdbus-1-3; do sudo apt-get install -y -q $k > /dev/null 2>&1; done
mkdir -p ~/.android; printf 'Vulkan = on\nGLDirectMem = on\nGLESDynamicVersion = on\n' > ~/.android/advancedFeatures.ini
IMAJ="system-images;android-34;google_apis_playstore;x86_64"
printf 'y\n%.0s' {1..60} | timeout 900 "$T/sdkmanager" "platform-tools" "emulator" "$IMAJ" > /dev/null 2>&1
echo no | "$T/avdmanager" create avd -n kofte -k "$IMAJ" -d pixel_6 --force > /dev/null 2>&1
printf 'hw.lcd.width=720\nhw.lcd.height=1280\nhw.lcd.density=280\nhw.ramSize=6144\nhw.cpu.ncore=4\ndisk.dataPartition.size=8G\nhw.keyboard=yes\n' >> "$ANDROID_AVD_HOME/kofte.avd/config.ini"
nohup "$SDK/emulator/emulator" -avd kofte -no-window -no-audio -no-boot-anim -no-snapshot -gpu "${GPU:-lavapipe}" -accel on -memory 6144 -cores 4 -camera-back none -camera-front none > "$CIK/oykunucu.log" 2>&1 &
for i in $(seq 1 120); do [ "$(SINIR=8 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && break; sleep 4; done
log "Android açıldı"; adb root > /dev/null 2>&1; sleep 3; adb wait-for-device
adb shell settings put global window_animation_scale 0; adb shell settings put system accelerometer_rotation 0; adb shell settings put secure immersive_mode_confirmations confirmed
SINIR=600 adb install -r -g --abi arm64-v8a "$APK" 2>&1 | tail -1 | tee -a "$CIK/gunluk.txt"
sleep 15; adb logcat -c; adb shell monkey -p $P -c android.intent.category.LAUNCHER 1 > /dev/null 2>&1; log "oyun başlatıldı"
SON=0; BAS=$(date +%s); YOK=0; yolla "hazır"
while [ $(( $(date +%s) - BAS )) -lt "${SURE:-6000}" ]; do
  sleep 5
  git fetch -q origin "+refs/heads/$KDAL:refs/komut" 2>/dev/null || { YOK=$((YOK+1)); [ $((YOK % 6)) = 0 ] && yolla "bekliyor"; continue; }
  git show refs/komut:komut.txt > /tmp/komut.txt 2>/dev/null || continue
  YENI=0
  while read -r -u 3 NO K A B C D E; do
    [[ "$NO" =~ ^[0-9]+$ ]] || continue; [ "$NO" -le "$SON" ] && continue
    case "$K" in
      tap) adb shell input tap "$A" "$B";;
      swipe) adb shell input swipe "$A" "$B" "$C" "$D" "${E:-300}";;
      hold) adb shell input swipe "$A" "$B" "$A" "$B" "${C:-1500}";;
      key) adb shell input keyevent "$A";;
      text) adb shell input text "$A";;
      wait) sleep "$A";;
      shot) adb exec-out screencap -p > /tmp/s.png && python3 -c "from PIL import Image; Image.open('/tmp/s.png').convert('RGB').save('$CIK/kare/${A}.jpg', quality=85)";;
      video) adb shell screenrecord --time-limit "$A" --size 960x540 --bit-rate 2000000 /sdcard/v.mp4; adb pull /sdcard/v.mp4 "$CIK/kare/${B:-video}.mp4" > /dev/null 2>&1;;
      restart) adb shell am force-stop $P; sleep 3; adb shell monkey -p $P -c android.intent.category.LAUNCHER 1 > /dev/null 2>&1;;
      logcat) adb logcat -d | grep -aE "FATAL|SIGSEGV|SIGABRT|ANR in|AndroidRuntime|libc +: Fatal" | tail -40 > "$CIK/hatalar.txt";;
      bitti) SON=$NO; log "$NO bitti"; adb logcat -d | grep -aE "FATAL|SIGSEGV|SIGABRT|ANR in|AndroidRuntime|libc +: Fatal" | tail -40 > "$CIK/hatalar.txt"; yolla "bitti"; exit 0;;
      *) log "bilinmeyen komut: $NO $K";;
    esac
    SON=$NO; YENI=1; log "$NO $K $A $B $C $D $E"
  done 3< /tmp/komut.txt
  [ $YENI = 1 ] && { sleep 2; yolla "komut $SON"; }
done
yolla "süre doldu"
