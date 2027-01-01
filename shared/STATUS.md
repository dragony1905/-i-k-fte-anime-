# Durum

Güncelleyen: Claude Opus, 1 Ocak 2027, 09.20 (Türkiye). Dal `asama-5`; paketler `main` üzerinden.

| İş | Durum |
|---|---|
| Android paketi 0.1.2 (d074cc0) | yayında (334,5 MB); sanal telefonda Vulkan ile açıldı ve oynandı: 84 geçti, 1 kaldı (`futbol`: 70 saniyede 0 gol). Kullanıcı eski sürümde Oppo A55'te siyah ekran bildirdi; neden olarak ekran kartını tanıyan eklentinin kapalı olması bulundu ve düzeltildi. **Gerçek telefonda ve OpenGL ES yolunda doğrulanmadı** |
| Tarayıcı paketi (7103e92) | derlendi ve yayınlandı (252 MiB); Linux ve Windows tarayıcısında 14/14 geçti |
| Windows paketi (b0ba0b8 içeriği, 641ea00 programı) | yayında (527 MB). Bulutta gerçek Windows'ta açılıp oynatıldı: 84 geçti, 1 kaldı (`tren`: yolculuk tamamlandı, tarife yazısına test erken baktı; test düzeltildi, denenmedi). Renk denetiminin `tren_ici` uyarısı turkuaz koltuktandı, görüntü sağlam. RTX kartlı bilgisayarda denenmedi |
| Unreal proje paketi (adf956c) | yayında (547 MB), çarşı ve sahil içinde. ZIP sağlam; sekiz yerleşimin kullandığı bütün modeller ve Mahalle haritası pakette. Windows Unreal Editor'de doğrulanmadı |
| Oyun içi test (adf956c) | **97 geçti, 0 kaldı**, 109 görüntü |
| 6. aşama: trafik, ışık, otomobil, bisiklet, ev, tren, şezlong, yüzme, voleybol | Unreal'da geçti (adf956c) |
| 7. aşama: uzak dağlar, yapraklar, çakışan kaplamalar | Unreal'da görüldü; kesik dağ ve kararan duvar düzeldi (c88bbf8) |
| Ray tracing | Windows ayarlarına seçenek olarak eklendi, kapalı gelir. Gerçek ekran kartında denenmedi. DLSS yok: NVIDIA eklentisi depoya konamıyor |
| 8. aşama: ayarlar | dört sayfa Unreal'da açıldı, görüntüleri düzgün (a2fff2a) |
| 9. aşama: çay içme, canlı fiyat, AÇIK/KAPALI | üç denetim Unreal'da geçti (c88bbf8), görüntüleri düzgün |
| 10. aşama: performans | gece caddesi 1170'ten 1150'ye, gündüz 1099'dan 990'a, dükkân içi 671'den 639'a indi (çizim çağrısı; sokaktaki kişi sayısı koşudan koşuya değişir). Gerçek telefonda kare hızı ölçülmedi |

Kavşaktaki kararan duvar ve kesik dağ görüntülerde düzeldi. 5. aşama kapandı.
