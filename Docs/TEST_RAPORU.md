# Test raporu

Son güncelleme: 1 Ocak 2027. Aşağıdaki her satır gerçekten çalıştırıldı; çalıştırılmayanlar en alttaki listede.

## Güncel sonuçlar (1 Ocak 2027)

| Ne sınandı | Sürüm | Sonuç |
|---|---|---|
| Oyun kuralları (çekirdek) | c434b42 | 152 test, 0 hata |
| Oyunun kendisi, telefon çizicisi (bulut, ekran kartsız) | adf956c | **97 geçti, 0 kaldı**, 109 görüntü |
| Windows paketi, buluttaki gerçek Windows | b0ba0b8 içeriği, 641ea00 programı | **84 geçti, 1 kaldı:** `tren` (yolculuk tamamlandı; test tarife yazısına erken baktı) |
| Android paketi 0.1.2, sanal telefon (Vulkan) | d074cc0 | **84 geçti, 1 kaldı:** `futbol` (4 vuruş, 2 kurtarış, 70 saniyede 0 gol; önceki sürümlerde geçiyordu, nedeni araştırılmadı) |
| Android paketi 0.1.2, Oppo A55 profili (OpenGL ES) | d074cc0 | **doğrulanamadı:** Android 14 sanal telefonunda görüntü sürücüsü (ANGLE) gölgelendirici derlerken çöktü; Android 15 ve 16 görüntüleri yalnız ES 3.1 veriyor, oyun 3.2 ister |
| Tarayıcı paketi, Linux ve Windows tarayıcısı | 7103e92 | 14 geçti, 0 kaldı |
| Unreal proje paketi | adf956c | ZIP sağlam, yerleşimlerdeki bütün modeller pakette |

Gerçek telefon, ekran kartlı bilgisayarda bu sürümler, ray tracing ve Windows Unreal Editor'de proje paketi **denenmedi**.
Yeni ayarlar, çay içme, canlı fiyatlar ve AÇIK/KAPALI levhası Unreal'da geçti. Aşağısı 4. aşamanın raporudur.

## Özet (4. aşama)

| Ne sınandı | Nerede | Sonuç |
|---|---|---|
| Oyun kuralları (çekirdek) | GitHub Actions: clang, gcc ve bellek/tanımsız davranış denetimi | **92 test, 863.778 denetim, 0 hata** |
| 30 günlük denge benzetimi | GitHub Actions ve sohbet makinesi | acemi, orta ve usta oyuncuda dükkân ayakta kalıyor (tablo altta) |
| Varlık bütünlüğü | GitHub Actions | 236 model, 13 karakter, 41 animasyon, 387 doku, 81 ses; eksik ya da bozuk dosya yok |
| Unreal 5.9 editörüne içe aktarma | GitHub Actions, gerçek editör | **991 varlık, 0 hata** |
| Oyunun kendisi, telefon çizicisi | GitHub Actions, ekran kartsız (Mesa lavapipe) | **69 denetimin 69'u geçti**, 42 görüntüde bozuk piksel yok |
| Android paketi (yayındaki APK) | Android 14 sanal telefon, ARM çevirisiyle | açılıyor, dokunma çalışıyor; oyun kendi testinde tam bir iş gününü oynadı: **32 denetimin 32'si geçti** |
| Tarayıcı paketi | Linux ve gerçek Windows (`BASLAT.bat`), Chrome | ikisinde de açılıyor; kısa testin 9 denetimi geçti, bozuk piksel yok |
| Tarayıcıda elle oynama | Chrome; fare, klavye ve dokunma | dükkân açma, sipariş, içecek, sarma, paketleme, teslim ve ödeme döngüsü tamamlandı (+780 ¥, %79 memnuniyet); yoğurma, tedarikçiye sipariş ve fotoğraf modu denendi. Bulunan hatalar altta, hepsi düzeltildi |
| Bilgisayar çizicisi (Lumen) | GitHub Actions, ekran kartsız | 14 denetimin 14'ü geçti, 5 görüntü temiz. Nanite ve sanal gölge haritaları yazılımsal çizicide çalışmadığı için kapalıydı, onlar sınanmadı |

Bu makinelerin hiçbirinde ekran kartı yok; görüntüler işlemciyle çizildi. Görüntünün doğruluğunu gösterirler, hızını
göstermezler.

## Oyun içi otomatik test

`-KofteSmoke` seçeneği gerçek oyunu açar ve bir günü oyuncunun komutlarıyla baştan sona oynar: dünya kurulur, yeni oyun
başlar, dükkân açılır, müşteriler gelir, siparişler gerçek tezgâh sınıfında hazırlanıp teslim edilir, ödeme alınır, gün
kapanır, ertesi sabah başlar. Son koşuda 21 müşteri geldi, 21.700 ¥ satış yapıldı.

Her teknik oyunun içinde tek tek kapatılıp görüntünün ışığının ne kadar değiştiği ölçüldü:

| Kapatılan | Görüntünün ışığındaki değişim |
|---|---|
| Önceden hesaplanmış ışık | %18,1 |
| Gölge haritası | %14,3 |
| Yansımalar | %11,8 |
| HDRI | %11,6 |
| Kendinden ışıklı yüzeyler | %9,6 |
| Atmosfer saçılması | %2,2 |
| Normal haritaları | %1,0 |

Yayındaki APK aynı testi Android 14 sanal telefonda da oynadı: 17 müşteri, 19.110 ¥ satış, 32 denetimin 32'si; çekilen
fotoğraf telefonun galerisinde. Sanal telefon oyunu "Düşük" kalitede açıyor; test gölge haritasını denemek için "Orta"ya
geçti ve gölgeler geldi (görüntünün ışığı %14,9 değişti).

| Denetim | Ne kanıtlıyor |
|---|---|
| `hdri` | ortam ışığı gerçekten HDRI'den geliyor: kapatılınca görüntünün ışığı ölçülebilir biçimde değişiyor |
| `golge_haritasi` | güneş gölge düşürüyor; kalite "Düşük"e alınıp geri yükseltilince gölgeler yerine geliyor |
| `temas_golgesi` | kişilerin ve kedilerin altında temas gölgesi var |
| `mahalle`, `dukkan`, `eksik_varlik` | 586 + 128 eşya yerinde, oyunun istediği hiçbir varlık eksik değil |
| `oyuncu`, `yeni_oyun`, `dukkan_acildi` | karakter doğuyor, oyun başlıyor, dükkân açılıyor |
| `malzemeler` | oyundaki bütün malzemeler derli, hiçbiri damalı varsayılana düşmüyor |
| `icecek_tusu`, `siparis_tusu`, `teslim_tusu`, `hesap_tusu` | ekranda doğru iş öneriliyor ve gerçek bir tuş basışı onu yapıyor |
| `musteri_servisi`, `satis` | en az 6 müşteri sipariş, teslim ve ödeme döngüsünü bitiriyor |
| `tezgah_dokunma` | ekrana dokunmak doğru noktaya malzeme bırakıyor |
| `sos_basili` | parmak kıpırdamadan basılı dururken sos akmaya devam ediyor |
| `su_dugmesi` | yoğururken su düğmesi basılı tutulunca su akıyor, bırakınca yoğurmaya dönülüyor |
| `kayit_yukleme` | kaydedip yükleyince oyunun durumu birebir aynı (durum özeti eşit) |
| `gun_ozeti`, `yeni_sabah`, `kalabalik` | gün kapanıyor, sabah geliyor, sokakta insanlar var |
| `kedi_tusu`, `sohbet_tusu`, `otur_tusu`, `temizlik_tusu` | kediyi sevme, komşuyla konuşma, oturup kalkma ve temizlik gerçek tuşla çalışıyor |
| `sohbet_dostluk`, `sohbette_saat_durur`, `sohbet_biter` | selam, sohbet, soru, hediye ve rica dostluğu artırıyor; konuşurken saat duruyor, vedalaşınca ekran kapanıyor |
| `dukkanlara_girilir`, `kapali_dukkan` | altı dükkâna tuşla girilip çıkılıyor, çalışan ve ürünler yerinde; saati gelmemiş dükkâna girilemiyor |
| `satin_alma`, `dukkana_satis` | raftan alınan malzeme depoya giriyor, markete çiğ köfte satılıyor; kasa doğru değişiyor |
| `susmayan_ses` | gün boyunca başlayan döngülü seslerden hiçbiri başıboş kalmıyor |
| `harita_siniri` | 555 noktadan mahallenin dışına çıkılmaya çalışıldı, hepsi engellendi |
| `komsu_kapilari` | komşu binaların kapılarından içeri girme 85 kez denendi, hiçbiri geçmedi |
| `yeni_urunler`, `cipsli_tabak` | cipsli çiğ köfte hazırlanıyor, jelibon ve suşi dolaptan alınıyor |
| `cizim_yuku`, `bolge_parcalari` | birleştirme ve örtme elemesi çizim yükünü azaltıyor |
| `nesne_havuzu` | gün boyunca yeni kişi yaratılmıyor, havuzdakiler yeniden kullanılıyor |
| `parcaciklar`, `sokak_serpintisi`, `uretilen_ses` | buhar, yaprak, sıçrama, kırıntı; 938 yordamsal parça; canlı üretilen ortam sesi |
| `sinematik`, `fotograf_modu` | açılış sinematiği oynayıp geçilebiliyor, fotoğraf modu dosyaya görüntü yazıyor |
| `gecersiz_piksel`, `ekran_goruntuleri` | hiçbir çekimde bozuk piksel yok, 24 görüntünün 24'ü yazıldı |

### Unreal içinden görüntüler

| | |
|---|---|
| ![Gündüz caddesi](Gorseller/ue_cadde_gunduz.jpg) | ![Gece caddesi](Gorseller/ue_cadde_gece.jpg) |
| ![Tezgâhın arkası](Gorseller/ue_servis.jpg) | ![Dürüm hazırlama](Gorseller/ue_tezgah.jpg) |
| ![Yağmur](Gorseller/ue_yagmur.jpg) | ![Telefon uygulaması](Gorseller/ue_telefon.jpg) |

## Performans

Ekran kartı olmayan bir makinede kare hızı ölçmek anlamsız; onun yerine karttan bağımsız sayılar ölçüldü. Duran eşyaların
bölge bölge birleştirilmesi çizim çağrısını azalttı. İlk hâli üçgen sayısını artırmıştı (gündüz caddesinde 882 bin); sade
modellere geçiş uzaklıkları düzeltilip dükkânın içindeki eşya gölge haritasından çıkarılınca sayı eski düzeyine indi.

| Sahne (orta kalite, 1280×720) | Çizim çağrısı, önce | Şimdi | Üçgen, önce | Şimdi |
|---|---|---|---|---|
| Cadde, gündüz | 1.213 | **741** | 594 bin | 592 bin |
| Cadde, yağmurlu (en ağır) | 1.505 | **1.026** | 1.150 bin | 1.024 bin |
| Dükkânın içi | 1.252 | **570** | 379 bin | 353 bin |
| Tezgâh, dürüm hazırlama | 717 | **336** | 502 bin | 560 bin |

Sayılar sokaktan geçenlere göre her koşuda biraz değişir. Motor, örneklenerek çizilen eşyanın üçgenlerini saymaz; önceki
sürümde böyle çizilen eşya daha çoktu, yani "önce" sütunu gerçekte olduğundan düşük görünüyor. Örtme elemesi dükkânın
içinde 701 çağrıyı 585'e, gündüz caddesinde 827'yi 820'ye indiriyor.

**Gerçek bir telefondaki kare hızı ölçülmedi.** Oyun kurallarının yükü önemsiz: öğle
yoğunluğunda kare başına en kötü 0,006 ms (`performans` testleri, 2 çekirdekli bulut işlemcisi). Sanal telefonda ana
menü açıkken bellek kullanımı yaklaşık 820 MB ölçüldü.

## Denge benzetimi (30 gün)

`kofte_denge` aracı, sabit becerili bir sanal işletmeciyi 30 gün oynatır.

| Beceri | 30. gün kasası | İtibar | Seviye | Müdavim | Servis | Kızgın ayrılan |
|---|---|---|---|---|---|---|
| Acemi (0,25) | 34.191 ¥ | 3,04 | 7 | 20 | 388 | 132 |
| Ortalama (0,55) | 46.201 ¥ | 3,46 | 8 | 28 | 482 | 112 |
| İyi (0,80) | 74.976 ¥ | 3,85 | 9 | 52 | 641 | 46 |
| Usta (1,00) | 94.676 ¥ | 4,17 | 10 | 57 | 750 | 13 |

İyi servis daha çok müdavim, daha yüksek itibar ve daha dolu kasa getiriyor; kötü servis dükkânı batırmıyor ama
büyütmüyor.

İlk günün kalabalığı mahallenin rastgele kuruluşuna bağlı: 200 farklı mahallede ilk gün 7 ile 23 arasında müşteri geldi,
dörtte üçünde 16 ve üstü. İlk müşteri en geç 49 oyun dakikasında, yani yaklaşık yarım dakikada kapıda.

## Testlerin yakaladığı ve düzeltilen hatalar

| Hata | Nasıl yakalandı | Çözüm |
|---|---|---|
| Temizlikteki su, kedinin mırıltısı ve telefon zili bir kez başlayınca oyun kapanana kadar sürüyordu | test günlüğündeki motor uyarısı | su yalnızca el işteyken akıyor, öbürleri kendi uzunluğu kadar çalıp sönüyor; test başıboş döngü arıyor |
| Oyundan ana menüye dönünce dükkânın, yağmurun ve sokağın sesi arkada kalıyordu | kod incelemesi | menüde yalnızca müzik çalıyor |
| Kalite "Düşük"ten yükseltilince binalar gölgesiz kalıyordu | gölge testi | motorun sakladığı çizim komutları yeniden üretiliyor |
| Alacakaranlıkta güneş tam sönünce motor bütün çizim komutlarını baştan üretiyordu (telefonda takılma yapabilirdi) | kod incelemesi | ışık görünmeyecek kadar kısık kalıyor, sıfıra inmiyor |
| Eteğin pile çizgilerinde uzaktan ve "Düşük" kalitede kırmızı noktalar vardı | sanal telefonun görüntüsü | kıyafet dokusunda parçaların arası açıldı |
| Sinematikte ve kuş bakışında gölge yoktu | oyun içi görüntü | kamera yükselince gölge haritası 2,5 kat uzağa uzanıyor |
| Zıplarken karakterin ayak ucu yerde kayıyordu (kare başına 9,9 mm) | animasyon denetimi | klip düzeltildi, kayma 0,7 mm |
| Gölge haritası için yazılan bir ayar motorun bu sürümünde yoktu, etkisizdi | motor kaynağı | kademe ve çözünürlük kalite düzeylerine taşındı |
| Komşuyla konuşma testi, seçtiği kişi yürüyüp uzaklaşınca kalıyordu | oyun içi test | test duran bir komşu seçiyor; oyunda hata yoktu |
| APK, tanımadığı ekran kartlarında açılmadan kapanıyordu | sanal telefon | tek ekran kartı doğrudan seçiliyor; Vulkan kararı artık motorun kart listesinde (aşağıdaki satır) |
| Oppo A55'te siyah ekran | kullanıcı bildirimi, 1 Ocak 2027 | `AndroidDeviceProfileSelector` eklentisi kapalıydı: her telefon aynı genel ayarı ve zorunlu Vulkan'ı alıyordu. Eklenti açıldı, eski kartlar OpenGL ES ve hafif ayar alıyor, MediaTek'te çökme bildirilen `vkTrimCommandPool` her karede çağrılmıyor. **A55'te henüz doğrulanmadı** |
| Telefonda parmak basılı dururken şişe ekranın köşesine kaçıyor, sos akmayı kesiyordu | sanal telefonun kendi görüntüsü | arayüzün ürettiği sahte imleç olayı artık sayılmıyor |
| Çentikli ve uzun ekranlarda yanda siyah şerit kalıyordu | sanal telefon | oyun ekranın tamamını kullanıyor, düğmeler güvenli alanda |
| Dükkânın içindeki metal ve çini mat görünüyordu | oyun içi görüntü | odayı ve lambaları pürüzlülüğe göre yansıtan malzeme (PBR) |
| Yeni oyun dükkâna sırtı dönük başlıyordu | elle oynama | karakter ve kamera kapıya bakıyor |
| Bilgisayarda ve tarayıcıda dolaptan içecek seçilemiyordu: fare kamerada kilitliydi, içecekli siparişler tamamlanamıyordu | elle oynama | dolap açılınca fare serbest kalıyor, 1–4 tuşları da seçiyor |
| Kasada bekleyen müşteri varken karakterin gövdesi yana dönükse "Siparişi al" çıkmıyordu; ikinci öneri klavyeyle seçilemiyordu | elle oynama | kameranın baktığı yön de sayılıyor, bekleyen müşteri ilk sırada, ikinci öneri `R` tuşunda |
| Hazırlanan ürün önce yanlış müşteriye öneriliyordu | elle oynama | siparişine en çok uyan müşteri önce geliyor |
| Porsiyon tabağı ters duruyor, köfteler kenardan taşıyor, hedef miktar yazmıyordu | elle oynama | tabak düz, köfteler yan yana, gramlar ve "6 parça" hedefi ekranda |
| Yoğururken "Su (basılı tut)" düğmesine basılı tutunca su akmıyordu; yalnızca hamurun üstünde basılı tutmak çalışıyordu | elle oynama | düğmenin kendisi de döküyor |
| Sos şişesinin ağzı, sosun döküldüğü noktadan yaklaşık 20 cm uzaktaydı | elle oynama | ağzı imlecin tam üstünde, şişe sağ elde, damlalar ağzından düşüyor |
| Çöp kovası kasanın arkasındaki yolu daraltıyor, kameranın görmediği yerde oyuncuyu durduruyordu | elle oynama | kova köşeye alındı |
| Yeni oyun kapının yanında başlıyor, düz yürüyen oyuncu cama çarpıyordu | elle oynama | kapının tam karşısında başlıyor |
| Unreal editöründe tepsiye ilk ürün konunca oyun çöküyordu (modülün dışarı açmadığı bir işlev) | gerçek tuşla yapılan test | işlev dışarı açıldı; aynı türden eksik her commit'te aranıyor |
| Yeni eklenen dokunun aktarımı atlanmış, bütün yüzeyler damalı çıkmıştı | oyun içi görüntü | yeni dosya her zaman aktarılıyor, eksik doku aktarımı durduruyor, test derlenmeyen malzemeyi yakalıyor |
| Çekilen fotoğraf oyuncunun ulaşamayacağı bir klasörde kalıyordu | sanal telefon denemesi hazırlanırken | telefonda galeriye, tarayıcıda indirilenlere gidiyor |
| Bilgisayar çizicisinde gece sokağı gündüz gibi aydınlık, kapalı dükkânın içi kapkaraydı | ekran kartsız Lumen denemesi | sokak lambaları kısıldı, dükkâna dolgu ışığı eklendi |
| Kameranın dibindeki yağmur çizgileri sopa gibi kalın görünüyordu | oyun içi görüntü | yakındakiler silikleşiyor |
| Denge testi gcc'de kalıyordu | GitHub Actions | sanal işletmeci her derleyicide aynı sonucu veriyor, ölçüm 12 mahallenin ortalaması |
| Vitrin camları ve su birikintileri yalnızca gökyüzünü yansıtıyordu | oyun içi görüntü | karşı kaldırım önceden çizilmiş şeritten, kutu izdüşümüyle yansıyor (PBR) |
| İlk gün dükkânı açan oyuncu saatlerce müşteri beklemek zorunda kalabiliyordu | elle oynama | ilk gün yakındaki bir komşu merak edip uğruyor; yoldayken hedefi değişen sakin artık çıktığı yere geri dönmüyor |
| Kameranın içinden geçen yaya ekranı kapatıyordu | elle oynama | o an çizilmiyor |
| Kapıdaki perde kamerayı kapatıyordu | elle oynama | araya girince perde çekiliyor |
| Tezgâhın arkasında kamera karakterin ensesine giriyordu | elle oynama | sıkışınca karakter gizleniyor |
| Lavaş, tahtayla iç içe çizgili görünüyordu | elle oynama | lavaş tahtanın biraz üstünde duruyor |
| Eklenen turşu ve sos yeşilliğin altında kalıyordu; sararken yeşillik dışarı taşıyordu | elle oynama | parçalar gerçek boyda, sonradan eklenen üstte, ruloya giren gizli |
| Sarılan dürüm hiç görünmeden tepsiye gidiyordu | elle oynama | önce tahtada beliriyor, sonra tepsiye kayıyor |
| Telefon sayfaları ilk karede üst üste ve mor görünüyordu | elle oynama | yeni sayfa aynı karede ölçülüyor |
| Küçük ekranda artı ve eksi simgeleri kayboluyordu | elle oynama | simgeler küçültülmüş katmanlarıyla yükleniyor |
| Gece görüntüsü tarayıcıda fazla aydınlıktı | tarayıcı testi | test, gökyüzü ışığının oturmasını bekliyor |
| Dükkân zemini yola karışıp titriyordu | oyun içi görüntü | iki zeminin çakıştığı şerit kaldırıldı |
| Görüntünün büyük bölümü siyah ve renksiz çıkıyordu | oyun içi görüntü, geçersiz piksel denetimi | yazılımsal sürücüde geçici bellek paylaşımı hatası; testte o özellik kapatıldı |
| Uzak modellerde yol çizgileri ve oluklar bozuldu | oyun içi görüntü | sade modeller malzemeler birleşmeden önce üretiliyor |
| Yeniden içe aktarmada editör çöküyordu | canlı test hattı | eski ayarlardan kalan boş modeller temizleniyor |
| Oyun yalnızca editörde derleniyordu, Android'de değil | Android derlemesi | hata düzeltildi, yerel denetime paketlenmiş oyun kipi eklendi |
| Gece sokak lambaları yeri aydınlatmıyordu | oyun içi gece görüntüsü | lamba ışığı ve gölgesi önceden hesaplanıp 3B dokudan okunuyor |

Oyundan kaynaklanmayan bir bulgu: Android öykünücüsünün SwiftShader çizicisi motorun renk tablosunu bozuk hesaplıyor ve
sahneyi mor gösteriyor. Aynı APK, aynı sanal telefonda lavapipe çizicisiyle doğru renkte açılıyor.

Bir başkası: sanal telefonda bazı tabelalar bulanık görünüyor. En olası neden, öykünücünün telefonların doğrudan okuduğu
sıkıştırılmış dokuları (ASTC) açması: dokular dokuz kat yer kaplayınca motor onları küçültüyor. Aynı "Düşük" kalite
öykünücü dışında çizildiğinde tabelalar okunuyor; gerçek telefonda denenmedi.

Son turda bulunup düzeltilenler: üçüncü ve dördüncü müşteri yükseltmeden önce görünmez bar taburelerine oturuyordu; malzemesi
biten satır çalışan aşçıyı kilitliyordu; mola ekranında kapatılan oyun kaydedilmiyordu; yüklenen kayıttaki yarım tabak boş
görünüyordu; kalite yükseltilince kişi havuzu büyümüyordu. İlk ikisi için çekirdek testi eklendi.

## Sınanmayanlar ve bilinen eksikler

- **Gerçek telefonda deneme yapılmadı:** kare hızı, ısınma, farklı ekran oranları ve ses gecikmesi bilinmiyor.
- **Tarayıcı sürümü gerçek ekran kartlı bilgisayarda denenmedi:** akıcılığı bilinmiyor.
- **iOS sürümü yok:** Mac ve yıllık ücretli Apple geliştirici hesabı ister. Kod ve ayarlar iOS'u gözetiyor ama derlenmedi.
- **Windows `.exe` tek bir gerçek bilgisayarda denendi** (RTX 5070, proje sahibi: renkler doğru, takılma yok); kare hızı
  ölçülmedi, daha zayıf kartlar bilinmiyor. Lumen'li kip (`Yuksek goruntu.bat`) Windows'ta denenmedi. Dosya imzasız olduğu için
  Windows ilk açılışta uyarır.
- **Blueprint sınıfları gerçek ama grafiksiz:** yedi sınıf C++'tan türüyor ve oyunda kullanılıyor; görsel betik içermiyorlar.
- **APK deneme anahtarıyla imzalı:** mağazaya konacak sürüm kalıcı bir anahtar ister.
- Tarayıcı paketinde motorun kendi bütünlük denetiminin bir maddesi geçmiyor: kapak görseli (`splash.jpg`) çevrimdışı
  dosya listesinde yok. Oyunu etkilemiyor.
- Ses dosyaları dalga biçimi ölçümleriyle denetlendi; kulakla dinlenip karıştırma ayarı yapılmadı.
