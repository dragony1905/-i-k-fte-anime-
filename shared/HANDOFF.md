# Devir

Teknik devir belgesi: [Docs/DEVIR.md](../Docs/DEVIR.md). Güncel durum: [STATUS](STATUS.md), sıradaki işler: [PLAN](PLAN.md). Görev tanımları `tasks/` içinde.

Bulut makinesinde kurulum: depo `/home/claude/-i-k-fte-anime-` altında (ya da oraya bağ), `apt-get install dotnet-sdk-10.0`, sonra `bash Tools/Oturum/kur.sh`.

## Kaldığımız yer (31 Aralık 2026, 19:15 UTC)

- Dal `asama-5`. Aşama 6 Unreal'da denendi (8a2acf9): 87 geçti, 3 kaldı (bisiklet, futbol, meydan_gezilir).
- Üç hata için düzeltme yazıldı, Unreal'da henüz denenmedi: el freni tuşu testte takılı kalıyordu; düşük karede koşucu topu atlıyordu (`FKickBall::Push`); kavşak köşelerinde zemin çarpışması eksikti (`Tools/Blender/meydan.py`).
- Işık hacimleri güncel yerleşime göre yeniden hesaplandı (`Tools/Isik/isik_hacmi.py`): kavşaktaki kararan duvar için.
- Aşama 5 belgeleri kapandı (README, yol haritası, test raporu). Aşama 10 ilk adım: küçük eşya gölgesi ve 110 m gizleme (`KofteSet.cpp`); `cizim_yuku` denetimiyle ölçülecek, önceki değer cadde 1015, gece 1103.
- Aşama 7, 8, 9 yazıldı, Unreal sonucu bekleniyor. Bakılacak denetimler: sahil_yuzme, voleybol, tus_atama, fps_siniri, acik_kapali, fiyat_tabelasi, cay_icme.
- Sonuçlar `kanit` dalında. Canlı makine durmuşsa `ue5-canli.yml`, ref `asama-5` ile başlatılır.
- Sonra: `main` ile birleştirme, web denemesi, Windows/Android/UE proje paketleri, aşama 5 belgeleri, aşama 10.
- Kullanıcı isteği: Claude limiti azalıyor; inceleme ve taslak işleri tarayıcıdaki GPT ve Gemini'ye verilir, sonuçları doğrulanır.
- Işık hesabı bitti (kavşak duvarındaki hücreler 1-17'den 130-170'e çıktı); oyun içi görüntüyle henüz doğrulanmadı.
- `FSwim::Step` uzun kareyi küçük adımlara bölüyor (GPT bulgusu, test eklendi).

## 1 Ocak 03.55 notu
- GitHub önbelleği 10 GB sınırında `ue59-e1-birlesik-*` (bağlanmış motor) yedeğini sildi; eski `ue59-e1-parca-*` da yok. `oyun_bagla.sh` artık canlı makinede motoru yeniden paketler, yedek canlı iş bitince konur. Ardından: `ue5-exe.yml` (main, `asama=icerik`) ve `ue5-canli.yml` (main) başlatılır. Yedek yoksa önce `ue5-editor.yml`.
- Unreal proje paketi yalnız `main` üzerinde oyun testi 0 hatayla bitince yayınlanır.
