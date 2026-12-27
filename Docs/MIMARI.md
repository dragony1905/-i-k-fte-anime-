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
| `World/` | `AKofteStreet` ve `AKofteShop` sahneyi `Content/Data/*.json` yerleşimlerinden kurar (örneklenmiş modeller, ışık havuzu, kablolar); `AKofteSky` güneş/ay, bulut, yağmur, ıslaklık |
| `People/` | Tek iskelet, 38 klip; `UKofteAnimInstance` yürüyüş karışımı, bakış, iki el IK, saç salınımı; `FKofteFaceRig` göz kırpma, bakış, ifade, konuşma; `AKofteCrowd` müşteri, komşu, çalışan ve kediler |
| `Cooking/` | `AKofteKitchen`: parmağın tahtadaki yerini çekirdeğe iletir, lavaşı ve harcı canlı ağ olarak çizer |
| `Player/` | 3./1. şahıs kamera, yürü, koş, zıpla, etkileşim; Enhanced Input kodda kurulur (klavye, oyun kolu, dokunma) |
| `UI/` | Slate arayüzü: oyun içi gösterge, tezgâh, telefon (11 sekme), menü; 6 tema |
| `Audio/` | Döngüler, durum müziği, olay sesleri; seviyeler `Content/Data/audio.json` |
| `Test/` | `-KofteSmoke`: gerçek motorda bir iş gününü baştan sona oynar, görüntü alır, sonucu yazar |

Sahne haritaya elle dizilmez: `Mahalle` haritası boştur, her şey yerleşim dosyalarından kurulur. Böylece aynı veri
Blender önizlemesinde, testlerde ve oyunda birebir aynıdır.

**Blueprint:** Projede Blueprint dosyası yoktur; davranışların tamamı C++'tadır. Sınıflar Blueprint'ten türetilebilir.

## Varlık hattı

`Tools/Blender`, `Tools/Textures`, `Tools/Audio` → `RawAssets/` (FBX, GLB, JPG/PNG, WAV/FLAC) →
`UnrealEditor-Cmd CigKofteciSimulator.uproject -run=KofteImport` → `Content/Kofte/*.uasset`.

İçe aktarma komutu malzemeleri de kurar (`KofteMaterials.cpp`): 6 ana malzeme, gökyüzü, yağmur ve
`RawAssets/materials.json` içindeki 61 örnek. `Content/Kofte/` üretilen klasördür, git'e girmez.

## Kalite düzeyleri

| | Mobil / Web | PC |
|---|---|---|
| Çizici | mobil ileri gölgeleme | ertelenmiş, Lumen, sanal gölge |
| Geometri | motorun ürettiği LOD'lar | Nanite |
| Işık sayısı, kalabalık | `kofte.MaxLights`, `kofte.MaxPeople` düşürülür | tam |

Değerler `Config/DefaultScalability.ini` ve `Config/DefaultDeviceProfiles.ini` içinde.

## Derleme hattı (GitHub Actions, ücretsiz makineler)

| Dosya | İş |
|---|---|
| `testler.yml` | Çekirdek testleri: clang, gcc, bellek/tanımsız davranış denetimi; veri ve varlık denetimi |
| `ue5-editor.yml` | Unreal 5.9 editörünü herkese açık kaynaktan 12 makineye bölerek derler, ara dosyaları önbelleğe koyar |
| `ue5-oyun.yml` | Motoru bağlar, oyunu derler, varlıkları içe aktarır, oyunu yazılımsal Vulkan ile oynatır |
| `ue5-android.yml` | Oyunun Android sürümünü 8 makineye bölerek derler |

Unreal'ın kaynak kodu ve derlenmiş motor dosyaları depoya ya da herkese açık çıktılara **konmaz** (UE EULA).
Yapılan küçük yamalar CI makinesinde yerinde uygulanır (`Tools/UE/ci/ubt_yamasi.py`).
