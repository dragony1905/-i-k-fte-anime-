"""Arayüz ikonları: Lucide (ISC) + bu oyuna özel çizimler -> Content/UI/Icons/*.png (beyaz, saydam; renk oyunda verilir).
Kullanım: python3 Tools/UI/ikonlar.py <lucide-static paketi>   (rsvg-convert gerekir)"""
import os, shutil, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Content", "UI", "Icons")
# oyundaki ad -> lucide adı
L = dict(dukkan="store", asci="chef-hat", catal="utensils", gazoz="cup-soda", su="glass-water", cay="coffee", marul="leaf", maydanoz="sprout", limon="citrus",
         aci="flame", paket="package", torba="shopping-bag", kamyon="truck", cuzdan="wallet", para="banknote", bozuk="coins", yildiz="star", insanlar="users",
         kisi="user", kisi_ekle="user-plus", megafon="megaphone", koltuk="sofa", anahtar="wrench", defter="book-open", kupa="trophy", liste="list-checks",
         parcali="cloud-sun", gunes="sun", bulut="cloud", yagmur="cloud-rain", cise="cloud-drizzle", ay="moon", saat="clock", takvim="calendar", ayar="settings",
         kapat="x", tamam="check", sol="chevron-left", sag="chevron-right", yukari="arrow-up", el="hand", kapi_acik="door-open", kapi_kapali="door-closed",
         kamera="camera", ayak="footprints", telefon="smartphone", konum="map-pin", tren="train-front", kedi="cat", kalp="heart", mutlu="smile", uzgun="frown",
         kizgin="angry", notr="meh", muzik="music", ses="volume-2", sessiz="volume-x", palet="palette", cop="trash-2", supur="brush-cleaning", dolap="refrigerator",
         goz="eye", oynat="play", duraklat="pause", kaydet="save", ev="house", gosterge="gauge", elektrik="zap", damla="droplets", fis="receipt-japanese-yen", sube="building-2",
         yukselis="trending-up", zil="bell", bilgi="info", geri="rotate-ccw", tasi="move", sohbet="messages-square", sicaklik="thermometer", ruzgar="wind",
         semsiye="umbrella", arti="plus", eksi="minus", kilit="lock", parilti="sparkles", servis="hand-platter", menu="menu", tamekran="maximize", kalem="pencil",
         indir="arrow-down-to-line", katla="layers", yatak="bed", ekmek="croissant", cicek="flower", ogrenci="graduation-cap", canta="briefcase")
S = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
OZEL = dict(
    cips='<path d="M12 3.500c.900 0 1.500.500 2 1.300l6.300 11.700c.800 1.500 0 3-1.700 3.200-4.400.600-8.800.600-13.200 0-1.700-.200-2.500-1.700-1.700-3.200L10 4.800c.500-.800 1.100-1.300 2-1.300Z"/><path d="M12 8.500h.01M9.500 13h.01M14 12.500h.01M8 16.500h.01M12 16h.01M16 16.500h.01"/>',
    jelibon='<circle cx="7.500" cy="8" r="4"/><circle cx="7.500" cy="8" r="1.200"/><path d="M14 13.500c1.800-2.500 3 1.500 4.500-.500s2.500 0 2.500 0"/><path d="m15.500 3 1.100 2.200 2.400.300-1.700 1.700.400 2.400-2.200-1.100-2.100 1.100.400-2.400L12 5.500l2.400-.300Z"/><path d="M5 18.500c1.500-2.500 3 2 4.500 0s3 2 4.500 0"/>',
    susi='<ellipse cx="12" cy="7.500" rx="8" ry="3.500"/><path d="M4 7.500v9C4 18.400 7.600 20 12 20s8-1.600 8-3.500v-9"/><ellipse cx="12" cy="7.500" rx="3.200" ry="1.300"/>',
    durum='<path d="M5.2 20.2 3.8 18.8a2.2 2.2 0 0 1 0-3.1L15 4.5a3.2 3.2 0 0 1 4.5 4.5L8.3 20.2a2.2 2.2 0 0 1-3.1 0Z"/><path d="M8 11.5 12.5 16"/><path d="M15.8 4c.3-1 1.4-1.6 2.3-1.2.4-.9 1.8-.9 2.2 0 1 .1 1.5 1.2 1 2 .9.4 1 1.7.2 2.2.1.9-.8 1.700-1.700 1.500"/>',
    lavas='<circle cx="12" cy="12" r="9"/><path d="M8.500 9.500h.01M13 7.500h.01M15.500 11.500h.01M10.500 14h.01M14.500 16h.01M7.500 13h.01"/>',
    kofte='<path d="M4 14.500c0-2 1.600-3.200 3.300-3.200.300-2 2-3.300 3.900-3.300 2 0 3.400 1.200 3.900 2.900 2.500-.300 4.900 1.300 4.900 3.800 0 2.400-1.900 3.800-4.300 3.800H8C5.700 18.500 4 16.900 4 14.500Z"/><path d="M9 12.500c.600 1 1.700 1.500 2.800 1.300M14.500 13.500c.300.900 1.200 1.500 2.200 1.500"/>',
    nar='<circle cx="12" cy="13.500" r="7.500"/><path d="M9.500 6.400 9 3l2 1.500L12 2.500l1 2L15 3l-.500 3.400"/><path d="M10 12h.01M13.500 11h.01M12 14.500h.01M15 14.500h.01M9 16h.01M13 17.500h.01"/>',
    tursu='<path d="M8 4.500c3-1.500 7.500.500 8.700 5 1.300 4.700-.700 9.500-4.200 10.300-3.400.800-5-2-5-5.300 0-2.200.600-3.200.300-5.200C7.500 7.300 6.500 5.300 8 4.500Z"/><path d="M11 8.500h.01M13 12h.01M11 14.500h.01M12.500 17h.01"/>',
    ayran='<path d="M6.500 8.500 8 20a1.500 1.500 0 0 0 1.500 1.300h5A1.500 1.500 0 0 0 16 20l1.500-11.500"/><path d="M5.500 8.500h13"/><path d="M7 8.500C7 5.500 9 4 12 4s5 1.500 5 4.500"/><path d="M7.600 13c1.500 1 3 1 4.400 0s2.900-1 4.400 0"/>',
    salgam='<path d="M9 2.500h6M10 2.500v4L7.500 10v9.500A2 2 0 0 0 9.500 21.500h5a2 2 0 0 0 2-2V10L14 6.500v-4"/><path d="M7.500 13h9"/>',
    tabak='<circle cx="12" cy="12" r="9.500"/><circle cx="12" cy="12" r="5.500"/><path d="M10 12h.01M13 10.500h.01M13.500 13.500h.01"/>',
    sar='<path d="M20 12a8 8 0 1 1-8-8c3.300 0 6 2.700 6 6s-2.700 5.500-5.500 5.500S8 13.300 8 11s1.700-3.500 3.500-3.500S14.500 9 14.500 10.500 13.500 13 12 13"/>',
    yay='<path d="M4 16c2-2 4 2 6 0s4 2 6 0 3 1 4 0"/><path d="M12 12V4M9 7l3-3 3 3"/><path d="M4 20h16"/>',
    yogur='<path d="M3.500 11h17a8.500 8.500 0 0 1-17 0Z"/><path d="M7 11c0-2 1.500-3 3-3 .500-1.500 3.500-1.500 4 0 1.500 0 3 1 3 3"/><path d="M8 4.500c0-1 .800-1 .800-2M12 4.500c0-1 .800-1 .800-2M16 4.500c0-1 .800-1 .800-2"/>',
    tapinak='<path d="M2.500 4.800c6 1.600 13 1.600 19 0"/><path d="M4.500 10.500h15"/><path d="M7 6v15M17 6v15M12 6v4.500"/>',
    amblem='<path d="M17.500 4.500c1 .200 2-.500 2.500-1.500M17.500 4.500c2.500 1.500 1.500 6.500-2 10.500-3.200 3.700-7.500 6-11.500 5.500 4.500-1.500 6-4 7.500-8 1.200-3.300 3-8.500 6-8Z" fill="#fff" fill-opacity=".25"/>',
)
os.makedirs(OUT, exist_ok=True)
tmp = "/tmp/_ikon.svg"
def yaz(ad, svg):
    open(tmp, "w").write(svg)
    subprocess.check_call(["rsvg-convert", "-w", "96", "-h", "96", tmp, "-o", os.path.join(OUT, ad + ".png")])
for ad, l in L.items():
    yaz(ad, open(os.path.join(sys.argv[1], "icons", l + ".svg"), encoding="utf-8").read().replace("currentColor", "#fff"))
yaz("yildiz_dolu", open(os.path.join(sys.argv[1], "icons", "star.svg")).read().replace("currentColor", "#fff").replace('fill="none"', 'fill="#fff"'))
yaz("kalp_dolu", open(os.path.join(sys.argv[1], "icons", "heart.svg")).read().replace("currentColor", "#fff").replace('fill="none"', 'fill="#fff"'))
for ad, p in OZEL.items():
    yaz(ad, S % p)
shutil.copy(os.path.join(sys.argv[1], "LICENSE"), os.path.join(OUT, "LISANS_LUCIDE_ISC.txt"))
print(len(L) + 2 + len(OZEL), "ikon")
