# Devir

Teknik devir belgesi: [Docs/DEVIR.md](../Docs/DEVIR.md). Güncel durum: [STATUS](STATUS.md), sıradaki işler: [PLAN](PLAN.md). Görev tanımları `tasks/` içinde.

Bulut makinesinde kurulum: depo `/home/claude/-i-k-fte-anime-` altında (ya da oraya bağ), `apt-get install dotnet-sdk-10.0`, sonra `bash Tools/Oturum/kur.sh`.

## Kaldığımız yer (1 Ocak 2027, 09.20 Türkiye)

- 5-9. aşamalar kapandı. Oyun testi adf956c'de 97/97. Dört paket de (Android, tarayıcı, Windows, Unreal projesi) yayında.
- 10. aşamadan kalan: gerçek Android telefon, ekran kartlı Windows bilgisayar ve Windows Unreal Editor denemesi. Bunlar kullanıcının cihazını ister.
- Android ve Windows paketlerinde birer test kaldı (`basket_atilir`, `tren`); ikisi de test zamanlamasıydı, düzeltmeleri paketlerle yeniden denenmedi.
- Karakterler: Tripo kullanıcı isteyene kadar kullanılmaz.
- Canlı makine durmuşsa `ue5-canli.yml` (main). Sonuçlar `kanit` dalında; proje paketi yalnız 0 hatalı koşuda yayınlanır.
- GitHub önbelleği 10 GB ile sınırlı: bağlanmış motor yedeği (`ue59-e1-birlesik-*`) silinirse Windows, Android ve tarayıcı paketi üretilemez. Canlı makine bitince yedeği yeniler; hiç yoksa `ue5-editor.yml`.

## 1 Ocak 2027: Oppo A55 siyah ekran
- Bildirim: APK kuruluyor, açılınca siyah ekran. 4G (PowerVR GE8320) mi 5G (Mali-G57) mi bilinmiyor.
- 0.1.2 (d074cc0): ekran kartını tanıyan eklenti açıldı, eski kartlara OpenGL ES ve hafif ayar verildi. Kullanıcının A55 denemesi bekleniyor.
- OpenGL ES yolu sanal telefonda doğrulanamıyor: `ue5-apk-dene.yml`, test "a55", imaj "34:google_apis", ek "-feature GuestAngle"; sonuç `kanit-apk-gl`. Çökme öykünücünün ANGLE sürücüsünde.
- Epic, GE8xxx kartlarının sürücülerini hatalı sayıyor; oyun açılsa da eşyalar bozuk çizilebilir (motor forumu, UE 5.7.4 ve GE8320 başlığı).
- `futbol` denetimi 0.1.2 APK denemesinde bir kez kaldı; nedeni araştırılmadı.
