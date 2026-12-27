#!/usr/bin/env python3
"""Tarayıcı sürümünü bu bilgisayarda oynatır: python3 sunucu.py [klasör] [kapı]   ->   http://localhost:8080
Oyun iş parçacıkları için tarayıcının istediği üç başlığı (COOP, COEP, CORP) ve parçalı indirmeyi (206) sağlar. Yalnızca bu bilgisayardan erişilir."""
import http.server, os, re, socketserver, sys, threading, webbrowser
KOK = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "Wasm")); KAPI = int(sys.argv[2]) if len(sys.argv) > 2 else 8080
TUR = {".wasm": "application/wasm", ".js": "text/javascript", ".json": "application/json", ".html": "text/html; charset=utf-8", ".png": "image/png", ".webmanifest": "application/manifest+json"}


class Istek(http.server.SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def __init__(self, *a): super().__init__(*a, directory=KOK)
    def guess_type(self, yol): return TUR.get(os.path.splitext(yol)[1].lower(), "application/octet-stream")
    def end_headers(self):
        for ad, d in (("Cross-Origin-Opener-Policy", "same-origin"), ("Cross-Origin-Embedder-Policy", "require-corp"), ("Cross-Origin-Resource-Policy", "cross-origin"), ("Cache-Control", "no-cache"), ("Accept-Ranges", "bytes")): self.send_header(ad, d)
        super().end_headers()
    def log_message(self, *a): pass
    def do_GET(self):
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "")); yol = self.translate_path(self.path)
        if not m or not os.path.isfile(yol): return super().do_GET()
        n = os.path.getsize(yol); a, b = m[1], m[2]
        bas, son = (int(a), min(int(b), n - 1) if b else n - 1) if a else (max(0, n - int(b or 0)), n - 1)
        if bas > son: self.send_response(416); self.send_header("Content-Range", f"bytes */{n}"); self.send_header("Content-Length", "0"); self.end_headers(); return
        self.send_response(206); self.send_header("Content-Type", self.guess_type(yol)); self.send_header("Content-Range", f"bytes {bas}-{son}/{n}"); self.send_header("Content-Length", str(son - bas + 1)); self.end_headers()
        with open(yol, "rb") as f:
            f.seek(bas); kalan = son - bas + 1
            while kalan > 0:
                p = f.read(min(1 << 20, kalan)); kalan -= len(p)
                if not p: break
                try: self.wfile.write(p)
                except (BrokenPipeError, ConnectionResetError): return


class Sunucu(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True; allow_reuse_address = True


if __name__ == "__main__":
    if not os.path.exists(os.path.join(KOK, "index.html")): sys.exit(f"index.html yok: {KOK}")
    s = Sunucu(("127.0.0.1", KAPI), Istek); u = f"http://localhost:{KAPI}/"; print("Çiğ Köfteci Simulator:", u, "\nKapatmak için Ctrl+C")
    if "--acma" not in sys.argv: threading.Timer(0.8, lambda: webbrowser.open(u)).start()
    try: s.serve_forever()
    except KeyboardInterrupt: pass
