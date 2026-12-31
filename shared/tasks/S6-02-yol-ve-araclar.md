# S6-02: Bağlantı yolu, trafik ışığı, araç modelleri (Sonnet, orta)

Önce oku: `Tools/Oturum/AJAN_KURALLARI.md`, `Tools/Blender/meydan.py`, `carsi.py`, `env_ground.py`, `props_vehicles_rail.py`, `props_street.py`, `Tools/Kontrol/plan_yaz.py`.

Senin dosyaların: `Tools/Blender/baglanti.py` (yeni), `meydan.py`, `carsi.py`, `env_ground.py` (yalnız batı uzantısı), `layout_uret.py`, `props_vehicles_rail.py`, bunların ürettiği `RawAssets` ve `Content/Data`; `Tools/Kontrol/plan_yaz.py` (yalnız SONA ekle) ve ondan üretilen dosyalar. `Source/` içinde yalnızca `Generated/PlanData.h` (betikle). Git komutu yok.

## 1. Yol
Ölçüler `shared/tasks/S6-01-trafik-cekirdek.md` "Yol" başlığındakiyle aynı (asfalt yarısı 2,75; kaldırım üstü z 0,12).
- **Bağlantı bölgesi** `baglanti_layout.json`: sınır x 38..66, y -64..-22. Eksen x = 50,6; köşe 8 m yarıçap; doğuda x = 66'da çarşı yoluyla aynı kesitle birleşir. Zemin `SM_GroundBaglanti`. İki yanında kaldırım (batıda en az 1,2 m), lamba, elektrik direği, birkaç bitki, 1-2 ev ya da duvar: boş görünmesin.
- **Meydan bölgesi** (y -22..0): güney sıradaki `SM_BldHouseB1` (x 47,5..54,9) yolun yerini kapatıyor. Oradan kaldır, bağlantı bölgesinde yola bakan bir yere koy. Güney kaldırımı x 47,85..53,35 arasında kes, bordür köşelerini yuvarla (yarıçap 2-3 m, asfalt payı aracın dönüşüne yetsin), yaya geçidi çiz (y -5,2..-3,0). Yolun y -22..-5,6 parçasını da burada kur.
- **Arka plan blokları** yolu kapatıyor: neighborhood `SM_BackdropC (52, -24.4)` ve carsi `SM_BackdropB (60.4, -35)`, `SM_BackdropC (60.4, -61.5)`. Yolu açacak şekilde yer değiştir; yolun ucunda boşluk görünmesin.
- Çarşının batı ucundaki engel (`SM_EdgeBarrier`, x 66 civarı, y -58..-47) ve çit kalkar.
- **Batı uzantısı:** cadde x -46'dan batıya sürer (köşe ve ölçüler 01'de). x = -45,7'deki iki engel (y ±1,35) kalkar; blokların arasından geçer (`SM_BackdropC (-61,-14.6)`, `SM_BackdropB (-88,3)`). Oyuncu oraya gidemez, uzaktan görünür: asfalt, bordür, çizgi yeter.
- Şeritte duran araçlar kalkar: neighborhood `SM_KeiCar (30.8,-1.55)`, carsi `SM_KeiVan (141,-51.45)`.
- Yürüme ağı: bağlantı yolunun iki kaldırımı, ağzındaki geçit (cross = 1), çarşı ve cadde ağına bağlanma. `gn_dogu` ile meydanın güney kaldırımı arasındaki eski kenar bu geçitten geçsin.

## 2. Modeller (`props_vehicles_rail.py`; ön -Y, köken yerde ortada)
- `SM_CarBody` + `SM_CarWheel`: `SM_KeiCar`'ın tekerleksiz, **içi görünen** sürülür hâli (saydam cam `M_Glass`, iki ön koltuk, direksiyon, gösterge paneli); teker kökeni dingilin ortasında, dönüş ekseni X. En çok 9.000 üçgen.
- `SM_VanBody`, `SM_TaxiBody` (sarı-siyah taksi, tepede "TAKSİ"), `SM_MinibusBody` (6,2 x 2,1 x 2,6 m, "OTOBÜS"): tekerleksiz, içi koyu cam; `SM_CarWheel` ile. En çok 7.000 üçgen.
- `SM_BikeFrame`, `SM_BikeWheel`, `SM_BikeCrank` (iki pedal), `SM_BikeBar` (gidon ve çatal): `SM_BikeCity`'nin parçaları; her birinin kökeni kendi dönme ekseninde.
- `SM_TrafficLight` (direk, üç göz; gözler sönük) ve `SM_PedLight`; gözlerin yanan yüzü ayrı küçük model `SM_LampGlow` (düz disk, `M_Emissive`).
- `SM_CarSpot`: "PAYLAŞIMLI ARAÇ" tabelalı küçük direk.
Ölçülen değerleri (dingil aralığı, iz genişliği, teker yarıçapı, koltuk/kalça, direksiyon, sele, pedal, gidon tutma yerleri, ışık gözlerinin yerleri) `Content/Data/vehicles.json` dosyasına yaz.

## 3. Yerleşim ekleri
Paylaşımlı araç yerleri (boş park yeri + `SM_CarSpot`): caddenin yanında, dükkâna yakın bir yer; benzin istasyonunun yanı; hastane otoparkı. Trafiğin şeridinde OLMASIN. Koordinat ve yönlerini `vehicles.json` içine `spots` olarak yaz. Direklerin yeri `signals` olarak 01'deki kurala göre.

## Denetim
Her parçayı Blender'da çiz, resme bak, düzelt: kavşak ağzı, köşe, çarşı birleşimi, batı uzantısı, bütün araçlar. `varlik_denetle.py`, `kapi_denetle.py` temiz. En sonda `Tools/Isik/isik_hacmi.py` ve gerekiyorsa `cephe.py`. Bütün Blender işleri `flock /tmp/agir.lock` ile, uzun iş en çok 9 dakikalık parçalar hâlinde.
Raporda: `Districts.cpp` için kesin yürünebilir dikdörtgenler (sınır duvarı araca da yeter genişlikte), dosya listesi, üçgen sayıları, eksikler.
