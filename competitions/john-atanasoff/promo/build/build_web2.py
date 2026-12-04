"""«Канал 16» v2: desk-of-1971 mobile pages -> docs/kanal16/. Run with tools/py."""
import html, pathlib, shutil, sys
from PIL import Image, ImageEnhance
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from artifacts import ROOT, paper, GAME
OUT = ROOT / "docs/kanal16"; IMG = OUT / "img"; FNT = OUT / "fonts"
IMG.mkdir(parents=True, exist_ok=True); FNT.mkdir(parents=True, exist_ok=True)
BASE = "https://dani-aisystems.github.io/the-last-light/"
# ---- assets
wood = Image.open(ROOT / "assets/textures/dark_wooden_planks/dark_wooden_planks_Diffuse_2k.png").convert("RGB").resize((760, 760), Image.LANCZOS)
ImageEnhance.Brightness(wood).enhance(0.85).save(IMG / "wood.jpg", quality=70, optimize=True)
paper(760, 1000, (231, 221, 194), seed=11).save(IMG / "paper_a.jpg", quality=72, optimize=True)
paper(760, 1000, (208, 211, 193), seed=12).save(IMG / "paper_b.jpg", quality=72, optimize=True)
shutil.copy(GAME / "fonts/cedarville_cursive/Cedarville-Cursive.ttf", FNT / "Cedarville-Cursive.ttf")
shutil.copy(GAME / "fonts/cedarville_cursive/OFL.txt", FNT / "OFL-Cedarville.txt")
JPG = "../jury/img/TheLastLight_{}_1280.jpg"
CARDS = [
 dict(n=1, who="Калъм Маккей", role="фаров пазач", img="02_watch_room_dusk", kind="log", head="NORTH POINT LIGHT · STATION LOG",
      en="Twenty-one winters on the lights, and the wind still sounds like someone trying the door.",
      bg="Двайсет и една зими по фаровете, а вятърът още звучи като някой, който натиска вратата.", note="Така започва нощта на 14 ноември 1971 г."),
 dict(n=2, who="Mary Ellen", role="получено по радио", img="04_radio_morag", kind="radio", head="STORNOWAY C.G. · CH 16 · 2182 kc/s",
      en="…we cannot see your light… repeat… we cannot see your light…",
      bg="…не виждаме светлината ви… повтарям… не виждаме светлината ви…", note="Траулерът е потънал преди осемнайсет години. Гласът се обажда тази нощ."),
 dict(n=3, who="Елспет Рос", role="първи помощник на „Iona Star“", img="05_storm_tower", kind="log", head="CALL REGISTER · NORTH POINT LIGHT",
      en="My father's boat was lost under your light, Mr Mackay. Eighteen years ago tonight.",
      bg="Корабът на баща ми потъна под вашата светлина, г-н Маккей. Преди осемнайсет години, точно тази нощ.", note="Един от корабите, които трябва да доведете до безопасно място."),
 dict(n=4, who="Три почуквания", role="вратата на фара", img="06_man_at_the_door", kind="log", head="",
      en="Three knocks. Slow. Evenly spaced, like a man who has all night.",
      bg="Три почуквания. Бавни. Равномерни, като на човек, който има цялата нощ.", note="Преди зори някой се изкачва по стълбата."),
 dict(n=5, who="Посетителят", role="на прага", img="07_dawn", kind="radio", head="NORTH POINT LIGHT · 15.11.1971",
      en="Evening, keeper. … I could not see your light.",
      bg="Добър вечер, пазачо. … Не виждах светлината ви.", note="Последният сигнал. Какво ще отговорите?"),
]
CSS = """
@font-face{font-family:Cedarville;src:url(fonts/Cedarville-Cursive.ttf) format("truetype");font-display:swap}
:root{--ink:#221e1c;--blue:#1a2038;--red:#9e2620;--dim:#5b5448}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:#2a2018 url(img/wood.jpg);background-size:560px;color:var(--ink);
 font:17px/1.55 "PT Mono","Courier New","Courier Prime",ui-monospace,monospace;padding:18px 14px 40px}
main{max-width:520px;margin:0 auto}
.sheet{position:relative;background:#e4dbbd url(img/paper_a.jpg);background-size:cover;padding:26px 22px 28px;margin:0 0 26px;
 box-shadow:0 1px 0 rgba(255,255,255,.35) inset,0 14px 28px rgba(0,0,0,.6),0 2px 4px rgba(0,0,0,.5)}
.sheet.b{background-image:url(img/paper_b.jpg);transform:rotate(.35deg)}.sheet.a{transform:rotate(-.3deg)}
.head{font-weight:700;font-size:12.5px;letter-spacing:.12em;text-transform:uppercase;border-bottom:2px solid var(--ink);padding-bottom:8px;margin:0 0 20px}
.photo{position:relative;background:#ece6d6;padding:10px 10px 30px;margin:6px 4px 28px;box-shadow:0 10px 20px rgba(0,0,0,.5);transform:rotate(-1.6deg)}
.photo.r{transform:rotate(1.3deg)}
.photo img{display:block;width:100%;height:auto;filter:grayscale(1) sepia(.38) contrast(1.15) brightness(.96)}
.photo::before,.photo::after{content:"";position:absolute;width:92px;height:28px;background:rgba(226,214,150,.62);top:-10px;box-shadow:0 1px 2px rgba(0,0,0,.25)}
.photo::before{left:-22px;transform:rotate(-38deg)}.photo::after{right:-22px;transform:rotate(36deg)}
h1{font:700 27px/1.05 "PT Mono","Courier New",monospace;letter-spacing:.1em;margin:2px 0 14px}
h2{font:700 13px/1.3 "PT Mono","Courier New",monospace;letter-spacing:.12em;text-transform:uppercase;margin:0 0 8px}
.who{font-weight:700;font-size:13px;letter-spacing:.1em;text-transform:uppercase;margin:0 0 4px}.role{color:var(--dim);font-size:14px;margin:0 0 12px}
.en{font:30px/1.35 Cedarville,"Segoe Script","Bradley Hand",cursive;color:var(--blue);margin:6px 0 14px;transform:rotate(-.6deg)}
.rule{border:0;border-top:1.5px solid rgba(34,30,28,.55);margin:14px 0}
.bg{font-size:17px;margin:0 0 12px}.note{font-size:14px;color:var(--dim);margin:0 0 6px}
p{margin:0 0 12px}.small{font-size:13px;color:var(--dim)}
.btn{display:block;border:2.5px solid var(--ink);padding:14px 14px;margin:0 0 12px;color:var(--ink);text-decoration:none;font-weight:700;
 text-transform:uppercase;letter-spacing:.08em;font-size:14px;min-height:48px;background:rgba(255,255,255,.12)}
.btn.main{background:var(--ink);color:#e9e1c6}
.btn:hover,.btn:focus-visible{outline:3px solid var(--red);outline-offset:3px}
.stamp{display:inline-block;border:3px double var(--red);color:var(--red);font-weight:700;letter-spacing:.1em;padding:6px 12px;
 transform:rotate(-7deg);mix-blend-mode:multiply;filter:url(#rough);opacity:.88;text-transform:uppercase;font-size:15px;line-height:1.25;text-align:center}
.stamp.abs{position:absolute;right:16px;bottom:96px}
.list a{display:flex;align-items:baseline;gap:10px;color:var(--ink);text-decoration:none;padding:11px 0;border-bottom:1px dashed rgba(34,30,28,.45);min-height:48px}
.list a:hover,.list a:focus-visible{background:rgba(255,255,255,.18);outline:none}
.list .n{font-weight:700}.list .st{margin-left:auto;min-width:76px;text-align:right}.list .st .stamp{font-size:12px;padding:2px 8px}
.tally{margin:6px 0 2px}.tally svg{display:block;width:auto}
.tally .s{stroke:var(--blue);stroke-width:4.2;stroke-linecap:round;opacity:.22}.tally .s.on{opacity:.95}
.foot{font-size:12.5px;color:#d7cdb3;text-align:center;margin:0;text-shadow:0 1px 2px #000}.foot a{color:#e9dfbf}
@media (min-width:600px){body{padding-top:40px}.en{font-size:34px}}
"""
SVG = """<svg width="0" height="0" style="position:absolute" aria-hidden="true"><filter id="rough"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="3"/><feDisplacementMap in="SourceGraphic" scale="2.4"/></filter></svg>"""
JS = """<script>(function(){var k='tll_signals',s=[];try{s=JSON.parse(localStorage.getItem(k)||'[]')}catch(e){}
var n=+document.body.dataset.n;if(n&&s.indexOf(n)<0){s.push(n);try{localStorage.setItem(k,JSON.stringify(s))}catch(e){}}
document.querySelectorAll('path[data-i]').forEach(function(e){if(s.indexOf(+e.dataset.i)>-1)e.classList.add('on')});
document.querySelectorAll('[data-st]').forEach(function(e){if(s.indexOf(+e.dataset.st)>-1)e.innerHTML='<span class="stamp">приет</span>'});
var c=document.getElementById('cnt');if(c)c.textContent=s.length})()</script>"""
def head(title, desc, ogimg, url):
    return (f'<!doctype html><html lang="bg"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">'
            f'<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}">'
            f'<meta property="og:image" content="{BASE}jury/img/{ogimg}"><meta property="og:url" content="{BASE}kanal16/{url}"><style>{CSS}</style></head>')
def tally(n_on=0):
    strokes = "".join(f'<path class="s" data-i="{i}" d="M{16+(i-1)*22} 6 L{18+(i-1)*22} 40"/>' for i in range(1, 5))
    strike = '<path class="s" data-i="5" d="M4 34 L96 10"/>'
    return f'<div class="tally" role="img" aria-label="Приети сигнали"><svg viewBox="0 0 104 46" height="52">{strokes}{strike}</svg></div>'
def buttons(extra):
    return (f'{extra}<a class="btn" href="../trailer.html">Гледай трейлъра (1:17)</a>'
            '<a class="btn" href="https://github.com/dani-aisystems/the-last-light/releases/tag/v1.0.0">Изтегли играта · macOS и Windows</a>'
            '<a class="btn" href="../index.html">За играта и конкурса</a>')
for c in CARDS:
    nxt = CARDS[c["n"] % 5]["n"]
    hd = f'<div class="head">{html.escape(c["head"])}</div>' if c["head"] else ""
    page = head(f'Сигнал {c["n"]} от 5 · The Last Light', c["bg"], f'TheLastLight_{c["img"]}_1280.jpg', f'{c["n"]}.html') + f"""
<body data-n="{c['n']}">{SVG}<main><article class="sheet {'b' if c['kind']=='radio' else 'a'}">{hd}
<div class="photo{' r' if c['n']%2==0 else ''}"><img src="{JPG.format(c['img'])}" alt="Кадър от играта The Last Light" width="1280" height="800"></div>
<div class="who">{html.escape(c['who'])}</div><div class="role">{html.escape(c['role'])}</div>
<div class="en" lang="en">{html.escape(c['en'])}</div><hr class="rule">
<p class="bg">{html.escape(c['bg'])}</p><p class="note">{html.escape(c['note'])}</p>
<div style="text-align:right;margin-top:8px"><span class="stamp">сигнал<br>{c['n']} / 5</span></div></article>
<section class="sheet a"><h2>Приети сигнали: <span id="cnt">1</span> от 5</h2>{tally()}
<hr class="rule">{buttons(f'<a class="btn main" href="{nxt}.html">Следващ сигнал →</a>')}
<p class="small">Репликите са на английски, както в играта; тук са преведени. The Last Light е локална игра за един играч. Автор: Даниел Янчев.</p></section></main>
<p class="foot">Фонова текстура: Poly Haven (CC0)</p>{JS}</body></html>"""
    (OUT / f"{c['n']}.html").write_text(page, encoding="utf-8")
rows = "".join(f'<a href="{c["n"]}.html"><span class="n">0{c["n"]}</span><span>{html.escape(c["who"])}</span><span class="st" data-st="{c["n"]}"></span></a>' for c in CARDS)
idx = head("Канал 16 · The Last Light", "Нощта на 14 срещу 15 ноември 1971 г. По радиото някой казва, че не вижда светлината ви. Игра от първо лице за фаров пазач.", "social_preview_1280x640.png", "") + f"""
<body data-n="0">{SVG}<main><article class="sheet a"><div class="head">North Point Light · 14.11.1971</div>
<div class="photo"><img src="{JPG.format('05_storm_tower')}" alt="Фарът North Point в буря" width="1280" height="800"></div>
<h1>THE LAST LIGHT</h1>
<p>Бурна нощ. Вие сте фаровият пазач. По радиото глас назовава траулер, потънал под вашата светлина преди осемнайсет години.</p>
<p class="small">Наративна игра от първо лице, около 80 минути. Локална, за един играч; текстът в нея е на английски, озвучаване няма.</p>
{buttons('')[:buttons('').index('<a class="btn" href="../index.html">')]}</article>
<section class="sheet b"><h2>Пет сигнала от нощта</h2><div class="list">{rows}</div>
<p class="small" style="margin-top:14px">Приети: <span id="cnt">0</span> от 5. Всеки сигнал е на хартиена карта; докосни или сканирай.</p></section>
<p class="foot">Автор: Даниел Янчев · ПГЕЕ Пловдив · „Джон Атанасов“ 2026/27<br>Фонова текстура: Poly Haven (CC0)</p></main>{JS}</body></html>"""
(OUT / "index.html").write_text(idx, encoding="utf-8")
print("built", len(CARDS) + 1, "pages")
