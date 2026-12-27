<div align="center">

# Çiğ Köfteci Simulator

**Japonya'nın küçük bir mahallesinde, bir Türk çiğ köfteci dükkânı.**

![Akşam caddesi](Docs/Gorseller/mahalle_cadde_aksam.jpg)

[![Testler](https://github.com/dragony1905/-i-k-fte-anime-/actions/workflows/testler.yml/badge.svg)](https://github.com/dragony1905/-i-k-fte-anime-/actions/workflows/testler.yml)
![Unreal Engine 5.9](https://img.shields.io/badge/Unreal_Engine-5.9-1f1f24)
![C++20](https://img.shields.io/badge/C%2B%2B-20-c8202b)

</div>

Hoshinodai adında hayalî bir mahallede dükkân açıyorsun. Lavaşı seriyor, çiğ köfteyi elinle yayıyor, marulu
serpiyor, limonu sıkıp dürümü sarıyorsun. Ne kadar koyduğun ve nasıl sardığın gerçekten hesaplanıyor; müşterinin yüzü
de, kasan da buna göre değişiyor.

> Görseller oyundaki 3B modellerle Blender'da çizildi. Unreal içinden alınan görüntüler `Docs/TEST_RAPORU.md` içinde.

## Neler var

- **Tezgâh:** lavaş, çiğ köfte, marul, maydanoz, limon, nar ekşisi, acı sos, turşu; dürüm, mega dürüm ve porsiyon.
  Parmağınla (ya da fareyle) yayar, serper, sıkar, katlar, sararsın.
- **Müşteriler:** kendi zevki, sabrı ve bütçesi olan insanlar. Yanlış ya da kötü sarılmış sipariş puanı düşürür,
  memnun kalan müdavim olur.
- **Dükkân yönetimi:** stok ve tedarikçi, menü ve fiyat, yükseltmeler, dekor, kampanya, personel, şube, rakipler,
  yorumlar, gelir gider defteri. Hepsi oyunun içindeki telefonda.
- **Yaşayan mahalle:** 104 farklı modelle kurulmuş cadde, istasyon, park, tapınak ve arka sokaklar; gece gündüz,
  güneşli, bulutlu ve yağmurlu hava; komşular, geçen tren ve üç mahalle kedisi.
- **Karakter:** yürüme, koşma, zıplama, taşıma, oturma, servis, telefon; bakış, göz kırpma, yüz ifadeleri.
  Birinci ya da üçüncü şahıs kamera.
- **Arayüz:** 6 tema (Akşam, Açık cam, Siyah, Beyaz, Sakura, Matcha); dokunmatik, klavye, fare ve oyun kolu.

| | |
|---|---|
| ![Dükkân](Docs/Gorseller/dukkan_aksam.jpg) | ![Tezgâh](Docs/Gorseller/tezgah_yakin.jpg) |
| ![Yemekler](Docs/Gorseller/yemekler.jpg) | ![Karakterler](Docs/Gorseller/karakterler.jpg) |
| ![Hoshinodai istasyonu](Docs/Gorseller/mahalle_istasyon.jpg) | ![Güney cadde](Docs/Gorseller/mahalle_guney.jpg) |

## Kontroller

| | Klavye ve fare | Dokunmatik |
|---|---|---|
| Yürü / koş | `W A S D` / `Shift` | sol taraftaki çubuk |
| Bak | fare | sağ tarafta sürükle |
| Etkileşim | `E` | ekrandaki düğme |
| Zıpla | `Boşluk` | ekrandaki düğme |
| Telefon | `Tab` | telefon simgesi |
| Kamera | `V` | kamera simgesi |

## Projeyi açmak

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
| [Ortam analizi](Docs/ORTAM_ANALIZI.md) | Hangi araç nerede çalışıyor, ne ücretsiz |
| [Sanat rehberi](Docs/SANAT_REHBERI.md) · [Varlık sözleşmesi](Docs/VARLIK_SOZLESMESI.md) | Görsel dil, ölçü ve adlandırma |
| [Varlık lisansları](Docs/VARLIK_LISANSLARI.md) · [Depo düzeni](Docs/GITHUB_VE_LFS.md) | Kaynaklar ve kurallar |
