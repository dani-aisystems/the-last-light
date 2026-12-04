"""«Радио карти» v2: 1971 artefacts. A6 + 3 mm bleed @300 dpi -> PDF (fronts then backs). Run with tools/py."""
import subprocess, sys, pathlib
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from artifacts import *

W, H = 1311, 1819
OUT = ROOT / "competitions/john-atanasoff/promo/print"; OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://dani-aisystems.github.io/the-last-light/kanal16/"
CARDS = [
 dict(n=1, kind="log", tone=(230, 220, 192), head="NORTH POINT LIGHT · STATION LOG", who="КАЛЪМ МАККЕЙ · ФАРОВ ПАЗАЧ",
      shot="02_watch_room_dusk", crop=(0, 0, 1, 1),
      en="Twenty-one winters on the lights, and the wind still sounds like someone trying the door.",
      bg="Двайсет и една зими по фаровете, а вятърът още звучи като някой, който натиска вратата."),
 dict(n=2, kind="radio", tone=(206, 209, 190), head="STORNOWAY C.G. · CH 16 · 2182 kc/s", who="ПОЛУЧЕНО ПО РАДИО · MARY ELLEN",
      shot="04_radio_morag", crop=(0, 0, 1, 0.82),
      en="…we cannot see your light… repeat… we cannot see your light…",
      bg="…не виждаме светлината ви… повтарям… не виждаме светлината ви…"),
 dict(n=3, kind="register", tone=(224, 214, 186), head="CALL REGISTER · NORTH POINT LIGHT", who="ЕЛСПЕТ РОС · ПЪРВИ ПОМОЩНИК",
      shot="05_storm_tower", crop=(0, 0, 1, 1), vessel="Iona Star",
      en="My father's boat was lost under your light, Mr Mackay. Eighteen years ago tonight.",
      bg="Корабът на баща ми потъна под вашата светлина, г-н Маккей. Преди осемнайсет години, точно тази нощ."),
 dict(n=4, kind="note", tone=(233, 226, 200), head="", who="ВРАТАТА НА ФАРА",
      shot="06_man_at_the_door", crop=(0.15, 0.2, 0.85, 0.9),
      en="Three knocks. Slow. Evenly spaced, like a man who has all night.",
      bg="Три почуквания. Бавни. Равномерни, като на човек, който има цялата нощ."),
 dict(n=5, kind="radio", tone=(214, 208, 190), head="NORTH POINT LIGHT · 15.11.1971", who="ПОСЕТИТЕЛЯТ · НА ПРАГА",
      shot="07_dawn", crop=(0, 0, 1, 1),
      en="Evening, keeper. … I could not see your light.",
      bg="Добър вечер, пазачо. … Не виждах светлината ви."),
]

def center_x(text, size, bold=False):
    return int((W - F(PTMONO, size, 1 if bold else 0).getlength(text)) / 2)

def front(c):
    n = c["n"]; pg = paper(W, H, c["tone"], seed=10 + n)
    if c["head"]:
        pg, _ = typed(pg, (110, 96), c["head"], size=34, bold=True, seed=n)
        pg = rule(pg, 148, 110, W - 110, color=INK_TYPED, a=150, th=3)
    # photo print, taped
    ph = photo_print(SHOTS / f"{c['shot']}.jpg", 980, angle=(-1.8, 1.4, -1.0, 1.9, -1.3)[n - 1], seed=n, crop=c["crop"])
    pg = paste_alpha(pg, ph, (100, 150 if c["head"] else 90))
    top = 150 if c["head"] else 90
    pg = paste_alpha(pg, tape(300, 92, angle=-38, seed=n), (86, top + 30))
    pg = paste_alpha(pg, tape(300, 92, angle=36, seed=n + 9), (W - 410, top + 20))
    y = top + ph.height - 70
    pg, hgt = typed(pg, (120, y), c["who"], size=38, bold=True, seed=n + 20); y += 74
    if c["kind"] in ("log", "register", "note"):
        if c["kind"] != "note":
            for k in range(7):                                      # ledger rules behind the handwriting
                pg = rule(pg, y + 90 + k * 86, 100, W - 100, a=60)
        if c.get("vessel"):
            pg, _ = typed(pg, (120, y + 16), "VESSEL:", size=38, seed=n + 31)
            pg, _ = hand(pg, (380, y - 8), c["vessel"], size=84, maxw=800, angle=-0.6, seed=n)
            y += 104
        pg, hgt = hand(pg, (118, y), c["en"], size=78, maxw=1060, angle=-0.7, seed=n + 40)
    else:
        pg, hgt = typed(pg, (120, y + 6), c["en"], size=58, bold=True, maxw=1060, spacing=1.5, seed=n + 40, upper=True)
    y += hgt + 36
    pg = rule(pg, y, 120, W - 120, color=INK_TYPED, a=110, th=2); y += 26
    pg, hgt = typed(pg, (120, y), c["bg"], size=46, maxw=1060, spacing=1.42, seed=n + 50)
    if n in (1, 3): pg = coffee_ring(pg, W - 210, 1520, 150, seed=n, a=0.22)
    if n in (2, 4): pg = coffee_ring(pg, 140, 1650, 130, seed=n + 3, a=0.18)
    pg = paste_alpha(pg, stamp([f"СИГНАЛ", f"{n} / 5"], size=(330, 160), angle=(-9, 7, -6, 8, -10)[n - 1], font_size=48, seed=n), (W - 470, 1560 if n == 3 else 1500))
    pg, _ = typed(pg, (110, 1708), "THE LAST LIGHT · ИГРА ОТ ПЪРВО ЛИЦЕ", size=24, seed=n + 60)
    return pg

def qr_img(url):
    raw = subprocess.run(["qrencode", "-t", "PNG", "-s", "1", "-m", "0", "-l", "M", "-o", "-", url], capture_output=True, check=True).stdout
    import io
    q = Image.open(io.BytesIO(raw)).convert("L")
    k = 20
    return q.resize((q.width * k, q.height * k), Image.NEAREST)

def back(c):
    n = c["n"]; pg = paper(W, H, (225, 216, 192), seed=40 + n)
    tx = center_x("THE LAST LIGHT", 100)
    lay = Image.new("L", (W, 200), 0); d = ImageDraw.Draw(lay)
    f = F(SERIF, 104); d.text(((W - f.getlength("THE LAST LIGHT")) / 2, 20), "THE LAST LIGHT", font=f, fill=235)
    rg = Image.new("RGBA", lay.size, INK_TYPED + (0,)); rg.putalpha(lay.filter(ImageFilter.GaussianBlur(0.7)))
    pg = multiply(pg, rg, (0, 120))
    t = "ИГРА ОТ ПЪРВО ЛИЦЕ · ВЪНШНИ ХЕБРИДИ · 1971"
    pg, _ = typed(pg, (center_x(t, 26), 330), t, size=28, seed=n)
    pg = rule(pg, 392, 110, W - 110, color=INK_TYPED, a=140, th=3)
    t = "СКАНИРАЙ ИЛИ ДОКОСНИ С ТЕЛЕФОН"
    pg, _ = typed(pg, (center_x(t, 36, True), 440), t, size=36, bold=True, seed=n + 1)
    q = qr_img(f"{BASE}{n}.html")
    qs = 640; q = q.resize((qs, qs), Image.NEAREST)
    patch = paper(qs + 150, qs + 150, (240, 234, 216), seed=70 + n, foxing=0.0, edge=0.10); pg.paste(patch, ((W - patch.width) // 2, 520))
    ink = Image.new("RGBA", q.size, INK_TYPED + (0,)); ink.putalpha(ImageOps.invert(q))
    pg = multiply(pg, ink, ((W - qs) // 2, 520 + 75))
    y = 520 + qs + 150 + 55
    pg = tally(pg, (150, y - 10), n, size=130, seed=n)
    pg, _ = typed(pg, (560, y + 28), f"СИГНАЛ {n} ОТ 5", size=44, bold=True, seed=n + 2)
    pg, _ = typed(pg, (560, y + 92), "Събери и петте.", size=32, seed=n + 3)
    u = f"dani-aisystems.github.io/the-last-light/kanal16/{n}.html"
    pg, _ = typed(pg, (center_x(u, 25), 1612), u, size=25, seed=n + 4)
    t = "Даниел Янчев · ПГЕЕ Пловдив · „Джон Атанасов“ 2026/27"
    pg, _ = typed(pg, (center_x(t, 25), 1664), t, size=25, seed=n + 5)
    if n in (2, 4): pg = coffee_ring(pg, W - 150, 200, 170, seed=n + 7, a=0.2)
    if n in (1, 5): pg = coffee_ring(pg, 120, 1500, 150, seed=n + 7, a=0.2)
    return pg

fr = [front(c) for c in CARDS]; bk = [back(c) for c in CARDS]
for i, (a, b) in enumerate(zip(fr, bk), 1):
    a.save(OUT / f"_card_front_{i}.png"); b.save(OUT / f"_card_back_{i}.png")
pages = fr + bk
pages[0].save(OUT / "Radio_Cards_A6_bleed3mm_fronts-then-backs.pdf", save_all=True, append_images=pages[1:], resolution=300.0)
print("ok")
