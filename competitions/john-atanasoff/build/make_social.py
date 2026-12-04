#!/usr/bin/env python3
"""Социално изображение 1280×640 за GitHub (Settings → Social preview) от реален кадър на играта (05_storm_tower).
Изход: competitions/john-atanasoff/media/social_preview_1280x640.png и preview_small.png (проверка при малък размер).
Ползва: tools/py build/make_social.py"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
src = Image.open(ROOT / "presentation/assets/img/05_storm_tower.jpg").convert("RGB")   # 1920×1080, кадър от играта
# изрязване 2:1 (1920×960), лека промяна на мащаба към 1280×640
box = (0, 70, 1920, 1030)
im = src.crop(box).resize((1280, 640), Image.LANCZOS)
# затъмнение отляво за четим текст (само градиент, без промяна на кадъра отдясно)
grad = Image.new("L", (1280, 640))
gd = ImageDraw.Draw(grad)
for x in range(1280):
    a = int(235 * max(0.0, 1 - x / 820) ** 1.2)
    gd.line([(x, 0), (x, 640)], fill=a)
shade = Image.new("RGB", (1280, 640), (6, 10, 15))
im = Image.composite(shade, im, grad)
d = ImageDraw.Draw(im)
fonts = ROOT / "presentation/assets/fonts"
f_the = ImageFont.truetype(str(fonts / "Literata-Regular.ttf"), 44)
f_title = ImageFont.truetype(str(fonts / "Literata-Regular.ttf"), 112)
f_sub = ImageFont.truetype(str(fonts / "Inter-Bold.ttf"), 34)
f_small = ImageFont.truetype(str(fonts / "Inter-Regular.ttf"), 30)
AMBER, INK = (243, 185, 95), (244, 236, 218)
def spaced(x, y, text, font, fill, track):
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + track
    return x
spaced(84, 150, "THE", f_the, AMBER, 18)
spaced(80, 205, "LAST", f_title, INK, 6)
spaced(80, 325, "LIGHT", f_title, INK, 6)
d.line([(84, 478), (400, 478)], fill=AMBER, width=3)
d.text((84, 500), "Нощта на един фарови пазач", font=f_sub, fill=INK)
d.text((84, 548), "Външни Хебриди · 1971 · игра от първо лице", font=f_small, fill=(196, 189, 172))
out = ROOT / "media"; out.mkdir(exist_ok=True)
im.save(out / "social_preview_1280x640.png", optimize=True)
im.resize((320, 160), Image.LANCZOS).save(out / "preview_small_320.png")
# как го режат някои мрежи (1.91:1 → 1222×640 в средата)
w = int(640 * 1.91); off = (1280 - w) // 2
im.crop((off, 0, off + w, 640)).save(out / "preview_crop_191.png")
print("ok", (out / "social_preview_1280x640.png").stat().st_size, "bytes")
