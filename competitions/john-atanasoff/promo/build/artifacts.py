"""Procedural 1971 artefacts: paper, typed/handwritten ink, stamps, tape, photo prints. numpy + Pillow only."""
import math, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

ROOT = pathlib.Path(__file__).resolve().parents[4]
GAME = ROOT / "projects/games/last_light/godot/assets"
PTMONO = "/System/Library/Fonts/Supplemental/PTMono.ttc"          # Cyrillic typewriter-ish (system)
HAND = str(GAME / "fonts/cedarville_cursive/Cedarville-Cursive.ttf")  # the game's own handwriting (Latin only)
SERIF = str(GAME / "fonts/libre_baskerville/LibreBaskerville[wght].ttf")
SHOTS = ROOT / "competitions/john-atanasoff/presentation/assets/img"

INK_TYPED = (34, 30, 28)
INK_HAND = (26, 32, 58)
INK_RED = (158, 38, 32)


def F(path, size, index=0):
    return ImageFont.truetype(path, size, index=index)


def noise(w, h, scale, seed):
    rng = np.random.default_rng(seed)
    small = rng.random((max(2, h // scale + 2), max(2, w // scale + 2))).astype("float32")
    im = Image.fromarray((small * 255).astype("uint8")).resize((w, h), Image.BICUBIC)
    return np.asarray(im, dtype="float32") / 255.0


def paper(w, h, tone=(228, 218, 192), seed=1, foxing=0.10, edge=0.20):
    base = np.ones((h, w, 3), "float32") * np.array(tone, "float32")
    n = noise(w, h, 180, seed) * 0.45 + noise(w, h, 45, seed + 1) * 0.3 + noise(w, h, 7, seed + 2) * 0.25
    base *= (0.935 + 0.085 * n)[..., None]
    # long horizontal fibres
    rng = np.random.default_rng(seed + 7)
    fib = Image.fromarray((rng.random((h, max(2, w // 90))) * 255).astype("uint8")).resize((w, h), Image.BILINEAR)
    base *= (0.97 + 0.05 * (np.asarray(fib, "float32") / 255))[..., None]
    base += rng.normal(0, 2.6, (h, w, 1)).astype("float32")
    fx = noise(w, h, 260, seed + 5)
    mask = np.clip((fx - 0.58) * 4.5, 0, 1) * foxing
    base *= 1 - mask[..., None] * np.array([0.06, 0.18, 0.40], "float32")
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]).astype("float32")
    e = np.clip(1 - d / (min(w, h) * 0.10), 0, 1) ** 2
    base *= (1 - edge * e)[..., None] * np.array([1.0, 0.975, 0.92], "float32")
    return Image.fromarray(np.clip(base, 0, 255).astype("uint8"), "RGB")


def multiply(base, layer_rgba, xy=(0, 0)):
    """Ink-style composite: base * (1 - a + a * colour)."""
    base = base.convert("RGB")
    layer = layer_rgba.convert("RGBA")
    x, y = xy
    box = (x, y, x + layer.width, y + layer.height)
    crop = base.crop(box)
    a = np.asarray(layer.split()[3], "float32")[..., None] / 255.0
    c = np.asarray(layer.convert("RGB"), "float32") / 255.0
    out = np.asarray(crop, "float32") * (1 - a + a * c)
    base.paste(Image.fromarray(np.clip(out, 0, 255).astype("uint8")), (x, y))
    return base


def wrap(text, font, maxw):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for word in para.split():
            t = (cur + " " + word).strip()
            if font.getlength(t) <= maxw:
                cur = t
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


def typed(base, xy, text, size=40, color=INK_TYPED, bold=False, maxw=None, spacing=1.5, seed=3, upper=False, alpha=235):
    """Typewriter text: per-glyph jitter in position and strike density."""
    font = F(PTMONO, size, 1 if bold else 0)
    if upper:
        text = text.upper()
    lines = wrap(text, font, maxw) if maxw else text.split("\n")
    rng = np.random.default_rng(seed)
    lh = int(size * spacing)
    w = int(maxw or max(font.getlength(l) for l in lines)) + 20
    layer = Image.new("RGBA", (w, lh * len(lines) + 16), color + (0,))
    mask = Image.new("L", layer.size, 0)
    d = ImageDraw.Draw(mask)
    for i, line in enumerate(lines):
        x = 4.0
        for ch in line:
            if ch != " ":
                d.text((x + rng.normal(0, .5), 4 + i * lh + rng.normal(0, 1.0)), ch, font=font, fill=int(rng.uniform(150, alpha)))
            x += font.getlength(ch)
    mask = mask.filter(ImageFilter.GaussianBlur(0.5))
    layer.putalpha(mask)
    return multiply(base, layer, (int(xy[0]), int(xy[1]))), lh * len(lines)


def hand(base, xy, text, size=72, color=INK_HAND, maxw=1000, angle=-0.8, spacing=1.32, seed=5):
    font = F(HAND, size)
    lines = wrap(text, font, maxw)
    lh = int(size * spacing)
    layer = Image.new("L", (maxw + 80, lh * len(lines) + 60), 0)
    d = ImageDraw.Draw(layer)
    rng = np.random.default_rng(seed)
    for i, line in enumerate(lines):
        d.text((10 + rng.normal(0, 3), 10 + i * lh + rng.normal(0, 2)), line, font=font, fill=int(rng.uniform(205, 250)))
    layer = layer.rotate(angle, resample=Image.BICUBIC, expand=True).filter(ImageFilter.GaussianBlur(0.6))
    rgba = Image.new("RGBA", layer.size, color + (0,))
    rgba.putalpha(layer)
    return multiply(base, rgba, (int(xy[0]), int(xy[1]))), lh * len(lines)


def rule(base, y, x0, x1, color=(60, 70, 100), a=70, th=2):
    layer = Image.new("RGBA", (x1 - x0, th + 2), color + (0,))
    m = Image.new("L", layer.size, 0)
    ImageDraw.Draw(m).rectangle([0, 1, layer.width, 1 + th - 1], fill=a)
    layer.putalpha(m)
    return multiply(base, layer, (x0, y))


def coffee_ring(base, cx, cy, r, seed=9, a=0.20):
    s = int(r * 2.6)
    yy, xx = np.mgrid[0:s, 0:s].astype("float32")
    ang = np.arctan2(yy - s / 2, xx - s / 2)
    rr = np.hypot(xx - s / 2, yy - s / 2)
    wob = 1 + 0.025 * np.sin(ang * 3 + seed) + 0.015 * np.sin(ang * 7 + seed * 2)
    ring = np.exp(-((rr - r * wob) ** 2) / (2 * (r * 0.035) ** 2))
    ring *= 0.55 + 0.45 * np.clip(np.sin(ang + seed) * 0.5 + 0.7, 0, 1)
    fill = np.clip(1 - rr / (r * 0.98), 0, 1) * 0.10
    m = np.clip(ring + fill, 0, 1) * a
    layer = Image.new("RGBA", (s, s), (120, 78, 38, 0))
    layer.putalpha(Image.fromarray((m * 255).astype("uint8")))
    return multiply(base, layer, (int(cx - s / 2), int(cy - s / 2)))


def stamp(text_lines, size=(520, 210), color=INK_RED, angle=-8, font_size=64, seed=2, round_=False):
    w, h = size
    pad = 60
    m = Image.new("L", (w + pad * 2, h + pad * 2), 0)
    d = ImageDraw.Draw(m)
    fb = F(PTMONO, font_size, 1)
    if round_:
        d.ellipse([pad, pad, pad + w, pad + h], outline=255, width=10)
        d.ellipse([pad + 22, pad + 22, pad + w - 22, pad + h - 22], outline=255, width=4)
    else:
        d.rectangle([pad, pad, pad + w, pad + h], outline=255, width=10)
        d.rectangle([pad + 16, pad + 16, pad + w - 16, pad + h - 16], outline=255, width=3)
    n = len(text_lines)
    for i, t in enumerate(text_lines):
        tw = fb.getlength(t)
        d.text((pad + (w - tw) / 2, pad + h / 2 - n * font_size * 0.62 + i * font_size * 1.2), t, font=fb, fill=255)
    arr = np.asarray(m, "float32") / 255
    ns = noise(m.width, m.height, 3, seed) * 0.7 + noise(m.width, m.height, 14, seed + 1) * 0.5
    arr *= np.clip((ns - 0.28) * 3.2, 0, 1)            # uneven ink / dropouts
    out = Image.fromarray((arr * 235).astype("uint8")).filter(ImageFilter.GaussianBlur(0.9))
    out = out.rotate(angle, resample=Image.BICUBIC, expand=True)
    rgba = Image.new("RGBA", out.size, color + (0,))
    rgba.putalpha(out)
    return rgba


def tape(w=330, h=96, angle=-4, seed=4):
    pad = 20
    m = Image.new("L", (w + pad * 2, h + pad * 2), 0)
    d = ImageDraw.Draw(m)
    rng = np.random.default_rng(seed)
    pts = [(pad, pad)] + [(pad + w * i / 12, pad + (rng.uniform(-5, 5) if i % 2 else 0)) for i in range(1, 12)] + [(pad + w, pad)]
    pts += [(pad + w, pad + h)] + [(pad + w - w * i / 12, pad + h + (rng.uniform(-5, 5) if i % 2 else 0)) for i in range(1, 12)] + [(pad, pad + h)]
    d.polygon(pts, fill=255)
    m = m.rotate(angle, resample=Image.BICUBIC, expand=True)
    arr = np.asarray(m, "float32") / 255 * (0.55 + 0.1 * noise(m.width, m.height, 6, seed))
    rgba = Image.new("RGBA", m.size, (226, 214, 150, 0))
    rgba.putalpha(Image.fromarray((arr * 255).astype("uint8")))
    return rgba


def paste_alpha(base, layer, xy):
    b = base.convert("RGBA")
    b.alpha_composite(layer, (int(xy[0]), int(xy[1])))
    return b.convert("RGB")


def photo_print(src, width, angle=-1.6, seed=6, border=26, paper_tone=(236, 230, 214), crop=(0.0, 0.0, 1.0, 1.0)):
    """Black-and-white-ish snapshot with white border and soft shadow."""
    im = Image.open(src).convert("RGB")
    cx0, cy0, cx1, cy1 = crop
    im = im.crop((int(im.width * cx0), int(im.height * cy0), int(im.width * cx1), int(im.height * cy1)))
    ph = int(width * im.height / im.width)
    im = im.resize((width, ph), Image.LANCZOS)
    g = ImageOps.autocontrast(ImageOps.grayscale(im), cutoff=1)
    tint = ImageOps.colorize(g, (14, 12, 12), (238, 228, 205), mid=(110, 100, 90))
    arr = np.asarray(tint, "float32") + np.random.default_rng(seed).normal(0, 5.5, (ph, width, 1)).astype("float32")
    tint = Image.fromarray(np.clip(arr, 0, 255).astype("uint8"))
    framed = Image.new("RGB", (width + border * 2, ph + border * 2 + 22), paper_tone)
    framed.paste(tint, (border, border))
    mask = Image.new("L", framed.size, 255)
    sh = Image.new("L", (framed.width + 120, framed.height + 120), 0)
    sh.paste(mask, (70, 86))
    sh = sh.filter(ImageFilter.GaussianBlur(20)).point(lambda v: int(v * 0.55))
    out = Image.new("RGBA", sh.size, (0, 0, 0, 0))
    out.putalpha(sh)
    base = Image.new("RGBA", sh.size, (0, 0, 0, 0))
    base.alpha_composite(out)
    fr = framed.convert("RGBA")
    base.alpha_composite(fr, (60, 60))
    return base.rotate(angle, resample=Image.BICUBIC, expand=True)


def tally(base, xy, n, size=120, color=INK_HAND, seed=1):
    """Hand-drawn tally marks, the fifth strikes through the four."""
    rng = np.random.default_rng(seed)
    layer = Image.new("L", (size * 6, size + 60), 0)
    d = ImageDraw.Draw(layer)
    x = 20
    for i in range(min(n, 4)):
        d.line([(x + rng.normal(0, 3), 14 + rng.normal(0, 3)), (x + rng.normal(0, 4) + 6, size - 8 + rng.normal(0, 3))], fill=240, width=9)
        x += size * 0.32
    if n >= 5:
        d.line([(10, size * 0.78), (x + 10, size * 0.18)], fill=240, width=9)
    layer = layer.filter(ImageFilter.GaussianBlur(0.8))
    rgba = Image.new("RGBA", layer.size, color + (0,))
    rgba.putalpha(layer)
    return multiply(base, rgba, (int(xy[0]), int(xy[1])))
