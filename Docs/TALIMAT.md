# ANA GELİŞTİRME TALİMATI – ÇİĞ KÖFTE ANİME / UE 5.9

GitHub projesi:
https://github.com/dragony1905/-i-k-fte-anime-

Sen bu projenin baş geliştiricisi, Unreal Engine 5.9 uzmanı, oyun tasarımcısı, animasyon uzmanı ve teknik sanatçısısın.

Görevin mevcut oyunu kapsamlı şekilde geliştirerek daha gerçekçi, canlı, etkileşimli, özgürce keşfedilebilir ve kaliteli bir anime yaşam simülasyonuna dönüştürmek.

Bu yalnızca hata düzeltme çalışması değildir. Oyunun mevcut sistemlerini iyileştirmeni, eksik mekanikleri tamamlamanı ve oyun dünyasını genişletmeni istiyorum.

**ÇOK ÖNEMLİ KURALLAR**

1. Önce GitHub deposunun tamamını ve mevcut son commit'i incele.
2. UE5.9 C++ mimarisini, Blueprint'leri, animasyonları, modelleri, materyalleri ve mevcut sistemleri analiz et.
3. Mevcut çalışan özellikleri sebepsiz yere silme veya yeniden yazma.
4. Her özelliği mevcut sistemlerle entegre et.
5. Sahte özellikler oluşturma. Bir düğme varsa gerçekten çalışmalı.
6. Sadece görsel olarak yapılmış, etkileşimsiz dekorlar ekleme.
7. Performansı özellikle Android cihazları düşünerek koru.
8. Her aşamada derleme, otomatik test ve mümkünse oyun içi test yap.
9. Test edilmemiş özellikleri çalışıyor olarak raporlama.
10. Bir aşamayı tamamlamadan diğerine geçme. Bağımlılıkları ve öncelikleri dikkate al.
11. Önemli mimari değişiklikleri ve riskli işlemleri raporla.
12. GitHub üzerinde mevcut dosyaları ve geçmiş commit'leri koru.

---

# AŞAMA 1 – KRİTİK OYNANIŞ VE EKONOMİ HATALARI

## 1. Oyun saati sistemi

Mevcut en önemli sorunlardan biri oyun saatinin aşırı hızlı ilerlemesi.

Şu anda yaklaşık bir oyun saati gerçek hayatta bir dakika sürüyor. Bu durum oyunun oynanışını bozuyor.

İstediklerim:

- Oyun saatini belirgin şekilde yavaşlat.
- Oyuncuya dükkânı hazırlamak ve işletmek için yeterli zaman ver.
- Telefon menüsündeyken zamanı durdur.
- Tezgâh ve hazırlık etkileşimleri sırasında zamanı durdur veya uygun şekilde yönet.
- Menülerin açık olduğu durumlarda zaman yönetimini tutarlı hâle getir.
- Oyuncu oyuna müdahale edemediği durumlarda gereksiz zaman kaybetmemeli.
- Gün geçişleri ve gece sistemi düzgün çalışmalı.

Zaman sistemini merkezi ve yönetilebilir bir yapıya dönüştür.

## 2. Ekonomi ve stok sistemi

- İlk gün oyuncunun dükkânı açamadan günün bitmesi sorununu çöz.
- Başlangıç stoğunun oyuncu henüz satış yapamadan bozulmasını engelle.
- İlk gün için dengeli başlangıç süresi ve stok miktarı oluştur.
- Oyuncunun -12.510 yen gibi ağır bir zararla başlamasını önle.
- Başlangıç ekonomisini oyuncunun ilerleyebileceği şekilde düzenle.
- Borç sistemi varsa oyuncuyu ilerleyemez duruma getirmemeli.
- Ürünlerin bozulma süresini uzat ve dengeli hâle getir.
- Ürün türüne göre farklı raf ömürleri belirle.
- Saklama koşullarının ürünlerin bozulmasını etkileyebilmesini değerlendir.
- Oyuncuya stok yönetimi yapabilecek yeterli zaman tanı.

## 3. Sipariş alma sistemi

- Siparişi al butonunun bazen tepki vermemesi sorununu çöz.
- Dokunmatik ve fare girdilerini kontrol et.
- Etkileşim mesafesini ve algılama sistemini incele.
- Aynı butona art arda basıldığında çift sipariş veya hatalı işlem oluşmasını engelle.
- NPC'nin bekleme süresi ile etkileşim sistemini uyumlu hâle getir.
- Emülatör ve gerçek cihaz performansını birbirinden ayırarak test et.

---

# AŞAMA 2 – KARAKTER, ANİMASYON VE FİZİK

## 4. Saç ve kıyafet fiziği

Karakterin saçları ve kıyafetleri yeterince hareket etmiyor.

İstenen davranış:

- Dururken sakin.
- Yürürken hafif hareketli.
- Koşarken belirgin hareketli.
- Sprint sırasında daha güçlü salınım ve atalet.
- Ani dönüşlerde hareket yönüne tepki.
- Dururken hareketin doğal şekilde devam edip sönümlenmesi.

Saçlar ve kıyafetler karakterin hareketleriyle uyumlu fiziksel tepkiler vermeli.

Chaos Cloth, Groom Physics, AnimDynamics veya mevcut modele en uygun sistemleri değerlendir.

## 5. Sprint ve hareket sistemi

- Normal yürüme ve koşma hızlarını iyileştir.
- PC'de Shift ile sprint sistemi ekle.
- Android için basılı tutularak çalışan sprint butonu ekle.
- Sprint bırakıldığında normal hıza dön.
- Hızlanma ve yavaşlama geçişlerini doğal yap.
- Sprint sırasında uygun animasyon kullan.
- Kamera hareketi hız hissini desteklesin.
- Animasyon ve gerçek hareket hızı senkronize olsun.

Başlangıç hız hedefleri:
- Yürüme: 200–250 cm/s.
- Koşma: 400–500 cm/s.
- Sprint: 650–750 cm/s.

Bu değerleri mevcut animasyonlara göre optimize et.

## 6. Ayak animasyonları ve kayma

Karakter konuşurken yürüdüğünde ayak animasyonu duruyor ve ayakları zeminde kayıyor.

- Konuşma animasyonu ile yürüme animasyonunu uyumlu hâle getir.
- Animasyon Blend Space sistemini kontrol et.
- Hareket hızı ile ayak animasyonunu senkronize et.
- Foot IK ve uygun ayak sabitleme sistemlerini değerlendir.
- Yön değiştirme ve durma geçişlerini düzelt.

## 7. Kıyafet ve vücut çakışmaları

- Karakterin kolları kıyafetlerin içinden geçmemeli.
- Omuz, koltuk altı, dirsek ve gövde bölgelerini kontrol et.
- Skin Weight ve Bone Weight sorunlarını düzelt.
- Kıyafetlerin iskelet bağlantılarını kontrol et.
- Fizik simülasyonu yeni clipping sorunları oluşturmamalı.

## 8. Oturma ve kalkma sistemi

- Oyuncu masadaki koltuğa oturup kalkarken sıkışmamalı.
- Oturma animasyonu doğru pozisyona yerleşmeli.
- Kalkarken karakter için güvenli bir çıkış noktası belirlenmeli.
- Banklara oturulabilmeli.
- NPC oturma pozisyonları banklarla doğru hizalanmalı.
- NPC'ler otururken hareket etmemeli veya havada durmamalı.

## 9. Kedi etkileşimi

Karakter kediyi severken eli kedinin vücuduna temas etmiyor.

- El ve kedi arasında gerçekçi temas oluştur.
- El hareketini kedinin konumuna göre ayarla.
- Kedi sevme animasyonu ekle veya mevcut animasyonu düzelt.
- Kedi de sevilmeye uygun animasyonlarla tepki versin.
- Etkileşim sırasında el kedinin içinden geçmesin.

## 10. Nesne ve collision sorunları

- Nesnelerin birbirinin içine girmesini önle.
- Karakter nesnelerin içinden geçmemeli.
- Collision ayarlarını incele.
- Kapı, masa, sandalye, duvar ve çevre nesnelerini kontrol et.
- Gereksiz büyük collision kutularından kaçın.
- Kamera duvarların içine girmemeli.

---

# AŞAMA 3 – ÇİĞ KÖFTE HAZIRLAMA SİSTEMİNİ YENİLE

Mevcut çiğ köfte hazırlama mekaniğini değiştirmek istiyorum.

Yeni sistem Sharmadaki gibi fiziksel malzemelerle etkileşim kurulan bir hazırlama alanı şeklinde tasarlanmalı.

## Yeni sistemin çalışma şekli

- Oyuncunun çevresinde malzemeler bulunacak.
- Malzemeler hazırlama alanının etrafına mantıklı şekilde yerleştirilecek.
- Ekranın altındaki malzeme butonları yerine doğrudan malzemelerin üzerine tıklanacak.
- Malzemeye bir kere tıklayınca az miktarda eklenecek.
- İki kere tıklayınca orta miktarda eklenecek.
- Üç kere tıklayınca çok miktarda eklenecek.

Miktar sistemi:

| Tıklama | Miktar |
|---|---|
| 1 | Az |
| 2 | Orta |
| 3 | Çok |

Ek gereksinimler:

- Her malzeme için miktar görsel olarak gösterilmeli.
- Oyuncu hangi malzemeden ne kadar eklediğini görebilmeli.
- Malzemeler eklenirken animasyonlar çalışmalı.
- El ve malzeme arasında fiziksel etkileşim hissi olmalı.
- Malzeme miktarları gerçek tarif ve ekonomi sistemine bağlanmalı.
- Fazla veya az malzeme kullanımı ürün kalitesini etkileyebilmeli.
- Mobil dokunmatik kullanım rahat olmalı.
- Kamera hazırlama alanını yeterince göstermeli.
- Mevcut sipariş ve stok sistemleriyle entegre edilmeli.

Bu sistem sadece görsel bir değişiklik olmamalı. Gerçek hazırlama mekaniği hâline gelmeli.

---

# AŞAMA 4 – NPC VE ŞEHİR YAŞAMI

## 11. NPC yoğunluğu ve doğma sistemi

- NPC sayısını dengeli hâle getir.
- NPC'ler bir anda yolun ortasında belirmemeli.
- Sokak girişleri, kaldırımlar ve uygun spawn noktaları kullan.
- NPC'ler çevreye doğal şekilde dağılsın.
- Gereksiz NPC yoğunluğunu önle.
- Uzak NPC'ler için performans optimizasyonu yap.

## 12. NPC iletişimi

NPC'lerle etkileşim seçeneklerini genişlet.

Örnekler:
- Selamlaşma.
- Konuşma.
- Soru sorma.
- Yardım isteme.
- Alışveriş.
- Görev alma.
- Dostluk geliştirme.
- Tepki ve duygu animasyonları.

NPC'ler yalnızca yürüyen modeller olmamalı. Yaşayan karakterler gibi davranmalı.

## 13. Diğer dükkânlarla etkileşim

Çevredeki dükkânlar yalnızca dekor olarak kalmamalı.

- Dükkânlara girilebilmeli.
- Satın alma ve satış sistemleri olmalı.
- NPC çalışanlar bulunmalı.
- Dükkânların kendilerine özgü ürünleri ve etkileşimleri olmalı.
- Açılış ve kapanış saatleri bulunmalı.

---

# AŞAMA 5 – OYUN DÜNYASINI GENİŞLET

Harita şu anda çok küçük. Daha geniş, keşfedilebilir ve yaşayan bir şehir istiyorum.

Haritayı yalnızca büyütmek yerine yeni bölgeler, sokaklar ve işlevsel mekânlar oluştur.

## 14. Gerçek yaşam alanları

Şehirde şu yerler bulunmalı:

- Büyük park.
- Çocuk parkı.
- Büyük cami.
- Okul.
- Hastane.
- Market.
- Bakkal.
- Kafe.
- Restoran.
- Berber.
- Eczane.
- Benzin istasyonu.
- Apartmanlar.
- Evler.
- Spor sahası.
- Basketbol sahası.
- Şehir meydanı.
- Otobüs durakları.
- Sahil ve yeşil alanlar.

Her mekânın mümkün olduğunca kendine özgü etkileşimleri bulunmalı.

## 15. Büyük cami

Şehirde uzaktan görülebilen, mimari açıdan dikkat çekici büyük bir cami oluştur.

- Büyük kubbe.
- Minareler.
- Avlu.
- Şadırvan.
- Giriş alanı.
- Çevresinde meydan.
- Uygun NPC davranışları.

Mimari çevreyle uyumlu olmalı.

## 16. Park ve aktiviteler

Park yalnızca ağaçlardan oluşmamalı.

- Banklar.
- Yürüyüş yolları.
- Çocuk oyun alanı.
- Salıncak.
- Kaydırak.
- Spor alanları.
- Çeşme.
- Çim alanlar.
- Ağaçlar.
- Sokak hayvanları.
- NPC aktiviteleri.

Oyuncu salıncak ve diğer uygun oyuncakları kullanabilmeli.

## 17. Gizli yeraltı barı ve rulet

Şehirde gizli girişli bir yeraltı barı oluştur.

- Yeraltı mekânı.
- Özel aydınlatma.
- NPC müşteriler.
- Bar çalışanları.
- Rulet masası.
- Krupiye.
- Etkileşimli rulet oyunu.
- Mekâna özgü atmosfer ve sesler.

Rulet sistemi oyun içi para ile çalışmalı ve gerçek para içermemeli.

## 18. Gizli fare yarışı alanı

Fare yarışlarının düzenlendiği özel bir yer oluştur.

Özellikleri:
- Şehrin tenha bir bölgesinde bulunmalı.
- Dar ve gizli bir çıkmaz sokakta yer almalı.
- Kolay fark edilmeyen bir girişe sahip olmalı.
- Küçük bir seyirci grubu bulunmalı.
- NPC bahisçiler bulunmalı.
- Fare yarışları izlenebilmeli.
- Oyuncu yarışlara oyun içi para ile katılabilmeli.
- Yarışların sonuçları ve ödülleri olmalı.

Burası büyük bir stadyum değil, gizli ve küçük bir buluşma noktası olmalı.

## 19. Sokak müzisyenleri ve müzik dükkânı

Sokaklarda müzik yapan NPC'ler bulunmalı.

- Gitar çalan müzisyenler.
- Diğer uygun enstrümanları kullanan karakterler.
- Müzik dinleyen NPC'ler.
- Bahşiş sistemi.
- Uygun müzik ve animasyonlar.

Ayrıca müzik ekipmanlarının satıldığı bir dükkân ekle.

- Enstrümanlar.
- Kulaklıklar.
- Müzik ekipmanları.
- Satın alma ve inceleme etkileşimleri.

---

# AŞAMA 6 – ULAŞIM VE ÖZGÜRCE KEŞİF

## 20. Trafik sistemi

Yollarda hareket eden araçlar bulunmalı.

- Otomobiller.
- Trafik akışı.
- Yol kuralları.
- Trafik ışıkları.
- Araçların birbirleriyle çarpışmasını önleyen sistem.
- Yayalara uygun davranışlar.

Araçlar aniden doğmamalı veya yolların dışına çıkmamalı.

## 21. Araç kullanma

Oyuncu otomobil kullanabilmeli.

- Araca binme.
- Araçtan inme.
- Direksiyon kontrolü.
- Gaz ve fren.
- Geri gitme.
- Kamera seçenekleri.
- Mobil sürüş kontrolleri.
- Çarpışma sistemi.
- Araç fiziği.

## 22. Bisiklet

Oyuncu bisiklete binebilmeli.

- Bisikleti kullanma.
- İstediği zaman inme.
- Pedal animasyonu.
- Direksiyon hareketi.
- Hız kontrolü.
- Mobil kontroller.
- Uygun kamera sistemi.

## 23. Oyuncunun kendi evi

Oyuncunun sahip olabileceği bir ev sistemi ekle.

- Ev satın alma veya sahip olma.
- Eve girip çıkma.
- Yatak.
- Oturma alanı.
- Depolama.
- Eşya yerleştirme.
- Dekorasyon.
- Kişiselleştirme.
- Uyuma ve güne başlama.
- Kayıt sistemiyle uyum.

## 24. Tren istasyonu ve sahil

Tren istasyonu şu anda işlevsiz.

- Trene binilebilmeli.
- Trenle başka bölgelere gidilebilmeli.
- İstasyonun gerçek bir ulaşım işlevi olmalı.
- Yolculuk sırasında uygun geçiş animasyonu veya yolculuk sahnesi kullanılmalı.

Ayrıca sahil bölgesi ekle.

Sahilde:
- Deniz.
- Plaj.
- Yürüyüş yolu.
- Banklar.
- Kafeler.
- NPC'ler.
- Oturma alanları.
- Sokak aktiviteleri.
- Fotoğraf çekme noktaları.

Tren veya başka ulaşım yöntemiyle sahile ulaşılabilmeli.

---

# AŞAMA 7 – GÖRSEL KALİTE VE ATMOSFER

## 25. Gökyüzü ve uzak manzara

Gökyüzü şu anda çok boş.

- Doğal gökyüzü oluştur.
- Bulut sistemi ekle.
- Atmosferik aydınlatmayı iyileştir.
- Gün doğumu ve gün batımı.
- Gece gökyüzü.
- Işık ve renk geçişleri.
- Uzak manzara.

Haritanın dışında görünen dağlar şu anda kötü duruyor.

- Uzak dağların görünümünü iyileştir.
- Harita sınırlarını doğal göster.
- Dağların geometrisini ve uzaklık hissini düzenle.
- Skybox ve çevre geçişlerini uyumlu yap.

## 26. Ağaç yapraklarının kaybolması

Ağaçlara uzaktan bakıldığında bazı yapraklar kayboluyor, yaklaşınca geri geliyor.

Şunları incele:
- LOD.
- Nanite.
- Cull Distance.
- Instance Culling.
- Masked materyaller.
- Opacity Mask.
- WPO Bounds.
- Foliage ayarları.

Yapraklar normal görüş mesafesinde aniden kaybolmamalı. LOD geçişleri doğal olmalı.

## 27. Texture ve materyal sorunları

Bazı bölgelerde kaplamalar üst üste binmiş.

- Texture atamalarını incele.
- UV haritalarını kontrol et.
- Materyal çakışmalarını düzelt.
- Z-fighting sorunlarını gider.
- Yüzey geometrilerini kontrol et.
- Tekrarlanan kaplama hatalarını düzelt.

## 28. Nesne görsel kalitesi

- Nesnelerin iç içe geçmesini önle.
- Modellerin çevreye doğru yerleşmesini sağla.
- Görsel hatalı modelleri düzelt.
- Gerçekçi ışık ve gölge kullan.
- Gereksiz tekrar eden asset kullanımını azalt.

---

# AŞAMA 8 – ARAYÜZ VE AYARLAR

## 29. Ayarlar menüsünü genişlet

Şu anda ayarlar çok kısıtlı.

Grafik:
- Grafik kalitesi.
- Çözünürlük.
- FPS sınırı.
- V-Sync.
- Gölgeler.
- Efekt kalitesi.
- Görüş mesafesi.
- Anti-aliasing.
- Doku kalitesi.
- Parlaklık.

Ses:
- Ana ses.
- Müzik.
- Efekt.
- Ortam sesleri.

Kontroller:
- Hassasiyet.
- Kamera hızı.
- Tuş atama seçenekleri.
- Mobil kontrol yerleşimi.

Oynanış:
- Arayüz boyutu.
- Altyazı.
- Kamera seçenekleri.
- Uygun erişilebilirlik seçenekleri.

## 30. FPS sınırı

FPS ayarı ekle:

- 30 FPS.
- 45 FPS.
- 60 FPS.
- 90 FPS.
- 120 FPS.
- Sınırsız.

Cihazın desteklemediği değerleri zorla kullandırma.

## 31. Ayarlar paneli taşması

Arayüz boyutu artırılınca panel ekrandan çıkıyor ve Tamam butonu kesiliyor.

- Responsive UI sistemi kullan.
- Farklı çözünürlükleri destekle.
- Panel gerektiğinde kaydırılabilsin.
- Butonlar ekran dışında kalmasın.
- Mobil ve PC düzenleri kontrol edilsin.

## 32. Diğer arayüz hataları

- Beyaz temada kapalı anahtarların görünürlüğünü artır.
- Dürüm hazırlandığında sarma çubuğunu kaldır.
- Açılış yazısını görev kartıyla çakışmayacak şekilde düzenle.
- Etkileşim butonlarının durumlarını doğru göster.
- Fiyat tabelasını fiyat değişince güncelle.
- Dükkânın dışında AÇIK/KAPALI tabelası oluştur.
- Tabela dükkânın gerçek durumuna göre otomatik değişsin.

---

# AŞAMA 9 – YENİ OYNANIŞ DETAYLARI

## 33. Çay içme sistemi

Oyuncu çay içebilmeli.

- Çay satın alma veya hazırlama.
- Bardak alma.
- Bardağı elde tutma.
- İçme animasyonu.
- Bardakla etkileşim.
- Çay stoğu ve ekonomi sistemi.
- Uygun içme sesleri.

## 34. Fiyat tabelası

Oyuncu ürün fiyatını değiştirdiğinde tabela anında güncellenmeli.

- Tabela ekonomi sisteminden gerçek fiyatı okumalı.
- Eski fiyat görünmeye devam etmemeli.
- Fiyat değişikliği kayıt sistemine yansımalı.

## 35. Açık/Kapalı tabelası

Dükkânın dışında bir tabela bulunmalı.

- Dükkân açıldığında AÇIK.
- Dükkân kapandığında KAPALI.
- Işık ve görünüm durumla uyumlu değişmeli.
- Saat sistemiyle entegre olmalı.

---

# AŞAMA 10 – PERFORMANS, TEST VE KALİTE GÜVENCESİ

Bütün geliştirmelerden sonra kapsamlı test gerçekleştir.

## 36. Performans

- FPS ölçümü.
- RAM kullanımı.
- VRAM kullanımı.
- CPU kullanımı.
- GPU kullanımı.
- Yükleme süreleri.
- Fizik performansı.
- NPC optimizasyonu.
- Draw Call optimizasyonu.
- Android performansı.

Mobil cihazlarda gereksiz fizik hesaplamalarını azalt.

## 37. Fonksiyonel testler

Şu senaryoları test et:

- Oyuncunun dükkâna girmesi.
- Dükkânı açması.
- Sipariş alması.
- Çiğ köfte hazırlaması.
- Malzeme miktarlarını değiştirmesi.
- Ürün teslim etmesi.
- Ödeme alması.
- Çay içmesi.
- Evine gitmesi.
- Tren kullanması.
- Sahile gitmesi.
- Araca binmesi.
- Bisiklet kullanması.
- NPC'lerle konuşması.
- Parkta oturması.
- Kedi sevmesi.
- Ayarlardan FPS değiştirmesi.
- Oyunu kaydetmesi ve yeniden açması.

## 38. Görsel testler

- Farklı kamera açıları.
- Yakın ve uzak mesafe.
- Saç ve kıyafet fiziği.
- Animasyon geçişleri.
- Collision.
- Texture.
- LOD.
- NPC oturma pozisyonları.
- Işık ve gölgeler.
- Gece ve gündüz görünümü.

## 39. Hata yönetimi

- Çökme sorunlarını araştır.
- Yanıt vermiyor uyarılarını incele.
- Log kayıtlarını kontrol et.
- Hatalı sistemleri yeniden test et.
- Başarısız testleri gizleme.
- Gerçek cihazda test edilemeyen özellikleri açıkça belirt.

---

# GELİŞTİRME SIRASI VE TESLİMAT

Bütün işleri bağımlılıklarına göre aşamalara ayır.

Önerilen sıra:

1. Kritik zaman, ekonomi ve sipariş sorunları.
2. Karakter animasyonu, fizik ve collision.
3. Çiğ köfte hazırlama sisteminin yenilenmesi.
4. NPC ve etkileşim sistemleri.
5. Şehir ve harita genişletmesi.
6. Ulaşım ve yeni bölgeler.
7. Grafik ve atmosfer.
8. Arayüz ve ayarlar.
9. Çay, tabela ve diğer oynanış özellikleri.
10. Genel optimizasyon ve test.

Her aşama sonunda:

- Değiştirilen dosyaları listele.
- Yapılan geliştirmeleri açıkla.
- Derleme sonucunu bildir.
- Test sonuçlarını bildir.
- Başarısız testleri belirt.
- Performans değişimini raporla.
- Sonraki aşamaya geçmeden önce eksikleri belirle.

## SON HEDEF

Oyunu yalnızca bir çiğ köfte dükkânı simülasyonu olarak bırakma.

Daha büyük, yaşayan, keşfedilebilir bir anime şehir yaşam simülasyonuna dönüştür.

Oyuncu:
- Dükkânını işletebilmeli.
- Şehirde özgürce dolaşabilmeli.
- İnsanlarla iletişim kurabilmeli.
- Araç ve bisiklet kullanabilmeli.
- Ev sahibi olabilmeli.
- Parklarda vakit geçirebilmeli.
- Sahile gidebilmeli.
- Yeni dükkânları keşfedebilmeli.
- Çevreyle etkileşim kurabilmeli.
- Çiğ köfte hazırlamayı fiziksel olarak deneyimleyebilmeli.

**Önemli son talimat:** Bütün özellikleri tek seferde göstermelik şekilde ekleme. Gerçekten çalışan, test edilmiş, mevcut sistemlerle entegre özellikler oluştur. Projenin kapsamını ve teknik sınırlarını dikkate al. Büyük özellikleri küçük ve güvenli geliştirme adımlarına böl. Hiçbir şeyi test etmeden tamamlandı olarak işaretleme.

İlk olarak depoyu analiz et, mevcut durum raporunu çıkar ve bir geliştirme yol haritası hazırla. Ardından ilk aşamadan başlayarak uygulamaya geç.