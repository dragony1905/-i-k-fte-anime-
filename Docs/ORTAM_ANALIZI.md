# Araç ve ortam analizi

Her satır denenerek yazıldı; denenmeyenler ayrıca belirtildi. (29 Aralık 2026)

| # | Soru | Sonuç |
|---|---|---|
| 1 | Unreal Engine 5 bu ortamda çalışır mı? | Sohbet makinesinde hayır (ARM işlemci, 2 çekirdek, 8 GB, ekran kartı yok). GitHub Actions'ın ücretsiz x64 makinelerinde komut satırından evet. |
| 2 | Kurulabilir mi? | Evet. Unreal 5.9'un kaynak kodu herkese açık (`UnrealEngine/UnrealEngine`, `5.9.0-release`). Editör 12 makineye bölünerek derlendi; toplam 1.937 derleme eylemi. |
| 3 | Ekran kartı var mı? | Yok. Oyun testleri yazılımsal Vulkan (Mesa lavapipe) ile yapılıyor; görüntü doğru ama yavaş, gerçek FPS ölçülemez. |
| 4 | GitHub deposu oluşturulabilir mi? | Hayır, erişim yalnızca var olan depolara yazmaya yetiyor. Depoyu proje sahibi açtı. |
| 5 | C++ derlenir mi? | Evet: çekirdek clang ve gcc ile, oyun modülleri Unreal'ın kendi derleme aracıyla. |
| 6 | Blender çalışır mı? | Evet (Blender 5.3 Python modülü, işlemciyle çizim). |
| 7 | Gerçek 3B model üretilir mi? | Evet: 206 model, 13 karakter, 38 animasyon; FBX ve GLB. |
| 8 | Proje paketlenebilir mi? | Evet, hepsi GitHub Actions'ta: Android APK, tarayıcı paketi (WebAssembly ve WebGPU) ve Unreal'da doğrudan açılan proje ZIP'i. |
| 9 | Ne tamamen ücretsiz? | Kod, testler, modeller, dokular, sesler, herkese açık depoda sınırsız Actions süresi, Unreal (gelir 1 milyon doları aşana kadar). |
| 10 | Ne için bilgisayar ya da ücretli hizmet gerekir? | Unreal editöründe elle sahne düzenleme (ekran kartlı bilgisayar), iOS paketi (Mac ve yıllık 99 dolar Apple hesabı), gerçek cihazda FPS ölçümü. Windows `.exe` paketi için GitHub'ın ücretsiz Windows makineleri kullanılabilir; o hat henüz kurulmadı. |

## Denenip elenen yollar

- **Google Colab:** ücretsiz ekran kartı garanti değil ve oturumu yalnızca hesap sahibi başlatabilir; otomatik hatta uygun değil.
- **Motoru tek makinede derlemek:** parçaların toplam derleme süresi yaklaşık 110 dakika. 12 makineye bölününce en uzun
  parça 14 dakikaya indi; ara dosyalar önbellekte birleştiriliyor (`Tools/UE/ci/`).
- **Hazır motor paketi indirmek:** Epic'in sitesi hesapla giriş istediği için denenmedi; kaynak kod giriş istemiyor.

## Lisans notu

Unreal 5.9 kaynak kodu Epic EULA'sı altındadır (proje sahibi 26 Aralık 2026'da kabul etti). Motor dosyaları depoya ya da
herkese açık çıktılara konmaz; yalnızca Actions önbelleğinde durur. Oyunun geliri ürün başına ömür boyu 1 milyon doları
aşarsa Epic'e %5 pay ödenir.
