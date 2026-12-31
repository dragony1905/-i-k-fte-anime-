# Durum

Güncelleyen: Claude Opus, 31 Aralık 2026, 22.10 (Türkiye). Dal `asama-5`; paketler `main` üzerinden.

| İş | Durum |
|---|---|
| Android paketi (17e994d) | derlendi (303 MB). Bulutta emülatörde 74 geçti, 4 kaldı: `park_kurulur`, `basket_atilir`, `carsi_okul_kurulur`, `futbol`. Gerçek telefonda denenmedi |
| Tarayıcı paketi | 17e994d'de içe aktarma 40 dakika sınırına takıldı, paket çıkmadı. Sınır uzatıldı, yeniden derleniyor (de16adc, 53017091107) |
| Windows paketi (17e994d) | son denetimde paketleme sürüyordu (53000640458) |
| Unreal proje paketi | yayındaki eski sürüm; çarşı ve sahilli paket henüz yok. Windows Unreal Editor'de doğrulanmadı |
| Oyun içi test (17e994d, sahil dahil) | 83 geçti, 2 kaldı: `park_kurulur` (yeri tutanın ne olduğu bilinmiyor, test artık adını yazıyor), `carsi_okul_kurulur` (testin yükseklik sınırı kumsala uymuyordu, düzeltildi) |
| 6. aşama: trafik, ışık, otomobil, bisiklet, ev, tren, şezlong, yüzme, voleybol | kod bağlı; 150 çekirdek testi ve derleme denetimi geçti. Unreal'da sonucu henüz alınmadı |
| 7. aşama: uzak dağlar, yapraklar, çakışan kaplamalar | yazıldı, yerel denetimler geçti. Unreal'da denenmedi |
| Ray tracing | Windows ayarlarına seçenek olarak eklendi, kapalı gelir. Gerçek ekran kartında denenmedi. DLSS yok: NVIDIA eklentisi depoya konamıyor |
| 8. aşama: ayarlar | dört sayfa yazıldı. Unreal'da denenmedi |
| 9. aşama: çay içme, canlı fiyat, AÇIK/KAPALI | yazıldı, 150 çekirdek testi geçti. Unreal'da denenmedi |

17e994d görüntülerinde hastane duvarı sağlam, fare pistinde fareler görünüyor, sahil, iskele ve futbol sahası yerinde.
Eczane, benzin marketi ve acil tabelalarının harfleri uzaktan dağılıyordu; sadeleştirme bu yapılarda kapatıldı, yeni görüntüyle doğrulanacak.
5. aşama bu doğrulamadan sonra kapanacak.
