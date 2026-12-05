"""Functional QA: drive the deck with real key presses in Chromium and assert behaviour."""
import os, pathlib, json
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parents[1]
exe = os.path.expanduser("~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
res = []
def check(name, ok, info=""):
    res.append((name, bool(ok), info)); print(("PASS " if ok else "FAIL ") + name, info)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=exe, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"])
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("requestfailed", lambda r: errs.append("requestfailed " + r.url) if "ERR_ABORTED" not in (r.failure or "") else None)
    pg.goto(ROOT.joinpath("index.html").as_uri()); pg.wait_for_timeout(1500)
    st = lambda: pg.evaluate("[LLDeck.cur, LLDeck.step]")
    check("starts on slide 1", st() == [0, 0])
    pg.keyboard.press("ArrowRight"); check("→ goes to slide 2", st() == [1, 0])
    pg.keyboard.press("Space"); check("Space reveals step 1 on slide 2", st() == [1, 1])
    pg.keyboard.press("ArrowLeft"); check("← hides the step", st() == [1, 0])
    pg.keyboard.press("PageDown"); pg.keyboard.press("PageDown"); check("PageDown advances", st() == [2, 0])
    pg.keyboard.press("End"); check("End goes to the close (15)", st() == [14, 0])
    pg.keyboard.press("ArrowRight"); check("close holds for questions", st() == [14, 0])
    pg.keyboard.press("Home"); check("Home goes to slide 1", st() == [0, 0])
    for k in "18": pg.keyboard.press(k)
    pg.keyboard.press("Enter"); check("18 + Enter opens backup slide 18 (tests)", pg.evaluate("LLDeck.order[LLDeck.cur].id") == "a-tests")
    for k in "16": pg.keyboard.press(k)
    pg.keyboard.press("Enter"); pg.keyboard.press("ArrowLeft"); check("← from the first backup returns to the close", st()[0] == 14)
    # radio wireframe via step and W
    pg.evaluate("LLDeck.show(6,0)"); pg.wait_for_function("document.documentElement.dataset.radio", timeout=30000)
    pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(300)
    check("radio step 1 shows the wireframe", pg.evaluate("LLDeck.scenes.radio && LLDeck.scenes.radio.mode") == "wire")
    pg.keyboard.press("ArrowRight"); check("radio step 2 back to textured", pg.evaluate("LLDeck.scenes.radio.mode") == "textured")
    pg.keyboard.press("w"); check("W toggles the wireframe", pg.evaluate("LLDeck.scenes.radio.mode") == "wire")
    # video
    pg.evaluate("LLDeck.show(12,0)"); pg.wait_for_timeout(400)
    pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(2500)
    t = pg.evaluate("document.querySelector('#s-clip video').currentTime")
    check("gameplay video plays on the click", t > 1.0, f"t={t:.2f}s")
    dur = pg.evaluate("document.querySelector('#s-clip video').duration")
    check("gameplay video duration ≈ 25 s", 24 < dur < 26, f"{dur:.1f}s")
    pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(300)
    check("leaving pauses the video", pg.evaluate("document.querySelector('#s-clip video').paused"))
    # overlays
    pg.keyboard.press("n"); check("N shows notes", pg.evaluate("getComputedStyle(document.getElementById('notes')).display") == "block")
    pg.keyboard.press("n")
    pg.keyboard.press("o"); pg.wait_for_timeout(500)
    check("O opens the overview with all slides", pg.evaluate("document.querySelectorAll('#overview .th').length") == pg.evaluate("LLDeck.order.length"))
    pg.screenshot(path=str(ROOT / "qa" / "overview.png"))
    pg.keyboard.press("Escape")
    pg.keyboard.press("p"); pg.wait_for_timeout(400)
    check("P opens the presenter view", pg.evaluate("document.body.classList.contains('presenter')"))
    pg.screenshot(path=str(ROOT / "qa" / "presenter.png"))
    pg.keyboard.press("p")
    # trailer cues
    pg.evaluate("LLDeck.show(21,0)"); pg.evaluate("const v=document.querySelector('#a-trailer video'); v.currentTime=26; v.dispatchEvent(new Event('timeupdate'))"); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#a-trailer video').play()"); pg.wait_for_timeout(2000)
    check("trailer plays", pg.evaluate("document.querySelector('#a-trailer video').currentTime") > 26.5)
    check("trailer subtitles render", "Аз го написах" in pg.evaluate("document.querySelector('#a-trailer .cue').textContent"))
    check("no page errors or failed requests", not errs, "; ".join(errs[:3]))
    b.close()
fails = [r for r in res if not r[1]]
print(f"\n{len(res) - len(fails)}/{len(res)} PASS")
(ROOT / "qa" / "functional.json").write_text(json.dumps([{"check": n, "pass": ok, "info": i} for n, ok, i in res], ensure_ascii=False, indent=1))
