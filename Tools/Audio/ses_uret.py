#!/usr/bin/env python3
"""Sesleri üretir: C sentezleyiciyi derler, çalıştırır, düzeyi ayarlar, WAV/FLAC ve kayıt dosyalarını yazar.

python3 ses_uret.py                    # hepsi -> RawAssets/Audio
python3 ses_uret.py S_MusicDay S_Bell  # seçilenler (kayıt dosyaları yine tam yazılır)

Düzey: kısa sesler tepe -3 dBFS; ortam -26 LUFS; müzik ve sokak müziği (busk) -18 LUFS (tepe en çok -1,5 dBFS).
FLAC boyutu: 25 MB sınırı için örnekler 16 bitlik dosyada BITS kadar etkin bite yuvarlanır (alt bitler sıfır kalır; FLAC bunları saklamaz).
"""
import json
import os
import subprocess
import sys

import numpy as np
from scipy import signal
from scipy.ndimage import minimum_filter1d, uniform_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "RawAssets", "Audio")
WORK = "/tmp/aud"
SR = 48000
LICENSE = "Özgün (bu proje için kodla sentezlendi)"
BITS = {"amb": 12, "music": 12, "busk": 12, "stinger": 13}            # etkin bit; yuvarlama gürültüsü -77 / -83 dBFS
LOWPASS = {"amb": 10500, "music": 12000, "busk": 10500, "stinger": 13000}
# Döngülerin dosyası eşit gürlüktedir (-26 LUFS); sahnedeki doğal farkı bu çarpanlar verir
LOOP_GAIN = {"S_AmbStreetDay": .55, "S_AmbStreetNight": .45, "S_RainLight": .50, "S_RainHeavy": .85, "S_Wind": .50, "S_Birds": .50, "S_Cicadas": .45, "S_ShopRoomTone": .35, "S_FridgeHum": .30, "S_CustomersMurmur": .55, "S_KitchenBusy": .50}
# Oyunda dengeli duyulması için önerilen çalma düzeyi (en yüksek 400 ms'lik LUFS hedefi)
TARGET = {"step": -34, "kitchen": -25, "shop": -24, "street": -24, "ui": -27, "character": -23, "weather": -22, "ambience": -30, "music": -27, "busk": -21}


def kweight(x):
    x = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0)
    return signal.lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], x, axis=0)


def blocks(x, loop):
    x = np.concatenate([x, x]) if loop else np.concatenate([x, np.zeros((SR // 2, x.shape[1]))])
    p = (kweight(x) ** 2).sum(1)
    c = np.concatenate([[0], np.cumsum(p)])
    n, h = int(.4 * SR), int(.1 * SR)
    i = np.arange(0, max(1, len(p) - n), h)
    return (c[np.minimum(i + n, len(p))] - c[i]) / n


def lufs(x, loop):
    z = blocks(x, loop)
    a = z[z > 10 ** ((-70 + .691) / 10)]
    a = a[a > a.mean() * .1]
    return -.691 + 10 * np.log10(a.mean())


def momentary(x, loop):
    return -.691 + 10 * np.log10(blocks(x, loop).max() + 1e-12)


def spectral(x, lo, hi):
    """Dairesel (FFT) alt/üst kesim: döngünün dikişine dokunmaz."""
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 6) ** .5 * (.5 + .5 * np.cos(np.pi * np.clip((f - hi) / (hi * .25), 0, 1)) if hi else 1)
    g[0] = 0
    return np.fft.irfft(X * g[:, None], len(x), axis=0)


def limit(x, ceil, loop):
    m = "wrap" if loop else "constant"
    p = np.abs(x).max(1); g = np.minimum(1, ceil / np.maximum(p, 1e-9))
    if g.min() >= 1:
        return x
    w = int(.006 * SR) | 1
    g = uniform_filter1d(minimum_filter1d(g, w * 2 + 1, mode=m, cval=1), w, mode=m, cval=1)
    return x * g[:, None]


def main():
    want = sys.argv[1:]
    os.makedirs(OUT, exist_ok=True); raw = os.path.join(WORK, "ham"); os.makedirs(raw, exist_ok=True)
    exe = os.path.join(WORK, "ses_motoru"); src = [os.path.join(HERE, f) for f in sorted(os.listdir(HERE)) if f.endswith(".c")]
    subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-std=gnu11", "-Wall", "-Wno-misleading-indentation", "-Wno-unused-function", "-Wno-unused-variable", "-I", HERE, "-o", exe, *src, "-lm"])
    r = subprocess.run(["nice", "-n", "5", exe, raw, *want], stdout=subprocess.PIPE, text=True, check=True)
    reg_path = os.path.join(WORK, "kayit.json"); reg = json.load(open(reg_path)) if want and os.path.exists(reg_path) else {}
    for line in r.stdout.split():
        name, ch, loop, kind, cat = line.split("|"); ch, loop = int(ch), bool(int(loop))
        x = np.fromfile(os.path.join(raw, name + ".f32"), np.float32).astype(np.float64).reshape(-1, ch); os.remove(os.path.join(raw, name + ".f32"))
        if not np.isfinite(x).all():
            sys.exit(f"{name}: geçersiz örnek (NaN/sonsuz)")
        if loop:
            x = spectral(x, 25, LOWPASS.get(kind, 0))
        else:
            x = signal.sosfiltfilt(signal.butter(2, 25, "hp", fs=SR, output="sos"), np.pad(x, ((2400, 2400), (0, 0))), axis=0)[2400:-2400]
            if kind in LOWPASS:
                x = signal.sosfiltfilt(signal.butter(4, LOWPASS[kind], "lp", fs=SR, output="sos"), x, axis=0)
            a = np.abs(x).max(1); e = np.flatnonzero(a > a.max() * 10 ** (-60 / 20)); n = min(len(x), e[-1] + 480); x = x[:n]        # sessiz kuyruğu kes
            f = min(480, n // 6); x[-f:] *= (.5 + .5 * np.cos(np.linspace(0, np.pi, f)))[:, None]; f = 48; x[:f] *= np.linspace(0, 1, f)[:, None]; w = np.hanning(len(x))[:, None]; x -= w * (x.sum(0) / w.sum())     # kısa vuruşta kalan DC'yi al
        if kind in ("amb", "music", "busk"):
            t = -26 if kind == "amb" else -18
            for _ in range(3):
                x = limit(x * 10 ** ((t - lufs(x, loop)) / 20), 10 ** (-1.6 / 20), loop)
        else:
            x *= 10 ** (-3 / 20) / np.abs(x).max()
        flac = kind in BITS; f = os.path.join(OUT, name + (".flac" if flac else ".wav"))
        step = 2 ** (16 - BITS[kind]) if flac else 1; dith = 0 if kind in ("amb", "music", "busk") else np.random.default_rng(len(x)).random(x.shape) - .5
        q = (np.clip(np.round(x * 32767 / step + dith), -32752 // step, 32752 // step) * step).astype("<i2")
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", str(ch), "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact"]
        cmd += ["-c:a", "flac", "-sample_fmt", "s16", "-compression_level", "12", "-lpc_type", "cholesky", "-lpc_passes", "2"] if flac else ["-c:a", "pcm_s16le"]
        subprocess.run(cmd + [f], input=q.tobytes(), check=True)
        y = q / 32768; g = 10 ** ((TARGET[cat] - (lufs(y, loop) if kind in ("amb", "music", "busk") else momentary(y, loop))) / 20)
        reg[name] = dict(name=name, file=os.path.relpath(f, ROOT), loop=loop, category=cat, gain=LOOP_GAIN.get(name, round(float(np.clip(g, .05, 1)), 2)), duration=round(len(q) / SR, 3), channels=ch, kind=kind)
        print(f"{name:20s} {len(q) / SR:6.2f} sn {os.path.getsize(f) / 1024:7.0f} KB  {os.path.getsize(f) / 1024 / (len(q) / SR):5.0f} KB/sn", flush=True)
    if want:                                          # seçilenler üretilirken kayıttaki öteki sesler silinmez
        for i in json.load(open(os.path.join(ROOT, "Content", "Data", "audio.json"), encoding="utf-8"))["sounds"]:
            reg.setdefault(i["name"], i)
    json.dump(reg, open(reg_path, "w")); items = [reg[k] for k in reg if os.path.exists(os.path.join(ROOT, reg[k]["file"]))]
    os.makedirs(os.path.join(ROOT, "RawAssets", "manifest"), exist_ok=True)
    json.dump({"surum": 1, "aciklama": "gain = oyunda önerilen çalma düzeyi (0-1); duration saniye. Kısa sesler tepe -3 dBFS, ortam -26 LUFS, müzik -18 LUFS dosyalanmıştır.",
               "sounds": [{k: i[k] for k in ("name", "file", "loop", "category", "gain", "duration", "channels")} for i in items]}, open(os.path.join(ROOT, "Content", "Data", "audio.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump([dict(name=i["name"], file=i["file"], seconds=i["duration"], channels=i["channels"], loop=i["loop"], category=i["category"], source="Tools/Audio/ses_uret.py", license=LICENSE) for i in items],
              open(os.path.join(ROOT, "RawAssets", "manifest", "audio.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"[kayıt] {len(items)} ses, {sum(os.path.getsize(os.path.join(ROOT, i['file'])) for i in items) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
