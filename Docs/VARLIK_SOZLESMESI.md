# Varlık Sözleşmesi (teknik)

Bütün modeller, dokular ve sesler bu kurallara uyar; UE5 içe aktarma betiği ve önizleme bunlara güvenir.
`Tools/Kontrol/varlik_denetle.py` kuralları otomatik denetler.

## Ölçü ve yön

- 1 birim = 1 m, Z yukarı. Modelin **önü −Y** yönüne bakar. Köken tabanın ortasıdır (duvara asılanlarda arka
  yüzün ortası, tavandan sarkanlarda bağlantı noktası).
- Mahalle koordinatı: +X doğu, +Y kuzey (`Content/Data/neighborhood_plan.json`). `yaw` derece, saat yönünün
  tersine; yaw 0 = ön yüz güneye (−Y) bakar.
- UE5 dönüşümü tek yerde yapılır: `X = x·100`, `Y = −y·100`, `Z = z·100`, `Yaw = −yaw`.

## Adlandırma ve klasörler

| Tür | Ad | Yer |
|---|---|---|
| Statik model | `SM_BuyukHarfliAd` | `RawAssets/Meshes/{Environment,Shop,Kitchen,Food,Decor}/` |
| Karakter | `SK_Ad` | `RawAssets/Characters/` |
| Animasyon | `A_Ad` (FBX, ortak iskelet) | `RawAssets/Animations/` |
| Doku | `T_Ad_BC / _N / _ORM` | `RawAssets/Textures/` |
| Ses | `S_Ad` (WAV 16 bit; döngü ve müzikler FLAC) | `RawAssets/Audio/` |

Dosya adında Türkçe karakter ve boşluk yok. Her varlığın `RawAssets/manifest/<ad>.json` kaydı vardır
(üçgen, ölçü, malzeme, lisans, kaynak). `Model.save()` bunu kendisi yazar.

## Statik modeller

- `Tools/Blender/kofte_bl.py` içindeki `Model` sınıfıyla kurulur: FBX (UE5, `UCX_` çarpışma kutularıyla) ve GLB.
- Malzeme yalnızca `RawAssets/materials.json` içindeki `M_*` adları. Yeni malzeme gerekiyorsa önce oraya eklenir.
- UV0 "karo birimi"dir (1.0 = dokunun gerçek genişliği). Atlas ve yaprak kartlarında 0–1.
- Renk, köşe rengi `Col` ile verilir (doku × köşe rengi).
- Oyuncunun ya da NPC'nin çarpacağı her modele `collide(...)` ile kutu eklenir. Kapı boşlukları açık kalır.

| Varlık | Üçgen hedefi |
|---|---|
| Ana bina | 6.000–16.000 |
| Arka plan binası | ≤ 1.500 |
| Sokak eşyası | 200–3.000 |
| Mutfak ekipmanı | 500–4.000 |
| Yemek, malzeme | 200–2.500 |
| Karakter | ≤ 35.000 |

PC'de Nanite, mobilde UE5'in ürettiği LOD'lar kullanılır; bu yüzden tek ayrıntılı sürüm yeterlidir.

## Yerleşim dosyaları

`Content/Data/neighborhood_layout.json` ve `Content/Data/shop_layout.json`:

```json
{ "instances": [ {"mesh": "SM_UtilityPole", "at": [x, y, z], "yaw": 0, "scale": 1.0, "tag": "istege-bagli"} ],
  "lights":    [ {"type": "street|sign|window|lantern|interior", "at": [x, y, z], "color": "#FFD9A0", "radius_m": 8, "power": 1.0} ],
  "cables":    [ {"a": [x, y, z], "b": [x, y, z], "sag": 0.5} ] }
```

- Mahalle dosyası dünya koordinatındadır. Dükkân dosyası dükkânın yerel koordinatındadır (köken cephenin ortası).
- `tag` yükseltmeye bağlı eşyalar içindir (`upgrade:sign1`, `decor:kilim` …).

## Dokular

- Kusursuz döşenir (kenarda dikiş yok), 1024×1024 (yemek ve kumaş 512). BC sRGB; N OpenGL (Y+); ORM doğrusal:
  R=AO, G=pürüzlülük, B=metal. JPEG kalite 92+; saydam olanlar PNG.
- Kaynak her zaman koddur (`Tools/Textures/`), istenirse 2K/4K yeniden üretilir.

## Lisans

- Kodla üretilen her şey: "Özgün (bu proje için kodla üretildi)".
- Tabela yazıları açık lisanslı yazı tipleriyle çizilir (Noto: SIL OFL; IPA: IPA Font License).
- Kaynağı ya da lisansı belirsiz hiçbir dosya eklenmez.
