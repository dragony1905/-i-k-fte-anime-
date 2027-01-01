<div align="center">

# Çiğ Köfteci Simulator

**Japonya'nın küçük bir mahallesinde, bir Türk çiğ köfteci dükkânı.**

<img src="Docs/Gorseller/ue_ana_menu.jpg" alt="Çiğ Köfteci Simulator ana menüsü" width="100%">

<sub>Ana menü, Unreal Engine içinden.</sub>

<br>

[![Android APK indir](https://img.shields.io/badge/Android_APK-indir-c8202b?style=for-the-badge&logo=android&logoColor=white)](https://github.com/dragony1905/-i-k-fte-anime-/releases/download/gelisim/CigKofteci-android-arm64.apk)
[![Windows indir](https://img.shields.io/badge/Windows-indir-2b5fa8?style=for-the-badge&logoColor=white)](https://github.com/dragony1905/-i-k-fte-anime-/releases/download/gelisim/CigKofteci-Windows.zip)
[![Tarayıcı sürümü](https://img.shields.io/badge/Bilgisayar-tarayıcı_sürümü-1f3a5f?style=for-the-badge&logo=googlechrome&logoColor=white)](https://github.com/dragony1905/-i-k-fte-anime-/releases/download/gelisim/CigKofteci-web.zip)
[![Tüm sürümler](https://img.shields.io/badge/Sürümler-gör-1f1f24?style=for-the-badge&logo=github&logoColor=white)](https://github.com/dragony1905/-i-k-fte-anime-/releases/tag/gelisim)

[![Testler](https://github.com/dragony1905/-i-k-fte-anime-/actions/workflows/testler.yml/badge.svg)](https://github.com/dragony1905/-i-k-fte-anime-/actions/workflows/testler.yml)
![Unreal Engine 5.9](https://img.shields.io/badge/Unreal_Engine-5.9-1f1f24)
![C++20](https://img.shields.io/badge/C%2B%2B-20-c8202b)

</div>

Hoshinodai adında hayalî bir mahallede dükkân açıyorsun. Lavaşı seriyor, çiğ köfteyi elinle yayıyor, marulu
serpiyor, limonu sıkıp dürümü sarıyorsun. Ne kadar koyduğun ve nasıl sardığın gerçekten hesaplanıyor; müşterinin yüzü
de, kasan da buna göre değişiyor.

> [!NOTE]
> **İndirme:** APK otomatik derlenen bir geliştirme sürümü (yaklaşık 335 MB; Android 9 ve üstü, 64 bit, Vulkan
> destekleyen telefon). Android 14 sanal telefonda açılıp oynandı; gerçek bir telefonda kare hızı ve ısınma bilinmiyor.
> Ayrıntılar [test raporunda](Docs/TEST_RAPORU.md).

**Windows:** ZIP'in tamamını bir klasöre çıkar, `CigKofteci.exe` dosyasını aç. Oyun imzalı olmadığı için Windows uyarırsa
**Ek bilgi > Yine de çalıştır**. Vulkan destekleyen bir ekran kartı ister. Güçlü kartlarda `Yuksek goruntu.bat` Lumen'li çiziciyi
açar; o kip Windows'ta denenmedi.

**Tarayıcıda, kurulumsuz:** tarayıcı sürümünün ZIP'ini bir klasöre çıkar. Windows'ta `BASLAT.bat` dosyasına çift
tıkla, Mac ve Linux'ta `python3 sunucu.py` çalıştır; oyun Chrome ya da Edge'de açılır.

## Sürümler

| Paket | Aşama | Boyut | Deneme |
|---|---|---|---|
| [Android APK](https://github.com/dragony1905/-i-k-fte-anime-/releases/download/gelisim/CigKofteci-android-arm64.apk) | **5**, 6-9 eklendi | 335 MB | 0.1.2: sanal telefonda 84 geçti, 1 kaldı (futbol); Oppo A55 için siyah ekran düzeltmesi içerir, gerçek telefonda henüz doğrulanmadı |
| [Tarayıcı](https://github.com/dragony1905/-i-k-fte-anime-/releases/download/gelisim/CigKofteci-web.zip) | **5**, 6-9 eklendi | 264 MB | Linux ve Windows tarayıcısında 14/14 |
| [Windows](https://github.com/dragony1905/-i-k-fte-anime-/releases/download/gelisim/CigKofteci-Windows.zip) | **5**, 6-9 eklendi | 527 MB | buluttaki gerçek Windows'ta 84 geçti, 1 kaldı; ekran kartlı bilgisayarda denenmedi |
| [Unreal projesi](https://github.com/dragony1905/-i-k-fte-anime-/releases/download/gelisim/CigKofteciSimulator-UE5-proje.zip) | **5**, 6-9 eklendi | 547 MB | bulutta Linux editöründe oyun testi 97/97; Windows Unreal Editor'de denenmedi |

Paketlerde kalan denetimler: Android'de `basket_atilir`, Windows'ta `tren`. İkisinde de oyun çalışıyor, test yanlış anda bakıyordu.

Sayılar ve bilinen eksikler [test raporunda](Docs/TEST_RAPORU.md), sıradakiler [yol haritasında](Docs/YOL_HARITASI.md).

## Yenilikler

**Sıradaki pakette (depoda, pakette henüz yok)**

- Trafik ve ışıklar, otomobil, bisiklet, ev ve tren yolculuğu; sahilde şezlong, yüzme ve voleybol.
- Uzak dağlar, dört sayfalık ayarlar (tuş atama, FPS sınırı, görüş açısı), Windows için isteğe bağlı ışın izleme.
- Çayını yudum yudum içme, fiyatı değişince yenilenen panolar, AÇIK/KAPALI levhası.
- Son Unreal testi 96 geçti, 1 kaldı; ayrıntısı [durum sayfasında](shared/STATUS.md).

**5. aşama: şehir**

- Meydan ve cami, büyük park, çarşı, okul, hastane, benzinlik, eczane, sahil ve iskele. Bölgeler yaklaşınca kuruluyor, uzaklaşınca kalkıyor.
- Salıncak, kaydırak, basketbol ve futbol; otobüs, sokak müzisyenleri.
- Gizli bar: rulet ve fare yarışı, yalnız oyun parasıyla.

**4. aşama: komşular ve dükkânlar**

- Altı komşu dükkâna girilebiliyor: market, fırın, çiçekçi, ramenci, elektrikçi ve çamaşırhane. 22 ürün, çalışanlar, açılış saatleri.
- Markete, fırına ve ramenciye çiğ köfte satabiliyorsun.
- Komşularla selam, sohbet, soru, davet, hediye ve ricalar. Yabancıdan dosta dört basamak; dostlar indirim yapıyor, yardım ediyor.
- Komşular kapılardan çıkıyor, yağmurda gezintiyi bırakıp eve dönüyor.

**3. aşama: yeni tezgâh**

- Malzeme, kabına dokunarak ekleniyor: bir dokunuş az, iki orta, üç çok. Şişe, lavaş ve kâğıt da doğrudan seçiliyor.

**2. aşama: karakter**

- Hıza göre savrulan saç ve kıyafet, depar, konuşurken yürüme, banka oturma, çömelip kedi sevme.

**1. aşama: oynanış ve ekonomi**

- Bir oyun saati 2 dakika (ayarlardan değişir); telefonda ve menülerde zaman, tezgâhta saat duruyor.
- İlk gün saat, dükkânı açmanı bekliyor; malzemeler daha geç bozuluyor, para bitince tedarikçi veresiye veriyor.

<details>
<summary><b>Daha önceki yenilikler</b></summary>

<br>

- Üç yeni ürün: cipsli çiğ köfte tabağı, jelibon ve suşi kutusu.
- Mahallenin dışına çıkılamıyor.
- Çiğ köftenin bulguru modelde görünüyor; buhar, uçuşan taç yaprağı, yağmur sıçraması ve sokakta dökülmüş yapraklar var.
- Dükkânın içi ve gece caddesi önceden hesaplanmış, bir kez sekmiş ışıkla aydınlanıyor; gökyüzünün rengi güneşin açısından geliyor.
- Çizim çağrısı gündüz caddesinde 1.213'ten 741'e, dükkânın içinde 1.252'den 570'e indi
  ([ölçümler](Docs/TEST_RAPORU.md#performans)).
- Yağmur, rüzgâr ve dolap sesi dosyadan çalınmıyor, oyun sırasında üretiliyor.
- Yeni ana karakter: proje sahibinin çizimi Blender'da baştan modellendi (yüz, tutam tutam saç, kıyafet, eller, 10 ifade).
- HDRI ışığı: ortam ışığı ve yansımalar beş gerçek gökyüzünden geliyor, saate ve havaya göre değişiyor.
- Gölge haritası telefonda ve tarayıcıda iki kademeli ve daha keskin; kişilerin ayağının altına temas gölgesi düşüyor.
  Kamera çatıların üstüne çıkınca gölgeler de uzağa uzanıyor, kalite "Düşük"ten yükseltilince hemen geliyor.
- Temizlikteki su, kedinin mırıltısı ve telefon zili artık susuyor; önceden bir kez başlayınca oyun kapanana kadar sürüyordu.
- Dükkândaki çelik, çini ve cam odayı; vitrin camları ve su birikintileri karşı kaldırımı yansıtıyor (PBR).
- Sos şişesi parmağın altında, damlayarak akıyor; yoğururken su ve isot düğmesi basılı tutulunca dökülüyor.
- Telefonda parmak kıpırdamadan basılı dururken sosun kesilmesi düzeltildi.
- Bilgisayarda dolaptan içecek seçilebiliyor, ikinci seçenek `R` tuşunda.
- Çekilen fotoğraf telefonda galeriye, bilgisayarda indirilenlere gidiyor.

</details>

## Oyundan görüntüler

Bu görüntüler oyunun kendisinden, Unreal Engine içinde çekildi.

<table>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_carsi.jpg" alt="Çarşı" width="100%"><br><sub>Çarşı</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_sahil.jpg" alt="Sahil" width="100%"><br><sub>Sahil</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_cami.jpg" alt="Meydan ve cami" width="100%"><br><sub>Meydan ve cami</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_iskele.jpg" alt="İskele" width="100%"><br><sub>İskele</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_park.jpg" alt="Büyük park" width="100%"><br><sub>Büyük park</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_rulet_masasi.jpg" alt="Gizli barda rulet masası" width="100%"><br><sub>Gizli barda rulet masası</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_trafik.jpg" alt="Kavşakta trafik" width="100%"><br><sub>Kavşakta trafik</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_tren_ici.jpg" alt="Trenin içi" width="100%"><br><sub>Trenin içi</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_cay_icme.jpg" alt="Dükkânın önünde çay" width="100%"><br><sub>Dükkânın önünde çay</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_yuzme.jpg" alt="Denizde yüzme" width="100%"><br><sub>Denizde yüzme</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_sohbet.jpg" alt="Komşuyla sohbet" width="100%"><br><sub>Komşuyla sohbet</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_market.jpg" alt="Markete çiğ köfte satmak" width="100%"><br><sub>Markete çiğ köfte satmak</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_firin.jpg" alt="Fırın Komugi" width="100%"><br><sub>Fırın Komugi</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_ramen.jpg" alt="Komorebi Ramen" width="100%"><br><sub>Komorebi Ramen</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_kedi_sevme.jpg" alt="Kedi sevme" width="100%"><br><sub>Kedi sevme</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_bankta.jpg" alt="Parkta mola" width="100%"><br><sub>Parkta mola</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_cadde_gunduz.jpg" alt="Sabah, dükkânın önündeki cadde" width="100%"><br><sub>Sabah, dükkânın önündeki cadde</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_cadde_gece.jpg" alt="Akşam ışıkları yanınca" width="100%"><br><sub>Akşam ışıkları yanınca</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_dukkan_aksam.jpg" alt="Çiğ Köfteci dükkânı, akşamüstü" width="100%"><br><sub>Çiğ Köfteci dükkânı, akşamüstü</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_oyuncu_yakin.jpg" alt="Ana karakter, üçüncü şahıs kamera" width="100%"><br><sub>Ana karakter, üçüncü şahıs kamera</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_servis.jpg" alt="Tezgâhın arkası: müşteriler sırada" width="100%"><br><sub>Tezgâhın arkası: müşteriler sırada</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_tezgah.jpg" alt="Dürüm hazırlama: malzemenin kabına dokun" width="100%"><br><sub>Dürüm hazırlama: malzemenin kabına dokun</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_yogurma.jpg" alt="Bakır tepside çiğ köfte yoğurma" width="100%"><br><sub>Bakır tepside çiğ köfte yoğurma</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_gun_ozeti.jpg" alt="Gün sonu hesabı" width="100%"><br><sub>Gün sonu hesabı</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_telefon.jpg" alt="Oyun içi telefon: menü ve fiyatlar" width="100%"><br><sub>Oyun içi telefon: menü ve fiyatlar</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_yagmur.jpg" alt="Yağmurlu bir sabah" width="100%"><br><sub>Yağmurlu bir sabah</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_cipsli_tabak.jpg" alt="Cipsli çiğ köfte tabağı" width="100%"><br><sub>Cipsli çiğ köfte tabağı</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_yeni_urunler.jpg" alt="Tepside jelibon ve suşi" width="100%"><br><sub>Tepside jelibon ve suşi</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_kedi_araligi.jpg" alt="Kedi aralığı" width="100%"><br><sub>Kedi aralığı</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/ue_dokunmatik.jpg" alt="Dokunmatik kontroller" width="100%"><br><sub>Dokunmatik kontroller</sub></td>
  </tr>
  <tr>
    <td align="center" width="100%" colspan="2"><img src="Docs/Gorseller/ue_sinematik.jpg" alt="Açılış sineması: Hoshinodai'ye kuşbakışı" width="100%"><br><sub>Açılış sineması: Hoshinodai'ye kuşbakışı</sub></td>
  </tr>
</table>

## Neler var

- **Tezgâh:** lavaş, çiğ köfte, marul, maydanoz, limon, nar ekşisi, acı sos, turşu, mısır cipsi; dürüm, mega dürüm, porsiyon ve cipsli tabak.
  Parmağınla (ya da fareyle) yayar, serper, sıkar, katlar, sararsın.
- **Müşteriler:** kendi zevki, sabrı ve bütçesi olan insanlar. Yanlış ya da kötü sarılmış sipariş puanı düşürür,
  memnun kalan müdavim olur.
- **Dükkân yönetimi:** stok ve tedarikçi, menü ve fiyat, yükseltmeler, dekor, kampanya, personel, şube, rakipler,
  yorumlar, gelir gider defteri. Hepsi oyunun içindeki telefonda.
- **Komşular ve çarşı:** sohbet, dostluk, hediye ve ricalar; içine girilebilen altı dükkân, alışveriş ve satış.
- **Yaşayan mahalle:** 104 farklı modelle kurulmuş cadde, istasyon, park, tapınak ve arka sokaklar; gece gündüz,
  güneşli, bulutlu ve yağmurlu hava; komşular, geçen tren ve üç mahalle kedisi.
- **Malzemeler (PBR):** 36 doku takımının her birinde renk, normal ve gölge/pürüzlülük/metal haritası. Dükkânın
  içindeki çelik, çini ve cam odayı ve lambaları; vitrin camları ve yağmurda biriken sular karşı kaldırımı yansıtıyor,
  telefonda ve tarayıcıda da.
- **Işık ve gölge:** beş HDRI (gece, alacakaranlık, akşam, gündüz, kapalı hava) güneşin yönüne dönüp birbirine karışıyor;
  güneş ve ay kademeli gölge haritasıyla gölge düşürüyor, gece lambalarının ışığı önceden hesaplı.
- **Karakter:** yürüme, koşma, depar, zıplama, taşıma, banka ve sandalyeye oturma, kedi sevme, servis, telefon; hıza göre savrulan saç ve kıyafet; bakış, göz kırpma, yüz ifadeleri.
  Birinci ya da üçüncü şahıs kamera.
- **Arayüz:** 6 tema (Akşam, Açık cam, Siyah, Beyaz, Sakura, Matcha); dokunmatik, klavye, fare ve oyun kolu.

## Karakterler

<table>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ana_karakter.jpg" alt="Ana karakter" width="100%"><br><sub>Ana karakter</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/karakterler.jpg" alt="Mahallenin insanları ve kedisi" width="100%"><br><sub>Mahallenin insanları ve kedisi</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/ifadeler.jpg" alt="Yüz ifadeleri" width="100%"><br><sub>Yüz ifadeleri</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/animasyonlar.jpg" alt="Animasyonlar" width="100%"><br><sub>Animasyonlar</sub></td>
  </tr>
</table>

Ana karakterin Blender dosyası depoda: [`AnaKarakter.blend`](RawAssets/Characters/Source/AnaKarakter.blend) (iskelet ve 10
animasyon; Blender 5.3 ile kaydedildi, dokuları `RawAssets/Characters/Textures` klasöründen okur).

## Dükkân ve yemekler

<table>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/dukkan_disari.jpg" alt="Dükkânın önü, gündüz" width="100%"><br><sub>Dükkânın önü, gündüz</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/dukkan_aksam.jpg" alt="Dükkânın önü, akşam" width="100%"><br><sub>Dükkânın önü, akşam</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/dukkan_icerisi.jpg" alt="Dükkânın içi" width="100%"><br><sub>Dükkânın içi</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/tezgah_yakin.jpg" alt="Malzeme tezgâhı" width="100%"><br><sub>Malzeme tezgâhı</sub></td>
  </tr>
  <tr>
    <td align="center" width="100%" colspan="2"><img src="Docs/Gorseller/yemekler.jpg" alt="Dürüm, porsiyon ve içecekler" width="100%"><br><sub>Dürüm, porsiyon ve içecekler</sub></td>
  </tr>
</table>

## Hoshinodai mahallesi

<table>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/mahalle_cadde_gunduz.jpg" alt="Ana cadde, gündüz" width="100%"><br><sub>Ana cadde, gündüz</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/mahalle_cadde_aksam.jpg" alt="Ana cadde, akşam" width="100%"><br><sub>Ana cadde, akşam</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/mahalle_istasyon.jpg" alt="Hoshinodai istasyonu" width="100%"><br><sub>Hoshinodai istasyonu</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/mahalle_guney.jpg" alt="Güney cadde" width="100%"><br><sub>Güney cadde</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/mahalle_dukkandan.jpg" alt="Dükkândan karşıya bakış" width="100%"><br><sub>Dükkândan karşıya bakış</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/mahalle_klinik.jpg" alt="Klinik köşesi" width="100%"><br><sub>Klinik köşesi</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/mahalle_kedi_araligi.jpg" alt="Kedi aralığı" width="100%"><br><sub>Kedi aralığı</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/mahalle_park.jpg" alt="Park" width="100%"><br><sub>Park</sub></td>
  </tr>
  <tr>
    <td align="center" width="100%" colspan="2"><img src="Docs/Gorseller/mahalle_kusbakisi.jpg" alt="Mahalleye kuşbakışı" width="100%"><br><sub>Mahalleye kuşbakışı</sub></td>
  </tr>
</table>

<details>
<summary><b>Eşyalar</b></summary>

<br>

<table>
  <tr>
    <td align="center" width="50%"><img src="Docs/Gorseller/esyalar_araclar.jpg" alt="Araçlar ve tren" width="100%"><br><sub>Araçlar ve tren</sub></td>
    <td align="center" width="50%"><img src="Docs/Gorseller/esyalar_park.jpg" alt="Park ve tapınak eşyaları" width="100%"><br><sub>Park ve tapınak eşyaları</sub></td>
  </tr>
  <tr>
    <td align="center" width="100%" colspan="2"><img src="Docs/Gorseller/esyalar_sokak.jpg" alt="Sokak eşyaları" width="100%"><br><sub>Sokak eşyaları</sub></td>
  </tr>
</table>

</details>

> Karakter, dükkân, mahalle ve eşya görselleri oyundaki 3B modellerle Blender'da çizildi.

## Kontroller

| | Klavye ve fare | Dokunmatik |
|---|---|---|
| Koş / yürü | `W A S D` / `C` ile değişir | sol taraftaki çubuk: az itince yürür, sonuna kadar koşar |
| Depar | `Shift` basılı | depar düğmesi basılı |
| Bak | fare | sağ tarafta sürükle |
| Etkileşim | `E` | ekrandaki düğme |
| Öteki seçenek | `R` | ekrandaki ikinci düğme |
| Dolaptan içecek ve atıştırmalık | `1`-`6` ya da fare | ekrandaki düğmeler |
| Tezgâhta malzeme | kabına tıkla ya da `1`-`7`; bir basış az, iki orta, üç çok | kabına dokun |
| Tezgâhta katla / sar | `8` / `9` | alttaki düğmeler |
| Konuşurken seçenek | `1`-`9` ya da fare | ekrandaki düğmeler |
| Zıpla | `Boşluk` | ekrandaki düğme |
| Telefon | `Tab` | telefon simgesi |
| Kamera | `V` | kamera simgesi |
| Zamanı hızlandır (dükkân boşken) | `Z` basılı | Hızlandır düğmesi |
| Mola, kayıt, fotoğraf modu | `P` ya da `Esc` | menü simgesi |

## Projeyi açmak

En kolayı hazır paket: [CigKofteciSimulator-UE5-proje.zip](https://github.com/dragony1905/-i-k-fte-anime-/releases/download/gelisim/CigKofteciSimulator-UE5-proje.zip)
içinde bütün Unreal varlıkları var, içe aktarma gerekmez (31 Aralık tarihli: meydan, cami ve park var; çarşı, okul ve sahil yok). Depodan açmak için:

1. Unreal Engine 5.9'u kur, `CigKofteciSimulator.uproject` dosyasını aç (C++ modülleri derlenir).
2. Ham varlıkları bir kez içe aktar:
   `UnrealEditor-Cmd CigKofteciSimulator.uproject -run=KofteImport -unattended`
3. `Mahalle` haritasını aç, Oynat'a bas.

Çekirdek testleri Unreal istemez: `cmake -S Tests -B build && cmake --build build && ./build/kofte_tests`

## Belgeler

| | |
|---|---|
| [Teknik mimari](Docs/MIMARI.md) | Modüller, varlık hattı, derleme hattı |
| [Test raporu](Docs/TEST_RAPORU.md) | Neyin gerçekten çalıştırıldığı, sonuçlar, bilinen eksikler |
| [Yol haritası](Docs/YOL_HARITASI.md) | Büyük şehre giden 10 aşama, her birinin sonucu |
| [İlk aşamalar](Docs/ASAMALAR.md) | Oyunun ilk kurulduğu 14 aşama |
| [Ortam analizi](Docs/ORTAM_ANALIZI.md) | Hangi araç nerede çalışıyor, ne ücretsiz |
| [Sanat rehberi](Docs/SANAT_REHBERI.md) · [Varlık sözleşmesi](Docs/VARLIK_SOZLESMESI.md) | Görsel dil, ölçü ve adlandırma |
| [Varlık lisansları](Docs/VARLIK_LISANSLARI.md) · [Depo düzeni](Docs/GITHUB_VE_LFS.md) | Kaynaklar ve kurallar |
