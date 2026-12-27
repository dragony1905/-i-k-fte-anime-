"""Tarayıcı sayfasının yükleme kapağını oyunun kendi gece görüntüsünden üretir (arayüzsüz bölüm, hafif bulanık, karartılmış).
Kullanım: python3 Tools/UI/web_kapak.py   ->   Build/Simge/web_kapak.jpg, Build/Simge/favicon.png"""
import os
import cv2
import numpy as np
K = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")); S = os.path.join(K, "Build", "Simge")
ham = cv2.imread(os.path.join(K, "Docs", "Gorseller", "ue_cadde_gece.jpg"))[148:674]
g = cv2.GaussianBlur(cv2.resize(ham, (1920, 789), interpolation=cv2.INTER_CUBIC), (0, 0), 2.2)
y = np.linspace(0, 1, 789)[:, None]; x = np.linspace(-1, 1, 1920)[None, :]
isik = np.clip(0.80 - 0.36 * np.exp(-((y - 0.30) / 0.22) ** 2) - 0.16 * np.abs(x) ** 2.5 - 0.10 * y, 0.16, 1.0)  # başlığın arkası daha koyu
cv2.imwrite(os.path.join(S, "web_kapak.jpg"), np.clip(g * isik[..., None], 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 82])
cv2.imwrite(os.path.join(S, "favicon.png"), cv2.resize(cv2.imread(os.path.join(S, "simge_1024.png"), cv2.IMREAD_UNCHANGED), (96, 96), interpolation=cv2.INTER_AREA))
