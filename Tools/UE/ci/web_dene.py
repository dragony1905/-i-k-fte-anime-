"""Tarayıcı paketini gerçek Chrome'da, ekran kartı olmadan açar; menüden yeni oyuna girer ya da oyunun kendi testini oynatır.
Görüntüleri, konsol kaydını ve oyunun tarayıcı deposuna (OPFS) yazdığı test sonucunu çıktı klasörüne koyar.
Kullanım: web_dene.py <paket klasörü> <çıktı klasörü> [süre sn] [--cizici lavapipe|swiftshader] [--akis menu|test|kisa]"""
import argparse, base64, json, os, re, subprocess, sys, time
from playwright.sync_api import sync_playwright

a = argparse.ArgumentParser(); a.add_argument("paket"); a.add_argument("cikti"); a.add_argument("sure", type=int, nargs="?", default=1500)
a.add_argument("--cizici", default="lavapipe"); a.add_argument("--akis", default="menu"); a.add_argument("--ara", type=int, default=15); a.add_argument("--kapi", type=int, default=8123); a.add_argument("--ek", default="", help="oyuna verilecek ek seçenekler, boşlukla")
a.add_argument("--adres", default="", help="hazır çalışan sunucu; verilmezse sunucu.py açılır")
A = a.parse_args(); C = A.cikti; os.makedirs(C, exist_ok=True); B = os.path.dirname(os.path.abspath(__file__))
S = None if A.adres else subprocess.Popen([sys.executable, os.path.join(B, "../../Web/sunucu.py"), A.paket, str(A.kapi), "--acma"], stdout=subprocess.DEVNULL); time.sleep(1)
BAYRAK = ["--enable-unsafe-webgpu", "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required", "--no-sandbox", "--disable-gpu-watchdog", "--disable-gpu-process-crash-limit",
          "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--enable-logging", "--v=0", "--log-file=" + os.path.abspath(os.path.join(C, "chrome.log"))]
BAYRAK += {"lavapipe": ["--enable-features=Vulkan,SharedArrayBuffer", "--use-angle=vulkan", "--use-vulkan=native", "--disable-vulkan-surface"],
           "windows": ["--enable-features=SharedArrayBuffer", "--use-angle=d3d11", "--use-webgpu-adapter=swiftshader"],
           "swiftshader": ["--enable-features=SharedArrayBuffer", "--use-angle=swiftshader", "--use-webgpu-adapter=swiftshader"]}[A.cizici]
G = open(os.path.join(C, "konsol.txt"), "w", encoding="utf-8"); bas = time.time()
ATLA = re.compile(r"^(WORKER \d+|SW STORED|LOADTIME)"); hata = []


def yaz(*p):
    s = " ".join(str(x) for x in p); print(f"[{time.time() - bas:6.0f}] {s}", file=G, flush=True)
    if not ATLA.match(s.split("konsol log ", 1)[-1]): print(f"[{time.time() - bas:6.0f}] {s[:300]}", flush=True)


# Oyunun Saved klasörü OPFS'te durur; test bitince buradan okunur
OPFS = """async () => { const cik = []; const gez = async (d, yol) => { for await (const [ad, h] of d.entries()) { const y = yol + '/' + ad;
  if (h.kind === 'directory') await gez(h, y); else { const f = await h.getFile(); const al = /koftesmoke|fotograflar|\\.log$/i.test(y) && f.size < 8e6;
    cik.push({yol: y, boy: f.size, veri: al ? await new Promise((r) => { const o = new FileReader(); o.onload = () => r(String(o.result).split(',')[1] || ''); o.readAsDataURL(f); }) : null}); } } };
  await gez(await navigator.storage.getDirectory(), ''); return cik; }"""


# Ekran görüntüsü yazılımsal WebGPU tuvalini boş gösterir; tuvalin içeriği çizimin hemen ardından doğrudan okunur
TUVAL = """async (sure) => { const c = document.getElementById('canvas'), bas = performance.now(); let en = '', n = 0;
  while (performance.now() - bas < sure && en.length < 40000) { await new Promise((r) => requestAnimationFrame(r)); const d = c.toDataURL('image/jpeg', 0.9); n++; if (d.length > en.length) en = d; }
  return en; }"""


def goruntu(s, ad, kapak):
    try:
        if kapak: s.screenshot(path=os.path.join(C, ad + ".png"), timeout=90000)
        else: open(os.path.join(C, ad + ".jpg"), "wb").write(base64.b64decode(s.evaluate(TUVAL, 9000).split(",")[1]))
    except Exception as e: yaz("görüntü alınamadı", str(e)[:120])


def opfs_al(s):
    try: L = s.evaluate(OPFS)
    except Exception as e: yaz("OPFS okunamadı", str(e)[:200]); return False
    for f in L:
        if f["veri"] is None: continue
        y = os.path.join(C, "saved", f["yol"].lstrip("/").replace("..", "_")); os.makedirs(os.path.dirname(y), exist_ok=True); open(y, "wb").write(base64.b64decode(f["veri"]))
    yaz("OPFS", len(L), "dosya;", ", ".join(f"{os.path.basename(f['yol'])} {f['boy']}" for f in L)[:600]); return any(f["yol"].lower().endswith("koftesmoke/sonuc.json") for f in L)


with sync_playwright() as p:
    hazir = sys.platform == "win32" or os.path.exists("/opt/google/chrome")
    adres = A.adres or f"http://localhost:{A.kapi}/"
    for deneme in range(1, 6):  # makinedeki ilk açılışta tarayıcının çizim süreci yetişmeyebiliyor: WebGPU hazır olana kadar yeniden açılır
        t = p.chromium.launch(channel="chrome" if hazir else None, executable_path=None if hazir else "/usr/bin/google-chrome", headless=True, args=BAYRAK)
        o = t.new_context().new_page(); o.goto(adres.rstrip("/") + "/favicon.png", timeout=120000)
        var = o.evaluate("async () => { for (let i = 0; i < 10; i++) { if (navigator.gpu && await navigator.gpu.requestAdapter()) return true; await new Promise((r) => setTimeout(r, 1000)); } return false; }")
        o.close()
        if var or deneme == 5: yaz("tarayıcı açıldı, WebGPU", "hazır" if var else "yok", f"({deneme}. deneme)"); break
        t.close()
    s = t.new_context(viewport=dict(width=960, height=540), locale="tr-TR").new_page()
    # Shipping sayfası bağlantıdan yalnızca güvenli seçenek alır; test seçenekleri sayfa betiği yoluyla verilir
    secenek = ([] if A.akis == "menu" else ["-KofteSmoke"]) + (["-KofteKisa"] if A.akis == "kisa" else []) + A.ek.split()
    if secenek: s.add_init_script(f"window.ueExtraArgs = {json.dumps(secenek)};")
    s.on("console", lambda m: yaz("konsol", m.type, m.text)); s.on("pageerror", lambda e: (hata.append(str(e)), yaz("SAYFA HATASI", e))); s.on("crash", lambda: (hata.append("çöktü"), yaz("SEKME ÇÖKTÜ")))
    s.goto(adres, wait_until="domcontentloaded", timeout=120000)
    yaz("gpu", s.evaluate("""async () => { if (!navigator.gpu) return 'navigator.gpu yok'; const a = await navigator.gpu.requestAdapter(); if (!a) return 'bağdaştırıcı yok'; const i = a.info || {}; return JSON.stringify({vendor: i.vendor, arch: i.architecture, desc: i.description, bc: a.features.has('texture-compression-bc'), astc: a.features.has('texture-compression-astc'), ornek: a.limits.maxSampledTexturesPerShaderStage, izole: crossOriginIsolated, cpu: navigator.hardwareConcurrency, bellek: navigator.deviceMemory}) }"""))
    n = 0; adim = 0; durdu = False; sonuc = False; acildi = 0.0
    while time.time() - bas < A.sure and "çöktü" not in hata and not durdu:
        try: s.wait_for_timeout(A.ara * 1000)
        except Exception as e: yaz("bekleme", e); break
        n += 1
        try: d = s.evaluate("({kapak: !document.getElementById('cover').hidden, hata: getComputedStyle(document.getElementById('error')).display !== 'none', yazi: document.body.innerText.slice(0, 160)})")
        except Exception as e: d = dict(kapak=True, hata=False, yazi=str(e)[:80])
        goruntu(s, f"web_{n:03d}", d["kapak"] or d["hata"]); yaz("durum", n, d["yazi"].replace("\n", " | ")); durdu = d["hata"]
        if d["kapak"]:
            if n % 2 == 0: s.mouse.click(480, 270); yaz("tıklandı")                                # "başlat" ve ses izni
        else:
            acildi = acildi or time.time()
            if A.akis == "menu":
                gecen = time.time() - acildi
                if adim == 0 and gecen > 60: s.mouse.click(102, 332); adim = 1; yaz("menü: yeni oyun")   # ana menüdeki ilk düğme
                elif adim == 1 and gecen > 150: s.keyboard.press("Space"); adim = 2; yaz("sinematiği geç")
                elif adim == 2 and gecen > 200: s.keyboard.down("w"); s.wait_for_timeout(2500); s.keyboard.up("w")
        if A.akis != "menu" and n % 4 == 0 and opfs_al(s): sonuc = True; break
    if A.akis != "menu" and not sonuc: sonuc = opfs_al(s)
    yaz("bitti", len(hata), "sayfa hatası;", "test sonucu var" if sonuc else "test sonucu yok" if A.akis != "menu" else ""); t.close()
if S: S.terminate()
sys.exit(1 if durdu or (A.akis != "menu" and not sonuc) else 0)
