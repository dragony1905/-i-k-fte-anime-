#!/usr/bin/env bash
# Üretilen APK'yı gerçek bir Android sistemine (öykünücü, KVM) kurar, açar ve oyunun kendi kendini oynayan testini çalıştırır.
# Kullanım: apk_dene.sh <dosya.apk> <çıktı klasörü> [sistem görüntüsü ...]
# Not: APK arm64 derlenir; öykünücü ARM kodunu çevirerek çalıştırır (yalnızca bazı Android görüntülerinde var, sırayla denenir).
# Yayındaki APK değiştirilmeden kurulur. Oyunun kendi testi KofteSmoke.txt dosyasıyla başlatılır (içinde "kisa", "gun", "yarim" yazabilir; boşsa tam test).
# Hız gerçek telefonu temsil etmez. Ortam: IST=işlemci türü (arm64-v8a, x86_64), TEST=kisa|tam
set -uo pipefail
APK=$1; CIK=$2; shift 2; IST=${IST:-arm64-v8a}; IMAJLAR=("$@")
[ $# -gt 0 ] || for i in ${IMAJ:-34:google_apis_playstore 33:google_apis_playstore 36:google_apis_playstore}; do IMAJLAR+=("system-images;android-${i%%:*};${i#*:};x86_64"); done
 P=com.dragony1905.cigkofteci; mkdir -p "$CIK"
SDK=${ANDROID_HOME:-/usr/local/lib/android/sdk}; T=$(ls -d "$SDK"/cmdline-tools/*/bin | tail -1)
adb() { timeout "${SINIR:-60}" "$SDK/platform-tools/adb" "$@"; }                # hiçbir adb çağrısı sonsuza kadar beklemesin
export ANDROID_AVD_HOME="$HOME/.android/avd"; mkdir -p "$ANDROID_AVD_HOME"  # avdmanager ile öykünücü aynı yere baksın
not() { echo "[$(date +%T)] $*"; }
ilet() { [ -n "${GH_TOKEN:-}" ] && timeout 120 Tools/UE/ci/kanit_yolla.sh "${KANIT:-kanit-apk}" "$CIK" "sürüyor: $1" > /dev/null 2>&1; } # ara sonuç dalda görünsün
not "öykünücü kuruluyor"
# Öykünücünün istediği sistem kitaplıkları her makinede yok (ör. libpulse)
sudo apt-get update -q > /dev/null 2>&1; for k in libpulse0 libnss3 libxkbfile1 libxcb-cursor0 libxcomposite1 libxdamage1 libxi6 libxtst6 libgl1 libasound2t64 libdbus-1-3; do sudo apt-get install -y -q $k > /dev/null 2>&1 || echo "kurulamadı: $k"; done
for f in "$SDK"/emulator/emulator "$SDK"/emulator/qemu/linux-x86_64/qemu-system-x86_64 "$SDK"/emulator/qemu/linux-x86_64/qemu-system-x86_64-headless; do LD_LIBRARY_PATH="$SDK/emulator/lib64:$SDK/emulator/lib64/qt/lib" ldd "$f" 2>/dev/null | grep "not found" | sed "s|^|$(basename "$f"): |"; done
mkdir -p ~/.android; printf 'Vulkan = on\nGLDirectMem = on\nGLESDynamicVersion = on\n' > ~/.android/advancedFeatures.ini
printf 'y\n%.0s' {1..60} | timeout 600 "$T/sdkmanager" "platform-tools" "emulator" > /dev/null 2>&1; ls -la /dev/kvm; "$SDK/emulator/emulator" -version | head -1
# Android 15 (35) denenmez: öykünücünün ARM çevirisi Google'ın kare zamanlama kitaplığında (Swappy) çöküyor; gerçek telefonda çeviri yok. 31'in sürücüsü eski.
# Anahtar öykünücüden önce hazır olmazsa Android bağlantıyı "unauthorized" diye geri çevirir
[ -f ~/.android/adbkey ] || "$SDK/platform-tools/adb" keygen ~/.android/adbkey; export ADB_VENDOR_KEYS="$HOME/.android/adbkey"; adb start-server > /dev/null 2>&1
baslat() {
  nohup "$SDK/emulator/emulator" -avd kofte -no-window -no-audio -no-boot-anim -no-snapshot -gpu "$1" -accel on -memory 6144 -cores 4 -camera-back none -camera-front none ${EK:-} > "$CIK/oykunucu.log" 2>&1 &
  E=$!; for i in $(seq 1 110); do
    kill -0 $E 2>/dev/null || { not "öykünücü kapandı ($1)"; tail -15 "$CIK/oykunucu.log"; return 1; }
    [ "$(SINIR=8 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && { not "Android açıldı ($1, $((i*4)) sn civarı)"; return 0; }; sleep 4
  done; not "Android açılmadı ($1)"; tail -25 "$CIK/oykunucu.log"; kill $E 2>/dev/null; sleep 5; kill -9 $E 2>/dev/null; return 1
}
ac() { adb shell monkey -p $P -c android.intent.category.LAUNCHER 1 2>&1 | tail -1; }
calisiyor() { [ -n "$(adb shell pidof $P 2>/dev/null)" ]; }
cek() { adb exec-out screencap -p > "$CIK/$1.png"; }
ozet() { grep -aE "FATAL|SIGILL|SIGSEGV|SIGABRT|DEBUG   :| UE +:|libc +: Fatal|AndroidRuntime: (FATAL|Process|java|Caused|	at)|ActivityManager: (Process|Start proc|Displayed).*$P" "$1" | cut -c1-260 | head -${2:-60}; }
# Ekranda bir Android iletisi varsa yazısı (oyunun kendi arayüzü burada görünmez)
metin() { adb shell uiautomator dump /sdcard/w.xml > /dev/null 2>&1; adb shell cat /sdcard/w.xml 2>/dev/null | grep -oE 'text="[^"]+"' | sort -u | head -12; }
# Yazılımsal çizici ilk gölgelendiricileri derlerken Android "yanıt vermiyor" diyebilir: "Bekle"ye basılır
bekle_de() { local K; adb shell uiautomator dump /sdcard/w.xml > /dev/null 2>&1; K=$(adb shell cat /sdcard/w.xml 2>/dev/null | grep -oE 'text="Wait"[^>]*bounds="\[[0-9]+,[0-9]+\]\[[0-9]+,[0-9]+\]"' | grep -oE '[0-9]+' | tail -4 | tr '\n' ' ')
  [ -n "$K" ] && { set -- $K; adb shell input tap $(( ($1 + $3) / 2 )) $(( ($2 + $4) / 2 )); not "yanıt vermiyor iletisi: bekle"; }; }
kapat() { adb emu kill > /dev/null 2>&1; sleep 8; kill -9 $E 2>/dev/null; sleep 2; }
# 1) düz açılış: ARM kodunu çalıştırabilen ilk Android'i bul, ana menü gelene kadar bekle
UYGUN=0
for IMAJ in "${IMAJLAR[@]}"; do  # (dışarıdan gelen IMAJ listesi yukarıda okundu)
  not "deneniyor: $IMAJ"; printf 'y\n%.0s' {1..60} | timeout 900 "$T/sdkmanager" "$IMAJ" > /tmp/sdk.txt 2>&1 || { not "indirilemedi"; tail -c 300 /tmp/sdk.txt; continue; }
  AD=$(echo "$IMAJ" | cut -d';' -f2,3 | tr ';' '_'); echo no | timeout 120 "$T/avdmanager" create avd -n kofte -k "$IMAJ" -d pixel_6 --force > /dev/null 2>&1
  printf 'hw.lcd.width=720\nhw.lcd.height=1280\nhw.lcd.density=280\nhw.ramSize=6144\nhw.cpu.ncore=4\ndisk.dataPartition.size=8G\nhw.keyboard=yes\n' >> "$ANDROID_AVD_HOME/kofte.avd/config.ini"
  # lavapipe: SwiftShader motorun renk tablosunu bozuk hesaplıyor (sahne mor çıkar), lavapipe ile renkler doğru
  baslat "${GPU:-lavapipe}" || baslat swiftshader_indirect || { ilet "Android açılmadı: $AD"; continue; }
  ABI=$(adb shell getprop ro.product.cpu.abilist | tr -d '\r'); not "$AD işlemci türleri: $ABI"
  case "$ABI" in *$IST*) ;; *) kapat; continue;; esac
  adb root > /dev/null 2>&1; sleep 3; adb wait-for-device
  for k in ro.build.version.release ro.hardware.vulkan ro.opengles.version ro.dalvik.vm.native.bridge; do echo "  $k = $(adb shell getprop $k | tr -d '\r')"; done
  adb shell settings put global window_animation_scale 0; adb shell settings put system accelerometer_rotation 0
  adb shell settings put secure immersive_mode_confirmations confirmed; adb shell pm list features 2>/dev/null | grep -iE "vulkan|opengles" | tr -d '\r' | sed 's/^/  /'
  adb shell cmd gpu vkjson 2>/dev/null | tr -d '\r' | grep -E '"(apiVersion|deviceName|driverVersion)"' | sort -u | head -4
  SINIR=600 adb install -r -g --abi "$IST" "$APK" 2>&1 | tail -2; adb shell pm path $P | grep -q package || { not "kurulamadı"; kapat; continue; }
  # TEST içinde "gl": OpenGL ES ile, "a55": Oppo A55 4G'nin profiliyle (PowerVR GE8xxx: OpenGL ES ve hafif ayar) açılır; ikisi de EK="-feature GuestAngle" ister. Shipping'de motor komut dosyasını yalnız iç klasörden okur, oraya
  # yazmak kök yetkisi ister: "google_apis" görüntüsü gerekir ("playstore" olan kök vermez). "Parsing commandline" satırında -opengl görünmeli
  case " ${TEST:-} " in *" gl "*|*" a55 "*) O=-opengl; case " $TEST " in *" a55 "*) O="-DP=Android_PowerVR_GE8xxx";; esac; D=/data/data/$P/files; G=$D/UnrealGame/CigKofteciSimulator; echo '-project="../../../CigKofteciSimulator/CigKofteciSimulator.uproject" '"$O" > /tmp/UECommandLine.txt
    adb push /tmp/UECommandLine.txt /data/local/tmp/UECommandLine.txt 2>&1 | tail -1; K=$(adb shell stat -c %u /data/data/$P | tr -d '\r')
    adb shell "id -u; mkdir -p $G && cp /data/local/tmp/UECommandLine.txt $G/ && chown -R $K:$K $D && restorecon -R $D; cat $G/UECommandLine.txt"; adb shell dumpsys SurfaceFlinger | grep -iE "GLES:|OpenGL ES|ANGLE" | head -4 | cut -c1-200;; esac
  sleep 20; M=""; adb logcat -c; ac > /dev/null; not "açıldı"; ilet "$AD: açıldı"
  for i in $(seq 1 ${ACILIS:-14}); do sleep 15; bekle_de; cek "${AD}_$(printf %02d $i)"; [ $i = 3 ] && { M=$(metin); echo "$M"; echo "$M" | grep -qE "Unable to run|No Vulkan driver" && { not "bu sanal aygıtın grafik desteği yetmiyor"; break; }; }; calisiyor || { not "süreç kapandı ($((i*15)) sn)"; break; }; [ $((i % 6)) = 0 ] && { adb logcat -d > "$CIK/logcat_$AD.txt"; ilet "$AD: açılış $((i*15)) sn"; }; done
  adb logcat -d > "$CIK/logcat_$AD.txt"; ozet "$CIK/logcat_$AD.txt" 45
  adb logcat -b crash -d > "$CIK/cokme.txt"; [ -s "$CIK/cokme.txt" ] && { echo "--- çökme günlüğü"; grep -vE "    (r|x|lr|pc|sp)[0-9 ]" "$CIK/cokme.txt" | cut -c1-230 | tail -150; }
  calisiyor && ! echo "${M:-}" | grep -qE "Unable to run|No Vulkan driver" && { UYGUN=1; break; }
  ilet "$AD: oyun kapandı"; kapat
done
[ $UYGUN = 1 ] || { not "Oyunu açık tutan Android görüntüsü yok"; exit 1; }
adb shell dumpsys meminfo $P 2>/dev/null | grep -E "TOTAL PSS|TOTAL:|Native Heap|Graphics" | head -4
# 2) dokunma: ana menüde "Yeni oyun"
adb shell input tap ${DUGME:-300 467}; sleep 45; bekle_de; sleep 45; cek dokunus_1; adb shell input tap 1190 40; sleep 30; bekle_de; sleep 30; cek dokunus_2; ilet "dokunma denendi"
# 3) oyunun kendi testi: tam bir iş günü. Çizimi işlemci yaptığı için kare saniyeler sürüyor, 3B sahne yarı çözünürlükte
# Oyunun Saved klasörü dışarıya kapalı; test dosyası ve sonuçlar uygulamanın paylaşılan klasöründe (AKofteSmoke::Folder)
adb shell am force-stop $P; S=/sdcard/Android/data/$P/files
echo "${TEST:-gun yarim havuz}" > /tmp/KofteSmoke.txt; adb shell mkdir -p $S; adb push /tmp/KofteSmoke.txt $S/KofteSmoke.txt 2>&1 | tail -1; adb shell "chmod 666 $S/KofteSmoke.txt; ls -la $S"  # dosyayı kabuk yazar, oyun okur
adb logcat -c; ac > /dev/null; BAS=$(date +%s); n=0
Y=$S/KofteSmoke
while [ $(( $(date +%s) - BAS )) -lt "${SURE:-4300}" ]; do
  sleep 20; calisiyor || { not "test süreci kapandı"; break; }; n=$((n+1)); [ $((n % 3)) = 0 ] && bekle_de
  [ $((n % 9)) = 0 ] && { cek "oyun_$(printf %03d $n)"; SINIR=120 adb pull "$Y" "$CIK/" > /dev/null 2>&1; ilet "test $((n*20)) sn"; [ -f "$CIK/KofteSmoke/sonuc.json" ] && break; }
done
not "test $(( $(date +%s) - BAS )) sn sürdü"; adb logcat -d > "$CIK/logcat_test.txt"; ozet "$CIK/logcat_test.txt" 40
adb shell "find /sdcard/Android/data/$P -name 'KofteSmoke*' -o -name '*.sav' 2>/dev/null" | head; SINIR=300 adb pull "$Y" "$CIK/" 2>&1 | tail -1; cat "$CIK/KofteSmoke/sonuc.json" 2>/dev/null
not "galeri:"; adb shell "ls -la '/sdcard/Pictures/Cig Kofteci'" 2>&1 | tail -4   # test fotoğraf da çeker; oyuncu onu galeride bulmalı
adb shell dumpsys meminfo $P 2>/dev/null | head -20; adb emu kill > /dev/null 2>&1; ls -la "$CIK"
grep -q '"kalan":0,' "$CIK/KofteSmoke/sonuc.json" 2>/dev/null   # tek denetim bile kalırsa çalıştırma kırmızı olur
