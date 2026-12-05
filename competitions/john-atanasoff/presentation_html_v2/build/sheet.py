"""Contact sheet: sheet.py OUT.jpg COLS IMG... (labels each tile with its file name)."""
import sys
from PIL import Image, ImageDraw
out, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
W = 3840 // cols if cols > 2 else 1280
H = W * 9 // 16
rows = (len(files) + cols - 1) // cols
sh = Image.new("RGB", (W * cols, (H + 26) * rows), (20, 20, 20))
d = ImageDraw.Draw(sh)
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB").resize((W, H), Image.LANCZOS)
    x, y = (i % cols) * W, (i // cols) * (H + 26)
    sh.paste(im, (x, y + 26))
    d.text((x + 6, y + 6), f.split("/")[-1], fill=(255, 220, 120))
sh.save(out, quality=88)
