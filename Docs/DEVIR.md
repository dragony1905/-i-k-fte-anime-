# Devir belgesi: yeni oturum buradan devam eder

Güncelleme: 31 Aralık 2026, 19.45 (Türkiye). Bu belge işin durumunu anlatır; kullanıcının yeni bir sözü her zaman bundan önce gelir.

## İlk yapılacaklar
1. Depoyu `/home/claude/-i-k-fte-anime-` altına klonla, dal `asama-5`. Unreal kaynağı için oturuma `UnrealEngine/unrealengine` erişimi ekle.
2. `bash Tools/Oturum/kur.sh` çalıştır: yerel araçları `/tmp` ve `/home/claude/ajan` altına koyar, Unreal başlıklarını indirir (yalnız denetim için).
3. Şunları oku: bu belge, [talimat](TALIMAT.md) (kullanıcının 10 aşamalı isteği, aslı), [yol haritası](YOL_HARITASI.md), [mimari](MIMARI.md), [test raporu](TEST_RAPORU.md).
4. Aşağıdaki "Şu an süren işler"in sonucunu denetle.

## Kullanıcının kararları
- Türkçe, kısa ve sade yaz. Gerçekten yap; yalnız anlatma. Rapor verince durma, sıradaki işe geç.
- **Ücretli hizmet, kredi ya da satın alma yok**; gerekiyorsa önce sor. Kullanıcının parası ve hesabı izinsiz kullanılmaz.
- Erişim anahtarları ve hassas bilgiler depoya konmaz (yalnız GitHub Secrets).
- Depo herkese açık kalacak ("açık kalsın").
- Tripo ile yapılan üç karakter için "koyma" dedi: oyuna ve GitHub'a konmaz, kendisi istemeden bu işe dönülmez.
- Alt ajanlar kullanılacak, **yalnız Sonnet, orta** ayarında. Dördünü birden çalıştırmak kullanım sınırını doldurdu; bir ya da iki tane yeter.
- Rulet ve fare yarışı yalnız oyun parasıyla.
- Denenmemiş şey çalışıyor diye yazılmaz, başarısız test gizlenmez, gerçek cihazda denenmeyen açıkça belirtilir.
- Var olan dosyalar ve commit geçmişi korunur. `RawAssets/Characters/Source/CigkofteKizi.fbx` kullanıcınındır.
- Ray tracing ve DLSS birlikte, 7. aşamada. Kullanıcının kartı RTX 5070.
- GitHub Pages sorusu yanıtsız kaldı: evet demeden Pages açılmaz, `web-yayin.yml` çalıştırılmaz; yeniden sorulmaz.
- Unreal projesini kendi bilgisayarında açmak istiyor (UE 5.9 kurulu, Visual Studio 2022 gerekiyor). Ona iki yardımcı dosya verildi: `1-VisualStudio-kur.bat`, `2-Projeyi-indir-ve-ac.bat`. Windows Unreal Editor'de proje henüz hiç açılmadı.
- `claude/uzaktan-oyna*` dalları ve "Uzaktan oyna" iş akışı başka bir oturumundur, dokunma.

## Unreal lisansı
Motorun kaynağı, editörü ve derlenmiş nesneleri depoya ya da herkese açık çıktıya konmaz (yalnız Actions önbelleği). Paketlenmiş oyun dağıtılabilir. Gelir getirecek dağıtımdan önce Epic'e yayın bildirimi gerekir.

## Şu an süren işler (main 17e994d)
| İş | Koşu | Sonuç nereye yazılır |
|---|---|---|
| Android | 53000633141 | `kanit-android`, ardından kendi denemesi `kanit-apk` |
| Tarayıcı | 53000636598 | `kanit-web`; deneme elle başlatılır: `gh workflow run ue5-web-dene.yml --ref main` -> `kanit-webdene`, `kanit-windows` |
| Windows | 53000640458 | `kanit-exe-paket`, `kanit-exe` |
| Oyun içi test, main (Unreal proje paketini de üretir) | 53000577798 | `kanit` |
| Oyun içi test, asama-5 | 52990095866 | `kanit` |

Paketler "gelisim" yayınına konur. Yayın metni API ile değiştirilemiyor (403); zorlanmaz.

## 5. aşamanın durumu
Yapıldı ve Unreal içinde sınandı (5fbe11a, 84 denetimin 82'si geçti): çarşı, okul, hastane, on yeni dükkânın içi, gizli bar, rulet, fare yarışı, sokak müzisyenleri, otobüs, büyük park, basketbol.
Kalan ikisi testin kendi hatasıydı ve düzeltildi: simitçi kapalı saatte deneniyordu; çarşıya yürüyen karakter yol ağzındaki babaya çarpıyordu.

**Yazıldı, Unreal içinde henüz görülmedi:** sahil bölgesi, mini futbol, dondurmacı, düzeltilen sadeleşme kuralı.

Sıradaki denemede bakılacaklar:
- `futbol`, `carsiya_yurunur`, `meydan_isleri`, `carsi_okul_kurulur` (sahil de dahil) denetimleri; `sahil`, `iskele`, `sahil_aksam`, `futbol`, `fare_pisti` görüntüleri.
- Dükkân tabelalarının yazıları, hastane duvarındaki delikler ve pistte görünmeyen fareler düzeldi mi. Sebep olarak modellerin fazla sadeleşmesi (`AddLods`, `Chunk` içindeki `bSigned`) tahmin edildi, doğrulanmadı.
- Çizim çağrısı ve üçgen sayısı (gündüz caddesi 921 çağrı, 551 bin üçgen).

Talimata göre eksik kalanlar:
- Fare yarışı ayrı bir çıkmaz sokakta değil, gizli barın içinde. Seyirci kalabalığı ve bahisçiler yok.
- Rulette krupiye karakteri yok.
- Müzik dükkânı mızıka, plak ve plak kiralama satıyor; kulaklık ve çalgı inceleme yok.
- Şezlonga oturma, yüzme, voleybol yok (6. aşamada sahille birlikte düşünülebilir).
- Basketbol ve futbol sayıları kaydedilmiyor.
- Restoranın içi hâlâ biraz Japon lokantası gibi; tabelası Türk ocakbaşı.

5. aşamayı kapatmak için: sonuç temizse YOL_HARITASI, README sürüm tablosu ve TEST_RAPORU güncellenir, sonra 6. aşamaya geçilir.

## Çalışma yöntemi
- **Yerelde Unreal çalışmaz.** Kurallar `KofteCore` içinde (Unreal'sız C++), birim testleriyle: `/tmp/ct.sh [grup]`. Unreal kodu gerçek başlıklara karşı denetlenir: `/tmp/chk.sh "A|B"`. **C++ göndermeden önce daima** `python3 Tools/UE/yerel_denetim.py tek` (ad çakışmalarını yakalar), `Tools/Kontrol/modul_siniri.sh`, `Tools/Kontrol/varlik_denetle.py`.
- **Unreal içi test:** `gh workflow run ue5-canli.yml --ref asama-5`. Dalı izler, her yeni commit'te derler, içe aktarır, oyunu oynar; 45-60 dakika. Sonuç: `/tmp/getir.sh 5` -> `/tmp/arsiv/<dal>/<sha>`. İki dal birden çalışırsa sonuçlar üst üste yazılır: `/tmp/bitti.sh <commit>` eskisini geri bulur.
- **Paketler:** `Tools/UE/ci/android_komut.sh` ve `web_komut.sh` 2. satırındaki istek sayısını artır (şimdi 33 ve 27), main'e gönder, `ue5-android.yml`, `ue5-web.yml` ve `ue5-exe.yml -f asama=hepsi` akışlarını `--ref main` ile başlat. Süre 2-2,5 saat.
- Commit: `git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit`. Önce `git fetch origin main` ile ilerleme var mı bak.
- **Modeller** Blender betikleriyle üretilir (`python3 Tools/Blender/<betik>.py [SM_Ad]`), yerleşimler `--yerlesim` ile. Önizleme betikleri `Tools/Oturum/onizleme/`. Alt ajanlara `Tools/Oturum/AJAN_KURALLARI.md` okutulur.
- Yerleşimdeki duran eşya değişince `Tools/Isik/isik_hacmi.py` yeniden çalıştırılır (6 dakika). Sahil ışık hacminde değil, varsayılan ışığı kullanır.
- Birimler: plan metre, +Y kuzey; Unreal X = plan X·100, Y = -plan Y·100. Model önü planda -Y, Unreal'da +Y.

## Yeni parçaların yeri
| Konu | Dosya |
|---|---|
| Bölgeler ve gezilebilir alan | `KofteCore/Private/Districts.cpp` |
| Yürüme ağı | `Tools/Kontrol/plan_yaz.py` (yalnız sona ekle), sonra `plan_to_cpp.py` |
| Dükkânlar, mallar, otobüs | `KofteCore/Private/Life.cpp` |
| Rulet, fare yarışı, müzisyenler | `Kofte/Leisure.h`, `World/KofteCasino`, `World/KofteBuskers`, `UI/SKofteCasino` |
| Salıncak, basketbol, futbol | `Kofte/Play.h`, `World/KoftePlayground`, `World/KofteFootball` |
| Çarşı, okul, sahil modelleri | `Tools/Blender/carsi.py`, `okul.py`, `sahil.py` |
| Dükkân içleri, bar | `Tools/Blender/interiors.py`, `dukkan_ici.py`, `mahzen.py` |
| Oyun içi test | `Test/KofteSmoke.cpp` (`RunCity`, `RunLife`) |

Kayıt sürümü 4. Yeni alanlar sona eklenir, `A.GetVersion()` ile korunur; `SaveArchive.h` içindeki `Grown` eski kayıtları açar.

## Sonraki aşamalar
6 ulaşım (trafik ve ışık, otomobil, bisiklet, ev, tren yolculuğu, sahil etkinlikleri), 7 görüntü (gökyüzü, uzak dağlar, yapraklar, üst üste binen kaplamalar, Windows'ta ray tracing ve DLSS), 8 ayarlar ve arayüz, 9 çay, canlı fiyat tabelası, AÇIK/KAPALI, 10 performans ve son testler. Ayrıntı [talimatta](TALIMAT.md).
