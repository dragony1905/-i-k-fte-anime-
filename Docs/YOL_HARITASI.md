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
| 4 | Saç ve kıyafet | saçta kemik salınımı var, kıyafet sabit | yapılacak |
| 5 | Sprint | yürüme ve koşma var, sprint yok | yapılacak |
| 6 | Ayak kayması | konuşurken yürüyünce bacaklar duruyor | yapılacak |
| 7 | Kıyafet çakışması | denetim aracı var, kol ve omuz yeniden bakılacak | yapılacak |
| 8 | Oturma ve kalkma | sandalye ve bank var; çıkış noktası ve bank hizası eksik | yapılacak |
| 9 | Kedi sevme | hareket genel, el kediye değmiyor | yapılacak |
| 10 | Çarpışma | harita sınırı ve komşu kapıları kapalı | kısmen; masa, sandalye ve kamera bakılacak |
| **3** | **Yeni hazırlama tezgâhı** | malzeme alttaki düğmelerden seçiliyor | yapılacak: kaba dokun, 1/2/3 dokunuş az/orta/çok |
| **4** | **İnsanlar ve dükkânlar** | | |
| 11 | Yoğunluk ve doğma | kişiler kapı ve harita ucundan çıkıyor | denetlenecek |
| 12 | İletişim | tek "Konuş" seçeneği | yapılacak |
| 13 | Başka dükkânlar | dışarıdan görünüyor, girilmiyor | yapılacak |
| **5** | **Şehir** | park, küçük tapınak, istasyon, market, kafe var | yapılacak: bölge altyapısı, meydan ve cami, parklar, okul, hastane, sahalar, gizli bar ve rulet, fare yarışı, müzisyenler |
| **6** | **Ulaşım** | trafikte duran araçlar, geçen tren | yapılacak: trafik, otomobil, bisiklet, ev, tren yolculuğu, sahil |
| **7** | **Görüntü** | bulut, HDRI, saçılma var | yapılacak: uzak dağlar, yaprakların kaybolması, üst üste binen kaplamalar |
| **8** | **Ayarlar** | tema, kalite, ses, hassasiyet, arayüz boyutu | kısmen: panel ekrana sığmayınca kaydırılıyor (tamam); FPS sınırı, V-Sync, tuş atama ve öbürleri yapılacak |
| **9** | **Çay ve tabelalar** | çay stoğu ve müşteriye ikram var | yapılacak: oyuncunun içmesi, canlı fiyat tabelası, AÇIK/KAPALI tabelası |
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

## Kurallar

- Her aşama kendi başına oynanabilir ve sınanmış bir sürümle biter; sonra sıradaki başlar.
- Rulet ve fare yarışı yalnızca oyun içi parayla oynanır; gerçek para alınmaz, para satılmaz.
- Android hedefi: orta kalitede sahne başına en fazla yaklaşık 1.000 çizim çağrısı ve 1 milyon üçgen. Gerçek telefonda kare hızı
  buradan ölçülemiyor; proje sahibinin denemesi gerekir.
