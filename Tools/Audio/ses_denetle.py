#!/usr/bin/env python3
"""Ses denetimi: her dosyayı ölçer; hata varsa çıkış kodu 1.

python3 ses_denetle.py                      # ölçümler + kurallar
python3 ses_denetle.py --pafta /tmp/aud     # ayrıca tayf paftaları: kisa.jpg, dongu.jpg (döngüler yarım tur kaydırılır: dikiş ortadadır)
python3 ses_denetle.py --akort              # tel/ney/bas perdesini sentezleyiciden ölçer (cent)
Kurallar: 48 kHz; süre kayıtla aynı; NaN/kırpılma/DC yok; kısa ses tepe -3 dBFS; ortam -26, müzik -18 LUFS; döngü dikişinde tık yok; toplam < 30 MB.
"""
import json
import os
import re
import subprocess
import sys

import cv2
import numpy as np
from scipy import signal

from ses_uret import OUT, ROOT, SR, WORK, lufs

LIMIT_MB = 30.0      # 25 + sokak müzisyenleri, bar ve eğlence sesleri için 5


def header(p):
    d = open(p, "rb").read(64)
    if d[:4] == b"fLaC":
        v = int.from_bytes(d[18:26], "big")
        return v >> 44, ((v >> 41) & 7) + 1, v & ((1 << 36) - 1)
    ch, sr = int.from_bytes(d[22:24], "little"), int.from_bytes(d[24:28], "little")
    return sr, ch, (os.path.getsize(p) - 44) // (2 * ch)


def load(p, ch):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-"], stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(r, "<f4").astype(np.float64).reshape(-1, ch)


def ebur128(p):
    """ffmpeg'in bağımsız ölçümü (dosya iki kez art arda çalınır)."""
    r = subprocess.run(["ffmpeg", "-nostats", "-stream_loop", "1", "-i", p, "-af", "ebur128", "-f", "null", "-"], stderr=subprocess.PIPE, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])


def seam(x):
    """Döngü dikişi: (örnek atlaması / dosyadaki %99,9'luk komşu farkı, 5 kHz üstü 1,5 ms enerji / dosyadaki en yüksek %0,1)."""
    m = x.mean(1); d = np.abs(np.diff(m)); j = abs(m[0] - m[-1]) / max(np.percentile(d, 99.9), 1e-6)
    w = np.concatenate([m[-SR // 2:], m[:SR // 2]]); sos = signal.butter(4, 5000, "hp", fs=SR, output="sos"); k = np.ones(72) / 72
    e = np.convolve(signal.sosfiltfilt(sos, w) ** 2, k, "same"); a = np.convolve(signal.sosfiltfilt(sos, m) ** 2, k, "same")
    c = len(w) // 2
    return j, float(np.sqrt(e[c - 48:c + 48].max() / max(np.percentile(a, 99.9), 1e-14)))


def spec(x, w, h, f0=60, f1=16000):
    m = x.mean(1); n = 4096 if len(m) > 4 * SR else 1024
    f, t, Z = signal.stft(m, SR, nperseg=n, noverlap=n - max(n // 8, len(m) // (w * 2) or 1) if len(m) < w * n else n // 2, padded=True)
    P = 20 * np.log10(np.abs(Z) + 1e-9); P -= P.max()
    row = np.interp(np.geomspace(f1, f0, h), f, np.arange(len(f)))
    P = P[np.clip(row.round().astype(int), 0, len(f) - 1)]
    im = np.clip((P + 72) / 72 * 255, 0, 255).astype(np.uint8)
    return cv2.applyColorMap(cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA), cv2.COLORMAP_INFERNO)


def wave_strip(x, w, h):
    m = x.mean(1); im = np.full((h, w, 3), 28, np.uint8); s = np.array_split(m, w)
    for i, q in enumerate(s):
        if len(q):
            cv2.line(im, (i, int(h / 2 - q.max() * h * .48)), (i, int(h / 2 - q.min() * h * .48)), (190, 220, 120), 1)
    return im


def sheet(items, data, path, cols, w, hs, hw, roll):
    cells = []
    for it in items:
        x = data[it["name"]]
        if roll and it["loop"]:
            x = np.roll(x, len(x) // 2, axis=0)
        lab = np.full((15, w, 3), 245, np.uint8); cv2.putText(lab, f"{it['name'][2:]}  {it['duration']:.2f}s", (3, 11), cv2.FONT_HERSHEY_SIMPLEX, .38, (20, 20, 20), 1, cv2.LINE_AA)
        cells.append(np.pad(np.concatenate([lab, wave_strip(x, w, hw), spec(x, w, hs)]), ((0, 3), (0, 3), (0, 0)), constant_values=245))
    while len(cells) % cols:
        cells.append(np.full_like(cells[0], 245))
    cv2.imwrite(path, np.concatenate([np.concatenate(cells[i:i + cols], 1) for i in range(0, len(cells), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88]); print("[pafta]", path)


def tuning():
    subprocess.check_call([os.path.join(WORK, "ses_motoru"), WORK, "S_Test"], stdout=subprocess.DEVNULL); x = np.fromfile(os.path.join(WORK, "S_Test.f32"), np.float32)
    for i, (n, f) in enumerate((("koto A4", 440.), ("saz D4", 293.665), ("saz yumusak G4", 391.995), ("bas E2", 82.407), ("ney A4", 440.))):
        a = x[int((i + .18) * SR):int((i + .85) * SR)] * np.hanning(int((i + .85) * SR) - int((i + .18) * SR)); X = np.abs(np.fft.rfft(a, 1 << 20)); fr = np.fft.rfftfreq(1 << 20, 1 / SR); m = (fr > f * .94) & (fr < f * 1.06)
        g = fr[m][X[m].argmax()]; print(f"  akort {n:15s} {g:8.2f} Hz  {1200 * np.log2(g / f):+6.1f} cent")


def main():
    if "--akort" in sys.argv:
        return tuning()
    items = json.load(open(os.path.join(ROOT, "Content", "Data", "audio.json"), encoding="utf-8"))["sounds"]; bad = 0; total = 0; data = {}
    print(f"{'ad':20s} {'sn':>6s} {'KB':>5s} {'tepe':>6s} {'RMS':>6s} {'LUFS':>6s} {'ffmpeg':>6s} {'DC':>7s} dikiş(atlama/tık)  gain")
    for it in items:
        p = os.path.join(ROOT, it["file"]); err = []; sr, ch, n = header(p); x = load(p, ch); data[it["name"]] = x.astype(np.float32); kb = os.path.getsize(p) / 1024; total += os.path.getsize(p) / 1e6
        flac = p.endswith(".flac"); mus, amb = it["category"] in ("music", "busk"), flac and it["loop"] and it["category"] not in ("music", "busk")
        if sr != SR: err.append(f"{sr} Hz")
        if ch != it["channels"]: err.append("kanal")
        if abs(n / SR - it["duration"]) > .002 or len(x) != n: err.append("süre")
        if not np.isfinite(x).all(): err.append("NaN")
        pk = 20 * np.log10(np.abs(x).max() + 1e-12); rms = 10 * np.log10((x ** 2).mean() + 1e-15); dc = abs(x.mean(0)).max(); L = lufs(x, it["loop"]) if len(x) > .3 * SR else float("nan"); ext = float("nan"); s = ""
        if (np.abs(x) >= .9999).any(): err.append("kırpılma")
        if dc > 1e-3: err.append(f"DC {dc:.4f}")
        if mus or amb:
            ext = ebur128(p); t = -18 if mus else -26
            if abs(ext - t) > .6: err.append(f"LUFS {ext}")
            if pk > -1: err.append(f"tepe {pk:.1f}")
        elif abs(pk + 3) > .25: err.append(f"tepe {pk:.2f}")
        if it["loop"]:
            j, c = seam(x); s = f"{j:.2f}/{c:.2f}"
            if j > 1.5 or c > 1.5: err.append("dikişte tık")
        elif np.abs(x[-24:]).max() > .003: err.append("sonu kesik")
        bad += bool(err); print(f"{it['name']:20s} {n / SR:6.2f} {kb:5.0f} {pk:6.1f} {rms:6.1f} {L:6.1f} {ext:6.1f} {dc:7.5f} {s:12s} {it['gain']:.2f}" + ("   <-- " + "; ".join(err) if err else ""))
    print(f"\n{len(items)} ses, {bad} hatalı, toplam {total:.2f} MB (sınır {LIMIT_MB:.0f} MB)")
    if "--pafta" in sys.argv:
        d = sys.argv[sys.argv.index("--pafta") + 1]; long = [i for i in items if i["file"].endswith(".flac")]
        sheet([i for i in items if i not in long], data, os.path.join(d, "kisa.jpg"), 9, 205, 84, 24, False); sheet(long, data, os.path.join(d, "dongu.jpg"), 2, 760, 96, 20, True)
    sys.exit(1 if bad or total > LIMIT_MB else 0)


if __name__ == "__main__":
    main()
