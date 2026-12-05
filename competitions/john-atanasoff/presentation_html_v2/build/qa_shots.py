"""Visual QA: screenshot every slide and step at 1920x1080 and 1280x720 through Chromium (Playwright).
   /Library/Frameworks/Python.framework/Versions/3.13/bin/python3 build/qa_shots.py OUTDIR [--static]"""
import sys, json, pathlib, time
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parents[1]
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
static = "--static" in sys.argv
url = ROOT.joinpath("index.html").as_uri()
report = {"console": [], "shots": [], "scenes": {}}
with sync_playwright() as p:
    import os
    exe = os.path.expanduser("~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
    b = p.chromium.launch(executable_path=exe, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required"])
    for (w, h) in ((1920, 1080), (1280, 720)):
        pg = b.new_page(viewport={"width": w, "height": h})
        pg.on("console", lambda m: report["console"].append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: report["console"].append(f"pageerror: {e}"))
        q = "?qa&static" if static else "?qa"
        pg.goto(url + q + "#1"); pg.wait_for_timeout(1500)
        n = pg.evaluate("LLDeck.order.length")
        for i in range(n):
            ms = pg.evaluate(f"LLDeck.maxStep(LLDeck.order[{i}])")
            for s in range(ms + 1):
                pg.evaluate(f"LLDeck.show({i},{s})")
                sid = pg.evaluate(f"LLDeck.order[{i}].id")
                if not static and sid in ("s-open", "s-radio"):
                    name = "lighthouse" if sid == "s-open" else "radio"
                    try:
                        pg.wait_for_function(f"document.documentElement.dataset.{name}", timeout=30000)
                    except Exception:
                        pass
                    report["scenes"][name] = pg.evaluate(f"document.documentElement.dataset.{name} || 'timeout'")
                    pg.wait_for_timeout(2500)
                else:
                    pg.wait_for_timeout(350)
                f = out / f"{w}_{i+1:02d}_{s}_{sid}.png"
                pg.screenshot(path=str(f)); report["shots"].append(f.name)
        pg.close()
    b.close()
(out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
print(len(report["shots"]), "shots; scenes", report["scenes"]); print("\n".join(report["console"][:20]))
