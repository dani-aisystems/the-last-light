"""Generates the «Канал 16» mobile pages into docs/kanal16/ (static, no auth)."""
import html, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[4]
OUT = ROOT / "docs" / "kanal16"
BASE = "https://dani-aisystems.github.io/the-last-light/"
IMG = "../jury/img/TheLastLight_{}_1280.jpg"
CARDS = [
 dict(n=1, who="Калъм Макей", role="фаров пазач", img="02_watch_room_dusk",
      en="Twenty-one winters on the lights, and the wind still sounds like someone trying the door.",
      bg="Двайсет и една зими по фаровете, а вятърът още звучи като някой, който натиска вратата.",
      note="Така започва нощта на 14 ноември 1971 г."),
 dict(n=2, who="Mary Ellen", role="Канал 16", img="04_radio_morag",
      en="…we cannot see your light… repeat… we cannot see your light…",
      bg="…не виждаме светлината ви… повтарям… не виждаме светлината ви…",
      note="Траулерът е потънал преди осемнайсет години. Гласът се обажда тази нощ."),
 dict(n=3, who="Елспет Рос", role="първи помощник на „Iona Star“", img="05_storm_tower",
      en="My father’s boat was lost under your light, Mr Mackay. Eighteen years ago tonight.",
      bg="Корабът на баща ми потъна под вашата светлина, г-н Макей. Преди осемнайсет години, точно тази нощ.",
      note="Един от корабите, които трябва да доведете до безопасно място."),
 dict(n=4, who="Три почуквания", role="вратата на фара", img="06_man_at_the_door",
      en="Three knocks. Slow. Evenly spaced, like a man who has all night.",
      bg="Три почуквания. Бавни. Равномерни, като на човек, който има цялата нощ.",
      note="Преди зори някой се изкачва по стълбата."),
 dict(n=5, who="Посетителят", role="на прага", img="07_dawn",
      en="Evening, keeper. … I could not see your light.",
      bg="Добър вечер, пазачо. … Не виждах светлината ви.",
      note="Последният сигнал. Какво ще отговорите?"),
]
CSS = """
:root{--bg:#0a0f17;--fg:#e9e2cf;--dim:#9aa3ad;--amber:#ffb347;--line:rgba(233,226,207,.22)}
@media (prefers-color-scheme:light){:root{--bg:#0a0f17}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:18px/1.55 Georgia,"Times New Roman",serif}
main{max-width:640px;margin:0 auto;padding:0 16px 56px}
img.hero{height:auto;width:calc(100% + 32px);margin:0 -16px;display:block;aspect-ratio:16/10;object-fit:cover}
.hud{font:600 12px/1 ui-monospace,Menlo,monospace;letter-spacing:.16em;text-transform:uppercase;color:var(--amber);margin:22px 0 10px;display:flex;gap:10px;align-items:center}
.dot{width:8px;height:8px;border-radius:50%;background:var(--amber)}
h1{font-weight:400;font-size:2rem;line-height:1.15;letter-spacing:.08em;text-transform:uppercase;margin:0 0 10px}
blockquote{margin:18px 0;padding:0 0 0 16px;border-left:2px solid var(--amber);font-size:1.28rem;line-height:1.45}
.en{color:var(--dim);font-style:italic;font-size:.95rem;margin:-6px 0 18px 18px}
.note{color:var(--dim)}
.btns{display:grid;gap:10px;margin:26px 0}
a.b{display:block;padding:15px 16px;border:1px solid var(--line);color:var(--fg);text-decoration:none;min-height:48px;font:600 15px/1.3 system-ui,-apple-system,sans-serif}
a.b.main{background:var(--amber);color:#0a0f17;border-color:var(--amber)}
a.b:focus-visible,a.b:hover{outline:2px solid var(--amber);outline-offset:2px}
.slots{display:flex;gap:8px;margin:14px 0 4px}.slots i{flex:1;height:6px;background:var(--line)}.slots i.on{background:var(--amber)}
small{color:var(--dim);font:13px/1.5 system-ui,sans-serif;display:block}
.grid{display:grid;gap:10px;margin:14px 0}
.grid a{display:flex;gap:12px;align-items:center;color:var(--fg);text-decoration:none;border:1px solid var(--line);padding:10px}
.grid img{width:84px;height:56px;object-fit:cover;flex:none}
.grid b{display:block;font-weight:400}.grid span{color:var(--dim);font-size:.85rem}
"""
JS = """<script>(function(){try{var k='tll_signals',s=JSON.parse(localStorage.getItem(k)||'[]'),n=+document.body.dataset.n;
if(n&&s.indexOf(n)<0){s.push(n);localStorage.setItem(k,JSON.stringify(s))}
document.querySelectorAll('.slots i').forEach(function(e,i){if(s.indexOf(i+1)>-1)e.classList.add('on')});
var c=document.getElementById('cnt');if(c)c.textContent=s.length}catch(e){}})()</script>"""
def head(title, desc, img, url):
    return f"""<!doctype html><html lang="bg"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}">
<meta property="og:image" content="{BASE}jury/img/{img}"><meta property="og:url" content="{BASE}kanal16/{url}">
<style>{CSS}</style></head>"""
def slots(): return '<div class="slots" aria-hidden="true">'+'<i></i>'*5+'</div>'
def links(extra=""):
    return f"""<div class="btns">{extra}
<a class="b" href="../trailer.html">Гледай трейлъра (1:17)</a>
<a class="b" href="https://github.com/dani-aisystems/the-last-light/releases/tag/v1.0.0">Изтегли играта (macOS и Windows)</a>
<a class="b" href="../index.html">За играта и конкурса</a></div>"""
OUT.mkdir(parents=True, exist_ok=True)
for c in CARDS:
    nxt = CARDS[c["n"] % 5]["n"]
    page = head(f"Сигнал {c['n']} от 5 · The Last Light", c["bg"], f"TheLastLight_{c['img']}_1280.jpg", f"{c['n']}.html") + f"""
<body data-n="{c['n']}"><main>
<img class="hero" src="{IMG.format(c['img'])}" alt="Кадър от играта The Last Light" width="1280" height="800">
<div class="hud"><span class="dot"></span>Канал 16 · 14.11.1971 · сигнал {c['n']}/5</div>
<h1>{html.escape(c['who'])}</h1><div class="note">{html.escape(c['role'])}</div>
<blockquote>„{html.escape(c['bg'])}“</blockquote>
<div class="en">Оригинал в играта: {html.escape(c['en'])}</div>
<p class="note">{html.escape(c['note'])}</p>
{slots()}<small>Приети сигнали: <span id="cnt">1</span> от 5</small>
{links(f'<a class="b main" href="{nxt}.html">Следващ сигнал →</a>')}
<small>Репликите са на английски, както в играта; тук са преведени. The Last Light е локална игра за един играч с автор Даниел Янчев.</small>
</main>{JS}</body></html>"""
    (OUT/f"{c['n']}.html").write_text(page, encoding="utf-8")
rows = "".join(f'<a href="{c["n"]}.html"><img src="{IMG.format(c["img"])}" alt="" loading="lazy"><div><b>{c["n"]}. {html.escape(c["who"])}</b><span>{html.escape(c["role"])}</span></div></a>' for c in CARDS)
idx = head("Канал 16 · The Last Light", "Нощта на 14 срещу 15 ноември 1971 г. По радиото някой казва, че не вижда светлината ви. Игра от първо лице за фаров пазач.", "social_preview_1280x640.png", "") + f"""
<body><main>
<img class="hero" src="{IMG.format('05_storm_tower')}" alt="Фарът North Point в буря" width="1280" height="800">
<div class="hud"><span class="dot"></span>Канал 16 · Външни Хебриди · 1971</div>
<h1>The Last Light</h1>
<p>Бурна нощ. Вие сте фаровият пазач. По радиото глас назовава траулер, потънал под вашата светлина преди осемнайсет години.</p>
<p class="note">Наративна игра от първо лице, около 80 минути. Радиото, фарът и всяко решение са във ваши ръце.</p>
<div class="btns"><a class="b main" href="../trailer.html">Гледай трейлъра (1:17)</a>
<a class="b" href="https://github.com/dani-aisystems/the-last-light/releases/tag/v1.0.0">Изтегли играта (macOS и Windows)</a></div>
<div class="hud">Пет сигнала от нощта</div>{slots()}<small>Приети сигнали: <span id="cnt">0</span> от 5</small>
<div class="grid">{rows}</div>
<small>Текстът в играта е на английски; озвучаване няма. Локална игра за един играч. Автор: Даниел Янчев. Проект за „Джон Атанасов“ 2026/27.</small>
</main><body data-n="0">{JS}</body></html>"""
idx = idx.replace('</main><body data-n="0">','</main>').replace("<body><main>",'<body data-n="0"><main>')
(OUT/"index.html").write_text(idx, encoding="utf-8")
print("built", len(CARDS)+1, "pages ->", OUT)
