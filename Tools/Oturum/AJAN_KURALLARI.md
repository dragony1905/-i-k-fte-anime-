# Ortak kurallar: Çiğ Köfteci Simulator, 5. aşama (şehir büyüyor)

Proje: Unreal Engine 5.9 oyunu, `/home/claude/-i-k-fte-anime-` (dal `asama-5`). Türk çiğ köfte dükkânı, Japon mahallesinde. Hedef: Android, tarayıcı, Windows.
Yerelde Unreal çalışmaz; Blender `python3` + `bpy` ile, C++ gerçek motor başlıklarına karşı tür denetimiyle, oyun kuralları (KofteCore) birim testiyle denenir.

## Kesin sınırlar
- Aynı klasörde birden fazla ajan çalışıyor. YALNIZCA sana verilen dosyaları oluştur ya da değiştir. Başka dosyada gereken değişikliği raporunda yaz; onu ana oturum yapar.
- `git commit`, `git push`, `git checkout`, `git stash`, `git reset`, `git clean` YAPMA. Dal değiştirme. GitHub Actions, sürüm ya da başka dış işlem başlatma.
- Dışarıya hiçbir şey gönderme, ücretli hizmet ve internetten varlık kullanma. Her model kodla, özgün üretilir. Tripo modelleri oyuna GİRMEYECEK (kullanıcı "koyma" dedi).
- Gerçek marka, logo, kişi yok; adlar uydurma. Kumar yalnızca oyun içi parayla; gerçek para yok.
- Başka ajanın başlattığı işlemi durdurma. Makine 2 çekirdek, 7 GB: aynı anda tek ağır iş çalıştır. `/tmp/chk.sh` ve `/tmp/ct.sh` komutlarını daima `flock /tmp/agir.lock` ile çağır; Blender modellemesini de.
- Süs yapma: bir şey çalışmıyorsa çalışıyor deme. Yarım kalanı açıkça yaz.

## Birimler ve üslup
- Metre; +X doğu, +Y kuzey, Z yukarı. Yerleşimde yaw 0 = modelin önü güneye (-Y); saat yönünün tersine artar. Modelin önü -Y, köken taban ortası.
- Yol düzeni (mahalleyle aynı): asfalt eksenden ±2,75; oluk 3,05'e; kaldırım 3,05-5,2; kaldırım ve zemin üstü z = 0,12, asfalt z ~ 0.
- Kod ve açıklama dili Türkçe, kısa; dosyalardaki sıkı üslubu izle. C++: Unreal kuralları, KofteCore içinde Unreal başlığı yok, gölgelenen ad yok (-Wshadow -Werror). Birleşik derleme yapılır: .cpp içindeki adsız ad alanındaki adlar da modülde benzersiz olsun (önek kullan).
- Üçgen bütçesi: bina 6-12 bin, sokak eşyası 300-2500, zemin 2 bin. Malzemeler yalnızca `RawAssets/materials.json` içindekiler; renk `tint` ile verilir. M_Rubber koyudur, renkli zemin için M_Concrete.
- Aynı düzlemde iki yüzey bırakma (titrer): en az 6 mm ara.

## Örnekler (önce bunları oku)
- `Tools/Blender/park.py`: bir bölgenin tamamı: modeller, zemin, yerleşim (instances + lights JSON'u), yürüme ağı engel denetimi. `Tools/Blender/meydan.py`: cami, meydan, yol zemini (env_ground yardımcıları: field, flat, curb, gutter, zebra, paint, tactile).
- `Tools/Blender/env_buildings.py`, `env_kit.py`: bina kurucuları (Face: window, box, sign...). Var olan modeller: `RawAssets/manifest/SM_*.json` (dimensions_m). Var olanı yeniden yapma, kullan: SM_BenchPark, SM_StreetLamp, SM_TreeGreenA/B, SM_SakuraTreeA/B, SM_ShrubA/B, SM_HedgeSeg, SM_FenceWire, SM_TrashBins, SM_VendingMachineA/B/C, SM_Bollard, SM_BikeCity, SM_KeiCar...
- `Source/KofteCore/Public/Kofte/Play.h` + `Private/Play.cpp` + `Tests/OyunAlaniTest.cpp`: kural kodu ve testi.
- Önizleme: `/tmp/parkbak.py` gibi bir betikle (kofte_bl: reset, place, light, camera, render) çiz, resme `Read` ile gerçekten BAK, kusurunu düzelt. Kendi betiğini ve resmini `/home/claude/ajan/<adın>/` içinde tut.
- Denetim: `python3 Tools/Kontrol/varlik_denetle.py` (başka ajanın yarım dosyası yüzünden kalan satırlar seni ilgilendirmez).

## Harita
Mahalle x -46..46. Cadde (eksen y = 0) doğuya x = 92'ye sürer; meydan x 92..124, y -22..33; büyük park x 124..190, y -22..33.
Yeni: meydanın güneyi. Meydanın güney çitinde x 104..110 arası geçit açılacak (ana oturum açar).
- **carsi** bölgesi: x 66..150, y -84..-22. Kuzey-güney yol ekseni x = 107 (y -22'den -53'e), doğu-batı yol ekseni y = -53 (x 66..150). Kuzey ucunda (y -22..-26) taş yaya geçidi meydana bağlanır, asfalt y = -26'da biter.
- **okul** bölgesi: x 150..232, y -84..-22. Aynı doğu-batı yol (eksen y = -53) x 150'den 226'ya sürer, dönüş cebiyle biter.
Zemin kesişimlerinde iki bölge x = 150'de aynı kesitle birleşir (asfalt ±2,75, kaldırım 5,2'ye, z 0,12).

## Rapor
Son mesajın ana oturuma: oluşturduğun dosyalar, ölçülen sonuçlar (test çıktısı, üçgen sayıları), ana oturumun yapması gereken eklemeler (tam satır/koordinat), eksikler ve bilinen kusurlar.

## Dükkân içleri (2. tur)
Yeni dükkânların kimlikleri ve malları ana oturumca yazıldı: `Source/KofteCore/Private/Life.cpp` `Stores[]` ve `Goods[]` (kimlik, model adı). Oda yapısı: `Tools/Blender/interiors.py` (kabuk 6.4x5.2x2.75, kapı y=0, tezgâh, raf; `--yerlesim` çakışma denetimiyle `Content/Data/interiors.json`). Oyun bu JSON'daki `rooms[<dükkân kimliği>]` öğelerini kurar: shell, light, items, goods (at, show, scale), clerk, guests.
Odadaki ışığı malzeme hesaplar: dört tavan lambası yerleri sabittir (x ±1.6, y 1.35 ve 3.75). Oda boyunu değiştirme.
