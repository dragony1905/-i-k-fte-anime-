# Varlık lisansları

| Varlık | Kaynak | Lisans |
|---|---|---|
| 206 statik model, kedi (`SK_Cat`), 38 animasyon | `Tools/Blender/*.py` ile bu proje için kodla üretildi | Özgün |
| Oyuncu karakteri `SK_Player` | Tasarımı (çizim) proje sahibinin; modeli, dokuları ve ifadeleri `Tools/Blender/hero_*.py` ile bu proje için kodla üretildi. İskelet `RawAssets/Characters/Source/` içindeki eski modelinden | Proje sahibine ait + özgün |
| 11 müşteri `SK_Cust_*` | Proje sahibinin modelinden türetildi, saç ve giysi eklendi | Proje sahibine ait + özgün |
| Dokular, gökyüzü | `Tools/Textures/` (Python ve C) | Özgün |
| 5 HDRI (`RawAssets/Hdri/`, `T_Hdri`) | [Poly Haven](https://polyhaven.com/hdris); 512 x 256 kopyaları [`@pmndrs/assets`](https://www.npmjs.com/package/@pmndrs/assets) 1.7.0 paketinden: `sky`, `sunset`, `dawn`, `night`, `city`. Güneşi bastırıldı, zemini değiştirildi (`Tools/Isik/hdri_hazirla.py`) | CC0 1.0 (paket de CC0 1.0) |
| 87 ses ve müzik | `Tools/Audio/ses_uret.py` ile sentezlendi; hazır kayıt yok | Özgün |
| Arayüz yazı tipi | M PLUS Rounded 1c alt kümesi | SIL OFL 1.1 (`Content/UI/Fonts/LISANS_OFL.txt`) |
| Arayüz ikonları | Lucide + özgün ekler | ISC (`Content/UI/Icons/LISANS_LUCIDE_ISC.txt`) |
| Tabela yazıları (dokuya çizilmiş) | Noto Sans/Serif, IPA Gothic | SIL OFL 1.1, IPA Font License (yazı tipi dosyası dağıtılmıyor) |

- Bütün marka, tabela, yer ve kişi adları uydurmadır.
- Her dosyanın kaydı `RawAssets/manifest/` içindedir; `Tools/Kontrol/varlik_denetle.py` lisansı yazılmamış dosyayı hata sayar.
- Oyun Unreal® Engine kullanır. Unreal® is a trademark or registered trademark of Epic Games, Inc. in the United States of
  America and elsewhere. Unreal® Engine, Copyright 1998 – 2026, Epic Games, Inc. All rights reserved.
