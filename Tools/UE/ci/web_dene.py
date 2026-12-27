"""Tarayıcı paketini gerçek Chrome'da (ekran kartsız, yazılımsal WebGPU) açar, menüden yeni oyuna girer, görüntü ve konsol kaydı alır.
Kullanım: web_dene.py <paket klasörü> <çıktı klasörü> [süre sn]"""
import os, subprocess, sys, time
from playwright.sync_api import sync_playwright
K, C, SURE = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1500
os.makedirs(C, exist_ok=True); B = os.path.dirname(os.path.abspath(__file__))
S = subprocess.Popen([sys.executable, os.path.join(B, "../../Web/sunucu.py"), K, "8123", "--acma"]); time.sleep(1)
BAYRAK = ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--enable-features=Vulkan,WebGPUDeveloperFeatures", "--use-angle=swiftshader", "--use-webgpu-adapter=swiftshader", "--disable-dawn-features=disallow_unsafe_apis", "--autoplay-policy=no-user-gesture-required", "--no-sandbox"]
G = open(os.path.join(C, "konsol.txt"), "w", encoding="utf-8"); bas = time.time()
def yaz(*a): print(f"[{time.time() - bas:6.0f}]", *a, file=G, flush=True); print(f"[{time.time() - bas:6.0f}]", *[str(x)[:300] for x in a], flush=True)
with sync_playwright() as p:
    t = p.chromium.launch(channel="chrome", headless=True, args=BAYRAK); s = t.new_page(viewport=dict(width=960, height=540)); hata = []
    s.on("console", lambda m: yaz("konsol", m.type, m.text)); s.on("pageerror", lambda e: (hata.append(str(e)), yaz("SAYFA HATASI", e))); s.on("crash", lambda: (hata.append("çöktü"), yaz("SEKME ÇÖKTÜ")))
    s.goto("http://localhost:8123/", wait_until="domcontentloaded", timeout=120000)
    yaz("gpu", s.evaluate("""async () => { if (!navigator.gpu) return 'navigator.gpu yok'; const a = await navigator.gpu.requestAdapter(); if (!a) return 'bağdaştırıcı yok'; const i = a.info || {}; return JSON.stringify({vendor: i.vendor, arch: i.architecture, desc: i.description, bc: a.features.has('texture-compression-bc'), astc: a.features.has('texture-compression-astc'), izole: crossOriginIsolated, cpu: navigator.hardwareConcurrency, bellek: navigator.deviceMemory}) }"""))
    n = 0; tikla = 0
    while time.time() - bas < SURE and "çöktü" not in hata:
        try: s.wait_for_timeout(15000)
        except Exception as e: yaz("bekleme", e); break
        n += 1
        try: s.screenshot(path=os.path.join(C, f"web_{n:03d}.png"), timeout=60000)
        except Exception as e: yaz("görüntü alınamadı", str(e)[:120])
        try: yazi = s.evaluate("document.body.innerText").strip().replace("\\n", " | ")[:200]
        except Exception as e: yazi = str(e)[:80]
        yaz("durum", n, yazi)
        if tikla < 3 and n % 2 == 0: s.mouse.click(480, 270); tikla += 1; yaz("tıklandı")     # "başlat" ve ses izni
        if n in (30, 45, 60): s.mouse.click(114, 334); yaz("menü: yeni oyun")                    # ana menüdeki ilk düğme
        if n in (36, 50): s.keyboard.press("Space"); yaz("sinematiği geç")
        if n > 62: s.keyboard.down("w"); s.wait_for_timeout(1500); s.keyboard.up("w")
    yaz("bitti", len(hata), "sayfa hatası"); t.close()
S.terminate()
