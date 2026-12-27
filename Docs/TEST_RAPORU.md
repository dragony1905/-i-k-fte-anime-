# Test raporu

Son güncelleme: 27 Aralık 2026. Aşağıdaki her satır gerçekten çalıştırıldı; çalıştırılmayanlar en alttaki listede.

## Özet

| Ne sınandı | Nerede | Sonuç |
|---|---|---|
| Oyun kuralları (çekirdek) | GitHub Actions: clang, gcc ve bellek/tanımsız davranış denetimi | **64 test, 262.850 denetim, 0 hata** |
| 30 günlük denge benzetimi | GitHub Actions ve sohbet makinesi | acemi, orta ve usta oyuncuda dükkân ayakta kalıyor (tablo altta) |
| Varlık bütünlüğü | GitHub Actions | 206 model, 13 karakter, 38 animasyon, 376 doku, 87 ses; eksik ya da bozuk dosya yok |
| Unreal 5.9 editörüne içe aktarma | GitHub Actions, gerçek editör | **844 varlık, 0 hata** (9 dakika) |
| Oyunun kendisi, telefon çizicisi | GitHub Actions, ekran kartsız (Mesa lavapipe) | **17 denetim geçti, 0 kaldı** |
| Android paketi | @ANDROID@ |
| Tarayıcı paketi | @WEB@ |
| Bilgisayar çizicisi (Lumen, Nanite) | @PC@ |

## Oyun içi otomatik test

`-KofteSmoke` seçeneği gerçek oyunu açar ve bir günü oyuncunun komutlarıyla baştan sona oynar: dünya kurulur, yeni oyun
başlar, dükkân açılır, müşteriler gelir, siparişler gerçek tezgâh sınıfında hazırlanıp teslim edilir, ödeme alınır, gün
kapanır, ertesi sabah başlar. Son çalıştırmada 17 müşteriye servis yapıldı, 19.860 yen satış oldu.

| Denetim | Ne kanıtlıyor |
|---|---|
| `mahalle`, `dukkan`, `eksik_varlik` | 586 + 124 eşya yerinde, oyunun istediği hiçbir varlık eksik değil |
| `oyuncu`, `yeni_oyun`, `dukkan_acildi` | karakter doğuyor, oyun başlıyor, dükkân açılıyor |
| `musteri_servisi`, `satis` | en az 6 müşteri sipariş, teslim ve ödeme döngüsünü bitiriyor |
| `tezgah_dokunma` | ekrana dokunmak doğru noktaya malzeme bırakıyor |
| `kayit_yukleme` | kaydedip yükleyince oyunun durumu birebir aynı (durum özeti eşit) |
| `gun_ozeti`, `yeni_sabah`, `kalabalik` | gün kapanıyor, sabah geliyor, sokakta insanlar var |
| `sinematik`, `fotograf_modu` | açılış sinematiği oynayıp geçilebiliyor, fotoğraf modu dosyaya görüntü yazıyor |
| `gecersiz_piksel`, `ekran_goruntuleri` | hiçbir çekimde bozuk piksel yok, 20 görüntünün 20'si yazıldı |

### Unreal içinden görüntüler

| | |
|---|---|
| ![Gündüz caddesi](Gorseller/ue_cadde_gunduz.jpg) | ![Gece caddesi](Gorseller/ue_cadde_gece.jpg) |
| ![Tezgâhın arkası](Gorseller/ue_servis.jpg) | ![Dürüm hazırlama](Gorseller/ue_tezgah.jpg) |
| ![Yağmur](Gorseller/ue_yagmur.jpg) | ![Telefon uygulaması](Gorseller/ue_telefon.jpg) |

## Performans

Ekran kartı olmayan bir makinede kare hızı ölçmek anlamsız; onun yerine karttan bağımsız sayılar ölçüldü. Opak
yüzeylerin tek malzemede birleştirilmesiyle kare başına çizim çağrısı en ağır sahnede 2.370'ten 1.275'e indi.

| Sahne (orta kalite, 1280×720) | Çizim çağrısı | Üçgen |
|---|---|---|
| Cadde, gündüz | 1.080 | 507 bin |
| Cadde, yağmurlu (en ağır) | 1.275 | 859 bin |
| Dükkânın içi | 1.065 | 343 bin |
| Tezgâh, dürüm hazırlama | 608 | 328 bin |
| Oyuncunun arkası, dokunmatik düzen | 563 | 322 bin |

**Gerçek bir telefondaki kare hızı ölçülmedi.** Oyun kurallarının yükü önemsiz: öğle
yoğunluğunda kare başına en kötü 0,006 ms (`performans` testleri, 2 çekirdekli bulut işlemcisi).

## Denge benzetimi (30 gün)

`kofte_denge` aracı, sabit becerili bir sanal işletmeciyi 30 gün oynatır.

| Beceri | 30. gün kasası | İtibar | Seviye | Müdavim | Servis | Kızgın ayrılan |
|---|---|---|---|---|---|---|
| Acemi (0,25) | 22.502 ¥ | 3,10 | 7 | 15 | 385 | 141 |
| Ortalama (0,55) | 50.862 ¥ | 3,58 | 8 | 31 | 502 | 105 |
| İyi (0,80) | 72.323 ¥ | 3,90 | 9 | 52 | 635 | 44 |
| Usta (1,00) | 99.230 ¥ | 4,16 | 10 | 58 | 756 | 14 |

İyi servis daha çok müdavim, daha yüksek itibar ve daha dolu kasa getiriyor; kötü servis dükkânı batırmıyor ama
büyütmüyor.

## Testlerin yakaladığı ve düzeltilen hatalar

| Hata | Nasıl yakalandı | Çözüm |
|---|---|---|
| Dükkân zemini yola karışıp titriyordu | oyun içi görüntü | iki zeminin çakıştığı şerit kaldırıldı |
| Görüntünün büyük bölümü siyah ve renksiz çıkıyordu | oyun içi görüntü, geçersiz piksel denetimi | yazılımsal sürücüde geçici bellek paylaşımı hatası; testte o özellik kapatıldı |
| Uzak modellerde yol çizgileri ve oluklar bozuldu | oyun içi görüntü | sade modeller malzemeler birleşmeden önce üretiliyor |
| Yeniden içe aktarmada editör çöküyordu | canlı test hattı | eski ayarlardan kalan boş modeller temizleniyor |
| Oyun yalnızca editörde derleniyordu, Android'de değil | Android derlemesi | hata düzeltildi, yerel denetime paketlenmiş oyun kipi eklendi |
| Gece sokak lambaları yeri aydınlatmıyordu | oyun içi gece görüntüsü | lamba ışığı ve gölgesi önceden hesaplanıp 3B dokudan okunuyor |

## Sınanmayanlar ve bilinen eksikler

- **Gerçek telefonda deneme yapılmadı:** kare hızı, ısınma, farklı ekran oranları ve ses gecikmesi bilinmiyor.
- **iOS sürümü yok:** Mac ve yıllık ücretli Apple geliştirici hesabı ister. Kod ve ayarlar iOS'u gözetiyor ama derlenmedi.
- **Windows `.exe` paketi yok.**
- **Blueprint sınıfları gerçek ama grafiksiz:** yedi sınıf C++'tan türüyor ve oyunda kullanılıyor; görsel betik içermiyorlar.
- Ses dosyaları dalga biçimi ölçümleriyle denetlendi; kulakla dinlenip karıştırma ayarı yapılmadı.
