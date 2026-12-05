"""Functional QA for deck V2 (Chromium via Playwright, network blocked). Writes qa/functional.json and a few evidence shots.
   /Library/Frameworks/Python.framework/Versions/3.13/bin/python3 build/qa_functional_v2.py"""
import json, os, pathlib
import cv2
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "qa"; OUT.mkdir(exist_ok=True)
URL = ROOT.joinpath("index.html").as_uri()
QR_URL = "https://dani-aisystems.github.io/the-last-light/"
exe = os.path.expanduser("~/Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
res, errors, blocked = [], [], []

def check(name, ok, detail=""):
    res.append({"test": name, "pass": bool(ok), "detail": detail}); print(("PASS " if ok else "FAIL ") + name, detail)

def page(b, q="?qa"):
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(("file:", "data:", "blob:")) else (blocked.append(r.request.url), r.abort()))
    pg.on("pageerror", lambda e: errors.append(f"{e}"))
    pg.on("console", lambda m: errors.append(f"console {m.text}") if m.type == "error" else None)
    pg.goto(URL + q + "#1"); pg.wait_for_timeout(2500)
    return pg

cur = lambda pg: pg.evaluate("LLDeck.cur")
sid = lambda pg: pg.evaluate("LLDeck.order[LLDeck.cur].id")

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=exe, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required"])
    pg = page(b)

    # 1 forward through every beat to the finale, answering the radio with "1"
    path, guard = [], 0
    while guard < 120:
        guard += 1
        s = sid(pg)
        if not path or path[-1] != s: path.append(s)
        if s == "s-call" and pg.evaluate("document.getElementById('call-choices').classList.contains('on')"):
            pg.keyboard.press("1"); pg.wait_for_timeout(300); continue
        if s == "s-final" and pg.evaluate("document.getElementById('s-final').classList.contains('reveal')"):
            break
        pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(250 if s != "s-sys" else 600)
    main = pg.evaluate("LLDeck.main.map(s => s.id)")
    check("forward: every main slide visited in order", path == main, f"{len(path)} of {len(main)}; presses {guard}")
    check("radio reply 1 picked with the digit key", pg.evaluate("LLState.choice") == "lie")
    fin = pg.evaluate("document.getElementById('fin-line').textContent")
    check("finale plays the dawn line for the chosen reply (lie)", "дневникът е верен" in fin, fin[:90])
    pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(300)
    check("finale holds (→ does not leave the last main slide)", sid(pg) == "s-final")
    shot = OUT / "fn_final_qr.png"; pg.screenshot(path=str(shot))
    img = cv2.imread(str(shot)); dec = ""
    for s_ in (1.0, 0.5, 0.4, 0.33):
        r = cv2.resize(img, None, fx=s_, fy=s_, interpolation=cv2.INTER_AREA)
        dec = cv2.QRCodeDetector().detectAndDecode(r)[0]
        check(f"QR on the finale decodes at {int(s_ * 100)} % scale", dec == QR_URL, dec)

    # 2 backward all the way
    guard = 0
    while cur(pg) > 0 and guard < 120:
        pg.keyboard.press("ArrowLeft"); pg.wait_for_timeout(150); guard += 1
    check("backward: returns to slide 1", cur(pg) == 0, f"presses {guard}")

    # 3 jump: G + number + Enter, digits elsewhere do nothing
    pg.evaluate("LLDeck.show(2, 1)"); pg.wait_for_timeout(300)
    pg.keyboard.press("5"); pg.wait_for_timeout(200)
    check("a bare digit does not jump (slide 3)", cur(pg) == 2)
    for k in ("g", "1", "5", "Enter"): pg.keyboard.press(k)
    pg.wait_for_timeout(300)
    check("G 15 Enter jumps to appendix slide 15", cur(pg) == 14, sid(pg))

    # 4 the radio call: start by clicking the radio, choose with a click, reset, skip
    pg.evaluate("LLState.choice = null; LLDeck.show(1, 1)"); pg.wait_for_timeout(400)
    pg.click("#call-radio"); pg.wait_for_timeout(500)
    check("clicking the radio starts the call without leaving the slide", sid(pg) == "s-call" and pg.evaluate("document.getElementById('s-call').classList.contains('live')"))
    pg.wait_for_selector("#call-choices.on button", timeout=8000)
    pg.click("#call-choices button:nth-child(3)"); pg.wait_for_timeout(800)
    check("choice by click: admit recorded, still on slide 2", pg.evaluate("LLState.choice") == "admit" and sid(pg) == "s-call")
    check("memory card shows the real flag", "admitted_to_morag=1" in pg.evaluate("document.getElementById('call-mem-code').textContent"))
    pg.keyboard.press("r"); pg.wait_for_timeout(300)
    check("R resets the call", pg.evaluate("!document.getElementById('s-call').classList.contains('live') && LLState.choice === null"))
    pg.keyboard.press("s"); pg.wait_for_timeout(300)
    check("S skips to the finished call (admit)", pg.evaluate("LLState.choice") == "admit" and pg.evaluate("document.getElementById('call-memory').classList.contains('on')"))
    pg.click("#stage", position={"x": 1700, "y": 200}); pg.wait_for_timeout(300)
    check("a click on empty space in an interactive slide does not advance", sid(pg) == "s-call")

    # 5 systems: controls in order; MAIN trip pauses the story
    pg.evaluate("LLDeck.show(3, 1)"); pg.wait_for_timeout(400)
    pg.click('.ctl[data-act="start"]'); pg.wait_for_timeout(300)
    check("START before the fuel valve is refused", pg.evaluate("document.querySelector('.chain li[data-n=gen] span').textContent") == "спрян")
    pg.click('.ctl[data-act="valve"]'); pg.click('.ctl[data-act="start"]'); pg.wait_for_timeout(1900)   # crank_time 1.5 s
    pg.click('.ctl[data-act="charge"]'); pg.wait_for_timeout(2200)
    check("charging powers the radio and the story", pg.evaluate("document.querySelector('.chain li[data-n=story]').classList.contains('on')"))
    pg.click('.ctl[data-act="trip"]'); pg.wait_for_timeout(300)
    check("MAIN trip: radio off, story waits", pg.evaluate("document.querySelector('.chain li[data-n=story]').classList.contains('off')"))

    # 6 the 3D radio: drag never advances; textured → wire → next; back returns to wire, then textured
    pg.evaluate("LLDeck.show(6, 1)"); pg.wait_for_timeout(3500)
    box = pg.locator("#s-model canvas").bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx + 260, cy + 40, steps=8); pg.mouse.up(); pg.wait_for_timeout(300)
    pg.mouse.click(cx, cy); pg.wait_for_timeout(300)
    check("dragging and clicking the radio do not advance", sid(pg) == "s-model")
    tris = pg.evaluate("LLDeck.scenes.radio && LLDeck.scenes.radio.tris")
    check("triangle count read from the live mesh is 2 870", tris == 2870, str(tris))
    pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(400)
    check("→ shows the wire state", pg.evaluate("LLDeck.scenes.radio.mode") == "wire" and "2 870" in pg.evaluate("document.getElementById('m-tri-n').textContent"))
    pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(400)
    check("→ from the wire state goes on to the next slide (no return to textured)", sid(pg) == "s-code")
    pg.keyboard.press("ArrowLeft");
    for _ in range(12):
        if sid(pg) == "s-model": break
        pg.keyboard.press("ArrowLeft"); pg.wait_for_timeout(120)
    pg.wait_for_timeout(300)
    check("← back into the radio slide lands on the wire state", sid(pg) == "s-model" and pg.evaluate("LLDeck.scenes.radio.mode") == "wire")
    pg.keyboard.press("ArrowLeft"); pg.wait_for_timeout(300)
    check("← again shows the textured radio", pg.evaluate("LLDeck.scenes.radio.mode") == "textured")
    pg.evaluate("LLDeck.scenes.radio.view('below')"); pg.wait_for_timeout(1200)
    pg.screenshot(path=str(OUT / "fn_radio_below.png"))
    pg.evaluate("LLDeck.scenes.radio.setMode('wire')"); pg.wait_for_timeout(500)
    pg.screenshot(path=str(OUT / "fn_radio_below_wire.png"))

    # 7 code tabs by digit
    pg.evaluate("LLDeck.show(7, 1)"); pg.wait_for_timeout(300)
    pg.keyboard.press("4"); pg.wait_for_timeout(300)
    check("digit 4 opens the endings tab", pg.evaluate("document.querySelector('#code-tabs button.on').dataset.tab") == "3" and sid(pg) == "s-code")
    pg.click("#e-t"); pg.wait_for_timeout(200)
    check("toggling the truth switch picks 'Нищо за докладване'", pg.evaluate("document.querySelector('.codelive .cell.on').dataset.e") == "nothing_to_report")
    check("the code has no highlighter artefacts", '"c">' not in pg.evaluate("document.getElementById('code-src').textContent"))

    # 8 video: → plays, → again leaves and pauses
    pg.evaluate("LLDeck.show(9, 1)"); pg.wait_for_timeout(500)
    pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(1500)
    playing = pg.evaluate("!document.getElementById('clip').paused && document.getElementById('clip').currentTime > 1.2")
    check("→ plays the gameplay video", playing)
    pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(300)
    check("→ while playing moves on and pauses the video", sid(pg) == "s-next" and pg.evaluate("document.getElementById('clip').paused"))

    # 9 quiet slides advance on click; overlays
    pg.evaluate("LLDeck.show(8, 1)"); pg.wait_for_timeout(300)
    pg.click("#stage", position={"x": 900, "y": 950}); pg.wait_for_timeout(300)
    check("a click on a quiet slide advances", sid(pg) == "s-clip")
    for key, cls in (("o", "overview"), ("p", "presenter"), ("n", "show-notes"), ("h", "help"), ("m", "sound")):
        pg.keyboard.press("Escape"); pg.keyboard.press(key); pg.wait_for_timeout(200)
        check(f"{key.upper()} toggles {cls}", pg.evaluate(f"document.body.classList.contains('{cls}')"))
        if key in ("p", "m"): pg.keyboard.press(key)
    pg.keyboard.press("Escape")
    pg.close()

    # 10 static fallback mode
    pg = page(b, "?qa&static")
    check("?static keeps the image fallback on the opening", pg.evaluate("!document.querySelector('#s-open .gl').classList.contains('live')"))
    pg.screenshot(path=str(OUT / "fn_static_open.png"))
    pg.close()
    b.close()

check("no page errors", not errors, "; ".join(errors[:5]))
check("no network requests (offline)", not blocked, "; ".join(blocked[:5]))
(OUT / "functional.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
print(f"{sum(r['pass'] for r in res)} / {len(res)} PASS")
