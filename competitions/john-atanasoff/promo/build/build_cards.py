"""QR (vector) + print-ready A6 «Радио карти». Run with /usr/local/bin/python3 (has playwright)."""
import html, pathlib, subprocess, glob, sys
ROOT = pathlib.Path(__file__).resolve().parents[4]
PROMO = ROOT/"competitions/john-atanasoff/promo"
PRINT = PROMO/"print"; QR = PRINT/"qr"; QR.mkdir(parents=True, exist_ok=True)
BASE = "https://dani-aisystems.github.io/the-last-light/kanal16/"
IMGDIR = ROOT/"competitions/john-atanasoff/presentation/assets/img"
LOGO = ROOT/"projects/games/last_light/godot/assets/branding/logo_title.png"
sys.path.insert(0, str(pathlib.Path(__file__).parent)); 
import importlib.util
spec = importlib.util.spec_from_file_location("bw", PROMO/"build/build_web.py")
# reuse card data without re-running page generation side effects: parse CARDS only
src = (PROMO/"build/build_web.py").read_text().split("CSS = ")[0]
ns = {}; exec(src.replace("ROOT = pathlib.Path(__file__).resolve().parents[4]", f"ROOT=pathlib.Path(r'{ROOT}')"), ns)
CARDS = ns["CARDS"]
def qr_svg(url, out):
    svg = subprocess.run(["qrencode","-t","SVG","-m","0","-l","M","-o","-",url],capture_output=True,text=True,check=True).stdout
    out.write_text(svg); return svg
css = """
@page{size:111mm 154mm;margin:0}*{box-sizing:border-box}
body{margin:0;font-family:Georgia,serif;color:#e9e2cf;background:#0a0f17}
.p{width:111mm;height:154mm;position:relative;overflow:hidden;page-break-after:always;break-after:page}
.f{background-size:cover;background-position:center}
.f::before{content:"";position:absolute;inset:0;background:linear-gradient(to bottom,rgba(10,15,23,.1) 30%,rgba(10,15,23,.97) 68%)}
.f .t{position:absolute;left:11mm;right:11mm;bottom:11mm}
.hud{font:700 7pt ui-monospace,Menlo,monospace;letter-spacing:.16em;color:#ffb347;text-transform:uppercase}
h1{font-weight:400;font-size:19pt;letter-spacing:.07em;text-transform:uppercase;margin:2mm 0 1.5mm}
.role{font-size:8.5pt;color:#9aa3ad;margin-bottom:3.5mm}
.q{font-size:11.5pt;line-height:1.4;border-left:.6mm solid #ffb347;padding-left:3mm}
.n{position:absolute;top:11mm;right:11mm;font:700 7pt ui-monospace,Menlo,monospace;letter-spacing:.14em;color:#e9e2cf}
.b{background:#0a0f17;text-align:center}
.b .in{position:absolute;inset:11mm;display:flex;flex-direction:column;align-items:center;justify-content:space-between}
.logo{width:60mm;margin-top:2mm}
.qr{background:#e9e2cf;padding:4mm;width:56mm;height:56mm}.qr svg{width:100%;height:100%;display:block}
.cta{font:600 9.5pt system-ui,sans-serif;letter-spacing:.02em}
.url{font:7pt ui-monospace,Menlo,monospace;color:#9aa3ad;word-break:break-all}
.foot{font:6.5pt system-ui,sans-serif;color:#9aa3ad;line-height:1.4}
.slots{display:flex;gap:1.5mm;width:56mm;margin:2mm auto}.slots i{flex:1;height:1mm;background:rgba(233,226,207,.25)}.slots i.on{background:#ffb347}
"""
fronts, backs = [], []
for c in CARDS:
    url = f"{BASE}{c['n']}.html"; svg = qr_svg(url, QR/f"signal_{c['n']}.svg")
    img = IMGDIR/f"{c['img']}.jpg"
    fronts.append(f'<div class="p f" style="background-image:url(&quot;{img.as_uri()}&quot;)"><div class="n">{c["n"]} / 5</div><div class="t"><div class="hud">Канал 16 · 14.11.1971</div><h1>{html.escape(c["who"])}</h1><div class="role">{html.escape(c["role"])}</div><div class="q">„{html.escape(c["bg"])}“</div></div></div>')
    dots = "".join(f'<i class="{"on" if i+1==c["n"] else ""}"></i>' for i in range(5))
    backs.append(f'<div class="p b"><div class="in"><img class="logo" src="{LOGO.as_uri()}"><div><div class="qr">{svg}</div><div class="slots">{dots}</div></div><div><div class="cta">Сканирай или докосни с телефон</div><div class="url">dani-aisystems.github.io/the-last-light/kanal16/{c["n"]}.html</div></div><div class="foot">Сигнал {c["n"]} от 5 · Локална игра за един играч<br>Автор: Даниел Янчев · „Джон Атанасов“ 2026/27</div></div></div>')
page = f"<!doctype html><meta charset=utf-8><style>{css}</style>"+"".join(fronts)+"".join(backs)
(PRINT/"cards.html").write_text(page, encoding="utf-8")
from playwright.sync_api import sync_playwright
exe = glob.glob(str(pathlib.Path.home()/"Library/Caches/ms-playwright/chromium_headless_shell-1254/*/chrome-headless-shell"))[0]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=exe); pg = b.new_page()
    pg.goto(f"file://{PRINT/'cards.html'}"); pg.wait_for_timeout(600)
    pg.pdf(path=str(PRINT/"Radio_Cards_A6_bleed3mm_fronts-then-backs.pdf"), width="111mm", height="154mm", print_background=True, prefer_css_page_size=True)
    b.close()
print("ok")
