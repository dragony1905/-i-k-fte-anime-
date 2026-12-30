# Teknik mimari

Oyun üç C++ modülünden oluşur. Kural basit: **oyunun kuralları motoru bilmez, motor katmanı kural yazmaz.**

```
KofteCore  (saf C++20, Unreal'sız derlenir)      → müşteri, tarif, stok, para, hava, itibar, kayıt
   ▲
CigKofteciSimulator  (Unreal çalışma zamanı)     → dünya, karakterler, kamera, dokunma, arayüz, ses
   ▲
CigKofteciSimulatorEditor  (yalnızca editör)     → malzemeler ve ham varlıkları içe aktarma komutu
```

## KofteCore: benzetim

- 0,1 saniyelik **sabit adım**, tamsayı para (yen), kendi rastgele sayı üreteci. Aynı tohum + aynı komutlar = her
  derleyicide aynı sonuç (`StateHash()` ile denetlenir).
- Dışarıya tek kapı: `FGameSim`. Oyuncu eylemleri komut olarak girer (`TakeOrder`, `CookKofte`, `Deliver`, `BuyUpgrade`
  …), olan biten olay listesi olarak çıkar (`Events`). Arayüz ve ses yalnızca olayları dinler.
- Lavaş, 32×32 hücrelik bir ızgaradır: nereye ne kadar sürüldüğü, malzemenin nereye düştüğü ve sarımın sıkılığı
  gerçekten hesaplanır; müşterinin puanı buradan çıkar.
- Kayıt: sürümlü ikili biçim + bütünlük denetimi. Bozuk ya da eksik dosya oyunu düşürmez, reddedilir.

## Unreal katmanı

| Klasör | Görev |
|---|---|
| `Core/` | `UKofteGameSubsystem` benzetimi sabit adımla yürütür ve ara değerle çizer; ayarlar, varlık yükleme, oyun modu |
| `World/` | `AKofteStreet` ve `AKofteShop` sahneyi `Content/Data/*.json` yerleşimlerinden kurar (örneklenmiş modeller, ışıklar, kablolar); `AKofteSky` güneş/ay, bulut, yağmur, ıslaklık; `AKofteDirector` sinematik diziler ve fotoğraf modu kamerası |
| `People/` | Tek iskelet, 38 klip; `UKofteAnimInstance` yürüyüş karışımı, bakış, iki el IK, saç salınımı; `FKofteFaceRig` göz kırpma, bakış, ifade, konuşma; `AKofteCrowd` müşteri, komşu, çalışan ve kediler |
| `Cooking/` | `AKofteKitchen`: parmağın tahtadaki yerini çekirdeğe iletir, lavaşı ve harcı canlı ağ olarak çizer |
| `Player/` | 3./1. şahıs kamera, yürü, koş, zıpla, etkileşim; Enhanced Input kodda kurulur (klavye, oyun kolu, dokunma) |
| `UI/` | Slate arayüzü: oyun içi gösterge, tezgâh, telefon (11 sekme), menü; 6 tema |
| `Audio/` | Döngüler, durum müziği, olay sesleri; seviyeler `Content/Data/audio.json` |
| `Test/` | `-KofteSmoke`: gerçek motorda bir iş gününü baştan sona oynar, görüntü alır, sonucu yazar |

Sahne haritaya elle dizilmez: `Mahalle` haritası boştur, her şey yerleşim dosyalarından kurulur. Böylece aynı veri
Blender önizlemesinde, testlerde ve oyunda birebir aynıdır.

**Blueprint:** Kurallar ve davranış C++'ta, ayar Blueprint'tedir. İçe aktarma komutu yedi gerçek Blueprint sınıfı üretir ve
harita bunları kullanır: `BP_OyunModu`, `BP_Oyuncu`, `BP_Kumanda`, `BP_Gokyuzu`, `BP_Mahalle`, `BP_Dukkan`, `BP_Kalabalik`
(`Content/Kofte/Blueprints`). Yürüme hızı, güneş ve lamba gücü, pozlama gibi değerler derlemeden buradan değişir;
`OnShopOpened`, `OnSale`, `OnLevelUp` gibi olaylar Blueprint'te bağlanabilir. Şu an olay grafikleri boş.

## Varlık hattı

`Tools/Blender`, `Tools/Textures`, `Tools/Audio` → `RawAssets/` (FBX, GLB, JPG/PNG, WAV/FLAC) →
`UnrealEditor-Cmd CigKofteciSimulator.uproject -run=KofteImport` → `Content/Kofte/*.uasset`.

İçe aktarma komutu malzemeleri de kurar (`KofteMaterials.cpp`): ana malzemeler, gökyüzü, yağmur ve
`RawAssets/materials.json` içindeki 61 örnek. `Content/Kofte/` üretilen klasördür, git'e girmez.

- **Sade modeller (LOD):** her model için %50, %22 ve %8 üçgenli üç sürüm, malzemeler birleşmeden önce üretilir.
- **PBR:** dokulu yüzeylerin renk, normal ve ORM (gölge, pürüzlülük, metal) dokusu var; dokusuz olanların pürüzlülük ve
  metal değeri malzemenin kendisinde (`RawAssets/materials.json`).
  Dışarıda HDRI küpü yansır. Telefon ve tarayıcı çizicisinde içeride yansıtılacak ortam bulunmadığından dükkânın
  odası gölgelendiricide çözümsel ortam olarak kurulur (`ReflectCode`): yansıma ışını oda kutusuna çarptırılır
  (lambri, sıva, zemin, tavan, gündüz camlar), yedi lamba pürüzlülüğe göre yayılan parlama verir, sonuç ortam
  BRDF'iyle çarpılır. Metalin yayınık ışığı sıfıra yakındır. Lumen açıkken yansıma
  bölümü çalışmaz; oda ışığı yalnızca %60 dolgu olarak kalır.
- **HDRI ışığı:** `Tools/Isik/hdri_hazirla.py`, `RawAssets/Hdri/` içindeki beş gerçek gökyüzünü (Poly Haven, CC0) tek dokuda
  toplar (`T_Hdri`, 512×1280, 16 bit ışıma): gece, alacakaranlık, akşam, gündüz, kapalı hava. Güneş yuvarlağı bastırılır (onu yönlü
  ışık verir), ufkun altına caddenin zemini konur, ortalama aydınlatma 1'e getirilir. `M_Sky` bunu yalnızca gökyüzü ışığının
  çekiminde gösterir (`View.RenderingReflectionCaptureMask`): ortam ışığı ve yansıma küpü HDRI'den gelir, ekrandaki gökyüzü çizim
  kalır. Cam da aynı dokuyu doğrudan okur. Ağırlıklar, yön ve renk tonu `KofteSky.cpp` içinde saate ve havaya göre hesaplanır.
  `kofte.Hdri 0` eski, çizimden gelen ışığa döner.
- **Gölge haritası:** güneş (gece ay) kademeli gölge haritası kullanır; kademe ve çözünürlük kalite düzeyine bağlıdır
  (`[ShadowQuality@n]`). Harita yalnızca yönlü ışığı bildiği için `KofteContact`, ayakların, gövdenin ve kedilerin altına tek çizim
  çağrısıyla yumuşak temas gölgesi düşürür. Kamera 8,5 metrenin üstüne çıkınca harita 2,5 kat uzağa uzanır (`RoofReach`).
  Motor, `r.ShadowQuality` sıfırken duran eşyaların gölge komutunu üretmez ve sonucu saklar; bu yüzden kalite "Düşük"ten
  yükselince `ApplyQuality` çizim komutlarını yeniden ürettirir.
- **Cadde yansıması:** vitrin camı, su birikintisi, ıslak asfalt ve araba boyası karşı kaldırımı yansıtır (`StreetCode`).
  Caddenin iki yüzü `Tools/Isik/cephe.py` ile gündüz ve gece hâliyle tek dokuya çizilir (`T_StreetMirror`, 92 m × 11,5 m);
  yansıma ışını cephe düzlemine çarptırılıp o noktadaki renk, pürüzlülüğe göre bulanıklaşan katmandan okunur. Cam,
  önceden çarpılmış saydamlıkla çizilir: yansıma arkadaki görüntüye eklenir, saydamlıkla sönmez.
- **Birleşik yüzey:** opak malzemeler tek malzemede toplanır (`M_Birlesik`). Dokular üç doku dizisinde
  (`TA_Yuzey_BC/N/ORM`), renk ve yüzey ayarları köşe verisinde durur. Toplam yüzey sayısı 1.169'dan 515'e indi.
- **Hazır ışık hacmi:** telefonda ve tarayıcıda gece lambaları için gerçek ışık çizilmez. `Tools/Isik/isik_hacmi.py`
  gökyüzü açıklığını (`V_Sky`) ve lamba ışığını gölgesiyle (`V_Lamp`) 368×244×20 hücrelik iki 3B dokuya önceden hesaplar.

## Çizim yükü, ışık ve üretim teknikleri

| Teknik | Oyunda nasıl yapılıyor | Nerede |
|---|---|---|
| Çizim çağrısı birleştirme | Az tekrarlanan duran eşyalar 12 metrelik karelerde tek modelde birleşir (`SM_Parca_*`); çok tekrarlananlar örneklenerek çizilir | `World/KofteBatch.h`, içe aktarma komutu |
| Görüş alanı elemesi | Her parçanın ve 48 metrelik örnek grubunun kendi sınır kutusu var; kameranın görmediği parça çizilmez | `World/KofteSet.cpp` |
| Örtme elemesi | Binaların arkasında kalanları motor eler; test açık ve kapalı hâlini ayrı ayrı ölçer | `Test/KofteSmoke.cpp` |
| Önceden hesaplı ışık | Gökyüzü açıklığı ve lamba ışığı, bir sekmesiyle 368×244×20 hücrede; dükkânın içi ayrıca 10 cm'lik hücrelerde (`V_Sky`, `V_Lamp`, `V_Dukkan`) | `Tools/Isik/isik_hacmi.py` |
| Nesne havuzu | Sokaktaki kişiler açılışta bir kez yaratılır, gidenin yerine başka modelle yeniden kullanılır | `KofteCrowd::Warm` |
| Köşe verisi küçültme | Yüzey ayarları köşeden çıkıp tabloya taşındı: köşe başına 40 yerine 28 bayt | `KofteImportCommandlet.cpp`, `KofteMaterials.cpp` |
| Şerit doku (trim sheet) | Pervaz, kiriş ve saçak kenarları tek şerit dokusunu paylaşır | `Tools/Textures/trim.py`, `Tools/Blender/env_kit.py` |
| Kullanılmayanı ayıklama | Paket yalnızca `Kokler` listesinden ulaşılan varlıkları alır | `Core/KofteRoots.h`, `Config/DefaultGame.ini` |
| Ses üretimi | Yağmur, rüzgâr, dolap uğultusu, oda sesi ve akan su oyun çalışırken hesaplanır; ses dosyaları yok | `Kofte/Synth`, `Audio/KofteSynth` |
| Yordamsal üretim | Yaprak, ot ve çakıl aynı tohumdan her seferinde aynı yere dağılır | `KofteStreet::BuildLitter`, `Kofte/Scatter` |
| Atmosfer saçılması | Gökyüzünün ve uzaklık pusunun rengi güneşin yüksekliğinden hesaplanır | `Kofte/Atmosphere`, `World/KofteSky.cpp` |
| Parçacıklar | Buhar, taç yaprağı, yağmur sıçraması ve kırıntı, tür başına tek çizimle | `World/KofteParticles` |
| Cila katmanı (clear coat) | Araba boyası, seramik ve cilalı ahşapta ikinci parlak katman | `RawAssets/materials.json` (`coat`) |
| ACES film eğrisi | Eğrinin değerleri açıkça ayarlı, motorun varsayılanına bırakılmadı | `World/KofteSky.cpp` |

Her birini tek başına kapatıp farkı görmek için: `kofte.Bake`, `kofte.Scattering`, `kofte.NormalMap`, `kofte.Emissive`,
`kofte.Reflection`, `kofte.Hdri`, `kofte.Particles`, `kofte.Litter` (0 ya da 1).

**Harita sınırı:** mahallenin çevresinde görünmez duvarlar var; oyuncu yine de dışarı çıkar ya da düşerse son güvenli
yerine döner. Komşu binaların kapı boşlukları çarpışma kutusuyla kapalı; `Tools/Kontrol/kapi_denetle.py` bunu her modelde denetler.

## Kalite düzeyleri

| | Mobil / Web | PC |
|---|---|---|
| Çizici | mobil ileri gölgeleme | ertelenmiş, Lumen, sanal gölge |
| Geometri | sade modeller (LOD) | Nanite |
| Gece ışığı | önceden hesaplanmış 3B ışık hacmi | gerçek lambalar, Lumen |
| Güneş gölgesi | 1-3 kademe; orta kalitede telefonda 2 × 1536, tarayıcıda 2 × 2048, 39 m | sanal gölge haritası; kapalıysa 3-4 × 2048 |
| Ortam ışığı, yansıma | HDRI, gökyüzünün rengi değiştikçe çekilir | HDRI, sürekli çekilir; Lumen |
| Işık sayısı, kalabalık | `kofte.MaxLights`, `kofte.MaxPeople` düşürülür | tam |

Değerler `Config/DefaultScalability.ini`, `Config/Android/AndroidScalability.ini` ve `Config/DefaultDeviceProfiles.ini` içinde.

## Derleme hattı (GitHub Actions, ücretsiz makineler)

| Dosya | İş |
|---|---|
| `testler.yml` | Çekirdek testleri: clang, gcc, bellek/tanımsız davranış denetimi; veri ve varlık denetimi |
| `ue5-editor.yml` | Unreal 5.9 editörünü herkese açık kaynaktan 12 makineye bölerek derler, ara dosyaları önbelleğe koyar |
| `ue5-oyun.yml` | Motoru bağlar, oyunu derler, varlıkları içe aktarır, oyunu yazılımsal Vulkan ile oynatır |
| `ue5-canli.yml` | Aynı işi hazır bekleyen tek makinede, her gönderimde yeniden yapar; sonuç `kanit` dalında |
| `ue5-android.yml` | Oyunun Android sürümünü 8 makineye bölerek derler, APK'yı "gelisim" sürümüne koyar |
| `ue5-web.yml` | Tarayıcı sürümünü (WebAssembly + WebGPU) 8 makineye bölerek derler, ZIP'i aynı sürüme koyar |
| `ue5-windows.yml`, `ue5-exe.yml` | Motorun Windows sürümünü gerçek Windows makinelerinde derler, `.exe`yi birleştirir, paketler ve Windows'ta açıp dener |
| `ue5-apk-dene.yml` | APK'yı Android öykünücüsüne kurar, açar, oyunun kendi testini oynatır; sonuç `kanit-apk` dalında |
| `ue5-web-dene.yml` | Tarayıcı paketini gerçek Chrome'da açar ve oynatır; sonuç `kanit-webdene` dalında |

Unreal'ın kaynak kodu ve derlenmiş motor dosyaları depoya ya da herkese açık çıktılara **konmaz** (UE EULA).
Yapılan küçük yamalar CI makinesinde yerinde uygulanır (`Tools/UE/ci/ubt_yamasi.py`).
