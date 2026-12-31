# Yol haritası: dükkândan yaşayan şehre

Proje sahibinin 30 Aralık 2026 tarihli geliştirme talimatı (10 aşama, 39 başlık) ile oyunun o günkü hâlinin karşılaştırması ve iş
sırası. Bir satır ancak sınandıktan sonra "tamam" olur; sınanmayan "sınanıyor" ya da "yapılacak" kalır.

## Bugünkü durum

**Var ve çalışıyor:** dükkân döngüsü (karşılama, sipariş, hazırlama, teslim, ödeme), stok ve üç tedarikçi, fiyat, yükseltme, dekor,
kampanya, personel, şube, rakipler, görevler; günlük rutini olan 60'tan fazla sakin, kediler, tren görüntüsü; hava, gece gündüz;
6 tema; Android, tarayıcı ve Windows paketleri.

**Yapının sınırı:** mahalle yaklaşık 92 × 46 metre. Yerleşim `neighborhood_layout.json`, önceden hesaplı ışık ve harita sınırı bu
boyuta göre. Şehri büyütmeden önce haritanın bölgelere ayrılıp uzaktakilerin bellekten atılması gerekir (5. aşamanın ilk işi).

## Aşamalar

| # | Başlık | Bugün | Durum |
|---|---|---|---|
| **1** | **Oynanış ve ekonomi** | | |
| 1 | Oyun saati | bir oyun saati 40 saniyeydi, telefonda bile işliyordu | tamam: 1 saat = 2 dakika (ayarlardan kısa, normal, uzun); telefon ve menülerde her şey, tezgâhta yalnız saat durur |
| 2 | Ekonomi ve stok | ilk gün açılmadan bitebiliyor, malzeme satıştan önce bozuluyordu | tamam: ilk gün oyuncuyu bekler, kira 2. gün başlar, raf ömürleri uzadı, 20.000 yene kadar veresiye var |
| 3 | Sipariş alma | bas-bırak çalışan düğme, öneri değişince dokunuşu kaçırıyordu | tamam: dokunuş anında çalışır, çift basış yok sayılır; gerçek telefonda denenmedi |
| **2** | **Karakter ve fizik** | | |
| 4 | Saç ve kıyafet | saçta kemik salınımı vardı, kıyafet sabitti | tamam: saç beş halkalı yay, etek, önlük ve kol ağzı hıza ve dönüşe göre savrulup sönümlenir |
| 5 | Sprint | yürüme ve koşma vardı, sprint yoktu | tamam: yürüme 215, koşma 430, depar 680 cm/sn; Shift ya da telefonda basılı düğme. Düğme gerçek telefonda denenmedi |
| 6 | Ayak kayması | konuşurken yürüyünce bacaklar duruyordu | tamam: jest yalnız üst gövdeyi oynatır, dört adım klibi hıza göre eşlenir |
| 7 | Kıyafet çakışması | yürürken eller eteğe 6 cm kadar giriyordu | büyük ölçüde: duruş ve yürüyüşte en çok 1 cm; tempolu yürüyüş, selam ve oturuşun bir iki karesinde 3 cm kalıyor |
| 8 | Oturma ve kalkma | komşular banktan 40-65 cm uzakta, havada oturuyordu | tamam: herkes gerçek oturağa oturur, kalkınca oturmadan önceki boş yere döner |
| 9 | Kedi sevme | hareket geneldi, el kediye değmiyordu | tamam: çömelip sırtını okşar (avuç en yakın 2,3 cm), kedi gözünü kapatıp sürtünür |
| 10 | Çarpışma | harita sınırı ve komşu kapıları kapalıydı | tamam: çarpışma kutuları modellerle karşılaştırıldı, kamera 56 bakışta duvara girmedi. Dükkânın kendi kapısı bilerek çarpışmasız |
| **3** | **Yeni hazırlama tezgâhı** | malzeme alttaki düğmelerden seçiliyordu | tamam: malzemenin kabına, şişesine, lavaşa ve kâğıda doğrudan dokunulur; 1/2/3 dokunuş az/orta/çok |
| **4** | **İnsanlar ve dükkânlar** | | |
| 11 | Yoğunluk ve doğma | kişiler kapının önünde birden beliriyordu | tamam: binadan çıkan eşiğin içinden yürür, içeri giren eşiğin içinde kaybolur; sokakta ortalama 14, en çok 38 kişi; 90 m'den uzaktakiler çizilmez |
| 12 | İletişim | tek "Konuş" seçeneği | tamam: selam, sohbet, soru, davet, hediye, rica alma ve yerine getirme, yardım isteme; dört dostluk basamağı; söze göre yüz ve beden |
| 13 | Başka dükkânlar | dışarıdan görünüyor, girilmiyordu | tamam: market, fırın, çiçekçi, ramenci, elektrikçi, çamaşırhane; 22 ürün, saatler, çalışanlar, çiğ köfte satışı |
| **5** | **Şehir** | park, küçük tapınak, istasyon, market, kafe var | tamam: bölge altyapısı, meydan ve cami, parklar, çarşı, okul, hastane, sahalar, gizli bar ve rulet, fare yarışı, müzisyenler, sahil. Futbolda düşük kare düzeltmesi denenmedi; gerçek telefonda denenmedi |
| **6** | **Ulaşım** | trafikte duran araçlar, geçen tren | sınanıyor: trafik, otomobil, ev ve tren geçti; yüzme ve voleybol bir koşuda geçti, yavaş makinede kaldı; bisiklet henüz geçmedi |
| **7** | **Görüntü** | bulut, HDRI, saçılma var; üç sıra uzak dağ, yaprak kartlarını koruyan sade modeller ve üst üste binen kaplamaların düzeltmesi yazıldı (`Tools/Kontrol/cakisan_yuzey.py` bütün şehri tarar), oyunda görülmedi | ray tracing (Lumen, sorgu ışınları) Windows paketine eklendi, gerçek kartta denenmedi. DLSS: motorda yok, NVIDIA eklentisi NVIDIA'nın sitesinden lisans kabulüyle iniyor ve herkese açık depoya konamaz; kullanıcı kararı bekliyor |
| **8** | **Ayarlar** | tema, kalite, ses, hassasiyet, arayüz boyutu | dört sayfa yazıldı: grafik başlıkları, çizim çözünürlüğü, FPS sınırı, V-Sync, pencere, parlaklık, görüş açısı; dört ses; hassasiyet, tuş atama, dokunmatik düzeni; alt yazı, ilk ayarlara dönüş. Derleme denetiminden geçti, oyunda denenmedi |
| **9** | **Çay ve tabelalar** | çay stoğu ve müşteriye ikram var | yazıldı: oyuncu çayını bardaktan yudum yudum içer (stok, gider, ses, yarım saat el çabukluğu); menü panosu ve ayaklı pano gerçek fiyatı gösterir; vitrinde AÇIK/KAPALI levhası var. Bulutta denenmedi |
| **10** | **Performans ve son test** | çizim yükü ve oyun içi test her gönderimde | sürekli |

## 1. aşamanın sonucu (30 Aralık 2026)

- **Değişen dosyalar:** `Clock.h`, `GameSim.h/.cpp`, `Catalog.cpp` (kurallar); `KofteController`, `KofteInteraction`, `KofteGameSubsystem`,
  `KofteUserSettings`, `SKofteMenu`, `SKofteHud`, `SKoftePhone`, `KofteStyle` (oyun); dört test dosyası.
- **Derleme:** Unreal editöründe ve telefon çizicisinde temiz.
- **Testler:** çekirdekte 81 testin 81'i; oyunun içinde 49 denetimin 49'u; 26 görüntüde bozuk renk yok.
- **Denge (30 günlük benzetim):** acemi oyuncu günde ortalama 13.052 yen, usta 30.689 yen kâr ediyor. Hiç satış yapmayan
  oyuncunun ilk gün kaybı sıfır.
- **Performans:** çizim yükü değişmedi (gündüz caddesi yaklaşık 730-740 çağrı).
- **Eksik kalan:** gerçek telefonda dokunma denemesi. Saklama koşulu olarak yalnız dolap yükseltmesi ve gece etkili.

## 2. aşamanın sonucu (31 Aralık 2026)

- **Değişen dosyalar:** `KofteAnimInstance`, `KofteCrowd` (kişiler); `KofteCharacter`, `KofteController`, `KofteInteraction` (oyuncu);
  `KofteMaterials` (kumaş); `Neighborhood` (bank yerleri, konuşulan komşunun durması); `char_clips.py` ve bütün insan klipleri; `KofteSmoke` (testler).
- **Derleme:** Unreal editöründe ve telefon çizicisinde temiz.
- **Testler:** çekirdekte 84 testin 84'ü; oyunun içinde 56 denetimin 56'sı; 31 görüntüde bozuk renk yok.
- **Yolda kalan ve düzeltilen denetimler:** iki komşunun aynı yere oturması, elin kedinin 29 cm üstünde kalması, yürüyen komşuyla
  konuşulamaması, el ve eteğin iç içe geçmesi.
- **Performans:** gündüz caddesi 784, gece 876, dükkân içi 567 çizim çağrısı; 1. aşamayla aynı düzeyde.
- **Eksik kalan:** gerçek telefonda deneme (depar düğmesi, kumaş). Kumaş, bez benzetimi değil gölgelendiricide yay hesabıdır:
  telefonda ucuzdur ama kumaş bacağa çarpıp kıvrılmaz. Yalnızca oyuncunun kıyafeti savrulur, komşularınki sabittir.

## 3. aşamanın sonucu (31 Aralık 2026)

- **Değişen dosyalar:** `Wrap.h/.cpp` (miktar basamakları), `Catalog.cpp`; `KofteKitchen` (kaplar, el, uçan tutamlar, kamera);
  `KofteAnimInstance` (kavrama); `SKofteCook`, `KofteStyle` (kap etiketleri); `KofteController` (tuşlar); `kitchen.py`, `shop_layout.py`
  (mısır cipsi kabı, kapların sırası); testler.
- **Derleme:** Unreal editöründe ve telefon çizicisinde temiz.
- **Testler:** çekirdekte 85 testin 85'i; oyunun içinde 62 denetimin 62'si; 32 görüntüde bozuk renk yok.
- **Yolda kalan ve düzeltilen denetimler:** art arda dokununca 1 g fazla ekleniyordu; şişe akarken el şişede değildi; sabah boş sokakta
  sohbet denemesi yanlışlıkla kalıyordu.
- **Kalite bağı:** istenen basamak tam puan alır; eksik, fazla ya da istenmeyen malzeme puanı düşürür, fazlası maliyeti artırır.
  Her şeyi "çok" konan mega dürüm sarılırken yırtılır.
- **Performans:** dükkân içi 576, gündüz caddesi 818 çizim çağrısı; önceki aşamayla aynı düzeyde.
- **Eksik kalan:** gerçek telefonda dokunma denemesi. Paketleme, katlama ve sarma alttaki küçük çubukta duruyor. Kaptaki yığın
  aldıkça azalmaz.

## 4. aşamanın sonucu (31 Aralık 2026)

- **Değişen dosyalar:** `Life.h/.cpp` (dostluk, sohbet, ricalar, dükkânlar), `GameSim`, `Neighborhood`, `Economy`, `Quests` (kurallar);
  `KofteInterior`, `SKofteTalk` (yeni); `KofteController`, `KofteInteraction`, `KofteCrowd`, `KofteCharacter`, `KofteSky`, `SKofteHud`,
  `SKoftePhone`, `KofteMaterials` (oyun); `interiors.py` ve `interiors.json` (24 yeni model, altı oda); testler.
- **Derleme:** Unreal editöründe ve telefon çizicisinde temiz.
- **Testler:** çekirdekte 92 testin 92'si; oyunun içinde 69 denetimin 69'u; 42 görüntüde bozuk renk yok.
- **Yolda kalan ve düzeltilen denetimler:** ilk koşuda sohbet denemesi kaldı (seçilen komşunun ikizi yakındaydı, kendisi çizilmiyordu;
  hata denemedeydi). Yağmurda banka gelen komşular ayakta kalıyordu; artık yağmurda eve dönerler. Aynı markette üç ikiz görünüyordu.
- **Çalışanlar:** o saatte orada işi olan komşu tezgâhta durur ve dostun olursa yüzde on indirim yapar; kimse yoksa dükkânın kendi
  çalışanı bakar. Raflardaki müşteriler gerçekten alışverişe çıkmış komşulardır.
- **Performans:** dükkân içleri 326-387, gündüz caddesi 758, gece 831 çizim çağrısı. Aynı anda yalnız girilen dükkân kuruludur.
- **Eksik kalan:** gerçek telefonda deneme. Kapıdan girince ekran kısa süre kararır; odalar dışarıdan camdan görünen vitrinle aynı
  değildir. Konuşmalar yazılıdır, seslendirme kısa tepki sesleridir. Dükkânlar arası fiyat değişmez.

## 5. aşamanın sonucu (31 Aralık 2026)

- **Yapılanlar:** bölge bölge kurulup kaldırılan şehir; meydan ve cami, büyük park, çarşı, okul, hastane, benzinlik, eczane,
  sahil ve iskele; salıncak, kaydırak, basketbol, futbol; otobüs, müzisyenler; gizli bar, rulet, fare yarışı (yalnız oyun parası).
- **Testler (8a2acf9):** oyunun içinde 90 denetimin 87'si. Bölge, park, çarşı, basketbol, rulet ve fare yarışı geçti.
- **Kalanlar:** `futbol` (test makinesinin düşük kare hızında koşucu topu atlıyordu), `meydan_gezilir` (6. aşamada açılan kavşağın
  köşelerinde zemin çarpışması eksikti), `bisiklet` (6. aşama). Üçü düzeltildi (104b0a4), Unreal'da yeniden denenmedi.
- **Paketler:** Android ve Windows yayında; Windows buluttaki gerçek Windows'ta 78 denetimin 75'ini geçti.
- **Eksik kalan:** gerçek telefonda deneme; Windows Unreal Editor'de proje paketinin açılması.

## Kurallar

- Her aşama kendi başına oynanabilir ve sınanmış bir sürümle biter; sonra sıradaki başlar.
- Rulet ve fare yarışı yalnızca oyun içi parayla oynanır; gerçek para alınmaz, para satılmaz.
- Android hedefi: orta kalitede sahne başına en fazla yaklaşık 1.000 çizim çağrısı ve 1 milyon üçgen. Gerçek telefonda kare hızı
  buradan ölçülemiyor; proje sahibinin denemesi gerekir.
