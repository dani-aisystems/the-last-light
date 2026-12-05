"""Visual QA for deck V2: every slide and every beat, through Chromium (Playwright), network blocked (offline proof).
   /Library/Frameworks/Python.framework/Versions/3.13/bin/python3 build/qa_v2.py OUTDIR [--sizes 1920x1080,1280x720]
       [--static] [--comp A] [--choice 1|2|3] [--only 2,4] [--live]   (--live: real timing, no ?qa)
Writes OUTDIR/<w>x<h>_<slide>_<beat>.png, OUTDIR/report.json (console errors, blocked requests, overflow, dashes)."""
import sys, json, pathlib, argparse, os
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("--sizes", default="1920x1080"); ap.add_argument("--static", action="store_true")
ap.add_argument("--comp", default="B"); ap.add_argument("--choice", default="3"); ap.add_argument("--only", default="")
ap.add_argument("--live", action="store_true"); ap.add_argument("--maxbeats", type=int, default=14)
a = ap.parse_args()
out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
only = {int(x) for x in a.only.split(",") if x}
q = [] if a.live else ["qa"]
if a.static: q.append("static")
q.append(f"comp={a.comp}")
url = ROOT.joinpath("index.html").as_uri() + "?" + "&".join(q)
report = {"console": [], "blocked": [], "shots": [], "overflow": [], "dashes": [], "scenes": {}}
exe = os.path.expanduser("~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")

OVERFLOW_JS = """() => { const bad = []; const sl = LLDeck.order[LLDeck.cur];
  sl.querySelectorAll('h1,h2,h3,p,li,b,span,button,dd,dt').forEach(e => { const s = getComputedStyle(e);
    if (s.visibility === 'hidden' || s.display === 'none' || +s.opacity === 0) return;
    if (e.scrollWidth > e.clientWidth + 2 && s.overflow !== 'visible' && e.clientWidth > 0) bad.push(e.tagName + ':' + e.textContent.slice(0, 50));
    const r = e.getBoundingClientRect(); if (r.width && (r.right > innerWidth + 2 || r.bottom > innerHeight + 2)) bad.push('offstage ' + e.tagName + ':' + e.textContent.slice(0, 50)); });
  return bad; }"""
DASH_JS = """() => { const t = []; document.querySelectorAll('.slide').forEach(s => { const c = s.cloneNode(true);
  c.querySelectorAll('aside.notes, pre, code, .code').forEach(e => e.remove());
  (c.textContent.match(/.{0,30}[\\u2014\\u2013].{0,30}/g) || []).forEach(m => t.push(s.id + ': ' + m.trim())); }); return t; }"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=exe, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required"])
    for size in a.sizes.split(","):
        w, h = map(int, size.split("x"))
        pg = b.new_page(viewport={"width": w, "height": h})
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(("file:", "data:", "blob:")) else (report["blocked"].append(r.request.url), r.abort()))
        pg.on("console", lambda m: report["console"].append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: report["console"].append(f"pageerror: {e} @ {getattr(e, 'stack', '')[:400]}"))
        pg.goto(url + "#1"); pg.wait_for_timeout(2500)
        if size == a.sizes.split(",")[0]:
            report["dashes"] = pg.evaluate(DASH_JS)
        n = pg.evaluate("LLDeck.order.length")
        for i in range(n):
            if only and (i + 1) not in only:
                continue
            pg.evaluate(f"LLDeck.show({i}, 1)")
            sid = pg.evaluate("LLDeck.order[LLDeck.cur].id")
            has3d = pg.evaluate("!!LLDeck.order[LLDeck.cur].querySelector('.gl')")
            pg.wait_for_timeout(5000 if has3d else (1600 if a.live else 700))
            beat = 0
            while True:
                f = out / f"{w}x{h}_{i + 1:02d}_{sid}_{beat}.png"
                pg.screenshot(path=str(f))
                report["shots"].append(f.name)
                ov = pg.evaluate(OVERFLOW_JS)
                if ov: report["overflow"].append({"shot": f.name, "items": ov[:8]})
                if beat >= a.maxbeats: break
                if sid == "s-call" and pg.evaluate("document.getElementById('call-choices').classList.contains('on')"):
                    pg.keyboard.press(a.choice)
                else:
                    pg.keyboard.press("ArrowRight")
                pg.wait_for_timeout(2600 if a.live else 900)
                if pg.evaluate("LLDeck.cur") != i: break
                beat += 1
                if sid in ("s-final",) and beat > 1: break
            report["scenes"] = pg.evaluate("({lh: document.documentElement.dataset.lighthouse, radio: document.documentElement.dataset.radio, dawn: document.documentElement.dataset.dawn, tris: LLDeck.scenes.radio && LLDeck.scenes.radio.tris})")
        pg.close()
    b.close()
(out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
print(json.dumps({k: (v if k != "shots" else len(v)) for k, v in report.items()}, ensure_ascii=False, indent=1)[:4000])
