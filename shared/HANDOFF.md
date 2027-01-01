# Devir

Teknik devir belgesi: [Docs/DEVIR.md](../Docs/DEVIR.md). Güncel durum: [STATUS](STATUS.md), sıradaki işler: [PLAN](PLAN.md). Görev tanımları `tasks/` içinde.

Bulut makinesinde kurulum: depo `/home/claude/-i-k-fte-anime-` altında (ya da oraya bağ), `apt-get install dotnet-sdk-10.0`, sonra `bash Tools/Oturum/kur.sh`.

## Kaldığımız yer (1 Ocak 2027, 09.20 Türkiye)

- 5-9. aşamalar kapandı. Oyun testi adf956c'de 97/97. Dört paket de (Android, tarayıcı, Windows, Unreal projesi) yayında.
- 10. aşamadan kalan: gerçek Android telefon, ekran kartlı Windows bilgisayar ve Windows Unreal Editor denemesi. Bunlar kullanıcının cihazını ister.
- Android ve Windows paketlerinde birer test kaldı (`basket_atilir`, `tren`); ikisi de test zamanlamasıydı, düzeltmeleri paketlerle yeniden denenmedi.
- Karakterler: Tripo kullanıcı isteyene kadar kullanılmaz.
- Canlı makine durmuşsa `ue5-canli.yml` (main). Sonuçlar `kanit` dalında; proje paketi yalnız 0 hatalı koşuda yayınlanır.
- GitHub önbelleği 10 GB ile sınırlı: bağlanmış motor yedeği (`ue59-e1-birlesik-*`) silinirse Windows, Android ve tarayıcı paketi üretilemez. Canlı makine bitince yedeği yeniler; hiç yoksa `ue5-editor.yml`.
