# Durum

Güncelleyen: Claude Opus, 31 Aralık 2026, 01.10 (Türkiye, 1 Ocak). Dal `asama-5`; paketler `main` üzerinden.

| İş | Durum |
|---|---|
| Android paketi (17e994d) | derlendi (303 MB). Bulutta emülatörde 74 geçti, 4 kaldı: `park_kurulur`, `basket_atilir`, `carsi_okul_kurulur`, `futbol`. Gerçek telefonda denenmedi |
| Tarayıcı paketi (de16adc) | derlendi ve yayınlandı (250 MB); kısa oyun testi Linux ve Windows tarayıcısında geçti (53030922892), ekran kartlı bilgisayarda denenmedi |
| Windows paketi (17e994d) | derlendi ve yayınlandı (492 MB). Bulutta gerçek Windows'ta açılıp oynatıldı: 75 geçti, 3 kaldı (`park_kurulur`, `basket_atilir`, `carsi_okul_kurulur`; üçü de 8a2acf9'da düzeldi). Renk denetiminin iki uyarısı loş gizli bardan geliyordu, görüntü sağlam. RTX kartlı bilgisayarda denenmedi |
| Unreal proje paketi | yayındaki eski sürüm; çarşı ve sahilli paket henüz yok. Windows Unreal Editor'de doğrulanmadı |
| Oyun içi test (17e994d, sahil dahil) | 83 geçti, 2 kaldı: `park_kurulur` (yeri tutanın ne olduğu bilinmiyor, test artık adını yazıyor), `carsi_okul_kurulur` (testin yükseklik sınırı kumsala uymuyordu, düzeltildi) |
| 6. aşama: trafik, ışık, otomobil, bisiklet, ev, tren, şezlong, yüzme, voleybol | Unreal'da denendi (c88bbf8): 93 geçti, 4 kaldı (`bisiklet`, `basket_atilir`, `sahil_yuzme`, `voleybol`). Bu koşunun makinesi daha yavaştı (saniyede 2-3 kare); basketbol, yüzme ve voleybol önceki koşuda geçmişti. Yüzme hızı ve dört test düzeltildi (4228731), yeniden deneniyor |
| 7. aşama: uzak dağlar, yapraklar, çakışan kaplamalar | Unreal'da görüldü; kesik dağ ve kararan duvar düzeldi (c88bbf8) |
| Ray tracing | Windows ayarlarına seçenek olarak eklendi, kapalı gelir. Gerçek ekran kartında denenmedi. DLSS yok: NVIDIA eklentisi depoya konamıyor |
| 8. aşama: ayarlar | dört sayfa Unreal'da açıldı, görüntüleri düzgün (a2fff2a) |
| 9. aşama: çay içme, canlı fiyat, AÇIK/KAPALI | üç denetim Unreal'da geçti (c88bbf8), görüntüleri düzgün |
| 10. aşama: performans | gece caddesi 1170'ten 1150'ye, gündüz 1099'dan 990'a, dükkân içi 671'den 639'a indi (çizim çağrısı; sokaktaki kişi sayısı koşudan koşuya değişir). Gerçek telefonda kare hızı ölçülmedi |

17e994d görüntülerinde hastane duvarı sağlam, fare pistinde fareler görünüyor, sahil, iskele ve futbol sahası yerinde.
Eczane, benzin marketi ve acil tabelalarının harfleri uzaktan dağılıyordu; sadeleştirme bu yapılarda kapatıldı, yeni görüntüyle doğrulanacak.
Kavşaktaki binanın duvarı kararıyordu: ışık hacimleri eski yerleşimden kalmıştı, yeniden hesaplandı (c434b42), yeni görüntüyle doğrulanacak.
5. aşama bu doğrulamadan sonra kapanacak.
