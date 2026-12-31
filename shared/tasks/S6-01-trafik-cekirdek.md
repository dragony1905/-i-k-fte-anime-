# S6-01: Trafik ve sürüş kuralları (Sonnet, orta)

Önce oku: `Tools/Oturum/AJAN_KURALLARI.md`, `Source/KofteCore/Public/Kofte/Traffic.h`, `Drive.h` (sözleşme budur; alan eklenebilir, ad ve anlam değişmez), `Play.h/.cpp` (üslup), `Tests/OyunAlaniTest.cpp`.

Senin dosyaların: `Source/KofteCore/Private/Traffic.cpp`, `Private/Drive.cpp`, iki başlık, `Tests/TrafikTest.cpp`; NPC'nin ışıkta beklemesi için `Neighborhood.h/.cpp`. `Private/Generated/` ve `GameSim`'e dokunma.

## Yol (sağdan akar, şerit ortası eksenden 1,4 m; asfalt yarısı 2,75)
- Ana cadde: eksen y = 0. Doğuya giden y = -1,4; batıya giden y = +1,4.
- Batı kapısı: cadde x = -46'dan batıya sürer, x = -72,5'te 7 m yarıçapla güneye döner, eksen x = -79,5 olur, y = -38'de biter. Giriş ve çıkış bu uçtadır (oyuncu göremez).
- Bağlantı yolu: eksen x = 50,6, y = 0'dan güneye; (50,6; -53) köşesinde 8 m yarıçapla doğuya döner. Güneye giden x = 49,2; kuzeye giden x = 52,0.
- Çarşı ve okul yolu: eksen y = -53, doğuya x = 208'e kadar.
- Dönüş cebi: asfalt x 208..218, y -60..-50,25. Doğuya giden araç cepte sola U dönüşü yapıp batıya giden şeride girer (yay yarıçapı en az 3,6 m; asfalttan taşma).
- Akış: batı kapısı -> cadde -> bağlantı -> çarşı -> cep -> aynı yoldan geri. Caddenin x > 50,6 kısmına trafik girmez.
- Kavşaklar: K1 (50,6; 0), K2 çarşı (107; -53; kuzeyindeki kola trafik girmez). Kavşak içi dönüşler ayrı kısa şeritlerdir, yay en az 3,5 m.
- Hız: caddede 8,3 m/sn, bağlantıda 7, dönüşlerde 3,5-4, cepte 2,5.
- Işıklar: K1'de iki faz (cadde / bağlantı) artı yaya fazı; K2'de araç ve yaya fazı. Tur 40-50 sn. Direkler kaldırımda (asfaltın kenarından 0,5 m içeride).
- Yaya geçitleri: `PlanData.h` içindeki `bCross` kenarlardan otomobil yolunu kesenler. Ayrıca bağlantının ağzı: A (47,2; -4,1), B (54,0; -4,1).

## Davranış
- Araç takibi IDM (ya da eşdeğeri): çarpışma yok, duruşta tamponlar arası 1,5-2,5 m. Aynı şeridin yanında sonraki şeritteki aracı da görür. Kavşakta kesişen yol doluysa girmez.
- Kırmızıda çizgide durur; sarıda duramayacaksa geçer.
- Geçitteki ya da geçide 1,2 m'den yakın olup ona doğru yürüyen yaya için durur. Yolun ortasındaki herkes (oyuncu, oyuncunun aracı) için de durur. 6 sn beklerse bir kez korna, sonra en az 8 sn arayla.
- Araç hiçbir zaman ışınlanmaz: yalnızca giriş şeridinin başında doğar, çıkış ucunda kaybolur. İvme en çok 2,5, fren en çok 7 m/sn².
- NPC yayalar: ışıklı geçide adım atacakken `MayWalk` false ise kaldırımda durup bekler, sonra yürür. Işık saati `FNeighborhood` içinde tutulursa kayda EKLEME; `Update`'e isteğe bağlı bir `const FTraffic*` alanı/işaretçisiyle ver. Işık verilmezse davranış bugünküyle bire bir aynı kalsın (belirlenimlilik testleri bozulmasın).
- `FDrive`: kinematik bisiklet modeli; hız arttıkça direksiyon açısı kısılır (yanal ivme <= Grip). Otomobil: 13 m/sn ileri, 4 geri. Bisiklet: 7,5 ileri, 1,2 geri, viraja yatar. `Bump` sonrası duvardan geçmez, duvar boyunca kayar.

## Testler (`TrafikTest.cpp`, CMake'e ekle)
Şeritler uç uca (< 1 cm, yön farkı < 5°); 30 dakika, 10 araçla: araçlar arası çakışma yok, kırmızıda geçen yok, asfalttan taşan yok, bir araç 90 sn'den uzun kilitlenmiyor, giriş ve çıkış çalışıyor; yaya geçerken hiçbir araç ona 0,5 m'den fazla yaklaşmıyor; yola çıkan oyuncuya çarpmıyor (12 m ve daha uzaktan görünürse); korna; NPC kırmızıda bekliyor; FDrive hız sınırları, geri vites, fren mesafesi, dönüş yarıçapı, Bump, bisiklet yatışı.
Çalıştır: `flock /tmp/agir.lock /tmp/ct.sh trafik`, en sonda bütün testler `flock /tmp/agir.lock /tmp/ct.sh`.
