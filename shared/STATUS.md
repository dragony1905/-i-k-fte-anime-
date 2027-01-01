# Durum

Güncelleyen: Claude Opus, 1 Ocak 2027, 03.55 (Türkiye). Dal `asama-5`; paketler `main` üzerinden.

| İş | Durum |
|---|---|
| Android paketi (7103e92) | derlendi ve yayınlandı (319 MiB); sanal telefonda açıldı ve oynandı: 84 geçti, 1 kaldı (`basket_atilir`). Gerçek telefonda denenmedi |
| Tarayıcı paketi (7103e92) | derlendi ve yayınlandı (252 MiB); Linux ve Windows tarayıcısında 14/14 geçti |
| Windows paketi (17e994d) | derlendi ve yayınlandı (492 MB). Bulutta gerçek Windows'ta açılıp oynatıldı: 75 geçti, 3 kaldı (`park_kurulur`, `basket_atilir`, `carsi_okul_kurulur`; üçü de 8a2acf9'da düzeldi). Renk denetiminin iki uyarısı loş gizli bardan geliyordu, görüntü sağlam. RTX kartlı bilgisayarda denenmedi. Yeni kodun (641ea00) programı bağlandı, içerik adımı durdu: bağlanmış motorun yedeği GitHub önbelleğinden silinmişti. Canlı makine yedeği yeniden koyacak |
| Unreal proje paketi | yayındaki eski sürüm; çarşı ve sahilli paket henüz yok. Windows Unreal Editor'de doğrulanmadı |
| Oyun içi test (17e994d, sahil dahil) | 83 geçti, 2 kaldı: `park_kurulur` (yeri tutanın ne olduğu bilinmiyor, test artık adını yazıyor), `carsi_okul_kurulur` (testin yükseklik sınırı kumsala uymuyordu, düzeltildi) |
| Oyun içi test (641ea00) | 95 geçti, 2 kaldı: `basket_atilir` (oyuncu topu potanın dibinden alınca sırtı dönük kalıyordu, test yeniden yerine dönmüyordu), `muzisyen_bahsis` (müzisyenler o koşuda kurulmamıştı, sebebi kesin değil; sonraki koşuda 7d8d27d geçti, test havayı artık açık tutuyor). İkisinin düzeltmesi yeniden denenecek |
| 6. aşama: trafik, ışık, otomobil, bisiklet, ev, tren, şezlong, yüzme, voleybol | Unreal'da geçti (4228731): 96 geçti, 1 kaldı. Kalan `komsular_bankta`: testte banka yürüyen iki komşu yolda sohbete daldı; test düzeltildi, yeniden denenecek |
| 7. aşama: uzak dağlar, yapraklar, çakışan kaplamalar | Unreal'da görüldü; kesik dağ ve kararan duvar düzeldi (c88bbf8) |
| Ray tracing | Windows ayarlarına seçenek olarak eklendi, kapalı gelir. Gerçek ekran kartında denenmedi. DLSS yok: NVIDIA eklentisi depoya konamıyor |
| 8. aşama: ayarlar | dört sayfa Unreal'da açıldı, görüntüleri düzgün (a2fff2a) |
| 9. aşama: çay içme, canlı fiyat, AÇIK/KAPALI | üç denetim Unreal'da geçti (c88bbf8), görüntüleri düzgün |
| 10. aşama: performans | gece caddesi 1170'ten 1150'ye, gündüz 1099'dan 990'a, dükkân içi 671'den 639'a indi (çizim çağrısı; sokaktaki kişi sayısı koşudan koşuya değişir). Gerçek telefonda kare hızı ölçülmedi |

17e994d görüntülerinde hastane duvarı sağlam, fare pistinde fareler görünüyor, sahil, iskele ve futbol sahası yerinde.
Eczane, benzin marketi ve acil tabelalarının harfleri uzaktan dağılıyordu; sadeleştirme bu yapılarda kapatıldı, yeni görüntüyle doğrulanacak.
Kavşaktaki binanın duvarı kararıyordu: ışık hacimleri eski yerleşimden kalmıştı, yeniden hesaplandı (c434b42), yeni görüntüyle doğrulanacak.
5. aşama bu doğrulamadan sonra kapanacak.
