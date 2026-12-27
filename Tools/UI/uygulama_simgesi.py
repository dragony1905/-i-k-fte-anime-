"""Uygulama simgesi ve açılış ekranı: oyundaki dürüm modeli Blender'da çizilir, seigaiha desenli kırmızı zemine oturtulur.
Çıktı: Build/Android/res/ (simge + uyarlanır simge + açılış ekranı), Build/Simge/simge_1024.png.   Gerekli: bpy, cairocffi, Pillow"""
import math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "Tools/Blender"))
import cairocffi as cairo
from PIL import Image, ImageFilter
R, W2 = os.path.join(ROOT, "Build/Android/res"), "/tmp/durum_simge.png"


def durum():                                            # saydam zeminde, hafif yatık, ısırılmaya hazır
    import bpy, kofte_bl as k
    k.reset(); k.light("studio")
    sc = bpy.context.scene; sc.render.film_transparent = True; sc.render.image_settings.color_mode = "RGBA"
    o = k.place("SM_DurumPaper", (0, 0, 0)); o.rotation_mode = "XYZ"
    c = [sum((v.co[i] for v in o.data.vertices)) / len(o.data.vertices) for i in range(3)]
    d = [max(v.co[i] for v in o.data.vertices) - min(v.co[i] for v in o.data.vertices) for i in range(3)]; print("boyut", d, "merkez", c)
    uz = max(range(3), key=lambda i: d[i]); print("uzun eksen", "xyz"[uz])
    from mathutils import Matrix, Vector
    ek = Vector([1.0 if i == uz else 0.0 for i in range(3)])
    hedef = Vector((math.sin(math.radians(34)), -0.42, math.cos(math.radians(34)))).normalized()   # sağ üste, izleyene doğru
    if "--ters" in sys.argv: ek = -ek
    q = ek.rotation_difference(hedef)
    o.matrix_world = Matrix.Rotation(0, 4, "Z") @ q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(float(os.environ.get("DON", "0"))), 4, ek) @ Matrix.Translation(-Vector(c))
    L = max(d); k.camera((0, -L * 4.2, L * 0.35), (0, 0, 0), 92)
    k.point((-L * 1.5, -L * 2, L * 1.6), (1, .86, .7), 1.6, .1); k.point((L * 1.8, -L * .6, L * 1.0), (1, .5, .35), .9, .1)
    k.render(W2, (1100, 1100), 96)


def zemin(w, h=None, r=None, guc=.20):                    # koyu kırmızı degrade + seigaiha (balık pulu gibi örtüşen dalgalar)
    h = h or w; n = min(w, h); r = r or n / 7.0
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); c = cairo.Context(s)
    g = cairo.RadialGradient(w * .42, h * .34, n * .05, w * .5, h * .5, max(w, h) * .74); g.add_color_stop_rgb(0, .88, .20, .16); g.add_color_stop_rgb(.55, .70, .09, .11); g.add_color_stop_rgb(1, .40, .03, .07)
    c.set_source(g); c.paint(); c.set_line_width(r * .043); y0 = r * .25
    for j in range(int(h / (r * .25)) + 4):                # yukarıdan aşağı: alttaki sıra üsttekini örter
        y = j * y0
        for i in range(-1, int(w / r) + 2):
            x = (i + (.5 if j % 2 else 0)) * r
            c.arc(x, y, r * .5, math.pi, 2 * math.pi); c.close_path(); c.set_source(g); c.fill()
            c.set_source_rgba(1, .80, .50, guc)
            for q in (.97, .72, .47, .22): c.arc(x, y, r * .5 * q, math.pi, 2 * math.pi); c.stroke()
    return Image.frombuffer("RGBA", (w, h), bytes(s.get_data()), "raw", "BGRA", 0, 1).copy()


def birlestir(n, oran, zem):                            # dürümü gölgesiyle ortala
    im = Image.open(W2).convert("RGBA"); im = im.crop(im.getchannel("A").getbbox()); k = n * oran / max(im.size); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    t = Image.new("RGBA", (n, n), (0, 0, 0, 0)); p = ((n - im.width) // 2, (n - im.height) // 2)
    g = Image.new("RGBA", (n, n), (0, 0, 0, 0)); g.paste((40, 4, 6, 165), (p[0] + round(n * .018), p[1] + round(n * .030)), im.getchannel("A").point(lambda a: a * 165 // 255)); g = g.filter(ImageFilter.GaussianBlur(n * .020))
    t.alpha_composite(g); t.alpha_composite(im, p)
    if zem is None: return t
    z = zem.copy(); z.alpha_composite(t); return z


def acilis(w, h):                                        # açılış ekranı: solda ad, sağda dürüm (dikeyde alt alta)
    from PIL import ImageDraw, ImageFont
    n = min(w, h); z = zemin(w, h, n / 5.2, .13); d = Image.open(W2).convert("RGBA"); d = d.crop(d.getchannel("A").getbbox()); yatay = w >= h
    k = (h * .74 if yatay else w * .62) / max(d.size); d = d.resize((round(d.width * k), round(d.height * k)), Image.LANCZOS)
    x, y = (round(w * .745 - d.width / 2), (h - d.height) // 2) if yatay else ((w - d.width) // 2, round(h * .16))
    g = Image.new("RGBA", (w, h), (0, 0, 0, 0)); g.paste((40, 4, 6, 165), (x + n // 60, y + n // 36), d.getchannel("A").point(lambda a: a * 165 // 255)); z.alpha_composite(g.filter(ImageFilter.GaussianBlur(n // 50))); z.alpha_composite(d, (x, y))
    F = lambda ad, b: ImageFont.truetype(os.path.join(ROOT, "Content/UI/Fonts", ad), b); q = ImageDraw.Draw(z); b = round(h * .135) if yatay else round(w * .118); X, Y = (round(w * .085), round(h * .335)) if yatay else (w // 2, round(h * .66)); a = "la" if yatay else "ma"
    for dy, r in ((n // 180, (50, 6, 8, 255)), (0, (255, 243, 228, 255))):
        q.text((X, Y + dy), "ÇİĞ KÖFTECİ", font=F("Kofte-Baslik.ttf", b), fill=r, anchor=a); q.text((X, Y + round(b * 1.28) + dy), "SIMULATOR", font=F("Kofte-Baslik.ttf", round(b * .40)), fill=r, anchor=a)
        q.text((X, Y - round(b * .42) + dy), "チーキョフテ屋", font=F("Kofte-Kalin.ttf", round(b * .30)), fill=r if dy else (255, 190, 110, 255), anchor=a)
    return z.convert("RGB")


def yaz(im, *yol):
    p = os.path.join(*yol); os.makedirs(os.path.dirname(p), exist_ok=True); im.save(p)


if __name__ == "__main__":
    if "--cizme" not in sys.argv or not os.path.exists(W2): durum()
    z = zemin(1024, r=1024 / 5.2, guc=.17); tam = birlestir(1024, .84, z); yaz(tam.convert("RGB"), ROOT, "Build/Simge/simge_1024.png")
    on, art = birlestir(1024, .56, None), zemin(1024, r=1024 / 7.5, guc=.17)
    m = Image.new("L", (1024 * 2, 1024 * 2), 0)
    from PIL import ImageDraw
    ImageDraw.Draw(m).rounded_rectangle((0, 0, 2047, 2047), 460, fill=255); m = m.resize((1024, 1024), Image.LANCZOS); kose = tam.copy(); kose.putalpha(m)
    for ad, px in (("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)):
        yaz(kose.resize((px, px), Image.LANCZOS), R, f"drawable-{ad}", "icon.png")
        f = round(px * 108 / 48)
        yaz(on.resize((f, f), Image.LANCZOS), R, f"drawable-{ad}", "ic_launcher_foreground.png"); yaz(art.resize((f, f), Image.LANCZOS).convert("RGB"), R, f"drawable-{ad}", "ic_launcher_background.png")
    os.makedirs(os.path.join(R, "drawable-anydpi-v26"), exist_ok=True)
    open(os.path.join(R, "drawable-anydpi-v26", "icon.xml"), "w").write('<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n    <background android:drawable="@drawable/ic_launcher_background"/>\n    <foreground android:drawable="@drawable/ic_launcher_foreground"/>\n</adaptive-icon>\n')
    yaz(acilis(1600, 900), R, "drawable", "splashscreen_landscape.png"); yaz(acilis(900, 1600), R, "drawable", "splashscreen_portrait.png")
    print("tamam")
