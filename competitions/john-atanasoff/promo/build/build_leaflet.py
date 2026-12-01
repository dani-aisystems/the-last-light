"""Leaflet: copy of release/R7/docs/Листовка.html with QR + author filled -> PDF. Original is not modified. Run with /usr/local/bin/python3."""
import pathlib, re, subprocess, glob
ROOT = pathlib.Path(__file__).resolve().parents[4]
SRC = ROOT/"projects/games/last_light/release/R7/docs/Листовка.html"
OUT = ROOT/"competitions/john-atanasoff/promo/print/leaflet"; OUT.mkdir(parents=True, exist_ok=True)
URL = "https://dani-aisystems.github.io/the-last-light/trailer.html"
svg = subprocess.run(["qrencode","-t","SVG","-m","0","-l","M","-o","-",URL],capture_output=True,text=True,check=True).stdout
(OUT/"qr_trailer.svg").write_text(svg)
h = SRC.read_text(encoding="utf-8")
h = h.replace("Листовка_img/", (SRC.parent/"Листовка_img").as_uri()+"/")
h = h.replace("../../../godot/assets/fonts/", (ROOT/"projects/games/last_light/godot/assets/fonts").as_uri()+"/")
h = re.sub(r'<div class="note">.*?</div>\n', "", h, flags=re.S)
h = h.replace('<div class="qr"><span class="ph">[[QR код към трейлъра]]</span></div>',
              '<div class="qr" style="background:#e9e2cf;padding:2mm;border:none">'+svg+'</div>')
h = h.replace("</style>", ".qr svg{width:100%;height:100%;display:block}</style>")
h = h.replace('Трейлър, <span class="ph">1:17</span>. Глас на разказвача: elevenlabs.io.',
              'Трейлър, 1:17. Глас на разказвача: elevenlabs.io.<br>dani-aisystems.github.io/the-last-light')
h = re.sub(r'<p class="small" style="margin-bottom:1.6mm"><b>Автор:</b>.*?</p>',
           '<p class="small" style="margin-bottom:1.6mm"><b>Автор:</b> Даниел Янчев<br>ПГЕЕ, Пловдив · 11. клас<br>daniel.aisystems@gmail.com<br>Instagram: @_d.yanchev_</p>', h, flags=re.S)
h = re.sub(r"<!--.*?-->", "", h, flags=re.S)
assert "[[" not in h and "class=\"ph\"" not in h, "placeholders left"
(OUT/"leaflet.html").write_text(h, encoding="utf-8")
from playwright.sync_api import sync_playwright
exe = glob.glob(str(pathlib.Path.home()/"Library/Caches/ms-playwright/chromium_headless_shell-1254/*/chrome-headless-shell"))[0]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=exe); pg = b.new_page()
    pg.goto((OUT/"leaflet.html").as_uri()); pg.wait_for_timeout(800)
    pg.pdf(path=str(OUT/"Leaflet_BG_final_A4_landscape_2pages.pdf"), width="297mm", height="210mm", print_background=True, prefer_css_page_size=True)
    b.close()
print("ok")
